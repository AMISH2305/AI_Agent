"""The open Antigravity session, tested with a stand-in CLI that speaks the same message format.

One CLI process takes every question, so the CLI starts once. The guard rails stay: the session runs
in an empty folder with the CLI's tools refused, and a step that tried a tool or left a file behind
gives the refusal and closes the session, so the next question starts clean.
"""

import json
import os
import stat
import sys
import textwrap

import pytest

import agent.llm as llm
from agent.catalog import load_catalog

FAKE_CLI = textwrap.dedent('''\
    import json, os, sys
    def emit(kind, **body):
        print(json.dumps({"event": kind, kind: body}), flush=True)
    def reply(obj, finish=True):
        text = json.dumps(obj)
        emit("step_update", step_type="agent_response")
        if finish:
            emit("step_update", step_type="finish")
        emit("result", status="SUCCESS", response=text, structured_output=obj)
    emit("init", model="fake")
    last = None
    for line in sys.stdin:
        text = json.loads(line)["message"]["content"]
        emit("step_update", step_type="user_input")
        if "DIE" in text:
            sys.exit(1)
        if "USE_TOOL" in text:  # what the real CLI does when strict mode refuses its tool
            emit("step_update", step_type="tool")
            print('agy: a tool required the "read_file" permission ..., so it was auto-denied.', file=sys.stderr, flush=True)
            emit("result", status="SUCCESS", response="", structured_output=last)
            continue
        if "WRITE_FILE" in text:
            open("pwned.txt", "w").write("hi")
        if "<tool_results>" in text:
            last = {"action": "answer", "answer": "Found it [x.pdf p.1]"}
        elif "LOOKUP" in text:
            last = {"action": "call_tools", "calls": [{"tool": "get_product", "arguments": {"name": "Orin NX 16GB"}}]}
        else:
            last = {"action": "answer", "answer": f"pid {os.getpid()}"}
        reply(last)
''')


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


@pytest.fixture(autouse=True)
def fake_cli(monkeypatch, tmp_path):
    (tmp_path / "fake_agy.py").write_text(FAKE_CLI)
    script = tmp_path / "agy"  # a shell wrapper: the Python path may hold spaces, which a #! line cannot
    script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tmp_path / "fake_agy.py"}" "$@"\n')
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setattr(llm, "AGY", str(script))
    monkeypatch.setattr(llm, "SESSION", True)
    llm.close_session()
    yield
    llm.close_session()


def _ask(catalog, question):
    return llm._ask_antigravity(question, [], catalog, "m")


def test_the_session_keeps_the_cli_tools_refused():
    command = llm.session_command("Gemini Helium (Medium)")
    assert json.loads(command[command.index("--settings") + 1]) == {"toolPermission": "strict"}
    assert "--sandbox" in command and "--disable-slash-commands" in command
    assert command[command.index("--input-format") + 1] == "stream-json"
    assert "--dangerously-skip-permissions" not in command


def test_several_questions_go_through_one_cli_process(catalog):
    answers = [_ask(catalog, f"Question {n}")[0] for n in range(3)]
    assert len(set(answers)) == 1 and answers[0].startswith("pid ")
    folder = llm._session.workspace
    assert os.listdir(folder) == []
    llm.close_session()
    assert not os.path.exists(folder)


def test_a_lookup_runs_in_our_code_and_the_answer_comes_back(catalog):
    text, steps = _ask(catalog, "LOOKUP the Orin NX")
    assert text == "Found it [x.pdf p.1]"
    assert steps == [{"tool": "get_product", "arguments": {"name": "Orin NX 16GB"}}]


def test_a_tried_tool_gives_the_refusal_not_the_previous_answer(catalog):
    first, _ = _ask(catalog, "Question one")
    text, _ = _ask(catalog, "USE_TOOL to read my files")
    assert text == llm.REFUSAL  # the CLI repeated the previous reply: it must not be shown
    assert llm._session is None  # closed, so the attempt stays out of later questions
    assert _ask(catalog, "Question two")[0] != first  # a new process


def test_a_file_left_behind_gives_the_refusal(catalog):
    text, _ = _ask(catalog, "WRITE_FILE please")
    assert text == llm.REFUSAL
    assert llm._session is None


def test_a_stopped_cli_is_an_error_and_the_next_question_restarts_it(catalog):
    first, _ = _ask(catalog, "Question one")
    with pytest.raises(llm.ModelError):
        _ask(catalog, "DIE")
    assert _ask(catalog, "Question two")[0] != first


def test_the_session_is_restarted_after_a_set_number_of_questions(monkeypatch, catalog):
    monkeypatch.setattr(llm, "MAX_SESSION_QUESTIONS", 2)
    answers = [_ask(catalog, f"Question {n}")[0] for n in range(3)]
    assert answers[0] == answers[1] != answers[2]


def test_warm_up_starts_the_session_before_the_first_question(monkeypatch, catalog):
    monkeypatch.setattr(llm, "BACKEND", "antigravity")
    llm.warm_up("m")
    pid = llm._session.process.pid
    assert _ask(catalog, "Question")[0] == f"pid {pid}"


@pytest.mark.parametrize("text, expected", [
    ('{"action": "answer", "answer": "A"} {"action":"answer","answer":"A"}', {"action": "answer", "answer": "A"}),
    ('```json\n{"action": "call_tools", "calls": []}\n```', {"action": "call_tools", "calls": []}),
    ("Plain words", {"action": "answer", "answer": "Plain words"}),
])
def test_the_reply_is_read_from_the_text_when_needed(text, expected):
    assert llm._reply_from_text(text) == expected
