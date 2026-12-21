"""Ganze Testsuite in Teilen, nacheinander. Vor jedem Teil wird der freie Platz auf dem Laufwerk der Temp-Dateien geprueft.
`python scripts/pruefe_tests_nacheinander.py [--teile 8] [--mindestens 10]`
Parallel liefen die Teile frueher gleichzeitig; das fuellte das Systemlaufwerk mit Browserprofilen und Auslagerung. Darum jetzt nacheinander."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]


def frei_gb() -> float:
    return shutil.disk_usage(tempfile.gettempdir()).free / 1e9


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--teile", type=int, default=8)
    p.add_argument("--mindestens", type=float, default=10.0, help="GB frei, sonst Abbruch vor dem naechsten Teil")
    a = p.parse_args()
    dateien = sorted(str(x.relative_to(WURZEL)) for x in (WURZEL / "research_agent/tests").glob("test_*.py"))
    teile = [dateien[i::a.teile] for i in range(a.teile)]
    umgebung = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    fehler = 0
    for nr, teil in enumerate(teile, 1):
        if (f := frei_gb()) < a.mindestens:
            print(f"ABGEBROCHEN vor Teil {nr}: nur {f:.1f} GB frei, verlangt {a.mindestens:.0f} GB", flush=True)
            return 2
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *teil], cwd=WURZEL, env=umgebung, capture_output=True, text=True, encoding="utf-8", errors="replace")
        zeilen = r.stdout.strip().splitlines()
        print(f"Teil {nr} exit {r.returncode} {zeilen[-1] if zeilen else ''} (vorher {f:.1f} GB frei)", flush=True)
        for z in zeilen:
            if z.startswith(("FAILED", "ERROR")):
                print(z, flush=True)
        fehler += r.returncode != 0
    print(f"fertig: {fehler} Teile mit Fehlern, jetzt {frei_gb():.1f} GB frei", flush=True)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
