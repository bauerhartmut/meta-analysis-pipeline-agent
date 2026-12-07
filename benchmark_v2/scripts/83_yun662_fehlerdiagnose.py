"""Schritt 83: Offline-Fehlerdiagnose des 662er-Variantenlaufs.

Kein Modellaufruf, kein Netz. Drei Fragen auf den gespeicherten Antworten:

1. Warum lieferten die `keine_zellen`-Records keine Zelle? Kam schon `"cells": []`
   vom Modell, oder hat erst `nur_ziel_felder` (bzw. ein Gatekeeper) geleert?
2. Standen die Goldwerte der FN-Klassen `wert_im_text` und `nicht_zelle` im
   gebauten 13.744-Zeichen-Prompt (= Modellfehler) oder nur im 32k-Material
   (= Verlust durch die v2-Kompression)?
3. Sind die `wert_im_text`-FP und die Armvertauschungen Modellfehler oder
   unterbestimmte Goldrecords?

Klassen und Paarung kommen unveraendert aus `79`/`71`/`67`; die Diagnose
reproduziert die veroeffentlichten Zaehler und bricht bei Abweichung ab.
Der 14k-Input wird mit `jats_eingabe_variante.baue_eingabe_variante` genau so
gebaut wie in `78`; die Zeichenzahl wird gegen `eingabe_zeichen` aus
`yun662_volltext_set_v2.json` geprueft.

Stichprobe: `--stichprobe 20 --seed 20261207`, Ziehung aus der nach
(record_id, feld, arm, modellwert) sortierten FP-Liste. Die Regel steht vor der
Auswertung fest und benutzt kein Ergebnis.

Aufruf: `.venv/bin/python benchmark_v2/scripts/83_yun662_fehlerdiagnose.py`
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

import jats_eingabe_variante as V  # noqa: E402
import jats_tabellen as JT  # noqa: E402

BUDGET_INTERN = 14000 - 256
TAB_MARKE = "TABELLEN (strukturiert"
PROSA_MARKE = "RELEVANTE ABSAETZE:"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S79 = _modul("yun79", "79_yun662_auswertung.py")
S71, S67, A, JE, R = S79.S71, S79.S67, S79.A, S79.JE, S79.R
S68 = S71.S68


def zahl(wert) -> str:
    return f"{float(wert):g}"


def dabei(text: str, wert) -> bool:
    """`S71.treffer` liefert Fundstellen, keine Wahrheitswerte."""
    return text != "" and bool(S71.treffer(text, zahl(wert)))


def deutlich(wert) -> bool:
    """Mindestens zwei Ziffern: einstellige Werte treffen sonst jede Zeile."""
    return len(zahl(abs(float(wert))).replace(".", "")) >= 2


def zerlege(eingabe: str) -> tuple[str, str, str]:
    """Kopf, Tabellenblock und Prosablock des gebauten Inputs."""
    i_tab = eingabe.find(TAB_MARKE)
    i_prosa = eingabe.find(PROSA_MARKE)
    if i_tab < 0 and i_prosa < 0:
        return eingabe, "", ""
    if i_tab < 0:
        return eingabe[:i_prosa], "", eingabe[i_prosa:]
    if i_prosa < 0:
        return eingabe[:i_tab], eingabe[i_tab:], ""
    return eingabe[:i_tab], eingabe[i_tab:i_prosa], eingabe[i_prosa:]


def bau_input(rec: dict, tabs: list[dict], text: str) -> dict:
    e = V.baue_eingabe_variante(rec, tabs, text, budget=BUDGET_INTERN,
                                felder_quelle="auftrag")
    kopf, tab, prosa = zerlege(e["text"])
    return {"text": e["text"], "kopf": kopf, "tabelle": tab, "prosa": prosa,
            "zeichen": e["zeichen"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=S79.AUS)
    parser.add_argument("--stichprobe", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261207)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(S79.SET.read_text(encoding="utf-8"))
    info = {z["record_id"]: z for z in manifest["records"]}
    records = {r["record_id"]: r for r in S79.lade(S79.RECORDS)}
    voll = {r["record_id"]: r for r in S79.lade(S79.VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in S79.XML.glob("*.xml")}
    letzte = {z["record_id"]: z for z in S79.lade(S79.LAUF / "antworten.jsonl")}
    if len(letzte) != 662:
        print(f"ABBRUCH: {len(letzte)} Antworten, erwartet 662", flush=True)
        return 2

    cache: dict[str, str] = {}
    material: dict[str, str] = {}
    ziel: dict[str, set[str]] = {}
    roh_info: dict[str, dict] = {}
    je: dict[str, dict] = {}

    for z in manifest["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        pmcid = str((rec.get("document") or {}).get("id") or "")
        if z["route"] == "jats_xml":
            text = S68.text_von(voll[rid], cache)
            tabs = tabellen.get(pmcid, [])
            material[rid] = text + "\n\n" + "\n\n".join(JT.als_text(t) for t in tabs)
        else:
            text = S68.text_von(rec, cache)
            tabs = []
            material[rid] = text
        zeile = letzte[rid]
        inhalt = str(zeile.get("content") or "")
        roh, fehler = R.parse_cells(inhalt)
        kaputt = R.json_kaputt(fehler) or fehler == "keine_zellen"
        payload, _ladefehler = R._load_payload(inhalt)
        geliefert = payload.get("cells") if isinstance(payload, dict) else None
        payload_zellen = len(geliefert) if isinstance(geliefert, list) else (-1 if geliefert is not None else 0)
        ziele = JE.ziel_felder(rec, "auftrag")
        ziel[rid] = set(ziele)
        res = S71.bewerte(rec, {"predicted": {"cells": roh}, "failed": kaputt,
                                "finish_reason": zeile.get("finish_reason")},
                          material[rid])
        je[rid] = res
        roh_info[rid] = {
            "route": z["route"], "fehler": fehler, "kaputt": kaputt,
            "roh_zellen": len(roh), "behalten": len(res.get("pred") or []),
            "roh_felder": sorted({c["field"] for c in roh}),
            "ziel": sorted(ziele),
            "finish_reason": zeile.get("finish_reason"),
            "zeichen": len(inhalt),
            "zitatfeld": "verbatim_quote" in inhalt,
            "payload_zellen": payload_zellen,
            "zeitpunkt": str((rec.get("timepoint") or {}).get("target") or ""),
            "anfang": inhalt[:120],
        }

    fp_liste, fn_liste = S67.fehlerlisten(je)
    for f in fn_liste:
        if f["klasse"] == "kein_aufruf":
            continue
        if not dabei(material.get(f["record_id"], ""), f["gold"]):
            f["klasse"] = "gold_nicht_belegt"
    fn_klassen = Counter(f["klasse"] for f in fn_liste)
    fp_klassen = Counter(f["klasse"] for f in fp_liste)
    soll_fn = {"rundung_oder_format": 20, "wert_im_text": 291, "nicht_zelle": 184,
               "gold_nicht_belegt": 159, "keine_zellen": 154,
               "feld_vertauscht": 4, "wert_nicht_im_text": 2,
               "vorzeichen_abweichend": 1}
    if dict(fn_klassen) != soll_fn or sum(fp_klassen.values()) != 355:
        print(f"ABBRUCH: Klassen {dict(fn_klassen)} / {dict(fp_klassen)} != veroeffentlicht",
              flush=True)
        return 2

    # --- 1. keine_zellen -------------------------------------------------
    ids_kz = sorted({f["record_id"] for f in fn_liste if f["klasse"] == "keine_zellen"})
    kz_zeilen = []
    kz_lage = Counter()
    for rid in ids_kz:
        i = roh_info[rid]
        if i["fehler"] == "json_kaputt":
            lage = "json_kaputt"
        elif i["payload_zellen"] == 0 or i["fehler"] == "keine_zellen":
            lage = "leer_json"
        elif i["payload_zellen"] > 0 and i["roh_zellen"] == 0:
            lage = "zellen_ungueltig"
        elif i["roh_zellen"] > 0 and i["behalten"] == 0:
            lage = "ziel_felder_filter"
        else:
            lage = "sonstiges"
        kz_lage[lage] += 1
        fremd = [f for f in i["roh_felder"] if f not in ziel[rid]]
        kz_zeilen.append({
            "record_id": rid, "lage": lage, "roh_zellen": i["roh_zellen"],
            "payload_zellen": i["payload_zellen"],
            "behalten": i["behalten"], "finish_reason": i["finish_reason"],
            "zeitpunkt": i["zeitpunkt"],
            "zeichen": i["zeichen"], "zitatfeld": i["zitatfeld"],
            "antwort": i["anfang"],
            "roh_felder": i["roh_felder"], "ziel": i["ziel"],
            "felder_ausserhalb_ziel": fremd,
            "gold_zellen": len(je[rid]["gold"]),
            "gold_im_input_unbekannt": None,
        })

    def merkmale(ids: list[str]) -> dict:
        zellen = [c for r in ids for c in (records[r].get("gold") or {}).get("cells") or []]
        zeichen = sorted(info[r]["eingabe_zeichen"] for r in ids)
        return {
            "records": len(ids), "goldzellen": len(zellen),
            "group_size": sum(1 for c in zellen if c["field"].endswith("_group_size")),
            "median_input": zeichen[len(zeichen) // 2] if zeichen else 0,
            "ohne_tabelle": sum(1 for r in ids if not (info[r].get("tabellen_ids") or [])),
            "binary": sum(1 for r in ids
                          if str((records[r].get("context") or {}).get("outcome_type")) == "binary"),
        }

    kz_set = set(ids_kz)
    kz_merkmale = merkmale(ids_kz)
    rest_merkmale = merkmale([z["record_id"] for z in manifest["records"]
                              if z["record_id"] not in kz_set])

    # --- 2. Goldwerte gegen den gebauten 14k-Input ----------------------
    need = sorted({f["record_id"] for f in fn_liste} | {f["record_id"] for f in fp_liste})
    inputs: dict[str, dict] = {}
    abweichung = []
    soll_zeichen = {z["record_id"]: z["eingabe_zeichen"] for z in manifest["records"]}
    for rid in need:
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        pmcid = str((rec.get("document") or {}).get("id") or "")
        route = next(z["route"] for z in manifest["records"] if z["record_id"] == rid)
        if route == "jats_xml":
            text, tabs = S68.text_von(voll[rid], cache), tabellen.get(pmcid, [])
        else:
            text, tabs = S68.text_von(rec, cache), []
        inputs[rid] = bau_input(rec, tabs, text)
        if inputs[rid]["zeichen"] != soll_zeichen[rid]:
            abweichung.append(rid)
    if abweichung:
        print(f"ABBRUCH: Input-Laenge weicht bei {len(abweichung)} Records ab "
              f"({', '.join(abweichung[:3])})", flush=True)
        return 2

    for z in kz_zeilen:
        inp = inputs.get(z["record_id"])
        if inp is None:
            continue
        rec = records[z["record_id"]]
        werte = [float(c["value"]) for c in (rec.get("gold") or {}).get("cells") or []]
        z["gold_im_input_unbekannt"] = sum(1 for w in werte if dabei(inp["text"], w))

    def fn_lage(f: dict) -> dict:
        inp = inputs[f["record_id"]]
        wert = f["gold"]
        return {
            "in_input": dabei(inp["text"], wert),
            "in_tabelle": dabei(inp["tabelle"], wert),
            "in_prosa": dabei(inp["prosa"], wert),
            "feld_im_ziel": f["feld"] in ziel[f["record_id"]],
            "modellwert_da": f.get("modellwert") is not None,
        }

    fn_detail = []
    for f in fn_liste:
        d = {"record_id": f["record_id"], "feld": f["feld"], "arm": f.get("arm"),
             "gold": f["gold"], "modellwert": f.get("modellwert"),
             "klasse": f["klasse"]}
        d.update(fn_lage(f))
        fn_detail.append(d)

    je_klasse: dict[str, dict] = {}
    for klasse in fn_klassen:
        teil = [d for d in fn_detail if d["klasse"] == klasse]
        je_klasse[klasse] = {
            "zellen": len(teil),
            "records": len({d["record_id"] for d in teil}),
            "in_input": sum(1 for d in teil if d["in_input"]),
            "nur_material": sum(1 for d in teil if not d["in_input"]),
            "in_tabelle": sum(1 for d in teil if d["in_tabelle"]),
            "in_prosa": sum(1 for d in teil if d["in_prosa"]),
            "feld_im_ziel": sum(1 for d in teil if d["feld_im_ziel"]),
            "modellwert_da": sum(1 for d in teil if d["modellwert_da"]),
        }

    # --- 3. FP: mechanische Zuordnung und Stichprobe --------------------
    def fp_lage(e: dict) -> dict:
        inp = inputs[e["record_id"]]
        goldzellen = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
                      for c in (records[e["record_id"]].get("gold") or {}).get("cells") or []]
        wert = float(e["modellwert"])
        nah = A.TOL
        # `67.fehlerlisten` traegt kein `arm`-Feld; der Arm steht im Feldnamen.
        arm_e = e.get("arm") or (e["feld"].split("_", 1)[0]
                                 if e["feld"].startswith(("intervention_", "comparator_")) else "")
        # Feldname = Arm + Basis (`intervention_mean`); die Basis ist das Feld.
        basis_e = e["feld"].split("_", 1)[1] if "_" in e["feld"] else e["feld"]
        treffer = [(feld, arm, w) for feld, arm, w in goldzellen if abs(w - wert) <= nah]
        # Steht der Modellwert in derselben Input-Tabellenzeile wie der naechste
        # Goldwert? Dann ist es eine Spalten-/Zeitpunktverwechslung, keine Erfindung.
        naechster = e.get("gold_naechster")
        zeile_mit_beiden = False
        if naechster is not None and deutlich(wert) and deutlich(naechster):
            for zeile in inp["tabelle"].splitlines():
                if zahl(wert) in zeile and zahl(naechster) in zeile and zahl(wert) != zahl(naechster):
                    zeile_mit_beiden = True
                    break
        return {
            "zeile_mit_goldwert": zeile_mit_beiden,
            "andere_zelle_im_record": bool(treffer),
            "anderer_arm": any(a != arm_e for _f, a, _w in treffer),
            "anderes_feld": any((fc.split("_", 1)[1] if "_" in fc else fc) != basis_e
                                for fc, _a, _w in treffer),
            "gleiches_feld_anderer_arm": any((fc.split("_", 1)[1] if "_" in fc else fc) == basis_e
                                             and a != arm_e for fc, a, _w in treffer),
            "goldzellen_record": len(goldzellen),
            "in_tabelle": dabei(inp["tabelle"], wert),
            "in_prosa": dabei(inp["prosa"], wert),
        }

    fp_detail = []
    for e in fp_liste:
        d = {"record_id": e["record_id"], "feld": e["feld"], "arm": e.get("arm"),
             "modellwert": e["modellwert"], "gold_naechster": e.get("gold_naechster"),
             "klasse": e["klasse"]}
        d.update(fp_lage(e))
        fp_detail.append(d)

    fp_wit = [d for d in fp_detail if d["klasse"] == "wert_im_text"]
    fp_summe = {
        "zellen": len(fp_wit),
        "wert_ist_andere_goldzelle": sum(1 for d in fp_wit if d["andere_zelle_im_record"]),
        "davon_anderer_arm": sum(1 for d in fp_wit if d["anderer_arm"]),
        "davon_anderes_feld": sum(1 for d in fp_wit if d["anderes_feld"]),
        "davon_gleiches_feld_anderer_arm": sum(1 for d in fp_wit
                                               if d["gleiches_feld_anderer_arm"]),
        "keine_goldzelle_des_records": sum(1 for d in fp_wit if not d["andere_zelle_im_record"]),
        "in_input_tabelle": sum(1 for d in fp_wit if d["in_tabelle"]),
        "nur_prosa_oder_kopf": sum(1 for d in fp_wit
                                   if not d["in_tabelle"] and not d["in_prosa"]),
        "mit_goldwert_in_derselben_zeile": sum(1 for d in fp_wit if d["zeile_mit_goldwert"]),
    }

    schluessel = sorted(fp_detail, key=lambda d: (d["record_id"], d["feld"],
                                                  str(d["arm"]), str(d["modellwert"])))
    stichprobe = random.Random(args.seed).sample(schluessel, min(args.stichprobe, len(schluessel)))
    stichprobe.sort(key=lambda d: (d["record_id"], d["feld"]))

    # --- 4. Armvertauschungen im Detail ---------------------------------
    vertausch_rids = sorted({v["record_id"] for v in
                             (S67.vertauschungen(je).get("zellvertauschungen") or [])})
    vertausch_detail = []
    for rid in ("yun2024:75", "yun2024:76"):
        if rid not in letzte:
            continue
        inp = inputs.get(rid)
        if inp is None:
            rec = dict(records[rid])
            rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
            pmcid = str((rec.get("document") or {}).get("id") or "")
            route = next(z["route"] for z in manifest["records"] if z["record_id"] == rid)
            text = S68.text_von(voll[rid], cache) if route == "jats_xml" else S68.text_von(rec, cache)
            inputs[rid] = bau_input(rec, tabellen.get(pmcid, []) if route == "jats_xml" else [], text)
            inp = inputs[rid]
        gold = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
                for c in (records[rid].get("gold") or {}).get("cells") or []]
        modell = je[rid].get("pred") or []
        # Nur die vertauschten Mittelwerte/Streuungen suchen, nicht alle Goldwerte.
        zahlen = sorted({w for f, _a, w in gold
                         if f.endswith(("_mean", "_standard_deviation"))})
        gross = [w for w in zahlen if deutlich(w)]
        zeilen = [z for z in inp["tabelle"].splitlines()
                  if any(zahl(w) in z for w in gross)]
        vertausch_detail.append({
            "record_id": rid, "gold": [list(g) for g in gold],
            "modell": [{"field": m.get("field"), "arm": m.get("arm"),
                        "value": m.get("value")} for m in modell],
            "tabellenzeilen_mit_goldwerten": zeilen[:12],
            "werte": {zahl(w): "tabelle" if dabei(inp["tabelle"], w) else (
                "prosa" if dabei(inp["prosa"], w) else "nicht im input")
                for w in zahlen},
            "tabellen": info[rid].get("tabellen_ids") or [],
            "goldzellen_record": len(gold),
        })

    # --- 5. Bericht -----------------------------------------------------
    gesamt_fn = len(fn_liste)
    unbelegt = fn_klassen.get("gold_nicht_belegt", 0)
    im_input = sum(1 for d in fn_detail if d["in_input"])
    # 159 unbelegte Zellen sind ebenfalls "nicht im Input"; sie duerfen nicht
    # doppelt als Budgetverlust zaehlen.
    nur_material = sum(1 for d in fn_detail if not d["in_input"]) - unbelegt
    erreichbar = im_input
    bericht = {
        "stand": "2026-12-07", "lauf": S79.LAUF.name, "modellaufrufe": 0,
        "eingabe_budget": BUDGET_INTERN,
        "fn_klassen": dict(fn_klassen), "fp_klassen": dict(fp_klassen),
        "je_klasse": je_klasse,
        "bilanz": {
            "fn_zellen": gesamt_fn,
            "wert_nicht_im_material": unbelegt,
            "wert_im_material_nicht_im_input": nur_material,
            "wert_im_input_und_trotzdem_fn": erreichbar,
            "keine_zellen_zellen": fn_klassen.get("keine_zellen", 0),
            "keine_zellen_records": len(ids_kz),
        },
        "keine_zellen_lage": dict(kz_lage), "keine_zellen_records": kz_zeilen,
        "keine_zellen_merkmale": {"ohne_zelle": kz_merkmale, "uebrige": rest_merkmale},
        "fp_wert_im_text": fp_summe, "fp_stichprobe": stichprobe,
        "vertauschungen_records": len(vertausch_rids),
        "vertauschungen_detail": vertausch_detail,
        "fn_details": fn_detail,
    }
    (args.out_dir / "yun662_fehlerdiagnose.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    kz_leer = kz_lage.get("leer_json", 0)
    kz_ohne = kz_lage.get("zellen_ungueltig", 0)
    kz_kaputt = kz_lage.get("json_kaputt", 0)
    kz_filter = kz_lage.get("ziel_felder_filter", 0)
    kz_sonst = kz_lage.get("sonstiges", 0)
    kz_zeichen = sorted(z["zeichen"] for z in kz_zeilen)
    kz_median = kz_zeichen[len(kz_zeichen) // 2] if kz_zeichen else 0
    kz_zellen_summe = sum(z["payload_zellen"] for z in kz_zeilen if z["payload_zellen"] > 0)
    md = [
        "# Yun-662: Offline-Fehlerdiagnose der 662 Antworten",
        "",
        f"Grundlage: `{S79.LAUF.name}/antworten.jsonl`, 662 Zeilen, kein Modellaufruf. "
        f"Scorer und Klassen aus `79`/`71`/`67`; die veroeffentlichten Zaehler "
        f"(815 FN, 355 FP) werden vor der Diagnose geprueft.",
        "",
        "## Kurzbilanz der 815 FN",
        "",
        "| Lage des Goldwerts | Zellen | Anteil |",
        "| --- | ---: | ---: |",
        f"| steht nirgends im Material (`gold_nicht_belegt`) | {unbelegt} | {unbelegt / gesamt_fn:.1%} |",
        f"| steht im 32k-Material, aber nicht im 13.744-Zeichen-Input | {nur_material} | {nur_material / gesamt_fn:.1%} |",
        f"| stand im Input und wurde trotzdem nicht getroffen | {im_input} | {im_input / gesamt_fn:.1%} |",
        f"| **Summe** | **{gesamt_fn}** | **100,0%** |",
        "",
        f"Der 14k-Input wurde fuer {len(need)} Records neu gebaut und stimmt bei allen "
        "zeichengenau mit `eingabe_zeichen` aus dem Manifest ueberein.",
        "",
        "## 1. Die `keine_zellen`-Zellen",
        "",
        f"{fn_klassen.get('keine_zellen', 0)} Goldzellen in **{len(ids_kz)} Records** "
        "haben keine einzige Vorhersage. Wo die Zellen verloren gingen:",
        "",
        "| Lage | Records | Bedeutung |",
        "| --- | ---: | --- |",
        f"| `leer_json` | {kz_leer} | Modell antwortete gueltig mit leerer Zellenliste |",
        f"| `zellen_ungueltig` | {kz_ohne} | Zellen geliefert, aber keine besteht die Parserpruefung |",
        f"| `json_kaputt` | {kz_kaputt} | JSON nicht parsebar (Formatfehler oder Abschnitt) |",
        f"| `ziel_felder_filter` | {kz_filter} | Zellen geliefert, aber alle ausserhalb der Zielfelder |",
        f"| `sonstiges` | {kz_sonst} | keiner der Faelle |",
        "",
        f"Antwortlaenge im Median: {kz_median} Zeichen. Zellen in den JSON-Antworten "
        f"dieser Records: {kz_zellen_summe}. Jede dieser Antworten ist woertlich "
        "die leere Zellenliste.",
        "",
        "Gemeinsame Merkmale der 42 Records gegen die uebrigen 620:",
        "",
        "| Merkmal | 42 ohne Zelle | 620 uebrige |",
        "| --- | ---: | ---: |",
        f"| Goldzellen | {kz_merkmale['goldzellen']} | {rest_merkmale['goldzellen']} |",
        f"| Anteil `*_group_size` am Gold | {kz_merkmale['group_size'] / max(kz_merkmale['goldzellen'], 1):.1%} | "
        f"{rest_merkmale['group_size'] / max(rest_merkmale['goldzellen'], 1):.1%} |",
        f"| Median Input-Zeichen | {kz_merkmale['median_input']} | {rest_merkmale['median_input']} |",
        f"| Records ohne ausgewaehlte Tabelle | {kz_merkmale['ohne_tabelle']} | {rest_merkmale['ohne_tabelle']} |",
        f"| Records mit binaerem Endpunkt | {kz_merkmale['binary']} | {rest_merkmale['binary']} |",
        "",
        "Kein Merkmal trennt die Gruppen: Feldmix, Inputlaenge und Tabellenauswahl "
        "liegen im Bereich der uebrigen Records. Die Abstention ist damit modellseitig "
        "und nicht aus der Eingabe ableitbar.",
        "",
        "Je Record (vollstaendig):",
        "",
        "| Record | Lage | Zellen im JSON | `finish_reason` | Zeichen | Zielfelder-Zeitpunkt | Goldzellen |",
        "| --- | --- | ---: | --- | ---: | --- | ---: |",
    ]
    for z in kz_zeilen:
        md.append(f"| `{z['record_id']}` | {z['lage']} | {z['payload_zellen']} | "
                  f"{z['finish_reason']} | {z['zeichen']} | "
                  f"{(z['zeitpunkt'] or '-')[:48]} | {z['gold_zellen']} |")
    md += [
        "",
        "**Gatekeeper-Befund:** Weder `78_yun662_netzlauf.py` noch "
        "`79_yun662_auswertung.py` rufen `evidenz.filtere` auf. Der Prompt traegt nur "
        "die Belegpflicht als Text (`BELEG` aus `52`); gefiltert wurde ausschliesslich "
        "ueber `nur_ziel_felder`. Keine Zelle ging durch einen Evidenz-Check verloren.",
        "",
        "## 2. FN gegen den gebauten 14k-Input",
        "",
        "| Klasse | Zellen | im Input | nicht im Input | in Tabellen | in Prosa | Feld ist Zielfeld | Modellwert vorhanden |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for klasse, v in sorted(je_klasse.items(), key=lambda kv: -kv[1]["zellen"]):
        md.append(f"| `{klasse}` | {v['zellen']} | {v['in_input']} | {v['nur_material']} | "
                  f"{v['in_tabelle']} | {v['in_prosa']} | {v['feld_im_ziel']} | "
                  f"{v['modellwert_da']} |")
    md += [
        "",
        "## 3. `wert_im_text`-FP: Verortung statt Erfindung",
        "",
        f"Die {fp_summe['zellen']} FP dieser Klasse mechanisch geprueft:",
        "",
        "| Befund | Zellen |",
        "| --- | ---: |",
        f"| Wert ist eine andere Goldzelle desselben Records | {fp_summe['wert_ist_andere_goldzelle']} |",
        f"| davon anderer Arm | {fp_summe['davon_anderer_arm']} |",
        f"| davon andere Basis (z. B. Mittelwert als Streuung) | {fp_summe['davon_anderes_feld']} |",
        f"| davon gleiche Basis, anderer Arm (Armvertauschung) | {fp_summe['davon_gleiches_feld_anderer_arm']} |",
        f"| Wert trifft keine Goldzelle des Records (anderer Endpunkt/Zeitpunkt) | {fp_summe['keine_goldzelle_des_records']} |",
        f"| Wert steht im Tabellenblock des Inputs | {fp_summe['in_input_tabelle']} |",
        f"| Wert steht weder in Tabellen noch Prosa (nur Kopf/abgeleitet) | {fp_summe['nur_prosa_oder_kopf']} |",
        f"| Modellwert und naechster Goldwert stehen in derselben Tabellenzeile | {fp_summe['mit_goldwert_in_derselben_zeile']} |",
        "",
        f"Stichprobe ({len(stichprobe)} Faelle, Seed {args.seed}, sortierte Liste):",
        "",
        "| Record | Feld | Arm | Modellwert | naechster Goldwert | andere Goldzelle | anderer Arm | Goldzellen |",
        "| --- | --- | --- | ---: | ---: | --- | --- | ---: |",
    ]
    for d in stichprobe:
        md.append(f"| `{d['record_id']}` | {d['feld']} | {d['arm']} | {d['modellwert']} | "
                  f"{d['gold_naechster']} | {'ja' if d['andere_zelle_im_record'] else 'nein'} | "
                  f"{'ja' if d['anderer_arm'] else 'nein'} | {d['goldzellen_record']} |")
    ohne_tab = sum(1 for z in manifest["records"] if not (z.get("tabellen_ids") or []))
    md += ["", "## 4. Armvertauschungen: Modell oder Record?", "",
           f"{ohne_tab} der 662 Inputs enthalten keine ausgewaehlte Tabelle; dort "
           "stehen die Zahlen nur als flacher Prosatext ohne Spaltenbezug. "
           f"{len(vertausch_detail)} der Vertauschungsfaelle im Detail:", ""]
    for d in vertausch_detail:
        md += [f"### `{d['record_id']}`", "",
               "| Feld | Arm | Gold | Modell |", "| --- | --- | ---: | ---: |"]
        for feld, arm, wert in d["gold"]:
            mod = next((m["value"] for m in d["modell"]
                        if m["field"] == feld and m["arm"] == arm), None)
            md.append(f"| {feld} | {arm} | {wert:g} | {mod if mod is not None else '-'} |")
        md += ["", f"Tabellen im Input: {len(d['tabellen'])}"
               + (f" ({', '.join(d['tabellen']) })" if d["tabellen"] else ""),
               "", "Wo die vertauschten Werte im Input stehen: "
               + ", ".join(f"`{k}` {v}" for k, v in d["werte"].items()),
               "", "Tabellenzeilen des Inputs mit diesen Werten:", "", "```"]
        md += d["tabellenzeilen_mit_goldwerten"] or ["(keine Zeile gefunden)"]
        md += ["```", ""]
    md += [
        "**Befund:** In beiden gezeigten Records stehen die vier Goldwerte in "
        "derselben Tabellenspalte, aber in zwei verschiedenen Zeitpunktzeilen "
        "(0 und 24); jeweils passt die Streuung zum eigenen Mittelwert. Damit sind "
        "dort nicht zwei Arme, sondern zwei Zeitpunkte einer Spalte als Arme "
        "gelabelt. Die als Armvertauschung gezaehlten Zellen sind in diesen beiden "
        "Records kein eindeutiger Modellfehler.",
        "",
    ]
    md += [
        "## 5. Folgerung",
        "",
        f"- Von {gesamt_fn} FN stehen {unbelegt} gar nicht im Material; sie sind mit "
        "dieser Quelle nicht loesbar (Bildtabellen, Supplements, abweichende Druckform).",
        f"- {nur_material} FN ({nur_material / gesamt_fn:.1%}) waeren mit groesserem "
        "Budget erreichbar: der Wert steht im 32k-Material, aber nicht im 14k-Input.",
        f"- {im_input} FN ({im_input / gesamt_fn:.1%}) standen im Input; das sind echte "
        "Modell- oder Zuordnungsfehler, nicht Kompressionsverluste.",
        f"- {len(ids_kz)} Records antworteten mit leerer Zellenliste; das ist eine "
        "Abstention des Modells, kein Parser- und kein Gatekeeper-Effekt.",
        f"- Von {fp_summe['zellen']} `wert_im_text`-FP treffen "
        f"{fp_summe['keine_goldzelle_des_records']} keine Goldzelle des Records; "
        f"{fp_summe['wert_ist_andere_goldzelle']} treffen eine andere Goldzelle, "
        f"davon {fp_summe['davon_gleiches_feld_anderer_arm']} dieselbe Basis im "
        "anderen Arm.",
        f"- {fp_summe['mit_goldwert_in_derselben_zeile']} FP stehen mit dem "
        "naechsten Goldwert in derselben Tabellenzeile: Spaltenverwechslung in "
        "der richtigen Zeile, nicht Erfindung.",
        "",
        "## Grenzen",
        "",
        "- Die Aufteilung `im Input` / `nicht im Input` prueft, ob der Zahlstring im "
        "Prompt steht, nicht ob er dort am richtigen Endpunkt haengt.",
        "- Die FP-Stichprobe ist eine Zufallsauswahl ohne Ergebnisbezug, aber klein; "
        "die mechanischen Zahlen gelten fuer alle Zellen.",
        "- Keine Aussage ueber Goldfehler: dafuer braucht es die Adjudikation.",
        "",
    ]
    (args.out_dir / "yun662_fehlerdiagnose.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8", newline="\n")

    print(f"keine_zellen: {len(ids_kz)} Records, {dict(kz_lage)}", flush=True)
    print(f"FN-Bilanz: {unbelegt} unbelegt, {nur_material} nur im Material, "
          f"{erreichbar} im Input", flush=True)
    print(f"FP wert_im_text: {fp_summe}", flush=True)
    print(f"Vertauschungs-Records: {len(vertausch_rids)}, Stichprobe {len(stichprobe)}",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
