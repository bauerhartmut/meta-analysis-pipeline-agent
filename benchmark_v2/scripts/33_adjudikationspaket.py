"""Schritt 33: blindes Adjudikationspaket fuer die 38 Auditfaelle.

Erzeugt drei Dateien in `audits/goldluecken_20261205/adjudikation_38/`:

    LIESMICH.md   Anleitung, Blindregeln, was bewusst fehlt
    paket.md      38 Faelle, je eine Seite: Druckbeleg, Goldwert, Fragen
    bogen.csv     dieselben Faelle maschinenlesbar, Bewertungsspalten leer

Bewusst **nicht** enthalten: Modellvorhersagen und Registry-Werte. Beurteilt
wird das Gold gegen den gedruckten Beleg der Publikation, nicht gegen das Modell
und nicht gegen die Registry. Das Skript liest `predictions.jsonl` nicht.

Keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FELD_LABEL = {
    "intervention_group_size": "Interventionsarm, Fallzahl",
    "intervention_events": "Interventionsarm, Ereignisse",
    "intervention_mean": "Interventionsarm, Mittelwert",
    "intervention_standard_deviation": "Interventionsarm, Streuung",
    "comparator_group_size": "Kontrollarm, Fallzahl",
    "comparator_events": "Kontrollarm, Ereignisse",
    "comparator_mean": "Kontrollarm, Mittelwert",
    "comparator_standard_deviation": "Kontrollarm, Streuung",
}


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def zahl(wert: float) -> str:
    return f"{wert:g}" if wert != int(wert) else f"{int(wert)}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", default="goldluecken_20261205")
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    args = parser.parse_args()

    audit = ROOT / "audits" / args.audit
    snap = ROOT / "snapshots" / args.snapshot_id
    belege = json.loads((audit / "adjudikation_belege.json").read_text(encoding="utf-8"))["zeilen"]
    records = {r["record_id"]: r for r in read_jsonl(snap / "records.jsonl")}

    ziel = audit / "adjudikation_38"
    ziel.mkdir(parents=True, exist_ok=True)

    md: list[str] = []
    csv_kopf = [
        "nr", "record_id", "studie", "split",
        "interventionsarm_wert", "kontrollarm_wert", "felder", "zeitpunkt",
        "druckbeleg_tabelle", "druckbeleg_zeile", "druckbeleg_zelle",
        "vollstaendig", "korrekt", "statistiktyp_eindeutig", "begruendung", "korrekturwert",
    ]
    csv_zeilen = [",".join(csv_kopf)]

    for nr, fall in enumerate(sorted(belege, key=lambda f: (f["studie"], f["record_id"])), start=1):
        rid = fall["record_id"]
        rec = records.get(rid, {})
        gold = rec.get("gold", {}).get("cells", [])
        arm_werte = {"intervention": [], "comparator": []}
        for zelle in gold:
            arm = zelle.get("arm") or (
                "intervention" if zelle["field"].startswith("intervention") else "comparator"
            )
            arm_werte.setdefault(arm, []).append((zelle["field"], float(zelle["value"])))

        beleg_zeilen = []
        for t in fall.get("treffer", []):
            beleg_zeilen.append(
                f"  - Arm {t['arm']}: Tabelle {t['tabelle']}, Zeile {t['zeile']} — "
                f"gedruckt `{t['zelle']}`"
            )
            if t.get("label"):
                beleg_zeilen.append(f"    Zeilenlabel: {t['label']}")
            if t.get("kopf"):
                kopf = t["kopf"].replace("\u23ce", " / ").replace("|", " · ")
                beleg_zeilen.append(f"    Tabellenkopf: {kopf[:300]}")
            if t.get("n_gedruckt"):
                beleg_zeilen.append(f"    gedrucktes n: {t['n_gedruckt']}")
            if t.get("streuung_gedruckt"):
                beleg_zeilen.append(f"    gedruckte Streuung: {t['streuung_gedruckt']}")

        md += [
            f"## Fall {nr} — {fall['studie']} ({rid})",
            "",
            f"- Split: `{fall.get('split', rec.get('document', {}).get('split', '?'))}`",
            f"- Zielzeitpunkt: {fall.get('zeitpunkt') or rec.get('timepoint', {}).get('target', '?')}",
            f"- Outcome: {rec.get('context', {}).get('outcome', '—')}",
            "",
            "**Goldwerte**",
            "",
            "| Arm | Feld | Wert |",
            "| --- | --- | ---: |",
        ]
        for arm in ("intervention", "comparator"):
            for feld, wert in arm_werte.get(arm, []):
                md.append(f"| {arm} | {FELD_LABEL.get(feld, feld)} | {zahl(wert)} |")
        if not gold:
            md.append("| — | kein Goldwert | — |")
        md += ["", "**Druckbeleg aus der Publikation**", ""]
        md += beleg_zeilen or ["  - kein Beleg erfasst"]

        # Fallzahlen stehen oft nicht in der Zahlenzeile, sondern im Tabellenkopf.
        gedruckte_n: list[str] = []
        for t in fall.get("treffer", []):
            for treffer in re.findall(r"n\s*=\s*(\d+)", t.get("kopf", "") or ""):
                if treffer not in gedruckte_n:
                    gedruckte_n.append(treffer)
        if gedruckte_n:
            md += ["", f"Im Tabellenkopf gedruckte Fallzahlen: {', '.join('n=' + n for n in gedruckte_n)}"]
        md += [
            "",
            "**Fragen an die pruefende Person**",
            "",
            "1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)",
            "2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?",
            "3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?",
            "4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?",
            "",
            "Bewertung in `bogen.csv`, Zeile "
            f"{nr}: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.",
            "",
        ]

        def werte_text(arm: str) -> str:
            return " ".join(f"{zahl(w)}" for _, w in arm_werte.get(arm, []))

        zellen = " | ".join(t.get("zelle", "") for t in fall.get("treffer", []))
        tab = ";".join(sorted({str(t.get("tabelle", "")) for t in fall.get("treffer", [])}))
        zeil = ";".join(dict.fromkeys(str(t.get("zeile", "")) for t in fall.get("treffer", [])))
        felder = " ".join(f for f, _ in arm_werte.get("intervention", []) + arm_werte.get("comparator", []))
        csv_zeilen.append(
            ",".join(
                [
                    str(nr),
                    rid,
                    fall["studie"],
                    fall.get("split", ""),
                    f'"{werte_text("intervention")}"',
                    f'"{werte_text("comparator")}"',
                    f'"{felder}"',
                    f'"{(fall.get("zeitpunkt") or "").replace(",", ";")}"',
                    f'"{tab}"',
                    f'"{zeil}"',
                    f'"{zellen.replace(",", ";")}"',
                    "", "", "", "", "",
                ]
            )
        )

    with (ziel / "paket.md").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "\n".join(
            [
                "# Adjudikationspaket — 38 Auditfaelle",
                "",
                "Je Fall: Goldwerte, Druckbeleg aus der Publikation, vier Fragen.",
                "Modellvorhersagen und Registry-Werte stehen bewusst nicht darin.",
                "",
                f"Faelle: {len(belege)}. Bogen: `bogen.csv` (gleiche Nummerierung).",
                "",
            ]
            + md
            )
            + "\n"
        )

    with (ziel / "bogen.csv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(csv_zeilen) + "\n")

    with (ziel / "LIESMICH.md").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "\n".join(
            [
                "# Anleitung zur Blindpruefung",
                "",
                "## Reihenfolge",
                "",
                "1. `paket.md` lesen, Fall fuer Fall. Nur diese Datei und die Publikation.",
                "2. `bogen.csv` ausfuellen: `vollstaendig` (ja/nein), `korrekt` (ja/nein/teilweise),",
                "   `statistiktyp_eindeutig` (ja/nein), `begruendung` (ein bis drei Saetze),",
                "   `korrekturwert` nur wenn `korrekt` = nein.",
                "3. Erst danach die Auswertung starten. Es gibt hier kein `versiegelt/`:",
                "   Vorhersagen und Registry bleiben ausserhalb dieses Ordners und werden",
                "   erst nach dem Ausfuellen zusammengefuehrt.",
                "",
                "## Was bewusst fehlt",
                "",
                "- **Modellvorhersagen.** Die Beurteilung darf nicht wissen, was das Modell",
                "  geliefert hat, sonst wird Gold gegen Modell statt gegen Publikation geprueft.",
                "- **Registry-Werte.** Sie sind eine zweite Quelle, kein Beleg. Wer sie vorher",
                "  sieht, adjudiziert den Konflikt zwischen Quelle A und B, nicht das Gold.",
                "",
                "## Nicht vorher oeffnen",
                "",
                "`adjudikation_belege.json` (enthaelt Registry-Werte),",
                "`phase3_zweitpruefung.csv` (enthaelt frueheres Urteil),",
                "`runs/*/predictions.jsonl` (Modellausgaben).",
                "",
                "## Warum das zaehlt",
                "",
                "Ohne diese Pruefung ist nicht entscheidbar, ob die 66 FP und 94 FN bei",
                "`mean`/`standard_deviation` Modellfehler oder Goldfehler sind. Jede",
                "Verbesserung vorher optimiert gegen eine unbekannte Zielgroesse.",
                "",
            ]
            )
            + "\n"
        )

    print(f"Paket: {ziel}")
    print(f"Faelle: {len(belege)} | bogen.csv Zeilen: {len(csv_zeilen) - 1}")
    print("Enthalten: paket.md, bogen.csv, LIESMICH.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
