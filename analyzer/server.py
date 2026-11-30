"""Tiny HTTP wrapper around the lang-kal analysis pipeline (analyse.sh).

POST /analyse  body: Greenlandic text (UTF-8, max 5000 chars)
-> 200 text/plain: Constraint Grammar stream, one "<word>" block per token.
GET /health -> "ok"
"""
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_CHARS = 5000
PIPELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyse.sh")
ALLOWED_ORIGINS = {
    "https://leviv.cool",
    "https://leviv.github.io",
    "http://localhost:8765",
}


class Handler(BaseHTTPRequestHandler):
    def cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS or origin.startswith("chrome-extension://"):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def reply(self, status, body, content_type="text/plain; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, "ok")
            return
        self.reply(404, "not found")

    def do_POST(self):
        if self.path != "/analyse":
            self.reply(404, "not found")
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_CHARS * 4:
            self.reply(413, "text too long")
            return
        text = self.rfile.read(length).decode("utf-8", "replace")[:MAX_CHARS]
        # One line per paragraph keeps sentence boundaries; CG needs a final newline.
        result = subprocess.run(
            [PIPELINE],
            input=text.strip() + "\n",
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            self.reply(500, "analysis failed")
            return
        self.reply(200, result.stdout)

    def log_message(self, format, *args):
        pass  # Never log request text.


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
