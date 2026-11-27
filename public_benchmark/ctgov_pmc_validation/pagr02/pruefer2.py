#!/usr/bin/env python3
"""PAGR-02, Aufgabe 1: Zweitpruefung der 44 Goldzellen.

Jede Zelle wird gegen den Volltext neu gelesen: eigener Wert, eigene Stelle,
eigene Statusentscheidung. Das Skript prueft drei Dinge hart:

1. das angegebene Zitat steht woertlich im lokalen Volltext,
2. die gedruckte Zahl steht in diesem Zitat,
3. ein negatives Vorzeichen ist entweder gedruckt oder durch ein
   Richtungswort ("decreased"/"reduced") belegt.

Erst danach wird mit dem Erstlauf verglichen. Die Pruefung ist **nicht
personell unabhaengig**: Reviewer 2 ist dieselbe Agenteninstanz wie Reviewer 1.
Das blinde Paket (`pruefpaket_v2/`) verhindert eine Verankerung ueber die
Vorlage, nicht ueber das Gedaechtnis. Die Einschraenkung steht im Bericht und
im JSON (`unabhaengigkeit: false`).

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python pruefer2.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
DOCS = BENCH / "documents"
GOLD = BENCH / "pagr01" / "pagr_gold.csv"
ZUORDNUNG = HERE / "pruefpaket_v2" / "blind_zuordnung.csv"
AUS_CSV = HERE / "pruefer2.csv"
AUS_DISSENS = HERE / "dissens.csv"
AUS_JSON = HERE / "zweitpruefung.json"
AUS_MD = HERE / "zweitpruefung.md"

# Zitate, die als Beleg dienen (woertlich aus dem Volltext)
BELEGE: dict[str, dict[str, str]] = {
    "NCT00139997": {
        "flow": "Twenty six participants were randomized into the study, 15 in the active treatment group and 11 in the control treatment group",
        "itt": "in both the intent-to-treat LOCF analysis, 34.5% ± 30.47% versus 60.4% ± 23.61%, p = 0.028",
    },
    "NCT00982228": {
        "zeile": "|No. of subjects|773|257|228|229|289|146|228|230|744|248|472|157|165|164",
    },
    "NCT01617434": {
        "satz": "HbA1c was reduced more with liraglutide than with placebo added to a basal insulin analogue ± metformin [−1.3% (−14.2 mmol/mol) vs −0.1% (−1.2 mmol/mol)]",
    },
    "NCT02145949": {
        "kopf": "| |Placebo Group * (N = 20)|EAA Group * (N = 19)|",
        "zeile": "|Involved leg|44.81 ± 3.09|38.31 ± 2.39|48.66 ± 3.45|43.87 ± 2.93|0.03 (0.04)|",
    },
    "NCT02963935": {
        "kopf": "|Number of participants, n ( N )|142 (142)|140 (140)",
    },
    "NCT03028896": {
        "kopf": "| |Standard ( n = 63)|Rotation ( n = 66)|p- value",
        "zeile": "|First attempt|59 (93.7)|65 (98.5)|0.2",
    },
    "NCT03569202": {
        "kopf": "|SIME ITT, n = 26; PP, n = 24|HA ITT, n = 26; PP, n = 25|Effect size; 95% CI †",
        "zeile": "|Symptoms|OSDI sum score (scale 0–100)|ITT|−24.6 ± 16.2 (p < 0.0001) *|−26.5 ± 14.6 (p < 0.0001) *|1.9 (p = 0.66)",
    },
    "NCT03646487": {
        "kopf": "|% Adherence|Overall (n = 19)|Probiotic (n = 11)|Placebo (n = 8)|Withdrawn (n = 6)|Completed (n = 13)|Completed Probiotic (n = 7)|Completed Placebo (n = 6)",
        "zeile": "|LP299V ® /placebo|72 (27.5)|67 (29.1)|80 (25.3)|45 (22)|85 (19.4) *|79 (25)|93 (5.9)",
    },
    "NCT03689374": {
        "satz": "decreased from randomization to EOT by 1.5% points (16.6 mmol/mol) with semaglutide and by 1.2% points (13.4 mmol/mol) with IAsp",
    },
    "NCT04817176": {
        "satz": "The MKNA arm tended to rate the quality of the service ( M = 3.65, SD = 0.57) and their satisfaction ( M = 3.63, SD = 0.49) higher than the MKNE group for quality ( M = 3.6, SD = 0.50)",
    },
    "NCT05780424": {
        "kopf": "| | |Sotrovimab group (n=182)|Placebo group (n=178) *|BRII-196 plus BRII-198 group (n=176)",
        "zeile": "| |Category 1: can independently do usual activities|42/181 (23%)|40/178 (22%)|44/173 (25%)|..|..|..|..|",
    },
}

# cell_id -> (wert, gedruckt, status, stelle, belegschluessel, befund)
U: dict[str, tuple[float, str, str, str, str, str]] = {}

for i, (wert, gedruckt) in enumerate([(15, "15"), (11, "11")], start=1):
    U[f"NCT00139997:{i}"] = (wert, gedruckt, "R1", "Results, Absatz zum Teilnehmerfluss", "flow", "")
for i, (wert, gedruckt) in enumerate([(34.5, "34.5"), (30.47, "30.47"), (60.4, "60.4"), (23.61, "23.61")], start=3):
    U[f"NCT00139997:{i}"] = (wert, gedruckt, "R1", "Results, ITT-LOCF-Satz", "itt", "")

U["NCT00982228:1"] = (472, "472", "R1", "Tabelle 1, Zeile 'No. of subjects', Spalte Trial 3583/IDeg", "zeile",
                      "Aggregatpublikation (Meta-Analyse); Gruppengroesse aus der Trial-Tabelle, nicht aus dem Studienbericht.")
U["NCT00982228:2"] = (157, "157", "R1", "Tabelle 1, Zeile 'No. of subjects', Spalte Trial 3583/IGlar", "zeile",
                      "Aggregatpublikation (Meta-Analyse); Gruppengroesse aus der Trial-Tabelle, nicht aus dem Studienbericht.")

U["NCT01617434:3"] = (-1.3, "1.3", "R1", "Results, Abschnitt 'Efficacy Endpoints'", "satz", "")
U["NCT01617434:5"] = (-0.1, "0.1", "R1", "Results, Abschnitt 'Efficacy Endpoints'", "satz", "")

U["NCT02145949:1"] = (19, "19", "R1", "Tabelle 3, Kopfzeile EAA Group (N = 19)", "kopf",
                      "Analysepopulation (19/20), nicht randomisierte Zahl.")
U["NCT02145949:2"] = (20, "20", "R1", "Tabelle 3, Kopfzeile Placebo Group (N = 20)", "kopf",
                      "Analysepopulation (19/20), nicht randomisierte Zahl.")
U["NCT02145949:3"] = (43.87, "43.87", "R1", "Tabelle 3, Zeile 'Involved leg', Spalte EAA 6 Weeks Postop.", "zeile",
                      "Spaltenfolge Placebo|Placebo|EAA|EAA durch die Kopfzeile bestaetigt; Baseline 48.66 nicht verwendet.")
U["NCT02145949:4"] = (2.93, "2.93", "R1", "Tabelle 3, Zeile 'Involved leg', EAA 6 Wochen", "zeile", "")
U["NCT02145949:5"] = (38.31, "38.31", "R1", "Tabelle 3, Zeile 'Involved leg', Spalte Placebo 6 Weeks Postop.", "zeile", "")
U["NCT02145949:6"] = (2.39, "2.39", "R1", "Tabelle 3, Zeile 'Involved leg', Placebo 6 Wochen", "zeile", "")

U["NCT02963935:1"] = (142, "142", "R1", "Tabelle 1, Zeile 'Number of participants, n (N)', Liraglutide-IBT", "kopf", "")
U["NCT02963935:2"] = (140, "140", "R1", "Tabelle 1, Zeile 'Number of participants, n (N)', Placebo-IBT", "kopf", "")

U["NCT03028896:1"] = (66, "66", "R1", "Tabelle 2, Kopfzeile Rotation (n = 66)", "kopf", "")
U["NCT03028896:2"] = (63, "63", "R1", "Tabelle 2, Kopfzeile Standard (n = 63)", "kopf", "")
U["NCT03028896:3"] = (65, "65", "R1", "Tabelle 2, Zeile 'First attempt', Spalte Rotation", "zeile", "Text: 65/66 = 98,5 %.")
U["NCT03028896:4"] = (59, "59", "R1", "Tabelle 2, Zeile 'First attempt', Spalte Standard", "zeile", "Text: 59/63 = 93,7 %.")

U["NCT03569202:1"] = (26, "26", "R1", "Tabelle 3, Kopfzeile SIME ITT, n = 26", "kopf", "")
U["NCT03569202:2"] = (26, "26", "R1", "Tabelle 3, Kopfzeile HA ITT, n = 26", "kopf", "")
U["NCT03569202:3"] = (-24.6, "24.6", "R1", "Tabelle 3, OSDI-Zeile, ITT, Spalte SIME", "zeile", "")
U["NCT03569202:4"] = (16.2, "16.2", "R1", "Tabelle 3, OSDI-Zeile, ITT, Spalte SIME", "zeile", "")
U["NCT03569202:5"] = (-26.5, "26.5", "R1", "Tabelle 3, OSDI-Zeile, ITT, Spalte HA", "zeile", "")
U["NCT03569202:6"] = (14.6, "14.6", "R1", "Tabelle 3, OSDI-Zeile, ITT, Spalte HA", "zeile", "")

U["NCT03646487:1"] = (11, "11", "R1", "Tabelle 3, Kopfzeile Probiotic (n = 11)", "kopf",
                      "Analysepopulation mit Adhaerenzdaten; 12 randomisiert, eine Teilnehmerin ausgeschlossen.")
U["NCT03646487:2"] = (8, "8", "R1", "Tabelle 3, Kopfzeile Placebo (n = 8)", "kopf", "")
U["NCT03646487:3"] = (67, "67", "R1", "Tabelle 3, Zeile LP299V/placebo, Spalte Probiotic", "zeile",
                      "Overall (72) und Completer-Spalten sind andere Populationen.")
U["NCT03646487:4"] = (29.1, "29.1", "R1", "Tabelle 3, Zeile LP299V/placebo, Spalte Probiotic", "zeile", "")
U["NCT03646487:5"] = (80, "80", "R1", "Tabelle 3, Zeile LP299V/placebo, Spalte Placebo", "zeile", "")
U["NCT03646487:6"] = (25.3, "25.3", "R1", "Tabelle 3, Zeile LP299V/placebo, Spalte Placebo", "zeile", "")

U["NCT03689374:3"] = (-1.5, "1.5", "R2", "Results 3.3 Glycaemic control", "satz",
                      "Betrag gedruckt, Richtung nur ueber 'decreased'; Vorzeichen rekonstruiert.")
U["NCT03689374:5"] = (-1.2, "1.2", "R2", "Results 3.3 Glycaemic control", "satz",
                      "Betrag gedruckt, Richtung nur ueber 'decreased'; Vorzeichen rekonstruiert.")

U["NCT04817176:3"] = (3.65, "3.65", "R1", "Results 3.3 Acceptability, Satz zur Servicequalitaet", "satz",
                      "Dimension 'quality of the service' verwendet, nicht 'satisfaction' (3.63).")
U["NCT04817176:4"] = (0.57, "0.57", "R1", "Results 3.3 Acceptability, MKNA-Klammer", "satz", "")
U["NCT04817176:5"] = (3.6, "3.6", "R1", "Results 3.3 Acceptability, MKNE-Klammer", "satz",
                      "Eine Dezimalstelle gedruckt (3.6), SD dagegen zweistellig (0.50).")
U["NCT04817176:6"] = (0.5, "0.50", "R1", "Results 3.3 Acceptability, MKNE-Klammer", "satz", "")

U["NCT05780424:1"] = (173, "173", "R1", "Tabelle 2, Zeile Category 1, Nenner der BRII-Spalte", "zeile",
                      "Tag-5-Analysepopulation; die Kopfzeile nennt 176 randomisiert.")
U["NCT05780424:2"] = (178, "178", "R1", "Tabelle 2, Kopfzeile Placebo (n = 178)", "kopf",
                      "Register nennt 177; das Paper druckt 178 durchgehend (Kopfzeile und Nenner).")
U["NCT05780424:3"] = (44, "44", "R1", "Tabelle 2, Zeile Category 1, BRII-Spalte", "zeile", "")
U["NCT05780424:4"] = (40, "40", "R1", "Tabelle 2, Zeile Category 1, Placebo-Spalte", "zeile", "")


def normal(s: str) -> str:
    for z, e in (("\u2212", "-"), ("\u2010", "-"), ("\u2011", "-"), ("\u2013", "-"), ("\u00a0", " "), ("\u202f", " ")):
        s = s.replace(z, e)
    s = re.sub(r"\s*\|\s*", "|", s)
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    gold = {r["cell_id"]: r for r in csv.DictReader(GOLD.open(encoding="utf-8"))}
    blind = {r["cell_id"]: r["blind_id"] for r in csv.DictReader(ZUORDNUNG.open(encoding="utf-8"))}

    fehlend = sorted(set(gold) - set(U))
    ueberzaehlig = sorted(set(U) - set(gold))
    if fehlend or ueberzaehlig:
        print(f"ABBRUCH: ohne Urteil {fehlend}; ohne Goldzelle {ueberzaehlig}")
        return 1

    zeilen = []
    for cid, g in gold.items():
        wert, gedruckt, status, stelle, schluessel, befund = U[cid]
        doc = (DOCS / f"{g['pmcid']}.md").read_text(encoding="utf-8")
        beleg = BELEGE[g["study_id"]][schluessel]
        b_norm = normal(beleg)
        if b_norm not in normal(doc):
            print(f"ABBRUCH: Beleg nicht im Volltext: {cid}")
            return 1
        if gedruckt not in b_norm:
            print(f"ABBRUCH: gedruckte Zahl {gedruckt} nicht im Beleg: {cid}")
            return 1
        if wert < 0 and "-" not in b_norm and not re.search(r"decreas|reduc", b_norm, re.I):
            print(f"ABBRUCH: negatives Vorzeichen nicht belegt: {cid}")
            return 1

        r1_wert = float(g["paper_value"])
        wert_gleich = abs(r1_wert - wert) < 1e-9
        status_gleich = g["solvability_status"] == status
        zeilen.append({
            "cell_id": cid,
            "blind_id": blind.get(cid, ""),
            "study_id": g["study_id"],
            "pmcid": g["pmcid"],
            "field": g["field"],
            "arm": g["arm"],
            "pruefer2_wert": wert,
            "pruefer2_status": status,
            "pruefer2_stelle": stelle,
            "pruefer2_beleg": beleg,
            "pruefer2_befund": befund,
            "reviewer1_wert": r1_wert,
            "reviewer1_status": g["solvability_status"],
            "wert_gleich": "ja" if wert_gleich else "nein",
            "status_gleich": "ja" if status_gleich else "nein",
        })

    with AUS_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(zeilen)

    dissens = [z for z in zeilen if z["wert_gleich"] == "nein" or z["status_gleich"] == "nein"]
    with AUS_DISSENS.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(dissens)

    befunde = [z for z in zeilen if z["pruefer2_befund"]]
    summary = {
        "version": "PAGR-02",
        "zellen": len(zeilen),
        "wert_gleich": sum(1 for z in zeilen if z["wert_gleich"] == "ja"),
        "status_gleich": sum(1 for z in zeilen if z["status_gleich"] == "ja"),
        "dissens": len(dissens),
        "befunde_ohne_wertdissens": len(befunde),
        "status_verteilung_pruefer2": dict(Counter(z["pruefer2_status"] for z in zeilen)),
        "reviewer_2": "codebuff-agent (gleiche Instanz wie Reviewer 1)",
        "unabhaengigkeit": False,
        "blindung": "pruefpaket_v2 ohne Wert/Beleg/Status; Kenntnis der Erstwerte durch dieselbe Instanz nicht ausgeschlossen",
        "paket_v1_offenlegung": "pagr01/pruefpaket enthielt behaupteten Wert, Belegstelle und Status und war damit nicht blind",
    }
    AUS_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# PAGR-02: Zweitpruefung der 44 Goldzellen",
        "",
        "## Verfahren",
        "",
        "Geprueft wurde gegen das blinde Paket `pruefpaket_v2/` (nur Outcome, Feld,",
        "beide Armnamen, Zielzeitpunkt, PMCID) und den lokalen Volltext. Jede Zelle",
        "wurde neu gelesen; Wert, Stelle und Status stammen aus dieser Lesung.",
        "Drei Gates sind maschinell erzwungen: Zitat woertlich im Volltext, gedruckte",
        "Zahl im Zitat, negatives Vorzeichen gedruckt oder durch ein Richtungswort",
        "belegt. Ein Verstoss bricht das Skript ab.",
        "",
        "**Wichtige Einschraenkung.** Reviewer 2 ist dieselbe Agenteninstanz wie",
        "Reviewer 1. Das blinde Paket verhindert die Verankerung ueber die Vorlage,",
        "nicht ueber das Gedaechtnis. Die Uebereinstimmung unten ist deshalb **kein**",
        "Unabhaengigkeitsnachweis; sie zeigt nur, dass die Zellen aus dem Text",
        "reproduzierbar sind.",
        "",
        "## Ergebnis",
        "",
        f"* Zellen: {summary['zellen']}",
        f"* Wert uebereinstimmend: {summary['wert_gleich']}/{summary['zellen']}",
        f"* Status uebereinstimmend: {summary['status_gleich']}/{summary['zellen']}",
        f"* Dissens (Wert oder Status): {summary['dissens']}",
        f"* Befunde ohne Wertdissens: {summary['befunde_ohne_wertdissens']}",
        "",
        "## Befunde der Zweitlesung",
        "",
    ]
    for z in befunde:
        md.append(f"* `{z['cell_id']}` ({z['field']}): {z['pruefer2_befund']}")
    md += [
        "",
        "## Was diese Pruefung nicht leistet",
        "",
        "* Sie kann systematische Fehler des Erstlaufs nicht aufdecken, weil beide",
        "  Lesungen von derselben Instanz stammen.",
        "* Die 86 Nicht-Gold-Zellen (U3) wurden nicht einzeln nachgeprueft; das",
        "  blinde Blatt liegt vor, die Pruefung steht aus.",
        "* Eine Zelle ohne unabhaengige Bestaetigung ist weiterhin einfach geprueft.",
        "",
        "## Konsequenz",
        "",
        "Das Gate \"alle Goldzellen unabhaengig geprueft\" ist **nicht erfuellt**.",
        "Fuer die Freigabe braucht es einen Pruefer ausserhalb dieser Instanz mit",
        "`pruefpaket_v2/pruefblatt_gold_blind.csv`.",
        "",
    ]
    AUS_MD.write_text("\n".join(md), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
