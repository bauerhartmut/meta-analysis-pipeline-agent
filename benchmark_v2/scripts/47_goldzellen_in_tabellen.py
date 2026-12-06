"""Schritt 47: wie viel der Goldzellen steht in `<table-wrap>`? (Go/No-Go)

Die Frage vor jeder JATS-Integration: liegt das, was der Agent finden soll,
ueberhaupt in den Tabellen, oder steht es im Fliesstext? Gezaehlt wird je
Goldzelle, ob ihr gedruckter Wert in einer Zelle eines `<table-wrap>` des
Dokuments vorkommt, nur im Fliesstext oder nirgends.

Zusaetzlich wird die Zelle mit ihrer Fehlerklasse aus Schritt 40 verschraenkt
(`richtig`, `keine_zellen`, `nicht_extrahiert`, ...): die entscheidende Zahl ist
der Anteil der **FN-Zellen**, der in Tabellen steht. Steht er hoch, hat ein
Tabellen-Renderer Hebel; steht er niedrig, ist die Tabellenarbeit umsonst.

Zahlindex: U+2212 und U+2013 gelten als Minus. Schritt 40 liest sie nicht; hier
ist es richtig, weil die Frage „steht der Wert da" sonst an der Typografie
scheitert (siehe `vorzeichen_faelle.md`).

Kein Netz (liest den Cache aus Schritt 46), keine Modellaufrufe, keine
Aenderung an Gold oder Scorer.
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
ARME = ("v7", "v8")
TOL = 1e-9
MINUS = "[-\\u2212\\u2013]"
ZAHL = re.compile(f"{MINUS}?\\d[\\d.,\\u00a0]*\\d|{MINUS}?\\d")


def lade_auswertung():
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def zahlen(text: str) -> list[float]:
    """Zahlen im Text, mit Unicode-Minus und Tausenderpunkt."""
    out = []
    for m in ZAHL.finditer(text or ""):
        s = m.group(0).replace("\u00a0", "").replace(" ", "")
        s = s.replace("\u2212", "-").replace("\u2013", "-")
        if "," in s and "." in s:
            s = s.replace(",", "")
        elif "," in s:
            # "1,508" ist ein Tausenderkomma, "0,063" ein Dezimalkomma: eine
            # fuehrende Null schliesst Tausendergruppierung aus.
            s = s.replace(",", "") if re.fullmatch(r"-?[1-9]\d{0,2}(?:,\d{3})+", s) else s.replace(",", ".")
        try:
            out.append(float(s))
        except ValueError:
            continue
    return out


def trifft(wert: float, kandidaten: list[float], tol: float = TOL) -> bool:
    return any(abs(k - wert) <= tol for k in kandidaten)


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


def tabellenzahlen(tabellen: list[dict]) -> list[dict]:
    """Je Tabellenzelle: Tabellenindex, Spaltenpfad, Zeilenlabel, Zahlen."""
    out = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                werte = zahlen(text)
                if not werte:
                    continue
                out.append({
                    "tabelle": t["index"],
                    "label": t["label"],
                    "zeile": zeile["index"],
                    "zeilenlabel": zeile["label"],
                    "spalte": spalte,
                    "spaltenpfad": t["spaltenpfade"][spalte] if spalte < len(t["spaltenpfade"]) else "",
                    "text": text,
                    "zahlen": werte,
                })
    return out


def befund(rec: dict, goldzellen: list[dict], klassen: dict[str, list[str]],
           zellen: list[dict], textzahlen: list[float]) -> list[dict]:
    out = []
    for i, g in enumerate(goldzellen):
        treffer = [z for z in zellen if trifft(g["value"], z["zahlen"])]
        im_text = trifft(g["value"], textzahlen)
        out.append({
            "record_id": rec["record_id"],
            "pmcid": (rec.get("document") or {}).get("id") or "",
            "field": g["field"],
            "arm": g["arm"],
            "value": g["value"],
            "in_tabelle": bool(treffer),
            "nur_im_text": (not treffer) and im_text,
            "nirgends": not treffer and not im_text,
            "ort": (f"{treffer[0]['label']} / {treffer[0]['spaltenpfad']}" if treffer else ""),
            "klasse": {arm: (klassen.get(arm) or [None] * len(goldzellen))[i]
                       if arm in klassen else None for arm in ARME},
        })
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    A = lade_auswertung()
    records = lade_records()
    antworten = lade_antworten(LAUF / "antworten.jsonl")
    tabellen = JT.alle_tabellen()
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    textcache: dict[str, str] = {}
    zahlencache: dict[str, list[dict]] = {}
    details: list[dict] = []
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in tabellen:
            continue
        if pmcid not in zahlencache:
            zahlencache[pmcid] = tabellenzahlen(tabellen[pmcid])
        text = text_von(rec, textcache)
        klassen: dict[str, list[str]] = {}
        for arm in ARME:
            zeile = antworten.get(rec["record_id"], {}).get(arm)
            if zeile is None:
                continue
            ergebnis = A.analysiere(rec, zeile, text, gold_je_studie[rec["provenance"]["study_id"]])
            klassen[arm] = ergebnis["gold_klasse"]
        details.extend(befund(rec, A.gold_zellen(rec), klassen, zahlencache[pmcid], zahlen(text)))

    gesamt = len(details)
    in_tabelle = sum(1 for d in details if d["in_tabelle"])
    nur_text = sum(1 for d in details if d["nur_im_text"])
    nirgends = sum(1 for d in details if d["nirgends"])

    # FN-Zellen: Klassen aus dem Arm, in dem die Zelle beantwortet wurde.
    fn_je_arm: dict[str, Counter] = {}
    for arm in ARME:
        zellen = [d for d in details if d["klasse"][arm] and d["klasse"][arm] != "richtig"]
        zaehler = Counter()
        for d in zellen:
            zaehler["gesamt"] += 1
            zaehler["in_tabelle"] += int(d["in_tabelle"])
            zaehler["nur_im_text"] += int(d["nur_im_text"])
            zaehler["nirgends"] += int(d["nirgends"])
        fn_je_arm[arm] = zaehler

    nach_klasse: dict[str, Counter] = defaultdict(Counter)
    for d in details:
        for arm in ARME:
            k = d["klasse"][arm]
            if not k:
                continue
            nach_klasse[k]["gesamt"] += 1
            nach_klasse[k]["in_tabelle"] += int(d["in_tabelle"])

    je_studie: dict[str, Counter] = defaultdict(Counter)
    for d in details:
        je_studie[d["pmcid"]]["gold"] += 1
        je_studie[d["pmcid"]]["in_tabelle"] += int(d["in_tabelle"])

    bericht = {
        "studien_mit_xml": len({d["pmcid"] for d in details}),
        "goldzellen": gesamt,
        "in_tabelle": in_tabelle,
        "nur_im_text": nur_text,
        "nirgends": nirgends,
        "anteil_in_tabelle": round(in_tabelle / gesamt, 4) if gesamt else 0.0,
        "fn_je_arm": {arm: dict(z) for arm, z in fn_je_arm.items()},
        "nach_klasse": {k: dict(v) for k, v in sorted(nach_klasse.items())},
        "je_studie": {k: dict(v) for k, v in sorted(je_studie.items())},
        "details": details,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "goldzellen_in_tabellen.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Goldzellen in `<table-wrap>` — Go/No-Go fuer den Tabellen-Renderer",
        "",
        "Schritt 47, ohne Netz und ohne Modellaufrufe. Geprueft wird je Goldzelle,",
        "ob ihr Wert in einer Zelle eines `<table-wrap>` des Dokuments steht.",
        "Zahlindex mit Unicode-Minus (U+2212/U+2013) und Tausenderpunkt.",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Studien mit XML-Cache | {bericht['studien_mit_xml']} |",
        f"| Goldzellen in diesen Studien | {gesamt} |",
        f"| Wert steht in einer Tabellenzelle | {in_tabelle} ({bericht['anteil_in_tabelle']:.1%}) |",
        f"| Wert steht nur im Fliesstext | {nur_text} |",
        f"| Wert steht nirgends | {nirgends} |",
        "",
        "## FN-Zellen (Fehlerklasse aus Schritt 40, je Arm)",
        "",
        "| Arm | FN-Zellen | davon in Tabelle | nur Text | nirgends |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for arm, z in fn_je_arm.items():
        md.append(f"| {arm} | {z['gesamt']} | {z['in_tabelle']} | {z['nur_im_text']} | {z['nirgends']} |")
    md += ["", "## Je Fehlerklasse (beide Arme zusammen)", "",
           "| Klasse | Zellen | davon in Tabelle | Anteil |", "| --- | ---: | ---: | ---: |"]
    for k, z in sorted(nach_klasse.items()):
        md.append(f"| `{k}` | {z['gesamt']} | {z['in_tabelle']} | "
                  f"{(z['in_tabelle'] / z['gesamt']):.1%} |")
    md += ["", "## Je Studie", "", "| PMCID | Goldzellen | in Tabelle | Anteil |",
           "| --- | ---: | ---: | ---: |"]
    for pmcid, z in sorted(je_studie.items()):
        md.append(f"| `{pmcid}` | {z['gold']} | {z['in_tabelle']} | "
                  f"{(z['in_tabelle'] / z['gold']):.0%} |")
    md += ["", "## Grenzen", "",
           "- „In Tabelle\" heisst: derselbe Zahlenwert steht in irgendeiner Zelle des",
           "  Dokuments, nicht zwingend in der richtigen Zeile. Die Verortung ist eine",
           "  eigene Frage (`zeilenverwechslung.md`).",
           "- Der Cache aus Schritt 46 umfasst nur die 18 Studien mit abrufbarem XML;",
           "  die 7 PDF-Studien fehlen und sind hier nicht bewertet.",
           "- Zellen ausserhalb von `<table-wrap>` (Supplement-Tabellen, Abbildungen)",
           "  zaehlen als „nur Fliesstext\", auch wenn sie strukturiert gedruckt sind.",
           ""]
    (out / "goldzellen_in_tabellen.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{gesamt} Goldzellen in {bericht['studien_mit_xml']} Studien: "
          f"{in_tabelle} in Tabellen ({bericht['anteil_in_tabelle']:.1%}), "
          f"{nur_text} nur Text, {nirgends} nirgends")
    for arm, z in fn_je_arm.items():
        print(f"  {arm} FN {z['gesamt']}: in Tabelle {z['in_tabelle']}, "
              f"nur Text {z['nur_im_text']}, nirgends {z['nirgends']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
