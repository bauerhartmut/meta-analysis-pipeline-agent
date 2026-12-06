"""Schritt 45: die Vorzeichenfaelle als Text — prueft die Unicode-Minus-Hypothese.

Anlass: 15 Goldzellen je Arm sind als `vorzeichen_abweichend` klassifiziert.
Die Klasse entsteht, wenn der **Betrag** der Vorhersage im Dokumenttext steht,
der Wert mit Vorzeichen aber nicht (`fp_klasse` in Schritt 40). Hypothese: das
Dokument schreibt das Minus als Unicode-Zeichen (U+2212, U+2013, U+2010/11) und
der Zahlindex in `zahlen()` liest nur den ASCII-Bindestrich, also geht das
Vorzeichen verloren und eine Vorhersage mit richtigem Vorzeichen wirkt falsch.

Was dieses Skript ausgibt, je Fall: Record, Studien-ID, Feld, Arm, Goldwerte des
Feldes, Vorhersage, die Minus-Art **vor** jeder Fundstelle des Betrags im
Dokument und den Textausschnitt darum. Die Minus-Art wird am Zeichen geprueft,
das der Zahl vorangeht; U+2212 und U+2013 sind dabei eigene Klassen, weil der
Zahlindex sie nicht kennt, ASCII-Bindestrich dagegen schon.

Urteil je Fall:
  `unicode_minus_in_quelle`  mindestens eine Fundstelle hat U+2212/U+2013/U+2010/11
  `ascii_minus_in_quelle`    nur ASCII-Bindestrich (dann war der Index nicht blind)
  `kein_minus_in_quelle`     der Betrag steht ohne jedes Minus im Text

Zusatz `vorzeichen_verloren`: die Quelle schreibt eine negative Zahl, die
Vorhersage ist negativ, aber der Index liest den Betrag — dann war das
Vorzeichen richtig und nur die Klassifikation falsch.

**Gegenprobe** (nur Diagnose, keine Aenderung am Scorer): dieselbe Auswertung
mit einem Zahlindex, der U+2212 und U+2013 als Minus liest, und ein Vergleich
der FP- und FN-Klassen vorher/nachher. Damit ist beziffert, wie viele der
diagnostizierten Vorzeichenfehler ein Artefakt des Textindex sind.

Keine Modellaufrufe, keine Aenderung an Gold, Scorer oder Schema.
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

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_190"
ARME = ("v7", "v8")
MAX_KONTEXTE = 3
UMFELD_VOR = 45
UMFELD_NACH = 15

MINUS_ARTEN = {
    "-": "ascii-hyphen",
    "\u2212": "U+2212 minus",
    "\u2013": "U+2013 en dash",
    "\u2012": "U+2012 figure dash",
    "\u2010": "U+2010 hyphen",
    "\u2011": "U+2011 no-break hyphen",
    "\ufe63": "U+FE63 small hyphen",
}
UNICODE_MINUS = {"U+2212 minus", "U+2013 en dash", "U+2012 figure dash",
                 "U+2010 hyphen", "U+2011 no-break hyphen", "U+FE63 small hyphen"}
# Diagnose-Variante des Zahlindex: dieselbe Form wie in Schritt 40, aber mit
# U+2212/U+2013 als Minus. Wird nur hier gesetzt, nie im Scorer.
ZAHL_MIT_MINUS = re.compile("[-\\u2212\\u2013]?\\d[\\d.,\\u00a0]*\\d|[-\\u2212\\u2013]?\\d")


def lade_auswertung():
    """Schritt 40 als Modul: dieselbe Klassifikation, die die 15 Faelle erzeugt."""
    spez = importlib.util.spec_from_file_location("auswertung40", SCRIPTS / "40_v8_auswertung.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def lade_antworten(pfad: Path) -> dict[str, dict[str, dict]]:
    """record_id -> arm -> letzte Zeile mit Inhalt."""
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


def gold_index(A, records: list[dict]) -> dict[str, list[tuple[str, str, float]]]:
    index: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            index[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    return index


def dokumenttext(rec: dict, cache: dict[str, str]) -> str:
    pfad = REPO / ((rec.get("document") or {}).get("path") or "")
    if pfad.is_file() and str(pfad) not in cache:
        cache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace")
    return cache.get(str(pfad), "")


def kontexte(A, text: str, wert: float) -> list[dict]:
    """Alle Fundstellen des Betrags mit dem Zeichen davor."""
    betrag = abs(wert)
    treffer, gesehen = [], set()
    for m in re.finditer(A.ZAHL, text or ""):
        zahl = A._normalisiere(m.group(0))
        if zahl is None or abs(abs(zahl) - betrag) > 1e-9:
            continue
        vor = text[max(0, m.start() - UMFELD_VOR):m.start()]
        rest = vor.rstrip()
        zeichen = rest[-1:] if rest else ""
        davor = rest[:-1].rstrip()[-1:] if rest[:-1].strip() else ""
        art = MINUS_ARTEN.get(zeichen, "kein Minus" if not zeichen else f"'{zeichen}'")
        ausschnitt = vor + m.group(0) + text[m.end():m.end() + UMFELD_NACH]
        ausschnitt = re.sub(r"\s+", " ", ausschnitt).strip()
        if ausschnitt in gesehen:
            continue
        gesehen.add(ausschnitt)
        treffer.append({"art": art, "zeichen": zeichen,
                        "klammer": davor in ("(", "["), "kontext": ausschnitt})
        if len(treffer) >= MAX_KONTEXTE:
            break
    return treffer


def beleg_waehlen(treffer: list[dict]) -> dict | None:
    """Die Fundstelle, die die Frage entscheidet: erst Unicode-Minus, dann Rest."""
    for t in treffer:
        if t["art"] in UNICODE_MINUS:
            return t
    return treffer[0] if treffer else None


def urteil(treffer: list[dict]) -> str:
    arten = {t["art"] for t in treffer}
    if arten & UNICODE_MINUS:
        return "unicode_minus_in_quelle"
    if "ascii-hyphen" in arten:
        return "ascii_minus_in_quelle"
    return "kein_minus_in_quelle"


def faelle(A, records: list[dict], antworten: dict, gold: dict, arm: str) -> list[dict]:
    cache: dict[str, str] = {}
    out = []
    for rec in records:
        rid = rec["record_id"]
        zeile = antworten.get(rid, {}).get(arm)
        if zeile is None:
            continue
        text = dokumenttext(rec, cache)
        ergebnis = A.analysiere(rec, zeile, text, gold[rec["provenance"]["study_id"]])
        goldzellen = A.gold_zellen(rec)
        for p in ergebnis["fp_liste"]:
            if p["klasse"] != "vorzeichen_abweichend":
                continue
            gleich = [g["value"] for g in goldzellen if g["field"] == p["field"] and g["arm"] == p["arm"]]
            naechster = min(gleich, key=lambda g: abs(g - p["value"])) if gleich else None
            treffer = kontexte(A, text, p["value"])
            beleg = beleg_waehlen(treffer)
            out.append({
                "record_id": rid,
                "study_id": rec["provenance"]["study_id"],
                "arm": arm,
                "feld": p["field"],
                "vorhersage": p["value"],
                "gold_feld_arm": gleich,
                "gold_naechster": naechster,
                "fundstellen": len(treffer),
                "minus_arten": sorted({t["art"] for t in treffer} & set(MINUS_ARTEN.values())),
                "beleg": beleg,
                "klammer": any(t["klammer"] for t in treffer),
                "vorzeichen_verloren": bool(
                    beleg and beleg["art"] in UNICODE_MINUS and p["value"] < 0
                ),
                "urteil": urteil(treffer),
            })
    return out


def gegenprobe(A, records: list[dict], antworten: dict, gold: dict) -> dict:
    """FP- und FN-Klassen mit dem Zahlindex von Schritt 40 und mit Unicode-Minus."""
    original = A.ZAHL
    ergebnis: dict = {"arme": {}, "wechsel": {}}
    cache: dict[str, str] = {}
    try:
        for arm in ARME:
            vorher = {"fp": Counter(), "fn": Counter()}
            nachher = {"fp": Counter(), "fn": Counter()}
            wechsel = Counter()
            for rec in records:
                rid = rec["record_id"]
                zeile = antworten.get(rid, {}).get(arm)
                if zeile is None:
                    continue
                text = dokumenttext(rec, cache)
                gj = gold[rec["provenance"]["study_id"]]
                A.ZAHL = original
                alt = A.analysiere(rec, zeile, text, gj)
                A.ZAHL = ZAHL_MIT_MINUS
                neu = A.analysiere(rec, zeile, text, gj)
                for k in ("fp", "fn"):
                    liste_alt = [p["klasse"] for p in alt["fp_liste"]] if k == "fp" \
                        else [c for c in alt["gold_klasse"] if c != "richtig"]
                    liste_neu = [p["klasse"] for p in neu["fp_liste"]] if k == "fp" \
                        else [c for c in neu["gold_klasse"] if c != "richtig"]
                    vorher[k].update(liste_alt)
                    nachher[k].update(liste_neu)
                    for a, b in zip(liste_alt, liste_neu):
                        if a != b:
                            wechsel[f"{a} -> {b}"] += 1
            ergebnis["arme"][arm] = {"fp_vorher": dict(vorher["fp"]), "fp_nachher": dict(nachher["fp"]),
                                     "fn_vorher": dict(vorher["fn"]), "fn_nachher": dict(nachher["fn"])}
            ergebnis["wechsel"][arm] = dict(wechsel)
    finally:
        A.ZAHL = original
    return ergebnis


def bericht(liste: list[dict], probe: dict, pfad_md: Path, pfad_json: Path) -> dict:
    zaehler = Counter(f["urteil"] for f in liste)
    zahlen = {
        "faelle": len(liste),
        "urteile": dict(zaehler),
        "ohne_fundstelle": sum(1 for f in liste if not f["fundstellen"]),
        "ohne_goldzelle": sum(1 for f in liste if not f["gold_feld_arm"]),
        "vorzeichen_verloren": sum(1 for f in liste if f["vorzeichen_verloren"]),
        "klammer_notaton": sum(1 for f in liste if f["klammer"]),
    }
    pfad_json.write_text(json.dumps({"zusammenfassung": zahlen, "faelle": liste, "gegenprobe": probe},
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    z = ["# Vorzeichenfaelle als Text", "",
         "Schritt 45, ohne Netzzugriff. Alle `vorzeichen_abweichend`-Zellen des Laufs"
         " 41 (Schritt 40 klassifiziert): welches Zeichen steht im Dokument vor dem"
         " Betrag, und welche Klassen ergeben sich, wenn der Zahlindex das"
         " Unicode-Minus liest?", "",
         "| Kennzahl | Wert |", "| --- | ---: |",
         f"| Faelle (beide Arme) | {zahlen['faelle']} |"]
    z += [f"| `{k}` | {v} |" for k, v in sorted(zaehler.items())]
    z += [f"| ohne Fundstelle des Betrags im Text | {zahlen['ohne_fundstelle']} |",
          f"| ohne Goldzelle im selben Feld und Arm | {zahlen['ohne_goldzelle']} |",
          f"| Vorzeichen richtig, nur der Index las es nicht (`vorzeichen_verloren`) | {zahlen['vorzeichen_verloren']} |",
          f"| Betrag in Klammer-Notation, z. B. `(−2.4)` | {zahlen['klammer_notaton']} |",
          "", "## Je Fall", "",
          "| Record | Feld | Arm | Vorhersage | Gold (Feld, Arm) | Minus vor dem Betrag | Beleg |",
          "| --- | --- | --- | ---: | --- | --- | --- |"]
    for f in liste:
        gold = ", ".join(f"{g:g}" for g in f["gold_feld_arm"]) or "-"
        arten = ", ".join(f["minus_arten"]) or ("kein Minus" if f["fundstellen"] else "-")
        beleg = (f["beleg"]["kontext"] if f["beleg"] else "-").replace("|", "\\|")
        z.append(f"| `{f['record_id']}` | {f['feld']} | {f['arm']} | {f['vorhersage']:g} | "
                 f"{gold} | {arten} | {beleg} |")
    z += ["", "## Gegenprobe: Zahlindex mit Unicode-Minus", "",
          "Nur Diagnose, der Scorer bleibt unveraendert. Gezaehlt ueber alle Records"
          " mit Antwort im Lauf 41.", ""]
    for arm, werte in probe.get("arme", {}).items():
        z += [f"### {arm}", "", "| Klasse | FP vorher | FP nachher | FN vorher | FN nachher |",
              "| --- | ---: | ---: | ---: | ---: |"]
        klassen = sorted(set(werte["fp_vorher"]) | set(werte["fp_nachher"])
                         | set(werte["fn_vorher"]) | set(werte["fn_nachher"]))
        for k in klassen:
            z.append(f"| `{k}` | {werte['fp_vorher'].get(k, 0)} | {werte['fp_nachher'].get(k, 0)} | "
                     f"{werte['fn_vorher'].get(k, 0)} | {werte['fn_nachher'].get(k, 0)} |")
        z += ["", "Umklassifiziert: "
              + (", ".join(f"`{k}` {v}" for k, v in sorted(probe.get("wechsel", {}).get(arm, {}).items()))
                 or "nichts"), ""]
    pfad_md.write_text("\n".join(z), encoding="utf-8")
    return zahlen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--arm", default="beide", choices=("v7", "v8", "beide"))
    parser.add_argument("--ohne-gegenprobe", action="store_true")
    args = parser.parse_args()
    A = lade_auswertung()
    records = lade_records()
    antworten = lade_antworten(LAUF / "antworten.jsonl")
    gold = gold_index(A, records)
    arme = ARME if args.arm == "beide" else (args.arm,)
    liste = [f for arm in arme for f in faelle(A, records, antworten, gold, arm)]
    probe = {} if args.ohne_gegenprobe else gegenprobe(A, records, antworten, gold)
    zahlen = bericht(liste, probe, AUS / "vorzeichen_faelle.md", AUS / "vorzeichen_faelle.json")
    print(f"{zahlen['faelle']} Faelle: {zahlen['urteile']}", flush=True)
    print(f"ohne Goldzelle: {zahlen['ohne_goldzelle']}, Vorzeichen verloren: "
          f"{zahlen['vorzeichen_verloren']}", flush=True)
    for f in liste:
        kontext = f["beleg"]["kontext"][:60] if f["beleg"] else "-"
        print(f"  {f['record_id']:<26} {f['arm']} {f['feld']:<30} pred {f['vorhersage']:>10.4g} "
              f"gold {f['gold_naechster']!s:>8}  {f['urteil']:<26} {kontext}", flush=True)
    for arm, werte in probe.get("arme", {}).items():
        print(f"  {arm} FP vorher {werte['fp_vorher']} -> nachher {werte['fp_nachher']}", flush=True)
        print(f"  {arm} FN vorher {werte['fn_vorher']} -> nachher {werte['fn_nachher']}", flush=True)
        print(f"  {arm} Wechsel {probe['wechsel'][arm]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
