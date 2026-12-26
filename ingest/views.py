"""What a person or the agent sees: display text for values and the Quick view table.

The workbook and the agent's Markdown file both build from these functions, so they always show
the same values.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model import METADATA, OTHER, RULE, SUMMARY, Cell, Product

NA = "N/A"
NOT_STATED = "not stated"

KIND = {
    "System-on-Module": "Module",
    "Developer Kit": "Developer kit",
    "Board Kit": "Board kit",
    "Carrier Board + Module": "Carrier board + module",
    "Edge AI System": "Edge AI system",
}


def plural(n: int, word: str) -> str:
    """'1 conflict', '3 warnings'."""
    return f"{n} {word}" + ("" if n == 1 else "s")


def display(value):
    """Value as shown in a cell: Yes/No for booleans, numbers unchanged."""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return value


def fmt(value) -> str:
    """Value as text: 204.8, 1792, Yes."""
    value = display(value)
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def cell_text(product: Product, column: str):
    """A catalog cell: its value, 'N/A' (does not apply) or 'not stated' (applies, not given)."""
    state = product.state(column)
    if state == "value":
        return display(product.cells[column].value)
    return NA if state == "na" else NOT_STATED


def provenance(cell: Cell) -> str:
    """Where a value came from, in words: shown as a cell note in the workbook."""
    if cell.method == "table":
        return f"{cell.file}, page {cell.page}\n{cell.label}: {cell.raw}"
    if cell.method == SUMMARY:
        return f"{cell.file}, page {cell.page}, summary line:\n\"{cell.raw}\""
    if cell.method == "title":
        return f"{cell.file}, page {cell.page}: datasheet title"
    if cell.method == METADATA:
        printed = f"\nThe name is also printed on page {cell.page}." if cell.page else ""
        return f"{cell.file}: PDF title metadata\n\"{cell.raw}\"{printed}"
    if cell.method == OTHER:
        printed = f"{cell.label}: {cell.raw}" if cell.label != "summary line" else f"summary line: \"{cell.raw}\""
        return f"From another datasheet: {cell.file}, page {cell.page}\n{printed}\nWhy: {cell.note}"
    where = f"\n{cell.file}" + (f", page {cell.page}" if cell.page else "")
    return f"Derived ({cell.method}): {cell.note or cell.raw}{where}"


def cite(cell: Cell) -> str:
    """Short source for the agent file: [file p.N] and how the value was obtained."""
    if cell.method == "table":
        return f"[{cell.file} p.{cell.page}]"
    if cell.method == SUMMARY:
        return f"[{cell.file} p.{cell.page}, summary line]"
    if cell.method == METADATA:
        return f"[{cell.file} p.{cell.page}, PDF metadata]" if cell.page else f"[{cell.file}, PDF metadata]"
    if cell.method == "title":
        return f"[{cell.file} p.{cell.page}, title]"
    if cell.method == OTHER:
        return f"[{cell.file} p.{cell.page}; {cell.note}]"
    return f"(derived: {cell.note or cell.raw})"


# ----------------------------------------------------------------------------- Quick view

@dataclass
class ViewCell:
    value: object  # what is shown: a number, text, 'N/A' or 'not stated'
    state: str  # value, na or not stated
    sources: list = field(default_factory=list)  # (column, Cell) pairs the value was built from


def _single(product: Product, column: str) -> ViewCell:
    state = product.state(column)
    if state != "value":
        return ViewCell(cell_text(product, column), state)
    return ViewCell(display(product.cells[column].value), state, [(column, product.cells[column])])


def _composite(product: Product, columns: list[str], text) -> ViewCell:
    """A cell built from several columns. text(values) returns the display text, or None."""
    states = [product.state(c) for c in columns]
    if all(s == "na" for s in states):
        return ViewCell(NA, "na")
    values = {c: product.get(c) for c in columns}
    shown = text(values)
    if shown is None:
        return ViewCell(NOT_STATED, "not stated")
    return ViewCell(shown, "value", [(c, product.cells[c]) for c in columns if c in product.cells])


def _range(low, high, joiner="–"):
    if low is None or high is None:
        return None
    return f"{fmt(low)}{joiner}{fmt(high)}"


def _power(v):
    base = _range(v["power_min_w"], v["power_max_w"])
    super_ = _range(v["power_super_min_w"], v["power_super_max_w"])
    total = v["max_power_consumption_w"]
    parts = []
    if base:
        parts.append(base)
    if super_:
        parts.append(f"Super {super_}")
    if total is not None:
        parts.append(f"max {fmt(total)}")
    return ", ".join(parts) or None


def _ethernet(v):
    ports, cages, speed = v["ethernet_ports"], v["sfp_qsfp_ports"], v["max_ethernet_speed_gbps"]
    parts = []
    if ports is not None:
        parts.append(f"{ports} port" + ("s" if ports != 1 else ""))
    if cages:
        parts.append(f"{cages} SFP/QSFP")
    text = " + ".join(parts)
    if speed is not None:
        text = f"{text}, up to {fmt(speed)} Gb/s" if text else f"up to {fmt(speed)} Gb/s"
    return text or None


def _temperature(v):
    text = _range(v["operating_temp_min_c"], v["operating_temp_max_c"], " to ")
    note = v["operating_temp_note"]
    return f"{text} ({str(note).lower()})" if text and note else text


def _cameras(v):
    parts = []
    if v["mipi_csi_camera_inputs"]:
        parts.append(f"{v['mipi_csi_camera_inputs']} MIPI CSI-2")
    if v["gmsl_camera_inputs"]:
        parts.append(f"{v['gmsl_camera_inputs']} GMSL")
    return ", ".join(parts) or None


def _status(v):
    status, until = v["lifecycle_status"], v["lifecycle_until"]
    if status and until:
        return f"{status} (until {until})"
    if status:
        return status
    return f"until {until}" if until else None


QUICK_VIEW = [
    # (header, width, how to build the cell)
    ("Product", 44, lambda p: ViewCell(f"{p.get('manufacturer', '')} {p.name}".strip(), "value",
                                       [(c, p.cells[c]) for c in ("manufacturer", "product_name") if c in p.cells])),
    ("Kind", 20, lambda p: ViewCell(KIND.get(p.get("product_type"), p.get("product_type")), "value",
                                    [("product_type", p.cells["product_type"])])),
    ("Module family / module inside", 26,
     lambda p: _single(p, "built_on_module") if "built_on_module" in p.cells else _single(p, "module_family")),
    ("AI speed (TOPS)", 11, lambda p: _single(p, "ai_perf_tops")),
    ("AI speed, Super mode (TOPS)", 13, lambda p: _single(p, "ai_perf_tops_super")),
    ("FP4 AI speed (TFLOPS)", 12, lambda p: _single(p, "fp4_tflops")),
    ("AI figure basis", 22, lambda p: _single(p, "ai_perf_basis")),
    ("Memory (GB)", 10, lambda p: _single(p, "memory_gb")),
    ("Power (W)", 24, lambda p: _composite(p, ["power_min_w", "power_max_w", "power_super_min_w", "power_super_max_w",
                                               "max_power_consumption_w"], _power)),
    ("Power input (V)", 12, lambda p: _composite(p, ["input_voltage_min_v", "input_voltage_max_v"],
                                                 lambda v: _range(v["input_voltage_min_v"], v["input_voltage_max_v"]))),
    ("Operating temp (°C)", 30, lambda p: _composite(p, ["operating_temp_min_c", "operating_temp_max_c",
                                                         "operating_temp_note"], _temperature)),
    ("Ethernet", 28, lambda p: _composite(p, ["ethernet_ports", "sfp_qsfp_ports", "max_ethernet_speed_gbps"], _ethernet)),
    ("Cameras", 18, lambda p: _composite(p, ["mipi_csi_camera_inputs", "gmsl_camera_inputs"], _cameras)),
    ("IP rating", 9, lambda p: _single(p, "ip_rating")),
    ("Status", 16, lambda p: _composite(p, ["lifecycle_status", "lifecycle_until"], _status)),
    ("Datasheet", 50, lambda p: ViewCell(p.datasheet.file, "value", [("datasheet", p.cells["datasheet"])])),
]


def quick_view(product: Product) -> list[ViewCell]:
    return [build(product) for _, _, build in QUICK_VIEW]


def weakest_method(sources) -> str:
    """The least direct way any part of a cell was obtained, for its colour."""
    methods = {cell.method for _, cell in sources}
    return next((m for m in (OTHER, SUMMARY, RULE) if m in methods), "table")
