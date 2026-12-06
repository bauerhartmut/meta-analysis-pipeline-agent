"""Schritt 51: Phase-2-Diagnose — sind die leeren HTTP-200 verschwunden?

Liest den Lauf 190 nach dem Diagnoselauf (`--leer-retry-effort low --effort-ab 1`,
`--workers 1`) und beantwortet drei Fragen:

1. **Reliability:** wie viele der 20 Ausfall-Paare (16 Records) haben jetzt eine
   Antwort mit Inhalt, wie viele sind unlesbar (`parse_cells` liefert kein JSON
   mit Zellenliste)?
2. **Aufwand:** Laufzeit, `completion_tokens`, `reasoning_tokens` je Aufruf aus
   `aufrufe.jsonl` — der Vergleich zum bisherigen Bild (0,11-0,16 s, leer).
3. **Wirkung:** F1 je Arm auf dem festen 79er-Kern (unveraendert) und auf allen
   Records mit Antwort (Kern plus die neu beantworteten). Die Differenz zeigt,
   ob die neuen Antworten die Messung heben oder nur die Basis vergroessern.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_190"
ARME = ("v7", "v8")


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def json_kaputt(fehler: str) -> bool:
    """Wie in Schritt 11: kein JSON, kein Objekt oder Parserfehler."""
    return fehler in ("kein_json", "kein_objet") or (fehler or "").startswith("json_fehler")


def lade_zeilen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def lade_records() -> list[dict]:
    return lade_zeilen(ROOT / "experiments" / "v8" / "records_95.jsonl")


def text_von(rec: dict, cache: dict[str, str]) -> str:
    pfad = REPO / ((rec.get("document") or {}).get("path") or "")
    if str(pfad) not in cache:
        cache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
    return cache[str(pfad)]


def main() -> int:
    A = lade_auswertung()
    records = lade_records()
    rec_map = {r["record_id"]: r for r in records}
    antworten = lade_zeilen(LAUF / "antworten.jsonl")
    aufrufe = lade_zeilen(LAUF / "aufrufe.jsonl")

    letzte: dict[str, dict] = {}
    ausfall: set[str] = set()
    for z in antworten:
        kennung = f"{z.get('record_id')}|{z.get('arm')}"
        if not str(z.get("content") or "").strip():
            ausfall.add(kennung)
        letzte[kennung] = z
    kern = json.loads((AUS / "paarweise_kern.json").read_text(encoding="utf-8"))["ids"]

    diagnose = []
    for kennung in sorted(ausfall):
        rid, arm = kennung.split("|")
        zeile = letzte.get(kennung) or {}
        inhalt = str(zeile.get("content") or "")
        zellen, fehler = A.parse_cells(inhalt)
        unlesbar = bool(inhalt.strip()) and json_kaputt(fehler)
        diagnose.append({
            "kennung": kennung,
            "inhalt": bool(inhalt.strip()),
            "zeichen": len(inhalt.strip()),
            "unlesbar": unlesbar,
            "ohne_zellen": bool(inhalt.strip()) and not unlesbar and not zellen,
            "zellen": len(zellen),
            "finish_reason": zeile.get("finish_reason"),
            "elapsed_s": zeile.get("elapsed_s"),
            "reasoning_effort": zeile.get("reasoning_effort"),
            "versuche": zeile.get("versuche"),
        })

    neu = [z for z in aufrufe if str(z.get("reasoning_effort") or "") == "low"]
    zeiten = [z["elapsed_s"] for z in neu if isinstance(z.get("elapsed_s"), (int, float))]
    token = [z["completion_tokens"] for z in neu if isinstance(z.get("completion_tokens"), (int, float))]
    reason = [z["reasoning_tokens"] for z in neu if isinstance(z.get("reasoning_tokens"), (int, float))]

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    paare: dict[str, dict[str, dict]] = defaultdict(dict)
    for z in antworten:
        if str(z.get("content") or "").strip():
            paare[str(z["record_id"])][str(z["arm"])] = z
    textcache: dict[str, str] = {}

    def messe(ids: list[str]) -> dict[str, dict]:
        out = {}
        for arm in ARME:
            je = {}
            for rid in ids:
                zeile = paare.get(rid, {}).get(arm)
                if zeile is None:
                    continue
                rec = rec_map[rid]
                je[rid] = A.analysiere(rec, zeile, text_von(rec, textcache),
                                       gold_je_studie[rec["provenance"]["study_id"]])
            s = A.summiere(je)
            out[arm] = {k: s[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}
            out[arm]["records"] = len(je)
        return out

    kern_ids = [rid for rid in kern if all(a in paare.get(rid, {}) for a in ARME)]
    alle_ids = [rid for rid in rec_map if all(a in paare.get(rid, {}) for a in ARME)]
    bericht = {
        "ausfall_paare": len(ausfall),
        "records_betroffen": len({k.split("|")[0] for k in ausfall}),
        "beantwortet": sum(1 for d in diagnose if d["inhalt"] and not d["unlesbar"]),
        "mit_zellen": sum(1 for d in diagnose if d["inhalt"] and not d["unlesbar"] and d["zellen"]),
        "ohne_zellen": sum(1 for d in diagnose if d["ohne_zellen"]),
        "leer_geblieben": sum(1 for d in diagnose if not d["inhalt"]),
        "unlesbar": sum(1 for d in diagnose if d["unlesbar"]),
        "aufrufe_mit_low": len(neu),
        "elapsed_median_s": round(statistics.median(zeiten), 2) if zeiten else None,
        "elapsed_max_s": max(zeiten) if zeiten else None,
        "completion_tokens_median": statistics.median(token) if token else None,
        "reasoning_tokens_median": statistics.median(reason) if reason else None,
        "kern": {"records": len(kern_ids), "arme": messe(kern_ids)},
        "alle": {"records": len(alle_ids), "arme": messe(alle_ids)},
        "details": diagnose,
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "phase2_diagnose.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Phase 2 — Diagnose der leeren HTTP-200-Antworten",
        "",
        "Lauf 190, zweiter Durchgang der 20 Ausfall-Paare mit `--leer-versuche 1`,",
        "`--leer-retry-effort low --effort-ab 1`, `--workers 1`. Kein Retry je Paar.",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Ausfall-Paare (Records) | {bericht['ausfall_paare']} ({bericht['records_betroffen']}) |",
        f"| jetzt mit Inhalt | **{bericht['beantwortet']}** |",
        f"| davon mit Extraktionszellen | {bericht['mit_zellen']} |",
        f"| Inhalt, aber `cells: []` | {bericht['ohne_zellen']} |",
        f"| leer geblieben | {bericht['leer_geblieben']} |",
        f"| Inhalt, aber unlesbares JSON | {bericht['unlesbar']} |",
        f"| Aufrufe mit `reasoning_effort=low` | {bericht['aufrufe_mit_low']} |",
        f"| Laufzeit je Aufruf (Median / Max) | {bericht['elapsed_median_s']} s / {bericht['elapsed_max_s']} s |",
        f"| `completion_tokens` Median | {bericht['completion_tokens_median']} |",
        f"| `reasoning_tokens` Median | {bericht['reasoning_tokens_median']} |",
        "",
        "## Wirkung auf die Messung",
        "",
        "| Basis | Arm | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for basis in ("kern", "alle"):
        for arm in ARME:
            w = bericht[basis]["arme"][arm]
            md.append(f"| {basis} | {arm} | {w['records']} | {w['tp']} | {w['fp']} | {w['fn']} | "
                      f"{w['precision']:.4f} | {w['recall']:.4f} | {w['f1']:.4f} |")
    md += ["", "## Je Paar", "",
           "| Kennung | Inhalt | Zeichen | Zellen | finish_reason | Laufzeit | Aufwand |",
           "| --- | --- | ---: | ---: | --- | ---: | --- |"]
    for d in diagnose:
        md.append(f"| `{d['kennung']}` | {'ja' if d['inhalt'] else 'nein'} | {d['zeichen']} | "
                  f"{d['zellen']} | {d['finish_reason'] or '-'} | {d['elapsed_s']} s | "
                  f"{d['reasoning_effort'] or '-'} |")
    md += ["", "## Grenzen", "",
           "- Eine Antwort mit gültigem JSON und leerer Zellenliste ist **kein** leeres",
           "  HTTP-200, liefert aber auch keine Zellen; sie zaehlt oben getrennt.",
           "- Der Durchgang lief mit gesenktem Reasoning-Aufwand. Die Antworten sind",
           "  damit **nicht** direkt mit dem v7/v8-Armvergleich vergleichbar; der",
           "  79er-Kern bleibt die Vergleichsbasis.",
           "- Ein Aufruf je Paar, kein Retry: „leer geblieben\" heisst hier nicht, dass",
           "  eine Wiederholung nichts gebracht haette.",
           ""]
    (AUS / "phase2_diagnose.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{bericht['beantwortet']}/{bericht['ausfall_paare']} Paare jetzt beantwortet "
          f"({bericht['mit_zellen']} mit Zellen, {bericht['ohne_zellen']} mit leerer Zellenliste), "
          f"{bericht['leer_geblieben']} leer, {bericht['unlesbar']} unlesbar; "
          f"Median {bericht['elapsed_median_s']} s")
    for basis in ("kern", "alle"):
        for arm in ARME:
            w = bericht[basis]["arme"][arm]
            print(f"  {basis} {arm}: {w['records']} Records, F1 {w['f1']:.4f} "
                  f"(TP {w['tp']}, FP {w['fp']}, FN {w['fn']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
