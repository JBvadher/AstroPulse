"""Local development API (no AWS needed): serves /api/preview-chart and /api/sky.

    cd backend && pip install -r requirements-dev.txt && python dev_server.py
    # then in frontend/: VITE_API_URL=http://localhost:8787 npm run dev
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
os.environ.setdefault("EMAIL_DRY_RUN", "true")

from handlers import common  # noqa: E402
from handlers.charts import blueprint_response, natal_from_birth  # noqa: E402
from handlers.register_chart import sky_handler  # noqa: E402


class H(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "content-type")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):  # noqa: N802
        self._send(204, b"")

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/api/sky"):
            r = sky_handler({}, None)
            return self._send(r["statusCode"], r["body"])
        self._send(404, '{"error":"not found"}')

    def do_POST(self):  # noqa: N802
        if not self.path.startswith(("/api/preview-chart", "/api/register-chart")):
            return self._send(404, '{"error":"not found"}')
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            inp = common.resolve_location(common.validate_birth_input(data, require_email=False))
            out = blueprint_response(natal_from_birth(inp), common.now_utc())
            if self.path.startswith("/api/register-chart"):
                out.update({"status": "dev_mode", "message": "Dev server: nothing stored, no email sent."})
            self._send(200, json.dumps(out, default=str))
        except ValueError as exc:
            self._send(400, json.dumps({"error": str(exc)}))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    print(f"Astro Pulse dev API on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
