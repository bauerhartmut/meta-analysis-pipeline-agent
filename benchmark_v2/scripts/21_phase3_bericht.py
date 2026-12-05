"""Schritt 21: Audit Phase 3 — Einzelfallbericht Phase B und C (nur lesend).

Erzeugt `phase3_bericht.md` aus den vorhandenen Belegen
(`typkonflikt_pruefung.json`, `adjudikation_belege.json`) und den im Quelltext
zitierten Stellen. Keine Gold-, Prompt-, Scorer- oder Test-Aenderung, keine
Modellaufrufe, keine Messung.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Woertliche Belege, mit Zeilennummer im Lauftext (Benchmark-Korpus).
BELEGE_B = [
    ("PMC6585712.txt", 81, "Safety assessments included: AEs; serious AEs (SAEs); "
     "hypoglycaemic episodes; ... vital signs; ECG results; ..."),
    ("PMC6585712.txt", 83, "Safety analyses were based on the as-treated population "
     "(the safety analysis set)"),
    ("PMC6585712.txt", 84, "The changes from baseline in efficacy endpoints and body "
     "weight at weeks 26 and 52 were analysed using a mixed model with repeated "
     "measures (MMRM) ..."),
    ("PMC6585712.txt", 41, "Mean (SD) vital signs"),
    ("PMC6585712.txt", 44, "Systolic Δ | -5.53 (12.037) | -2.77 (11.920) | -2.22 (12.743)"),
    ("PMC6585712.txt", 60, "Δ = change from baseline at week 26 or week 52."),
    ("PMC6585712.txt", 107, "decreases in mean systolic blood pressure of ~5.53 mm Hg and "
     "2.77 mm Hg, respectively, at week 26, compared with a small decrease of 2.22 mm Hg"),
    ("Registry e1203dba3eb468bc", 0, "outcome.description: 'LS means of change from baseline "
     "were calculated using a MMRM with treatment, country, visit, and treatment-by-...'"),
    ("Registry e1203dba3eb468bc", 0, "population: 'Participants in the safety population who "
     "were randomized and received at least one dose of study drug.'"),
    ("PMC6585712.txt", 116, "Supplement: Figure S1 ... Table S1–S7 (keine Blutdrucktabelle)"),
]

BELEGE_C = [
    ("PMC5113250.txt", 85, "A total of 458 patients were enrolled in the study and randomized "
     "to the duloxetine (n = 232) and placebo groups (n = 226)"),
    ("PMC5113250.txt", 87, "The baseline characteristics of the 456 patients included in the "
     "FAS are shown in Table 1."),
    ("PMC5113250.txt", 13, "Placebo (n = 226) | Duloxetine (n = 230)  [Tabelle 1, FAS]"),
    ("PMC5113250.txt", 14, "Week 14 LS Mean Change ± SE (n)  [Tabelle 2, Spaltenkopf]"),
    ("PMC5113250.txt", 16, "MMRM | 5.09 ± 1.04 (226) | -1.96 ± 0.11 (200) | 5.14 ± 1.11 (230) "
     "| -2.43 ± 0.11 (209)"),
    ("PMC5113250.txt", 17, "LOCF | ... | -1.83 ± 0.11 (226) | ... | -2.29 ± 0.11 (230)"),
    ("PMC5113250.txt", 81, "All efficacy and safety analyses were performed on the full "
     "analysis set (FAS) and safety analysis set, respectively."),
    ("PMC5113250.txt", 82, "A mixed-effects model repeated measures approach (MMRM analysis) "
     "was used ... The unstructured covariance was applied"),
    ("Registry 836f892be73e6513", 0, "population: 'FAS: All randomized participants who "
     "received at least 1 dose of study drug and had at least 1 post-dose BPI pain severity "
     "(average pain) scores.'"),
]

PHASE_B = (
    "Wert und Streuung sind identisch mit der gedruckten Tabelle; die Registry-Streuung "
    "`11.920` ist die Klammerzahl, und der Tabellenbanner nennt sie `Mean (SD)`. Die "
    "Registry-Beschreibung des Outcomes fordert dagegen `LS means ... MMRM`. Damit steht "
    "Aussage gegen Aussage: die Publikation druckt einen Mittelwert mit SD, die Registry "
    "behauptet einen LS-Mean mit SE."
)

PHASE_C = (
    "Der Wert steht in der MMRM-Zeile mit Zellfallzahl 209/200; die Registry fuehrt 230/226, "
    "das ist die Arm-Groesse des FAS. Randomisiert wurden 232/226. Drei Fallzahlen, drei "
    "Bedeutungen — der Wert selbst ist eindeutig."
)


def lade(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    typ = lade(basis / "typkonflikt_pruefung.json")
    belege = lade(basis / "adjudikation_belege.json")
    n_am_wert = {e["record_id"]: e["n_am_wert"] for e in typ["zeilen"]}
    streuung = {e["record_id"]: e["streuung_urteil"] for e in typ["zeilen"]}

    b_rows = [z for z in belege["zeilen"] if z["studie"] == "NCT01648582"]
    c_rows = [z for z in belege["zeilen"] if z["studie"] == "NCT01855919"]

    t = [
        "# Audit Phase 3 — unabhaengige Validierung und Quellenkonflikte",
        "",
        "Ausgangscommit `f950fc0`. Grenzen eingehalten: keine Gold-, Prompt-, Scorer- oder",
        "Test-Split-Aenderung, keine Modellaufrufe, keine neue Messung, bestehende Berichte",
        "erhalten. Migration erst nach ausdruecklicher Freigabe.",
        "",
        "## Phase A — Zweitpruefung: offen (Blocker)",
        "",
        "`adjudikation_blind.md` liegt unveraendert bereit: 38 Zeilen, Reihenfolge gemischt",
        "(Seed 20261205), nur Registry-Anspruch und Belegzitat, keine Einordnung. Fuer die",
        "Auswertung gibt es `phase3_zweitpruefung.csv` (Vorlage) und `22_kappa.py`.",
        "",
        "**Ich kann diese Phase nicht erfuellen.** Eine zweite Person ist durch nichts zu",
        "ersetzen, was ich produzieren kann; ein zweiter Durchlauf von mir ist keine",
        "Unabhaengigkeit. Bis der Bogen ausgefuellt ist, bleibt jede Zeile ohne",
        "Migrationsfreigabe, auch die 28 als eindeutig geltenden.",
        "",
        "## Korrektur zur Rechenprobe",
        "",
        "Die Rechnung `SE = SD / sqrt(n)` gilt fuer einen einfachen Mittelwert mit",
        "unabhaengigen Beobachtungen. Bei einem MMRM mit Kovariaten und unstrukturierter",
        "Kovarianz ist der Standardfehler anders definiert. Die Rechenprobe ist damit ein",
        "**Plausibilitaetsargument, kein Beweis**. Im Bericht `typkonflikt_pruefung.md` ist",
        "sie entsprechend zurueckgestuft; die tragenden Belege sind dort jetzt der gedruckte",
        "Banner und die Zahlenidentitaet (Registry-Streuung = Klammerzahl).",
        "",
        "## Phase B — NCT01648582, zehn Zeilen",
        "",
        "### Quellenlage",
        "",
        "| Quelle | Stelle | Wortlaut |",
        "| --- | --- | --- |",
    ]
    for datei, zeile, text in BELEGE_B:
        t.append(f"| {datei} | {zeile or '—'} | {text} |")

    t += [
        "",
        "### Bewertung",
        "",
        PHASE_B,
        "",
        "Die Streuung ist entschieden: die Zahl in der Klammer ist die **SD**. Der",
        "Statistiktyp ist es nicht. Die Publikation nennt in Methoden und Ergebnissen einen",
        "Mittelwert, die Registry beschreibt einen MMRM-Schaetzer. Beide Angaben sind",
        "dokumentiert, und der Zahlenwert ist in beiden Quellen derselbe — der Streit",
        "betrifft nur das Label.",
        "",
        "Vermutung, als solche markiert: die Registry hat den Wert aus der gedruckten",
        "Tabelle uebernommen und das Label aus der SAP-Beschreibung gesetzt. Belegen laesst",
        "sich das mit den vorhandenen Daten nicht; ein Aenderungsverlauf der Registry liegt",
        "im Datensatz nicht vor (nur ein Stand im Feld `verification`).",
        "",
        "### Einzelfaelle",
        "",
        "| record_id | Registry-Wert ± Streuung (n) | Zelle im Wortlaut | 1 Befund | 2 Zweitpruefung | 4 Klassifikation | 5 Unsicherheit | 6 Migration |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for z in sorted(b_rows, key=lambda x: x["record_id"]):
        r = z["registry"]
        zelle = (z["treffer"][0]["zelle"] if z["treffer"] else "").replace("|", "/")
        t.append(
            f"| `{z['record_id']}` | {r['werte']['intervention']} ± {r['spread']['intervention']} "
            f"({r['n']['intervention']}) | {zelle} | B (Typwiderspruch) | offen (Phase A) "
            f"| `D_quellenkonflikt` (Streuung: SD belegt) | Label Mittelwert vs LS-Mean "
            f"| keine, solange Konfliktklasse fehlt |"
        )

    t += [
        "",
        "## Phase C — NCT01855919, 23 Zeilen",
        "",
        "### Quellenlage",
        "",
        "| Quelle | Stelle | Wortlaut |",
        "| --- | --- | --- |",
    ]
    for datei, zeile, text in BELEGE_C:
        t.append(f"| {datei} | {zeile or '—'} | {text} |")

    t += [
        "",
        "### Drei Fallzahlen, drei Bedeutungen",
        "",
        "| Begriff | Placebo | Duloxetin | Beleg |",
        "| --- | ---: | ---: | --- |",
        "| randomisiert | 226 | 232 | Z. 85 |",
        "| Arm-Groesse FAS | 226 | 230 | Tab. 1 Kopf, Z. 87 (FAS 456) |",
        "| Zellfallzahl MMRM | 200 | 209 | Tab. 2, MMRM-Zeile |",
        "| Zellfallzahl LOCF/BOCF/m-BOCF | 226 | 230 | Tab. 2, uebrige Zeilen |",
        "",
        "Die Registry fuehrt 226/230, also die FAS-Arm-Groesse, und den MMRM-Wert mit",
        "Zellfallzahl 209/200. Beides ist richtig, aber nicht dasselbe. Im Gold darf das",
        "nicht in einem Feld `sample_size` verschwinden.",
        "",
        "### Einzelfaelle",
        "",
        "| record_id | Wert ± Streuung | Zell-n | Registry-n | 1 Befund | 2 Zweitpruefung | 4 Klassifikation | 6 Migration |",
        "| --- | --- | ---: | ---: | --- | --- | --- | --- |",
    ]
    for z in sorted(c_rows, key=lambda x: x["record_id"]):
        r = z["registry"]
        n_zelle = n_am_wert.get(z["record_id"])
        t.append(
            f"| `{z['record_id']}` | {r['werte']['intervention']} ± {r['spread']['intervention']} "
            f"| {n_zelle if n_zelle is not None else '—'} | {r['n']['intervention']} "
            f"| A (Gold unvollstaendig) | offen (Phase A) "
            f"| `A_gold_unvollstaendig`, Population aufgeloest "
            f"| nach Zweitpruefung additiv, mit n_analyzed=Zell-n |"
        )

    t += [
        "",
        PHASE_C,
        "",
        "## Phase D — Schema 2.2.0",
        "",
        "`goldschema_2_2_0.md` ist entsprechend erweitert:",
        "",
        "- drei Fallzahlfelder `n_randomized`, `n_analyzed`, `n_in_cell` statt einem",
        "  `sample_size`;",
        "- `estimates` als Liste, damit mehrere Schaetzer je Outcome und Zeitpunkt",
        "  nebeneinander stehen (MMRM, LOCF, BOCF, m-BOCF);",
        "- `analysis_population` und `analysis_method` je Wert;",
        "- `dispersion` als Liste (SD und SE gleichzeitig moeglich), nicht als Einzelwert;",
        "- Provenienz je Wert;",
        "- **Quellenkonflikt-Klasse**: `conflict.type` in `statistic_type`, `dispersion`,",
        "  `sample_size`, `value`, mit `sources` und je Quelle einem Beleg.",
        "",
        "Bewertungsregel dazu: eine Zeile mit `conflict` wird nicht als Extraktionsfehler",
        "gewertet, sondern separat als Quellenkonflikt ausgewiesen. Sonst zwingt der Scorer",
        "das Modell, einen Quellenkonflikt zu erraten.",
        "",
        "## Migrationsempfehlung (keine Freigabe)",
        "",
        "| Gruppe | Zeilen | Empfehlung |",
        "| --- | ---: | --- |",
        "| A, Gold unvollstaendig | 28 | nach Zweitpruefung additiv migrierbar, sobald die Statistiktyp-Felder existieren |",
        "| B, Quellenkonflikt | 10 | nicht migrieren, sondern als Konflikt dokumentieren (Streuung SD, Label offen) |",
        "| C, Extraktionsfehler | 0 | — |",
        "| D, nicht entscheidbar | 0 offen, 10 als Konflikt | keine Migration |",
        "",
        "Die Migration selbst bleibt gesperrt, bis Phase A abgeschlossen und ausdruecklich",
        "freigegeben ist.",
        "",
    ]
    ausgabe = Path(args.out) if args.out else basis / "phase3_bericht.md"
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe} | Phase B: {len(b_rows)} | Phase C: {len(c_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
