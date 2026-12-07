"""Schritt 40: v7 gegen v8 auswerten (setzt den Lauf aus Schritt 41 voraus).

Liest den Lauf aus Schritt 41 und vergleicht die Arme (Kontrolle gegen Variante).
Berechnet TP/FP/FN, Precision, Recall, F1 gesamt und je Feld, dazu

1. die Label-Verifikation: ist `source.row_label` woertlicher Teilstring des
   Quelldokuments? Leere Labels zaehlen getrennt, nicht als Treffer;
2. eine Fehleruebergangsmatrix je Goldzelle (richtig / Fehlerklasse in jedem Arm);
3. die Vorzeichen- und Zeilenfehler getrennt, weil das die beiden hypothesen-
   nahen Fehlerarten sind;
4. die statistische Unsicherheit des F1-Unterschieds (Record-Bootstrap und
   exakter McNemar-Test auf Zellebene).

Die Fehlerklasse einer Goldzelle sagt, **was an ihrer Stelle steht** (die
naechste Vorhersage im selben Feld), nicht ob die Zahl irgendwo im Rohtext
fehlt. Auf dem kanonischen Snapshot reproduziert die Klassifikation die
publizierte Diagnose exakt: TP 341, FP 85 (`wert_im_text` 57,
`vorzeichen_abweichend` 17, `falsche_zeile` 11), FN 469.

Keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))

from run_extended_extraction import parse_cells  # noqa: E402

TOL = 1e-6
# Typografisches Minus (U+2212, U+2013) zaehlt als Vorzeichen. Vorher fehlte es
# im Muster: `\u22120.063` wurde als `0.063` gelesen, der signierte Wert galt als
# "nicht im Text", und 15 korrekte Zellen landeten in `vorzeichen_abweichend`.
# Befund und Messung: audits/goldluecken_20261205/ab_57_fehlersektion.md.
ZAHL = re.compile(r"[-\u2212\u2013]?\d[\d.,\u00a0]*\d|[-\u2212\u2013]?\d")
BOOTSTRAP_N = 10000
BOOTSTRAP_SEED = 42

FEHLERKLASSEN = [
    "kein_aufruf",
    "keine_zellen",
    "nicht_extrahiert",
    "nicht_zelle",
    "rundung_oder_format",
    "arm_vertauscht",
    "feld_vertauscht",
    "falsche_zeile",
    "wert_im_text",
    "vorzeichen_abweichend",
    "wert_nicht_im_text",
]


def read_jsonl(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def normiere(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def _normalisiere(roh: str) -> float | None:
    s = roh.replace("\u00a0", "").replace(" ", "").replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahlen(text: str) -> list[float]:
    return [w for w in (_normalisiere(m) for m in ZAHL.findall(text or "")) if w is not None]


def trifft(wert: float, kandidaten: list[float], tol: float = 1e-9) -> bool:
    return any(abs(k - wert) <= tol for k in kandidaten)


def gold_zellen(rec: dict) -> list[dict]:
    return [
        {
            "field": c["field"],
            "arm": c.get("arm") or ("intervention" if c["field"].startswith("intervention") else "comparator"),
            "value": float(c["value"]),
        }
        for c in rec["gold"]["cells"]
    ]


def zellen_der_zeile(zeile: dict | None) -> list[dict]:
    """Zellen einer Zeile. Laufzeilen aus Schritt 41 tragen nur `content`; dort
    wird mit demselben Parser gelesen wie im kanonischen Lauf (Schritt 11)."""
    if zeile is None:
        return []
    if isinstance(zeile.get("predicted"), dict):
        return list(zeile["predicted"].get("cells") or [])
    zellen, _fehler = parse_cells(zeile.get("content") or "")
    return zellen


def pred_zellen(zeile: dict | None) -> list[dict]:
    return [
        {"field": c["field"], "arm": c.get("arm") or "", "value": float(c["value"])}
        for c in zellen_der_zeile(zeile)
        if c.get("field") and c.get("value") is not None
    ]


def fp_klasse(p: dict, gold: list[dict], gold_je_studie: list[tuple[str, str, float]], text_zahlen: list[float]) -> str:
    v = p["value"]
    nah = [
        g for g in gold
        if g["field"] == p["field"] and g["arm"] == p["arm"]
        and 0 < abs(g["value"] - v) <= max(1e-9, 0.01 * abs(v))
    ]
    if nah:
        return "rundung_oder_format"
    if any(g["field"] == p["field"] and g["arm"] != p["arm"] and abs(g["value"] - v) <= TOL for g in gold):
        return "arm_vertauscht"
    if any(g["field"] != p["field"] and g["arm"] == p["arm"] and abs(g["value"] - v) <= TOL for g in gold):
        return "feld_vertauscht"
    if any(f == p["field"] and abs(gv - v) <= TOL for (f, _a, gv) in gold_je_studie):
        return "falsche_zeile"
    if trifft(v, text_zahlen):
        return "wert_im_text"
    if trifft(abs(v), text_zahlen):
        return "vorzeichen_abweichend"
    return "wert_nicht_im_text"


def analysiere(rec: dict, zeile: dict | None, text: str, gold_je_studie: list[tuple[str, str, float]]) -> dict:
    """Ein Record in einem Arm: Treffer, FP, FN und Fehlerklasse je Goldzelle."""
    gold = gold_zellen(rec)
    pred = pred_zellen(zeile)
    text_zahlen = zahlen(text) if text else []

    used: set[int] = set()
    gold_klasse: list[str] = []
    for g in gold:
        kand = [(abs(pred[i]["value"] - g["value"]), i) for i in range(len(pred))
                if i not in used and pred[i]["field"] == g["field"]]
        if kand:
            d, i = min(kand)
            if d <= TOL:
                used.add(i)
                gold_klasse.append("richtig")
                continue
        gold_klasse.append("offen")

    fp_liste = []
    for i, p in enumerate(pred):
        if i in used:
            continue
        fp_liste.append({"field": p["field"], "arm": p["arm"], "value": p["value"],
                         "klasse": fp_klasse(p, gold, gold_je_studie, text_zahlen)})

    # Offene Goldzellen der passenden FP zuordnen (gleiches Feld, naechster Wert),
    # damit die Uebergangsmatrix Zelle gegen Zelle vergleicht.
    rest = list(fp_liste)
    for idx, g in enumerate(gold):
        if gold_klasse[idx] != "offen":
            continue
        if zeile is None:
            gold_klasse[idx] = "kein_aufruf"
            continue
        if not pred:
            gold_klasse[idx] = "keine_zellen"
            continue
        kand = [(abs(p["value"] - g["value"]), j) for j, p in enumerate(rest) if p["field"] == g["field"]]
        if kand:
            _, j = min(kand)
            gold_klasse[idx] = rest.pop(j)["klasse"]
            continue
        kand = [(abs(p["value"] - g["value"]), j) for j, p in enumerate(rest) if abs(p["value"] - g["value"]) <= TOL]
        if kand:
            _, j = min(kand)
            gold_klasse[idx] = "feld_vertauscht"
            rest.pop(j)
            continue
        if trifft(g["value"], text_zahlen):
            gold_klasse[idx] = "nicht_zelle"
        elif trifft(abs(g["value"]), text_zahlen):
            gold_klasse[idx] = "nicht_zelle"
        else:
            gold_klasse[idx] = "nicht_extrahiert"

    return {
        "tp": sum(1 for k in gold_klasse if k == "richtig"),
        "fp": len(fp_liste),
        "fn": sum(1 for k in gold_klasse if k != "richtig"),
        "gold_klasse": gold_klasse,
        "fp_liste": fp_liste,
        "gold": gold,
    }


def summiere(je_record: dict[str, dict], per_record_felder: bool = False) -> dict:
    tp = sum(r["tp"] for r in je_record.values())
    fp = sum(r["fp"] for r in je_record.values())
    fn = sum(r["fn"] for r in je_record.values())
    per_field: dict[str, dict[str, int]] = defaultdict(lambda: {"gold": 0, "pred": 0, "tp": 0})
    for res in je_record.values():
        for g, k in zip(res["gold"], res["gold_klasse"]):
            per_field[g["field"]]["gold"] += 1
            if k == "richtig":
                per_field[g["field"]]["tp"] += 1
        for p in res["fp_liste"]:
            per_field[p["field"]]["pred"] += 1
    for f, v in per_field.items():
        v["pred"] += v["tp"]
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec_ = tp / (tp + fn) if tp + fn else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(prec, 4), "recall": round(rec_, 4),
        "f1": round(2 * prec * rec_ / (prec + rec_) if prec + rec_ else 0.0, 4),
        "per_field": {
            f: {
                "gold": v["gold"], "pred": v["pred"], "tp": v["tp"],
                "precision": round(v["tp"] / v["pred"], 4) if v["pred"] else 0.0,
                "recall": round(v["tp"] / v["gold"], 4) if v["gold"] else 0.0,
            }
            for f, v in sorted(per_field.items())
        },
    }


def bootstrap_delta(je_a: dict[str, dict], je_b: dict[str, dict], ids: list[str]) -> dict:
    """Record-Bootstrap: F1-Differenz neu gezogen, Perzentil-Intervall."""
    rnd = random.Random(BOOTSTRAP_SEED)
    deltas = []
    for _ in range(BOOTSTRAP_N):
        zug = [ids[rnd.randrange(len(ids))] for _ in ids]
        f1s = []
        for quelle in (je_a, je_b):
            tp = sum(quelle[r]["tp"] for r in zug)
            fp = sum(quelle[r]["fp"] for r in zug)
            fn = sum(quelle[r]["fn"] for r in zug)
            p = tp / (tp + fp) if tp + fp else 0.0
            rr = tp / (tp + fn) if tp + fn else 0.0
            f1s.append(2 * p * rr / (p + rr) if p + rr else 0.0)
        deltas.append(f1s[1] - f1s[0])
    deltas.sort()
    n = len(deltas)
    unten, oben = deltas[int(0.025 * n)], deltas[min(n - 1, int(0.975 * n))]
    return {
        "n_resamples": BOOTSTRAP_N,
        "seed": BOOTSTRAP_SEED,
        "records": len(ids),
        "delta_mittel": round(sum(deltas) / n, 4),
        "ci95": [round(unten, 4), round(oben, 4)],
        "anteil_positiv": round(sum(1 for d in deltas if d > 0) / n, 4),
        "anteil_null_enthalten": unten <= 0.0 <= oben,
    }


def mcnemar(paare: list[tuple[bool, bool]]) -> dict:
    """Exakter McNemar-Test auf Zellebene (b = nur Variante richtig, c = nur Basis)."""
    b = sum(1 for a_richtig, b_richtig in paare if not a_richtig and b_richtig)
    c = sum(1 for a_richtig, b_richtig in paare if a_richtig and not b_richtig)
    n = b + c
    if n == 0:
        p = 1.0
    else:
        k = min(b, c)
        p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n))
    return {"nur_variante_richtig": b, "nur_basis_richtig": c, "paare_diskordant": n, "p_exakt": round(p, 6)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--antworten", default=str(ROOT / "experiments" / "v8" / "run_190" / "antworten.jsonl"))
    parser.add_argument("--basis-arm", default="v7")
    parser.add_argument("--variante-arm", default="v8")
    parser.add_argument("--referenz-arm", default="v6",
                        help="dritter Arm aus dem Snapshot (predictions.jsonl), fuer die Fehlerherkunft")
    parser.add_argument("--model", default="glm")
    parser.add_argument("--out-dir", default=str(ROOT / "audits" / "goldluecken_20261205"))
    args = parser.parse_args()

    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    alle = read_jsonl(Path(args.antworten))
    basis = {r["record_id"]: r for r in alle if r.get("arm") == args.basis_arm}
    variante = {r["record_id"]: r for r in alle if r.get("arm") == args.variante_arm}

    if not basis or not variante:
        print(
            f"ABBRUCH: nur {len(basis)} Zeilen {args.basis_arm} und {len(variante)} Zeilen "
            f"{args.variante_arm} in {args.antworten} - Lauf noch nicht fertig?"
        )
        return 2

    ids = sorted(set(basis) & set(variante))
    teil = [r for r in records if r["record_id"] in ids]
    teil.sort(key=lambda r: ids.index(r["record_id"]))

    # Referenzarm aus dem Snapshot (v6): nur fuer die Fehlerherkunft, nicht fuer F1.
    referenz: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model and row["record_id"] in ids:
            referenz[row["record_id"]] = row

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    text_cache: dict[str, str] = {}
    je_record: dict[str, dict[str, dict]] = {args.basis_arm: {}, args.variante_arm: {}, args.referenz_arm: {}}
    labels = Counter()
    label_details = []

    for rec in teil:
        rid = rec["record_id"]
        pfad = REPO / (rec.get("document", {}).get("path") or "")
        if pfad.is_file() and rid not in text_cache:
            text_cache[rid] = pfad.read_text(encoding="utf-8", errors="ignore")
        text = text_cache.get(rid, "")
        gj = gold_je_studie[rec["provenance"]["study_id"]]

        je_record[args.basis_arm][rid] = analysiere(rec, basis.get(rid), text, gj)
        je_record[args.variante_arm][rid] = analysiere(rec, variante.get(rid), text, gj)
        if referenz:
            je_record[args.referenz_arm][rid] = analysiere(rec, referenz.get(rid), text, gj)

        roh = variante[rid].get("content") or ""
        try:
            quelle = (json.loads(roh) or {}).get("source") or {}
        except json.JSONDecodeError:
            quelle = {}
        label = (quelle.get("row_label") or "").strip()
        if not label:
            status = "leer"
        elif normiere(label) and normiere(label) in normiere(text):
            status = "woertlich"
        else:
            status = "nicht_belegt"
        labels[status] += 1
        label_details.append({"record_id": rid, "row_label": label, "status": status})

    ergebnis_basis = summiere(je_record[args.basis_arm])
    ergebnis_var = summiere(je_record[args.variante_arm])
    ergebnis_ref = {k: v for k, v in summiere(je_record[args.referenz_arm]).items() if k != "per_field"} if referenz else None

    # Fehleruebergangsmatrix je Goldzelle
    matrix: dict[str, Counter] = defaultdict(Counter)
    verlagerung_beispiele = []
    for rec in teil:
        rid = rec["record_id"]
        a = je_record[args.basis_arm][rid]
        b = je_record[args.variante_arm][rid]
        for g, ka, kb in zip(a["gold"], a["gold_klasse"], b["gold_klasse"]):
            matrix[ka][kb] += 1
            if ka != "richtig" and kb != "richtig" and ka != kb and len(verlagerung_beispiele) < 40:
                verlagerung_beispiele.append(
                    {"record_id": rid, "feld": g["field"], "gold": g["value"], "von": ka, "nach": kb}
                )
    uebergaenge = {
        "gewinn": sum(1 for rec in teil for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                                                          je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
                      if ka != "richtig" and kb == "richtig"),
        "regression": sum(1 for rec in teil for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                                                              je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
                          if ka == "richtig" and kb != "richtig"),
        "verlagerung": sum(1 for rec in teil for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                                                               je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
                           if ka != "richtig" and kb != "richtig" and ka != kb),
        "gleich_falsch": sum(1 for rec in teil for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                                                                 je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
                             if ka != "richtig" and ka == kb),
        "stabil_richtig": sum(1 for rec in teil for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                                                                  je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
                              if ka == "richtig" and kb == "richtig"),
    }

    # Signalzellen: Vorzeichen- und Zeilenfehler getrennt, mit Herkunft aus dem Referenzarm
    signalzellen = {"vorzeichen_abweichend": [], "falsche_zeile": []}
    for rec in teil:
        rid = rec["record_id"]
        a = je_record[args.basis_arm][rid]
        b = je_record[args.variante_arm][rid]
        r = je_record[args.referenz_arm].get(rid) if referenz else None
        for i, g in enumerate(a["gold"]):
            ka, kb = a["gold_klasse"][i], b["gold_klasse"][i]
            kr = r["gold_klasse"][i] if r else None
            for name in signalzellen:
                if name in (ka, kb, kr):
                    signalzellen[name].append({
                        "record_id": rid, "feld": g["field"], "gold": g["value"],
                        "referenz": kr, "basis": ka, "variante": kb,
                    })

    # Gewonnene und verlorene Zellen (Menge der vorhergesagten Zellen)
    gewonnen, verloren = [], []
    for rid in ids:
        def zellen(zeile: dict) -> set[tuple[str, float]]:
            return {(c["field"], round(c["value"], 6)) for c in pred_zellen(zeile)}
        a, b = zellen(basis.get(rid, {})), zellen(variante.get(rid, {}))
        for feld, wert in sorted(b - a):
            gewonnen.append({"record_id": rid, "feld": feld, "wert": wert})
        for feld, wert in sorted(a - b):
            verloren.append({"record_id": rid, "feld": feld, "wert": wert})

    # Statistik
    boot = bootstrap_delta(je_record[args.basis_arm], je_record[args.variante_arm], ids)
    paare = [
        (ka == "richtig", kb == "richtig")
        for rec in teil
        for ka, kb in zip(je_record[args.basis_arm][rec["record_id"]]["gold_klasse"],
                          je_record[args.variante_arm][rec["record_id"]]["gold_klasse"])
    ]
    mc = mcnemar(paare)
    mc["zellen_gesamt"] = len(paare)

    je_record_f1 = {}
    for rid in ids:
        a, b = je_record[args.basis_arm][rid], je_record[args.variante_arm][rid]
        def f1(r: dict) -> float:
            p = r["tp"] / (r["tp"] + r["fp"]) if r["tp"] + r["fp"] else 0.0
            rr = r["tp"] / (r["tp"] + r["fn"]) if r["tp"] + r["fn"] else 0.0
            return 2 * p * rr / (p + rr) if p + rr else 0.0
        je_record_f1[rid] = {"basis": round(f1(a), 4), "variante": round(f1(b), 4)}
    better = sum(1 for v in je_record_f1.values() if v["variante"] > v["basis"])
    worse = sum(1 for v in je_record_f1.values() if v["variante"] < v["basis"])
    equal = len(ids) - better - worse

    bericht = {
        "quelle": args.antworten,
        "basis_arm": args.basis_arm,
        "variante_arm": args.variante_arm,
        "snapshot_id": args.snapshot_id,
        "vollstaendig": len(ids) == len(read_jsonl(ROOT / "experiments" / "v8" / "records_95.jsonl")),
        "records_verglichen": len(ids),
        "basis": ergebnis_basis,
        "variante": ergebnis_var,
        "referenz": ergebnis_ref,
        "delta": {
            "tp": ergebnis_var["tp"] - ergebnis_basis["tp"],
            "fp": ergebnis_var["fp"] - ergebnis_basis["fp"],
            "fn": ergebnis_var["fn"] - ergebnis_basis["fn"],
            "precision": round(ergebnis_var["precision"] - ergebnis_basis["precision"], 4),
            "recall": round(ergebnis_var["recall"] - ergebnis_basis["recall"], 4),
            "f1": round(ergebnis_var["f1"] - ergebnis_basis["f1"], 4),
        },
        "labels": dict(labels),
        "label_details": label_details,
        "uebergaenge": {**uebergaenge, "matrix": {k: dict(v) for k, v in sorted(matrix.items())}},
        "verlagerung_beispiele": verlagerung_beispiele,
        "signalzellen": {k: v for k, v in signalzellen.items()},
        "bootstrap": boot,
        "mcnemar": mc,
        "je_record_f1": {"variante_besser": better, "variante_schlechter": worse, "gleich": equal},
        "gewonnene_zellen": gewonnen,
        "verlorene_zellen": verloren,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "v8_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    marke = "" if bericht["vollstaendig"] else f" (UNVOLLSTAENDIG: {len(ids)} von 95 Records)"
    md = [
        f"# {args.variante_arm} gegen {args.basis_arm} — Auswertung{marke}",
        "",
        f"Quelle `{Path(args.antworten).name}`, {len(ids)} Records mit Zeile in beiden Armen, "
        f"{mc['zellen_gesamt']} Goldzellen.",
        "",
        f"| Kennzahl | {args.basis_arm} | {args.variante_arm} | Delta |",
        "| --- | ---: | ---: | ---: |",
        f"| TP | {ergebnis_basis['tp']} | {ergebnis_var['tp']} | {bericht['delta']['tp']:+d} |",
        f"| FP | {ergebnis_basis['fp']} | {ergebnis_var['fp']} | {bericht['delta']['fp']:+d} |",
        f"| FN | {ergebnis_basis['fn']} | {ergebnis_var['fn']} | {bericht['delta']['fn']:+d} |",
        f"| Precision | {ergebnis_basis['precision']:.4f} | {ergebnis_var['precision']:.4f} | {bericht['delta']['precision']:+.4f} |",
        f"| Recall | {ergebnis_basis['recall']:.4f} | {ergebnis_var['recall']:.4f} | {bericht['delta']['recall']:+.4f} |",
        f"| F1 | {ergebnis_basis['f1']:.4f} | {ergebnis_var['f1']:.4f} | {bericht['delta']['f1']:+.4f} |",
        "",
        "## Statistische Unsicherheit",
        "",
        f"- Record-Bootstrap ({boot['n_resamples']} Ziehungen, Seed {boot['seed']}, "
        f"{boot['records']} Records): Delta F1 Mittel {boot['delta_mittel']:+.4f}, "
        f"95 %-Intervall [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}], "
        f"Anteil positiver Ziehungen {boot['anteil_positiv']:.3f}.",
        f"- Null im Intervall enthalten: {'ja' if boot['anteil_null_enthalten'] else 'nein'}.",
        f"- McNemar auf Zellebene: nur {args.variante_arm} richtig {mc['nur_variante_richtig']}, "
        f"nur {args.basis_arm} richtig {mc['nur_basis_richtig']}, exakter p-Wert {mc['p_exakt']:.4f}.",
        f"- Je Record F1: {args.variante_arm} besser {better}, schlechter {worse}, gleich {equal}.",
        "",
        "## Fehleruebergangsmatrix (je Goldzelle)",
        "",
        "| Ergebnis | Zellen |",
        "| --- | ---: |",
        f"| {args.basis_arm} falsch → {args.variante_arm} richtig (Gewinn) | {uebergaenge['gewinn']} |",
        f"| {args.basis_arm} richtig → {args.variante_arm} falsch (Regression) | {uebergaenge['regression']} |",
        f"| beide falsch, andere Fehlerklasse (Verlagerung) | {uebergaenge['verlagerung']} |",
        f"| beide falsch, gleiche Fehlerklasse | {uebergaenge['gleich_falsch']} |",
        f"| beide richtig (Stabilitaet) | {uebergaenge['stabil_richtig']} |",
        "",
        f"| {args.basis_arm} \\ {args.variante_arm} | " + " | ".join(
            f"{k}" for k in ["richtig"] + [f for f in FEHLERKLASSEN if f in matrix or f in
                                           {kk for v in matrix.values() for kk in v}]
        ) + " |",
        "| --- | " + " | ".join("---:" for _ in range(1 + len([f for f in FEHLERKLASSEN if f in matrix or f in
                                                               {kk for v in matrix.values() for kk in v}]))) + " |",
    ]
    spalten = ["richtig"] + [f for f in FEHLERKLASSEN
                             if f in matrix or f in {kk for v in matrix.values() for kk in v}]
    for zeile_name in ["richtig"] + [f for f in FEHLERKLASSEN if f in matrix]:
        md.append(f"| {zeile_name} | " + " | ".join(str(matrix[zeile_name].get(s, 0)) for s in spalten) + " |")

    md += [
        "",
        "## Signalzellen — Vorzeichen und Zeile",
        "",
        f"Referenz ist `{args.referenz_arm}` aus dem Snapshot (`predictions.jsonl`), "
        f"nur fuer die Herkunft der Fehler, nicht fuer F1.",
        "",
    ]
    for name, titel in (("vorzeichen_abweichend", "Vorzeichen abweichend"),
                        ("falsche_zeile", "Falsche Zeile")):
        liste = signalzellen[name]
        zaehl = Counter(("referenz", e["referenz"]) for e in liste)
        md += [
            f"### {titel}",
            "",
            f"Zellen mit dieser Klasse in mindestens einem Arm: {len(liste)}.",
            "",
            "| Record | Feld | Gold | Referenz | " + f"{args.basis_arm} | {args.variante_arm} |",
            "| --- | --- | ---: | --- | --- | --- |",
            *[
                f"| `{e['record_id']}` | `{e['feld']}` | {e['gold']:g} | {e['referenz'] or '-'} "
                f"| {e['basis']} | {e['variante']} |"
                for e in liste[:25]
            ],
            "",
        ]
        del zaehl

    md += [
        "",
        "## Label-Verifikation (Variante)",
        "",
        "| Status | Records |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in sorted(labels.items())],
        "",
        f"Neu vorhergesagte Zellen gegenueber {args.basis_arm} (Mengendifferenz, keine "
        f"Korrektheit): {len(gewonnen)}; entfallen: {len(verloren)}.",
        "",
        "## Je Feld",
        "",
        f"| Feld | Gold | {args.basis_arm} P | {args.variante_arm} P | {args.basis_arm} R | {args.variante_arm} R |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for feld in sorted(set(ergebnis_basis["per_field"]) | set(ergebnis_var["per_field"])):
        a = ergebnis_basis["per_field"].get(feld, {})
        b = ergebnis_var["per_field"].get(feld, {})
        md.append(
            f"| `{feld}` | {b.get('gold', a.get('gold', 0))} | {a.get('precision', 0):.3f} "
            f"| {b.get('precision', 0):.3f} | {a.get('recall', 0):.3f} | {b.get('recall', 0):.3f} |"
        )
    md += [
        "",
        "## Grenzen",
        "",
        "- Label „woertlich“ heisst: der Text steht so im Dokument. Es heisst nicht, dass es",
        "  die richtige Zeile fuer diesen Record ist.",
        "- Die Fehlerklassen sind mechanisch und ueberschneiden sich in der Bedeutung:",
        "  `wert_im_text` sagt nur, dass die Zahl irgendwo im Dokument steht.",
        "- Die Klassen der Matrix sind **zellbezogen**: sie zeigen, welche falsche",
        "  Vorhersage an der Stelle der Goldzelle steht. `fehlerdiagnose.md` klassiert",
        "  FN dagegen ueber den Rohtext; deshalb sind die Einzelklassen nicht",
        "  deckungsgleich, die Summen (TP + FP + FN) aber schon.",
        "- Ueberzaehlige Vorhersagen ohne zugehoerige offene Goldzelle gehen nicht in",
        "  die Matrix ein; sie erscheinen im FP-Delta.",
        "- Der Bootstrap zieht Records, nicht Studien. Mehrere Records derselben Studie sind",
        "  nicht unabhaengig; das Intervall ist dadurch eher zu schmal als zu breit.",
        "- McNemar prueft nur Richtung und Groesse der Uebereinstimmung, nicht semantische",
        "  Korrektheit. Dafuer braucht es die unabhaengige Adjudikation.",
        "",
    ]
    (out / "v8_auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Records {len(ids)} | {args.basis_arm} F1 {ergebnis_basis['f1']:.4f} -> "
        f"{args.variante_arm} F1 {ergebnis_var['f1']:.4f} | "
        f"TP {ergebnis_basis['tp']}->{ergebnis_var['tp']} FP {ergebnis_basis['fp']}->{ergebnis_var['fp']}"
    )
    print("Labels:", dict(labels), "| gewonnen", len(gewonnen), "| verloren", len(verloren))
    print("Uebergaenge:", uebergaenge)
    print("Bootstrap:", boot, "| McNemar:", mc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
