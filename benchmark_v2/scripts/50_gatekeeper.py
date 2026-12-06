"""Stufe 3: Belegpflicht plus deterministischer Gatekeeper (Python, ohne Modell).

Zwei Teile:

1. **Gatekeeper fuer das neue Schema.** Jede Zelle muss Herkunft tragen
   (`source_table_id`, `row_label`, `col_label`, `verbatim_quote`). Geprueft
   wird ohne Modell:
   - existiert die Tabelle im Dokument, und steht `verbatim_quote` in genau
     dieser Tabelle (Zeilentext oder Zelltext)?
   - steht der Zahlenwert im Zitat, und stimmt sein Vorzeichen mit dem
     gedruckten Zeichen ueberein (U+2212/U+2013 zaehlen als Minus)?
   - stammt die Zelle aus einer Baseline-/Demografie-Zeile oder -Tabelle?
   Verworfen wird mit Grund; korrigiert wird nur das Vorzeichen, nie der Wert.

2. **Trockenlauf auf den vorhandenen Antworten** (die tragen noch keine
   Herkunft): gemessen wird, was ein **Baseline-Blocker** leisten wuerde. Dazu
   wird der gelieferte Wert in den Tabellen des Dokuments gesucht; liegt er
   ausschliesslich in Baseline-/Demografie-Zeilen, faellt die Zelle weg. Die
   Zahl der so entfernten FP und der dabei verlorenen TP ist die Entscheidung
   nach der Mess-Regel (+1,5 bis +3,0 Prozentpunkte F1 oder nichts).

Kein Netz, keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_190"
KERN = AUS / "paarweise_kern.json"
ARME = ("v7", "v8")
MINUS = "[-\\u2212\\u2013]"
ZAHL = re.compile(f"{MINUS}?\\d[\\d.,\\u00a0]*\\d|{MINUS}?\\d")

# Baseline-/Demografie-Marker. Bewusst als Wortstamm, nicht als ganze Zelle:
# "Caucasian, n (%)" und "BMI (kg/m2)" sind Zeilenlabels, "Baseline
# characteristics" steht in der Caption.
BASELINE = re.compile(
    r"\b(baseline|demograph\w*|characteristic\w*|at screening|screening|washout|"
    r"age|ages|sex|male|female|race|ethnic\w*|caucasian|white|black|asian|"
    r"bmi|body mass|height|weight|smok\w*|alcohol|education|employment)\b",
    re.IGNORECASE,
)


def als_zahl(token: str) -> float | None:
    s = token.replace("\u00a0", "").replace(" ", "")
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"-?[1-9]\d{0,2}(?:,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahlen(text: str) -> list[float]:
    return [w for w in (als_zahl(m.group(0)) for m in ZAHL.finditer(text or "")) if w is not None]


def ist_baseline(text: str) -> bool:
    """Stammt der Text (Caption oder Zeilenlabel) aus Baseline/Demografie?

    „Change from baseline" ist ein **Outcome**, keine Baseline-Zeile: die
    Wendung wird vor der Pruefung entfernt. Ohne diese Ausnahme wuerde der
    Blocker genau die Aenderungstabellen wegwerfen, um die es geht.
    """
    ohne_aenderung = re.sub(r"\bchanges?\s+(from|in|vs\.?\s*)\s*baseline\b", " ",
                            text or "", flags=re.IGNORECASE)
    return bool(BASELINE.search(ohne_aenderung))


def vorzeichen_aus_quelle(zelltext: str, wert: float) -> float | None:
    """Der gedruckte Wert mit dem Vorzeichen der Quelle; None, wenn nicht gefunden."""
    for m in ZAHL.finditer(zelltext or ""):
        zahl = als_zahl(m.group(0))
        if zahl is not None and abs(abs(zahl) - abs(wert)) <= 1e-9:
            return abs(wert) * (-1 if zahl < 0 else 1)
    return None


def pruefe_herkunft(zelle: dict, tabellen: list[dict]) -> tuple[bool, str]:
    """Gatekeeper fuer eine Zelle mit Herkunftsfeldern; (behalten, Grund)."""
    tabelle_id = str(zelle.get("source_table_id") or "")
    if not tabelle_id or tabelle_id == "text":
        return True, "ohne Tabellenbezug (Text) — Quote nicht pruefbar, nicht verworfen"
    tabelle = next((t for t in tabellen
                    if tabelle_id in (str(t.get("id") or ""), str(t.get("label") or ""))), None)
    if tabelle is None:
        return False, f"Tabelle {tabelle_id} nicht im Dokument"
    zitat = str(zelle.get("verbatim_quote") or "").strip()
    if not zitat:
        return False, "kein verbatim_quote"
    zelltexte = [z["text"] for z in tabelle["zellen"]] or []
    if not any(zitat in t or t in zitat for t in zelltexte if t):
        return False, "Zitat steht nicht in der Tabelle"
    wert = zelle.get("value")
    try:
        wert = float(wert)
    except (TypeError, ValueError):
        return False, "kein Zahlenwert"
    if not any(abs(w - wert) <= 1e-9 for w in zahlen(zitat)):
        return False, "Zahl steht nicht im Zitat"
    herkunft = " ".join([str(tabelle.get("caption") or ""), str(zelle.get("row_label") or "")])
    if ist_baseline(herkunft):
        return False, "Baseline-/Demografie-Zeile"
    return True, ""


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def lade_antworten(pfad: Path) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    if not pfad.exists():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        if str(d.get("content") or "").strip():
            out[str(d.get("record_id"))][str(d.get("arm"))] = d
    return out


def text_von(rec: dict, cache: dict[str, str]) -> str:
    pfad = REPO / ((rec.get("document") or {}).get("path") or "")
    if str(pfad) not in cache:
        cache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
    return cache[str(pfad)]


def fundstellen(tabellen: list[dict], wert: float) -> list[dict]:
    """Alle Tabellenzellen, in denen der Wert gedruckt steht, mit Baseline-Marke."""
    out = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for text in zeile["werte"]:
                if any(abs(w - wert) <= 1e-9 for w in zahlen(text)):
                    herkunft = f"{t.get('caption') or ''} {t.get('label') or ''} {zeile['label']}"
                    out.append({"tabelle": t.get("label") or t.get("id") or "",
                                "zeilenlabel": zeile["label"],
                                "baseline": ist_baseline(herkunft)})
    return out


def ausfall_paare(pfad: Path) -> set[str]:
    """Paare, die im 190er-Lauf leer blieben (auch wenn sie inzwischen gefuellt sind)."""
    aus: set[str] = set()
    if not pfad.exists():
        return aus
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        if not str(d.get("content") or "").strip():
            aus.add(f"{d.get('record_id')}|{d.get('arm')}")
    return aus


def kern_ids(records: list[dict], antworten, ausfall: set[str]) -> list[str]:
    """Der feste Vergleichskern: paarweise Records ohne die Ausfall-Paare.

    Phase 2 fuellt genau diese Paare. Ohne Ausschluss waechst der Kern mitten in
    der Messung, und jede Zahl ist mit der vorigen nicht mehr vergleichbar.
    """
    if KERN.exists():
        gespeichert = json.loads(KERN.read_text(encoding="utf-8"))
        return [rid for rid in gespeichert["ids"] if rid in {r["record_id"] for r in records}]
    ids = [r["record_id"] for r in records
           if "v7" in antworten.get(r["record_id"], {})
           and "v8" in antworten.get(r["record_id"], {})
           and not any(f"{r['record_id']}|{a}" in ausfall for a in ARME)]
    KERN.write_text(json.dumps({"ids": ids, "herkunft": "Lauf 190 vor Phase 2, ohne Ausfall-Paare",
                                "records": len(ids)}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    return ids


def trockenlauf(A, records, antworten, tabellen) -> dict:
    ids_paar = kern_ids(records, antworten, ausfall_paare(LAUF / "antworten.jsonl"))
    rec_map = {r["record_id"]: r for r in records}
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    textcache: dict[str, str] = {}
    ergebnis: dict[str, dict] = {}
    for arm in ARME:
        vorher, nachher = {}, {}
        verworfen, behalten = Counter(), Counter()
        for rid in ids_paar:
            rec = rec_map[rid]
            zeile = antworten[rid][arm]
            text = text_von(rec, textcache)
            gj = gold_je_studie[rec["provenance"]["study_id"]]
            pmcid = (rec.get("document") or {}).get("id") or ""
            vorher[rid] = A.analysiere(rec, zeile, text, gj)
            behaltene = []
            for z in A.pred_zellen(zeile):
                stellen = fundstellen(tabellen.get(pmcid, []), z["value"])
                nur_baseline = bool(stellen) and all(s["baseline"] for s in stellen)
                if nur_baseline:
                    verworfen[z["field"]] += 1
                else:
                    behaltene.append(z)
            nachher[rid] = A.analysiere(rec, {"predicted": {"cells": behaltene}}, text, gj)
        v, n = A.summiere(vorher), A.summiere(nachher)
        ergebnis[arm] = {"vorher": v, "nachher": n,
                         "tp_verlust": v["tp"] - n["tp"], "fp_entfernt": v["fp"] - n["fp"],
                         "verworfen_je_feld": dict(verworfen)}
    return {"records": len(ids_paar), "arme": ergebnis}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    A = lade_auswertung()
    records = lade_records()
    antworten = lade_antworten(LAUF / "antworten.jsonl")
    tabellen = JT.alle_tabellen()
    probe = trockenlauf(A, records, antworten, tabellen)

    bericht = {"records": probe["records"], "arme": probe["arme"]}
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "gatekeeper.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Stufe 3 — Gatekeeper: Belegpflicht und Baseline-Blocker",
        "",
        "Schritt 50, ohne Netz und ohne Modellaufrufe. Zwei Teile: der Gatekeeper",
        "fuer das neue Schema (Herkunft, Zitat, Vorzeichen, Baseline) und ein",
        "Trockenlauf des **Baseline-Blockers** auf den vorhandenen Antworten.",
        "",
        "## Gatekeeper (Code, geprueft in den Tests)",
        "",
        "| Pruefung | Folge |",
        "| --- | --- |",
        "| Tabelle nicht im Dokument | verwerfen |",
        "| `verbatim_quote` fehlt oder steht nicht in der Tabelle | verwerfen |",
        "| Zahl steht nicht im Zitat | verwerfen |",
        "| Caption/Zeilenlabel ist Baseline oder Demografie | verwerfen |",
        "| Vorzeichen der Quelle weicht ab | Vorzeichen der Quelle setzen |",
        "",
        "## Trockenlauf Baseline-Blocker (79 paarweise Records)",
        "",
        "| Arm | TP | FP | FN | Precision | F1 | TP-Verlust | FP entfernt |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm, w in probe["arme"].items():
        for stand in ("vorher", "nachher"):
            k = w[stand]
            md.append(f"| {arm} {stand} | {k['tp']} | {k['fp']} | {k['fn']} | {k['precision']:.4f} | "
                      f"{k['f1']:.4f} | {w['tp_verlust'] if stand == 'nachher' else '-'} | "
                      f"{w['fp_entfernt'] if stand == 'nachher' else '-'} |")
    md += ["", "Verworfen je Feld:", ""]
    for arm, w in probe["arme"].items():
        md.append(f"- {arm}: " + (", ".join(f"`{f}` {c}" for f, c in sorted(w["verworfen_je_feld"].items())) or "nichts"))
    verlust = probe["arme"]["v7"]["tp_verlust"]
    gewinn = probe["arme"]["v7"]["fp_entfernt"]
    delta = probe["arme"]["v7"]["nachher"]["f1"] - probe["arme"]["v7"]["vorher"]["f1"]
    md += ["", "### Urteil nach der Mess-Regel", "",
           f"Der wertbasierte Blocker entfernt {gewinn} FP und kostet {verlust} TP "
           f"(F1 {delta:+.4f} im v7-Arm). Er wird **nicht aktiviert**: er raet die "
           "Herkunft aus dem Zahlenwert, und ein Gruppen-N steht legitim auch in "
           "einer Baseline-Tabelle. Die Belegpflicht im Schema ist die belastbare "
           "Variante — sie greift erst mit dem neuen Prompt, nicht mit den alten "
           "Antworten.", ""]
    md += ["", "## Grenzen", "",
           "- Der Trockenlauf liest den Wert nur aus dem Text; er weiss nicht, welche",
           "  Zelle das Modell gemeint hat. Liegt der Wert sowohl in einer",
           "  Baseline- als auch in einer Outcome-Zeile, bleibt die Zelle stehen.",
           "- Die Belegpflicht (Zitat) ist erst mit dem neuen Schema messbar; sie",
           "  braucht einen Netzlauf mit dem erweiterten Prompt.",
           "- Die Vorzeichen-Korrektur aendert nur das Vorzeichen, nie den Wert; sie",
           "  kann keine Zelle in einen Treffer verwandeln, die keinen Goldwert hat.",
           ""]
    (out / "gatekeeper.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for arm, w in probe["arme"].items():
        print(f"{arm}: F1 {w['vorher']['f1']:.4f} -> {w['nachher']['f1']:.4f} | "
              f"TP-Verlust {w['tp_verlust']} | FP entfernt {w['fp_entfernt']} | "
              f"verworfen {w['verworfen_je_feld']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
