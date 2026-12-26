"""Load the catalog the pipeline wrote, for the agent's tools.

Reads only the two files in output/ that `python -m ingest` writes in one run:
- the Excel workbook, for typed values (numbers, ranges) and the datasheet page behind each one;
- catalog_for_agent.md, for each product's section as the agent should quote it, and the overview
  (rules for comparing products, known data problems, quick view) that goes into the agent's instructions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl

from ingest.build import CATEGORY_OF_TYPE

REPO = Path(__file__).resolve().parent.parent
WORKBOOK = REPO / "output" / "nvidia_marketplace_catalog.xlsx"
AGENT_MD = REPO / "output" / "catalog_for_agent.md"
NOT_STATED, NA = "not stated", "N/A"
OVERVIEW_SECTIONS = ["Rules for comparing products", "Known data problems", "Quick view"]


@dataclass
class Product:
    id: str
    name: str  # manufacturer and product name, as the agent file heads the product's section
    kind: str  # module, kit or system
    values: dict  # column id -> value, "not stated" or "N/A"
    labels: dict  # column id -> Catalog heading
    sources: dict  # column id -> "file p.N"
    section: str = ""  # the product's section of catalog_for_agent.md

    def get(self, column: str):
        return self.values.get(column, NOT_STATED)

    def cite(self, column: str) -> str:
        return f" [{self.sources[column]}]" if column in self.sources else ""


@dataclass
class Catalog:
    products: list[Product]
    overview: str  # rules, known problems and quick view, from catalog_for_agent.md
    sections: dict = field(default_factory=dict)  # heading -> text, every section of the agent file


def load_catalog(workbook: Path = WORKBOOK, agent_md: Path = AGENT_MD) -> Catalog:
    wb = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    column_of = {label: column for column, label, *_ in wb["Fields"].iter_rows(min_row=2, values_only=True)}

    sources: dict[tuple, str] = {}
    for row in wb["Sources"].iter_rows(min_row=2, values_only=True):
        product_id, column, datasheet, page = row[0], row[2], row[8], row[9]
        if datasheet:
            sources[(product_id, column)] = f"{datasheet} p.{page}" if page else datasheet

    rows = list(wb["Catalog"].iter_rows(values_only=True))
    wb.close()
    columns = [column_of.get(label, label) for label in rows[0]]
    labels = dict(zip(columns, rows[0]))

    sections = _sections(agent_md.read_text(encoding="utf-8"))
    products = []
    for row in rows[1:]:
        values = dict(zip(columns, row))
        name = f"{values['manufacturer']} {values['product_name']}"
        product = Product(
            id=values["product_id"],
            name=name,
            kind=CATEGORY_OF_TYPE.get(values["product_type"], "system"),
            values=values,
            labels=labels,
            sources={c: s for (pid, c), s in sources.items() if pid == values["product_id"]},
            section=sections.get(name, ""),
        )
        products.append(product)

    overview = "\n\n".join(f"## {title}\n\n{sections[title]}" for title in OVERVIEW_SECTIONS if title in sections)
    return Catalog(products, overview, sections)


def _sections(markdown: str) -> dict[str, str]:
    """Split the agent file on its '## ' headings: heading -> body."""
    parts = re.split(r"^## (.+)$", markdown, flags=re.M)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
