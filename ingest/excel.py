"""Write the catalog workbook.

Sheets: Quick view (one row per product, the specs people ask about most), Catalog (every column),
Review (what a person should check), Sources (where every value came from), Fields (what each
column means), Datasheets (the PDFs read) and About (how to read the file).
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .model import LINK, METADATA, OTHER, RULE, SUMMARY, Catalog
from .views import NA, NOT_STATED, QUICK_VIEW, cell_text, plural, provenance, quick_view, weakest_method

AUTHOR = "ingest"
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
GREY_FONT = Font(color="A6A6A6", italic=True)  # N/A and not stated
FONTS = {
    SUMMARY: Font(color="1F4E79", italic=True),  # blue italic: from the summary line
    OTHER: Font(color="7030A0"),  # purple: from another datasheet in the set
    RULE: Font(color="375623"),  # green: worked out by a rule
    LINK: Font(color="375623"),
}
BOOKKEEPING = {"product_id", "datasheet", "source_pages"}  # the row's key and source: never coloured
EOL_FONT = Font(color="C00000", bold=True)
FLAG_FILL = PatternFill("solid", fgColor="F8CBAD")  # named in a conflict or warning
HEADER_FILL = PatternFill("solid", fgColor="D9D9D9")
TOP = Alignment(vertical="top", wrap_text=True)
LEGEND = ("Grey 'not stated': the datasheet does not give it.  Grey 'N/A': does not apply to this kind of product.  "
          "Blue italic: from the summary line under the title.  Purple: taken from another datasheet in the set.  "
          "Green: worked out by a rule.  Red: end of life.  Orange: check the Review sheet.  "
          "Hover over a cell to see its datasheet and page.")

WIDE = {"product_name": 36, "manufacturer": 14, "product_id": 46, "summary": 70, "datasheet": 44, "built_on_module": 22,
        "built_on_module_id": 26, "certifications": 30, "shock": 30, "vibration": 30, "humidity": 26,
        "m2_slot_types": 26, "mounting": 26, "operating_temp_note": 26, "module_family": 18,
        "cpu_description": 26, "functional_safety": 16, "ai_perf_basis": 24, "compatible_with": 34}


def write_workbook(catalog: Catalog, path: Path) -> None:
    flagged = _flagged(catalog)
    wb = Workbook()
    _quick_view(wb.active, catalog, flagged)
    _catalog(wb.create_sheet("Catalog"), catalog, flagged)
    _review(wb.create_sheet("Review"), catalog)
    _sources(wb.create_sheet("Sources"), catalog)
    _fields(wb.create_sheet("Fields"), catalog)
    _datasheets(wb.create_sheet("Datasheets"), catalog)
    _about(wb.create_sheet("About"), catalog)
    wb.active = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _flagged(catalog: Catalog) -> dict[tuple[str, str], list[str]]:
    """(product ID, column) -> conflicts and warnings about that cell."""
    out: dict[tuple[str, str], list[str]] = {}
    for issue in catalog.issues:
        if issue.column and issue.severity in ("conflict", "warning"):
            out.setdefault((issue.product_id, issue.column), []).append(f"{issue.check}: {issue.detail}")
    return out


def _header(ws, names: list[str], row: int = 1) -> None:
    for j, name in enumerate(names, start=1):
        c = ws.cell(row=row, column=j, value=name)
        c.font, c.fill, c.alignment = BOLD, HEADER_FILL, TOP
    ws.freeze_panes = f"A{row + 1}"


def _autosize(ws, widths: dict[int, int] | None = None, default: int = 14, cap: int = 80) -> None:
    widths = widths or {}
    for j, column in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), start=1):
        longest = max((len(str(c.value)) for c in column if c.value is not None), default=0)
        ws.column_dimensions[get_column_letter(j)].width = widths.get(j, max(default, min(cap, longest + 2)))


def _write_rows(ws, rows: list[list], start: int = 2) -> None:
    for i, row in enumerate(rows, start=start):
        for j, value in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=value)


# ----------------------------------------------------------------------------- Quick view

def _quick_view(ws, catalog: Catalog, flagged: dict) -> None:
    ws.title = "Quick view"
    ws.cell(row=1, column=1, value=f"NVIDIA Marketplace: {len(catalog.products)} products at a glance. "
                                   "Every spec is in the Catalog sheet; problems are in the Review sheet.").font = TITLE
    ws.cell(row=2, column=1, value=LEGEND).font = Font(italic=True, color="595959")
    head = 3
    for j, (name, width, _) in enumerate(QUICK_VIEW, start=1):
        c = ws.cell(row=head, column=j, value=name)
        c.font, c.fill, c.alignment = BOLD, HEADER_FILL, TOP
        ws.column_dimensions[get_column_letter(j)].width = width
    identity = {"Product", "Datasheet"}
    for i, product in enumerate(catalog.products, start=head + 1):
        for j, ((name, _, _), view) in enumerate(zip(QUICK_VIEW, quick_view(product)), start=1):
            c = ws.cell(row=i, column=j, value=view.value)
            c.alignment = TOP  # wrap, so a long condition such as 'depends on power mode' is not cut off
            if view.state != "value":
                c.font = GREY_FONT
                continue
            method = weakest_method(view.sources)
            if name not in identity and method in FONTS:
                c.font = FONTS[method]
            if name == "Status" and "EOL" in str(view.value).upper():
                c.font = EOL_FONT
            problems = [p for column, _ in view.sources for p in flagged.get((product.id, column), [])]
            note = "\n\n".join(provenance(cell) for _, cell in view.sources)
            if problems:
                c.fill = FLAG_FILL
                note += "\n\nREVIEW: " + "\n".join(problems)
            if name != "Datasheet":
                c.comment = Comment(note, AUTHOR, width=360, height=140 if problems or len(view.sources) > 1 else 90)
    ws.row_dimensions[head].height = 32
    ws.freeze_panes = ws.cell(row=head + 1, column=2)
    ws.auto_filter.ref = f"A{head}:{get_column_letter(len(QUICK_VIEW))}{head + len(catalog.products)}"


# ----------------------------------------------------------------------------- Catalog

def _catalog(ws, catalog: Catalog, flagged: dict) -> None:
    schema = catalog.schema
    columns = schema.catalog_columns()
    for j, column in enumerate(columns, start=1):
        fld = schema.field_for(column)
        c = ws.cell(row=1, column=j, value=fld.column_label(column))
        c.font, c.alignment = BOLD, TOP
        c.fill = PatternFill("solid", fgColor=schema.groups[fld.group]["color"])
        c.comment = Comment(f"Column: {column}\n\n{fld.why}", AUTHOR, width=320, height=130)

    for i, product in enumerate(catalog.products, start=2):
        for j, column in enumerate(columns, start=1):
            c = ws.cell(row=i, column=j, value=cell_text(product, column))
            if product.state(column) != "value":
                c.font = GREY_FONT
                continue
            cell = product.cells[column]
            if cell.method in FONTS and column not in BOOKKEEPING:
                c.font = FONTS[cell.method]
            if column == "lifecycle_status" and str(cell.value).upper() == "EOL":
                c.font = EOL_FONT
            if column == "summary":
                continue
            note = provenance(cell)
            problems = flagged.get((product.id, column))
            if problems:
                c.fill = FLAG_FILL
                note += "\n\nREVIEW: " + "\n".join(problems)
            c.comment = Comment(note, AUTHOR, width=360, height=130 if problems or cell.method == OTHER else 80)

    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    for j, col in enumerate(columns, start=1):
        label = schema.field_for(col).column_label(col)
        ws.column_dimensions[get_column_letter(j)].width = WIDE.get(col, max(12, min(24, len(label) // 2 + 4)))
    ws.row_dimensions[1].height = 45


# ----------------------------------------------------------------------------- Review, Sources, Fields, Datasheets

def _review(ws, catalog: Catalog) -> None:
    names = ["Severity", "Product", "Check", "Spec (Catalog column)", "Detail", "Page", "Product ID"]
    _header(ws, names)
    names_by_id = {p.id: f"{p.get('manufacturer', '')} {p.name}".strip() for p in catalog.products}
    names_by_id["(catalog)"] = "(whole catalog)"
    fills = {"conflict": PatternFill("solid", fgColor="F8CBAD"), "warning": PatternFill("solid", fgColor="FFE699")}
    for r, issue in enumerate(catalog.issues, start=2):
        spec = catalog.schema.label(issue.column) if issue.column else ""
        row = [issue.severity, names_by_id.get(issue.product_id, issue.product_id), issue.check, spec,
               issue.detail, issue.pages, issue.product_id]
        for j, value in enumerate(row, start=1):
            c = ws.cell(row=r, column=j, value=value)
            c.alignment = TOP
            if j == 1 and issue.severity in fills:
                c.fill = fills[issue.severity]
    ws.auto_filter.ref = ws.dimensions
    _autosize(ws, {2: 34, 4: 30, 5: 100, 7: 34})


def _sources(ws, catalog: Catalog) -> None:
    names = ["product_id", "product_name", "column", "spec", "value", "datasheet_label", "datasheet_value", "section",
             "datasheet", "page", "method", "number_check", "note", "position_pt"]
    _header(ws, names)
    schema = catalog.schema
    order = [c for f in schema.fields for c in f.out_columns]
    rows = []
    for product in catalog.products:
        for column in order:
            cell = product.cells.get(column)
            if cell is None:
                continue
            rows.append([product.id, product.name, column, schema.field_for(column).column_label(column),
                         cell_text(product, column), cell.label, cell.raw, cell.section, cell.file, cell.page,
                         cell.method, cell.number_check, cell.note,
                         ", ".join(str(v) for v in cell.bbox) if cell.bbox else ""])
        for spec in product.unmapped:
            rows.append([product.id, product.name, "(not in schema)", "", spec.value, spec.label, spec.value,
                         spec.section, product.datasheet.file, spec.page, "table", "", "",
                         ", ".join(str(v) for v in spec.bbox)])
    _write_rows(ws, rows)
    ws.auto_filter.ref = ws.dimensions
    _autosize(ws, {7: 50, 13: 60})


def _fields(ws, catalog: Catalog) -> None:
    schema = catalog.schema
    names = ["column", "label", "group", "in_catalog", "type", "unit", "applies_to", "datasheet_labels",
             "products_with_value", "products_not_stated", "products_not_applicable", "values_came_from", "key_spec_for", "why"]
    _header(ws, names)
    r = 2
    for fld in schema.fields:
        for column in fld.out_columns:
            states = Counter(p.state(column) for p in catalog.products)
            methods = Counter(p.cells[column].method for p in catalog.products if column in p.cells)
            row = [column, fld.column_label(column), schema.groups[fld.group]["label"],
                   "yes" if fld.catalog else "no (Sources only)", fld.type, fld.unit or "",
                   ", ".join(fld.applies_to), "; ".join(fld.labels), states["value"], states["not stated"],
                   states["na"], ", ".join(f"{m} {n}" for m, n in methods.most_common()),
                   ", ".join(fld.core), fld.why]
            for j, value in enumerate(row, start=1):
                c = ws.cell(row=r, column=j, value=value)
                if j == 1:
                    c.fill = PatternFill("solid", fgColor=schema.groups[fld.group]["color"])
            r += 1
    ws.auto_filter.ref = ws.dimensions
    _autosize(ws, {14: 90})


def _datasheets(ws, catalog: Catalog) -> None:
    names = ["datasheet", "product_id", "product_name", "manufacturer", "product_type", "pages",
             "table_rows_read", "labels_not_in_schema", "summary_claims_filled", "summary_claims_matched",
             "summary_claims_mismatched", "summary_claims_unchecked", "pdf_title_metadata", "reader_notes"]
    _header(ws, names)
    rows = []
    for product in sorted(catalog.products, key=lambda p: p.datasheet.file):
        ds, claims = product.datasheet, product.claims
        rows.append([ds.file, product.id, product.name, product.get("manufacturer"), product.get("product_type"),
                     ds.pages, len(ds.rows), len(product.unmapped), claims["filled"], claims["matched"],
                     claims["mismatch"], claims["unchecked"], ds.meta_title, "; ".join(ds.notes)])
    _write_rows(ws, rows)
    ws.auto_filter.ref = ws.dimensions
    _autosize(ws)


# ----------------------------------------------------------------------------- About

def _about(ws, catalog: Catalog) -> None:
    products = catalog.products
    columns = catalog.schema.catalog_columns()
    kinds = Counter(p.category for p in products)
    methods = Counter(c.method for p in products for c in p.cells.values())
    states = Counter(p.state(c) for p in products for c in columns)
    severities = Counter(i.severity for i in catalog.issues)
    claims = sum((p.claims for p in products), Counter())
    lines = [
        ("NVIDIA Marketplace: product catalog", TITLE),
        (f"Built from {len(products)} datasheet PDFs by a rule-based Python pipeline (python -m ingest). "
         "No AI model or LLM runs between the PDFs and this file.", None),
        ("", None),
        ("Sheets", BOLD),
        ("Quick view: one row per product with the specs people ask about most. Start here.", None),
        ("Catalog: one row per product and one column per spec. Filter and compare here.", None),
        ("Review: conflicts, warnings and notes for a person to check.", None),
        ("Sources: where every value came from: datasheet, page, and the label and value as printed. "
         "number_check 'ok' means every number in the value is printed in that text; 'counted' means it was "
         "counted from the words ('1x GbE + 2x GbE' is 3 ports).", None),
        ("Fields: what each Catalog column means, its unit, which products it applies to, and why it is included.", None),
        ("Datasheets: the PDFs that were read, and how many summary-line claims each one had.", None),
        ("", None),
        ("How to read the Catalog", BOLD),
        ("Column headings carry the unit, for example Memory (GB). Hover over a heading for what it means.", None),
        (f"'{NOT_STATED}' (grey): the spec applies, but this product's datasheet does not give it, in the table, "
         "the summary line or any linked datasheet. Ask the vendor; do not guess.", None),
        (f"'{NA}' (grey): the spec does not apply to this kind of product, for example IP rating on a bare module.", None),
        ("Black: printed in the datasheet: its spec table, its title or the PDF's title property.", None),
        ("Blue italic: from the summary line under the datasheet title, used only where the table is silent.", None),
        ("Purple: taken from another datasheet in the set, with that datasheet's page as the source: the module "
         "inside a system (when the datasheet names it), a pin-compatible module, or a module of the same family "
         "(GPU architecture only).", None),
        ("Green: worked out by a rule: the product type of partner systems, and the module inside a kit when the "
         "datasheet does not name it. The cell note gives the rule.", None),
        ("Red bold: end of life (EOL). Do not offer for new designs.", None),
        ("Orange fill: named in a conflict or warning. See the cell note and the Review sheet.", None),
        ("", None),
        ("Counts", BOLD),
        (f"Products: {len(products)} ({kinds['module']} modules, {kinds['kit']} NVIDIA kits, "
         f"{kinds['system']} partner systems)", None),
        (f"Catalog cells: {sum(states.values())} ({states['value']} with a value, {states['not stated']} not stated, "
         f"{states['na']} not applicable)", None),
        (f"Values: {sum(methods.values())} ({methods['table']} from spec tables, {methods[SUMMARY]} from summary "
         f"lines, {methods['title'] + methods[METADATA]} from titles and PDF properties, {methods[OTHER]} from "
         f"another datasheet, {methods[RULE] + methods[LINK]} worked out by a rule)", None),
        (f"Summary-line claims: {claims['filled']} filled a gap, {claims['matched']} agree with the table, "
         f"{claims['mismatch']} disagree (see Review)", None),
        (f"Review items: {plural(severities['conflict'], 'conflict')}, {plural(severities['warning'], 'warning')}, "
         f"{plural(severities['info'], 'note')}", None),
    ]
    for i, (text, font) in enumerate(lines, start=1):
        c = ws.cell(row=i, column=1, value=text)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if font:
            c.font = font
    ws.column_dimensions["A"].width = 110
