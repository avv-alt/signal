"""API kecil untuk app Android. Perlu header X-API-Key sepadan dengan API_KEY dalam .env."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import config as C

STATE = {"last_check": None, "symbols": {}}  # dikemas kini oleh main.py


def start(store) -> None:
    if not C.API_KEY:
        print("API_KEY kosong: API untuk app Android tidak dimulakan.")
        return

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("X-API-Key") != C.API_KEY:
                return self._send(401, {"error": "kunci salah"})
            u = urlparse(self.path)
            if u.path == "/health":
                return self._send(200, {"ok": True, "time": time.time()})
            if u.path == "/status":
                return self._send(200, STATE)
            if u.path == "/signals":
                try:
                    since = int(parse_qs(u.query).get("since", ["0"])[0])
                except ValueError:
                    since = 0
                return self._send(200, store.since(since))
            self._send(404, {"error": "tiada"})

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer((C.API_HOST, C.API_PORT), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"API app Android: port {C.API_PORT}")
