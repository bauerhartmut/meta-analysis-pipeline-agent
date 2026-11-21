"""Zwischenstand des Volltextlaufs: gleiche Teilmenge, beide Laeufe.

Der laufende Lauf ``glm_volltext699_20261121`` ist noch nicht fertig. Ein
Vergleich der Gesamtzahlen waere deshalb wertlos: der neue Lauf haette weniger
Records und damit andere FN. Darum wird hier auf **genau den Record-IDs**
gemessen, die der neue Lauf bereits abgeschlossen hat, und die Baseline
``glm_auswertung_20261117`` auf derselben Teilmenge neu bewertet.

Unterschieden wird wie ueberall:

* ``end_to_end``     - fehlende Vorhersagezeile zaehlt als FN (Standard)
* ``conditional``    - nur Records mit mindestens einer Vorhersagezelle
* ``fehler``         - technische Ausfaelle des neuen Laufs, die im
                       ``end_to_end``-Bild als FN erscheinen, aber keine
                       Modellleistung sind

Aufruf:
    ../../.venv/bin/python zwischenstand_20261121.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from metriken_20261121 import bewerte

HIER = Path(__file__).resolve().parent
LAUF = HIER.parents[1] / "runs" / "glm_volltext699_20261121"
BASELINE = HIER.parents[1] / "runs" / "glm_auswertung_20261117"
RECORDS = HIER.parents[1] / "records" / "yun699_volltext.jsonl"
AUSGABE = HIER / "zwischenstand_20261121.json"


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    return {str(z["record_id"]): z for z in zeilen}


def zerlegung(fertig: list[dict], neu: dict, alt: dict) -> dict:
    """Wohin der Abstand zur Baseline auf der gleichen Teilmenge geht.

    Drei Toepfe, die sich nicht ueberlappen:

    * ``nur_neu_ausfall`` - neuer Lauf technisch ausgefallen, Baseline hatte Zellen.
      Diese Goldzellen sind reiner Ausfallverlust, keine Modellleistung.
    * ``beide_antworten`` - beide haben mindestens eine Zelle; hier ist der
      Unterschied tatsaechlich Verhalten des Modells auf dem Volltext.
    * ``ohne_antwort``   - beide ohne Zelle.
    """
    toepfe: dict[str, dict] = {
        name: {"records": 0, "goldzellen": 0, "tp_neu": 0, "tp_base": 0}
        for name in ("nur_neu_ausfall", "beide_antworten", "ohne_antwort", "nur_baseline_ausfall")
    }
    gruppen: dict[str, list[dict]] = {name: [] for name in toepfe}
    for record in fertig:
        rid = str(record["record_id"])
        gold = len([c for c in ((record.get("gold") or {}).get("cells") or []) if c.get("value") is not None])
        neu_zellen = bool(((neu[rid].get("predicted") or {}).get("cells")))
        alt_zellen = bool(((alt.get(rid) or {}).get("predicted") or {}).get("cells"))
        if not neu_zellen and alt_zellen:
            name = "nur_neu_ausfall"
        elif neu_zellen and not alt_zellen:
            name = "nur_baseline_ausfall"
        elif not neu_zellen and not alt_zellen:
            name = "ohne_antwort"
        else:
            name = "beide_antworten"
        toepfe[name]["records"] += 1
        toepfe[name]["goldzellen"] += gold
        gruppen[name].append(record)

    for name, teil in gruppen.items():
        if not teil:
            continue
        toepfe[name]["tp_neu"] = bewerte(teil, neu, umfang="end_to_end")["tp"]
        toepfe[name]["tp_base"] = bewerte(teil, alt, umfang="end_to_end")["tp"]

    return toepfe


def kennzahlen(ergebnis: dict) -> dict:
    return {
        "tp": ergebnis["tp"],
        "fp": ergebnis["fp"],
        "fn": ergebnis["fn"],
        "fn_ohne_vorhersage": ergebnis.get("fn_ohne_vorhersage"),
        "precision": ergebnis["precision"],
        "recall": ergebnis["recall"],
        "f1": ergebnis["f1"],
        "records_bewertet": ergebnis.get("records_bewertet"),
    }


def main() -> None:
    records = lade(RECORDS)
    neu = index(lade(LAUF / "predictions.jsonl"))
    alt = index(lade(BASELINE / "predictions.jsonl"))

    fertig = [r for r in records if str(r["record_id"]) in neu]
    fehler = [z for z in neu.values() if z.get("failed")]

    bericht: dict = {
        "lauf": "glm_volltext699_20261121",
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "records_gesamt": len(records),
        "records_fertig": len(fertig),
        "records_offen": len(records) - len(fertig),
        "technische_ausfaelle": len(fehler),
        "ausfallklassen": {},
        "teilmenge": {},
    }
    for z in fehler:
        klasse = z.get("fehlerklasse") or "unbekannt"
        bericht["ausfallklassen"][klasse] = bericht["ausfallklassen"].get(klasse, 0) + 1

    for umfang in ("end_to_end", "conditional"):
        bericht["teilmenge"][umfang] = {
            "neu": kennzahlen(bewerte(fertig, neu, umfang=umfang)),
            "baseline_gleiche_records": kennzahlen(bewerte(fertig, alt, umfang=umfang)),
        }

    bericht["zerlegung"] = zerlegung(fertig, neu, alt)

    # Vollstaendige Baseline bleibt der Bezugspunkt fuer den spaeteren Gesamtvergleich.
    bericht["baseline_alle_699"] = {
        umfang: kennzahlen(bewerte(records, alt, umfang=umfang))
        for umfang in ("end_to_end", "conditional")
    }

    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"fertig {len(fertig)}/{len(records)}, offen {len(records) - len(fertig)}, "
          f"Ausfaelle {len(fehler)} {bericht['ausfallklassen']}")
    for umfang, werte in bericht["teilmenge"].items():
        n = werte["neu"]
        b = werte["baseline_gleiche_records"]
        print(f"\n{umfang}: TP {n['tp']} FP {n['fp']} FN {n['fn']} "
              f"(ohne Vorhersage {n['fn_ohne_vorhersage']}) | P {n['precision']:.4f} "
              f"R {n['recall']:.4f} F1 {n['f1']:.4f}")
        print(f"  Baseline gleiche Records: TP {b['tp']} FP {b['fp']} FN {b['fn']} | "
              f"P {b['precision']:.4f} R {b['recall']:.4f} F1 {b['f1']:.4f}")
    print("\nZerlegung des Abstands:")
    for name, werte in bericht["zerlegung"].items():
        print(f"  {name}: {werte['records']} Records, {werte['goldzellen']} Goldzellen, "
              f"TP neu {werte['tp_neu']} / Baseline {werte['tp_base']}")

    b = bericht["baseline_alle_699"]["end_to_end"]
    print(f"\nBaseline alle 699 (end_to_end): P {b['precision']:.4f} R {b['recall']:.4f} F1 {b['f1']:.4f}")
    print(f"\n{json.dumps(bericht['ausfallklassen'], ensure_ascii=False)}")
    print(f"gespeichert: {AUSGABE}")


if __name__ == "__main__":
    main()
