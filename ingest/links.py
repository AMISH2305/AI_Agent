"""Across datasheets: link products to each other, fill gaps from the datasheet that states them,
and check datasheets that should agree.

A value copied from another datasheet keeps that datasheet's file, page and printed text, plus a
note saying why it was copied. Only facts about the module itself are copied (GPU, CPU, memory
type), never performance or power figures, which a system vendor may rate differently.
"""

from __future__ import annotations

import re
from collections import defaultdict

from .model import LINK, RULE, Cell, Issue, Product, copy_cell, same
from .summary import compatibility

# Facts about a module that hold for every product built on it.
MODULE_FACTS = [
    "gpu_architecture", "gpu_cuda_cores", "gpu_tensor_cores", "cpu_cores", "cpu_description",
    "nvdla_engines", "memory_type", "memory_bandwidth_gbs",
]
# Columns compared between a system's datasheet and the datasheet of the module inside it.
MODULE_COLUMNS = [
    "memory_gb", "memory_type", "memory_bandwidth_gbs", "memory_bandwidth_super_gbs",
    "ai_perf_tops", "ai_perf_tops_super", "fp4_tflops", "fp32_tflops", "fp32_tflops_super",
    "gpu_architecture", "gpu_cuda_cores", "gpu_tensor_cores", "cpu_cores",
]
STATED = ("table", "summary")


def _name_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower().replace("nvidia", "")).strip()


def _words(name: str) -> set[str]:
    return set(_name_key(name).split())


def find_modules(products: list[Product], name: str) -> list[Product]:
    """Modules whose name contains every word of `name`: 'AGX Orin' -> the three AGX Orin modules,
    'Jetson T5000' -> 'Jetson AGX Thor T5000'."""
    wanted = _words(name)
    return [p for p in products if p.category == "module" and wanted <= _words(p.name)]


def link_modules(products: list[Product], issues: list[Issue]) -> None:
    """Point each kit or system at the module inside it, when that exact module is in the catalog."""
    modules = [p for p in products if p.category == "module"]
    by_name = {_name_key(m.name): m for m in modules}
    for product in products:
        if product.category == "module":
            continue
        file = product.datasheet.file
        family, memory = product.get("module_family"), product.get("memory_gb")
        same_family = [m for m in modules if family and m.get("module_family") == family]
        stated = product.cells.get("built_on_module")
        if stated is not None:
            target = by_name.get(_name_key(stated.value))
            if target:
                product.cells["built_on_module_id"] = Cell(
                    target.id, LINK, file, stated.page, "module link", stated.value,
                    note=f"module named in this datasheet ('{stated.value}') matches catalog row '{target.name}'")
            else:
                others = f" The catalog's {family} modules: {', '.join(m.name for m in same_family)}." if same_family else ""
                issues.append(Issue("info", product.id, "module not in catalog",
                                    f"built on '{stated.value}', which has no datasheet in this set, so its specs "
                                    f"are not copied.{others}", str(stated.page or ""), "built_on_module"))
            continue
        matches = [m for m in same_family if memory is not None and same(m.get("memory_gb"), memory)]
        if len(matches) == 1:
            module = matches[0]
            page = product.cells["module_family"].page
            why = f"module not named; the only catalog module in family '{family}' with {memory} GB memory"
            product.cells["built_on_module"] = Cell(module.name, RULE, file, page, "module (inferred)", note=why)
            product.cells["built_on_module_id"] = Cell(module.id, LINK, file, page, "module link", note=why)
            issues.append(Issue("info", product.id, "module inferred",
                                f"datasheet does not name the module; matched '{module.name}' by family and memory. "
                                "Its specs are not copied. Confirm with the vendor.", str(page or ""), "built_on_module"))
        else:
            memory_text = f"{memory} GB" if memory is not None else "memory not stated"
            issues.append(Issue("info", product.id, "module not identified",
                                f"datasheet gives only the family '{family}' ({memory_text}); "
                                + ("no catalog module matches" if not matches else f"{len(matches)} modules match"),
                                "", "built_on_module"))


def compare_with_module(products: list[Product], issues: list[Issue], label) -> None:
    """A system's datasheet and its module's datasheet should agree on the module's own specs."""
    by_id = {p.id: p for p in products}
    for product in products:
        module = by_id.get(product.get("built_on_module_id"))
        if module is None:
            continue
        agreed = []
        for column in MODULE_COLUMNS:
            mine, theirs = product.cells.get(column), module.cells.get(column)
            if mine is None or theirs is None or mine.method != "table" or theirs.method != "table":
                continue
            if same(mine.value, theirs.value):
                agreed.append(column)
                continue
            basis = ""
            if column.startswith("ai_perf_tops"):
                basis = (f". Basis: this datasheet '{product.get('ai_perf_basis') or 'not stated'}', "
                         f"module datasheet '{module.get('ai_perf_basis') or 'not stated'}'")
            issues.append(Issue("conflict", product.id, "system vs module datasheet",
                                f"this datasheet says '{mine.raw}' (page {mine.page}); the {module.name} datasheet "
                                f"says '{theirs.raw}' (page {theirs.page}){basis}", str(mine.page), column))
        if agreed:
            issues.append(Issue("info", product.id, "system vs module datasheet",
                                f"agrees with the {module.name} datasheet on {'; '.join(label(c) for c in agreed)}"))


def copy_from_module(products: list[Product], issues: list[Issue], label) -> None:
    """Fill a kit's or system's missing module facts from the datasheet of the module it names.

    Only when the datasheet names the module and that module is in the catalog; an inferred
    module is a guess, so nothing is copied from it.
    """
    by_id = {p.id: p for p in products}
    for product in products:
        module = by_id.get(product.get("built_on_module_id"))
        named = product.cells.get("built_on_module")
        if module is None or named is None or named.method not in STATED:
            continue
        where = "page 1 summary line" if named.method == "summary" else f"page {named.page}"
        copied = []
        for column in MODULE_FACTS:
            source = module.cells.get(column)
            if column in product.cells or column in product.na or source is None or source.method not in STATED:
                continue
            product.cells[column] = copy_cell(
                source, f"the module inside this product, named on {where} of {product.datasheet.file}")
            copied.append(column)
        if copied:
            issues.append(Issue("info", product.id, "copied from module datasheet",
                                f"{'; '.join(label(c) for c in copied)} taken from the {module.name} datasheet, the module this "
                                "datasheet names"))


def apply_compatibility(products: list[Product], issues: list[Issue], label) -> None:
    """Use the vendor's own compatibility statements.

    Pin-compatible modules must have the same connector (and, if form-factor compatible, the same
    size): a gap on one side is filled from the other, and a difference is a conflict. A kit whose
    carrier takes a set of modules must have the same connector as those modules.
    """
    for product in products:
        compat = compatibility(product.datasheet.summary)
        if compat is None:
            continue
        pairs = [(name, t) for name in compat.names for t in find_modules(products, name) if t is not product]
        if not pairs:
            issues.append(Issue("info", product.id, "compatibility",
                                f"says '{compat.snippet}', but no catalog module matches {', '.join(compat.names)}",
                                "1", "compatible_with"))
            continue
        columns = ["module_connector"]
        if compat.relation.startswith("form-factor"):
            columns.append("module_size_mm")
        agreed: list[str] = []
        for name, target in pairs:
            for column in columns:
                mine, theirs = product.cells.get(column), target.cells.get(column)
                if mine is not None and theirs is not None:
                    if same(mine.value, theirs.value):
                        agreed.append(target.name)
                    else:
                        issues.append(Issue("conflict", product.id, "compatibility",
                                            f"says '{compat.snippet}', but {label(column)} is '{mine.value}' here and "
                                            f"'{theirs.value}' for {target.name}", "1", column))
                    continue
                if mine is not None and mine.method in STATED and column not in target.na:
                    receiver, source = target, mine
                elif theirs is not None and theirs.method in STATED and column not in product.na:
                    receiver, source = product, theirs
                else:
                    continue
                receiver.cells[column] = copy_cell(
                    source, f"the {product.name} datasheet says it is {compat.relation} with {name}, "
                            f"matched to {target.name} by name")
                issues.append(Issue("info", receiver.id, "copied from compatible module",
                                    f"{label(column)} taken from the {source.file} datasheet: the {product.name} datasheet "
                                    f"says '{compat.snippet}' ('{name}' matched to {target.name} by name). "
                                    "Confirm with the vendor.", str(source.page or ""), column))
        if agreed:
            issues.append(Issue("info", product.id, "compatibility",
                                f"says '{compat.snippet}'; the module connector agrees with "
                                + ", ".join(dict.fromkeys(agreed))))


def family_architecture(products: list[Product], issues: list[Issue]) -> None:
    """GPU architecture is fixed for a module family (every Jetson Orin NX is Ampere). Fill it for
    products that give only the family, from a module of that family that states it."""
    by_family = defaultdict(list)
    for m in products:
        cell = m.cells.get("gpu_architecture")
        if m.category == "module" and m.get("module_family") and cell is not None and cell.method in STATED:
            by_family[m.get("module_family")].append(m)
    for product in products:
        family = product.get("module_family")
        modules = by_family.get(family, [])
        archs = {m.get("gpu_architecture") for m in modules}
        if "gpu_architecture" in product.cells or "gpu_architecture" in product.na or len(archs) != 1:
            continue
        source = modules[0]
        arch = archs.pop()
        product.cells["gpu_architecture"] = copy_cell(
            source.cells["gpu_architecture"],
            f"same module family: every {family} module in this catalog ({', '.join(m.name for m in modules)}) "
            f"has a {arch} GPU")
        issues.append(Issue("info", product.id, "copied from module family",
                            f"GPU architecture {arch} taken from the {source.name} datasheet: same module family "
                            f"({family}); the datasheet does not name the exact module", "", "gpu_architecture"))


def flag_performance_outliers(products: list[Product], issues: list[Issue]) -> None:
    """Flag a kit or system rated far above every module of the same GPU architecture."""
    best: dict[str, float] = {}
    for p in products:
        tops, arch = p.get("ai_perf_tops"), p.get("gpu_architecture")
        if p.category == "module" and tops and arch:
            best[arch] = max(best.get(arch, 0), tops)
    for p in products:
        tops, arch = p.get("ai_perf_tops"), p.get("gpu_architecture")
        if p.category == "module" or not tops or arch not in best or tops <= 2 * best[arch]:
            continue
        reason = ("The summary mentions dGPU support, so the figure probably includes an optional discrete GPU. "
                  if p.get("dgpu_support") else "")
        issues.append(Issue("warning", p.id, "unusually high AI performance",
                            f"{tops} TOPS is more than twice the best {arch} module in the catalog ({best[arch]} TOPS). "
                            f"{reason}Confirm before quoting it.", str(p.cells["ai_perf_tops"].page), "ai_perf_tops"))
