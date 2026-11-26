"""V2.2-O, Schritt 0: eingefrorene Zellenliste.

Quellen (nur lesend):
  - audit_truncation_zeilen.csv, status in {gold_nicht_im_volltext, abgeschnitten}
  - v22g_explizit.json, Klassen C, D, E

Ausgabe: zellen_liste.json (je Zelle eine Zeile, Herkunft markiert) und
zellen_liste.sha256. Die Regel: existiert die Datei bereits, wird sie nur mit
--neu ueberschrieben; der Hash wird protokolliert, damit spaetere Laeufe gegen
dieselbe Liste laufen.
"""
from __future__ import annotations
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
AUDIT = REPO / "analysis/regression_v2_b6g_20261124/missing_field_audit_phase1/audit_truncation_zeilen.csv"
V22G = REPO / "analysis/regression_v2_b6g_20261124/v22g_explizit/v22g_explizit.json"
STATUS = ("gold_nicht_im_volltext", "abgeschnitten")


def main() -> int:
    neu = "--neu" in sys.argv
    ziel = OUT / "zellen_liste.json"
    if ziel.exists() and not neu:
        print(f"eingefroren: {ziel} existiert bereits (Hash siehe sha256), nichts geaendert")
        return 0

    zellen: dict[tuple[str, str, str], dict] = {}
    for row in csv.DictReader(AUDIT.open(encoding="utf-8")):
        if row["status"] not in STATUS:
            continue
        key = (row["record_id"], row["field"], row["arm"])
        zellen[key] = {
            "record_id": row["record_id"],
            "split": row["split"],
            "dokument_id": row["dokument_id"],
            "field": row["field"],
            "arm": row["arm"],
            "gold_value": row["gold_value"],
            "herkunft": "audit",
            "audit_status": row["status"],
            "v22g_klasse": "",
        }
    audit_anzahl = len(zellen)

    expl = json.loads(V22G.read_text(encoding="utf-8"))["zellen"]
    neue = 0
    for z in expl:
        if z["klasse"] not in ("C", "D", "E"):
            continue
        key = (z["record_id"], z["arm"] + "_group_size", z["arm"])
        if key in zellen:
            zellen[key]["herkunft"] = "audit+v22g"
            zellen[key]["v22g_klasse"] = z["klasse"]
            continue
        zellen[key] = {
            "record_id": z["record_id"],
            "split": z["split"],
            "dokument_id": z["dokument"],
            "field": z["arm"] + "_group_size",
            "arm": z["arm"],
            "gold_value": (
                f"{z['gold']:g}" if isinstance(z.get("gold"), (int, float)) else str(z.get("gold", ""))
            ),
            "herkunft": "v22g",
            "audit_status": "",
            "v22g_klasse": z["klasse"],
        }
        neue += 1

    liste = sorted(zellen.values(), key=lambda z: (z["record_id"], z["field"], z["arm"]))
    text = json.dumps(liste, ensure_ascii=False, indent=2)
    ziel.write_text(text, encoding="utf-8")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    (OUT / "zellen_liste.sha256").write_text(sha + "\n", encoding="utf-8")

    zusammen = {
        "zellen": len(liste),
        "aus_audit": audit_anzahl,
        "aus_v22g_neu": neue,
        "darunter_v22g_klasse": dict(Counter(z["v22g_klasse"] for z in liste if z["v22g_klasse"])),
        "je_split": dict(Counter(z["split"] for z in liste)),
        "je_herkunft": dict(Counter(z["herkunft"] for z in liste)),
        "je_feld": dict(Counter(z["field"] for z in liste)),
        "sha256": sha,
    }
    (OUT / "zellen_liste_uebersicht.json").write_text(
        json.dumps(zusammen, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(zusammen, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
