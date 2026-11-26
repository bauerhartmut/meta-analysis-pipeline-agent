"""V2.2-J, Phase 1.2: Auswertung des Diagnoselaufs ueber die 32 leeren V2-Zeilen.

Nur lesend. Je Zeile: finish_reason, Zellenzahl, reasoning_chars/tokens.
Fuer weiterhin leere Zeilen wird ein Auszug (max. 300 Zeichen) des Denktexts
abgelegt, damit die Begruendung belegbar ist.
"""
from __future__ import annotations
import json
import re
import statistics
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RUN = REPO / "public_benchmark/extended_benchmark/runs/v22j_diag/predictions.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
ALT = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
OUT = Path(__file__).resolve().parent


def zeilen(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def zellenzahl(zeile: dict) -> int:
    return len(((zeile.get("predicted") or {}).get("cells")) or [])


def kurz(text: str, n: int = 300) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    return t[:n]


def main() -> int:
    neu = {z["record_id"]: z for z in zeilen(RUN)}
    alt = {z["record_id"]: z for z in zeilen(ALT)}
    dev = {str(r["record_id"]) for r in json.loads(B6_FILE.read_text(encoding="utf-8"))["runs"]}

    faelle = []
    for rid in sorted(neu):
        z = neu[rid]
        n = zellenzahl(z)
        faelle.append({
            "record_id": rid,
            "split": "dev379" if rid in dev else "disjunkt320",
            "finish_reason": z.get("finish_reason"),
            "zellen_neu": n,
            "leer_geblieben": n == 0,
            "content_chars": z.get("content_chars"),
            "reasoning_chars": z.get("reasoning_chars"),
            "reasoning_tokens": z.get("reasoning_tokens"),
            "completion_tokens": z.get("completion_tokens"),
            "elapsed_s": z.get("elapsed_s"),
            "fehlerklasse": z.get("fehlerklasse"),
            "http_status": z.get("http_status"),
            "zellen_alt": zellenzahl(alt.get(rid) or {}),
        })

    records = {}
    for line in (REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl").read_text(
        encoding="utf-8"
    ).splitlines():
        if line.strip():
            r = json.loads(line)
            records[r["record_id"]] = r
    for f in faelle:
        f["goldzellen"] = len((records[f["record_id"]].get("gold") or {}).get("cells") or [])

    leer = [f for f in faelle if f["leer_geblieben"]]
    voll = [f for f in faelle if not f["leer_geblieben"]]
    for f in leer:
        f["reasoning_auszug"] = kurz(neu[f["record_id"]].get("reasoning_text") or "")

    def stat(rows: list[dict], feld: str) -> dict:
        werte = [r[feld] for r in rows if isinstance(r.get(feld), (int, float))]
        if not werte:
            return {"n": 0}
        return {"n": len(werte), "min": min(werte), "median": statistics.median(werte), "max": max(werte)}

    agg = {
        "zeilen": len(faelle),
        "leer_geblieben": len(leer),
        "jetzt_zellen": len(voll),
        "je_split_leer": dict(Counter(f["split"] for f in leer)),
        "je_split_voll": dict(Counter(f["split"] for f in voll)),
        "finish_reason": dict(Counter(f["finish_reason"] for f in faelle)),
        "reasoning_chars_leer": stat(leer, "reasoning_chars"),
        "reasoning_chars_voll": stat(voll, "reasoning_chars"),
        "reasoning_tokens_leer": stat(leer, "reasoning_tokens"),
        "zellen_neu_median_voll": statistics.median([f["zellen_neu"] for f in voll]) if voll else None,
        "goldzellen_leer": dict(Counter(f["goldzellen"] for f in leer)),
        "fehlerklasse": dict(Counter(str(f["fehlerklasse"]) for f in faelle)),
    }
    (OUT / "v22j_auswertung.json").write_text(
        json.dumps({"aggregat": agg, "faelle": faelle}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(agg, ensure_ascii=False, indent=2))
    for f in faelle:
        print(f"{f['record_id']:13} {f['split'][:4]} {str(f['finish_reason']):10} zellen={f['zellen_neu']:>2} "
              f"gold={f['goldzellen']:>2} rchars={f['reasoning_chars']} rtok={f['reasoning_tokens']} "
              f"ctok={f['completion_tokens']} {f['fehlerklasse']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
