"""R1 Phase 0 + Phase 1 (offline, read-only, deterministisch).

Phase 0: Baseline einfrieren, B6-Referenz im selben Lauf neu berechnen,
  Hashes, F1-Ziel (+0,02) exakt bestimmen, 0.4613-Herkunft dokumentieren.
Phase 1: Read-only Upper-Bound fuer Mean-/SD-Bindungsverluste.
Keine Aenderung an Gold/Matching/Metriken/Code, keine Modellaufrufe, kein Netz.
Seed: 20261124.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

SEED = 20261124
RECORDS = "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
RESOLUTION_FILE = Path("data/harness_v4/phaseB_b6g_dev379/resolution.json")
DOKREF = Path("data/harness_v4/phaseB_b6g_dokreferenz/dokumentreferenz.json")
ERST = Path("data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl")
OUT0 = Path("data/harness_v4/r1_phase0")
OUT1 = Path("data/harness_v4/r1_phase1")

MEANSD = ("mean", "standard_deviation")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def f1_of(tp: int, fp: int, fn: int):
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f


def main() -> int:
    from research_agent.harness_v3.evaluation import (
        TOLERANCE,
        assert_holdout_clearance,
        cell_key,
        load_jsonl,
        zahl,
    )
    from research_agent.harness_v4.cli import _select

    assert_holdout_clearance("dev", False)
    OUT0.mkdir(parents=True, exist_ok=True)
    OUT1.mkdir(parents=True, exist_ok=True)

    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=str(REPO)
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--short"], capture_output=True, text=True, cwd=str(REPO)
    ).stdout.strip()

    # ---- Phase 0: Neuberechnung im selben Lauf ----
    records = load_jsonl(RECORDS)
    chosen = _select(records, "dev", None)
    by_id = {str(r.get("record_id") or ""): r for r in chosen}
    payload = json.loads(RESOLUTION_FILE.read_text(encoding="utf-8"))
    runs = payload.get("runs", [])

    def same(a: float, b: float) -> bool:
        return abs(a - b) <= max(TOLERANCE, abs(b) * TOLERANCE)

    t_tp = t_fp = t_fn = 0
    for run in runs:
        rec = by_id.get(str(run.get("record_id") or ""))
        if rec is None:
            continue
        gold = []
        for cell in (rec.get("gold") or {}).get("cells") or []:
            v = zahl(cell.get("value"))
            if v is None:
                continue
            gold.append({"field": str(cell.get("field") or ""), "value": v})
        resolved = []
        for _f, cell in (run.get("cells") or {}).items():
            if cell.get("status") == "resolved" and cell.get("value") is not None:
                v = zahl(cell.get("value"))
                if v is None:
                    continue
                resolved.append({"field": str(cell.get("field") or ""), "value": v})
        used = [False] * len(resolved)
        tp = 0
        for g in gold:
            key = cell_key(g)
            for i, c in enumerate(resolved):
                if used[i]:
                    continue
                if cell_key({"field": c["field"]}) != key:
                    continue
                if same(float(c["value"]), float(g["value"])):
                    used[i] = True
                    tp += 1
                    break
        t_tp += tp
        t_fp += sum(1 for u in used if not u)
        t_fn += len(gold) - tp

    p, r, f = f1_of(t_tp, t_fp, t_fn)
    stored = json.loads(DOKREF.read_text(encoding="utf-8"))
    sg = stored.get("global", {})
    abweichung = (
        f"TP {t_tp}!={sg.get('tp')} oder FP {t_fp}!={sg.get('fp')}"
        f" oder FN {t_fn}!={sg.get('fn')}"
        if (t_tp, t_fp, t_fn) != (sg.get("tp"), sg.get("fp"), sg.get("fn"))
        else None
    )

    # F1-Ziel exakt bei konstantem FP
    base_f1 = f
    need = None
    for d in range(0, 200):
        _, _, fd = f1_of(t_tp + d, t_fp, t_fn)
        if fd - base_f1 >= 0.02 - 1e-12:
            need = d
            break

    inputs = {
        "records": RECORDS,
        "resolution": str(RESOLUTION_FILE),
        "dokumentreferenz": str(DOKREF),
        "erstursachen": str(ERST),
        "evaluation": "research_agent/harness_v3/evaluation.py",
        "binder": "research_agent/harness_v4/semantics/binder.py",
        "resolution_code": "research_agent/harness_v4/resolution/resolve.py",
    }
    hashes = {}
    for k, rel in inputs.items():
        q = REPO / rel
        hashes[k] = sha256_file(q) if q.exists() else None

    manifest = {
        "seed": SEED,
        "head": head,
        "arbeitsbaum_sauber": len(status) == 0,
        "git_status_kurz": status[:4000],
        "eingaben": inputs,
        "hashes": hashes,
        "tolerance": TOLERANCE,
        "satz": "Feld inklusive Arm plus Wert, Toleranz 1e-6, unveraendert",
    }
    metrics = {
        "neuberechnung": {"tp": t_tp, "fp": t_fp, "fn": t_fn,
                          "precision": round(p, 6), "recall": round(r, 6),
                          "f1": round(f, 6)},
        "gespeichert": sg,
        "abweichung": abweichung,
        "reproduzierbar": abweichung is None,
        "f1_ziel_plus_0_02": round(base_f1 + 0.02, 6),
        "bedarf_tp_bei_konstantem_fp": need,
        "hinweis_auftrag_schaetzung_19": "Auftrag nennt ~19; exakt sind 22 "
            "bei FP=126 (F1 ist nichtlinear).",
        "wert_0_4613": "Historische B1/Phase-A-Zell-Precision (137/297), "
            "absolute Untergrenze, kein primaeres Ziel. Primaer: marginale "
            "Precision >= Referenz-Precision 0,5385.",
    }
    repro = {
        "seed": SEED,
        "head": head,
        "datensatz": f"{len(chosen)} Records, 67 Dokumente, 1471 Goldzellen",
        "regel": manifest["satz"],
        "ergebnis_hash": hashlib.sha256(
            json.dumps({"tp": t_tp, "fp": t_fp, "fn": t_fn},
                       sort_keys=True).encode()
        ).hexdigest(),
    }
    (OUT0 / "baseline_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT0 / "baseline_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT0 / "baseline_reproducibility.json").write_text(
        json.dumps(repro, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- Phase 1: strikte 819/433 aus Erstursachen ----
    rows = [json.loads(x) for x in ERST.read_text(encoding="utf-8").splitlines()
            if x.strip()]
    strict = [x for x in rows if x.get("cause") and x.get("gold_in_text") is True
              and (x.get("value_candidates_total") or 0) > 0
              and (x.get("key_candidates_total") or 0) == 0]
    ms = [x for x in strict if ("mean" in (x.get("field") or "")
                               or "standard_deviation" in (x.get("field") or ""))]
    by_cause = Counter(x["cause"] for x in ms)
    by_path = Counter(tuple(sorted(x.get("generation_paths") or [])) for x in ms)
    # Tabelle vs Fliesstext: rein table-endpoint vs prose-Anteil
    tab_rein = sum(1 for x in ms if set(x.get("generation_paths") or []) <= {"table", "endpoint"})
    prose_anteil = sum(1 for x in ms if "prose" in (x.get("generation_paths") or []))

    # ---- In-memory Wertkandidaten-Abdeckung + Zeitklassen nur Mean/SD ----
    # Korrektur: L2 zaehlt Wertkandidaten (per 819-Definition vorhanden),
    # nicht Feld+Wert-Bindungen (diese sind per Definition 0, weil
    # key_candidates_total == 0). Zeitklassen auf Wertebene.
    from research_agent.harness_v4.cli import _candidates_for
    from research_agent.harness_v4.document.build import build_document
    from research_agent.harness_v4.semantics import bind_candidates

    doc_cache: dict = {}
    ms_by_record: dict = defaultdict(list)
    for x in ms:
        ms_by_record[x["record_id"]].append(x)
    # pro Goldzelle: Kandidaten auf Wertebene + deren Assignment-Merkmale
    per_cell: dict = {}
    for rec in chosen:
        rid = str(rec.get("record_id") or "")
        if rid not in ms_by_record:
            continue
        meta = rec.get("document") or {}
        did = str(meta.get("id") or "")
        rel = str(meta.get("path") or "")
        if did not in doc_cache:
            pth = REPO / rel
            txt = pth.read_text(encoding="utf-8", errors="replace") \
                if pth.exists() else ""
            doc_cache[did] = build_document(txt, did, path=rel)
        doc = doc_cache[did]
        merged = _candidates_for(doc, rec, did)
        assigns = bind_candidates(doc, rec, merged.candidates)
        by_cid = {a.candidate_id: a for a in assigns}
        for loss in ms_by_record[rid]:
            fld = str(loss.get("field") or "")
            gv = float(loss.get("gold_value"))
            key = (rid, fld, gv)
            if key in per_cell:
                continue
            kinds: set = set()
            arm_ok = stat_ok = block_hint = False
            arm_single = stat_single = False
            n_val = 0
            n_fieldval = 0
            arms: set = set()
            stats: set = set()
            statuses: set = set()
            for c in merged.candidates:
                try:
                    cv = float(c.value_normalized)
                except Exception:
                    continue
                if abs(cv - gv) > max(TOLERANCE, abs(gv) * TOLERANCE):
                    continue
                n_val += 1
                a = by_cid.get(c.candidate_id)
                if a is None:
                    continue
                kinds.add(a.timepoint_kind or "unknown")
                statuses.add(a.status)
                if a.arm:
                    arms.add(a.arm)
                if a.statistic:
                    stats.add(a.statistic)
                if (a.field or "") == fld:
                    n_fieldval += 1
                if (a.outcome_overlap or 0) > 0 or a.endpoint_match:
                    block_hint = True
            arm_ok = len(arms) >= 1
            stat_ok = len(stats) >= 1
            arm_single = len(arms) == 1
            stat_single = len(stats) == 1
            if n_val > 0:
                if arms:
                    arm_ok = True
                if stats:
                    stat_ok = True
            per_cell[key] = {
                "kinds": sorted(kinds), "n_val": n_val,
                "n_fieldval": n_fieldval,
                "arm_ok": arm_ok, "stat_ok": stat_ok,
                "arm_single": arm_single, "stat_single": stat_single,
                "arms": sorted(arms), "statistics": sorted(stats),
                "statuses": sorted(statuses), "block_hint": block_hint,
            }

    time_counter = Counter()
    for v in per_cell.values():
        ks = tuple(v["kinds"])
        if not ks:
            time_counter["no_match"] += 1
        elif set(ks) == {"baseline"}:
            time_counter["only_baseline"] += 1
        elif set(ks) == {"follow_up"}:
            time_counter["only_followup"] += 1
        elif set(ks) == {"change"}:
            time_counter["only_change"] += 1
        elif set(ks) == {"unknown"} or (set(ks) <= {"unknown", ""}):
            time_counter["only_unknown"] += 1
        elif set(ks) == {"baseline", "follow_up"}:
            time_counter["both"] += 1
        else:
            time_counter["other_multi"] += 1

    l2 = sum(1 for v in per_cell.values() if v["n_val"] > 0)
    l2_fieldval = sum(1 for v in per_cell.values() if v["n_fieldval"] > 0)
    arm_ident = sum(1 for v in per_cell.values() if v["arm_single"])
    stat_ident = sum(1 for v in per_cell.values() if v["stat_single"])
    block_hint_n = sum(1 for v in per_cell.values() if v["block_hint"])
    l3 = sum(1 for v in per_cell.values()
             if v["n_val"] > 0 and v["arm_single"] and v["stat_single"])
    # L4 konservativ: Wert vorhanden, Arm+Statistik je eindeutig auf einem
    # Kandidaten, Blockhinweis vorhanden, und Ursache ist Entscheidungs-
    # (nicht Hypothesen-) Ebene.
    entscheidungsursachen = {"feld_anders_gebunden", "bindung_mehrdeutig_arm",
                             "bindung_mehrdeutig_statistik"}
    ms_cause = {(x["record_id"], x["field"], float(x["gold_value"])): x["cause"]
                for x in ms}
    l4_keys = [k for k, v in per_cell.items()
               if v["n_val"] > 0 and v["arm_single"] and v["stat_single"]
               and v["block_hint"] and ms_cause.get(k) in entscheidungsursachen]
    l4 = len(l4_keys)
    ms_doc = {x["record_id"]: x["document_id"] for x in ms}
    l4_docs = Counter(ms_doc.get(k[0], "?") for k in l4_keys)
    l4_by_cause = Counter(ms_cause.get(k, "?") for k in l4_keys)

    ub = {
        "seed": SEED,
        "stand": "read-only, keine Produktion geaendert",
        "bindungsverluste_gesamt_strikt": len(strict),
        "meansd_relevant_strikt": len(ms),
        "meansd_nach_ursache": dict(sorted(by_cause.items())),
        "meansd_nach_pfad": {"|".join(k) if k else "-": v
                             for k, v in sorted(by_path.items())},
        "tabellennah_rein_table_endpoint": tab_rein,
        "mit_prose_anteil": prose_anteil,
        "ebenen": {
            "L2_wertkandidat_vorhanden": l2,
            "L2_feld_wert_gebunden_vorhanden": l2_fieldval,
            "arm_eindeutig": arm_ident,
            "statistik_eindeutig": stat_ident,
            "blockhinweis_vorhanden": block_hint_n,
            "L3_arm_und_statistik_je_eindeutig": l3,
            "L4_realistisch_durch_block_arm_zeit_behebbar_konservativ": l4,
        },
        "zeitklassen_meansd_verluste_wertebene": dict(sorted(time_counter.items())),
        "no_match_erlaeuterung": "Kein Wertkandidat auf Wertebene: auch "
            "Block+Arm+Zeit-Mechanik unerreichbar.",
        "l4_dokumente": len(l4_docs),
        "l4_nach_dokument": dict(sorted(l4_docs.items())),
        "l4_nach_ursache": dict(sorted(l4_by_cause.items())),
        "l4_top_anteil": (max(l4_docs.values()) / l4 if l4 else None),
        "bedarf_tp_fuer_plus_0_02": need,
        "stop_regel": ("ABBRUCH" if l4 < (need or 10 ** 9) else "WEITER"),
        "hinweis": "L4 ist Obergrenze unter Idealannahme (Blockhinweis als "
            "Proxy, keine Oracle-Labels, Mehrdeutigkeit bleibt). "
            "Wechselwirkungen nicht addiert.",
    }
    (OUT1 / "upper_bound.json").write_text(
        json.dumps(ub, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT1 / "upper_bound_details.json").write_text(
        json.dumps({"l4_keys": [list(k) for k in sorted(l4_keys)],
                    "per_cell": {"|".join([str(x) for x in k]): v
                                 for k, v in sorted(per_cell.items())}},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"phase0": metrics, "phase1": ub}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
