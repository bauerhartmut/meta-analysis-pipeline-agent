"""Schritt 32: Model Quality, System Reliability, End-to-End Performance.

Drei Werte, die nicht austauschbar sind, plus die Zerlegung

    End-to-End = System Reliability * Erfolgsquote unter den verarbeiteten

denn beide Hebel multiplizieren sich. Alles aus dem kanonischen Snapshot,
keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def status_von(row: dict | None) -> str:
    if row is None:
        return "not_started"
    if (row.get("predicted") or {}).get("cells"):
        return "predicted"
    http = row.get("http_status")
    fk = (row.get("fehlerklasse") or "").strip()
    if http in (0, 429, 503):
        return "gateway"
    if fk.startswith("kein_json") or fk.startswith("json_fehler"):
        return "unparseable"
    if fk == "keine_verwertbaren_zellen":
        return "abstention"
    return "unknown"


def werte(records: list[dict], latest: dict[str, dict]) -> dict:
    st: Counter = Counter()
    gold_zellen = pred_zellen = treffer = 0
    for rec in records:
        row = latest.get(rec["record_id"])
        st[status_von(row)] += 1
        gold = [(c["field"], float(c["value"])) for c in rec["gold"]["cells"]]
        pred = [
            (c["field"], float(c["value"]))
            for c in ((row or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]
        gold_zellen += len(gold)
        pred_zellen += len(pred)
        used: set[int] = set()
        for feld, wert in gold:
            kand = [
                (abs(pw - wert), i)
                for i, (pf, pw) in enumerate(pred)
                if i not in used and pf == feld
            ]
            if not kand:
                continue
            delta, i = min(kand)
            if delta <= TOL:
                used.add(i)
                treffer += 1
    n = len(records)
    verarbeitet = st["predicted"] + st["abstention"] + st["unparseable"]
    ohne_antwort = st["not_started"] + st["gateway"]
    return {
        "records": n,
        "status": dict(st),
        "gold_zellen": gold_zellen,
        "pred_zellen": pred_zellen,
        "treffer": treffer,
        "verarbeitet": verarbeitet,
        "ohne_antwort": ohne_antwort,
        "ohne_verwertbares_ergebnis": n - st["predicted"],
        # System Reliability: Record hat eine technische Antwort erhalten
        "system_reliability": verarbeitet / n if n else 0.0,
        # Model Quality: Trefferquote auf dem, was das Modell tatsaechlich ausgab
        "model_quality_zellen": treffer / pred_zellen if pred_zellen else 0.0,
        "model_quality_records": st["predicted"] / verarbeitet if verarbeitet else 0.0,
        # End-to-End: Record mit verwertbarem Ergebnis
        "end_to_end": st["predicted"] / n if n else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    g = werte(records, latest)
    splits = {
        s: werte([r for r in records if r["document"]["split"] == s], latest)
        for s in ("train", "dev", "test")
    }

    # Zerlegung: Reliability * Erfolgsquote unter den verarbeiteten == End-to-End
    produkt = g["system_reliability"] * g["model_quality_records"]
    zerlegung_ok = abs(produkt - g["end_to_end"]) < 5e-12

    out = ROOT / "audits" / "goldluecken_20261205"
    bericht = {
        "snapshot_id": args.snapshot_id,
        "definitionen": {
            "system_reliability": "Records mit technischer Antwort / Records "
                                  "(predicted + abstention + unparseable)",
            "model_quality": "Treffer / ausgegebene Zellen; zusaetzlich "
                             "verwertbare Records / verarbeitete Records",
            "end_to_end": "Records mit verwertbarem Ergebnis / Records",
            "zerlegung": "end_to_end = system_reliability * model_quality_records",
        },
        "gesamt": g,
        "splits": splits,
        "zerlegung": {
            "system_reliability": g["system_reliability"],
            "erfolg_unter_verarbeiteten": g["model_quality_records"],
            "produkt": produkt,
            "end_to_end": g["end_to_end"],
            "identisch": zerlegung_ok,
        },
        "pruefungen": [
            {"invariante": "Summe Status = Records", "status": "PASS" if sum(g["status"].values()) == g["records"] else "FAIL",
             "detail": f"{sum(g['status'].values())} vs {g['records']}"},
            {"invariante": "Treffer <= ausgegebene Zellen <= Goldzellen",
             "status": "PASS" if g["treffer"] <= g["pred_zellen"] <= g["gold_zellen"] else "FAIL",
             "detail": f"{g['treffer']} <= {g['pred_zellen']} <= {g['gold_zellen']}"},
            {"invariante": "Zerlegung E2E = Reliability * Erfolg unter verarbeiteten",
             "status": "PASS" if zerlegung_ok else "FAIL",
             "detail": f"{g['system_reliability']:.6f} * {g['model_quality_records']:.6f} = {produkt:.6f} vs {g['end_to_end']:.6f}"},
            {"invariante": "ohne Antwort + mit Antwort = Records",
             "status": "PASS" if g["ohne_antwort"] + g["verarbeitet"] == g["records"] else "FAIL",
             "detail": f"{g['ohne_antwort']} + {g['verarbeitet']} = {g['records']}"},
        ],
    }
    (out / "drei_leistungswerte.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    st = g["status"]
    md = [
        "# Drei Leistungswerte — kanonischer Snapshot",
        "",
        f"Snapshot `{args.snapshot_id}`, {g['records']} Records, {g['gold_zellen']} Goldzellen.",
        "",
        "| Wert | Definition | Ergebnis |",
        "| --- | --- | ---: |",
        f"| Model Quality | Treffer / ausgegebene Zellen | {g['model_quality_zellen']:.4f} "
        f"({g['treffer']} / {g['pred_zellen']}) |",
        f"| Model Quality (Records) | verwertbare / verarbeitete Records | "
        f"{g['model_quality_records']:.4f} ({st.get('predicted', 0)} / {g['verarbeitet']}) |",
        f"| System Reliability | Records mit technischer Antwort / Records | "
        f"{g['system_reliability']:.4f} ({g['verarbeitet']} / {g['records']}) |",
        f"| End-to-End Performance | Records mit verwertbarem Ergebnis / Records | "
        f"{g['end_to_end']:.4f} ({st.get('predicted', 0)} / {g['records']}) |",
        "",
        "## Zerlegung",
        "",
        f"`{g['system_reliability']:.4f} * {g['model_quality_records']:.4f} = {produkt:.4f}` "
        f"— identisch mit End-to-End ({'PASS' if zerlegung_ok else 'FAIL'}).",
        "",
        "Beide Hebel multiplizieren sich: ein Record ohne Antwort kann nicht verwertbar",
        "werden, und ein verarbeiteter Record mit falscher Extraktion zaehlt nicht als",
        "Erfolg. Deshalb ist eine Verbesserung der Reliability bei gleicher Model Quality",
        "genauso wirksam wie eine Verbesserung der Model Quality bei gleicher Reliability.",
        "",
        "## Wo die 114 ohne verwertbares Ergebnis herkommen",
        "",
        "| Ursache | Records | Anteil an 209 |",
        "| --- | ---: | ---: |",
        f"| keine Antwort: nicht gestartet | {st.get('not_started', 0)} | "
        f"{st.get('not_started', 0) / g['records']:.3f} |",
        f"| keine Antwort: Gateway (0 / 429 / 503) | {st.get('gateway', 0)} | "
        f"{st.get('gateway', 0) / g['records']:.3f} |",
        f"| Antwort, aber nicht parsebar | {st.get('unparseable', 0)} | "
        f"{st.get('unparseable', 0) / g['records']:.3f} |",
        f"| ausdrueckliche Abstention | {st.get('abstention', 0)} | "
        f"{st.get('abstention', 0) / g['records']:.3f} |",
        f"| **Summe** | **{g['ohne_verwertbares_ergebnis']}** | "
        f"{g['ohne_verwertbares_ergebnis'] / g['records']:.3f} |",
        "",
        "## Je Split",
        "",
        "| Split | Records | Model Quality (Zellen) | System Reliability | End-to-End |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[
            f"| {s} | {w['records']} | {w['model_quality_zellen']:.4f} | "
            f"{w['system_reliability']:.3f} | {w['end_to_end']:.3f} |"
            for s, w in splits.items()
        ],
        "",
        "Die Split-Werte sind wegen der ungleichen Ausfaelle nicht repraesentativ;",
        "`dev` hat die niedrigste Reliability und ist am staerksten betroffen.",
        "",
        "## Szenario: nur die Reliability verbessern",
        "",
        "Bedingte Erfolgsquote konstant bei "
        f"{g['model_quality_records']:.4f} (95 / {g['verarbeitet']}):",
        "",
        "| System Reliability | End-to-End | Differenz zu jetzt |",
        "| ---: | ---: | ---: |",
        *[
            f"| {r:.2f} | {r * g['model_quality_records']:.4f} | "
            f"{r * g['model_quality_records'] - g['end_to_end']:+.4f} |"
            for r in (0.60, 0.70, 0.80, 0.90, 0.95, 1.00)
        ],
        "",
        "Szenario, keine Prognose: es unterstellt, dass die zusaetzlich verarbeiteten",
        "Records dieselbe bedingte Erfolgsquote erreichen. Genau das ist offen — die 56",
        "nicht gestarteten Records sind ungemessen, nicht leicht.",
        "",
        "## Grenzen",
        "",
        "Model Quality ist eine Trefferquote gegen das vorhandene Gold. Ob ein Treffer",
        "auch semantisch richtig ist (richtiger Arm, Zeitpunkt, Statistiktyp), sagt sie",
        "nicht — dafuer braucht es die Klassifikation nach `fehlerursachen_protokoll.md`.",
        "",
    ]
    (out / "drei_leistungswerte.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Model Quality {g['model_quality_zellen']:.4f} ({g['treffer']}/{g['pred_zellen']}) | "
        f"Model Quality Records {g['model_quality_records']:.4f} ({st.get('predicted',0)}/{g['verarbeitet']}) | "
        f"Reliability {g['system_reliability']:.4f} ({g['verarbeitet']}/{g['records']}) | "
        f"E2E {g['end_to_end']:.4f} | Zerlegung {'PASS' if zerlegung_ok else 'FAIL'} | "
        f"ohne Ergebnis {g['ohne_verwertbares_ergebnis']}"
    )
    print("Pruefungen:", [(p["invariante"][:40], p["status"]) for p in bericht["pruefungen"]])
    return 0 if all(p["status"] == "PASS" for p in bericht["pruefungen"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
