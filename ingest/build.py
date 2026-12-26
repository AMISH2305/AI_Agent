"""Assemble catalog products from datasheets.

Per datasheet: map each spec-table row to a schema field and parse it, use the summary line to
fill gaps and check the table, derive the identity columns and mark the columns that do not apply.
Across datasheets (links.py): link systems to the module inside them, fill gaps from the datasheet
that states them, and run consistency checks. Anything a person should look at becomes an Issue
for the Review sheet.
"""

from __future__ import annotations

import re

from . import links
from .model import METADATA, RULE, SUMMARY, TABLE, TITLE, Catalog, Cell, Issue, Product, same, slug
from .parse import numbers_in, parse_value
from .pdf_reader import Datasheet
from .schema import Schema
from .summary import Claim, summary_claims, summary_notes

CATEGORY_OF_TYPE = {"System-on-Module": "module", "Developer Kit": "kit", "Board Kit": "kit"}
CATEGORY_ORDER = {"module": 0, "kit": 1, "system": 2}
SEVERITY_ORDER = {"conflict": 0, "warning": 1, "info": 2}
SMALLER_UNIT = re.compile(r"\d\s*(?:GFLOPS|Mbps|Mb/s)\b")  # printed in a unit 1000x smaller than the column's

# A "Yes" flag and the count it should agree with.
FLAG_COUNTS = [
    ("poe", "poe_ports"),
    ("m2_slot", "m2_slots"),
    ("has_can", "can_ports"),
    ("has_serial", "serial_ports"),
    ("has_digital_io", "digital_io_channels"),
    ("has_mini_pcie", "mini_pcie_slots"),
]


def build_catalog(datasheets: list[Datasheet], schema: Schema) -> Catalog:
    issues: list[Issue] = []
    label = schema.label  # issue texts name columns by their Catalog heading
    products = [_build_product(ds, schema, issues) for ds in datasheets]
    _make_ids_unique(products, issues)
    links.link_modules(products, issues)
    links.compare_with_module(products, issues, label)
    links.copy_from_module(products, issues, label)
    links.apply_compatibility(products, issues, label)
    links.family_architecture(products, issues)
    links.flag_performance_outliers(products, issues)
    by_id = {p.id: p for p in products}
    for product in products:
        _report_missing(product, schema, issues, by_id)
        if str(product.get("lifecycle_status", "")).upper() == "EOL":
            cell = product.cells["lifecycle_status"]
            issues.append(Issue("info", product.id, "end of life",
                                "Lifecycle status is EOL. Do not offer it for new designs.",
                                str(cell.page or ""), "lifecycle_status"))
    _report_basis(products, issues)
    products.sort(key=lambda p: (CATEGORY_ORDER[p.category], str(p.get("manufacturer", "")), p.name))
    issues.sort(key=lambda i: (SEVERITY_ORDER[i.severity], i.product_id, i.check, i.column))
    return Catalog(schema, products, issues)


# ----------------------------------------------------------------------------- one datasheet

def _build_product(ds: Datasheet, schema: Schema, issues: list[Issue]) -> Product:
    file = ds.file
    product = Product(ds)
    cells = product.cells
    pending: list[tuple] = []  # (severity, check, detail, pages, column), until the product ID is known

    cells["product_name"] = Cell(ds.title, TITLE, file, 1, "datasheet title", ds.title)

    # 1. Spec-table rows -> typed columns
    for row in ds.rows:
        fld = schema.match(row.label)
        if fld is None:
            product.unmapped.append(row)
            pending.append(("warning", "unmapped label",
                            f"'{row.label}' = '{row.value}' is not in schema.yaml, so it is only in Sources",
                            str(row.page), ""))
            continue
        parsed = parse_value(fld, row.value)
        for warning in parsed.warnings:
            pending.append(("warning", "parse", warning, str(row.page), fld.out_columns[0]))
        for column, value in parsed.values.items():
            check = _number_check(value, row.value)
            if check == "mismatch":
                pending.append(("warning", "number check",
                                f"parsed {value!r} is not printed in {row.value!r}", str(row.page), column))
            cell = Cell(value, TABLE, file, row.page, row.label, row.value, row.section, row.bbox, check)
            old = cells.get(column)
            if old is not None and not same(old.value, value):
                pending.append(("conflict", "repeated label",
                                f"'{old.label}' is '{old.raw}' on page {old.page} and '{row.value}' on page {row.page}; kept the first",
                                f"{old.page}, {row.page}", column))
                continue
            cells.setdefault(column, cell)

    # 2. Manufacturer: the table when it says, else the PDF's title metadata
    maker = _maker_from_metadata(ds)
    if "manufacturer" not in cells and maker:
        # The name comes from the PDF's title property; cite the first page that also prints it.
        page = next((n for n, text in sorted(ds.page_text.items()) if maker in text), None)
        cells["manufacturer"] = Cell(maker, METADATA, file, page, "PDF title metadata", ds.meta_title)
    elif maker and "manufacturer" in cells and not same(maker, cells["manufacturer"].value):
        pending.append(("warning", "manufacturer",
                        f"table says '{cells['manufacturer'].value}', PDF metadata says '{maker}'", "", "manufacturer"))
    cells["product_id"] = Cell(slug(f"{product.get('manufacturer', '')} {ds.title}"), RULE, file, None, "product ID",
                               note="manufacturer + product name, lower case, joined by hyphens")

    # 3. Product type and category. Partner datasheets have no "Device Type" row.
    if "product_type" not in cells:
        if "carrier board" in ds.summary.lower():
            value, why = "Carrier Board + Module", "no Device Type row; the summary line describes a carrier board with a module"
        else:
            value, why = "Edge AI System", "no Device Type row; partner datasheet with I/O and enclosure specs"
        cells["product_type"] = Cell(value, RULE, file, 1, "product type", note=why)
    product.category = CATEGORY_OF_TYPE.get(product.get("product_type"), "system")
    applies = {c for f in schema.fields if product.category in f.applies_to for c in f.out_columns}

    # 4. Summary line: each claim fills a gap or is checked against the table
    cells["summary"] = Cell(ds.summary, SUMMARY, file, 1, "summary line", ds.summary)
    for claim in summary_claims(ds.summary):
        column = claim.column
        if column and claim.fill is not None and column not in cells and column in applies:
            check = _number_check(claim.fill, claim.snippet)
            if check == "mismatch" and claim.counted:
                check = "counted"  # e.g. '5GbE RJ45' is one port; no count is printed
            cells[column] = Cell(claim.fill, SUMMARY, file, 1, "summary line", claim.snippet, number_check=check)
            product.claims["filled"] += 1
            continue
        outcome, seen, checked = _run_check(product, claim, schema.label)
        product.claims[outcome] += 1
        if outcome == "mismatch":
            pending.append(("conflict", "summary vs table",
                            f"summary says '{claim.snippet}', table says {seen}", "1", checked))
    for note in summary_notes(ds.summary):
        cell = cells.get(note.column)
        stated = f"; the table says '{cell.raw}'" if cell is not None and cell.method == TABLE else ""
        pending.append((note.severity, "summary qualifier", f"{note.text} ('{note.snippet}'){stated}", "1", note.column))

    # 5. Columns that do not apply to this kind of product
    for fld in schema.fields:
        if product.category in fld.applies_to:
            continue
        for column in fld.out_columns:
            if column in cells:
                pending.append(("info", "value in a not-applicable column",
                                f"{schema.label(column)} does not normally apply to a {product.category}, but the datasheet gives "
                                f"'{cells[column].raw}'; kept", str(cells[column].page or ""), column))
            else:
                product.na.add(column)

    # 6. Flags and counts that must agree
    for flag, count in FLAG_COUNTS:
        has, n = product.get(flag), product.get(count)
        if has is True and n is None:
            pending.append(("info", "count not stated",
                            f"{schema.label(flag)} is Yes, but {schema.label(count)} is not stated",
                            str(cells[flag].page), count))
        elif (has is True and n == 0) or (has is False and n):
            pending.append(("conflict", "flag vs count",
                            f"{schema.label(flag)} is {'Yes' if has else 'No'}, but {schema.label(count)} is {n}",
                            str(cells[flag].page), count))
    inputs, outputs, total = (product.get(c) for c in ("digital_inputs", "digital_outputs", "digital_io_channels"))
    if None not in (inputs, outputs, total) and inputs + outputs != total:
        pending.append(("conflict", "digital I/O total",
                        f"{inputs} inputs + {outputs} outputs is not the stated total of {total}",
                        str(cells["digital_io_channels"].page), "digital_io_channels"))
    cooling, condition = str(product.get("cooling", "")), str(product.get("operating_temp_note", ""))
    if "fanless" in cooling.lower() and "airflow" in condition.lower():
        pending.append(("warning", "temperature condition",
                        f"cooling is '{cooling}', but the operating temperature condition is '{condition}': the rated "
                        "range may assume airflow over the enclosure. Confirm before quoting it for a sealed cabinet",
                        str(cells["operating_temp_note"].page), "operating_temp_note"))
    keys, slots = product.get("m2_slot_types"), product.get("m2_slots")
    if keys and slots is not None and len(re.findall(r"\b[A-Z]-key\b", keys)) not in (0, slots):
        pending.append(("warning", "M.2 slots", f"{slots} M.2 slots, but the key list is '{keys}'",
                        str(cells["m2_slots"].page), "m2_slots"))

    # 7. Source columns
    pages = sorted({c.page for c in cells.values() if c.method == TABLE and c.page})
    cells["datasheet"] = Cell(file, RULE, file, None, "datasheet file", note="the PDF this row was read from")
    cells["source_pages"] = Cell(_page_list(pages), RULE, file, None, "pages used",
                                 note="pages of this datasheet the table values came from")
    for note in ds.notes:
        pending.append(("warning", "reader", note, "", ""))

    for severity, check, detail, pages_text, column in pending:
        issues.append(Issue(severity, product.id, check, detail, pages_text, column))
    return product


def _number_check(value, printed: str) -> str:
    """Doc AI rule: a number that is not printed in the source text is never trusted silently.

    A unit-prefix conversion still counts as printed: 0.472 TFLOPS from '472 GFLOPS'.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return ""
    factors = (1, 1000) if SMALLER_UNIT.search(printed) else (1,)
    target = abs(float(value))
    for n in numbers_in(printed):
        if any(abs(target * f - n) <= 1e-9 * max(1.0, n) for f in factors):
            return "ok"
    return "mismatch"


def _maker_from_metadata(ds: Datasheet) -> str | None:
    """'NVIDIA Jetson AGX Orin 32GB datasheet (sample)' with title 'Jetson AGX Orin 32GB' -> 'NVIDIA'."""
    name = re.split(r"\s+datasheet\b", ds.meta_title, flags=re.I)[0].strip()
    if ds.title and name.lower().endswith(ds.title.lower()):
        return name[: -len(ds.title)].strip(" -–") or None
    return None


def _claim_holds(values: tuple, claim: Claim) -> bool:
    if claim.mode == "equal":
        expected = claim.value if isinstance(claim.value, tuple) else (claim.value,)
        return all(same(v, e) for v, e in zip(values, expected))
    value = values[0]
    if claim.mode == "contains":
        return str(claim.value).lower() in str(value).lower()
    if claim.mode == "present":
        return value is True or (isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0)
    if claim.mode == "items":
        stated = {x.strip().lower() for x in str(value).split(",")}
        return all(item.lower() in stated for item in claim.value)
    if claim.mode == "keys":
        return set(claim.value) <= set(re.findall(r"\b([A-Z])-key\b", str(value)))
    if claim.mode == "numbers":
        return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(value))] == [float(x) for x in claim.value]
    raise ValueError(f"unknown claim mode {claim.mode!r}")


def _run_check(product: Product, claim: Claim, label):
    """Compare a summary claim with the table. Returns (outcome, table values seen, column).

    outcome: matched, mismatch, or unchecked (the table does not give it, or the claim is too vague).
    """
    if not claim.check:
        return "unchecked", "", ""
    seen = []
    first_column = ""
    for columns in claim.columns:
        pair = columns if isinstance(columns, tuple) else (columns,)
        cells = [product.cells.get(c) for c in pair]
        if any(c is None or c.method != TABLE for c in cells):
            continue
        values = tuple(c.value for c in cells)
        first_column = first_column or pair[0]
        seen.append("–".join(str(v) for v in values) + f" ({'; '.join(label(c) for c in pair)})")
        if _claim_holds(values, claim):
            return "matched", seen, pair[0]
    return ("mismatch" if seen else "unchecked"), "; ".join(seen), first_column


def _page_list(pages: list[int]) -> str:
    if not pages:
        return ""
    if pages == list(range(pages[0], pages[-1] + 1)) and len(pages) > 1:
        return f"{pages[0]}–{pages[-1]}"
    return ", ".join(str(p) for p in pages)


def _make_ids_unique(products: list[Product], issues: list[Issue]) -> None:
    seen: dict[str, int] = {}
    for product in products:
        pid = product.id
        if pid in seen:
            seen[pid] += 1
            product.cells["product_id"].value = f"{pid}-{seen[pid]}"
            issues.append(Issue("warning", product.id, "duplicate product", f"two datasheets give the product '{pid}'"))
        else:
            seen[pid] = 1


def _report_missing(product: Product, schema: Schema, issues: list[Issue], by_id: dict) -> None:
    missing = [f for f in schema.fields
               if f.catalog and product.category in f.core and product.category in f.applies_to
               and any(c not in product.cells for c in f.out_columns)]
    if not missing:
        return
    detail = "; ".join(f.label for f in missing)
    module = by_id.get(product.get("built_on_module_id"))
    if module is not None:
        covered = [f.label for f in missing if all(c in module.cells for c in f.out_columns)]
        how = "inferred" if product.cells["built_on_module"].method == RULE else "named in this datasheet"
        if covered:
            detail += f". The row of the module inside ({module.name}, {how}) gives: {'; '.join(covered)}"
    issues.append(Issue("info", product.id, "key specs not stated", detail))


def _report_basis(products: list[Product], issues: list[Issue]) -> None:
    unknown = [p.name for p in products if p.get("ai_perf_tops") is not None and not p.get("ai_perf_basis")]
    unsure = [p.name for p in products if "sparsity not stated" in str(p.get("ai_perf_basis", ""))]
    if unknown:
        issues.append(Issue("info", "(catalog)", "AI performance basis not stated",
                            "TOPS given with no precision or sparsity: " + ", ".join(unknown)))
    if unsure:
        issues.append(Issue("info", "(catalog)", "AI performance basis not stated",
                            "INT8 TOPS, but sparse or dense is not stated: " + ", ".join(unsure)))
