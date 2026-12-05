"""Schritt 39: Truncation-Recovery — Prototyp, getrennt vom Scorer.

Rettet aus abgeschnittenen Modellantworten **ausschliesslich vollstaendig
abgeschlossene** JSON-Zellobjekte. Unvollstaendige Objekte werden verworfen, es
wird nichts ergaenzt, nichts geschaetzt, nichts synthetisiert.

Der produktive Parser und der Scorer bleiben unveraendert: dieses Skript liest
`predictions.jsonl` und `records.jsonl` und schreibt einen eigenen Bericht.
Read-only, keine Modellaufrufe.

Verglichen wird je Fall:
    original   Zellen, die der Standardparser aus derselben Antwort gewann
    recovery   Zellen, die der tolerante Parser zusaetzlich gewinnt
    gold       Treffer beider Varianten gegen den kanonischen Goldstand

Regel fuer „vollstaendig“: das Objekt muss mit `}` geschlossen sein. Ein Objekt,
das im String endet, wird verworfen.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6

FELD = re.compile(r"^[a-z_]+$")


def vollstaendige_objekte(text: str) -> list[str]:
    """Balancierte JSON-Objekte aus einem Fragment lesen.

    Nur Objekte, deren Klammer geschlossen ist, werden zurueckgegeben. Ein
    Objekt, das im String endet, faellt weg - genau die Regel des Auftrags.
    """
    ergebnis: list[str] = []
    starts: list[int] = []
    in_string = False
    escape = False
    for i, ch in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            starts.append(i)
        elif ch == "}" and starts:
            start = starts.pop()
            ergebnis.append(text[start : i + 1])
    return ergebnis


def zellen_aus(content: str) -> list[dict]:
    """Vollstaendige Zellobjekte; alles andere wird verworfen."""
    zellen: list[dict] = []
    for roh in vollstaendige_objekte(content):
        try:
            obj = json.loads(roh)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        feld = obj.get("field")
        arm = obj.get("arm")
        wert = obj.get("value")
        if not (isinstance(feld, str) and FELD.match(feld)):
            continue
        if arm not in ("intervention", "comparator"):
            continue
        if not isinstance(wert, (int, float)):
            continue
        zellen.append({"field": feld, "arm": arm, "value": float(wert)})
    return zellen


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    snap = ROOT / "snapshots" / args.snapshot_id
    records = {r["record_id"]: r for r in read_jsonl(snap / "records.jsonl")}
    rows = [r for r in read_jsonl(snap / "predictions.jsonl") if r.get("model") == args.model]

    faelle = []
    for row in rows:
        fk = (row.get("fehlerklasse") or "").strip()
        if not (fk.startswith("kein_json") or fk.startswith("json_fehler")):
            continue
        content = row.get("content") or ""
        original = list(((row.get("predicted") or {}).get("cells") or []))
        gerettet = zellen_aus(content)
        gold = [
            (c["field"], float(c["value"]))
            for c in records.get(row["record_id"], {}).get("gold", {}).get("cells", [])
        ]

        def treffer(zellen: list[dict]) -> int:
            verwendet: set[int] = set()
            n = 0
            for feld, wert in gold:
                for i, z in enumerate(zellen):
                    if i in verwendet or z["field"] != feld:
                        continue
                    if abs(float(z["value"]) - wert) <= TOL:
                        verwendet.add(i)
                        n += 1
                        break
            return n

        faelle.append(
            {
                "record_id": row["record_id"],
                "fehlerklasse": fk or "(leer)",
                "http_status": row.get("http_status"),
                "finish_reason": row.get("finish_reason"),
                "content_zeichen": len(content),
                "original_zellen": len(original),
                "recovery_zellen": len(gerettet),
                "gold_zellen": len(gold),
                "original_treffer": treffer(original),
                "recovery_treffer": treffer(gerettet),
                "recovery_detail": gerettet,
            }
        )

    mit_content = [f for f in faelle if f["content_zeichen"] > 0]
    zusatz_treffer = sum(f["recovery_treffer"] - f["original_treffer"] for f in faelle)
    zusatz_zellen = sum(f["recovery_zellen"] - f["original_zellen"] for f in faelle)
    falsch = sum(f["recovery_zellen"] - f["recovery_treffer"] for f in faelle)

    bericht = {
        "snapshot_id": args.snapshot_id,
        "faelle": len(faelle),
        "faelle_mit_content": len(mit_content),
        "faelle_ohne_content": len(faelle) - len(mit_content),
        "zellen_zusaetzlich": zusatz_zellen,
        "treffer_zusaetzlich": zusatz_treffer,
        "gerettete_zellen_ohne_goldtreffer": falsch,
        "regel": "nur geschlossene JSON-Objekte; keine Ergaenzung; Original bleibt archiviert",
        "detail": faelle,
    }
    out = ROOT / "audits" / "goldluecken_20261205"
    (out / "truncation_recovery.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    md = [
        "# Truncation-Recovery — Offline-Test",
        "",
        f"Snapshot `{args.snapshot_id}`, {len(faelle)} nicht parsebare Antworten.",
        "Prototyp getrennt vom Scorer; produktiver Parser unveraendert.",
        "",
        f"- Antworten mit Inhalt: {len(mit_content)} von {len(faelle)}",
        f"- zusaetzlich gewonnene Zellen: {zusatz_zellen}",
        f"- davon Goldtreffer: {zusatz_treffer}",
        f"- davon ohne Goldtreffer: {falsch}",
        "",
    ]
    if mit_content:
        md += [
            "## Fälle mit rettbaren Objekten",
            "",
            "| record_id | Klasse | Zeichen | Zellen original | Zellen recovery | Treffer original | Treffer recovery |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for f in mit_content:
            md.append(
                f"| `{f['record_id']}` | {f['fehlerklasse'][:28]} | {f['content_zeichen']} "
                f"| {f['original_zellen']} | {f['recovery_zellen']} "
                f"| {f['original_treffer']} | {f['recovery_treffer']} |"
            )
    md += [
        "",
        "## Auswirkung, falls uebernommen (nicht angewendet)",
        "",
        "Nur zur Einordnung. Ein Uebernehmen waere eine Scorer-Aenderung und braucht",
        "einen neuen Snapshot; die Zahlen hier sind eine Offline-Probe.",
        "",
        "## Grenzen",
        "",
        "- Nur geschlossene Objekte werden uebernommen; ein Objekt, das im String endet,",
        "  faellt weg. Damit ist die Rettung bewusst konservativ.",
        "- Ob eine gerettete Zelle semantisch richtig verortet ist, prueft der",
        "  Goldabgleich — nicht die Herkunft.",
        "- Antworten mit leerem `content` sind nicht reparierbar; das ist harte",
        "  Truncation vor dem ersten Token.",
        "",
    ]
    (out / "truncation_recovery.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Faelle {len(faelle)} | mit Inhalt {len(mit_content)} | "
        f"Zellen +{zusatz_zellen} | Treffer +{zusatz_treffer} | ohne Goldtreffer {falsch}"
    )
    for f in mit_content:
        print(f"  {f['record_id']} {f['content_zeichen']} Zeichen: "
              f"{f['original_zellen']} -> {f['recovery_zellen']} Zellen, "
              f"Treffer {f['original_treffer']} -> {f['recovery_treffer']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
