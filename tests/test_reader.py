"""An independent check of the PDF reader: every spec-table row it returns is printed on its page,
label then value, in the page's plain text.

The reader finds rows from the table layout; this test reads the same page as plain text instead,
so a value attached to the wrong label, or text the reader made up, fails here.
"""

import re

import pdfplumber

from ingest.pdf_reader import read_datasheet


def _printed(page_text: str, row) -> bool:
    words = row.label.split()
    orders = [row.section.split() + words + row.value.split()]
    # A long label can wrap: its last words are then printed on the next line, after the value.
    orders += [row.section.split() + words[:k] + row.value.split() + words[k:] for k in range(1, len(words))]
    return any(re.search(r"\s+".join(re.escape(t) for t in order), page_text) for order in orders)


def test_every_row_is_printed_label_then_value(pdf_dir):
    missing, rows = [], 0
    for pdf in sorted(pdf_dir.glob("*.pdf")):
        ds = read_datasheet(pdf)
        with pdfplumber.open(pdf) as doc:
            pages = {i: " ".join((p.extract_text() or "").split()) for i, p in enumerate(doc.pages, start=1)}
        for row in ds.rows:
            rows += 1
            if not _printed(pages.get(row.page, ""), row):
                missing.append(f"{ds.file} p{row.page}: {row.section} | {row.label} | {row.value}")
    assert rows == 466
    assert not missing, "\n".join(missing)


def test_title_and_summary_are_printed_on_page_one(pdf_dir):
    for pdf in sorted(pdf_dir.glob("*.pdf")):
        ds = read_datasheet(pdf)
        with pdfplumber.open(pdf) as doc:
            first = " ".join((doc.pages[0].extract_text() or "").split())
        assert first.startswith(ds.title), ds.file
        assert " ".join(ds.summary.split()) in first, ds.file
