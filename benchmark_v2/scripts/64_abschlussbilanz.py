"""Schritt 64: Abschlussbilanz ueber alle 79 Kern-Records (57 XML + 22 PDF).

Drei Kohorten, eine Methode:

- `xml_z`   — 57 Kern-Records mit JATS-XML, Antworten aus `run_ziel_felder`
              (Ziel-Felder im Prompt), nachtraeglich Ziel-Filter + Gatekeeper.
- `pdf_neu` — 22 Kern-Records ohne XML, Antworten aus `run_pdf_eingabe`
              (strukturierte PDF-Eingabe), dieselbe Nachbearbeitung.
- `pdf_v8`  — dieselben 22 Records aus `run_190` (Volltext-Monolith, Arm v8):
              einmal **roh** wie gelaufen und einmal mit Ziel-Filter + Gatekeeper,
              damit der Vergleich nicht Eingabe und Nachbearbeitung vermischt.

Die Gesamtbilanz ist die Summe `xml_z + pdf_neu`, einmal roh ueber alle 79 und
einmal adjudiziert ohne die 6 Paper-Mismatch-Records aus Stufe 4
(`adjudikation_6_records.json`, `ausgeschlossen`).

Kontrollzahl: `summiere(xml_z)` muss die veroeffentlichten 194/8/22 aus
`ziel_felder_auswertung.json` reproduzieren; sonst bricht das Skript ab.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import evidenz as EV  # noqa: E402
import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402
import pdf_eingabe as P  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF_XML = ROOT / "experiments" / "v8" / "run_ziel_felder"
LAUF_PDF = ROOT / "experiments" / "v8" / "run_pdf_eingabe"
LAUF_BASE = ROOT / "experiments" / "v8" / "run_190"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = _modul("auswertung40", "40_v8_auswertung.py")
M59 = _modul("auswertung59", "59_ziel_felder_auswertung.py")
AB52 = _modul("ab52", "52_ab_lauf.py")


def lade_antworten(pfad: Path, arm: str | None = None) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not pfad.is_file():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        if arm and d.get("arm") != arm:
            continue
        if str(d.get("content") or "").strip():
            out[str(d["record_id"])] = d
    return out


def bewerte(rec: dict, zeile: dict | None, tabellen: list[dict], modus: str,
            gj: list[tuple[str, str, float]], text: str) -> dict:
    """Ein Record in einem Stand: `roh` oder `ziel` (Filter + Gatekeeper)."""
    if zeile is None:
        return A.analysiere(rec, None, text, gj)
    if modus == "roh":
        return A.analysiere(rec, zeile, text, gj)
    zellen, _fehler = EV.parse_zellen(zeile.get("content") or "")
    auftrag = JE.ziel_felder(rec, "auftrag")
    ziel_zellen = JE.nur_ziel_felder(zellen, auftrag)
    behalten, gruende = EV.filtere(ziel_zellen, tabellen)
    ergebnis = A.analysiere(rec, {"predicted": {"cells": behalten}}, text, gj)
    ergebnis["gatekeeper"] = dict(gruende)
    ergebnis["zellen_roh"] = len(zellen)
    ergebnis["zellen_mit_herkunft"] = sum(1 for z in zellen if EV.hat_herkunft(z))
    ergebnis["zellen_nach_filter"] = len(ziel_zellen)
    # Abgelehnte Zellen mit Grund: sie sind die Ursache eines Teils der FN und
    # im Bericht einzeln zu nennen, nicht nur als Zahl.
    abgelehnt = []
    for z in ziel_zellen:
        ok, grund, _wert = EV.pruefe(z, tabellen)
        if not ok:
            abgelehnt.append({"field": z["field"], "arm": z["arm"], "value": z["value"],
                              "grund": grund,
                              "quelle": str(z.get("source_table_id") or ""),
                              "zitat": str(z.get("verbatim_quote") or "")[:80]})
    ergebnis["abgelehnt"] = abgelehnt
    return ergebnis


def kohorte(records: list[dict], antworten: dict[str, dict], modus: str,
            tabellen_je_record, text_je_record,
            gold_je_studie) -> tuple[dict[str, dict], list[str]]:
    je: dict[str, dict] = {}
    fehlend: list[str] = []
    for rec in records:
        rid = rec["record_id"]
        if rid not in antworten:
            fehlend.append(rid)
        je[rid] = bewerte(rec, antworten.get(rid), tabellen_je_record(rec), modus,
                          gold_je_studie[rec["provenance"]["study_id"]],
                          text_je_record(rec))
    return je, fehlend


def kurz(w: dict) -> dict:
    return {k: w[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}


def zeile_md(name: str, w: dict, records: int) -> str:
    return (f"| {name} | {records} | {w['tp']} | {w['fp']} | {w['fn']} | "
            f"{w['precision']:.4f} | {w['recall']:.4f} | {w['f1']:.4f} |")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    kern_ids = set(json.loads((AUS / "paarweise_kern.json")
                              .read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    records = [r for r in AB52.lade_records() if r["record_id"] in kern_ids]
    xml_records = [r for r in records if (r.get("document") or {}).get("id") in xml]
    pdf_records = [r for r in records if (r.get("document") or {}).get("id") not in xml]

    adjudikation = json.loads((AUS / "adjudikation_6_records.json").read_text(encoding="utf-8"))
    ausgeschlossen = set(adjudikation["ausgeschlossen"])
    valid_xml = set(adjudikation["valid_kern_records"])

    gold_je_studie: dict[str, list[tuple[str, str, float]]] = {}
    for rec in records:
        gold_je_studie[rec["provenance"]["study_id"]] = [
            (g["field"], g["arm"], g["value"]) for g in A.gold_zellen(rec)]

    textcache: dict[str, str] = {}
    jt_tabellen = JT.alle_tabellen()
    pdf_tabellen: dict[str, list[dict]] = {}

    def text_je_record(rec: dict) -> str:
        return AB52.text_von(rec, textcache)

    def tabellen_xml(rec: dict) -> list[dict]:
        return jt_tabellen.get((rec.get("document") or {}).get("id") or "", [])

    def tabellen_pdf(rec: dict) -> list[dict]:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in pdf_tabellen:
            pdf_tabellen[pmcid] = P.tabellen_aus_text(text_je_record(rec))
        return pdf_tabellen[pmcid]

    antworten_xml = lade_antworten(LAUF_XML / "antworten.jsonl")
    antworten_pdf = lade_antworten(LAUF_PDF / "antworten.jsonl")
    antworten_v8 = lade_antworten(LAUF_BASE / "antworten.jsonl", arm="v8")

    xml_z, fehlt_xml = kohorte(xml_records, antworten_xml, "ziel", tabellen_xml,
                               text_je_record, gold_je_studie)
    pdf_neu, fehlt_pdf = kohorte(pdf_records, antworten_pdf, "ziel", tabellen_pdf,
                                 text_je_record, gold_je_studie)
    pdf_v8_roh, fehlt_v8 = kohorte(pdf_records, antworten_v8, "roh", tabellen_pdf,
                                   text_je_record, gold_je_studie)

    # Kontrollzahl gegen den veroeffentlichten XML-Stand.
    xml_stand = M59.A.summiere(xml_z)
    veroeffentlicht = json.loads((AUS / "ziel_felder_auswertung.json")
                                 .read_text(encoding="utf-8"))["arme"]["Z"]
    kontrolle_ok = all(xml_stand[k] == veroeffentlicht[k] for k in ("tp", "fp", "fn"))
    if not kontrolle_ok:
        print(f"ABBRUCH: XML-Stand weicht ab: {kurz(xml_stand)} gegen {veroeffentlicht}")
        return 2

    alle79 = {**xml_z, **pdf_neu}
    adv73 = {k: v for k, v in alle79.items() if k not in ausgeschlossen}
    staende = {
        "xml_z": (xml_z, len(xml_records), "57 XML-Records, Ziel-Felder + Gatekeeper"),
        "pdf_v8_roh": (pdf_v8_roh, len(pdf_records), "22 PDF-Records, v8-Volltext roh"),
        "pdf_neu": (pdf_neu, len(pdf_records), "22 PDF-Records, PDF-Eingabe + Ziel-Felder + Gatekeeper"),
        "alle79": (alle79, len(alle79), "79 Kern-Records (57 XML + 22 PDF), eine Methode"),
        "adv73": (adv73, len(adv73), "73 Kern-Records (ohne 6 Paper-Mismatch)"),
    }
    summen = {name: M59.A.summiere(je) for name, (je, _n, _t) in staende.items()}

    # Zellmatrix und exakter McNemar: PDF-Eingabe gegen den v8-Stand derselben
    # Records, gleiche Nachbearbeitung, damit nur die Eingabe verglichen wird.
    matrix = Counter()
    for rid in [r["record_id"] for r in pdf_records]:
        for alt, neu in zip(pdf_v8_roh[rid]["gold_klasse"], pdf_neu[rid]["gold_klasse"]):
            ha, hn = alt == "richtig", neu == "richtig"
            matrix["beide" if ha and hn else "nur_alt" if ha else "nur_neu" if hn else "keiner"] += 1
    p_wert = M59.mcnemar_exakt(matrix["nur_alt"], matrix["nur_neu"])

    def listen(je: dict[str, dict], ids: list[str]) -> tuple[list[dict], list[dict]]:
        fp_liste, fn_liste = [], []
        for rid in ids:
            for p in je[rid]["fp_liste"]:
                fp_liste.append({"record_id": rid, "feld": p["field"], "arm": p["arm"],
                                 "wert": p["value"], "klasse": p["klasse"]})
            for g, klasse in zip(je[rid]["gold"], je[rid]["gold_klasse"]):
                if klasse != "richtig":
                    fn_liste.append({"record_id": rid, "feld": g["field"], "arm": g["arm"],
                                     "gold": g["value"], "klasse": klasse})
        return fp_liste, fn_liste

    pdf_ids = [r["record_id"] for r in pdf_records]
    fp_pdf, fn_pdf = listen(pdf_neu, pdf_ids)
    fp_79, fn_79 = listen(alle79, list(alle79))
    fp_73, fn_73 = listen(adv73, list(adv73))
    klassen_pdf = Counter(f["klasse"] for f in fn_pdf)
    klassen_fp_pdf = Counter(f["klasse"] for f in fp_pdf)
    gatekeeper_pdf = Counter()
    zellen_pdf = Counter()
    for rid in pdf_ids:
        gatekeeper_pdf.update(pdf_neu[rid].get("gatekeeper") or {})
        zellen_pdf["roh"] += pdf_neu[rid].get("zellen_roh") or 0
        zellen_pdf["mit_herkunft"] += pdf_neu[rid].get("zellen_mit_herkunft") or 0
        zellen_pdf["nach_zielfilter"] += pdf_neu[rid].get("zellen_nach_filter") or 0
    abgelehnt_pdf = [dict(a, record_id=rid) for rid in pdf_ids
                     for a in (pdf_neu[rid].get("abgelehnt") or [])]
    # Der v8-Lauf hatte keine Belegpflicht: seine Zellen tragen keine Herkunft.
    # Ein nachtraeglicher Gatekeeper wuerde dort alles verwerfen, deshalb ist
    # dieser Stand **kein** methodengleicher Vergleich und steht nicht in der
    # Bilanz — die Zahl wird zur Begruendung ausgewiesen.
    v8_herkunft = Counter()
    for rid in pdf_ids:
        if rid not in antworten_v8:
            continue
        zellen, _f = EV.parse_zellen(antworten_v8[rid].get("content") or "")
        v8_herkunft["zellen"] += len(zellen)
        v8_herkunft["mit_herkunft"] += sum(1 for z in zellen if EV.hat_herkunft(z))
    arithmetik79 = M59.ziel_fuer_f1(summen["alle79"]["tp"], summen["alle79"]["fp"],
                                    summen["alle79"]["fn"])
    arithmetik73 = M59.ziel_fuer_f1(summen["adv73"]["tp"], summen["adv73"]["fp"],
                                    summen["adv73"]["fn"])

    def fehlt_text(name: str) -> str:
        """Zusatztreffer bis F1 > 0,95; FN vor der Rechnung, nicht danach."""
        w, a = summen[name], (arithmetik79 if name == "alle79" else arithmetik73)
        if a["zusatz_tp"] is None:
            return f"- {name}: mit {w['fp']} FP ist F1 > 0,95 nicht erreichbar."
        if a["zusatz_tp"] == 0:
            return (f"- {name}: bereits ueber 0,95 (F1 {w['f1']:.4f} bei {w['tp']} TP, "
                    f"{w['fp']} FP, {w['fn']} FN) — kein Zusatztreffer noetig.")
        return (f"- {name}: bei {w['fp']} FP und {w['fn']} FN fehlen "
                f"**{a['zusatz_tp']} zusaetzliche Treffer** (dann {a['tp']} TP, "
                f"{a['fp']} FP, {a['fn']} FN, F1 {a['f1']:.4f}).")
    lauf_bericht = {}
    if (LAUF_PDF / "lauf_bericht.json").is_file():
        lauf_bericht = json.loads((LAUF_PDF / "lauf_bericht.json").read_text(encoding="utf-8"))

    je_record_pdf = []
    for rid in pdf_ids:
        rec = next(r for r in pdf_records if r["record_id"] == rid)
        je_record_pdf.append({
            "record_id": rid, "pmcid": (rec.get("document") or {}).get("id"),
            "gold": len(pdf_neu[rid]["gold"]),
            "tp": pdf_neu[rid]["tp"], "fp": pdf_neu[rid]["fp"], "fn": pdf_neu[rid]["fn"],
            "tp_v8": pdf_v8_roh[rid]["tp"], "fp_v8": pdf_v8_roh[rid]["fp"],
            "fn_v8": pdf_v8_roh[rid]["fn"],
            "gatekeeper": pdf_neu[rid].get("gatekeeper") or {},
        })

    gewonnen = [r for r in je_record_pdf if r["tp"] > r["tp_v8"]]
    verloren = [r for r in je_record_pdf if r["tp"] < r["tp_v8"]]

    bericht = {
        "bewegungen": {
            "gewonnen": [{"record_id": r["record_id"], "tp_neu": r["tp"], "tp_v8": r["tp_v8"]}
                         for r in gewonnen],
            "verloren": [{"record_id": r["record_id"], "tp_neu": r["tp"], "tp_v8": r["tp_v8"]}
                         for r in verloren],
        },
        "kern_records": len(kern_ids),
        "xml_records": len(xml_records), "pdf_records": len(pdf_records),
        "valid_xml_records": len(valid_xml), "ausgeschlossen": sorted(ausgeschlossen),
        "kontrolle_xml": kurz(xml_stand),
        "staende": {name: kurz(summen[name]) for name in staende},
        "records_je_stand": {name: n for name, (_je, n, _t) in staende.items()},
        "matrix_pdf": dict(matrix), "mcnemar_p": round(p_wert, 6),
        "fehlend": {"xml": fehlt_xml, "pdf": fehlt_pdf, "v8": fehlt_v8},
        "gatekeeper_pdf": dict(gatekeeper_pdf),
        "zellen_pdf": dict(zellen_pdf),
        "zugesendete_zellen": sum(pdf_neu[rid].get("zellen_roh") or 0 for rid in pdf_ids),
        "abgelehnt_pdf": abgelehnt_pdf,
        "v8_herkunft": dict(v8_herkunft),
        "klassen_fn_pdf": dict(klassen_pdf), "klassen_fp_pdf": dict(klassen_fp_pdf),
        "arithmetik_79": arithmetik79, "arithmetik_73": arithmetik73,
        "lauf_bericht": lauf_bericht,
        "je_record_pdf": je_record_pdf,
        "fp_pdf": fp_pdf, "fn_pdf": fn_pdf,
        "fp_79": fp_79, "fn_79": fn_79, "fp_73": fp_73, "fn_73": fn_73,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "abschlussbilanz_79.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    s = summen
    md = [
        "# Abschlussbilanz — 79 Kern-Records (57 XML + 22 PDF)",
        "",
        "Erzeugt von `64_abschlussbilanz.py` aus den vorhandenen Antworten; kein Netz,",
        "keine neuen Modellaufrufe. Alle Staende laufen durch denselben Scorer",
        "(`40_v8_auswertung.analysiere`), die Staende mit Nachbearbeitung zusaetzlich",
        "durch `jats_eingabe.nur_ziel_felder` und `evidenz.filtere`.",
        "",
        "## Der Lauf hinter den 22 PDF-Records",
        "",
        f"- Records / Aufrufe: **{len(pdf_records)}** / {lauf_bericht.get('auftraege', '—')} "
        f"(`--workers 1`, `reasoning_effort: low`)",
        f"- Versuche insgesamt: {lauf_bericht.get('versuche', '—')}, "
        f"Dauer {lauf_bericht.get('dauer_s', '—')} s, Exit {lauf_bericht.get('exit_code', '—')}",
        f"- Zustaende: {lauf_bericht.get('zaehler', '—')}",
        f"- Fehlende Antworten: XML {len(fehlt_xml)}, PDF {len(fehlt_pdf)}, "
        f"PDF-Baseline {len(fehlt_v8)}",
        "",
        "## Die 22 PDF-Records: zwei Staende",
        "",
        "| Stand | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile_md("v8-Volltext roh (bisheriger Stand)", s["pdf_v8_roh"], len(pdf_records)),
        zeile_md("PDF-Eingabe + Ziel-Felder + Gatekeeper", s["pdf_neu"], len(pdf_records)),
        "",
        f"Differenz: **{s['pdf_neu']['f1'] - s['pdf_v8_roh']['f1']:+.4f}** F1 "
        f"(Zellmatrix {dict(matrix)}, exakter McNemar p = {p_wert:.4f}).",
        "",
        "Der Saldo verdeckt zwei Bewegungen in Gegenrichtung:",
        "",
        *[f"- gewonnen: `{r['record_id'][-8:]}` ({r['pmcid']}) {r['tp_v8']} -> {r['tp']} TP"
          for r in gewonnen],
        *[f"- verloren: `{r['record_id'][-8:]}` ({r['pmcid']}) {r['tp_v8']} -> {r['tp']} TP"
          for r in verloren],
        "",
        (f"Bei {len(pdf_ids)} Records und p = {p_wert:.2f} ist der Unterschied nicht "
         "signifikant; er ist eine Richtungsangabe, kein Nachweis."),
        "",
        f"Der v8-Stand laesst sich **nicht** nachtraeglich filtern: seine "
        f"{v8_herkunft['zellen']} Zellen tragen **{v8_herkunft['mit_herkunft']}** Belege, "
        "weil sein Prompt keine Belegpflicht hatte. Ein Gatekeeper darauf wuerde jede "
        "Zelle verwerfen (0 TP), deshalb steht dieser Stand nicht in der Bilanz; er "
        "ist ein Vorher/Nachher-Vergleich der ganzen Kette (Eingabe, Ziel-Felder,",
        "Belegpflicht), kein Ein-Faktor-Experiment.",
        "",
        "## Gesamtbilanz",
        "",
        "| Stand | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile_md("57 XML-Records (Kontrolle)", s["xml_z"], len(xml_records)),
        zeile_md("22 PDF-Records", s["pdf_neu"], len(pdf_records)),
        zeile_md("**79 Kern-Records roh**", s["alle79"], len(alle79)),
        zeile_md("**73 Kern-Records adjudiziert**", s["adv73"], len(adv73)),
        "",
        f"Adjudiziert heisst: ohne die 6 Records mit nachgewiesenem Paper-Mismatch aus",
        f"Stufe 4 (`{'`, `'.join(sorted(ausgeschlossen))}`), Gold unveraendert.",
        f"Die 57 XML-Records reproduzieren dabei exakt den veroeffentlichten Stand",
        f"(TP {xml_stand['tp']}, FP {xml_stand['fp']}, FN {xml_stand['fn']}) — "
        "die Kontrollzahl stimmt.",
        "",
        "## Was zu F1 > 0,95 fehlt",
        "",
        fehlt_text("alle79"),
        fehlt_text("adv73"),
        "",
        "## Die 22 PDF-Records einzeln",
        "",
        "| Record | PMCID | Gold | TP | FP | FN | TP v8 | FP v8 | FN v8 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[f"| `{r['record_id'][-8:]}` | {r['pmcid']} | {r['gold']} | {r['tp']} | {r['fp']} | "
          f"{r['fn']} | {r['tp_v8']} | {r['fp_v8']} | {r['fn_v8']} |" for r in je_record_pdf],
        "",
        f"Zellen des Laufs: {zellen_pdf['roh']} zugesendet, "
        f"{zellen_pdf['mit_herkunft']} mit vollstaendiger Herkunft, "
        f"{zellen_pdf['nach_zielfilter']} nach dem Ziel-Filter, "
        f"{gatekeeper_pdf.get('behalten', 0)} vom Gatekeeper behalten "
        f"({dict(gatekeeper_pdf)}).",
        "",
        "### Vom Gatekeeper verworfene Zellen",
        "",
        "| Record | Feld | Arm | Wert | Grund | Quelle | Zitat |",
        "| --- | --- | --- | ---: | --- | --- | --- |",
        *[f"| `{a['record_id'][-8:]}` | {a['field']} | {a['arm']} | {a['value']:g} | "
          f"{a['grund']} | `{a['quelle']}` | `{a['zitat']}` |" for a in abgelehnt_pdf],
        "",
        "### Verbleibende FP (PDF-Eingabe)",
        "",
        "| Record | Feld | Arm | Wert | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{p['record_id'][-8:]}` | {p['feld']} | {p['arm']} | {p['wert']:g} | `{p['klasse']}` |"
          for p in fp_pdf],
        "",
        "### Verbleibende FN (PDF-Eingabe)",
        "",
        "| Record | Feld | Arm | Gold | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{f['record_id'][-8:]}` | {f['feld']} | {f['arm']} | {f['gold']:g} | `{f['klasse']}` |"
          for f in fn_pdf],
        "",
        f"FN-Klassen: {dict(klassen_pdf)}. FP-Klassen: {dict(klassen_fp_pdf)}.",
        "",
        "### Verbleibende FN der Gesamtbilanz (79)",
        "",
        "| Record | Feld | Arm | Gold | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{f['record_id'][-8:]}` | {f['feld']} | {f['arm']} | {f['gold']:g} | `{f['klasse']}` |"
          for f in fn_79],
        "",
        "### Verbleibende FP der Gesamtbilanz (79)",
        "",
        "| Record | Feld | Arm | Wert | Klasse |",
        "| --- | --- | --- | ---: | --- |",
        *[f"| `{p['record_id'][-8:]}` | {p['feld']} | {p['arm']} | {p['wert']:g} | `{p['klasse']}` |"
          for p in fp_79],
        "",
        "## Grenzen",
        "",
        "- Die 22 PDF-Records sind mit `run_190` verglichen, dem einzigen Lauf, der",
        "  sie vorher beantwortet hat; ein A/B-Lauf auf denselben Records existiert",
        "  nicht, deshalb ist der Vergleich ein Vorher/Nachher, kein Experiment.",
        "- Der Ziel-Feldsatz stammt aus den Feldnamen des Auftrags, nie aus Werten.",
        "- Der Gatekeeper prueft die Herkunft, nicht die fachliche Richtigkeit.",
        "- Die Adjudikation entfernt 6 Records aus dem Nenner; sie ist eine",
        "  ausgewiesene Referenzliste, kein neuer Split und keine Gold-Aenderung.",
        "",
    ]
    (out / "abschlussbilanz_79.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    for name in ("xml_z", "pdf_v8_roh", "pdf_neu", "alle79", "adv73"):
        w = s[name]
        print(f"  {name:12s} n={staende[name][1]:3d} TP {w['tp']:3d} FP {w['fp']:3d} "
              f"FN {w['fn']:3d} P {w['precision']:.4f} R {w['recall']:.4f} F1 {w['f1']:.4f}")
    print(f"  Matrix PDF {dict(matrix)} | McNemar p {p_wert:.4f}")
    print(f"  Gatekeeper PDF {dict(gatekeeper_pdf)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
