"""The chat page's server: it answers only its own page, and odd input gets a message, not a crash.

The model is replaced by a stand-in, so these tests need no Antigravity sign-in.
"""

import base64
import hashlib
import http.client
import json
import re
import threading
from http.server import ThreadingHTTPServer

import pytest

import agent.__main__ as server_module
from agent.catalog import load_catalog
from agent.llm import Answer

PAGE = server_module.PAGE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def server():
    calls = []

    def fake_ask(question, history=None, **_):
        calls.append({"question": question, "history": history})
        return Answer(f"You asked: {question}", [], 0.1, "stand-in", "antigravity")

    original = server_module.ask
    server_module.ask = fake_ask
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_module.make_handler(load_catalog(), "antigravity", "stand-in"))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd.server_address[1], calls
    httpd.shutdown()
    httpd.server_close()
    server_module.ask = original


def _request(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    sent = {"Host": f"127.0.0.1:{port}", **(headers or {})}
    conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
    for name, value in sent.items():
        conn.putheader(name, value)
    data = body.encode() if isinstance(body, str) else body
    if data is not None and "Content-Length" not in sent:
        conn.putheader("Content-Length", str(len(data)))
    conn.endheaders(data)
    response = conn.getresponse()
    result = response.status, dict(response.getheaders()), response.read()
    conn.close()
    return result


def _ask(port, payload, **headers):
    return _request(port, "POST", "/api/ask", json.dumps(payload),
                    {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}", **headers})


def test_a_question_from_the_page_is_answered(server):
    port, _ = server
    status, _, body = _ask(port, {"question": "Which systems are fanless?", "history": []})
    assert status == 200 and json.loads(body)["answer"] == "You asked: Which systems are fanless?"


def test_another_host_name_is_refused(server):
    """DNS rebinding: a site that points its own name at 127.0.0.1 still sends its name as Host."""
    port, _ = server
    assert _request(port, "GET", "/", headers={"Host": f"evil.example:{port}"})[0] == 403
    assert _ask(port, {"question": "hi"}, Host=f"evil.example:{port}")[0] == 403


def test_another_website_cannot_send_questions(server):
    port, calls = server
    before = len(calls)
    assert _ask(port, {"question": "hi"}, Origin="https://evil.example")[0] == 403
    status, _, _ = _request(port, "POST", "/api/ask", json.dumps({"question": "hi"}),
                            {"Content-Type": "text/plain", "Origin": f"http://127.0.0.1:{port}"})
    assert status == 415  # a form or no-CORS request from another site cannot send JSON
    assert len(calls) == before


@pytest.mark.parametrize("payload", ['["a list"]', "not json", '{"question": ""}'])
def test_bad_requests_get_a_message(server, payload):
    port, _ = server
    status, _, body = _request(port, "POST", "/api/ask", payload,
                               {"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"})
    assert status == 400 and "error" in json.loads(body)


def test_a_negative_length_does_not_hang_the_server(server):
    port, _ = server
    status, _, _ = _request(port, "POST", "/api/ask", b"", {"Content-Type": "application/json",
                                                            "Content-Length": "-5"})
    assert status == 400


def test_history_that_is_not_a_list_is_ignored(server):
    port, calls = server
    status, _, _ = _ask(port, {"question": "q", "history": "not a list"})
    assert status == 200 and calls[-1]["history"] == []
    many = [{"role": "user", "content": str(i)} for i in range(20)] + ["junk", 5]
    _ask(port, {"question": "q", "history": many})
    assert len(calls[-1]["history"]) <= server_module.MAX_HISTORY


def test_the_page_runs_only_its_own_script_and_the_pinned_libraries(server):
    port, _ = server
    status, headers, body = _request(port, "GET", "/")
    policy = headers["Content-Security-Policy"]
    inline = re.findall(r"<script>(.*?)</script>", body.decode(), flags=re.S)
    assert status == 200 and len(inline) == 1
    digest = base64.b64encode(hashlib.sha256(inline[0].encode()).digest()).decode()
    assert f"'sha256-{digest}'" in policy
    assert "default-src 'none'" in policy and "frame-ancestors 'none'" in policy
    assert "'unsafe-inline'" not in policy.split("script-src")[1].split(";")[0]
    assert headers["X-Frame-Options"] == "DENY" and headers["X-Content-Type-Options"] == "nosniff"


def test_libraries_are_pinned_with_checksums():
    tags = re.findall(r"<script src=[^>]+>", PAGE)
    assert len(tags) == 2
    for tag in tags:
        assert re.search(r'integrity="sha384-[A-Za-z0-9+/=]{64}"', tag) and 'crossorigin="anonymous"' in tag
        assert re.search(r"@\d+\.\d+\.\d+/", tag), "exact version, so the checksum stays valid"


def test_a_busy_port_gives_a_plain_message(monkeypatch, capsys):
    import socket
    import agent.__main__ as chat
    monkeypatch.setattr(chat, "status", lambda *_: "ok")
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        assert chat.main(["--port", str(port), "--no-browser"]) == 2
    assert "already in use" in capsys.readouterr().err
