"""Neue Copilot-Seite vor einem laufenden Review-Server.

Ein wartender Lauf haelt seinen Server im Studio-Prozess; ein Neustart braeche
ihn ab. Dieses Skript liefert nur `/copilot` aus dem aktuellen Code und reicht
alles andere unveraendert an den laufenden Server weiter. Es speichert nichts.

    python scripts/copilot_vorschau.py --ziel 56565 --port 8796
"""
import argparse
import html
import http.client
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_agent.meta.copilot import copilot_ui  # noqa: E402

KOPF = ("Content-Type", "Content-Disposition", "Location", "Cache-Control")


def handler(ziel: int):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            return

        def _weiter(self):
            laenge = int(self.headers.get("Content-Length") or 0)
            rumpf = self.rfile.read(laenge) if laenge else None
            c = http.client.HTTPConnection("127.0.0.1", ziel, timeout=900)
            try:
                typ = self.headers.get("Content-Type")
                c.request(self.command, self.path, rumpf, {"Content-Type": typ} if typ else {})
                a = c.getresponse()
                if self.command == "GET" and self.path.split("?")[0] == "/copilot" and a.status == 200:
                    alt = a.read().decode("utf-8")
                    name = re.search(r'<h1>Copilot-Review</h1><span class="klein">(.*?)</span>', alt)
                    neu = copilot_ui.seite(html.unescape(name.group(1)) if name else "").encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(neu)))
                    self.end_headers()
                    self.wfile.write(neu)
                    return
                self.send_response(a.status)
                for k in KOPF:
                    if a.getheader(k):
                        self.send_header(k, a.getheader(k))
                self.send_header("Connection", "close")
                self.end_headers()
                while True:
                    stueck = a.read1(65536)
                    if not stueck:
                        break
                    self.wfile.write(stueck)
                    self.wfile.flush()
            except ConnectionRefusedError:
                self.send_error(502, "Review-Server beendet")
            finally:
                c.close()
                self.close_connection = True

        do_GET = do_POST = _weiter

    return H


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ziel", type=int, required=True, help="Port des laufenden Review-Servers")
    ap.add_argument("--port", type=int, default=8796)
    o = ap.parse_args()
    print("http://127.0.0.1:%d/copilot -> %d" % (o.port, o.ziel), flush=True)
    ThreadingHTTPServer(("127.0.0.1", o.port), handler(o.ziel)).serve_forever()
