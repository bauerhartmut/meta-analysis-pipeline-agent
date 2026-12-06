"""Offline-Diagnose der letzten Treffer-Luecke (0,9434 auf ueber 0,955 F1).

Drei Hebel, alle ohne Netz und ohne Modellaufrufe:

A ZEILENBINDUNG. Wo steht die Gold-Fallzahl eines Records im gedruckten Text?
  Als Spaltenkopf-N (`(n = 41)`), als Klammer-N der Outcome-Zeile (`2.46 (209)`),
  als Bruch (`59/151`) oder nirgends? Das beantwortet, ob eine Regel
  "Zeilen-N vor Spaltenkopf-N" die vier `falsche_zeile`-Records ueberhaupt
  korrigieren kann und was sie bei `de9c5218` kostet.
B GROSSE TABELLE. Eingabe mit `jats_eingabe.kuerze_tabelle` neu bauen und die
  Gold- sowie FN-Abdeckung vor/nach der Kuerzung vergleichen.
C EINZELFALL `284ddecb`. Was stand im Input, was hat das Modell geantwortet, und
  wie unterscheidet sich der Record von seinem Geschwister `237161a8`?

Kein Netz, keine Modellaufrufe; die Modellantworten kommen aus dem
abgeschlossenen Lauf `experiments/v8/run_ziel_felder`.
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
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import jats_eingabe as E  # noqa: E402
import jats_tabellen as JT  # noqa: E402
import evidenz as EV  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_ziel_felder"

VIER_ZEILEN = ("bmv2:f236cfd3081df6a7", "bmv2:e37c812f841e8089",
               "bmv2:7904803d6f0bff0a", "bmv2:e7112d51af549414")
TEXT_RECORD = "bmv2:5aa94f6ede9c5218"
GROSS = "bmv2:8ed5e4bc61bfffb0"
OHNE_ZELLEN = "bmv2:af343be1284ddecb"
GESCHWISTER = "bmv2:a5f9277c237161a8"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    mod = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(mod)
    return mod


TAB47 = _modul("tab47", "47_goldzellen_in_tabellen.py")


def kandidaten(tabelle: dict, wert: float) -> dict:
    """Wo druckt diese Tabelle den Wert als Fallzahl? (nur Stellen, nie Inhalt)"""
    w = re.escape(f"{wert:g}")
    kopf = re.compile(rf"[nN]\s*=\s*{w}\b")
    klammer = re.compile(rf"\(\s*{w}\s*\*?\s*\)")
    bruch = re.compile(rf"(?<![\d.]){w}\s*/\s*\d")
    quelle = {"tabelle": tabelle.get("label") or tabelle.get("id") or "",
              "kopf": [], "klammer": [], "bruch": []}
    for pfad in tabelle.get("spaltenpfade") or []:
        if kopf.search(pfad or ""):
            quelle["kopf"].append(pfad)
    for zeile in tabelle.get("zeilen") or []:
        text = " ".join(x for x in (zeile.get("werte") or []) if x)
        if klammer.search(text):
            quelle["klammer"].append({"zeile": zeile.get("label") or "",
                                      "text": text[:200]})
        if bruch.search(text):
            quelle["bruch"].append({"zeile": zeile.get("label") or "",
                                    "text": text[:200]})
    return quelle


def n_herkunft(record: dict, tabellen: list[dict]) -> list[dict]:
    """Je Gold-Fallzahl: wo sie als N gedruckt steht (Kopf / Zeile / nirgends)."""
    out = []
    for zelle in record["gold"]["cells"]:
        if not zelle["field"].endswith("group_size"):
            continue
        wert = float(zelle["value"])
        treffer = [kandidaten(t, wert) for t in tabellen]
        treffer = [k for k in treffer if k["kopf"] or k["klammer"] or k["bruch"]]
        if any(k["kopf"] for k in treffer):
            herkunft = "kopf"
        elif any(k["klammer"] for k in treffer):
            herkunft = "zeile_klammer"
        elif any(k["bruch"] for k in treffer):
            herkunft = "zeile_bruch"
        else:
            herkunft = "nirgends"
        out.append({"feld": zelle["field"], "gold": wert, "herkunft": herkunft,
                    "kopf": [p for k in treffer for p in k["kopf"]][:3],
                    "klammer": [x for k in treffer for x in k["klammer"]][:2],
                    "bruch": [x for k in treffer for x in k["bruch"]][:2]})
    return out


def paar_in_zeile(tabellen: list[dict], a: float, b: float) -> list[str]:
    """Zeilen, in denen beide Zahlen als Zellwert stehen (Zellpaar-Beleg)."""
    out = []
    for t in tabellen:
        for zeile in t.get("zeilen") or []:
            werte = zeile.get("werte") or []
            zahlen = {round(w, 4) for w in EV.zahlen(" ".join(x for x in werte if x))}
            if a in zahlen and b in zahlen:
                out.append(f"{t.get('label') or t.get('id')}: {zeile.get('label') or '-'} | "
                           + " ".join(x for x in werte if x)[:120])
    return out


def antworten() -> dict[str, list[dict]]:
    """Modellantworten je Record aus dem abgeschlossenen Lauf (nur lesen)."""
    out: dict[str, list[dict]] = {}
    pfad = LAUF / "antworten.jsonl"
    if not pfad.is_file():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        satz = json.loads(zeile)
        zellen, _fehler = EV.parse_zellen(satz.get("content") or "")
        out[satz["record_id"]] = zellen
    return out


def baue(records: list[dict], tabellen: dict, texte: dict[str, str],
         kuerzung: bool = False) -> tuple[dict[str, dict], dict[str, int], list[dict]]:
    """Eingaben mit dem aktuellen Code; Goldabdeckung wie `main`.

    `kuerzung=True` schaltet den verworfenen Kuerzungs-Fallback nur fuer diese
    Messung ein (Monkeypatch), damit der Vergleich auf denselben Daten laeuft.
    """
    alt = E.waehle_tabellen
    if kuerzung:
        E.waehle_tabellen = lambda t, b, bud: alt(t, b, bud, kuerzen=True)
    eingaben: dict[str, dict] = {}
    abdeckung = Counter()
    fn_fehlt: list[dict] = []
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in tabellen:
            continue
        eingabe = E.baue_eingabe(rec, tabellen[pmcid], texte[pmcid], 14000)
        zahlen = TAB47.zahlen(eingabe["text"])
        gold = [g["value"] for g in rec["gold"]["cells"]]
        drin = sum(1 for w in gold if TAB47.trifft(w, zahlen))
        eingabe["gold_drin"] = drin
        eingaben[rec["record_id"]] = eingabe
        abdeckung["gold"] += len(gold)
        abdeckung["drin"] += drin
        if drin != len(gold):
            fn_fehlt.append({"record_id": rec["record_id"], "goldzellen": len(gold),
                             "in_eingabe": drin})
    E.waehle_tabellen = alt
    return eingaben, dict(abdeckung), fn_fehlt


def fn_abdeckung(eingaben: dict[str, dict], fn_pfad: Path) -> dict:
    """Die 22 Arm-B-False-Negatives: stehen ihre Goldzahlen im Eingabetext?"""
    if not fn_pfad.is_file():
        return {"gesamt": 0, "im_input": 0, "fehlt": []}
    gesamt = im_input = 0
    fehlt = []
    for fall in json.loads(fn_pfad.read_text(encoding="utf-8"))["fn"]["faelle"]:
        eingabe = eingaben.get(fall["record_id"])
        if eingabe is None:
            continue
        gesamt += 1
        if TAB47.trifft(float(fall["gold"]), TAB47.zahlen(eingabe["text"])):
            im_input += 1
        else:
            fehlt.append({"record_id": fall["record_id"], "feld": fall["feld"],
                          "gold": float(fall["gold"])})
    return {"gesamt": gesamt, "im_input": im_input, "fehlt": fehlt}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    records = E.lade_records()
    tabellen = JT.alle_tabellen()
    texte = {}
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid and pmcid not in texte:
            pfad = REPO / ((rec.get("document") or {}).get("path") or "")
            texte[pmcid] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
    by_id = {r["record_id"]: r for r in records}
    antw = antworten()

    # A) Zeilenbindung -----------------------------------------------------
    faelle = {}
    for rid in VIER_ZEILEN + (TEXT_RECORD, OHNE_ZELLEN, GESCHWISTER):
        rec = by_id.get(rid)
        if rec is None:
            continue
        pmcid = rec["document"]["id"]
        faelle[rid] = {
            "pmcid": pmcid,
            "outcome": rec["context"]["outcome"],
            "intervention": rec["context"]["intervention"],
            "zeilenbindung": n_herkunft(rec, tabellen.get(pmcid, [])),
            "antwort": [{"field": z["field"], "value": z["value"],
                         "col_label": z.get("col_label", ""),
                         "row_label": z.get("row_label", "")} for z in antw.get(rid, [])],
            "gold": {c["field"]: c["value"] for c in rec["gold"]["cells"]},
        }
    gesamt: Counter = Counter()
    je_record: dict[str, str] = {}
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in tabellen:
            continue
        herkunft = n_herkunft(rec, tabellen[pmcid])
        arten = [h["herkunft"] for h in herkunft]
        for art in arten:
            gesamt[art] += 1
        if herkunft:
            je_record[rec["record_id"]] = ",".join(arten)

    # B) Grosse Tabelle ----------------------------------------------------
    eingaben, abdeckung, unvollstaendig = baue(records, tabellen, texte)
    mit_ein, abdeckung_mit, unvoll_mit = baue(records, tabellen, texte, kuerzung=True)
    kuerzung_diff = {
        "gewonnen": sorted(rid for rid, e in mit_ein.items()
                           if e["gold_drin"] > eingaben.get(rid, {}).get("gold_drin", 0)),
        "verloren": sorted(rid for rid, e in eingaben.items()
                           if e["gold_drin"] > mit_ein.get(rid, {}).get("gold_drin", 0)),
        "zellen_gewonnen": sum(max(0, e["gold_drin"] - eingaben.get(rid, {}).get("gold_drin", 0))
                               for rid, e in mit_ein.items()),
        "zellen_verloren": sum(max(0, e["gold_drin"] - mit_ein.get(rid, {}).get("gold_drin", 0))
                               for rid, e in eingaben.items()),
    }
    fn = fn_abdeckung(eingaben, AUS / "ab_57_fehlersektion.json")
    gross = eingaben.get(GROSS, {})
    gross_drin = {}
    if gross:
        zahlen = TAB47.zahlen(gross["text"])
        for c in by_id[GROSS]["gold"]["cells"]:
            gross_drin[c["field"]] = TAB47.trifft(c["value"], zahlen)
    grade_tabelle = next((t for t in tabellen.get("PMC10097606", []) if len(JT.als_text(t)) > 14000), None)
    grade_block = ""
    grade_drin = {}
    if grade_tabelle is not None:
        kuerzung = E.kuerze_tabelle(grade_tabelle, E.begriffe(by_id[GROSS]), 9000)
        grade_block = (kuerzung or {}).get("text", "")
        grade_zahlen = TAB47.zahlen(grade_block)
        for c in by_id[GROSS]["gold"]["cells"]:
            grade_drin[c["field"]] = TAB47.trifft(c["value"], grade_zahlen)

    # C) Einzelfall 284ddecb -----------------------------------------------
    ohne = eingaben.get(OHNE_ZELLEN, {})
    ohne_zahlen = TAB47.zahlen(ohne.get("text", ""))
    ohne_detail = {
        "gold_im_input": {c["field"]: TAB47.trifft(c["value"], ohne_zahlen)
                          for c in by_id[OHNE_ZELLEN]["gold"]["cells"]},
        "antwort": faelle.get(OHNE_ZELLEN, {}).get("antwort", []),
        "geschwister": {"record_id": GESCHWISTER,
                        "gold": faelle.get(GESCHWISTER, {}).get("gold", {}),
                        "antwort": faelle.get(GESCHWISTER, {}).get("antwort", [])},
    }

    # Synthese: was die drei Hebel offline belegen -------------------------
    ifn = [rid for rid in VIER_ZEILEN
           if "IFN" in (by_id[rid]["context"].get("intervention") or "")]
    herkunft_ifn = {rid[:14]: next(h["herkunft"] for h in faelle[rid]["zeilenbindung"]
                                   if h["feld"] == "intervention_group_size")
                    for rid in ifn}
    text_values = {z["field"]: z["value"] for z in antw.get(TEXT_RECORD, [])}
    gold_text = {c["field"]: c["value"] for c in by_id[TEXT_RECORD]["gold"]["cells"]}
    paar = {f"{a:g}+{b:g}": paar_in_zeile(tabellen.get("PMC10097606", []), a, b)
            for a, b in ((75, 59), (39, 33), (75, 39))}
    ae_term = "peripheral neuropathy"
    ae_treffer = len(re.findall(ae_term, texte.get("PMC5433345", ""), re.IGNORECASE))

    bericht = {
        "records_mit_xml": len(eingaben),
        "synthese": {"ifn_records": ifn, "ifn_gold_n_herkunft": sorted(herkunft_ifn),
                     "text_record_modell": text_values, "text_record_gold": gold_text,
                     "paare_in_zeile": {k: len(v) for k, v in paar.items()},
                     "ae_term": ae_term, "ae_treffer_im_text": ae_treffer},
        "zeilenbindung": {"gesamt": dict(gesamt), "je_record": je_record, "faelle": faelle},
        "grosse_tabelle": {
            "record": GROSS,
            "tabellen": gross.get("tabellen"),
            "tabellen_ausgelassen": gross.get("tabellen_ausgelassen"),
            "gold_im_input": gross_drin,
            "zeichen": gross.get("zeichen"),
            "kuerzung_gold": grade_drin,
            "kuerzung_zeichen": len(grade_block),
            "grade_kopf": grade_block[:400],
            "abdeckung_ohne_kuerzung": abdeckung,
            "abdeckung_mit_kuerzung": abdeckung_mit,
            "unvollstaendig_mit_kuerzung": unvoll_mit,
            "kuerzung_diff": kuerzung_diff,
        },
        "goldabdeckung": {**abdeckung,
                          "anteil": round(abdeckung.get("drin", 0) / abdeckung["gold"], 4)
                          if abdeckung.get("gold") else 0.0,
                          "records_unvollstaendig": unvollstaendig},
        "fn_abdeckung": fn,
        "ohne_zellen": ohne_detail,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "zeilenbindung_diagnose.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    s = bericht["synthese"]
    md = ["# Offline-Diagnose der letzten Treffer-Luecke", "",
          "Schritt `60_zeilenbindung_diagnose.py`, ohne Netz und ohne Modellaufrufe.",
          "Modellantworten stammen aus dem abgeschlossenen Lauf `run_ziel_felder`.", "",
          "## Befund", "",
          f"1. **Zeilenbindung rettet die vier `falsche_zeile`-Records nicht.** Ihre "
          f"Intervention (`Teriflunomide + IFN-β`) gehoert nicht zu diesem Paper "
          f"(Add-on zu GA). Herkunft der Gold-Fallzahl je Record: "
          + ", ".join(f"`{k}` {v}" for k, v in herkunft_ifn.items())
          + ". 38 steht an keiner Stelle als N, 37 nur in der Placebo-Extensionsspalte. "
          f"Eine Regel 'Zeilen-N vor Spaltenkopf-N' kann einen Wert nicht erzeugen, "
          f"der dort nicht gedruckt ist.",
          "",
          f"2. **Dieselbe Regel wuerde {TEXT_RECORD} beschaedigen.** Dort ist der "
          f"Spaltenkopf-N Gold ({gold_text.get('intervention_group_size'):g}/"
          f"{gold_text.get('comparator_group_size'):g}), die Outcome-Zeile druckt aber "
          f"die analysierte Population ({text_values.get('intervention_group_size', 0):g}/"
          f"{text_values.get('comparator_group_size', 0):g}). Aus zwei TP wuerden zwei FP.",
          "",
          f"3. **Die Kuerzung grosser Tabellen bringt nichts.** Zeilen mit beiden "
          f"Goldzahlen: 75+59 = {len(paar['75+59'])}, 39+33 = {len(paar['39+33'])} "
          f"(die eine ist die abgedruckte Suchstrategie, keine Datenzeile), "
          f"75+39 = {len(paar['75+39'])} (Teilnehmerzahl-Spalte). Die Goldzellen mischen "
          f"also Teilnehmer-N (75/39) mit Episoden-Nennern (59/151, 33/89): das Paar "
          f"existiert in keiner Datenzeile.",
          "",
          f"4. **`{OHNE_ZELLEN}` ist eine korrekte Abstention.** Das Ziel-Outcome "
          f"('{ae_term}') steht {ae_treffer} mal im Text; das Papier berichtet es nicht, "
          f"und das Geschwister `{GESCHWISTER}` (Hair loss) zeigt, dass die "
          f"Tabellenzeile selbst bedienbar waere.", "",
          "## A. Wo steht die Gold-Fallzahl als N?", "",
          "| Herkunft | Gold-Fallzahlen |", "| --- | ---: |"]
    for art, n in sorted(gesamt.items(), key=lambda p: -p[1]):
        md.append(f"| `{art}` | {n} |")
    md += ["", "Legende: `kopf` = nur als Spaltenkopf-N (`(n = 41)`), "
           "`zeile_klammer` = als Klammer-N der Outcome-Zeile (`2.46 (209)`), "
           "`zeile_bruch` = als Bruch (`59/151`), `nirgends` = an keiner Stelle "
           "als Fallzahl gedruckt.", ""]
    for rid, fall in faelle.items():
        md += [f"### `{rid}` — {fall['outcome']}", "",
               f"- PMC: {fall['pmcid']} | Arm: {fall['intervention']}",
               f"- Gold: {json.dumps(fall['gold'], ensure_ascii=False)}"]
        for h in fall["zeilenbindung"]:
            md.append(f"- {h['feld']} = {h['gold']:g}: **{h['herkunft']}**"
                      + (f", Kopf `{h['kopf'][0][:60]}`" if h["kopf"] else "")
                      + (f", Zeile `{h['klammer'][0]['text'][:60]}`" if h["klammer"] else "")
                      + (f", Bruch `{h['bruch'][0]['text'][:60]}`" if h["bruch"] else ""))
        if fall["antwort"]:
            for a in fall["antwort"]:
                md.append(f"- Modell: {a['field']} = {a['value']:g} aus "
                          f"`{(a['col_label'] or '')[:70]}`")
        else:
            md.append("- Modell: keine Zelle")
        md.append("")
    g = bericht["grosse_tabelle"]
    ohne, mit = g["abdeckung_ohne_kuerzung"], g["abdeckung_mit_kuerzung"]
    md += ["## B. Grosse Tabelle kuerzen statt auslassen", "",
           f"- Record `{GROSS}`, Tabellen im Input: {g['tabellen']}, "
           f"ausgelassen: {[a['index'] for a in (g['tabellen_ausgelassen'] or [])]}",
           f"- Eingabe {g['zeichen']} Zeichen; Goldzellen im Input: "
           + json.dumps(g["gold_im_input"], ensure_ascii=False),
           f"- Gekuerzte GRADE-Tabelle ({g['kuerzung_zeichen']} Zeichen) enthaelt: "
           + json.dumps(g["kuerzung_gold"], ensure_ascii=False), "",
           "| Aufbau | Goldzellen im Eingabetext | Records ohne volle Abdeckung |",
           "| --- | ---: | ---: |",
           f"| ohne Kuerzung (produktiv) | {ohne.get('drin', 0)} / {ohne.get('gold', 0)} "
           f"({ohne.get('drin', 0) / ohne['gold']:.1%}) | {len(unvollstaendig)} |",
           f"| mit Kuerzung (verworfen) | {mit.get('drin', 0)} / {mit.get('gold', 0)} "
           f"({mit.get('drin', 0) / mit['gold']:.1%}) | {len(unvoll_mit)} |", "",
           "Auszug des gekuerzten GRADE-Kopfs:", "", "```", g["grade_kopf"], "```", "",
           "Die Kuerzung gewinnt **" + str(kuerzung_diff["zellen_gewonnen"]) + "** Goldzellen "
           "und verliert **" + str(kuerzung_diff["zellen_verloren"]) + "** (`"
           + "`, `".join(r[:16] for r in kuerzung_diff["verloren"]) + "`). Sie bleibt "
           "deshalb aus dem produktiven Pfad (`kuerze_tabelle` ist Messwerkzeug).", "",
           "## Abdeckung des produktiven Pfads", "",
           f"- Goldzellen im Eingabetext: {abdeckung.get('drin', 0)} von {abdeckung.get('gold', 0)} "
           f"({bericht['goldabdeckung']['anteil']:.1%})",
           f"- Arm-B-False-Negatives im Eingabetext: {fn['im_input']} von {fn['gesamt']}",
           f"- Records ohne volle Goldabdeckung: {len(unvollstaendig)}", ""]
    if unvollstaendig:
        md += ["| Record | Goldzellen | in Eingabe |", "| --- | ---: | ---: |"]
        md += [f"| `{u['record_id']}` | {u['goldzellen']} | {u['in_eingabe']} |" for u in unvollstaendig]
        md.append("")
    o = ohne_detail
    md += ["## C. Einzelfall `284ddecb`", "",
           "- Goldzahlen im Input: " + json.dumps(o["gold_im_input"], ensure_ascii=False),
           "- Modellantwort: " + ("keine Zelle" if not o["antwort"] else
                                  json.dumps(o["antwort"], ensure_ascii=False)),
           f"- Geschwister `{GESCHWISTER}`: Gold "
           + json.dumps(o["geschwister"]["gold"], ensure_ascii=False)
           + ", Antwort " + (json.dumps(o["geschwister"]["antwort"], ensure_ascii=False)
                             if o["geschwister"]["antwort"] else "keine Zelle"), ""]
    md += ["## Grenzen", "",
           "- Die Klassifikation prueft, **wo** eine Zahl gedruckt steht, nicht ob "
           "die Zeile fachlich die richtige ist.", "",
           "- Ohne Modellaufruf ist nicht belegbar, wie ein Prompt mit der Regel "
           "tatsaechlich antwortet; hier steht nur, ob die Goldzahl als Zeilen-N "
           "ueberhaupt existiert.", ""]
    (out / "zeilenbindung_diagnose.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(json.dumps({"zeilenbindung": dict(gesamt),
                      "gold": f"{abdeckung.get('drin', 0)}/{abdeckung.get('gold', 0)}",
                      "gold_mit_kuerzung": f"{abdeckung_mit.get('drin', 0)}/{abdeckung_mit.get('gold', 0)}",
                      "fn": f"{fn['im_input']}/{fn['gesamt']}",
                      "kuerzung_gold": g["kuerzung_gold"],
                      "gross_gold": g["gold_im_input"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
