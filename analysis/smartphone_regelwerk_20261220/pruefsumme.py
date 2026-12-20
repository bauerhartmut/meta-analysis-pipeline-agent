"""Pruefsummen des Originallaufs: `schreiben` legt sie an, sonst Vergleich."""
import glob
import hashlib
import json
import sys
from pathlib import Path

LAUF = Path(glob.glob("data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601")[0])
DATEI = Path(__file__).parent / "original_pruefsummen.json"


def summen():
    # -wal/-shm sind fluechtige Hilfsdateien von SQLite, keine Daten.
    return {p.relative_to(LAUF).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(LAUF.rglob("*")) if p.is_file() and not p.name.endswith(("-wal", "-shm"))}


if __name__ == "__main__":
    jetzt = summen()
    if sys.argv[1:] == ["schreiben"] and not DATEI.exists():
        DATEI.write_text(json.dumps(jetzt, indent=1), encoding="utf-8")
    alt = json.loads(DATEI.read_text(encoding="utf-8"))
    anders = sorted(k for k in alt.keys() | jetzt.keys() if alt.get(k) != jetzt.get(k))
    print(len(alt), "Dateien, geaendert:", anders or "keine")
    raise SystemExit(bool(anders))
