"""Flag numbers in the agent's answers that the cited datasheet page does not hold.

    python -m agent.check_citations                 # checks agent/demo_answers.md
    python -m agent.check_citations answers.md ...

For each citation such as [Vecow_EAC_2100_datasheet.pdf p.2], it takes the clause just before it
and checks every number in that clause against the catalog values recorded for that file and page
(the workbook's Sources sheet). It is a review aid, not a verdict: ratios the model worked out
("2.2x") and numbers the customer gave ("24 V supply") are flagged too, for a person to wave through.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl

from .catalog import WORKBOOK

CITE = re.compile(r"\[([^\[\]]*?\.pdf)(?: p\.(\d+))?[^\[\]]*\]")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")


def values_by_page(workbook: Path = WORKBOOK) -> dict[tuple[str, int], set[float]]:
    """(datasheet file, page) -> every number in the values and printed text from that page."""
    wb = openpyxl.load_workbook(workbook, read_only=True)
    known: dict[tuple[str, int], set[float]] = {}
    for row in wb["Sources"].iter_rows(min_row=2, values_only=True):
        value, printed, datasheet, page = row[4], row[6], row[8], row[9]
        if datasheet:
            bucket = known.setdefault((datasheet, page or 1), set())
            for text in (value, printed):
                bucket.update(float(n) for n in NUMBER.findall(str(text).replace("−", "-")))
    wb.close()
    return known


def check(text: str, known: dict) -> list[str]:
    problems = []
    for line in text.splitlines():
        start = 0
        for match in CITE.finditer(line):
            clause = re.split(r"[|;]|\. ", line[start:match.start()])[-1]
            start = match.end()
            file, page = match.group(1), int(match.group(2) or 1)
            values = known.get((file, page))
            if values is None:
                problems.append(f"no catalog values for {file} p.{page}")
                continue
            for number in NUMBER.findall(clause.replace("−", "-")):
                if float(number) not in values:
                    problems.append(f"{number} is not on {file} p.{page}: ...{clause.strip()[-80:]}")
    return problems


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or [Path(__file__).resolve().parent / "demo_answers.md"]
    known = values_by_page()
    total = 0
    for path in paths:
        problems = check(path.read_text(encoding="utf-8"), known)
        total += len(problems)
        print(f"{path.name}: {len(problems)} to review")
        for problem in problems:
            print(f"  - {problem}")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
