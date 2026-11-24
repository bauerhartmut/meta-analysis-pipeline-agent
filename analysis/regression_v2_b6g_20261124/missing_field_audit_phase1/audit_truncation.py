"""Phase 1 (V2.2): Missing-Field- & Truncation-Audit. Offline, deterministisch.

Kein Modellaufruf, kein Netz, keine Codeaenderung an der Pipeline.
Prueft fuer die 389 still fehlenden Felder (Teil 7: Dev 206 + disjunkt 183):
 1. Volltext vorhanden und nicht leer (record.document.path)?
 2. Goldwert woertlich/normalisiert im Volltext?
 3. Relevante Stelle durch das 45000-Zeichen-Limit in build_prompt() abgeschnitten
    (exakt: build_prompt() nutzt text[:limit], d.h. Head-Truncation)?
Upper Bound: FN mit Gold-im-Volltext UND Fundstelle jenseits des Limits
(trunkationsbedingt, sicherer Anteil) vs. Gold-im-Text-innerhalb (Modell-Anteil).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

LIMIT = 45000
OUT = Path(__file__).resolve().parent
SETS699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
T5_FN = REPO / "analysis/regression_v2_b6g_20261124/teil5/v2_fn_385.csv"
T6_KLASS = REPO / "analysis/regression_v2_b6g_20261124/teil6/fehlende_v2_klassifikation.csv"
T7_DEV = REPO / "analysis/regression_v2_b6g_20261124/teil7/fehlendes_feld_dev379.csv"
T7_DIS = REPO / "analysis/regression_v2_b6g_20261124/teil7/fehlendes_feld_disjunkt320.csv"
T7_LEER_DEV = REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_dev379.csv"
T7_LEER_DIS = REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_disjunkt320.csv"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"


def load_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def read_csv(pfad: Path) -> list[dict]:
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def num_varianten(wert: float) -> list[str]:
    out = [repr(wert)]
    if float(wert).is_integer():
        out.append(str(int(wert)))
        out.append(f"{int(wert):,}".replace(",", ","))
    s = repr(wert).rstrip("0").rstrip(".")
    if s and s not in out:
        out.append(s)
    return list(dict.fromkeys(out))


def fundstelle(text: str, wert: float):
    for var in num_varianten(wert):
        pat = re.compile(r"(?<![0-9.,])" + re.escape(var) + r"(?![0-9.,])")
        m = pat.search(text)
        if m:
            return m.start(), var
    return None, ""


def kontext_art(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    zeile = text[start:end if end != -1 else len(text)]
    if "|" in zeile:
        return "Tabelle"
    kopf = text[max(0, pos - 1200):pos].lower()
    if "abstract" in kopf[-400:]:
        return "Abstract"
    return "Prosa"


def main() -> int:
    recs = load_jsonl(SETS699)
    by_id = {str(r.get("record_id") or ""): r for r in recs}
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)

    t5 = read_csv(T5_FN)
    t6 = read_csv(T6_KLASS)
    t7dev, t7dis = read_csv(T7_DEV), read_csv(T7_DIS)
    leer_dev, leer_dis = read_csv(T7_LEER_DEV), read_csv(T7_LEER_DIS)

    # --- Mengenabgleich (IDs) ---
    t5_ids = {r["record_id"] for r in t5}
    t6_ii = {r["record_id"] for r in t6 if r.get("klasse") == "ii_zeile_ohne_zellen"}
    t6_iii = {r["record_id"] for r in t6 if r.get("klasse") == "iii_feld_fehlt"}
    t7_ids = {r["record_id"] for r in t7dev} | {r["record_id"] for r in t7dis}
    leer_ids = {r["record_id"] for r in leer_dev} | {r["record_id"] for r in leer_dis}
    t5_keine = {r["record_id"] for r in t5 if r.get("muster") == "keine V2-Ausgabe im Feld"}

    # --- Pro Feld: Volltext + Truncation ---
    zeilen = []
    for quelle, split in ((t7dev, "dev379"), (t7dis, "disjunkt320")):
        for r in quelle:
            rid = r["record_id"]
            rec = by_id.get(rid, {})
            pfad_rel = ((rec.get("document") or {}).get("path")) or ""
            pfad = REPO / pfad_rel if pfad_rel else None
            text, text_len, pfad_ok = "", 0, False
            if pfad and pfad.is_file():
                try:
                    text = pfad.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    text = ""
                text_len, pfad_ok = len(text), len(text) > 0
            try:
                gold = float(str(r.get("gold_value", "")).replace(",", ""))
            except ValueError:
                gold = None
            pos, var, art = None, "", ""
            if gold is not None and text:
                pos, var = fundstelle(text, gold)
                if pos is not None:
                    art = kontext_art(text, pos)
            if pos is None:
                status = "kein_volltext" if not pfad_ok else "gold_nicht_im_volltext"
            elif pos >= LIMIT:
                status = "abgeschnitten"
            else:
                status = "im_prompt_trotzdem_fn"
            zeilen.append({
                "record_id": rid, "split": split,
                "field": r.get("field", ""), "arm": r.get("arm", ""),
                "gold_value": r.get("gold_value", ""),
                "dokument_id": r.get("document_id", ""),
                "volltext_zeichen": text_len, "volltext_ok": "ja" if pfad_ok else "nein",
                "gold_im_volltext": "ja" if pos is not None else "nein",
                "fundstelle_pos": pos if pos is not None else "",
                "fundstelle_art": art, "prompt_limit": LIMIT,
                "im_prompt": "ja" if (pos is not None and pos < LIMIT) else "nein",
                "status": status,
            })

    # --- Upper Bound ---
    def ub(rows):
        ges = len(rows)
        im_text = [z for z in rows if z["gold_im_volltext"] == "ja"]
        trunk = [z for z in rows if z["status"] == "abgeschnitten"]
        im_prompt = [z for z in rows if z["status"] == "im_prompt_trotzdem_fn"]
        kein_text = [z for z in rows if z["status"] in ("kein_volltext", "gold_nicht_im_volltext")]
        return {"n": ges, "gold_im_text": len(im_text), "trunkationsbedingt_sicher": len(trunk),
                "im_prompt_trotzdem_fn": len(im_prompt), "kein_text_kein_volltext": len(kein_text)}

    dev_rows = [z for z in zeilen if z["split"] == "dev379"]
    dis_rows = [z for z in zeilen if z["split"] == "disjunkt320"]

    def bruch(rows):
        out = {}
        for z in rows:
            if z["status"] != "abgeschnitten":
                continue
            feld = (z["field"] or "").split("_", 1)[-1]
            out.setdefault(feld, Counter())[z["arm"]] += 1
        return {k: dict(v) for k, v in out.items()}

    # Dokumente ueber Limit (Head-Truncation greift ueberhaupt)
    docs_lang = set()
    for rid in set(list(dev_set) + disj_ids):
        rec = by_id.get(rid, {})
        p = REPO / (((rec.get("document") or {}).get("path")) or "") if ((rec.get("document") or {}).get("path")) else None
        if p and p.is_file():
            try:
                if len(p.read_text(encoding="utf-8", errors="replace")) > LIMIT:
                    docs_lang.add(rid)
            except OSError:
                pass

    ergebnis = {
        "git_head": None,
        "mengenabgleich": {
            "teil5_fn385_records": len(t5_ids),
            "teil5_keine_ausgabe_records": len(t5_keine),
            "teil6_ii_zeile_ohne_zellen_records": len(t6_ii),
            "teil6_iii_feld_fehlt_records": len(t6_iii),
            "teil6_ii_plus_iii": len(t6_ii | t6_iii),
            "teil7_fehlende_felder_zeilen": len(t7dev) + len(t7dis),
            "teil7_records": len(t7_ids),
            "leere_zeilen_records": len(leer_ids),
            "leere_dev": len(leer_dev), "leere_disjunkt": len(leer_dis),
            "schnitt_teil5keine_teil6_ii": sorted(t5_keine & t6_ii),
            "hinweis": "Teil6 ii(94 FN/28 Rec)+iii(112 FN/59 Rec)=206 Dev; disjunkt ii 22 + iii 161 = 183; Summe 389 = Teil7-Zeilen.",
        },
        "upper_bound": {"dev379": ub(dev_rows), "disjunkt320": ub(dis_rows),
                        "trunkiert_nach_feld_arm": bruch(zeilen)},
        "dokumente_ueber_limit": {"n_records_mit_volltext_länger_45000": len(docs_lang)},
        "limit_logik": "build_prompt(): 'Publication excerpt:\\n' + text[:45000] (Head-Truncation, keine Priorisierung).",
    }

    (OUT / "audit_truncation_zeilen.csv").write_text("", encoding="utf-8")
    with open(OUT / "audit_truncation_zeilen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(sorted(zeilen, key=lambda d: (d["split"], d["record_id"], d["field"])))
    (OUT / "audit_truncation.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({**ergebnis["mengenabgleich"], "ub_dev": ergebnis["upper_bound"]["dev379"],
                      "ub_disjunkt": ergebnis["upper_bound"]["disjunkt320"],
                      "bruch": ergebnis["upper_bound"]["trunkiert_nach_feld_arm"],
                      "docs_ueber_limit": len(docs_lang)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
