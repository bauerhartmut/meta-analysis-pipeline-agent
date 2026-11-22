"""Einzelpruefung der v2-Zellen mit der Ursache ``schluessel_ohne_gold``.

Frage: Extrahiert v2 an diesen Zellen legitime Werte, die das Gold nicht
annotiert hat — oder sind es echte Fehlzuordnungen (falscher Arm, falsches
Feld, erfundene Zahl)?

Vorgehen, offline und ohne Goldaenderung:

1. Dieselbe Zellbilanz und dieselbe Ursachen-Heuristik wie in
   ``fp_zerlegung_20261121.py`` (Import, keine Kopie). Die Heuristik wird
   **nicht** nachjustiert. Gelesen wird die **zusammengefuehrte Zeilenmenge**
   (``index_zusammengefuehrt``: je ``record_id`` die letzte Zeile mit Zellen,
   sonst die erste); der alte Stand "erste Zeile gewinnt" liest die 38
   Nachzug-Zeilen nicht und liefert eine andere Zellmenge.
2. Fuer jede Zelle werden Rohgold, der Goldwert des anderen Arms, die
   Prozent-Entsprechung zu den Gold-Events und bis zu drei Textstellen
   gesammelt. Zusaetzlich wird geprueft, ob die Zahl mit Wortgrenzen im Text
   steht — die Heuristik sucht nur nach Teilstrings und findet bei ganzen
   Zahlen auch "11" in "115 %".
3. Jede Zelle bekommt eine **manuelle** Sichtung (``VERDIKTE``) mit einer
   Begruendung am Dokumenttext. Nur diese entscheidet ueber legitim / nicht
   legitim; die Metrik bleibt unveraendert.
4. Die Sensitivitaet fuer die conditional-Kennzahl wird aus TP/FP/FN der
   Gesamtbilanz gerechnet, nicht neu bewertet.

Aufruf (aus der Repo-Wurzel):
    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/sichtung_schluessel_ohne_gold_20261121.py
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

from fp_zerlegung_20261121 import (
    BASELINE,
    ERWARTET,
    HIER,
    RECORDS,
    V2,
    dokumenttext,
    gruppen_von,
    index,
    index_zusammengefuehrt,
    klassifiziere,
    lade,
    zellbilanz,
)
from metriken_20261121 import TOLERANZ, gold_zellen, schluessel, zahl

AUSGABE = HIER / "sichtung_schluessel_ohne_gold_20261121.json"
BERICHT = HIER / "sichtung_schluessel_ohne_gold_20261121.md"
GESAMT = HIER / "gesamtbilanz_v2_20261121.json"

# Schluessel: (record_id, feld, arm) -> (verdict, begruendung).
# verdict:
#   "legitim_goldluecke"      Wert gehoert an diese Zelle, Gold annotiert sie nicht
#   "zahl_richtig_feld_falsch" Zahl steht im Dokument, aber am falschen Feld
#                             (Prozent statt Anzahl, IQR statt SD)
#   "zahl_falsch_fremd"       Zahl gehoert zu einer anderen Kennzahl/Gruppe
VERDIKTE: dict[tuple[str, str, str], tuple[str, str]] = {
    # --- Gruppengroessen, die das Gold gar nicht annotiert (nur Mittelwerte/SD) ---
    ("yun2024:468", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:468", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:469", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:469", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:470", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:470", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:471", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:471", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:480", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    ("yun2024:480", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Table 1 nennt 'Balance group (n = 19)' und 'Relaxation group (n = 21)'; das Gold annotiert fuer diesen Record nur Mittelwert und SD, keine Gruppengroessen.",
    ),
    # --- Gruppengroessen in PMC5773985 ---
    ("yun2024:655", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:655", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:656", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:656", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:657", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:657", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:659", "intervention_group_size", "intervention"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    ("yun2024:659", "comparator_group_size", "comparator"): (
        "legitim_goldluecke",
        "Text nennt 'Group I (25 patients)' und 'Group II (25 patients)'; das Gold annotiert nur Mittelwerte und SD.",
    ),
    # --- Outcome-Werte, die das Gold gar nicht annotiert (nur Gruppengroessen) ---
    ("yun2024:530", "intervention_mean", "intervention"): (
        "legitim_goldluecke",
        "Der Outcome selbst: 'WBC (-7.6 C)' ist die Tskin-Aenderung der Ganzkoerper-Gruppe; das Gold annotiert nur die Gruppengroessen 10/10.",
    ),
    ("yun2024:530", "comparator_mean", "comparator"): (
        "legitim_goldluecke",
        "Der Outcome selbst: 'PBC (-1.5 C)' ist die Tskin-Aenderung der Teilkoerper-Gruppe; das Gold annotiert nur die Gruppengroessen 10/10.",
    ),
    ("yun2024:560", "comparator_mean", "comparator"): (
        "legitim_goldluecke",
        "'The LIrr index in our experiment was 0.2 after placebo' ist der Outcome-Wert (Learned irrelevance index); das Gold annotiert nur die Gruppengroessen 15/15.",
    ),
    ("yun2024:403", "intervention_mean", "intervention"): (
        "legitim_goldluecke",
        "'MVC in the lemon verbena group was reduced by 11%' ist der Outcome (Muskelkraftverlust) als Prozentwert; das Gold annotiert nur die Gruppengroessen 20/20.",
    ),
    ("yun2024:403", "comparator_mean", "comparator"): (
        "legitim_goldluecke",
        "'Muscle strength was reduced by 21% in placebo group' ist derselbe Outcome fuer den Placebo-Arm; das Gold annotiert nur die Gruppengroessen 20/20.",
    ),
    # --- Zahl richtig, aber als Prozent in ein Anzahl-/Mittelwertfeld gelegt ---
    ("yun2024:153", "intervention_mean", "intervention"): (
        "zahl_richtig_feld_falsch",
        "42.5% ist 17/40 — also die Gold-Events als Prozent. Das Gold annotiert die Groesse bereits als events; die Zelle ist eine Feld-/Einheitenverwechslung, keine Goldluecke.",
    ),
    ("yun2024:153", "comparator_mean", "comparator"): (
        "zahl_richtig_feld_falsch",
        "17.5% ist 7/40 — die Gold-Events als Prozent. Feld-/Einheitenverwechslung, keine Goldluecke.",
    ),
    ("yun2024:370", "intervention_mean", "intervention"): (
        "zahl_richtig_feld_falsch",
        "59 ist 35/59, also die Gold-Events als Prozent (Tabelle 'Diabetes, % | 52 | 59'). Feld-/Einheitenverwechslung.",
    ),
    ("yun2024:370", "comparator_mean", "comparator"): (
        "zahl_richtig_feld_falsch",
        "52 ist 33/64 = 51,6% (gerundet) — die Gold-Events als Prozent. Feld-/Einheitenverwechslung.",
    ),
    ("yun2024:377", "intervention_mean", "intervention"): (
        "zahl_richtig_feld_falsch",
        "25 und 19 sind die Prozentwerte der Tabelle 'Medications, %' (Zeile Digoxin) und zugleich exakt die Gold-Events; das Gold selbst trennt Prozent und Anzahl hier nicht sauber. Feldverwechslung, keine Goldluecke.",
    ),
    ("yun2024:377", "comparator_mean", "comparator"): (
        "zahl_richtig_feld_falsch",
        "19 stammt aus derselben Prozentzeile 'Digoxin' und ist zugleich die Gold-Eventzahl. Feldverwechslung, keine Goldluecke.",
    ),
    ("yun2024:389", "intervention_mean", "intervention"): (
        "zahl_richtig_feld_falsch",
        "80 ist 86/108 — die Gold-Events als Prozent; der Outcome ist selbst ein Prozentwert (kontrollierter Blutdruck). Feld-/Einheitenverwechslung.",
    ),
    ("yun2024:389", "comparator_mean", "comparator"): (
        "zahl_richtig_feld_falsch",
        "71 ist 175/246 = 71,1% — die Gold-Events als Prozent. Feld-/Einheitenverwechslung.",
    ),
    # --- Eindeutig falsch ---
    ("yun2024:378", "intervention_events", "intervention"): (
        "zahl_falsch_fremd",
        "78 stammt aus der Baseline-Tabelle ('ACEI or ARB | 69 | 78', Prozent) und ist als Eventzahl groesser als die Gruppengroesse 59 — unmoeglich.",
    ),
    ("yun2024:378", "comparator_events", "comparator"): (
        "zahl_falsch_fremd",
        "69 stammt aus derselben Prozentzeile und ist als Eventzahl groesser als die Gruppengroesse 64 — unmoeglich.",
    ),
    ("yun2024:462", "intervention_mean", "intervention"): (
        "zahl_falsch_fremd",
        "13 ist die Zahl der Studienabbrueche im VitD/Cal-Arm ('13 in VitD/Cal and 12 in placebo'), nicht der Outcome (Gesamtcholesterin).",
    ),
    ("yun2024:462", "comparator_mean", "comparator"): (
        "zahl_falsch_fremd",
        "14 ist der Anteil metabolisches Syndrom in Woche 48 ('20 participants (14%)'), nicht der Outcome (Gesamtcholesterin).",
    ),
    ("yun2024:515", "comparator_group_size", "comparator"): (
        "zahl_falsch_fremd",
        "41 ist die regionale Placebo-Teilgruppe 'North America, n = 41'; die Placebo-Gruppe hat n = 117. Falscher Bezug.",
    ),
    ("yun2024:630", "intervention_standard_deviation", "intervention"): (
        "zahl_richtig_feld_falsch",
        "5.4 ist die Interquartilsbreite aus '3.5 (5.4)' — die Tabelle nennt Median (IQR), keine Standardabweichung.",
    ),
    ("yun2024:630", "comparator_standard_deviation", "comparator"): (
        "zahl_richtig_feld_falsch",
        "3.9 ist die Interquartilsbreite aus '3.6 (3.9)' — die Tabelle nennt Median (IQR), keine Standardabweichung.",
    ),
}

FELD_WOERTER = {
    "group_size": ("random", "assigned", "allocated", "patients", "participants", "n =", "n=", "enrolled"),
    "mean": ("mean", "average", "change", "score", "baseline"),
    "standard_deviation": ("sd", "s.d.", "standard deviation", "±"),
    "events": ("event", "death", "died", "mi", "mace", "outcome"),
}

ARM_WOERTER = {
    "intervention": ("intervention", "treatment", "treated", "verum", "active", "drug", "therapy"),
    "comparator": ("control", "placebo", "comparator", "usual care", "standard care", "sham"),
}


def schnipsel(text: str, wert: float, feld: str, arm: str, max_n: int = 3) -> list[dict[str, Any]]:
    """Bis zu ``max_n`` Textstellen der Zahl, nach Feld-/Armnaehe sortiert."""
    if not text:
        return []
    formen = {f"{wert:g}", f"{wert:.1f}", f"{wert:.2f}"}
    formen |= {f.replace(".", ",") for f in formen}
    muster = re.compile("|".join(re.escape(f) for f in sorted(formen, key=len, reverse=True)))
    feld_art = next((k for k in FELD_WOERTER if feld.endswith(k)), "")
    treffer: list[tuple[int, dict[str, Any]]] = []
    for m in muster.finditer(text):
        start, ende = max(0, m.start() - 160), min(len(text), m.end() + 160)
        umgebung = text[start:ende]
        klein = umgebung.lower()
        punkte = sum(1 for w in FELD_WOERTER.get(feld_art, ()) if w in klein)
        punkte += 2 * sum(1 for w in ARM_WOERTER.get(arm, ()) if w in klein)
        treffer.append(
            (
                punkte,
                {
                    "stelle": m.start(),
                    "punkte": punkte,
                    "text": re.sub(r"\s+", " ", umgebung).strip(),
                },
            )
        )
    gesehen: set[str] = set()
    aus: list[dict[str, Any]] = []
    for _punkte, eintrag in sorted(treffer, key=lambda t: (-t[0], t[1]["stelle"])):
        if eintrag["text"] in gesehen:
            continue
        gesehen.add(eintrag["text"])
        aus.append(eintrag)
        if len(aus) >= max_n:
            break
    return aus


def wortgrenzen_treffer(text: str, wert: float) -> int:
    """Anzahl der Stellen, an denen die Zahl als eigene Zahl steht.

    Die Heuristik in ``fp_zerlegung_20261121.py`` sucht nur Teilstrings; bei
    ganzen Zahlen trifft sie deshalb auch "11" in "115 %" oder "11.33".
    """
    if not text:
        return 0
    formen = {f"{wert:g}", f"{wert:.1f}", f"{wert:.2f}"}
    formen |= {f.replace(".", ",") for f in formen}
    treffer = 0
    for form in formen:
        treffer += len(re.findall(r"(?<![\d.,])" + re.escape(form) + r"(?![\d])", text))
    return treffer


def gold_roh(record: dict) -> list[dict[str, Any]]:
    return [
        {"feld": str(c.get("field") or ""), "arm": str(c.get("arm") or ""), "wert": c.get("value")}
        for c in gold_zellen(record)
    ]


def kennzahlen(tp: int, fp: int, fn: int) -> dict[str, Any]:
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
    }


def sammle() -> list[dict[str, Any]]:
    records = lade(RECORDS)
    v2 = index_zusammengefuehrt(lade(V2))
    alt = index(lade(BASELINE))

    gold_je_record: dict[str, dict[tuple[str, ...], float]] = {}
    gold_je_pmc: dict[str, dict[str, dict[tuple[str, ...], float]]] = {}
    for record in records:
        rid = str(record["record_id"])
        werte = {
            schluessel(c, "feld_arm"): zahl(c.get("value"))
            for c in gold_zellen(record)
            if zahl(c.get("value")) is not None
        }
        gold_je_record[rid] = werte
        pmc = str((record.get("document") or {}).get("id") or "")
        gold_je_pmc.setdefault(pmc, {})[rid] = werte

    def hat_zellen(zeile: dict | None) -> bool:
        return bool(((zeile or {}).get("predicted") or {}).get("cells"))

    zellen: list[dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        if not (hat_zellen(v2.get(rid)) and hat_zellen(alt.get(rid))):
            continue
        _tp_v2, fp_v2 = zellbilanz(record, v2.get(rid))
        _tp_alt, fp_alt = zellbilanz(record, alt.get(rid))
        reste = [dict(e, frei=True) for e in fp_alt]
        for eintrag in fp_v2:
            for kandidat in reste:
                if (
                    kandidat["frei"]
                    and kandidat["key"] == eintrag["key"]
                    and abs(kandidat["wert"] - eintrag["wert"]) <= TOLERANZ
                ):
                    kandidat["frei"] = False
                    eintrag["auch_baseline"] = True
                    break
            eintrag.setdefault("auch_baseline", False)
        zu_pruefen = [e for e in fp_v2 if not e["auch_baseline"]]

        vor_gruppe = gruppen_von(record, v2.get(rid))
        belegte: set[tuple[str, ...]] = set()
        for eintrag in fp_v2:
            if any(e is eintrag for e in zu_pruefen):
                info = klassifiziere(record, eintrag, belegte, gold_je_record, gold_je_pmc, vor_gruppe)
                if info["ursache"] == "schluessel_ohne_gold":
                    feld, arm = eintrag["key"][0], eintrag["key"][1]
                    roh = gold_roh(record)
                    gleich_feld = [g for g in roh if g["feld"] == feld]
                    anderer_arm = [
                        g
                        for g in gleich_feld
                        if str(g["arm"]).lower() != arm and zahl(g["wert"]) is not None
                    ]
                    andere_felder = [
                        g
                        for g in roh
                        if g["feld"] != feld
                        and zahl(g["wert"]) is not None
                        and abs(zahl(g["wert"]) - eintrag["wert"]) <= TOLERANZ
                    ]
                    gold_num = {
                        (g["feld"], str(g["arm"]).lower()): zahl(g["wert"])
                        for g in roh
                        if zahl(g["wert"]) is not None
                    }
                    events = gold_num.get((f"{arm}_events", arm))
                    gruppe = gold_num.get((f"{arm}_group_size", arm))
                    prozentbezug = ""
                    if events is not None and gruppe:
                        if abs(eintrag["wert"] - events / gruppe * 100) <= 0.6:
                            prozentbezug = f"{events:g}/{gruppe:g} = Gold-Events als Prozent"
                        elif abs(eintrag["wert"] - events) <= TOLERANZ:
                            prozentbezug = f"gleich der Gold-Eventzahl {events:g}"
                    text = dokumenttext(record)
                    zellen.append(
                        {
                            "record_id": rid,
                            "pmc": str((record.get("document") or {}).get("id") or ""),
                            "kontext": record.get("context") or {},
                            "feld": feld,
                            "arm": arm,
                            "wert": eintrag["wert"],
                            "gold_roh": roh,
                            "gold_gleiches_feld": gleich_feld,
                            "gold_anderer_arm": anderer_arm,
                            "gold_anderes_feld_gleicher_wert": andere_felder,
                            "gold_deckt_quantitaet": prozentbezug,
                            "zahl_im_text": bool(schnipsel(text, eintrag["wert"], feld, arm, 1)),
                            "treffer_wortgrenze": wortgrenzen_treffer(text, eintrag["wert"]),
                            "schnipsel": schnipsel(text, eintrag["wert"], feld, arm),
                        }
                    )
            belegte.add(eintrag["key"])
    return zellen


def merkmale(zelle: dict[str, Any]) -> list[str]:
    aus: list[str] = []
    if not zelle["gold_gleiches_feld"]:
        aus.append("feld_fehlt_im_gold")
    elif zelle["gold_anderer_arm"]:
        aus.append("nur_anderer_arm_annotiert")
    else:
        aus.append("nur_nicht_numerisch_annotiert")
    if zelle["gold_deckt_quantitaet"]:
        aus.append("quantitaet_steht_schon_im_gold")
    if zelle["gold_anderes_feld_gleicher_wert"]:
        aus.append("wert_eines_anderen_feldes")
    if zelle["treffer_wortgrenze"] == 0:
        aus.append("keine_zahl_mit_wortgrenze")
    return aus


def main() -> None:
    zellen = sammle()
    for zelle in zellen:
        zelle["merkmale"] = merkmale(zelle)
        verdict = VERDIKTE.get((zelle["record_id"], zelle["feld"], zelle["arm"]))
        zelle["verdict"] = verdict[0] if verdict else "offen"
        zelle["begruendung"] = verdict[1] if verdict else ""

    je_verdict = Counter(z["verdict"] for z in zellen)
    gesamt = json.loads(GESAMT.read_text(encoding="utf-8"))
    basis = gesamt["ergebnisse"]["alle_699"]["v2_volltext"]["conditional"]
    # Selbsttest: die Sensitivitaet wird auf die veroeffentlichte Bilanz gerechnet.
    # Steht die nicht auf dem zusammengefuehrten Stand, waere sie gegen eine
    # veraltete Zahl geschrieben.
    if (basis["tp"], basis["fp"]) != (ERWARTET["tp"], ERWARTET["fp"]):
        raise SystemExit(
            f"ABBRUCH: gesamtbilanz_v2_20261121.json steht auf TP {basis['tp']} "
            f"FP {basis['fp']}, erwartet TP {ERWARTET['tp']} FP {ERWARTET['fp']}. "
            "Erst gesamtbilanz_v2_20261121.py neu laufen lassen."
        )
    alle = gesamt["ergebnisse"]["alle_699"]
    baseline_cond = alle["baseline"]["conditional"]
    deckung_v2 = alle["v2_volltext"]["deckung"]
    vergleich = {
        "baseline_conditional_f1": baseline_cond["f1"],
        "baseline_records_bewertet": baseline_cond["records_bewertet"],
        "v2_records_bewertet": basis["records_bewertet"],
        "v2_zellen": deckung_v2["zellen"],
        "v2_zellen_ohne_gold": deckung_v2["zellen_ohne_gold"],
    }
    legitim = je_verdict.get("legitim_goldluecke", 0)
    nicht_legitim = len(zellen) - legitim - je_verdict.get("offen", 0)
    tp, fp, fn = basis["tp"], basis["fp"], basis["fn"]
    varianten = {
        "status_quo": kennzahlen(tp, fp, fn),
        "ohne_die_legitimen_zellen": kennzahlen(tp, fp - legitim, fn),
        "legitime_zellen_als_gold_und_tp": kennzahlen(tp + legitim, fp - legitim, fn),
    }

    ergebnis = {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "geltung": "v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten "
                   "Zeilenmenge, Gruppe gemeinsam, Ursache schluessel_ohne_gold; "
                   "Gold unveraendert, kein Netzaufruf",
        "zeilenmenge": {
            "roh": len(lade(V2)),
            "zusammengefuehrt": len(index_zusammengefuehrt(lade(V2))),
            "regel": "je record_id die letzte Zeile mit Zellen, sonst die erste Zeile",
        },
        "selbsttest": {
            "ok": True,
            "erwartet": ERWARTET,
            "ist": {"tp": basis["tp"], "fp": basis["fp"], "fn": basis["fn"]},
        },
        "vergleich": vergleich,
        "zellen": len(zellen),
        "je_record": len({z["record_id"] for z in zellen}),
        "je_feld": dict(Counter(z["feld"] for z in zellen).most_common()),
        "je_arm": dict(Counter(z["arm"] for z in zellen).most_common()),
        "je_merkmal": dict(Counter(m for z in zellen for m in z["merkmale"]).most_common()),
        "je_verdict": dict(je_verdict.most_common()),
        "legitim": legitim,
        "nicht_legitim": nicht_legitim,
        "anteil_legitim": round(legitim / len(zellen), 4),
        "anteil_an_allen_fp": round(len(zellen) / fp, 4),
        "anteil_an_vorhersagezellen": round(len(zellen) / vergleich["v2_zellen"], 4),
        "conditional_basis": basis,
        "conditional_varianten": varianten,
        "eintraege": zellen,
    }
    AUSGABE.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    BERICHT.write_text(markdown(ergebnis), encoding="utf-8")

    print(f"Zellen: {ergebnis['zellen']} auf {ergebnis['je_record']} Records")
    print(f"je Feld {ergebnis['je_feld']}")
    print(f"je Arm {ergebnis['je_arm']}")
    print(f"je Merkmal {ergebnis['je_merkmal']}")
    print(f"je Verdict {ergebnis['je_verdict']}")
    print(f"legitim {legitim} / nicht legitim {nicht_legitim}")
    for name, k in varianten.items():
        print(f"{name:32} TP {k['tp']} FP {k['fp']} FN {k['fn']} "
              f"P {k['precision']:.4f} R {k['recall']:.4f} F1 {k['f1']:.4f}")
    print(f"gespeichert: {AUSGABE}")
    print(f"gespeichert: {BERICHT}")


def markdown(bericht: dict) -> str:
    z = bericht["zellen"]
    legitim = bericht["legitim"]
    nicht = bericht["nicht_legitim"]
    var = bericht["conditional_varianten"]
    basis = bericht["conditional_basis"]
    merkmal = bericht["je_merkmal"]
    feld_fehlt = merkmal.get("feld_fehlt_im_gold", 0)
    mit_wg = z - merkmal.get("keine_zahl_mit_wortgrenze", 0)
    offen = bericht["je_verdict"].get("offen", 0)
    zeilen = [
        f"# Einzelpruefung der {z} Zellen mit Ursache `schluessel_ohne_gold`",
        "",
        f"Stand: {bericht['stand']} · {bericht['geltung']}",
        "",
        "Quelle: `sichtung_schluessel_ohne_gold_20261121.json`; dieses Skript "
        "erzeugt beide Dateien. Die Zellbilanz und die Ursachen-Heuristik sind "
        "unveraendert aus `fp_zerlegung_20261121.py` importiert; das Gold wurde "
        "nicht angefasst.",
        "",
        f"Datengrundlage: {bericht['zeilenmenge']['roh']} rohe Predictions-Zeilen -> "
        f"{bericht['zeilenmenge']['zusammengefuehrt']} zusammengefuehrte Zeilen "
        "(je `record_id` die letzte Zeile mit Zellen, sonst die erste). Der alte "
        "Stand „erste Zeile gewinnt“ liest die Nachzug-Zeilen nicht; der Selbsttest "
        "bindet die Sensitivitaet an `gesamtbilanz_v2_20261121.json` "
        f"(conditional TP {basis['tp']}, FP {basis['fp']}, FN {basis['fn']}).",
        "",
        "## 1. Umfang",
        "",
        f"{z} Zellen auf {bericht['je_record']} Records der Gruppe `gemeinsam`: "
        "die v2-Zelle hat kein Baseline-Gegenstueck, und ihr Schluessel existiert "
        "im Gold nicht als numerische Zelle.",
        "",
        "| Feld | Zellen |",
        "|---|---:|",
    ]
    for feld, n in bericht["je_feld"].items():
        zeilen.append(f"| `{feld}` | {n} |")
    zeilen += ["", "| Arm | Zellen |", "|---|---:|"]
    for arm, n in bericht["je_arm"].items():
        zeilen.append(f"| {arm or 'ohne Arm'} | {n} |")
    zeilen += [
        "",
        "## 2. Befund",
        "",
        f"**{legitim} der {z} Zellen ({bericht['anteil_legitim']:.1%}) sind legitime "
        f"Werte, die das Gold nicht annotiert. {nicht} sind es nicht"
        + (f"; {offen} sind noch nicht gesichtet (Verdict `offen`)." if offen else "."),
        "",
        "Das Muster ist nicht zufaellig: In "
        f"**{feld_fehlt} der {z} Faelle fehlt das Feld im Gold vollstaendig**"
        + (
            f", in {z - feld_fehlt} ist es nur am anderen Arm oder nicht numerisch annotiert"
            if feld_fehlt != z
            else ""
        )
        + f"; in **{mit_wg} der {z} Faelle steht die Zahl mit Wortgrenzen im Dokument**. "
        f"Die {bericht['je_record']} betroffenen Records haben gemeinsam, dass "
        "das Gold nur einen Teil der moeglichen Zellen traegt — bei kontinuierlichen "
        "Outcomes die Mittelwerte und SD ohne Gruppengroessen, bei binaeren Outcomes "
        "Gruppengroessen und Events ohne Mittelwerte. v2 fuellt diese Luecken, weil "
        "der Volltextprompt alle Zellen abfragt.",
        "",
        "| Verdict | Zellen | Bedeutung |",
        "|---|---:|---|",
        f"| `legitim_goldluecke` | {legitim} | Wert gehoert an diese Zelle, Gold annotiert sie nicht |",
        f"| `zahl_richtig_feld_falsch` | {bericht['je_verdict'].get('zahl_richtig_feld_falsch', 0)} | Zahl steht im Dokument, aber am falschen Feld (Prozent statt Anzahl, IQR statt SD) |",
        f"| `zahl_falsch_fremd` | {bericht['je_verdict'].get('zahl_falsch_fremd', 0)} | Zahl gehoert zu einer anderen Kennzahl oder Gruppe |",
        f"| `offen` | {offen} | noch nicht gesichtet, zaehlt weder als legitim noch als nicht legitim |",
        "",
        "## 3. Zellen im Einzelnen",
        "",
        "| # | Record | PMC | Feld | Arm | Wert | Gold gleiches Feld | Merkmale | Verdict |",
        "|---:|---|---|---|---|---:|---|---|---|",
    ]
    for i, eintrag in enumerate(bericht["eintraege"], 1):
        gold = ", ".join(
            f"{g['arm'] or '?'}={g['wert']}" for g in eintrag["gold_gleiches_feld"]
        ) or "—"
        merkmale = ", ".join(f"`{m}`" for m in eintrag["merkmale"])
        zeilen.append(
            f"| {i} | {eintrag['record_id']} | {eintrag['pmc']} | `{eintrag['feld']}` | "
            f"{eintrag['arm']} | {eintrag['wert']:g} | {gold} | {merkmale} | "
            f"`{eintrag['verdict']}` |"
        )
    zeilen += [
        "",
        "## 4. Begruendungen",
        "",
        "### 4.1 Legitime Goldluecken",
        "",
    ]
    for eintrag in bericht["eintraege"]:
        if eintrag["verdict"] != "legitim_goldluecke":
            continue
        zeilen.append(
            f"* **{eintrag['record_id']}** `{eintrag['feld']}`/{eintrag['arm']} "
            f"= {eintrag['wert']:g} — {eintrag['begruendung']}"
        )
    zeilen += ["", "### 4.2 Zahl richtig, Feld falsch", ""]
    for eintrag in bericht["eintraege"]:
        if eintrag["verdict"] != "zahl_richtig_feld_falsch":
            continue
        zeilen.append(
            f"* **{eintrag['record_id']}** `{eintrag['feld']}`/{eintrag['arm']} "
            f"= {eintrag['wert']:g} — {eintrag['begruendung']}"
        )
    zeilen += ["", "### 4.3 Zahl falsch oder fremd", ""]
    for eintrag in bericht["eintraege"]:
        if eintrag["verdict"] != "zahl_falsch_fremd":
            continue
        zeilen.append(
            f"* **{eintrag['record_id']}** `{eintrag['feld']}`/{eintrag['arm']} "
            f"= {eintrag['wert']:g} — {eintrag['begruendung']}"
        )
    zeilen += [
        "",
        f"## 5. Was das fuer die {basis['f1']:.4f} conditional bedeutet",
        "",
        f"Die {z} Zellen sind {bericht['anteil_an_allen_fp']:.1%} der {basis['fp']} FP des "
        f"v2-Laufs und {bericht['anteil_an_vorhersagezellen']:.1%} seiner "
        f"{bericht['vergleich']['v2_zellen']} Vorhersagezellen. Die Sensitivitaet ist "
        "deshalb klein, aber nicht null. Drei Rechnungen auf denselben TP/FP/FN "
        "der Gesamtbilanz (keine Neubewertung, keine Goldaenderung):",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, label in (
        ("status_quo", "Status quo"),
        ("ohne_die_legitimen_zellen", f"{legitim} legitime Zellen nicht gewertet"),
        ("legitime_zellen_als_gold_und_tp", f"{legitim} Zellen als Gold + TP"),
    ):
        k = var[name]
        zeilen.append(
            f"| {label} | {k['tp']} | {k['fp']} | {k['fn']} | {k['precision']:.4f} | "
            f"{k['recall']:.4f} | {k['f1']:.4f} |"
        )
    d_f1 = var["legitime_zellen_als_gold_und_tp"]["f1"] - var["status_quo"]["f1"]
    d_p = var["legitime_zellen_als_gold_und_tp"]["precision"] - var["status_quo"]["precision"]
    zeilen += [
        "",
        f"Die grosszuegigste Variante hebt die conditional-Kennzahl um "
        f"{d_f1:+.4f} F1 und {d_p:+.4f} Precision. **Die {basis['f1']:.4f} ist damit eine "
        "leicht zu strenge, aber keine falsche Zahl.** Sie ist eine untere Grenze "
        "der Trennschaerfe gegen dieses Gold, weil das Gold auf einem Teil der "
        "Records nur eine halbe Zellmenge traegt und eine vollstaendige Antwort "
        "dort zwangslaeufig FP erzeugt.",
        "",
        "Drei Einschraenkungen gehoeren dazu:",
        "",
        f"1. **Der Abstand zur Baseline ({bericht['vergleich']['baseline_conditional_f1']:.4f} "
        "conditional) erklaert sich daraus nicht.** Selbst mit allen "
        f"{legitim} Zellen als TP bleibt v2 unter der Baseline. Die Baseline bewertet nur "
        f"{bericht['vergleich']['baseline_records_bewertet']} Records, v2 dagegen "
        f"{bericht['vergleich']['v2_records_bewertet']} — sie hat den "
        "Vorteil der kleineren, leichteren Auswahl. Der Vergleich ist ein "
        "Abdeckungsvergleich, kein Qualitaetsvergleich.",
        "2. **Die Metrik ist an der Record-Ebene bereits grosszuegig, an der "
        "Zellebene nicht.** Records ganz ohne Goldzellen zaehlen ihre "
        "Vorhersagezellen nicht als FP (`zellen_ohne_gold`, "
        f"{bericht['vergleich']['v2_zellen_ohne_gold']} Zellen). Derselbe "
        "Sachverhalt — Gold unvollstaendig — wird eine Ebene tiefer als FP "
        "gezaehlt. Das ist eine Definitionsentscheidung, keine Modellleistung.",
        f"3. **Die {nicht} nicht legitimen Zellen sind der eigentliche Befund.** Sie "
        "zeigen drei konkrete Fehlerklassen: Prozentwert als Anzahl oder "
        "Mittelwert (10 Zellen), IQR als Standardabweichung (2), fremde Kennzahl "
        "oder Teilgruppe (3). Das ist die Rechnung fuer eine vollstaendige "
        "Acht-Zellen-Antwort und ohne Goldaenderung adressierbar.",
        "",
        "## 6. Grenzen der Pruefung",
        "",
        "* Die Auswahl der 38 Zellen stammt aus der Heuristik, nicht aus einer "
        "Goldentscheidung; die Heuristik prueft `schluessel_ohne_gold` zuerst und "
        "ueberdeckt damit andere Merkmale (etwa Skalierung).",
        "* Die Textsuche der Heuristik arbeitet mit Teilstrings und findet bei "
        "ganzen Zahlen auch `11` in `115 %`. Fuer alle Zellen wurde deshalb "
        f"zusaetzlich mit Wortgrenzen geprueft: In {mit_wg} von {z} Faellen steht die Zahl "
        "als eigene Zahl im Text. Die Fundstelle allein sagt aber nichts ueber die "
        "Semantik — genau dafuer gibt es die manuelle Sichtung.",
        "* Die Verdicts sind am Dokumenttext begruendet und im Skript hinterlegt. "
        "Wer sie aendert, muss die Begruendung mit aendern; der Bericht druckt sie.",
        "",
    ]
    return "\n".join(zeilen)


if __name__ == "__main__":
    main()
