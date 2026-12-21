"""Nachgestellter Anbieter auf diesem Rechner. Antwortet nach Plan und merkt sich jede Anfrage. Kein Modell."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def koerper(text, ende="stop", modell="nachgestellt") -> bytes:
    return json.dumps({"model": modell, "choices": [{"message": {"content": text}, "finish_reason": ende}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}, ensure_ascii=False).encode("utf-8")


class Anbieter:
    """`plan`: {Kennung: [Schritt, ...]}, `kennung(payload)` ordnet zu. Schritte: Text (antwortet), ("status", n), ("lang", s), ("abriss",), ("abgeschnitten", Text), ("haengt", Ereignis)."""

    def __init__(self, plan: dict, kennung):
        self.plan, self.kennung, self.anfragen = {k: list(v) for k, v in plan.items()}, kennung, []
        aussen = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                k = aussen.kennung(payload)
                aussen.anfragen.append((k, self.path, self.headers.get("Authorization"), payload))
                schritt = aussen.plan[k].pop(0) if aussen.plan.get(k) else ("status", 418)
                art = schritt if isinstance(schritt, tuple) else ("ok", schritt)
                if art[0] == "abriss":
                    return self.close_connection_hart()
                if art[0] == "haengt":
                    art[1].set()
                    time.sleep(3)
                    return self.close_connection_hart()
                if art[0] == "lang":
                    time.sleep(art[1])
                status, b = (art[1], b"stoerung") if art[0] == "status" else (200, koerper(art[1] if art[0] in ("ok", "abgeschnitten") else "zu spaet", "length" if art[0] == "abgeschnitten" else "stop"))
                try:
                    self.send_response(status)
                    if status == 429:
                        self.send_header("Retry-After", "0")
                    if status == 307:
                        self.send_header("Location", aussen.url + "/woanders")
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                except OSError:
                    pass

            def close_connection_hart(self):
                self.close_connection = True
                self.connection.close()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.server.handle_error = lambda *_: None
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def zu(self):
        self.server.shutdown()
        self.server.server_close()
