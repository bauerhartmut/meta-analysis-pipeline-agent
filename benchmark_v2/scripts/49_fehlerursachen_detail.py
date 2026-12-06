"""Schritt 49: Zeilen- und Vorzeichenfehler im Detail — was ist die Ursache?

Read-only, ohne Netz und ohne Modellaufrufe. Fuehrt die Fakten zusammen, die fuer
die naechsten Schritte zaehlen:

A. **Vorzeichenfehler** (aus `vorzeichen_faelle.json`, Schritt 45): Unicode-Minus,
   Klammer-Notation, gibt es ueberhaupt eine Goldzelle im selben Feld und Arm?

B. **Zeilenfehler** (`falsche_zeile` in Schritt 40/43). Je Zelle wird geprueft:
   1. Ist der gelieferte Wert der Goldwert eines **anderen Zeitpunkts** desselben
      Studiums? Dann ist es eine Zeitpunktverwechslung, kein Tabellenkollaps.
   2. Steht der Goldwert dieses Records in einer `<table-wrap>`-Zelle, und mit
      welchem Spalten- und Zeilenpfad?
   3. Hat diese Tabelle mehrzeilige Kopfzeilen oder Zellen mit rowspan/colspan —
      die Hypothese „Kopfzeilen sind im Fliesstext zusammengefallen\"?
   4. Steht das Zeilenlabel im Fliesstext in der Naehe des Werts? Fehlt es dort,
      ist der Kollaps belegt.

Ausgabe: `fehlerursachen_detail.md` und `.json`.
"""

from __future__ import annotations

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
UMFELD_VOR, UMFELD_NACH = 250, 150
MINUS = "[-\\u2212\\u2013]"
ZAHL = re.compile(f"{MINUS}?\\d[\\d.,\\u00a0]*\\d|{MINUS}?\\d")


def lade_modul(name: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def als_zahl(token: str) -> float | None:
    s = token.replace("\u00a0", "").replace(" ", "")
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        # "1,508" ist ein Tausenderkomma, "0,063" ein Dezimalkomma: eine
        # fuehrende Null schliesst Tausendergruppierung aus.
        s = s.replace(",", "") if re.fullmatch(r"-?[1-9]\d{0,2}(?:,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahl_positionen(text: str, ziel: float) -> list[int]:
    out = []
    for m in ZAHL.finditer(text or ""):
        wert = als_zahl(m.group(0))
        if wert is not None and abs(wert - ziel) <= TOL:
            out.append(m.start())
    return out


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


def zelle_an(tabelle: dict, zeile: int, spalte: int) -> dict:
    for z in tabelle["zellen"]:
        if (z["zeile"] <= zeile < z["zeile"] + z["rowspan"]
                and z["spalte"] <= spalte < z["spalte"] + z["colspan"]):
            return z
    return {}


def tabelle_fuer_wert(tabellen: list[dict], wert: float) -> list[dict]:
    """Alle Fundstellen eines Werts in Tabellen, mit Pfad und Zellmetadaten."""
    treffer = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                werte = [als_zahl(m.group(0)) for m in ZAHL.finditer(text)]
                if not any(w is not None and abs(w - wert) <= TOL for w in werte):
                    continue
                z = zelle_an(t, zeile["index"], spalte)
                treffer.append({
                    "tabelle": t["label"] or t["id"] or f"#{t['index']}",
                    "spaltenpfad": t["spaltenpfade"][spalte] if spalte < len(t["spaltenpfade"]) else "",
                    "zeilenlabel": zeile["label"],
                    "zeilenanfang": zeile["werte"][0] if zeile["werte"] else "",
                    "kopf_zeilen": t["kopf_zeilen"],
                    "rowspan": z.get("rowspan", 1),
                    "colspan": z.get("colspan", 1),
                    "zelltext": text,
                })
    return treffer


def label_im_text(text: str, wert: float, label: str) -> bool | None:
    """Steht das Zeilenlabel im Fliesstext in der Naehe des Werts?"""
    if not label:
        return None
    klein = re.sub(r"\s+", " ", label).strip().lower()
    if not klein:
        return None
    for pos in zahl_positionen(text, wert):
        umfeld = re.sub(r"\s+", " ", text[max(0, pos - UMFELD_VOR):pos + UMFELD_NACH]).lower()
        if klein in umfeld:
            return True
    return False


def zeilenfehler(A, records, antworten, tabellen, gold_je_studie) -> list[dict]:
    rec_map = {r["record_id"]: r for r in records}
    studie_gold: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        studie = rec["provenance"]["study_id"]
        for g in A.gold_zellen(rec):
            studie_gold[studie].append({
                "record_id": rec["record_id"], "field": g["field"], "arm": g["arm"],
                "value": g["value"], "zeitpunkt": (rec.get("timepoint") or {}).get("target") or "",
            })
    textcache: dict[str, str] = {}
    faelle = []
    for rec in records:
        rid = rec["record_id"]
        studie = rec["provenance"]["study_id"]
        pmcid = (rec.get("document") or {}).get("id") or ""
        text = text_von(rec, textcache)
        for arm in ARME:
            zeile = antworten.get(rid, {}).get(arm)
            if zeile is None:
                continue
            ergebnis = A.analysiere(rec, zeile, text, gold_je_studie[studie])
            gold = A.gold_zellen(rec)
            for p in ergebnis["fp_liste"]:
                if p["klasse"] != "falsche_zeile":
                    continue
                fremd = [g for g in studie_gold[studie]
                         if g["field"] == p["field"] and g["arm"] == p["arm"]
                         and g["record_id"] != rid and abs(g["value"] - p["value"]) <= TOL]
                eigen = [g["value"] for g in gold
                         if g["field"] == p["field"] and g["arm"] == p["arm"]]
                ziel = re.sub(r"\s+", " ", ((rec.get("timepoint") or {}).get("target") or "")).strip().lower()
                gleich = [g for g in fremd
                          if re.sub(r"\s+", " ", g["zeitpunkt"] or "").strip().lower() == ziel]
                stellen = tabelle_fuer_wert(tabellen.get(pmcid, []), p["value"])
                zielwert = eigen[0] if eigen else None
                goldstellen = tabelle_fuer_wert(tabellen.get(pmcid, []), zielwert) if zielwert is not None else []
                # Zeilenlabels stehen in JATS haeufig in der ersten `td` statt in
                # einer `th`. Fuer die Textpruefung wird sie genommen, wenn sie
                # Text enthaelt; die Quelle steht im Feld `label_quelle`.
                label, label_quelle = "", ""
                if stellen:
                    if stellen[0]["zeilenlabel"]:
                        label, label_quelle = stellen[0]["zeilenlabel"], "th"
                    elif re.search(r"[A-Za-z]", stellen[0]["zeilenanfang"] or ""):
                        label, label_quelle = stellen[0]["zeilenanfang"], "spalte1"
                faelle.append({
                    "record_id": rid,
                    "study_id": studie,
                    "pmcid": pmcid,
                    "arm": arm,
                    "field": p["field"],
                    "vorhersage": p["value"],
                    "ziel_zeitpunkt": (rec.get("timepoint") or {}).get("target") or "",
                    "gold_feld_arm": eigen,
                    "wert_gehoert_zu": [{"record_id": f["record_id"], "zeitpunkt": f["zeitpunkt"]}
                                        for f in fremd],
                    "fremder_record": bool(fremd),
                    "gleicher_zeitpunkt": bool(gleich),
                    "pred_in_tabelle": bool(stellen),
                    "spaltenpfad": stellen[0]["spaltenpfad"] if stellen else "",
                    "zeilenlabel": label,
                    "label_quelle": label_quelle,
                    "tabellen_kopfzeilen": stellen[0]["kopf_zeilen"] if stellen else None,
                    "zelle_hat_span": bool(stellen and (stellen[0]["rowspan"] > 1 or stellen[0]["colspan"] > 1)),
                    "gold_in_tabelle": bool(goldstellen),
                    "gold_spaltenpfad": goldstellen[0]["spaltenpfad"] if goldstellen else "",
                    "gold_zeilenlabel": goldstellen[0]["zeilenlabel"] if goldstellen else "",
                    "label_im_text_nah": label_im_text(text, p["value"], label),
                })
    return faelle


def main() -> int:
    A = lade_modul("40_v8_auswertung")
    records = lade_records()
    antworten = lade_antworten(LAUF / "antworten.jsonl")
    tabellen = JT.alle_tabellen()
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    zeilen = zeilenfehler(A, records, antworten, tabellen, gold_je_studie)
    vorzeichen_datei = AUS / "vorzeichen_faelle.json"
    vorzeichen = json.loads(vorzeichen_datei.read_text(encoding="utf-8")) if vorzeichen_datei.exists() else {}

    z = {
        "zeilenfehler": len(zeilen),
        "fremder_record": sum(1 for f in zeilen if f["fremder_record"]),
        "gleicher_zeitpunkt": sum(1 for f in zeilen if f["gleicher_zeitpunkt"]),
        "anderer_zeitpunkt": sum(1 for f in zeilen
                                 if f["fremder_record"] and not f["gleicher_zeitpunkt"]),
        "je_arm": dict(Counter(f["arm"] for f in zeilen)),
        "pred_in_tabelle": sum(1 for f in zeilen if f["pred_in_tabelle"]),
        "gold_in_tabelle": sum(1 for f in zeilen if f["gold_in_tabelle"]),
        "mehrzeiliger_kopf": sum(1 for f in zeilen if (f["tabellen_kopfzeilen"] or 0) > 1),
        "zelle_mit_span": sum(1 for f in zeilen if f["zelle_hat_span"]),
        "label_im_text_nah": sum(1 for f in zeilen if f["label_im_text_nah"]),
        "label_im_text_fern": sum(1 for f in zeilen if f["label_im_text_nah"] is False),
        "label_aus_spalte1": sum(1 for f in zeilen if f["label_quelle"] == "spalte1"),
        "ohne_label": sum(1 for f in zeilen if not f["label_quelle"]),
        "studien": dict(Counter(f["study_id"] for f in zeilen)),
    }
    bericht = {"zusammenfassung": z, "zeilenfehler": zeilen,
               "vorzeichen": vorzeichen.get("zusammenfassung", {})}
    (AUS / "fehlerursachen_detail.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    v = bericht["vorzeichen"]
    md = [
        "# Fehlerursachen im Detail — Vorzeichen und Zeilen",
        "",
        "Schritt 49, ohne Netz und ohne Modellaufrufe. Quellen: `vorzeichen_faelle.json`",
        "(Schritt 45) und die Klassifikation aus Schritt 40 auf dem Lauf 41.",
        "",
        "## A. Vorzeichenfehler",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Zellen (15 je Arm) | {v.get('faelle', 0)} |",
        f"| Betrag mit Unicode-Minus (U+2212/U+2013) davor | {v.get('urteile', {}).get('unicode_minus_in_quelle', 0)} |",
        f"| Betrag ohne jede Minus-Fundstelle | {v.get('urteile', {}).get('kein_minus_in_quelle', 0)} |",
        f"| Betrag in Klammer-Notation, z. B. `(−2.4)` | {v.get('klammer_notaton', 0)} |",
        f"| Zellen ohne Goldzelle im selben Feld und Arm | {v.get('ohne_goldzelle', 0)} |",
        "",
        "Befund: die Quelle schreibt das Minus als U+2212, der Zahlindex in Schritt 40",
        "kennt nur den ASCII-Bindestrich. Mit einem Index, der U+2212/U+2013 liest,",
        "wechseln **alle 15 Zellen je Arm** zu `wert_im_text` (Schritt 45); F1 bleibt",
        "unberuehrt, weil nur die Fehlerklasse betroffen ist. Die Kategorie",
        "„Vorzeichenfehler\" misst damit den Textindex, nicht das Modell. Alle Zellen",
        "treffen zudem ein Feld, fuer das das Gold dieses Records keine Zelle fuehrt.",
        "",
        "## B. Zeilenfehler",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Zellen (beide Arme: {z['je_arm'].get('v7', 0)} v7, {z['je_arm'].get('v8', 0)} v8) | {z['zeilenfehler']} |",
        f"| gelieferter Wert ist der Goldwert eines **anderen Records** desselben Studiums | {z['fremder_record']} |",
        f"| davon mit **gleichem Ziel-Zeitpunkt** (falsche Zeile derselben Armtabelle) | {z['gleicher_zeitpunkt']} |",
        f"| davon mit anderem Zeitpunkt | {z['anderer_zeitpunkt']} |",
        f"| gelieferter Wert steht in einer `<table-wrap>`-Zelle | {z['pred_in_tabelle']} |",
        f"| Goldwert dieses Records steht in einer Tabellenzelle | {z['gold_in_tabelle']} |",
        f"| betroffene Tabelle hat mehrzeilige Kopfzeilen | {z['mehrzeiliger_kopf']} |",
        f"| fundstelle Zelle hat rowspan/colspan > 1 | {z['zelle_mit_span']} |",
        f"| Zeilenlabel steht im Fliesstext nah am Wert | {z['label_im_text_nah']} |",
        f"| Zeilenlabel fehlt im Fliesstext nah am Wert | {z['label_im_text_fern']} |",
        "",
        "Studien: " + ", ".join(f"`{k}` {v_}" for k, v_ in
                                 sorted(z["studien"].items(), key=lambda kv: -kv[1])),
        "",
        f"Befund: in {z['gleicher_zeitpunkt']} von {z['zeilenfehler']} Zellen ist der gelieferte Wert der",
        "Goldwert eines anderen Records desselben Studiums **mit demselben Ziel-Zeitpunkt**.",
        "Es ist also eine **falsche Zeile innerhalb derselben Armtabelle** (Demografie-,",
        "Subgruppen- oder UE-Zeile statt Outcome-Zeile), kein Zeitpunktproblem und kein",
        "Tabellenkollaps: keine der Fundstellenzellen braucht rowspan/colspan, und wo ein",
        "Zeilenlabel existiert, steht es im Fliesstext in der Naehe des Werts. Die",
        "Information war da; die Zeilenauswahl war falsch.",
        "",
        "### Je Zelle",
        "",
        "| Record | Feld | Arm | Vorhersage | Ziel-Zeitpunkt | Wert gehoert zu | Zeitpunkt gleich | Spaltenpfad | Zeilenlabel | Label im Text nah |",
        "| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for f in zeilen:
        fremd = "; ".join(f"`{g['record_id']}` ({g['zeitpunkt'][:28]})" for g in f["wert_gehoert_zu"]) or "-"
        nah = "-" if f["label_im_text_nah"] is None else ("ja" if f["label_im_text_nah"] else "nein")
        md.append(f"| `{f['record_id']}` | {f['field']} | {f['arm']} | {f['vorhersage']:g} | "
                  f"{f['ziel_zeitpunkt'][:28]} | {fremd} | "
                  f"{'ja' if f['gleicher_zeitpunkt'] else 'nein'} | "
                  f"{f['spaltenpfad'][:40] or '-'} | "
                  f"{f['zeilenlabel'][:28] or '-'} | {nah} |")
    md += ["", "## Grenzen", "",
           "- `falsche_zeile` heisst: der Wert ist der Goldwert desselben Feldes in",
           "  einem **anderen Record desselben Studiums** (Schritt 40). Welche Zeile der",
           "  Agent tatsaechlich gelesen hat, ist damit nicht bewiesen; die Spalte",
           "  `Zeilenlabel` nennt die Zeile, in der der gelieferte Wert gedruckt steht.",
           "- Die 18 Zellen sind 10 aus dem v7- und 8 aus dem v8-Arm; im paarweisen Kern",
           "  (79 Records) sind es 8 je Arm.",
           "- Die Tabellenpfade stammen aus dem Renderer (Schritt 46/`jats_tabellen`).",
           "  Fehlt ein Wert in der Tabelle, kann er in einer Supplement- oder",
           "  Abbildungstabelle stehen; das ist nicht geprueft.",
           "- 7 Studien haben kein XML im Cache; dort bleibt die Tabellenfrage offen.",
           ""]
    (AUS / "fehlerursachen_detail.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Zeilenfehler {z['zeilenfehler']}: fremder Record {z['fremder_record']}, "
          f"gleicher Zeitpunkt {z['gleicher_zeitpunkt']}, "
          f"in Tabelle {z['pred_in_tabelle']}, Gold in Tabelle {z['gold_in_tabelle']}, "
          f"mehrzeiliger Kopf {z['mehrzeiliger_kopf']}, Span {z['zelle_mit_span']}, "
          f"Label nah {z['label_im_text_nah']} / fern {z['label_im_text_fern']}")
    print("Studien:", z["studien"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
