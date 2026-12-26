"""Ask the agent the 5 demo questions and save its answers for the Demo Pack.

    python -m agent.demo                                  # all five, to agent/demo_answers.md
    python -m agent.demo 3                                # only question 3, printed
    python -m agent.demo --model "Gemini Hydrogen (Medium)" --out answers.md

The questions, and what a correct answer contains, are in agent/demo_queries.md.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from .catalog import load_catalog
from .llm import BACKEND, SESSION, ModelError, ask, default_model, status, warm_up

HERE = Path(__file__).resolve().parent
QUERIES = HERE / "demo_queries.md"
ANSWERS = HERE / "demo_answers.md"
BACKEND_NAME = {"antigravity": "the Antigravity CLI", "ollama": "Ollama, on this computer"}


def demo_questions(path: Path = QUERIES) -> list[tuple[str, str]]:
    """[(heading, question)] from demo_queries.md: each '## N. ...' heading and its '> ' question."""
    out, heading = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.match(r"^## \d+\.", line):
            heading = line[3:].strip()
        elif heading and line.startswith("> "):
            out.append((heading, line[2:].strip()))
            heading = None
    return out


def describe(step: dict) -> str:
    args = ", ".join(f"{k}={v!r}" for k, v in step["arguments"].items())
    return f"{step['tool']}({args})"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m agent.demo")
    parser.add_argument("numbers", nargs="*", type=int, help="question numbers (default: all)")
    parser.add_argument("--backend", default=BACKEND, choices=list(BACKEND_NAME))
    parser.add_argument("--model", help="model name (default: the backend's default)")
    parser.add_argument("--out", type=Path, help=f"file to write (default: {ANSWERS.name} when all run)")
    args = parser.parse_args(argv)
    model = args.model or default_model(args.backend)

    problem = status(args.backend, model)
    if problem != "ok":
        print(problem, file=sys.stderr)
        return 2
    questions = demo_questions()
    chosen = args.numbers or list(range(1, len(questions) + 1))
    catalog = load_catalog()
    failed = 0
    if args.backend == "antigravity" and SESSION:
        try:  # all questions then go through one open session
            print(f"Antigravity session started in {warm_up(model, args.backend)} s.", flush=True)
        except ModelError as error:
            print(f"Could not start the Antigravity session yet: {error}", file=sys.stderr, flush=True)
    parts = [f"# Demo answers\n\nRecorded {date.today().isoformat()} with {model} through "
             f"{BACKEND_NAME[args.backend]}. Each answer is the agent's own text, unedited. What a correct "
             "answer contains is in demo_queries.md.\n"]
    for n in chosen:
        heading, question = questions[n - 1]
        print(f"[{n}/{len(questions)}] {question}", flush=True)
        try:
            answer = ask(question, catalog=catalog, backend=args.backend, model=model)
        except ModelError as error:  # record it and go on with the other questions
            print(f"    failed: {error}", file=sys.stderr, flush=True)
            failed += 1
            parts.append(f"## {heading}\n\n> {question}\n\n*No answer: {error}*\n")
            continue
        steps = "; ".join(describe(s) for s in answer.steps) or "none"
        print(f"    {answer.seconds} s, tools: {steps}", flush=True)
        parts.append(f"## {heading}\n\n> {question}\n\n{answer.text}\n\n"
                     f"*Lookups: {steps}. Time: {answer.seconds} s.*\n")
    out = args.out or (ANSWERS if len(chosen) == len(questions) else None)
    if out:
        out.write_text("\n".join(parts), encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print("\n".join(parts[1:]))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
