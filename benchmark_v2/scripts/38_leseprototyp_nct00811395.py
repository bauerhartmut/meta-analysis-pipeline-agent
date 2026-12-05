"""Schritt 38: Leseprototyp — sind die 9 Zeilenverwechslungen eindeutig loesbar?

Frage: laesst sich mit Tabellenmerkmalen (Zeilenlabel, Spalte, Outcome,
Zeitpunkt) eindeutig bestimmen, welche Zeile zu welchem Gold-Record gehoert?

Vorgehen, rein lesend:
1. Fuer jeden der 9 Faelle die Textzeilen suchen, in denen der verwertete Wert
   gedruckt steht, und deren Zeilenlabel auslesen.
2. Zaehlen, wie viele Gold-Records derselben Studie **denselben Outcome-Text und
   denselben Zeitpunkt** tragen. Ist das mehr als eins, fehlt dem Gold selbst das
   Unterscheidungsmerkmal.
3. Urteil je Fall: `eindeutig` nur wenn genau ein Record das Paar
   (Outcome, Zeitpunkt) traegt UND das Zeilenlabel auf den Outcome abbildbar ist.

Es wird nichts repariert und keine Regel aktiviert. Ergebnis ist eine Aussage
ueber die Loesbarkeit, nicht ueber das Modell.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6
STOPP = {
    "overview", "adverse", "events", "event", "with", "from", "participants",
    "the", "and", "for", "number", "potential", "risk", "occurence", "occurrence",
}


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def arm_von(cell: dict) -> str:
    return cell.get("arm") or ("intervention" if cell["field"].startswith("intervention") else "comparator")


def woerter(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zA-Z]{4,}", (text or "").lower()) if w not in STOPP}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--study", default="NCT00811395")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    studie = [r for r in records if r["provenance"]["study_id"] == args.study]
    gruppen: dict[tuple[str, str], list[str]] = defaultdict(list)
    for r in studie:
        gruppen[(r["context"]["outcome"].strip().lower(), r["timepoint"].get("target", "").strip().lower())].append(
            r["record_id"]
        )

    gold_je_studie = defaultdict(list)
    for r in studie:
        for c in r["gold"]["cells"]:
            gold_je_studie[c["field"]].append((r["record_id"], float(c["value"])))

    text = ""
    pfad = None
    for r in studie:
        relativ = r["document"].get("path") or ""
        kandidat = (ROOT / relativ) if (ROOT / relativ).exists() else (ROOT.parent / relativ)
        if kandidat.exists():
            text = kandidat.read_text(encoding="utf-8", errors="ignore")
            pfad = kandidat
            break
    zeilen = text.splitlines()

    faelle: list[dict] = []
    for rec in studie:
        row = latest.get(rec["record_id"])
        if not row:
            continue
        gold = [{"feld": c["field"], "wert": float(c["value"])} for c in rec["gold"]["cells"]]
        pred = [
            {"feld": c["field"], "arm": c.get("arm") or "", "wert": float(c["value"])}
            for c in ((row.get("predicted") or {}).get("cells") or [])
            if c.get("field") and c.get("value") is not None
        ]
        used: set[int] = set()
        for g in gold:
            cand = [(abs(p["wert"] - g["wert"]), i) for i, p in enumerate(pred)
                    if i not in used and p["feld"] == g["feld"]]
            if cand:
                d, i = min(cand)
                if d <= TOL:
                    used.add(i)
        for i, p in enumerate(pred):
            if i in used:
                continue
            konkurrenz = [
                rid for (rid, wert) in gold_je_studie.get(p["feld"], [])
                if abs(wert - p["wert"]) <= TOL and rid != rec["record_id"]
            ]
            if not konkurrenz:
                continue
            ganz = abs(p["wert"] - round(p["wert"])) < 1e-9
            muster = rf"(?<![\d.,]){int(round(p['wert']))}(?![\d])" if ganz else rf"(?<![\d.,]){p['wert']:g}(?![\d])"
            kandidaten_zeilen = []
            for nr, zeile in enumerate(zeilen, start=1):
                if "|" in zeile and re.search(muster, zeile):
                    label = zeile.split("|")[0].strip()
                    kandidaten_zeilen.append({"zeile": nr, "label": label[:90]})
            gemeinsam = gruppen[(rec["context"]["outcome"].strip().lower(),
                                 rec["timepoint"].get("target", "").strip().lower())]
            label_trifft = any(
                woerter(k["label"]) & woerter(rec["context"]["outcome"]) for k in kandidaten_zeilen
            )
            if len(gemeinsam) == 1 and label_trifft:
                urteil = "eindeutig"
            elif len(gemeinsam) == 1:
                urteil = "outcome_und_zeitpunkt_trennen_aber_label_fehlt"
            else:
                urteil = "mehrdeutig"
            faelle.append(
                {
                    "record_id": rec["record_id"],
                    "feld": p["feld"],
                    "wert": p["wert"],
                    "outcome": rec["context"]["outcome"],
                    "zeitpunkt": rec["timepoint"].get("target", ""),
                    "records_mit_gleichem_outcome_und_zeitpunkt": len(gemeinsam),
                    "konkurrierende_records": konkurrenz,
                    "textzeilen": kandidaten_zeilen[:5],
                    "label_trifft_outcome": label_trifft,
                    "urteil": urteil,
                    "kontext_felder": sorted(rec["context"].keys()),
                }
            )

    zaehlung = defaultdict(int)
    for f in faelle:
        zaehlung[f["urteil"]] += 1

    out = ROOT / "audits" / "goldluecken_20261205"
    bericht = {
        "snapshot_id": args.snapshot_id,
        "studie": args.study,
        "text": str(pfad.relative_to(ROOT.parent)) if pfad else None,
        "faelle": len(faelle),
        "urteile": dict(zaehlung),
        "dossiers": faelle,
    }
    (out / "prototyp_nct00811395.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Leseprototyp: sind die 9 Faelle eindeutig loesbar?",
        "",
        f"Studie `{args.study}`, Snapshot `{args.snapshot_id}`, Text "
        f"`{bericht['text']}`.",
        "Rein lesend, nichts repariert, keine Regel aktiviert.",
        "",
        "## Ergebnis",
        "",
        "| Urteil | Faelle | Bedeutung |",
        "| --- | ---: | --- |",
        f"| `eindeutig` | {zaehlung.get('eindeutig', 0)} | Gold-Kontext und Zeilenlabel "
        "bestimmen genau eine Zeile |",
        f"| `outcome_und_zeitpunkt_trennen_aber_label_fehlt` | "
        f"{zaehlung.get('outcome_und_zeitpunkt_trennen_aber_label_fehlt', 0)} | "
        "genau ein Record, aber kein Labelbezug |",
        f"| `mehrdeutig` | {zaehlung.get('mehrdeutig', 0)} | mehrere Records teilen "
        "Outcome und Zeitpunkt |",
        "",
        "## Einzelfaelle",
        "",
        "| # | record_id | Feld | Wert | Records mit gleichem Outcome+Zeitpunkt | Zeilenlabel im Text | Urteil |",
        "| ---: | --- | --- | ---: | ---: | --- | --- |",
    ]
    for nr, f in enumerate(faelle, start=1):
        labels = "; ".join(k["label"] for k in f["textzeilen"])[:90] or "—"
        md.append(
            f"| {nr} | `{f['record_id'][-6:]}` | `{f['feld']}` | {f['wert']:g} "
            f"| {f['records_mit_gleichem_outcome_und_zeitpunkt']} | {labels} | `{f['urteil']}` |"
        )

    md += [
        "",
        "## Warum das die Grenze zeigt",
        "",
        "Die Gold-Records dieser Studie tragen im Kontext nur ein grobes Outcome",
        "(`Overview of Adverse Events [AE]`, `Overview of AE With Potential Risk of",
        "Occurence`) und denselben Zeitpunkt. Was sie unterscheidet — das Ereignis,",
        "also das Zeilenlabel der Tabelle — steht **nicht** im Gold.",
        "",
        "Damit ist die Zuordnung nicht durch Regelanwendung zu gewinnen, sondern nur",
        "durch eine Entscheidung: entweder das Gold um das Zeilenlabel erweitern oder",
        "die Zelle offen lassen. Zahlennaehe hilft nicht, weil dieselben Werte in",
        "mehreren Zeilen gedruckt sind.",
        "",
        "Genau die Evidenzfelder, die hier fehlen (Tabellen-ID, Zeilenlabel,",
        "Spaltenlabel, Zuordnungssicherheit), stehen im Schema",
        "`evidence_datensatz_schema.md`.",
        "",
    ]
    (out / "prototyp_nct00811395.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Faelle {len(faelle)} | Urteile {dict(zaehlung)}")
    for f in faelle:
        print(f"  {f['record_id'][-6:]} {f['feld']} {f['wert']:g}: "
              f"{f['records_mit_gleichem_outcome_und_zeitpunkt']} Records, {f['urteil']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
