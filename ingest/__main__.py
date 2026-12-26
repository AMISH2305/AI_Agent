"""Command line: turn a folder of datasheet PDFs into one Excel catalog in a single run.

    python -m ingest path/to/datasheets --out output/nvidia_marketplace_catalog.xlsx

The same run writes the Markdown copy the agent is given. No LLM or AI model is called anywhere
in this package.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from .agent_export import write_agent_markdown
from .build import build_catalog
from .excel import write_workbook
from .model import LINK, METADATA, OTHER, RULE, SUMMARY, Issue
from .pdf_reader import Datasheet, problem, read_datasheet
from .schema import load_schema
from .views import plural


def find_pdfs(folder: Path) -> list[Path]:
    """Every PDF in the folder, whatever the case of its extension (.pdf or .PDF)."""
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")


def read_all(pdfs: list[Path]) -> tuple[list[Datasheet], list[tuple[str, str]]]:
    """Read every PDF. Returns the readable datasheets, and (file, reason) for the rest."""
    datasheets, problems = [], []
    for pdf in pdfs:
        try:
            ds = read_datasheet(pdf)
        except Exception as error:  # damaged or encrypted: name the file instead of stopping on a traceback
            problems.append((pdf.name, f"could not be opened ({type(error).__name__}: {error})"[:300]))
            continue
        why = problem(ds)
        if why:
            problems.append((pdf.name, why))
        else:
            datasheets.append(ds)
    return datasheets, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ingest", description=__doc__.splitlines()[0])
    parser.add_argument("pdf_dir", nargs="?", default="datasheets", help="folder of datasheet PDFs (default: datasheets)")
    parser.add_argument("--out", default="output/nvidia_marketplace_catalog.xlsx", help="Excel file to write")
    parser.add_argument("--agent-md", default="output/catalog_for_agent.md",
                        help="Markdown copy for the agent, with a source on every value")
    parser.add_argument("--skip-bad", action="store_true",
                        help="leave out PDFs that cannot be read, list them in the Review sheet, and write the rest")
    args = parser.parse_args(argv)

    folder = Path(args.pdf_dir)
    pdfs = find_pdfs(folder) if folder.is_dir() else []
    if not pdfs:
        print(f"No PDF files found in {args.pdf_dir}", file=sys.stderr)
        return 2

    schema = load_schema()
    datasheets, problems = read_all(pdfs)
    for name, why in problems:
        print(f"Cannot read {name}: it {why}.", file=sys.stderr)
    if problems and not args.skip_bad:
        print("Nothing was written. Fix or remove these files, or re-run with --skip-bad to leave them out.",
              file=sys.stderr)
        return 1
    if not datasheets:
        print("None of the PDFs could be read. Nothing was written.", file=sys.stderr)
        return 1
    catalog = build_catalog(datasheets, schema)
    catalog.issues[:0] = [Issue("warning", "(catalog)", "datasheet left out", f"{name} {why}")
                          for name, why in problems]
    out, agent_md = Path(args.out), Path(args.agent_md)
    write_workbook(catalog, out)
    write_agent_markdown(catalog, agent_md, out.name)

    products = catalog.products
    columns = schema.catalog_columns()
    kinds = Counter(p.category for p in products)
    states = Counter(p.state(c) for p in products for c in columns)
    methods = Counter(c.method for p in products for c in p.cells.values())
    claims = sum((p.claims for p in products), Counter())
    severities = Counter(i.severity for i in catalog.issues)
    rows = sum(len(ds.rows) for ds in datasheets)
    unmapped = sum(len(p.unmapped) for p in products)
    checked = sum(1 for p in products for c in p.cells.values() if c.number_check == "ok")
    counted = sum(1 for p in products for c in p.cells.values() if c.number_check == "counted")
    failed = sum(1 for p in products for c in p.cells.values() if c.number_check == "mismatch")
    left_out = f", left out {plural(len(problems), 'unreadable PDF')}" if problems else ""
    print(f"Read {len(datasheets)} PDFs{left_out}, {rows} spec-table rows ({unmapped} with labels not in the schema).")
    print(f"Products: {len(products)} ({kinds['module']} modules, {kinds['kit']} kits, {kinds['system']} systems).")
    print(f"Catalog cells: {sum(states.values())} ({states['value']} with a value, {states['not stated']} not stated, "
          f"{states['na']} not applicable).")
    print(f"Values: {methods['table']} from spec tables, {methods[SUMMARY]} from summary lines, "
          f"{methods['title'] + methods[METADATA]} from titles and PDF properties, {methods[OTHER]} from another "
          f"datasheet, {methods[RULE] + methods[LINK]} worked out by a rule.")
    print(f"Summary-line claims: {claims['filled']} filled a gap, {claims['matched']} agree with the table, "
          f"{claims['mismatch']} disagree, {claims['unchecked']} could not be checked.")
    print(f"Number check: {checked} numbers re-found in the printed text, {counted} counted from the words "
          f"('5GbE RJ45' is 1 port), {failed} not found.")
    print(f"Review: {plural(severities['conflict'], 'conflict')}, {plural(severities['warning'], 'warning')}, "
          f"{plural(severities['info'], 'note')}.")
    print(f"Wrote {out} and {agent_md} (same run, same values).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
