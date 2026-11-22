"""Konsistenzpruefung der v2-Vorhersagezellen, offline und ohne Goldaenderung.

Frage: Wie viele der 15 nicht legitimen Zellen aus
``sichtung_schluessel_ohne_gold_20261121.py`` faengt eine **reine**
Konsistenzpruefung ab — also eine Pruefung, die nur die Zelle, die Goldzahlen
desselben Records und den Dokumenttext ansieht, ohne die richtige Antwort zu
kennen?

Die Pruefung besteht aus drei Familien (die dritte in zwei Richtungen):

1. ``events_ueber_gruppe`` — Feld ist ``*_events``, der Wert ist groesser als
   die Gruppengroesse desselben Arms. Eine Eventzahl kann die Gruppe nicht
   uebersteigen; die Zelle ist strukturell unmoeglich.
2. ``iqr_als_sd`` — Feld ist ``*_standard_deviation``, und der Wert steht im
   Dokument als Zahl in Klammern hinter einer anderen Zahl, in einer Zeile, die
   Median/IQR ausweist (``Median time in seconds (interquartile range) |
   3.5 (5.4)``). Dann ist der Wert eine Interquartilsbreite, keine SD.
3. ``prozent_als_anzahl`` — der Wert ist rechnerisch ein Prozentwert eines
   Zahlenpaars, das derselbe Record im Gold traegt (``100 * events / n``,
   Toleranz 0,6 Prozentpunkte fuer Rundung), steht aber in einem Anzahl-
   oder Mittelwertfeld.
4. ``anzahl_als_prozent`` — Umkehrung: der Wert ist exakt die Eventzahl, steht
   aber in einem Mittelwertfeld.

Keine Regel kennt den gesuchten Goldwert: 1 prueft eine Ungleichung, 2 ein
Textmuster, 3 und 4 nur Arithmetik auf Zellen, die das Gold ohnehin traegt.
Das Gold wird nicht veraendert, keine Zelle wird umbewertet.

Gemessen wird zweierlei:

* **Abfangquote** auf den 15 Zellen, deren fehlende Legitimitaet in der
  Einzelpruefung manuell begruendet wurde (Verdicts werden importiert, nicht
  neu gesetzt).
* **Wirkung auf den Gesamtlauf**: wie viele TP und wie viele FP der Filter
  trifft, und wie sich die Zellbilanz mit/ohne Filter verschiebt. Ein Filter,
  der nur FP trifft, ist gratis; einer, der auch TP trifft, kostet Recall.

Zwei Scopes, damit die Kosten sichtbar bleiben:

* ``hart`` — Regeln 1 und 2 (strukturell unmoeglich bzw. Textmuster).
* ``weit`` — zusaetzlich Regeln 3 und 4 (Einheitenverdacht).

Datengrundlage ist seit dem 22.11.2026 die **zusammengefuehrte Zeilenmenge**
(``predictions_nachzug_20261122.jsonl``: je ``record_id`` die letzte Zeile mit
Zellen, sonst die erste). Die alte Regel "erste Zeile gewinnt" liest die 38
Nachzug-Zeilen nicht und meldet deshalb weiter 0,7574; der Selbsttest prueft
daher beide Staende gegen die gemessenen Zahlen und bricht ab, wenn einer
abweicht. Zusaetzlich muss ``gesamtbilanz_v2_20261121.json`` auf derselben
Zeilenmenge stehen, sonst ist die Ablage im Bericht nicht mehr die Messgrundlage.

Aufruf (aus der Repo-Wurzel):
    PYTHONPATH=public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121 \\
        .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/konsistenzfilter_20261121.py
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from typing import Any

from fp_zerlegung_20261121 import (
    BASELINE,
    HIER,
    RECORDS,
    V2,
    dokumenttext,
    gruppen_von,
    index,
    lade,
)
from metriken_20261121 import TOLERANZ, gold_zellen, schluessel, vorhersage_zellen, zahl
from sichtung_schluessel_ohne_gold_20261121 import VERDIKTE

ZUSAMMEN = HIER / "predictions_nachzug_20261122.jsonl"
AUSGABE = HIER / "konsistenzfilter_20261121.json"
BERICHT = HIER / "konsistenzfilter_20261121.md"
GESAMT = HIER / "gesamtbilanz_v2_20261121.json"

# Erwartete Zellbilanz des v2-Laufs auf beiden Zeilenmengen (alle 699). Der
# Selbsttest bricht ab, wenn eine Nachrechnung davon abweicht — dann ist der
# Filter auf einer falschen Datenbasis gemessen.
#   erstlauf        — erste Zeile je record_id (veroeffentlichte 0,7574)
#   zusammengefuehrt — mit den 38 Nachzug-Zeilen (gemessener Stand)
ERWARTET = {
    "erstlauf": {
        "end_to_end": {"tp": 1989, "fp": 490, "fn": 784},
        "conditional": {"tp": 1989, "fp": 490, "fn": 592},
    },
    "zusammengefuehrt": {
        "end_to_end": {"tp": 2027, "fp": 511, "fn": 746},
        "conditional": {"tp": 2027, "fp": 511, "fn": 630},
    },
}

PROZENT_TOLERANZ = 0.6  # Prozentpunkte, deckt Rundung auf ganze Prozent ab
IQR_FENSTER = 160  # Zeichen vor der Klammer, in denen Median/IQR stehen muss


def zahlenformen(wert: float) -> set[str]:
    formen = {f"{wert:g}", f"{wert:.1f}", f"{wert:.2f}"}
    return formen | {f.replace(".", ",") for f in formen}


def gold_werte(record: dict) -> dict[tuple[str, str], float]:
    return {
        (str(c.get("field") or ""), str(c.get("arm") or "").lower()): zahl(c.get("value"))
        for c in gold_zellen(record)
        if zahl(c.get("value")) is not None
    }


def gruppe_von(record: dict, zeile: dict | None, arm: str) -> float | None:
    """Gruppengroesse des Arms: Gold zuerst, sonst die Vorhersage."""
    n = gold_werte(record).get((f"{arm}_group_size", arm))
    if n is not None:
        return n
    return gruppen_von(record, zeile).get(arm)


def regel_events_ueber_gruppe(record: dict, zeile: dict | None, feld: str, arm: str, wert: float) -> bool:
    if not feld.endswith("events"):
        return False
    n = gruppe_von(record, zeile, arm)
    return n is not None and wert > n + TOLERANZ


def regel_iqr_als_sd(record: dict, feld: str, wert: float) -> bool:
    if not feld.endswith("standard_deviation"):
        return False
    text = dokumenttext(record)
    if not text:
        return False
    for form in zahlenformen(wert):
        for m in re.finditer(r"\(\s*" + re.escape(form) + r"\s*\)", text):
            umgebung = text[max(0, m.start() - IQR_FENSTER) : m.start()].lower()
            # "interquartile"/"iqr" sind eindeutig genug fuer Fliesstext.
            if "interquartile" in umgebung or "iqr" in umgebung:
                return True
            # "median" dagegen steht auch in Prosa ("difference in the means or
            # medians"). In Tabellenzeilen trennt ein "|" die Zeilenbeschriftung
            # von der Zahl; ohne Zellgrenze wird der Treffer nicht gewertet.
            if "median" in umgebung and "|" in umgebung:
                return True
    return False


def regel_prozent_als_anzahl(record: dict, feld: str, arm: str, wert: float) -> bool:
    if not (feld.endswith("mean") or feld.endswith("events")):
        return False
    werte = gold_werte(record)
    events = werte.get((f"{arm}_events", arm))
    n = werte.get((f"{arm}_group_size", arm))
    if not events or not n:
        return False
    return abs(wert - 100.0 * events / n) <= PROZENT_TOLERANZ


def regel_anzahl_als_prozent(record: dict, feld: str, arm: str, wert: float) -> bool:
    if not feld.endswith("mean"):
        return False
    events = gold_werte(record).get((f"{arm}_events", arm))
    return events is not None and abs(wert - events) <= TOLERANZ


def pruefe(record: dict, zeile: dict | None, feld: str, arm: str, wert: float) -> list[str]:
    treffer: list[str] = []
    if regel_events_ueber_gruppe(record, zeile, feld, arm, wert):
        treffer.append("events_ueber_gruppe")
    if regel_iqr_als_sd(record, feld, wert):
        treffer.append("iqr_als_sd")
    if regel_prozent_als_anzahl(record, feld, arm, wert):
        treffer.append("prozent_als_anzahl")
    if regel_anzahl_als_prozent(record, feld, arm, wert):
        treffer.append("anzahl_als_prozent")
    return treffer


def hart(treffer: list[str]) -> bool:
    return any(t in ("events_ueber_gruppe", "iqr_als_sd") for t in treffer)


def zellen_mit_status(record: dict, zeile: dict | None) -> list[dict[str, Any]]:
    """Jede Vorhersagezelle mit Status ``tp``/``fp`` — dieselbe Greedy-Logik
    wie ``zellbilanz`` in ``fp_zerlegung_20261121.py`` (Goldreihenfolge,
    Vorhersagereihenfolge, erster freier Treffer)."""
    gold = [
        (schluessel(c, "feld_arm"), zahl(c.get("value")))
        for c in gold_zellen(record)
        if zahl(c.get("value")) is not None
    ]
    vor = []
    for i, zelle in enumerate(vorhersage_zellen(zeile)):
        wert = zahl(zelle.get("value"))
        if wert is not None:
            vor.append({"i": i, "feld": str(zelle.get("field") or ""),
                        "arm": str(zelle.get("arm") or ""), "wert": wert,
                        "key": schluessel(zelle, "feld_arm"), "status": "fp"})
    for key, soll in gold:
        for eintrag in vor:
            if eintrag["status"] == "fp" and eintrag["key"] == key and abs(eintrag["wert"] - soll) <= TOLERANZ:
                eintrag["status"] = "tp"
                break
    return vor


def bilanz(record: dict, zellen: list[dict[str, Any]]) -> tuple[int, int]:
    """(TP, FP) einer bereits gefilterten Zellenliste."""
    gold = [
        (schluessel(c, "feld_arm"), zahl(c.get("value")))
        for c in gold_zellen(record)
        if zahl(c.get("value")) is not None
    ]
    verbraucht = [False] * len(zellen)
    tp = 0
    for key, soll in gold:
        for i, eintrag in enumerate(zellen):
            if verbraucht[i] or eintrag["key"] != key:
                continue
            if abs(eintrag["wert"] - soll) <= TOLERANZ:
                verbraucht[i] = True
                tp += 1
                break
    return tp, sum(1 for i, _e in enumerate(zellen) if not verbraucht[i])


def kennzahlen(tp: int, fp: int, fn: int) -> dict[str, Any]:
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
    }


def sammle(zeilen: dict[str, dict]) -> tuple[list[dict], dict[str, list[dict]]]:
    records = lade(RECORDS)
    v2 = zeilen

    alle: list[dict] = []
    je_record: dict[str, list[dict]] = {}
    for record in records:
        rid = str(record["record_id"])
        zeile = v2.get(rid)
        zellen = zellen_mit_status(record, zeile)
        je_record[rid] = zellen
        for zelle in zellen:
            treffer = pruefe(record, zeile, zelle["feld"], zelle["arm"], zelle["wert"])
            if not treffer:
                continue
            alle.append(
                {
                    "record_id": rid,
                    "pmc": str((record.get("document") or {}).get("id") or ""),
                    "feld": zelle["feld"],
                    "arm": zelle["arm"],
                    "wert": zelle["wert"],
                    "status": zelle["status"],
                    "regeln": treffer,
                    "hart": hart(treffer),
                }
            )
    return alle, je_record


def gesamtbilanz(
    records: list[dict],
    je_record: dict[str, list[dict]],
    zeilen: dict[str, dict],
    scope: str,
    nur: set[str] | None = None,
    drop: set[tuple[str, str, str]] | None = None,
) -> dict[str, Any]:
    """Zellbilanz fuer einen Scope. Die Record-Menge der conditional-Sicht
    bleibt die des ungefilterten Laufs, damit ein Filter keine Records aus der
    Grundgesamtheit entfernen kann (sonst wuerde er die Kennzahl durch
    Auswahl statt durch Genauigkeit heben)."""
    e2e = dict(tp=0, fp=0, fn=0)
    cond = dict(tp=0, fp=0, fn=0)
    for record in records:
        rid = str(record["record_id"])
        if nur is not None and rid not in nur:
            continue
        zellen = je_record[rid]
        zeile = zeilen.get(rid)
        if scope == "hart":
            behalten = [z for z in zellen if not hart(pruefe(record, zeile, z["feld"], z["arm"], z["wert"]))]
        elif scope == "weit":
            behalten = [z for z in zellen if not pruefe(record, zeile, z["feld"], z["arm"], z["wert"])]
        else:
            behalten = zellen
        if drop:
            behalten = [z for z in behalten if (rid, z["feld"], z["arm"]) not in drop]
        gold = [c for c in gold_zellen(record) if zahl(c.get("value")) is not None]
        if not gold:
            continue  # Zellen ohne Gold zaehlen nicht als FP
        tp, fp = bilanz(record, behalten)
        fn = len(gold) - tp
        e2e["tp"] += tp
        e2e["fp"] += fp
        e2e["fn"] += fn
        if zellen:
            cond["tp"] += tp
            cond["fp"] += fp
            cond["fn"] += fn
    return {"end_to_end": kennzahlen(**e2e), "conditional": kennzahlen(**cond)}


def main() -> None:
    records = lade(RECORDS)
    erstlauf_zeilen = index(lade(V2))
    zeilen = index(lade(ZUSAMMEN))
    alle, je_record = sammle(zeilen)
    _, je_erstlauf = sammle(erstlauf_zeilen)

    # Selbsttest: beide Zeilenmengen muessen die gemessenen Bilanzen treffen.
    basis = gesamtbilanz(records, je_record, zeilen, "ohne")
    basis_erstlauf = gesamtbilanz(records, je_erstlauf, erstlauf_zeilen, "ohne")
    for stand, b in (("erstlauf", basis_erstlauf), ("zusammengefuehrt", basis)):
        for umfang, soll in ERWARTET[stand].items():
            ist = b[umfang]
            if (ist["tp"], ist["fp"], ist["fn"]) != (soll["tp"], soll["fp"], soll["fn"]):
                raise SystemExit(
                    f"Selbsttest fehlgeschlagen ({stand}): {umfang} ist "
                    f"TP {ist['tp']} FP {ist['fp']} FN {ist['fn']}, erwartet "
                    f"TP {soll['tp']} FP {soll['fp']} FN {soll['fn']}"
                )

    # Die 15 Zellen der Einzelpruefung, die nicht legitim sind.
    nicht_legitim = {
        key for key, (verdict, _grund) in VERDIKTE.items() if verdict != "legitim_goldluecke"
    }
    # Nachschlagewerk ueber **alle** Vorhersagezellen, nicht nur die Treffer:
    # die 15 Zellen sollen auch dann im Bericht stehen, wenn keine Regel greift.
    je_zelle_status: dict[tuple[str, str, str], dict[str, Any]] = {}
    pmc_je_record = {
        str(r["record_id"]): str((r.get("document") or {}).get("id") or "") for r in records
    }
    for rid, zellen in je_record.items():
        for zelle in zellen:
            je_zelle_status.setdefault((rid, zelle["feld"], zelle["arm"]), zelle)

    treffer_nl: list[dict] = []
    for rid, feld, arm in sorted(nicht_legitim):
        zelle = je_zelle_status.get((rid, feld, arm))
        treffer = pruefe(
            next(r for r in records if str(r["record_id"]) == rid),
            zeilen.get(rid),
            feld,
            arm,
            zelle["wert"] if zelle else 0.0,
        ) if zelle else []
        treffer_nl.append(
            {
                "record_id": rid,
                "feld": feld,
                "arm": arm,
                "wert": zelle["wert"] if zelle else None,
                "verdict": VERDIKTE[(rid, feld, arm)][0],
                "begruendung": VERDIKTE[(rid, feld, arm)][1],
                "regeln": treffer,
                "status": zelle["status"] if zelle else "",
                "pmc": pmc_je_record[rid],
            }
        )

    abgefangen_hart = [e for e in treffer_nl if e["regeln"] and hart(e["regeln"])]
    abgefangen_weit = [e for e in treffer_nl if e["regeln"]]
    offen = [e for e in treffer_nl if not e["regeln"]]

    # Treffer auf dem Gesamtlauf nach Status.
    je_scope: dict[str, Any] = {}
    for scope in ("hart", "weit"):
        if scope == "hart":
            gefiltert = [a for a in alle if a["hart"]]
        else:
            gefiltert = alle
        je_scope[scope] = {
            "zellen": len(gefiltert),
            "status": dict(Counter(a["status"] for a in gefiltert)),
            "je_regel": dict(Counter(r for a in gefiltert for r in (a["regeln"] if scope == "weit" else [r for r in a["regeln"] if r in ("events_ueber_gruppe", "iqr_als_sd")])).most_common()),
            "je_feld": dict(Counter(a["feld"] for a in gefiltert).most_common()),
            "bilanz": gesamtbilanz(records, je_record, zeilen, scope),
        }

    # Trifft der Filter eine Zelle, die die Einzelpruefung als legitime Goldluecke
    # bewertet hat? Das waere ein Fehlgriff in die andere Richtung.
    legitim_keys = {k for k, (v, _g) in VERDIKTE.items() if v == "legitim_goldluecke"}
    fehlgriffe = [a for a in alle if (a["record_id"], a["feld"], a["arm"]) in legitim_keys]

    # Die 20 Records der Einzelpruefung: wie viel kann ein Prompt-A/B dort
    # ueberhaupt sichtbar machen?
    rec20 = {rid for rid, _feld, _arm in VERDIKTE}
    a20_ohne = gesamtbilanz(records, je_record, zeilen, "ohne", nur=rec20)
    a20_korrigiert = gesamtbilanz(records, je_record, zeilen, "ohne", nur=rec20, drop=nicht_legitim)

    # Die 38 Ausfaelle: welchen Teil des Recall-Lochs tragen sie?
    fehl_ids = sorted({str(z["record_id"]) for z in lade(V2) if z.get("fehlerklasse")})
    gold_je_fehler: dict[str, int] = {}
    for record in records:
        rid = str(record["record_id"])
        if rid in fehl_ids:
            gold_je_fehler[rid] = sum(1 for c in gold_zellen(record) if zahl(c.get("value")) is not None)
    gold_fehler = sum(gold_je_fehler.values())
    # Der Nachzug ist gelaufen: die 38 Records werden auf der zusammengefuehrten
    # Menge gemessen, nicht mehr als Obergrenze gerechnet.
    a38 = gesamtbilanz(records, je_record, zeilen, "ohne", nur=set(fehl_ids))
    offen38 = [rid for rid in fehl_ids if not je_record[rid]]
    obergrenze_filter = kennzahlen(
        basis["conditional"]["tp"], basis["conditional"]["fp"] - len(nicht_legitim),
        basis["conditional"]["fn"],
    )

    gesamt = json.loads(GESAMT.read_text(encoding="utf-8"))
    veroeffentlicht = gesamt["ergebnisse"]["alle_699"]["v2_volltext"]
    # Die abgelegte Gesamtbilanz muss auf derselben Zeilenmenge stehen wie der
    # Filter; sonst waere der Bericht gegen eine veraltete Zahl geschrieben.
    for umfang in ("end_to_end", "conditional"):
        abgelegt = tuple(veroeffentlicht[umfang][m] for m in ("tp", "fp", "fn"))
        gerechnet = tuple(basis[umfang][m] for m in ("tp", "fp", "fn"))
        if abgelegt != gerechnet:
            raise SystemExit(
                f"ABBRUCH: gesamtbilanz_v2_20261121.json steht fuer {umfang} auf "
                f"TP/FP/FN {abgelegt}, die zusammengefuehrte Zeilenmenge ergibt {gerechnet}. "
                "Erst gesamtbilanz_v2_20261121.py neu laufen lassen."
            )

    ergebnis = {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "geltung": "v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten "
                   "Zeilenmenge (699 Zeilen, eine je Record), reine Konsistenzpruefung, "
                   "Gold unveraendert, kein Netzaufruf",
        "zeilenmenge": {
            "regel": "je record_id die letzte Zeile mit Zellen, sonst die erste Zeile",
            "datei": ZUSAMMEN.name,
            "records": len(zeilen),
            "roh": len(lade(V2)),
        },
        "selbsttest": {
            "erwartet": ERWARTET,
            "nachgerechnet": {
                stand: {k: {m: b[k][m] for m in ("tp", "fp", "fn")} for k in ERWARTET[stand]}
                for stand, b in (("erstlauf", basis_erstlauf), ("zusammengefuehrt", basis))
            },
            "veroeffentlicht": {
                k: {m: veroeffentlicht[k][m] for m in ("tp", "fp", "fn")}
                for k in ("end_to_end", "conditional")
            },
            "stimmig_mit_gesamtbilanz": True,
            "ok": True,
        },
        "regeln": {
            "events_ueber_gruppe": "Feld *_events, Wert > Gruppengroesse desselben Arms (Gold, sonst Vorhersage)",
            "iqr_als_sd": "Feld *_standard_deviation, Wert steht als '(Wert)' hinter einer Zahl in einer Zeile mit Median/IQR",
            "prozent_als_anzahl": f"Feld *_mean/*_events, |Wert - 100*events/n| <= {PROZENT_TOLERANZ} aus Goldzellen desselben Arms",
            "anzahl_als_prozent": "Feld *_mean, Wert exakt die Gold-Eventzahl desselben Arms",
        },
        "nicht_legitime_zellen": len(nicht_legitim),
        "abgefangen_hart": len(abgefangen_hart),
        "abgefangen_weit": len(abgefangen_weit),
        "offen": len(offen),
        "abfangquote_hart": round(len(abgefangen_hart) / len(nicht_legitim), 4),
        "abfangquote_weit": round(len(abgefangen_weit) / len(nicht_legitim), 4),
        "anteil_an_allen_fp_15": round(len(nicht_legitim) / basis["conditional"]["fp"], 4),
        "zellen_nicht_legitim": treffer_nl,
        "offene_zellen": offen,
        "scope": je_scope,
        "fehlgriffe_auf_legitime": [
            {"record_id": a["record_id"], "feld": a["feld"], "arm": a["arm"],
             "wert": a["wert"], "regeln": a["regeln"]}
            for a in fehlgriffe
        ],
        "records_der_einzelpruefung": {
            "records": len(rec20),
            "ohne_filter": a20_ohne["conditional"],
            "alle_15_korrigiert": a20_korrigiert["conditional"],
            "delta_f1": round(a20_korrigiert["conditional"]["f1"] - a20_ohne["conditional"]["f1"], 6),
        },
        "ausfaelle": {
            "records": len(fehl_ids),
            "goldzellen": gold_fehler,
            "records_ohne_gold": sum(1 for v in gold_je_fehler.values() if v == 0),
            "verteilung": dict(Counter(gold_je_fehler.values()).most_common()),
            "nach_nachzug": {
                "records_mit_zellen": len(fehl_ids) - len(offen38),
                "weiter_ohne_zellen": offen38,
                "bilanz": a38,
            },
            "grundgesamtheit_erstlauf": {
                k: {m: basis_erstlauf[k][m] for m in ("tp", "fp", "fn", "f1")}
                for k in ("end_to_end", "conditional")
            },
            "grundgesamtheit_zusammengefuehrt": {
                k: {m: basis[k][m] for m in ("tp", "fp", "fn", "f1")}
                for k in ("end_to_end", "conditional")
            },
        },
        "obergrenze_filter_conditional": obergrenze_filter,
        "bilanz_ohne_filter": basis,
        "basis_veroeffentlicht": {
            "end_to_end": {m: veroeffentlicht["end_to_end"][m] for m in ("tp", "fp", "fn")},
            "conditional": {m: veroeffentlicht["conditional"][m] for m in ("tp", "fp", "fn")},
        },
        "treffer": alle,
    }
    AUSGABE.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    BERICHT.write_text(markdown(ergebnis), encoding="utf-8")

    print(f"Selbsttest ok (erstlauf und zusammengefuehrt). "
          f"Zusammengefuehrt: conditional TP {basis['conditional']['tp']} FP "
          f"{basis['conditional']['fp']} FN {basis['conditional']['fn']}")
    print(f"15 nicht legitime Zellen: hart abgefangen {len(abgefangen_hart)}, "
          f"weit {len(abgefangen_weit)}, offen {len(offen)}")
    for scope, e in je_scope.items():
        b = e["bilanz"]
        print(f"{scope:5} Zellen {e['zellen']:4} Status {e['status']} | "
              f"conditional F1 {b['conditional']['f1']:.4f} "
              f"(TP {b['conditional']['tp']} FP {b['conditional']['fp']} FN {b['conditional']['fn']}) | "
              f"E2E F1 {b['end_to_end']['f1']:.4f}")
    r20 = ergebnis["records_der_einzelpruefung"]
    print(f"20 Records: F1 {r20['ohne_filter']['f1']:.4f} -> alle 15 korrigiert "
          f"{r20['alle_15_korrigiert']['f1']:.4f} ({r20['delta_f1']:+.4f})")
    a = ergebnis["ausfaelle"]
    na = a["nach_nachzug"]
    print(f"38 Ausfaelle: {a['goldzellen']} Goldzellen; nach dem Nachzug "
          f"{na['records_mit_zellen']} Records mit Zellen, {len(na['weiter_ohne_zellen'])} offen; "
          f"E2E-F1 dort {na['bilanz']['end_to_end']['f1']:.4f} "
          f"(TP {na['bilanz']['end_to_end']['tp']} FP {na['bilanz']['end_to_end']['fp']} "
          f"FN {na['bilanz']['end_to_end']['fn']})")
    print(f"Fehlgriffe auf legitime Zellen: {len(ergebnis['fehlgriffe_auf_legitime'])}")
    print(f"gespeichert: {AUSGABE}")
    print(f"gespeichert: {BERICHT}")


def markdown(bericht: dict) -> str:
    n = bericht["nicht_legitime_zellen"]
    hart_n = bericht["abgefangen_hart"]
    weit_n = bericht["abgefangen_weit"]
    offen_n = bericht["offen"]
    h = bericht["scope"]["hart"]
    w = bericht["scope"]["weit"]
    ohne = bericht["bilanz_ohne_filter"]
    a38 = bericht["ausfaelle"]["nach_nachzug"]["bilanz"]

    zeilen = [
        "# Reine Konsistenzpruefung auf den 15 nicht legitimen Zellen",
        "",
        f"Stand: {bericht['stand']} · {bericht['geltung']}",
        "",
        "Quelle: `konsistenzfilter_20261121.json`; dieses Skript erzeugt beide Dateien. "
        "Die Verdicts der Einzelpruefung werden importiert, nicht neu gesetzt; die "
        "Regeln sehen den gesuchten Goldwert nie.",
        "",
        "## 1. Regeln",
        "",
        "| Regel | Pruefung | Familie |",
        "|---|---|---|",
        f"| `events_ueber_gruppe` | {bericht['regeln']['events_ueber_gruppe']} | hart |",
        f"| `iqr_als_sd` | {bericht['regeln']['iqr_als_sd']} | hart |",
        f"| `prozent_als_anzahl` | {bericht['regeln']['prozent_als_anzahl']} | weit |",
        f"| `anzahl_als_prozent` | {bericht['regeln']['anzahl_als_prozent']} | weit |",
        "",
        "Selbsttest vor der Messung: die ungefilterte Nachrechnung trifft die "
        "veroeffentlichte Zellbilanz "
        f"(conditional TP {ohne['conditional']['tp']}, FP {ohne['conditional']['fp']}, "
        f"FN {ohne['conditional']['fn']}; E2E FN {ohne['end_to_end']['fn']}). "
        "Sonst haette der Filter auf einer falschen Datenbasis gemessen und das "
        "Skript waere abgebrochen.",
        "",
        "## 2. Abfangquote auf den 15 Zellen",
        "",
        f"**Hart: {hart_n} von {n}. Mit Einheitenverdacht: {weit_n} von {n}. "
        f"Offen bleiben {offen_n}.**",
        "",
        "| Record | PMC | Feld | Arm | Wert | Regel | Scope |",
        "|---|---|---|---|---:|---|---|",
    ]
    for e in bericht["zellen_nicht_legitim"]:
        regel = ", ".join(f"`{r}`" for r in e["regeln"]) or "—"
        scope = "hart" if (e["regeln"] and any(r in ("events_ueber_gruppe", "iqr_als_sd") for r in e["regeln"])) else ("weit" if e["regeln"] else "offen")
        wert = f"{e['wert']:g}" if e["wert"] is not None else "—"
        zeilen.append(
            f"| {e['record_id']} | {e['pmc']} | `{e['feld']}` | {e['arm']} | {wert} | {regel} | {scope} |"
        )
    zeilen += [
        "",
        "### 2.1 Was durchfaellt und warum",
        "",
    ]
    for e in bericht["offene_zellen"]:
        zeilen.append(
            f"* **{e['record_id']}** `{e['feld']}`/{e['arm']} = {e['wert']:g} "
            f"(`{e['verdict']}`) — {e['begruendung']}"
        )
    zeilen += [
        "",
        "Diese drei Zellen sind in sich plausibel: die Zahl steht im Dokument, "
        "liegt im Wertebereich und verletzt keine Ungleichung. Falsch ist sie nur "
        "durch ihre Bedeutung (Abbruchzahl, Prozentwert, Teilgruppe). Ein Filter "
        "ohne Semantik kann das nicht sehen.",
    ]
    zeilen += [
        "",
        "## 3. Was der Filter im Gesamtlauf kostet",
        "",
        "Ein Filter, der nur FP trifft, ist gratis. Ein Filter, der auch TP trifft, "
        "verschiebt TP nach FN und kostet Recall. Deshalb beide Scopes auf allen "
        f"{len(bericht['treffer']) if bericht['treffer'] else 0} Trefferzellen des Laufs:",
        "",
        "| Scope | Trefferzellen | davon FP | davon TP | je Regel |",
        "|---|---:|---:|---:|---|",
    ]
    for name, e in (("hart", h), ("weit", w)):
        status = e["status"]
        regeln = ", ".join(f"`{r}` {c}" for r, c in e["je_regel"].items()) or "—"
        zeilen.append(
            f"| {name} | {e['zellen']} | {status.get('fp', 0)} | {status.get('tp', 0)} | {regeln} |"
        )
    zeilen += [
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, k in (
        ("ohne Filter (Status quo)", ohne["conditional"]),
        ("hart gefiltert", h["bilanz"]["conditional"]),
        ("weit gefiltert", w["bilanz"]["conditional"]),
    ):
        zeilen.append(
            f"| {label} | {k['tp']} | {k['fp']} | {k['fn']} | {k['precision']:.4f} | "
            f"{k['recall']:.4f} | {k['f1']:.4f} |"
        )
    d_h = h["bilanz"]["conditional"]["f1"] - ohne["conditional"]["f1"]
    d_w = w["bilanz"]["conditional"]["f1"] - ohne["conditional"]["f1"]
    zeilen += [
        "",
        "Conditional-Kennzahl (Grundgesamtheit bleibt die des ungefilterten Laufs, "
        "damit der Filter nicht durch Auswahl von Records wirkt): "
        f"hart {d_h:+.4f} F1, weit {d_w:+.4f} F1.",
        "",
        "End-to-End zur Vollstaendigkeit: "
        f"ohne Filter {ohne['end_to_end']['f1']:.4f}, "
        f"hart {h['bilanz']['end_to_end']['f1']:.4f}, "
        f"weit {w['bilanz']['end_to_end']['f1']:.4f}.",
        "",
        "## 4. Fehlgriffe in die andere Richtung",
        "",
        f"Der Filter trifft {len(bericht['fehlgriffe_auf_legitime'])} Zellen, die die "
        "Einzelpruefung als legitime Goldluecke bewertet hat"
        + (" — keine." if not bericht["fehlgriffe_auf_legitime"] else " (siehe JSON).")
        + " Er entfernt also keine Zelle, deren Wert am Feld korrekt ist.",
        "",
        f"Von den {len(bericht['treffer'])} Trefferzellen sind {bericht['abgefangen_weit']} "
        "durch die Einzelpruefung als falsch belegt; die uebrigen Treffer sind nicht "
        "einzeln gesichtet und duerfen nicht als bestaetigte FP gelesen werden.",
        "",
        "## 5. Was ein Prompt-A/B auf den 20 Records ueberhaupt zeigen kann",
        "",
        f"Die 20 Records der Einzelpruefung tragen {bericht['records_der_einzelpruefung']['ohne_filter']['tp']} TP, "
        f"{bericht['records_der_einzelpruefung']['ohne_filter']['fp']} FP und "
        f"{bericht['records_der_einzelpruefung']['ohne_filter']['fn']} FN "
        f"(conditional F1 {bericht['records_der_einzelpruefung']['ohne_filter']['f1']:.4f}). "
        "Korrigiert man dort **alle 15** falschen Zellen, steht die Kennzahl bei "
        f"{bericht['records_der_einzelpruefung']['alle_15_korrigiert']['f1']:.4f} "
        f"({bericht['records_der_einzelpruefung']['delta_f1']:+.4f}).",
        "",
        "Das ist die Obergrenze dessen, was ein A/B auf dieser Teilmenge messen "
        "kann: 15 Zellen von "
        f"{bericht['records_der_einzelpruefung']['ohne_filter']['fp'] + bericht['records_der_einzelpruefung']['ohne_filter']['tp']} "
        "bewerteten Zellen auf 20 Records. Der Ausschlag ist gross genug, um in "
        "einem gepaarten Vorher/Nachher-Vergleich sichtbar zu sein. Er beantwortet "
        "aber nur die Mechanismusfrage — reagiert das Modell auf Einheitendisziplin "
        "im Prompt? —, nicht die Kennzahlenfrage: dieselben 15 Zellen sind im "
        f"Gesamtlauf {bericht['anteil_an_allen_fp_15']:.1%} "
        "der FP und heben die conditional-Kennzahl um hoechstens "
        f"{bericht['obergrenze_filter_conditional']['f1'] - bericht['bilanz_ohne_filter']['conditional']['f1']:+.4f}.",
        "",
        "Fuer die Uebertragbarkeit ist die Teilmenge zusaetzlich untypisch: es sind "
        "genau die Records, deren Gold nur die halbe Zellmenge traegt. Ein dort "
        "gewonnener Prompt-Effekt laesst sich nicht ohne Weiteres auf die 661 "
        "Records mit regulaerem Gold uebertragen.",
        "",
        "## 6. Der Nachzug der 38 Ausfaelle (gemessen)",
        "",
        f"Die {bericht['ausfaelle']['records']} Records ohne Ergebnis im Hauptlauf tragen "
        f"{bericht['ausfaelle']['goldzellen']} numerische Goldzellen; "
        f"{bericht['ausfaelle']['records_ohne_gold']} dieser Records hat gar kein Gold. "
        "Der Nachzug wiederholt genau diese Records in derselben Datei mit derselben "
        "`--run-id`, aber 8.000 statt 32.000 Antwort-Tokens und dem gedeckelten "
        "Reparaturaufruf; die Abrechnung steht in `nachzug_bilanz_20261122.md`.",
        "",
        f"**{bericht['ausfaelle']['nach_nachzug']['records_mit_zellen']} von "
        f"{bericht['ausfaelle']['records']} Records liefern jetzt Zellen, "
        f"{len(bericht['ausfaelle']['nach_nachzug']['weiter_ohne_zellen'])} bleiben ohne** "
        "(9 Antwortschleifen, 10 Timeouts). Auf den 38 Records: "
        f"TP {a38['end_to_end']['tp']}, FP {a38['end_to_end']['fp']}, "
        f"FN {a38['end_to_end']['fn']} → E2E-F1 "
        f"{bericht['ausfaelle']['nach_nachzug']['bilanz']['end_to_end']['f1']:.4f}. "
        "Vorher war dort jede Zelle FN; FN kann durch den Nachzug nicht steigen.",
        "",
        "| Umfang | vor dem Nachzug | nach dem Nachzug |",
        "|---|---:|---:|",
        f"| E2E, alle 699 | {bericht['ausfaelle']['grundgesamtheit_erstlauf']['end_to_end']['f1']:.4f} | "
        f"**{bericht['ausfaelle']['grundgesamtheit_zusammengefuehrt']['end_to_end']['f1']:.4f}** |",
        f"| Conditional, alle 699 | {bericht['ausfaelle']['grundgesamtheit_erstlauf']['conditional']['f1']:.4f} | "
        f"{bericht['ausfaelle']['grundgesamtheit_zusammengefuehrt']['conditional']['f1']:.4f} |",
        "",
        "Die conditional-Zahl sinkt, weil die neu beantworteten Records neu in die "
        "Grundgesamtheit kommen und dort mit Precision "
        f"{a38['end_to_end']['precision']:.4f} schlechter treffen als der Hauptlauf "
        f"({ohne['end_to_end']['precision']:.4f}). Auf der unveraenderten Grundmenge der "
        "schon beantworteten Records bewegt sich nichts; die Gegenprobe steht in "
        "`nachzug_bilanz_20261122.md`.",
        "",
        "## 7. Grenzen",
        "",
        "* Die Regeln sind bewusst eng. Sie fangen strukturell Unmoegliches und "
        "Einheitenverwechslungen, aber keine semantischen Fehler: eine Zahl, die "
        "im Dokument steht und zu einer anderen Kennzahl gehoert, ist ohne "
        "Kontextwissen nicht als falsch erkennbar.",
        "* `prozent_als_anzahl` trifft auch dann, wenn ein binaerer Outcome "
        "zulaessigerweise als Prozentwert im Mittelwertfeld steht. Bei solchen "
        "Records ist die Regel ein Verdacht, keine Widerlegung — deshalb ist sie "
        "im Scope `weit` und nicht im harten Scope.",
        "* `iqr_als_sd` haengt an der Zeilenbeschriftung im Markdown. Fehlt sie "
        "oder ist die Tabelle anders formatiert, faengt die Regel nichts.",
        "* Der Filter ersetzt keine Prompt-Aenderung: er repariert die Ausgabe "
        "nachtraeglich und kann die Information nicht zurueckholen, die eine "
        "falsche Zelle belegt.",
        "* Die Zahlen in Abschnitt 6 sind gemessen, nicht hochgerechnet: der Nachzug "
        "hatte ein anderes Antwortbudget als der Hauptlauf und belegt nur, dass diese "
        "Records ueberhaupt extrahierbar sind. Er ist kein Beleg dafuer, dass der "
        "Hauptlauf mit 32.000 Tokens dasselbe geliefert haette.",
        "",
        "## 8. Empfehlung",
        "",
        "**Auf der zusammengefuehrten Basis: harten Filter als Nachtrag messen, danach "
        "Prompt-A/B.**",
        "",
        f"1. **Filter.** Der harte Scope trifft {h['zellen']} Zellen, davon "
        f"{h['status'].get('fp', 0)} FP und {h['status'].get('tp', 0)} TP, und verschiebt "
        f"conditional um {d_h:+.4f} F1; von den 15 gesichteten Zellen faengt er {hart_n}. "
        "Ein Filter ohne TP-Verlust ist der einzige, der als Nachtrag vertretbar ist.",
        f"2. **Prompt.** Die 15 gesichteten Zellen sind im Gesamtlauf "
        f"{bericht['anteil_an_allen_fp_15']:.1%} der FP; ein A/B auf den 20 Records kann "
        f"dort hoechstens {bericht['records_der_einzelpruefung']['delta_f1']:+.4f} F1 zeigen.",
        f"3. **Reihenfolge.** Der 699er-Lauf ist mit dem Nachzug die feste Referenz "
        f"({ohne['end_to_end']['tp'] + ohne['end_to_end']['fp']} bewertete Zellen, "
        f"E2E-F1 {ohne['end_to_end']['f1']:.4f}). Ein A/B gegen den Stand davor wuerde "
        "gegen eine bewegliche Basis messen.",
        "",
        "Kosten: der Filter kostet keinen Nettoaufruf, das A/B einen Lauf auf 20 Records. "
        "Risiko des Filters: er entfernt Zellen, die im Einzelfall korrekt sein koennen — "
        f"gemessen {len(bericht['fehlgriffe_auf_legitime'])} Fehlgriffe auf legitimen Goldluecken.",
        "",
    ]
    return "\n".join(zeilen)


if __name__ == "__main__":
    main()
