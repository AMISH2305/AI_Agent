"""One run writes the workbook and the agent's Markdown file, and the two hold the same values.

The agent is given catalog_for_agent.md, so every value a person sees in the workbook must be in it
under the same column heading with the same text; specs a datasheet does not state must be listed
as not stated; specs that do not apply must be left out.
"""

import re

import pytest
from openpyxl import load_workbook

from ingest.__main__ import main
from ingest.views import NA, NOT_STATED, QUICK_VIEW, fmt


@pytest.fixture(scope="module")
def outputs(pdf_dir, tmp_path_factory):
    folder = tmp_path_factory.mktemp("run")
    xlsx, md = folder / "catalog.xlsx", folder / "catalog_for_agent.md"
    assert main([str(pdf_dir), "--out", str(xlsx), "--agent-md", str(md)]) == 0
    return load_workbook(xlsx), md.read_text(encoding="utf-8")


def catalog_rows(wb):
    ws = wb["Catalog"]
    header = [c.value for c in ws[1]]
    return header, [dict(zip(header, row)) for row in ws.iter_rows(min_row=2, values_only=True)]


def section(md, product_id):
    """The agent file's section for one product: from its heading to the next heading."""
    at = md.index(f"\n- Product ID: {product_id}\n")
    start = md.rindex("\n## ", 0, at)
    end = md.find("\n## ", at)
    return md[start:end]


def test_sheets_in_reading_order(outputs):
    wb, _ = outputs
    assert wb.sheetnames == ["Quick view", "Catalog", "Review", "Sources", "Fields", "Datasheets", "About"]
    assert wb.active.title == "Quick view"


def test_catalog_has_plain_headings_and_no_empty_cells(outputs, catalog):
    wb, _ = outputs
    header, rows = catalog_rows(wb)
    schema = catalog.schema
    assert header == [schema.field_for(c).column_label(c) for c in schema.catalog_columns()]
    assert header[:3] == ["Product name", "Manufacturer", "Product ID"]  # what a person looks for comes first
    assert len(rows) == len(catalog.products) == 20
    for row in rows:
        for label, value in row.items():
            assert value not in (None, ""), (row["Product ID"], label)  # a value, "not stated" or "N/A"


def test_agent_file_holds_exactly_the_catalog_values(outputs):
    wb, md = outputs
    _, rows = catalog_rows(wb)
    for row in rows:
        text = section(md, row["Product ID"])
        specs, rest = text.split("\nNot stated in this datasheet: ")
        listed = rest.split("\n")[0].rstrip(".")
        not_stated = set() if listed == "nothing" else set(listed.split("; "))
        values = 0
        for label, value in row.items():
            line = re.compile(rf"^- {re.escape(label)}: ", re.M)
            if value == NA:
                assert not line.search(specs), (row["Product ID"], label)
                assert label not in not_stated
            elif value == NOT_STATED:
                assert label in not_stated and not line.search(specs), (row["Product ID"], label)
            else:
                values += 1
                exact = rf"^- {re.escape(label)}: {re.escape(fmt(value))}(?: \[.*\]| \(derived: .*\))?$"
                assert re.search(exact, specs, re.M), (row["Product ID"], label, value)
        assert len(re.findall(r"^- ", specs, re.M)) == values  # no spec in the agent file that is not in the workbook
        assert len(not_stated) == sum(1 for v in row.values() if v == NOT_STATED)


def test_quick_view_is_the_same_in_both_files(outputs):
    wb, md = outputs
    ws = wb["Quick view"]
    assert [c.value for c in ws[3]] == [name for name, _, _ in QUICK_VIEW]
    sheet = [[fmt(v) for v in row] for row in ws.iter_rows(min_row=4, values_only=True)]
    assert len(sheet) == 20 and not any("|" in v for row in sheet for v in row)
    lines = md[md.index("\n## Quick view\n"):].splitlines()
    assert lines[3] == "| " + " | ".join(name for name, _, _ in QUICK_VIEW) + " |"
    table = [line[2:-2].split(" | ") for line in lines[5:5 + len(sheet)]]
    assert table == sheet


def test_cells_show_where_values_came_from(outputs):
    wb, _ = outputs
    ws = wb["Catalog"]
    header = [c.value for c in ws[1]]
    id_column = header.index("Product ID") + 1
    rows = {ws.cell(row=r, column=id_column).value: r for r in range(2, ws.max_row + 1)}

    def cell(product_id, label):
        return ws.cell(row=rows[product_id], column=header.index(label) + 1)

    tops = cell("neousys-nru-120s", "AI performance, base (TOPS)")
    assert "Neousys_NRU_120S_datasheet.pdf, page 2" in tops.comment.text and "REVIEW:" in tops.comment.text
    assert tops.fill.fgColor.rgb.endswith("F8CBAD")  # flagged: conflicts with its module's datasheet
    copied = cell("neousys-nru-120s", "GPU architecture")
    assert copied.font.color.rgb.endswith("7030A0")  # purple: from another datasheet
    assert "NVIDIA_Jetson_AGX_Xavier_32GB_datasheet.pdf" in copied.comment.text
    blank = cell("neousys-nru-120s", "IP rating")
    assert blank.value == NOT_STATED and blank.font.italic
    assert cell("nvidia-jetson-tx2", "Lifecycle status").font.color.rgb.endswith("C00000")  # EOL in red


def test_sources_sheet_has_a_page_for_every_printed_value(outputs):
    wb, _ = outputs
    ws = wb["Sources"]
    columns = [c.value for c in ws[1]]
    page, method, note = columns.index("page"), columns.index("method"), columns.index("note")
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[method] in ("table", "summary", "other datasheet"):
            assert row[page], row
        if row[method] == "other datasheet":
            assert row[note], row
