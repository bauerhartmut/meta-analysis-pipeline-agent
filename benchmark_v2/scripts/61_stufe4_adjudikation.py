"""Stufe 4: Adjudikations-Protokoll fuer die defekten Benchmark-Records.

Sechs Records des 57er-Kerns fragen Goldwerte ab, die im verlinkten Paper nicht
gedruckt sind (Papier-Mismatch). Dieser Schritt belegt das je Record read-only
und legt ein bereinigtes 51er-Kern-Set als **Referenz** an; die Gold-Dateien
bleiben unveraendert. `de9c5218` bleibt im Kern: seine Goldwerte stehen im
Spaltenkopf, der Gatekeeper akzeptiert sie — der Record ist loesbar.

Ein siebter Record mit derselben Signatur (`06a5575e`) liegt **ausserhalb** des
Kerns im 95er-Set. Er wird nach demselben Protokoll dokumentiert, zaehlt aber
in keiner Messung dieses Dokuments mit.

Kein Netz, keine Modellaufrufe; die Modellantworten kommen aus
`experiments/v8/run_ziel_felder` (Kern) und `experiments/v8/run_190`
(kern-externer Record).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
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

AUS = ROOT / "audits" / "goldluecken_20261205"
ZIEL = ROOT / "experiments" / "v8" / "run_ziel_felder"


def lade_modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = lade_modul("auswertung40", "40_v8_auswertung.py")
AB52 = lade_modul("ab52", "52_ab_lauf.py")

# Die sechs Records mit Papier-Mismatch (Beleg siehe `befund` je Record).
AUSSCHLUSS = {
    "bmv2:f236cfd3081df6a7": ("ausschliessen_wegen_paper_mismatch",
                              "Intervention nennt den IFN-β-Arm, das Paper (PMC5433345) ist die "
                              "GA-Add-on-Studie; Gold-N 38 steht dort an keiner Stelle als N."),
    "bmv2:e37c812f841e8089": ("ausschliessen_wegen_paper_mismatch",
                              "Gold-N 37 ist im Paper nur die Placebo-Extensionsspalte "
                              "(`Placebo + GA > 24-week extension (n = 37)`), nicht der "
                              "IFN-β-Arm des Records."),
    "bmv2:7904803d6f0bff0a": ("ausschliessen_wegen_paper_mismatch",
                              "Wie `081df6a7`: IFN-β-Arm gegen GA-Paper, Gold-N 38 nicht gedruckt."),
    "bmv2:e7112d51af549414": ("ausschliessen_wegen_paper_mismatch",
                              "Wie `841e8089`: Gold-N 37 ist die Placebo-Extension, nicht der "
                              "IFN-β-Arm."),
    "bmv2:af343be1284ddecb": ("ausschliessen_wegen_paper_mismatch",
                              "Ziel-Outcome `peripheral neuropathy` kommt im Volltext 0-mal vor; "
                              "das Paper berichtet diesen AE nicht."),
    "bmv2:8ed5e4bc61bfffb0": ("ausschliessen_wegen_paper_mismatch",
                              "Gold paart Teilnehmer-N (75/39) mit Episoden-Nennern (59/151, "
                              "33/89); keine Datenzeile enthaelt ein Goldpaar."),
}
# Ausserhalb des 79er-Kerns, aber dieselbe Signatur: dokumentiert, ohne Messwirkung.
AUSSERHALB = {
    "bmv2:83e6365d06a5575e": (
        "dokumentiert_ausserhalb_kern",
        "Wie `081df6a7`: die Intervention nennt den IFN-β-Arm, das Paper (PMC5433345) "
        "ist die GA-Add-on-Studie. Gold-N 38 steht in 0 Spaltenpfaden und 0 "
        "Bruchangaben; das Modell liest folgerichtig den GA-Arm, den das Paper druckt."),
}
DE9 = "bmv2:5aa94f6ede9c5218"
TEXT_PFAD = REPO / "benchmark_v2" / "runs" / "bm_v2_20261205_glm" / "texts"


def text_von(pmcid: str) -> str:
    p = TEXT_PFAD / f"{pmcid}.txt"
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def antworten() -> dict[str, dict]:
    pfad = ZIEL / "antworten.jsonl"
    if not pfad.is_file():
        return {}
    out = {}
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        satz = json.loads(zeile)
        out[satz["record_id"]] = satz
    return out


def antworten_extern(rids: set[str]) -> dict[str, dict]:
    """Antworten der kern-externen Records: `run_190`, Arm v8, nicht-leerer Inhalt."""
    pfad = ROOT / "experiments" / "v8" / "run_190" / "antworten.jsonl"
    out: dict[str, dict] = {}
    if not pfad.is_file():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        satz = json.loads(zeile)
        if (satz.get("record_id") in rids and satz.get("arm") == "v8"
                and (satz.get("content") or "").strip()):
            out[satz["record_id"]] = satz
    return out


def zaehle(text: str, muster: str) -> int:
    return len(re.findall(muster, text, re.IGNORECASE))


def befund(rid: str, rec: dict, tabellen: list[dict], text: str) -> dict:
    """Read-only-Beleg je Record: was im Paper steht und was der Record will."""
    gold = {c["field"]: c["value"] for c in rec["gold"]["cells"]}
    n_werte = [c["value"] for c in rec["gold"]["cells"] if c["field"].endswith("group_size")]
    spalten = [p for t in tabellen for p in (t.get("spaltenpfade") or [])]
    daten = {
        "ifn_erwaehnungen": zaehle(text, r"IFN[-\u2011\u2013]?\s*[βb]"),
        "ifn_spalten": [s for s in spalten if "IFN" in s or "IFN" in s.upper()][:3],
        "peripheral_neuropathy": zaehle(text, r"peripheral\s+neuropathy"),
        "neuropathy": zaehle(text, r"neuropathy"),
        "gold_n_in_spalte": {f"{w:g}": [s for s in spalten if re.search(rf"\(n\s*=\s*{w:g}\)", s)]
                             for w in n_werte},
        "gold_n_als_bruch": {f"{w:g}": zaehle(text, rf"(?<![\d.]){w:g}\s*/\s*\d") for w in n_werte},
    }
    if rid == "bmv2:8ed5e4bc61bfffb0":
        daten["episoden_nenner"] = sorted({m.group(0) for m in
                                           re.finditer(r"\b\d{2,3}/\d{2,3}\*?", text)
                                           if m.group(0).startswith(("59/", "33/"))})
    if rid == DE9:
        daten["gold_seiten"] = {
            "spaltenkopf_vorhanden": any(re.search(r"=\s*230\b", s) for s in spalten),
            "zeilen_klammer": [m.group(0) for m in
                               re.finditer(r"\(\s*(?:209|200)\s*\*?\s*\)", text)][:4],
        }
        daten["gatekeeper"] = {}
        for wert in (230.0, 209.0):
            zelle = {"field": "intervention_group_size", "arm": "intervention", "value": wert,
                     "timepoint": "Week 14", "source_table_id": "T2",
                     "row_label": "PGI improvement, MMRM",
                     "col_label": "Duloxetine N = 230 > Week 14 LS Mean Change ± SE (n)",
                     "verbatim_quote": ("Duloxetine N = 230 > Week 14 LS Mean Change ± SE (n)"
                                        if wert == 230.0 else "2.46 ± 0.07 (209)*")}
            ok, grund, w = EV.pruefe(zelle, tabellen)
            daten["gatekeeper"][f"{wert:g}"] = {"behalten": ok, "grund": grund, "wert": w}
    return {"gold": gold, "belege": daten}


def messe(records: list[dict], ids: list[str], antw: dict[str, dict],
          tabellen: dict[str, list[dict]]) -> dict:
    """Z-Stand wie in Schritt 59: Ziel-Filter + Gatekeeper, Zellen gegen Gold."""
    rec_map = {r["record_id"]: r for r in records}
    gold_je_studie = {}
    for rec in records:
        gold_je_studie.setdefault(rec["provenance"]["study_id"],
                                  []).extend((g["field"], g["arm"], g["value"])
                                             for g in A.gold_zellen(rec))
    summen = Counter()
    je = {}
    for rid in ids:
        rec = rec_map[rid]
        pmcid = (rec.get("document") or {}).get("id") or ""
        zellen, _f = EV.parse_zellen(antw[rid].get("content") or "")
        ziel = JE.nur_ziel_felder(zellen, JE.ziel_felder(rec, "auftrag"))
        behalten, _g = EV.filtere(ziel, tabellen.get(pmcid, []))
        text = text_von(pmcid)
        ergebnis = A.analysiere(rec, {"predicted": {"cells": behalten}}, text,
                               gold_je_studie[rec["provenance"]["study_id"]])
        je[rid] = ergebnis
        for k in ("tp", "fp", "fn"):
            summen[k] += ergebnis[k]
    tp, fp, fn = summen["tp"], summen["fp"], summen["fn"]
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4),
            "recall": round(r, 4), "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    alle_records = AB52.lade_records()
    records = AB52.kern_records(alle_records)
    rec_map = {r["record_id"]: r for r in alle_records}
    tabellen = JT.alle_tabellen()
    antw = antworten()
    antw_aussen = antworten_extern(set(AUSSERHALB))
    kern_ids = [r["record_id"] for r in records]
    valid_ids = [rid for rid in kern_ids if rid not in AUSSCHLUSS]
    bewertbar = [rid for rid in kern_ids if rid in antw]

    je_record = {}
    for rid in list(AUSSCHLUSS) + [DE9] + list(AUSSERHALB):
        rec = rec_map[rid]
        pmcid = rec["document"]["id"]
        zeile_antwort = antw_aussen.get(rid) or antw.get(rid, {})
        je_record[rid] = {
            "pmcid": pmcid,
            "study_id": rec["provenance"]["study_id"],
            "intervention": rec["context"]["intervention"],
            "comparator": rec["context"]["comparator"],
            "outcome": rec["context"]["outcome"],
            "zeitpunkt": (rec.get("timepoint") or {}).get("target"),
            "empfehlung": (AUSSCHLUSS[rid][0] if rid in AUSSCHLUSS else
                           AUSSERHALB[rid][0] if rid in AUSSERHALB else "behalten_gold_belegt"),
            "begruendung": (AUSSCHLUSS[rid][1] if rid in AUSSCHLUSS else
                            AUSSERHALB[rid][1] if rid in AUSSERHALB else
                            "Gold 230/226 steht im Spaltenkopf der Tabelle; der Gatekeeper "
                            "akzeptiert den Wert. Das Modell nahm die analysierte Population "
                            "aus der Zeile (209/200)."),
            **befund(rid, rec, tabellen.get(pmcid, []), text_von(pmcid)),
            "antwort": [{"field": z["field"], "value": z["value"]}
                        for z in EV.parse_zellen(zeile_antwort.get("content") or "")[0]],
        }
        if rid in AUSSERHALB:
            eintrag = je_record[rid]
            eintrag["modell_label"] = {}
            eintrag["zellen_richtig"] = None
            if zeile_antwort.get("content"):
                try:
                    roh = json.loads(zeile_antwort["content"]) or {}
                except json.JSONDecodeError:
                    roh = {}
                eintrag["modell_label"] = {k: v for k, v in (roh.get("source") or {}).items()
                                           if isinstance(v, str)}
                eintrag["zellen_richtig"] = sum(
                    1 for z in eintrag["antwort"]
                    if eintrag["gold"].get(z["field"]) == z["value"])

    alle = messe(records, bewertbar, antw, tabellen)
    bereinigt = messe(records, [rid for rid in bewertbar if rid not in AUSSCHLUSS], antw, tabellen)

    bericht = {
        "stufe": 4,
        "gold_unveraendert": True,
        "kern_records": len(kern_ids),
        "bewertbar": len(bewertbar),
        "ausgeschlossen": sorted(AUSSCHLUSS),
        "ausserhalb_kern": sorted(AUSSERHALB),
        "ausserhalb_kern_anzahl": len(AUSSERHALB),
        "valid_kern_records": valid_ids,
        "valid_kern_records_anzahl": len(valid_ids),
        "messung_alle": alle,
        "messung_bereinigt": bereinigt,
        "je_record": je_record,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "adjudikation_6_records.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = ["# Stufe 4 — Adjudikation der defekten Benchmark-Records", "",
          "Read-only erzeugt von `61_stufe4_adjudikation.py`, ohne Netz und ohne "
          "Modellaufrufe. Die Gold-Dateien bleiben **unveraendert**; dieses Dokument "
          "ist die Referenz fuer ein bereinigtes Kern-Set.", "",
          "Der Dateiname ist historisch: die „6“ sind die sechs Kern-Ausschluesse; "
          "der siebte Record unten liegt ausserhalb des Kerns.", "",
          f"Kern-Records: **{len(kern_ids)}**, davon bewertbar **{len(bewertbar)}**; "
          f"ausgeschlossen **{len(AUSSCHLUSS)}**, bereinigt **{len(valid_ids)}**.", "",
          f"Ein weiterer Papier-Mismatch (`06a5575e`) liegt **ausserhalb** des Kerns im "
          f"95er-Set; er ist unten dokumentiert und aendert keine Zahl dieses Dokuments.", "",
          "## Messung", "",
          "| Messmenge | TP | FP | FN | Precision | Recall | F1 |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, w in (("alle 57 Kern-Records", alle), ("bereinigt (51)", bereinigt)):
        md.append(f"| {name} | {w['tp']} | {w['fp']} | {w['fn']} | {w['precision']:.4f} "
                  f"| {w['recall']:.4f} | {w['f1']:.4f} |")
    md += ["", "Die bereinigte Zahl ist **keine Modellverbesserung**: sie beschreibt "
           "dieselben Antworten auf einer Messmenge, aus der Records ohne belegbaren "
           "Goldwert entfernt sind.", "", "## Records mit Papier-Mismatch", ""]
    for rid, (empfehlung, warum) in AUSSCHLUSS.items():
        r = je_record[rid]
        md += [f"### `{rid[-8:]}` — `{empfehlung}`", "",
               f"- PMCID: {r['pmcid']} | Studie: {r['study_id']}",
               f"- Arme: {r['intervention']} vs. {r['comparator']}",
               f"- Outcome: {r['outcome']}",
               f"- Gold: {json.dumps(r['gold'], ensure_ascii=False)}",
               f"- Widerspruch: {warum}"]
        b = r["belege"]
        if b["ifn_erwaehnungen"] or b["ifn_spalten"]:
            md.append(f"- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht {b['ifn_erwaehnungen']} mal "
                      f"im Text (nur narrativ, Verweise auf die Schwesterstudie); als "
                      f"Tabellenspalte {len(b['ifn_spalten'])} mal.")
        if "peripheral neuropathy" in b:
            md.append(f"- Beleg: `peripheral neuropathy` {b['peripheral_neuropathy']} mal, "
                      f"`neuropathy` {b['neuropathy']} mal im Volltext.")
        if b.get("episoden_nenner"):
            md.append(f"- Beleg: Episoden-Nenner im Text: {', '.join(b['episoden_nenner'])}.")
        md.append("- Gold-N in Tabellenspalten: "
                  + json.dumps(b["gold_n_in_spalte"], ensure_ascii=False))
        md.append("")
    md += ["## Ausserhalb des Kerns — siebter Papier-Mismatch", "",
           "Die Benchmark hat 95 Records; 16 davon liegen ausserhalb des 79er-Kerns. "
           "Der folgende Record traegt dieselbe Signatur wie die fuenf ausgeschlossenen "
           "Records aus PMC5433345 und wird nach demselben Protokoll dokumentiert, damit "
           "eine spaetere Erweiterung des Kerns nicht bei null beginnt. An den Messzahlen "
           "dieses Dokuments aendert er nichts.", ""]
    for rid, (empfehlung, warum) in AUSSERHALB.items():
        r = je_record[rid]
        b = r["belege"]
        md += [f"### `{rid[-8:]}` — `{empfehlung}`", "",
               f"- PMCID: {r['pmcid']} | Studie: {r['study_id']} | Kern: nein (95er-Set)",
               f"- Arme: {r['intervention']} vs. {r['comparator']}",
               f"- Outcome: {r['outcome']}",
               f"- Gold: {json.dumps(r['gold'], ensure_ascii=False)}",
               f"- Widerspruch: {warum}",
               f"- Beleg: `IFN-β` (auch `IFNβ-1a/1b`) steht {b['ifn_erwaehnungen']} mal im "
               f"Text, als Tabellenspalte {len(b['ifn_spalten'])} mal.",
               "- Gold-N in Tabellenspalten: "
               + json.dumps(b["gold_n_in_spalte"], ensure_ascii=False)]
        if not r["antwort"]:
            md.append("- Modellantwort: keine Antwortdatei vorhanden "
                      "(`experiments/v8/run_190/antworten.jsonl` fehlt).")
        else:
            md.append(f"- Modellantwort (`run_190`, Arm v8): "
                      + json.dumps(r["antwort"], ensure_ascii=False))
            if r.get("modell_label"):
                md.append("- Eigene Quellenangabe des Modells: "
                          + json.dumps(r["modell_label"], ensure_ascii=False)
                          + " — gelesen wurde also der GA-Arm, den das Paper druckt.")
            if r.get("zellen_richtig") is not None:
                md.append(f"- Treffer in dieser Antwort: {r['zellen_richtig']} von "
                          f"{len(r['gold'])} Goldzellen.")
        md.append("")
    r = je_record[DE9]
    md += [f"## Pruefung `{DE9[-8:]}` (bleibt im Kern)", "",
           f"- PMCID: {r['pmcid']} | Gold: {json.dumps(r['gold'], ensure_ascii=False)}",
           f"- Modellantwort: {json.dumps(r['antwort'], ensure_ascii=False)}",
           f"- Modelleigene Quelle: `{json.dumps(r['belege'].get('gold_seiten', {}), ensure_ascii=False)}`",
           "- Gatekeeper: " + json.dumps(r["belege"].get("gatekeeper", {}), ensure_ascii=False),
           "",
           "Befund: Gold 230/226 steht im Spaltenkopf (`Duloxetine N = 230`, `Placebo N = 226`) "
           "und zusaetzlich in Table 1 als Basis-N. Der Gatekeeper haette den Spaltenkopf-Wert "
           "akzeptiert (oben belegt); das Modell hat stattdessen die analysierte Population aus "
           "der Outcome-Zeile genommen (`2.46 ± 0.07 (209)`). Beide Zellen sind damit loesbar — "
           "der Record bleibt im bereinigten Kern und liefert die 2 verbleibenden FP und FN.", "",
           "## Grenzen", "",
           "- Die Empfehlungen sind Antraege, keine Gold-Aenderung: die Originaldateien sind "
           "unberuehrt, eine Entscheidung braucht Freigabe.", "",
           "- `valid_kern_records` ist eine Referenzliste im JSON, kein neuer Split.", ""]
    (out / "adjudikation_6_records.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"kern": len(kern_ids), "valid": len(valid_ids), "alle": alle,
                      "bereinigt": bereinigt}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
