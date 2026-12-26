"""Bad input files: the run names each one and stops, instead of writing a near-empty row.

A scanned PDF (no text layer), a PDF with text but no spec table, and a damaged file are made
here, so these tests need no real datasheets, apart from the --skip-bad one.
"""

import shutil

import openpyxl

from ingest.__main__ import find_pdfs, main


def _pdf(content: bytes = b"") -> bytes:
    """A valid one-page PDF. With content, the page draws it using Helvetica."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


SCAN = _pdf()  # a page with nothing on it, like a scan with no text layer
TEXT_ONLY = _pdf(b"BT /F1 24 Tf 72 700 Td (Jetson module overview) Tj ET")


def _run(folder, tmp_path, *extra):
    out, md = tmp_path / "out" / "catalog.xlsx", tmp_path / "out" / "agent.md"
    code = main([str(folder), "--out", str(out), "--agent-md", str(md), *extra])
    return code, out, md


def test_a_scan_stops_the_run_and_is_named(tmp_path, capsys):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / "scanned.pdf").write_bytes(SCAN)
    code, out, md = _run(folder, tmp_path)
    err = capsys.readouterr().err
    assert code == 1
    assert "scanned.pdf" in err and "no text layer" in err and "Nothing was written" in err
    assert not out.exists() and not md.exists()


def test_text_without_a_spec_table_is_named(tmp_path, capsys):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / "brochure.pdf").write_bytes(TEXT_ONLY)
    code, _, _ = _run(folder, tmp_path)
    err = capsys.readouterr().err
    assert code == 1 and "brochure.pdf" in err and "no spec table" in err


def test_a_damaged_file_is_named_not_a_traceback(tmp_path, capsys):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    (folder / "damaged.pdf").write_bytes(b"this is not a PDF")
    code, _, _ = _run(folder, tmp_path)
    err = capsys.readouterr().err
    assert code == 1 and "damaged.pdf" in err and "could not be opened" in err


def test_upper_case_extensions_are_found(tmp_path):
    (tmp_path / "A.PDF").write_bytes(SCAN)
    (tmp_path / "b.pdf").write_bytes(SCAN)
    (tmp_path / "notes.txt").write_text("not a datasheet")
    assert [p.name for p in find_pdfs(tmp_path)] == ["A.PDF", "b.pdf"]


def test_skip_bad_writes_the_rest_and_lists_what_it_left_out(pdf_dir, tmp_path, capsys):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    shutil.copy(sorted(pdf_dir.glob("*.pdf"))[0], folder)
    (folder / "SCANNED.PDF").write_bytes(SCAN)
    code, out, md = _run(folder, tmp_path, "--skip-bad")
    assert code == 0, capsys.readouterr().err
    review = [row for row in openpyxl.load_workbook(out)["Review"].iter_rows(values_only=True)]
    assert any(row[2] == "datasheet left out" and "SCANNED.PDF" in row[4] for row in review)
    assert "SCANNED.PDF" in md.read_text()
    assert len(list(openpyxl.load_workbook(out)["Catalog"].iter_rows(min_row=2))) == 1
