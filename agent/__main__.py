"""Start the chat page on this computer.

    python -m agent                 # opens http://127.0.0.1:8765 in the browser
    python -m agent --port 9000 --no-browser
    python -m agent --model "Gemini Hydrogen (Medium)"
    python -m agent --backend ollama --model qwen3:4b

The page only listens on this computer (127.0.0.1), and answers only requests from its own page:
the Host and Origin headers must be this address, and questions must be sent as JSON. That stops
another website open in the same browser from sending it questions. The page itself runs only its
own script and the two pinned libraries (see page_policy).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .catalog import load_catalog
from .demo import BACKEND_NAME, demo_questions
from .llm import BACKEND, ModelError, ask, default_model, status

PAGE = Path(__file__).resolve().parent / "web" / "index.html"
MAX_QUESTION = 2000
MAX_HISTORY = 6  # earlier messages sent with each question
MAX_BODY = 200_000
SAFE_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store"}


def page_policy(html: str) -> str:
    """Content-Security-Policy for the page: its own inline script (by hash), the two library files it
    names, and requests back to this server. Nothing else runs or loads, even if an answer held a script."""
    inline = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    hashes = [f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in inline]
    libraries = re.findall(r'<script src="(https://[^"]+)"', html)
    return ("default-src 'none'; script-src " + " ".join(hashes + libraries) + "; style-src 'unsafe-inline'; "
            "connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def make_handler(catalog, backend: str, model: str):
    html = PAGE.read_text(encoding="utf-8")
    policy = page_policy(html)

    class Handler(BaseHTTPRequestHandler):
        def _from_own_page(self) -> bool:
            """Host must be this server (stops DNS rebinding); Origin, when sent, must be too."""
            port = self.server.server_address[1]
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            return self.headers.get("Host", "") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

        def do_GET(self):
            if not self._from_own_page():
                return self._send(403, b"Forbidden", "text/plain; charset=utf-8")
            if self.path in ("/", "/index.html"):
                self._send(200, html.encode(), "text/html; charset=utf-8", {"Content-Security-Policy": policy})
            elif self.path == "/api/info":
                self._json(200, {"backend": BACKEND_NAME[backend], "model": model, "status": status(backend, model),
                                 "products": len(catalog.products),
                                 "examples": [q for _, q in demo_questions()]})
            else:
                self._send(404, b"Not found", "text/plain; charset=utf-8")

        def do_POST(self):
            if self.path != "/api/ask":
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            if not self._from_own_page():
                return self._json(403, {"error": "Questions are accepted only from this page."})
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                return self._json(415, {"error": "Send the question as JSON."})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= MAX_BODY:
                    raise ValueError(length)
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("not an object")
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"error": "The request was not valid JSON."})
            question = str(body.get("question", "")).strip()[:MAX_QUESTION]
            if not question:
                return self._json(400, {"error": "Type a question first."})
            raw = body.get("history")
            history = [m for m in (raw if isinstance(raw, list) else []) if isinstance(m, dict)][-MAX_HISTORY:]
            try:
                answer = ask(question, history=history, catalog=catalog, backend=backend, model=model)
            except ModelError as error:
                return self._json(503, {"error": str(error)})
            except Exception:  # a bug should give the page a message, not a dropped connection
                return self._json(500, {"error": "Something went wrong. Try again."})
            self._json(200, {"answer": answer.text, "steps": answer.steps, "seconds": answer.seconds,
                             "model": answer.model})

        def _json(self, code: int, data: dict):
            self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _send(self, code: int, body: bytes, content_type: str, extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for name, value in {**SAFE_HEADERS, **(extra or {})}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

    return Handler


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m agent", description="Start the product assistant's chat page.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--backend", default=BACKEND, choices=list(BACKEND_NAME))
    parser.add_argument("--model", help="model name (default: the backend's default)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args(argv)
    model = args.model or default_model(args.backend)

    problem = status(args.backend, model)
    if problem != "ok":
        print(problem, file=sys.stderr)
        return 2
    catalog = load_catalog()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(catalog, args.backend, model))
    url = f"http://127.0.0.1:{args.port}"
    print(f"Product assistant: {url}  ({model} through {BACKEND_NAME[args.backend]}, "
          f"{len(catalog.products)} products). Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
