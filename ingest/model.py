"""The catalog's data types: a Cell holds one value and where it came from."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from .pdf_reader import Datasheet
from .schema import Schema

# How a value was obtained. Shown in the Sources sheet and as the colour of each catalog cell.
TABLE = "table"  # this product's spec table
SUMMARY = "summary"  # the summary line under this product's title
TITLE = "title"  # this product's datasheet title
METADATA = "metadata"  # the PDF's title metadata
OTHER = "other datasheet"  # another datasheet in the set (the module inside, a pin-compatible module, ...)
RULE = "rule"  # worked out by a stated rule (product ID, product type, inferred module)
LINK = "link"  # pointer to another catalog row


@dataclass
class Cell:
    value: object
    method: str  # one of the constants above
    file: str  # datasheet the value was read from
    page: int | None = None
    label: str = ""  # datasheet label as printed, or what the value is
    raw: str = ""  # the text the value was read from, as printed
    section: str = ""
    bbox: tuple = ()
    number_check: str = ""  # "ok" when every parsed number is printed in the source text
    note: str = ""  # why a derived or copied value is there


@dataclass
class Issue:
    severity: str  # conflict, warning or info
    product_id: str
    check: str
    detail: str
    pages: str = ""
    column: str = ""


@dataclass
class Product:
    datasheet: Datasheet
    category: str = "system"  # module, kit or system
    cells: dict = field(default_factory=dict)  # column -> Cell
    na: set = field(default_factory=set)  # columns that do not apply to this kind of product
    unmapped: list = field(default_factory=list)  # spec rows whose label is not in the schema
    claims: Counter = field(default_factory=Counter)  # summary-line claims: filled, matched, mismatched, unchecked

    @property
    def id(self) -> str:
        return self.cells["product_id"].value

    @property
    def name(self) -> str:
        return self.cells["product_name"].value

    def get(self, column: str, default=None):
        cell = self.cells.get(column)
        return default if cell is None else cell.value

    def state(self, column: str) -> str:
        """'value', 'na' (does not apply to this kind of product) or 'not stated' (applies, not given)."""
        if column in self.cells:
            return "value"
        return "na" if column in self.na else "not stated"


@dataclass
class Catalog:
    schema: Schema
    products: list[Product]
    issues: list[Issue]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def same(a, b) -> bool:
    """Equal numbers (within rounding) or equal text (ignoring case)."""
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) < 1e-6
    return str(a).strip().lower() == str(b).strip().lower()


def copy_cell(source: Cell, note: str) -> Cell:
    """A value taken from another datasheet keeps that datasheet's file, page and printed text."""
    return Cell(source.value, OTHER, source.file, source.page, source.label, source.raw, source.section,
                source.bbox, source.number_check, note)
