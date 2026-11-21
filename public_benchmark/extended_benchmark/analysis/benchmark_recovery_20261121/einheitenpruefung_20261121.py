#!/usr/bin/env python3
"""Feste Einheitenpruefung fuer Ereigniszahlen (offline, 21.11.2026).

Frage: Wie viele der 40 FP-Faelle mit Einheit oder Skalierung wuerde eine feste
Pruefung richtigstellen, ohne richtige Zellen zu kosten?

Regel (goldfrei, nur aus der eigenen Vorhersage)
-----------------------------------------------
Gilt nur fuer Felder ``*_events`` und nur, wenn der ausgegebene Wert **keine
ganze Zahl** ist:

* ``0 < v <= 1``   -> Anteil:   ``k = floor(v * n + 0.5)``
* ``1 < v <= 100`` -> Prozent:  ``k = floor(v / 100 * n + 0.5)``

``n`` ist die vorhergesagte Gruppengroesse desselben Arms im selben Record.
Gerundet wird kaufmaennisch (halbe Einheiten auf), weil ``round()`` in Python
halbzahlige Werte zur geraden Zahl zieht: ``0,1 x 6885 = 688,5`` ergaebe 688,
der Bericht nennt aber 689.

Die Korrektur wird nur uebernommen, wenn

1. ``n`` vorhanden und ganzzahlig gross ist,
2. das Produkt zur angegebenen Stellenzahl passt: ``|roh - k| <= 0,05 * n``
   (Anteil) bzw. ``<= 0,0005 * n`` (Prozent), weil ``v`` auf eine
   Nachkommastelle gerundet ist,
3. ``0 <= k <= n`` (Ereignisse koennen die Gruppe nicht uebersteigen).

Ganzzahlige Ereigniszahlen werden **nie** angefasst. Damit kann die Regel keine
Zelle beschaedigen, die als Zaehlung schon richtig ist.

Warum keine Einheitenpruefung fuer Mittelwerte
----------------------------------------------
Die neun Mittel-/Streuungsfaelle der 40 (``yun2024:244``, ``:246``, ``:150``)
sind Skalierungen um Faktor 100 (g/l gegen mg/dl). Der Record traegt **kein
Einheitenfeld**; ``context`` hat nur Intervention, Comparator, Outcome und
Outcome-Typ. Der Outcome-Text nennt keine Einheit, und das Dokument fuehrt
mehrere (``mg/dl``, ``g/l``, ``%``). Ohne Ziel-Einheit im Record ist die
Richtung der Umrechnung nicht goldfrei entscheidbar; eine feste Regel muesste
raten. Diese neun Faelle bleiben deshalb ausdruecklich ungeloest.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/einheitenpruefung_20261121.py
"""

from __future__ import annotations

import copy
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
sys.path.insert(0, str(HIER))

from metriken_20261121 import arm_von, bewerte, indiziere, zahl  # noqa: E402

RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
GLM = BENCH / "runs" / "glm_auswertung_20261117" / "predictions.jsonl"
P5 = BENCH / "runs" / "yun699_p5_24000_20261118" / "predictions.jsonl"
AUSWAHL = BENCH / "iterativ" / "ergebnisse" / "p5_vorbereitung_20261118.json"
FEHLERURSACHEN = BENCH / "analysis" / "f1_offensive_20261121" / "fehlerursachen_20261121.json"
TOLERANZ = 1e-9
STELLEN = 0.05  # v ist auf eine Nachkommastelle angegeben -> halbe Stelle


def lade(pfad: Path) -> list[dict[str, Any]]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def zellschluessel(zelle: dict[str, Any]) -> tuple[str, str]:
    return (str(zelle.get("field") or ""), arm_von(zelle))


def pruefe_record(zeile: dict[str, Any] | None) -> tuple[list[dict[str, Any]], Counter]:
    """Prueft alle Ereigniszellen eines Records; liefert Korrekturen und Zaehler."""
    korrekturen: list[dict[str, Any]] = []
    zaehler: Counter = Counter()
    if not zeile:
        return korrekturen, zaehler
    zellen = list((zeile.get("predicted") or {}).get("cells") or [])
    groessen: dict[str, float] = {}
    for zelle in zellen:
        feld, arm = zellschluessel(zelle)
        if feld.endswith("_group_size"):
            wert = zahl(zelle.get("value"))
            if wert is not None:
                groessen[arm] = wert

    for zelle in zellen:
        feld, arm = zellschluessel(zelle)
        if not feld.endswith("_events"):
            continue
        zaehler["ereigniszellen"] += 1
        wert = zahl(zelle.get("value"))
        if wert is None:
            continue
        if abs(wert - round(wert)) <= TOLERANZ:
            zaehler["ganzzahlig_unberuehrt"] += 1
            continue
        zaehler["nicht_ganzzahlig"] += 1
        n = groessen.get(arm)
        if n is None or n <= 0 or abs(n - round(n)) > TOLERANZ:
            zaehler["ohne_gruppengroesse"] += 1
            continue
        if 0 < wert <= 1:
            roh, modus, spielraum = wert * n, "anteil", STELLEN * n
        elif 1 < wert <= 100:
            roh, modus, spielraum = wert / 100 * n, "prozent", STELLEN / 100 * n
        else:
            zaehler["ausserhalb_1_bis_100"] += 1
            continue
        k = int(math.floor(roh + 0.5))
        if abs(roh - k) > spielraum + TOLERANZ:
            zaehler["produkt_passt_nicht"] += 1
            continue
        if not (0 <= k <= n):
            zaehler["ausserhalb_der_gruppe"] += 1
            continue
        korrekturen.append({
            "record_id": str(zeile.get("record_id")),
            "field": feld,
            "arm": arm,
            "alt": wert,
            "neu": float(k),
            "gruppengroesse": n,
            "modus": modus,
            "produkt": round(roh, 6),
        })
    return korrekturen, zaehler


def wende_an(zeile: dict[str, Any], korrekturen: list[dict[str, Any]]) -> dict[str, Any]:
    """Kopie der Vorhersagezeile mit ersetzten Ereigniszellen."""
    neu = copy.deepcopy(zeile)
    ersatz = {(k["field"], k["arm"]): k["neu"] for k in korrekturen}
    for zelle in (neu.get("predicted") or {}).get("cells") or []:
        key = zellschluessel(zelle)
        if key in ersatz:
            zelle["value"] = ersatz[key]
    return neu


def messe(
    records: dict[str, dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Regel auf alle Records anwenden und gegen das Gold bilanzieren."""
    zaehler: Counter = Counter()
    details: list[dict[str, Any]] = []
    betroffene_records: set[str] = set()

    for rid in sorted(records):
        record = records[rid]
        zeile = predictions.get(rid)
        gold = {}
        for zelle in (record.get("gold") or {}).get("cells") or []:
            wert = zahl(zelle.get("value"))
            if wert is not None:
                gold[zellschluessel(zelle)] = wert
        korrekturen, c = pruefe_record(zeile)
        zaehler.update(c)
        if not korrekturen:
            continue
        betroffene_records.add(rid)
        for k in korrekturen:
            key = (k["field"], k["arm"])
            soll = gold.get(key)
            alt_ok = soll is not None and abs(k["alt"] - soll) <= TOLERANZ
            neu_ok = soll is not None and abs(k["neu"] - soll) <= TOLERANZ
            eintrag = {**k, "gold": soll, "alt_richtig": alt_ok, "neu_richtig": neu_ok}
            if not gold:
                eintrag["wirkung"] = "record_ohne_gold"
            elif soll is None:
                eintrag["wirkung"] = "ohne_goldschluessel"
            elif alt_ok and not neu_ok:
                eintrag["wirkung"] = "richtige_zelle_gebrochen"
            elif not alt_ok and neu_ok:
                eintrag["wirkung"] = "fp_zu_tp"
            elif alt_ok and neu_ok:
                eintrag["wirkung"] = "unveraendert_richtig"
            else:
                eintrag["wirkung"] = "bleibt_falsch"
            details.append(eintrag)

    wirkung = Counter(d["wirkung"] for d in details)
    return {
        "records_geprueft": len(records),
        "records_mit_korrektur": len(betroffene_records),
        "korrekturen": len(details),
        "fp_zu_tp": wirkung["fp_zu_tp"],
        "richtige_zelle_gebrochen": wirkung["richtige_zelle_gebrochen"],
        "bleibt_falsch": wirkung["bleibt_falsch"],
        "ohne_goldschluessel": wirkung["ohne_goldschluessel"],
        "record_ohne_gold": wirkung["record_ohne_gold"],
        "zaehler": dict(zaehler),
        "details": details,
    }


def f1_vergleich(
    records: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Zellbilanz vor und nach der Regel, End-to-End und Conditional."""
    nachher = dict(predictions)
    geaendert = 0
    for record in records:
        rid = str(record["record_id"])
        korrekturen, _ = pruefe_record(predictions.get(rid))
        if korrekturen:
            nachher[rid] = wende_an(predictions[rid], korrekturen)
            geaendert += 1
    aus: dict[str, Any] = {"records_geaendert": geaendert}
    for umfang in ("end_to_end", "conditional"):
        vor = bewerte(records, predictions, umfang=umfang)
        nach = bewerte(records, nachher, umfang=umfang)
        aus[umfang] = {
            "vorher": {k: vor[k] for k in ("tp", "fp", "fn", "f1")},
            "nachher": {k: nach[k] for k in ("tp", "fp", "fn", "f1")},
            "delta_f1": round(nach["f1"] - vor["f1"], 6),
        }
    return aus


def hybrid() -> dict[str, dict[str, Any]]:
    glm = indiziere(lade(GLM))
    p5 = indiziere(lade(P5))
    ids = [str(i) for i in (json.loads(AUSWAHL.read_text(encoding="utf-8")).get("ids") or [])]
    gemischt = dict(glm)
    for rid in ids:
        if rid in p5:
            gemischt[rid] = p5[rid]
    return gemischt


def main() -> int:
    zeilen = lade(RECORDS)
    alle = {str(r["record_id"]): r for r in zeilen}
    gemischt = hybrid()

    ergebnis: dict[str, Any] = {
        "stand": "2026-11-21",
        "frage": "Wie viele der 40 Einheiten-/Skalierungs-FP stellt eine feste Pruefung richtig, "
                 "ohne richtige Zellen zu kosten?",
        "regel": {
            "feld": "*_events",
            "bedingung": "ausgegebener Wert ist keine ganze Zahl",
            "anteil": "0 < v <= 1: k = floor(v * n + 0.5)",
            "prozent": "1 < v <= 100: k = floor(v / 100 * n + 0.5)",
            "n": "vorhergesagte Gruppengroesse desselben Arms im selben Record",
            "uebernahme": "|roh - k| <= 0,05*n (Anteil) bzw. 0,0005*n (Prozent) und 0 <= k <= n",
            "ausschluss": "ganzzahlige Ereigniszahlen werden nie angefasst",
        },
        "vergleich": {},
    }

    ergebnis["vergleich"]["hybrid"] = messe(alle, gemischt)
    ergebnis["vergleich"]["glm_allein"] = messe(alle, indiziere(lade(GLM)))
    ergebnis["vergleich"]["p5_allein"] = messe(alle, indiziere(lade(P5)))
    ergebnis["f1_wirkung"] = f1_vergleich(zeilen, gemischt)

    if FEHLERURSACHEN.exists():
        d = json.loads(FEHLERURSACHEN.read_text(encoding="utf-8"))
        faelle = [f for f in d.get("faelle_fp") or [] if f.get("regel") == "fp_einheit"]
        ereignis = [f for f in faelle if str(f.get("feld") or "").endswith("_events")]
        mittel = [f for f in faelle if not str(f.get("feld") or "").endswith("_events")]
        details = ergebnis["vergleich"]["hybrid"]["details"]
        erreicht = {(x["record_id"], x["field"]): x for x in details}
        ergebnis["zusammensetzung_40"] = {
            "gesamt": len(faelle),
            "ereigniszellen": len(ereignis),
            "mittel_oder_streuung": len(mittel),
            "mittel_records": sorted({f["record_id"] for f in mittel}),
            "von_der_regel_erfasst": sum(1 for f in ereignis if (f["record_id"], f["feld"]) in erreicht),
            "von_der_regel_korrigiert": sum(
                1 for f in ereignis
                if (f["record_id"], f["feld"]) in erreicht
                and erreicht[(f["record_id"], f["feld"])]["wirkung"] == "fp_zu_tp"
            ),
            "hinweis": "Mittel-/Streuungsfaelle skalieren Faktor 100 (g/l gegen mg/dl); der Record "
                       "traegt keine Einheit, deshalb ist die Richtung nicht goldfrei entscheidbar.",
        }

    (HIER / "einheitenpruefung_20261121.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    h = ergebnis["vergleich"]["hybrid"]
    z = ergebnis["zusammensetzung_40"]
    print(f"40 Einheiten-FP: {z['ereigniszellen']} Ereigniszellen, {z['mittel_oder_streuung']} Mittel/Streuung")
    print(f"  erfasst {z['von_der_regel_erfasst']}, davon korrigiert {z['von_der_regel_korrigiert']}")
    print(f"\nHybrid ueber {h['records_geprueft']} Records:")
    print(f"  Ereigniszellen {h['zaehler'].get('ereigniszellen', 0)} | ganzzahlig unberuehrt "
          f"{h['zaehler'].get('ganzzahlig_unberuehrt', 0)} | nicht ganzzahlig {h['zaehler'].get('nicht_ganzzahlig', 0)}")
    print(f"  ohne Gruppengroesse {h['zaehler'].get('ohne_gruppengroesse', 0)} | "
          f"Produkt passt nicht {h['zaehler'].get('produkt_passt_nicht', 0)} | "
          f"ausserhalb der Gruppe {h['zaehler'].get('ausserhalb_der_gruppe', 0)}")
    print(f"  Korrekturen {h['korrekturen']} | FP->TP {h['fp_zu_tp']} | richtige Zellen gebrochen "
          f"{h['richtige_zelle_gebrochen']} | bleibt falsch {h['bleibt_falsch']} | ohne Goldschluessel "
          f"{h['ohne_goldschluessel']} | Record ohne Gold {h['record_ohne_gold']}")
    for d in h["details"]:
        print(f"    {d['record_id']:14s} {d['field']:30s} {d['alt']:>8} -> {d['neu']:>6.0f} "
              f"(n={d['gruppengroesse']:.0f}, gold {d['gold']}, {d['wirkung']})")
    for name in ("glm_allein", "p5_allein"):
        k = ergebnis["vergleich"][name]
        print(f"  {name}: Korrekturen {k['korrekturen']} | FP->TP {k['fp_zu_tp']} | "
              f"gebrochen {k['richtige_zelle_gebrochen']} | bleibt falsch {k['bleibt_falsch']}")
    for umfang, w in ergebnis["f1_wirkung"].items():
        if isinstance(w, dict) and "vorher" in w:
            print(f"  F1 {umfang}: {w['vorher']['f1']:.4f} -> {w['nachher']['f1']:.4f} "
                  f"(TP {w['vorher']['tp']}->{w['nachher']['tp']}, FP {w['vorher']['fp']}->{w['nachher']['fp']})")
    print(f"\ngeschrieben: {HIER / 'einheitenpruefung_20261121.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
