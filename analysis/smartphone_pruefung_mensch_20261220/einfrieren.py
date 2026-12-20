"""Haelt die Pruefsummen von Pruefliste und Lauf-Kopie v2 fest oder prueft sie (nur lesend)."""
import hashlib
import json
import sys
from pathlib import Path

ZIEL = Path(__file__).with_name("eingefroren.json")
LISTE = Path("analysis/smartphone_pruefliste_20261220")
KOPIE = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2")


def stand():
    aus = {}
    for ordner in (LISTE, KOPIE):
        for p in sorted(ordner.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                roh = p.read_bytes()
                if ordner == LISTE:            # Git wandelt hier Zeilenenden um
                    roh = roh.replace(b"\r\n", b"\n")
                aus[p.as_posix()] = hashlib.sha256(roh).hexdigest()
    return aus


jetzt = stand()
if not ZIEL.exists():
    ZIEL.write_text(json.dumps(jetzt, indent=1), encoding="utf-8", newline="\n")
    print("eingefroren:", len(jetzt), "Dateien")
else:
    soll = json.loads(ZIEL.read_text(encoding="utf-8"))
    anders = sorted(k for k in soll.keys() | jetzt.keys() if soll.get(k) != jetzt.get(k))
    print(len(soll), "Dateien eingefroren, geändert:", anders or "keine")
    sys.exit(bool(anders))
