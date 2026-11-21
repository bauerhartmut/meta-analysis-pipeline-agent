"""Zwischenstand des v2-Volltextlaufs gegen Baseline und abgebrochenen Vorlauf.

Gemessen wird nur auf den Records, die der v2-Lauf bereits abgeschlossen hat,
und die Baseline sowie der Vorlauf werden auf **genau dieser Teilmenge** neu
bewertet. Ein Vergleich der Gesamtzahlen waere irrefuehrend.

Ausgegeben werden:

* Laufstatus (Records, Fehlerklassen, Zellen, Tokens, Rate)
* Precision/Recall/F1 fuer v2, v1 und Baseline in ``end_to_end`` und
  ``conditional``
* Zerlegung des Unterschieds zur Baseline in Toepfe (neue Ausfaelle, beide
  antworten, Baseline ohne Antwort)
* Zellprofil je Lauf (Zellen je Record, Anteil mit Zeitpunkt, Tokens je Record)
* Felder der verlorenen und gewonnen Zellen gegenueber der Baseline

Aufruf:
    ../../.venv/bin/python zwischenstand_v2_20261121.py
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path

from metriken_20261121 import TOLERANZ, bewerte, gold_zellen, schluessel, vorhersage_zellen, zahl

HIER = Path(__file__).resolve().parent
LAUF = HIER.parents[1] / "runs" / "glm_volltext699_v2_20261121"
VORLAUF = HIER.parents[1] / "runs" / "glm_volltext699_20261121"
BASELINE = HIER.parents[1] / "runs" / "glm_auswertung_20261117"
RECORDS = HIER.parents[1] / "records" / "yun699_volltext_v2.jsonl"
AUSGABE = HIER / "zwischenstand_v2_20261121.json"


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    return {str(z["record_id"]): z for z in zeilen}


def hat_zellen(zeile: dict | None) -> bool:
    return bool(zeile and ((zeile.get("predicted") or {}).get("cells")))


def kennzahlen(teil: list[dict], zeilen: dict[str, dict], umfang: str) -> dict:
    e = bewerte(teil, zeilen, umfang=umfang)
    return {
        "tp": e["tp"],
        "fp": e["fp"],
        "fn": e["fn"],
        "fn_ohne_vorhersage": e.get("fn_ohne_vorhersage"),
        "precision": e["precision"],
        "recall": e["recall"],
        "f1": e["f1"],
        "records_bewertet": e.get("records_bewertet"),
        "zellen_ohne_gold": e.get("zellen_ohne_gold"),
    }


def profil(zeilen: dict[str, dict], teil: list[dict]) -> dict:
    zellen = mit_zeitpunkt = tokens = zeichen = n = 0
    for record in teil:
        zeile = zeilen.get(str(record["record_id"]))
        if not zeile:
            continue
        n += 1
        zs = vorhersage_zellen(zeile)
        zellen += len(zs)
        mit_zeitpunkt += sum(1 for c in zs if str(c.get("timepoint") or "").strip())
        tokens += (zeile.get("completion_tokens") or 0) + (zeile.get("repair_tokens") or 0)
        zeichen += zeile.get("content_chars") or 0
    return {
        "records": n,
        "zellen": zellen,
        "zellen_je_record": round(zellen / n, 2) if n else None,
        "anteil_mit_zeitpunkt": round(mit_zeitpunkt / zellen, 3) if zellen else None,
        "tokens_je_record": round(tokens / n, 1) if n else None,
        "zeichen_je_record": round(zeichen / n, 1) if n else None,
    }


def zellbilanz(record: dict, neu: dict, alt: dict) -> tuple[list[dict], list[dict]]:
    """Je Goldzelle: von wem richtig getroffen (Feld und Arm, erste freie Zelle)."""
    rid = str(record["record_id"])
    vor_neu = [
        (schluessel(c, "feld_arm"), zahl(c.get("value")))
        for c in vorhersage_zellen(neu.get(rid))
        if zahl(c.get("value")) is not None
    ]
    vor_alt = [
        (schluessel(c, "feld_arm"), zahl(c.get("value")))
        for c in vorhersage_zellen(alt.get(rid))
        if zahl(c.get("value")) is not None
    ]

    def trifft(vor, key, soll, frei):
        for i, (k, wert) in enumerate(vor):
            if not frei[i] and k == key and abs(wert - soll) <= TOLERANZ:
                frei[i] = True
                return True
        return False

    frei_neu = [False] * len(vor_neu)
    frei_alt = [False] * len(vor_alt)
    verloren, gewonnen = [], []
    for zelle in gold_zellen(record):
        soll = zahl(zelle.get("value"))
        if soll is None:
            continue
        key = schluessel(zelle, "feld_arm")
        neu_ok = trifft(vor_neu, key, soll, frei_neu)
        alt_ok = trifft(vor_alt, key, soll, frei_alt)
        eintrag = {"record_id": rid, "feld": key[0], "arm": key[1], "wert": soll}
        if alt_ok and not neu_ok:
            verloren.append(eintrag)
        elif neu_ok and not alt_ok:
            gewonnen.append(eintrag)
    return verloren, gewonnen


def main() -> None:
    records = lade(RECORDS)
    neu = index(lade(LAUF / "predictions.jsonl"))
    vorlauf = index(lade(VORLAUF / "predictions.jsonl"))
    alt = index(lade(BASELINE / "predictions.jsonl"))

    fertig = [r for r in records if str(r["record_id"]) in neu]
    fehler = Counter((z.get("fehlerklasse") or "ok") for z in neu.values())
    zellen = sum(len(z.get("rows") or []) for z in neu.values())
    tokens = sum(
        (z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0) for z in neu.values()
    )
    start = os.path.getmtime(LAUF)
    dauer = max((os.path.getmtime(LAUF / "predictions.jsonl") - start) / 60, 1e-9)
    rate = len(fertig) / dauer

    # Nur Records, die alle drei Quellen vergleichen koennen: v2 muss fertig sein.
    bericht: dict = {
        "lauf": "glm_volltext699_v2_20261121",
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "fortschritt": {
            "fertig": len(fertig),
            "gesamt": len(records),
            "anteil": round(len(fertig) / len(records), 4),
            "klassen": dict(fehler),
            "zellen": zellen,
            "ausgabe_tokens": tokens,
            "minuten": round(dauer, 1),
            "records_pro_minute": round(rate, 2),
            "eta_minuten": round((len(records) - len(fertig)) / rate, 0) if rate else None,
        },
        "vergleich": {},
        "zellprofil": {
            "v2": profil(neu, fertig),
            "v1_vorlauf": profil(vorlauf, [r for r in fertig if str(r["record_id"]) in vorlauf]),
            "baseline": profil(alt, fertig),
        },
        "zerlegung": {},
        "felder": {},
    }

    for umfang in ("end_to_end", "conditional"):
        bericht["vergleich"][umfang] = {
            "v2": kennzahlen(fertig, neu, umfang),
            "v1_vorlauf": kennzahlen(fertig, vorlauf, umfang),
            "baseline_gleiche_records": kennzahlen(fertig, alt, umfang),
        }

    toepfe = {
        name: {"records": 0, "goldzellen": 0, "tp_v2": 0, "tp_baseline": 0}
        for name in ("nur_v2_ausfall", "beide_antworten", "ohne_antwort", "nur_baseline_ausfall")
    }
    gruppen: dict[str, list[dict]] = {name: [] for name in toepfe}
    for record in fertig:
        rid = str(record["record_id"])
        gold = sum(1 for c in gold_zellen(record) if zahl(c.get("value")) is not None)
        n_zellen, b_zellen = hat_zellen(neu.get(rid)), hat_zellen(alt.get(rid))
        if not n_zellen and b_zellen:
            name = "nur_v2_ausfall"
        elif n_zellen and not b_zellen:
            name = "nur_baseline_ausfall"
        elif not n_zellen and not b_zellen:
            name = "ohne_antwort"
        else:
            name = "beide_antworten"
        toepfe[name]["records"] += 1
        toepfe[name]["goldzellen"] += gold
        gruppen[name].append(record)
    for name, teil in gruppen.items():
        if not teil:
            continue
        toepfe[name]["tp_v2"] = bewerte(teil, neu, umfang="end_to_end")["tp"]
        toepfe[name]["tp_baseline"] = bewerte(teil, alt, umfang="end_to_end")["tp"]
    bericht["zerlegung"] = toepfe

    verloren: list[dict] = []
    gewonnen: list[dict] = []
    for record in fertig:
        v, g = zellbilanz(record, neu, alt)
        verloren += v
        gewonnen += g
    bericht["felder"] = {
        "verloren": dict(Counter(e["feld"] for e in verloren).most_common()),
        "gewonnen": dict(Counter(e["feld"] for e in gewonnen).most_common()),
        "verlorene_zellen": len(verloren),
        "gewonnene_zellen": len(gewonnen),
    }

    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    f = bericht["fortschritt"]
    print(f"Stand {f['fertig']}/{f['gesamt']} ({f['anteil']*100:.1f} %), "
          f"{f['minuten']} min, {f['records_pro_minute']} Records/min, ETA {f['eta_minuten']} min")
    print(f"Klassen: {f['klassen']} | Zellen {f['zellen']} | Ausgabe-Tokens {f['ausgabe_tokens']:,}")
    for umfang, werte in bericht["vergleich"].items():
        print(f"\n{umfang}:")
        for name in ("v2", "v1_vorlauf", "baseline_gleiche_records"):
            k = werte[name]
            if k["tp"] is None:
                continue
            print(f"  {name:26s} TP {k['tp']:5d} FP {k['fp']:4d} FN {k['fn']:5d} | "
                  f"P {k['precision']:.4f} R {k['recall']:.4f} F1 {k['f1']:.4f}")
    print("\nZellprofil:")
    for name, p in bericht["zellprofil"].items():
        print(f"  {name:12s} {p}")
    print("\nZerlegung gegen Baseline:")
    for name, t in bericht["zerlegung"].items():
        print(f"  {name:22s} {t['records']:3d} Records, {t['goldzellen']:3d} Goldzellen, "
              f"TP v2 {t['tp_v2']:3d} / Baseline {t['tp_baseline']:3d}")
    print(f"\nZellen: {len(gewonnen)} gewonnen, {len(verloren)} verloren")
    print(f"  gewonnen nach Feld: {bericht['felder']['gewonnen']}")
    print(f"  verloren nach Feld: {bericht['felder']['verloren']}")
    print(f"\ngespeichert: {AUSGABE}")


if __name__ == "__main__":
    main()
