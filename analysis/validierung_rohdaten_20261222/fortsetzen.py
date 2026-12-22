"""Setzt den freigegebenen Lauf nach Stoerungen fort. Vor jedem Start eine kleine Testanfrage ohne Inhalt aus dem Satz. Hoechstens 15 Starts, Pausen 3 Minuten."""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

W = Path(__file__).resolve().parents[2]
os.chdir(W)
sys.path.insert(0, str(W))
from research_agent.meta import projects

BEFEHL = [sys.executable, "-X", "utf8", "analysis/vergleich_v3_v2/vergleich.py", "echt", "--satz", "analysis/validierung_rohdaten_20261222", "--arme", "v3,v3s", "--freigegeben"]


def bereit():
    a = projects.aktiver_provider()
    if "tudagpt2" not in a["base_url"]:
        sys.exit("anderer Anbieter aktiv; nichts gesendet")
    r = urllib.request.Request(a["base_url"].rstrip("/") + "/chat/completions", json.dumps({"model": "gwdg/qwen3.5-397b-a17b", "max_tokens": 5, "messages": [{"role": "user", "content": "Say ok."}]}).encode(),
                               {"Authorization": "Bearer " + a["api_key"], "Content-Type": "application/json", "User-Agent": "python-urllib"})
    try:
        with urllib.request.urlopen(r, timeout=90) as x:
            return x.status == 200
    except Exception as e:
        print("Testanfrage:", type(e).__name__, getattr(e, "code", ""), flush=True)
        return False


for start in range(15):
    for _ in range(40):
        if bereit():
            break
        time.sleep(180)
    else:
        sys.exit("Anbieter zwei Stunden nicht erreichbar")
    print("Start", start + 1, flush=True)
    if subprocess.run(BEFEHL).returncode == 0:
        print("FERTIG", flush=True)
        break
    time.sleep(180)
