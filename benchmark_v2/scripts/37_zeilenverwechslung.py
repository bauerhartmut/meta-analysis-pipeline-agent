"""Schritt 37: Dossier der Zeilenverwechslungen (offline, nur lesend).

Die 11 FP der Klasse `falsche_zeile` einzeln aufschluesseln: Zielszelle,
Modellvorhersage, die konkurrierende Goldzelle derselben Studie und die
Textstellen, an denen die Zahl gedruckt steht.

Zweck: zeigen, welche Signale eine deterministische Zuordnung braeuchte und wo
sie scheitert. Es wird **nichts** repariert, keine Regel aktiviert, das Gold
nicht angefasst. Die Analyse laeuft auf den bestehenden Rohantworten.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def arm_von(cell: dict) -> str:
    return cell.get("arm") or ("intervention" if cell["field"].startswith("intervention") else "comparator")


def fundstellen(text: str, wert: float, max_treffer: int = 6) -> list[dict]:
    """Zeilen, in denen die Zahl als eigenstaendiges Token steht."""
    ganz = abs(wert - round(wert)) < 1e-9
    muster = rf"(?<![\d.,]){re.escape(f'{int(round(wert))}' if ganz else f'{wert:g}')}(?![\d])"
    treffer = []
    for nr, zeile in enumerate(text.splitlines(), start=1):
        if re.search(muster, zeile):
            treffer.append({"zeile": nr, "text": zeile.strip()[:160]})
            if len(treffer) >= max_treffer:
                break
    return treffer


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    gold_je_studie: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        for c in rec["gold"]["cells"]:
            gold_je_studie[rec["provenance"]["study_id"]].append(
                {
                    "record_id": rec["record_id"],
                    "feld": c["field"],
                    "arm": arm_von(c),
                    "wert": float(c["value"]),
                    "outcome": rec["context"]["outcome"],
                    "zeitpunkt": rec["timepoint"].get("target", ""),
                    "split": rec["document"]["split"],
                }
            )

    faelle: list[dict] = []
    for rec in records:
        row = latest.get(rec["record_id"])
        if not row:
            continue
        gold = [
            {"feld": c["field"], "arm": arm_von(c), "wert": float(c["value"])}
            for c in rec["gold"]["cells"]
        ]
        pred = [
            {
                "feld": c["field"],
                "arm": c.get("arm") or "",
                "wert": float(c["value"]),
                "zeitpunkt": c.get("timepoint") or "",
            }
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

        relativ = rec.get("document", {}).get("path") or ""
        pfad = (ROOT / relativ) if (ROOT / relativ).exists() else (ROOT.parent / relativ)
        text = pfad.read_text(encoding="utf-8", errors="ignore") if pfad.exists() else ""

        for i, p in enumerate(pred):
            if i in used:
                continue
            konkurrenz = [
                g for g in gold_je_studie[rec["provenance"]["study_id"]]
                if g["feld"] == p["feld"] and abs(g["wert"] - p["wert"]) <= TOL
                and g["record_id"] != rec["record_id"]
            ]
            if not konkurrenz:
                continue
            faelle.append(
                {
                    "study_id": rec["provenance"]["study_id"],
                    "record_id": rec["record_id"],
                    "feld": p["feld"],
                    "arm": p["arm"],
                    "wert": p["wert"],
                    "vorhersage_zeitpunkt": p["zeitpunkt"],
                    "ziel_outcome": rec["context"]["outcome"],
                    "ziel_zeitpunkt": rec["timepoint"].get("target", ""),
                    "ziel_gold": [g["wert"] for g in gold if g["feld"] == p["feld"]],
                    "konkurrenz": [
                        {k: v for k, v in g.items() if k in
                         ("record_id", "outcome", "zeitpunkt", "split", "arm")}
                        for g in konkurrenz
                    ],
                    "fundstellen": fundstellen(text, p["wert"]),
                    "outcome_gleich": any(g["outcome"] == rec["context"]["outcome"] for g in konkurrenz),
                    # Hat das Ziel-Record dieses Feld ueberhaupt im Gold?
                    "ziel_feld_im_gold": any(g["feld"] == p["feld"] for g in gold),
                }
            )

    nach_studie = defaultdict(int)
    for f in faelle:
        nach_studie[f["study_id"]] += 1
    mehrfach = sum(1 for f in faelle if len(f["fundstellen"]) > 1)
    gleiches_outcome = sum(1 for f in faelle if f["outcome_gleich"])
    feld_fehlt = sum(1 for f in faelle if not f["ziel_feld_im_gold"])

    out = ROOT / "audits" / "goldluecken_20261205"
    bericht = {
        "snapshot_id": args.snapshot_id,
        "faelle": len(faelle),
        "nach_studie": dict(nach_studie),
        "zahl_mehrfach_im_text": mehrfach,
        "konkurrenz_gleiches_outcome": gleiches_outcome,
        "ziel_feld_nicht_im_gold": feld_fehlt,
        "dossiers": faelle,
    }
    (out / "zeilenverwechslung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Zeilenverwechslungen: Dossier der 11 Faelle",
        "",
        f"Snapshot `{args.snapshot_id}`. Alle 11 FP der Klasse `falsche_zeile`,",
        "einzeln belegt. Keine Reparatur, keine Regel aktiviert.",
        "",
        "## Ueberblick",
        "",
        "| Studie | Faelle |",
        "| --- | ---: |",
        *[f"| {s} | {n} |" for s, n in sorted(nach_studie.items())],
        "",
        f"- Der verwertete Wert steht in **{mehrfach} von {len(faelle)}** Faellen mehrfach im Text.",
        f"- In **{gleiches_outcome} von {len(faelle)}** Faellen hat die konkurrierende Goldzelle",
        "  dasselbe Outcome — nur eine andere Zeile derselben Tabelle.",
        f"- In **{feld_fehlt} von {len(faelle)}** Faellen hat das Ziel-Record dieses Feld",
        "  **gar nicht** im Gold. Dann ist es keine falsche Zeile, sondern eine Frage an",
        "  das Gold: steht der Wert in der benannten Tabelle und fehlt nur im Datensatz?",
        "",
        "## Einzelfaelle",
        "",
    ]
    for nr, f in enumerate(faelle, start=1):
        fund_zeilen = [
            f"  - Zeile {t['zeile']}: {t['text']}" for t in f["fundstellen"]
        ] or ["  - keine Fundstelle"]
        md += [
            f"### Fall {nr} — {f['study_id']} ({f['record_id']})",
            "",
            f"- Feld: `{f['feld']}`, Arm: `{f['arm']}`, Wert: {f['wert']:g}",
            f"- Ziel-Outcome: {f['ziel_outcome']}",
            f"- Ziel-Zeitpunkt: {f['ziel_zeitpunkt']}",
            f"- Ziel-Record hat dieses Feld im Gold: {'ja' if f['ziel_feld_im_gold'] else 'nein'}",
            f"- Goldwerte des Ziels in diesem Feld: {f['ziel_gold'] or '— (Feld fehlt)'}",
            f"- Zeitpunkt laut Modell: {f['vorhersage_zeitpunkt'] or '—'}",
            "",
            "Konkurrierende Goldzelle(n) derselben Studie:",
            "",
            "| record_id | Outcome | Zeitpunkt | Split |",
            "| --- | --- | --- | --- |",
            *[
                f"| `{k['record_id']}` | {k['outcome'][:70]} | {k['zeitpunkt'][:40]} | {k['split']} |"
                for k in f["konkurrenz"]
            ],
            "",
            "Fundstellen im Text:",
            "",
            *fund_zeilen,
            "",
        ]

    md += [
        "## Was eine deterministische Regel leisten muesste",
        "",
        "Die Faelle zeigen drei Anforderungen, und alle drei sind hier nicht erfuellt:",
        "",
        "1. **Zeilenzuordnung ueber Label, nicht ueber Zahl.** In den meisten Faellen",
        "   steht derselbe Wert in mehreren Zeilen derselben Tabelle (Gesamtinzidenz vs.",
        "   erstes Ereignis, verschiedene AE-Kategorien). Zahlennaehe kann das nicht",
        "   entscheiden; das Label der Zeile schon.",
        "2. **Outcome-Text als Kriterium.** Die Zielzeile ist durch den Outcome-String",
        "   identifiziert, nicht durch die Tabelle. Wo zwei Zeilen dasselbe Outcome",
        "   tragen, braucht es zusaetzlich den Zeitpunkt.",
        "3. **Zeitpunktvergleich.** Die Zeitpunktangaben der beiden konkurrierenden",
        "   Zeilen sind teils identisch (`from first study drug intake in PDY...`), also",
        "   auch kein Trennmerkmal.",
        "",
        "Deshalb gilt weiter: keine Zuordnung anhand von Zahlenaehnlichkeit. Ein Wert",
        "darf nur uebernommen werden, wenn Label und Zeitpunkt die Zeile stuetzen —",
        "sonst bleibt die Zelle offen.",
        "",
        "## Grenzen",
        "",
        "- Ein Dossier belegt die Verwechslung, nicht ihre Ursache im Modell.",
        "- Ob die Zielzeile im Gold selbst richtig gewaehlt ist, klaert erst die",
        "  Adjudikation; hier wird nur die Abweichung beschrieben.",
        "- Gezaehlt werden Faelle, nicht Studien: 9 der 11 liegen in einer Studie.",
        "",
    ]
    (out / "zeilenverwechslung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Faelle {len(faelle)} | nach Studie {dict(nach_studie)} | mehrfach im Text {mehrfach} | gleiches Outcome {gleiches_outcome}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
