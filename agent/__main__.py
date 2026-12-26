"""Start the chat page on this computer.

    python -m agent                 # opens http://127.0.0.1:8765 in the browser
    python -m agent --port 9000 --no-browser
    python -m agent --model "Gemini Hydrogen (Medium)"
    python -m agent --backend ollama --model qwen3:4b

The page only listens on this computer (127.0.0.1).
"""

from __future__ import annotations

import argparse
import json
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


def make_handler(catalog, backend: str, model: str):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/info":
                self._json(200, {"backend": BACKEND_NAME[backend], "model": model, "status": status(backend, model),
                                 "products": len(catalog.products),
                                 "examples": [q for _, q in demo_questions()]})
            else:
                self._send(404, b"Not found", "text/plain; charset=utf-8")

        def do_POST(self):
            if self.path != "/api/ask":
                return self._send(404, b"Not found", "text/plain; charset=utf-8")
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 200_000)
                body = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"error": "The request was not valid JSON."})
            question = str(body.get("question", "")).strip()[:MAX_QUESTION]
            if not question:
                return self._json(400, {"error": "Type a question first."})
            history = [m for m in body.get("history") or [] if isinstance(m, dict)][-MAX_HISTORY:]
            try:
                answer = ask(question, history=history, catalog=catalog, backend=backend, model=model)
            except ModelError as error:
                return self._json(503, {"error": str(error)})
            self._json(200, {"answer": answer.text, "steps": answer.steps, "seconds": answer.seconds,
                             "model": answer.model})

        def _json(self, code: int, data: dict):
            self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _send(self, code: int, body: bytes, content_type: str):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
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
