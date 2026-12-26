"""Prueft oder schreibt die Pruefsummen von Version 2, Version 3 und Version 3 mit Skill (v3s) samt gemeinsamer Dateien. `python einfrieren.py [neu]`
Ein Vergleichslauf darf nur starten, wenn hier nichts abweicht. Neu einfrieren heisst: jeder bisher eingefrorene Testsatz gilt fuer die neue Fassung nicht mehr."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[1]
PAKET = "research_agent/meta/extraktion_skills"
DATEIEN = [f"{PAKET}/{n}" for n in ("__init__.py", "dokument.py", "pruefung.py", "v2/__init__.py", "v2/anweisung.md", "v2/lader.py", "v2/pruefung.py",
                                     "v3/__init__.py", "v3/ablesen.py", "v3/anweisung.md", "v3/auswertung.py", "v3/lader.py",
                                     "v3s/__init__.py", "v3s/finden.md", "v3s/lader.py", "v3s/zuordnung.py", "v3s/aufbau.py")] + [f"research_agent/tests/test_extraktion_{v}.py" for v in ("v2", "v3", "v3s", "v3s_aufbau", "v3s_nummern")]
ZIEL = HIER / "versionen_eingefroren.json"


def lf(n: str) -> str:
    return hashlib.sha256((WURZEL / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


if __name__ == "__main__":
    if sys.argv[1:] == ["neu"]:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=WURZEL).stdout.strip()
        ZIEL.write_text(json.dumps({"commit": commit, "stand": "Version 2, 3 und 3 mit Skill, Entwicklungsstand, alle ausgeschaltet", "hinweis": "SHA-256 mit Zeilenende LF",
                                    "dateien": {n: lf(n) for n in DATEIEN}}, indent=1) + "\n", encoding="utf-8", newline="\n")
    soll = json.loads(ZIEL.read_text(encoding="utf-8"))["dateien"]
    fehler = [n for n in sorted(set(soll) | set(DATEIEN)) if n not in soll or not (WURZEL / n).exists() or lf(n) != soll[n]]
    print("\n".join(fehler) or f"unveraendert: {len(soll)} Dateien")
    sys.exit(bool(fehler))
