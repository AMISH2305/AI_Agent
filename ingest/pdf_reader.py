"""Read one datasheet PDF: its title, summary line and spec-table rows, each with page and position.

Uses only the PDF's own text layer (pdfplumber, MIT licence). No OCR, no images, no model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

HEADER = ["spec type", "attribute", "value"]
# Fallback when a page has no ruled table: rebuild columns from text alignment.
TEXT_TABLE = {"vertical_strategy": "text", "horizontal_strategy": "text"}


@dataclass
class SpecRow:
    section: str  # "Spec type" column, e.g. Power
    label: str  # "Attribute" column, e.g. Power Envelope
    value: str  # "Value" column, e.g. 15–40 W
    page: int  # 1-based page number, as a PDF viewer shows it
    bbox: tuple  # value cell (x0, top, x1, bottom) in PDF points, origin top-left
    method: str  # "ruled table" or "text alignment"


@dataclass
class Datasheet:
    path: Path
    pages: int
    meta_title: str
    title: str
    summary: str
    rows: list[SpecRow]
    page_text: dict[int, str]
    notes: list[str] = field(default_factory=list)

    @property
    def file(self) -> str:
        return self.path.name


def _join(text: str | None) -> str:
    """Join a cell's wrapped lines: 'Max AI Performance, Super mode\\n(TOPS)' -> one line."""
    return " ".join((text or "").split())


def read_datasheet(path: str | Path) -> Datasheet:
    path = Path(path)
    with pdfplumber.open(path) as pdf:
        meta_title = _join((pdf.metadata or {}).get("Title", ""))
        title, summary = _title_and_summary(pdf.pages[0])
        rows: list[SpecRow] = []
        page_text: dict[int, str] = {}
        notes: list[str] = []
        for page_no, page in enumerate(pdf.pages, start=1):
            page_text[page_no] = page.extract_text() or ""
            tables, method = page.find_tables(), "ruled table"
            if not tables:
                tables, method = page.find_tables(TEXT_TABLE), "text alignment"
                if tables:
                    notes.append(f"page {page_no}: no ruled table, rows rebuilt from text alignment")
            for table in tables:
                rows.extend(_table_rows(table, page_no, method, notes))
        return Datasheet(path, len(pdf.pages), meta_title, title, summary, rows, page_text, notes)


def problem(ds: Datasheet) -> str | None:
    """Why rules cannot read this datasheet, or None. Stops a scan or an unknown layout from
    quietly becoming a row of "not stated"."""
    if not any(text.strip() for text in ds.page_text.values()):
        return "has no text layer, probably a scan: it needs OCR or a person"
    if not ds.rows:
        return "has text but no spec table the reader recognises: its layout needs a new reader rule"
    return None


def _table_rows(table, page_no: int, method: str, notes: list[str]) -> list[SpecRow]:
    out = []
    for cells, row in zip(table.extract(), table.rows):
        texts = [_join(c) for c in cells]
        if not any(texts) or [t.lower() for t in texts[:3]] == HEADER:
            continue  # empty row, or the header repeated at the top of each page
        if len(texts) == 3:
            section, label, value = texts
            bbox = row.cells[2]
        elif len(texts) == 2:
            section, (label, value) = "", texts
            bbox = row.cells[1]
        else:
            notes.append(f"page {page_no}: skipped a row with {len(texts)} columns: {texts}")
            continue
        if not label or not value:
            notes.append(f"page {page_no}: skipped a row with an empty label or value: {texts}")
            continue
        box = tuple(round(v, 1) for v in bbox) if bbox else ()
        out.append(SpecRow(section, label, value, page_no, box, method))
    return out


def _title_and_summary(page) -> tuple[str, str]:
    """Title = the line(s) in the largest font. Summary = the lines after it, up to the next heading."""
    lines = page.extract_text_lines(return_chars=True)
    if not lines:
        return "", ""
    sizes = [max(ch["size"] for ch in line["chars"]) for line in lines]
    biggest = max(sizes)
    title_idx = [i for i, size in enumerate(sizes) if abs(size - biggest) < 0.5]
    title = " ".join(lines[i]["text"].strip() for i in title_idx)

    summary_lines: list[str] = []
    body_size = None
    for line, size in zip(lines[title_idx[-1] + 1 :], sizes[title_idx[-1] + 1 :]):
        text = line["text"].strip()
        if text.lower() == "specifications":
            break
        if body_size is None:
            body_size = size
        elif abs(size - body_size) > 0.5:
            break  # a heading or the table started
        summary_lines.append(text)
    return title, _join(" ".join(summary_lines))
