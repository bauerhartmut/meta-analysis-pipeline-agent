"""`python einfrieren.py neu` schreibt die Pruefsummen, ohne `neu` werden sie geprueft. Dazu Version 2 und alle Volltexte."""
import hashlib
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = HIER / "pruefsummen.json"
lf = lambda p: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def stand():
    return {p.name: lf(p) for p in sorted(HIER.iterdir()) if p.is_file() and p != ZIEL}


if __name__ == "__main__":
    v2 = json.loads((HIER / "version2_eingefroren.json").read_text(encoding="utf-8"))["dateien"]
    fehler = [f"Version 2: {p}" for p, h in v2.items() if lf(HIER.parents[1] / p) != h]
    for p, x in json.loads((HIER / "manifest.json").read_text(encoding="utf-8")).items():
        f = HIER / "volltexte" / f"{p}.xml"
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != x["sha256"]:
            fehler.append(f"Volltext: {p}")
    if sys.argv[1:] == ["neu"]:
        ZIEL.write_text(json.dumps({"hinweis": "SHA-256 mit Zeilenende LF. pruefbogen_mensch.csv aendert sich beim Ausfuellen.", "dateien": stand()}, indent=1), encoding="utf-8", newline="\n")
    soll, ist = json.loads(ZIEL.read_text(encoding="utf-8"))["dateien"], stand()
    fehler += [f"Datei: {n}" for n in sorted(set(soll) | set(ist)) if soll.get(n) != ist.get(n)]
    print("\n".join(fehler) or f"unveraendert: {len(soll)} Dateien, {len(v2)} Dateien der Version 2, alle Volltexte")
    sys.exit(bool(fehler))
