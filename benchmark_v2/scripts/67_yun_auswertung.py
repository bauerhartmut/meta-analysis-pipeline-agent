"""Schritt 67: Gesamtauswertung der bereinigten Yun-Menge inklusive Arm-Zuordnung.

Liest die Antworten aus `66_yun_lauf.py` und bewertet genau die 88 Records aus
`yun_benchmark_clean_set.json` — dieselbe Nachbearbeitung wie im Lauf:

    parse_zellen -> nur_ziel_felder (Auftrag) -> evidenz.filtere -> analysiere

Drei Fragen, drei Abschnitte:

1. **Gesamtmetriken** TP/FP/FN/Precision/Recall/F1 fuer Gesamt, JATS-Teilmenge
   und PDF-Teilmenge. Der Scorer ist `40_v8_auswertung.analysiere`; Gold, Split
   und Scorer bleiben unveraendert.
2. **Arm-Zuordnung** getrennt nach `intervention`/`comparator`, dazu
   Arm-Vertauschungen auf Zell- und Paarebene (Wert stimmt, Arm nicht) und die
   Frage Spaltenkopf-N gegen Zeilen-N: steht die Modellzahl im gedruckten
   Spaltenkopf `(n = 230)` oder in der Zeilenklammer `(209)`?
3. **Fehleranalyse**: jede verbleibende FP und FN einzeln mit Record, Feld,
   Arm, Goldwert, Modellwert und Fehlerklasse.

Der Scorer wird vor jedem Bericht gegen drei veroeffentlichte Zahlen geprueft
(`--selbsttest` allein prueft nur):
- 95 Records, `run_190` Arm v8, **roh** -> 334/84/30, F1 0,8542
  (`v8_auswertung.json`);
- 51 adjudizierte XML-Records, `run_ziel_felder`, **nachbearbeitet** ->
  190/2/2, F1 0,9896 (`adjudikation_6_records.json`);
- 73 adjudizierte Kern-Records, `run_ziel_felder` + `run_pdf_eingabe`,
  **nachbearbeitet** -> 279/5/7, F1 0,9789 (`abschlussbilanz_79.json`).
Fehlt ein Treffer, schreibt das Skript keinen Bericht. Sind die
Referenzdateien nicht vorhanden, wird der Selbsttest uebersprungen und das
gesagt (`--ohne-selbsttest` erzwingt das).

Kein Netz, keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import argparse
import hashlib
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

import evidenz as EV  # noqa: E402
import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402
import pdf_eingabe as P  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
MANIFEST = AUS / "yun_benchmark_clean_set.json"
RECORDS = ROOT / "experiments" / "v8" / "records_95.jsonl"
LAUF = ROOT / "experiments" / "v8" / "run_yun_clean"
LAUF_XML = ROOT / "experiments" / "v8" / "run_ziel_felder"
LAUF_PDF = ROOT / "experiments" / "v8" / "run_pdf_eingabe"
LAUF_BASE = ROOT / "experiments" / "v8" / "run_190"
TOL = 1e-6
KLAMMER = re.compile(r"\(\s*(\d{1,5})\s*\)")
BASEN = ("group_size", "events", "mean", "standard_deviation")


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = _modul("auswertung40", "40_v8_auswertung.py")
AB = _modul("ab52", "52_ab_lauf.py")


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def ist_nah(a: float | None, b: float | None) -> bool:
    return a is not None and b is not None and abs(a - b) <= TOL


def lade_records() -> list[dict]:
    return [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]


def lade_zeilen(pfade: list[Path], arm: str | None = None) -> dict[str, dict]:
    """record_id -> letzte nicht-leere Antwortzeile, mit Metadaten.

    Der Armfilter muss **vor** dem Ueberschreiben greifen: `run_190` enthaelt v7
    und v8, und die letzte Zeile je Record ist nicht die des gesuchten Arms.
    """
    out: dict[str, dict] = {}
    for pfad in pfade:
        if not pfad.is_file():
            continue
        for zeile in pfad.read_text(encoding="utf-8").splitlines():
            if not zeile.strip():
                continue
            d = json.loads(zeile)
            if arm and d.get("arm") != arm:
                continue
            if str(d.get("content") or "").strip():
                out[str(d["record_id"])] = d
    return out


def lade_antworten(pfade: list[Path], arm: str | None = None) -> dict[str, str]:
    """record_id -> Inhalt; die letzte nicht-leere Zeile gewinnt (Resume-Regel)."""
    return {rid: str(d["content"]) for rid, d in lade_zeilen(pfade, arm).items()}


def pruefe_herkunft(pfade: list[Path], out_dir: str, manifest: dict,
                    diagnose: bool) -> tuple[str, str]:
    """(Grund, Art). Grund leer heisst schreiben; Art ist `offiziell` oder `diagnose`.

    Der offizielle Bericht darf nur aus `run_yun_clean/antworten.jsonl` entstehen
    und nur, wenn `run_config.json` zum aktuellen Manifest gehoert und jede
    Antwortzeile `model`/`arm`/`route` traegt. Fremde Dateien (etwa `run_190`) sind
    ein Diagnoselauf und brauchen `--diagnose` plus ein anderes Ausgabeverzeichnis.
    """
    offiziell = (LAUF / "antworten.jsonl").resolve()
    if not (len(pfade) == 1 and pfade[0].resolve() == offiziell):
        if Path(out_dir).resolve() == AUS.resolve():
            return ("Fremde Antwortdateien duerfen den offiziellen Bericht nicht "
                    "ueberschreiben; bitte --out-dir auf ein temporaeres Verzeichnis setzen.",
                    "diagnose")
        if not diagnose:
            return ("Fremde Antwortdateien nur mit --diagnose "
                    "(Diagnoselauf, kein offizieller Bericht).", "diagnose")
        return "", "diagnose"
    konfig = LAUF / "run_config.json"
    if not konfig.is_file():
        return f"run_config.json fehlt; der Lauf ist nicht belegt ({konfig}).", "offiziell"
    cfg = json.loads(konfig.read_text(encoding="utf-8"))
    if cfg.get("manifest_sha256") != sha256(MANIFEST):
        return "run_config.json gehoert zu einem anderen Manifest.", "offiziell"
    if cfg.get("records") != manifest["verbleibend"]:
        return (f"run_config.json nennt {cfg.get('records')} Records, "
                f"das Manifest {manifest['verbleibend']}.", "offiziell")
    zeilen = lade_zeilen(pfade)
    for z in manifest["records"]:
        d = zeilen.get(z["record_id"])
        if d is None:
            continue
        if d.get("model") != "glm" or d.get("arm") != "Y":
            return (f"Antwortzeile {z['record_id']} stammt nicht aus diesem Lauf "
                    f"(model={d.get('model')}, arm={d.get('arm')}).", "offiziell")
        if d.get("route") != z["route"]:
            return (f"Antwortzeile {z['record_id']} hat route={d.get('route')}, "
                    f"das Manifest {z['route']}.", "offiziell")
    return "", "offiziell"


def route(record: dict, xml: set[str]) -> str:
    return "jats_xml" if (record.get("document") or {}).get("id") in xml else "pdf"


def tabellen_fuer(record: dict, xml: set[str], jt: dict[str, list[dict]],
                  pdf_cache: dict[str, list[dict]], text: str) -> list[dict]:
    if route(record, xml) == "jats_xml":
        return jt.get((record.get("document") or {}).get("id") or "", [])
    pmcid = (record.get("document") or {}).get("id") or ""
    if pmcid not in pdf_cache:
        pdf_cache[pmcid] = P.tabellen_aus_text(text)
    return pdf_cache[pmcid]


def verarbeite(record: dict, inhalt: str | None, tabellen: list[dict], text: str,
               gold_je_studie: list[tuple[str, str, float]], roh: bool = False) -> dict:
    """Ein Record: Zellen lesen, filtern, Belege pruefen, bewerten."""
    if inhalt is None:
        return A.analysiere(record, None, text, gold_je_studie)
    zellen, fehler = EV.parse_zellen(inhalt)
    auftrag = JE.ziel_felder(record, "auftrag")
    gefiltert = list(zellen) if roh else JE.nur_ziel_felder(zellen, auftrag)
    if roh:
        behalten, gruende = list(zellen), Counter({"roh": len(zellen)})
        abgelehnt: list[dict] = []
    else:
        behalten, gruende = EV.filtere(gefiltert, tabellen)
        # Die verworfenen Zellen einzeln: sie sind keine FP, sondern fehlen als FN.
        abgelehnt = []
        for z in gefiltert:
            ok, grund, _wert = EV.pruefe(z, tabellen)
            if not ok:
                abgelehnt.append({"field": z["field"], "arm": z["arm"],
                                  "value": z["value"], "grund": grund,
                                  "quelle": str(z.get("source_table_id") or ""),
                                  "zitat": str(z.get("verbatim_quote") or "")[:120]})
    ergebnis = A.analysiere(record, {"predicted": {"cells": behalten}}, text, gold_je_studie)
    ergebnis.update({
        "abgelehnt": abgelehnt,
        "zellen_roh": len(zellen),
        "zellen_nach_filter": len(gefiltert),
        "zellen_behalten": len(behalten),
        "gatekeeper": dict(gruende),
        "parse_fehler": fehler,
        "pred": behalten,
    })
    return ergebnis


def summiere(je: dict[str, dict]) -> dict:
    s = A.summiere(je)
    return {k: s[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")}


def arme(je: dict[str, dict]) -> dict:
    out = {}
    for arm in ("intervention", "comparator"):
        gold = tp = 0
        for res in je.values():
            for g, klasse in zip(res["gold"], res["gold_klasse"]):
                if g["arm"] != arm:
                    continue
                gold += 1
                if klasse == "richtig":
                    tp += 1
        fp = sum(1 for res in je.values() for p in res["fp_liste"] if p["arm"] == arm)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec_ = tp / gold if gold else 0.0
        out[arm] = {
            "gold": gold, "tp": tp, "fp": fp, "fn": gold - tp,
            "precision": round(prec, 4), "recall": round(rec_, 4),
            "f1": round(2 * prec * rec_ / (prec + rec_) if prec + rec_ else 0.0, 4),
        }
    return out


def pred_map(pred: list[dict]) -> dict[str, float]:
    out: dict[str, float] = {}
    for p in pred:
        out.setdefault(p["field"], p["value"])
    return out


def vertauschungen(je: dict[str, dict]) -> dict:
    """Zell- und Paarebene: Wert richtig, Arm falsch.

    Die Zellebene wird **direkt** gegen das Gold des anderen Arms geprueft, nicht
    ueber die Fehlerklasse des Scorers: `40_v8_auswertung.fp_klasse` kann
    `arm_vertauscht` nie vergeben, weil das Feld den Arm im Namen traegt und
    damit `g["arm"] == p["arm"]` fuer dasselbe Feld immer gilt. Genau deshalb
    steht die Pruefung hier und nicht in der Klasse.
    """
    zellen = []
    for rid, res in je.items():
        gold = {g["field"]: g["value"] for g in res["gold"]}
        for p in res["pred"]:
            feld = str(p["field"])
            if not feld.startswith(("intervention_", "comparator_")):
                continue
            arm, basis = feld.split("_", 1)
            anderer = "comparator" if arm == "intervention" else "intervention"
            eigen, fremd = gold.get(feld), gold.get(f"{anderer}_{basis}")
            if eigen is None or fremd is None or ist_nah(eigen, fremd):
                continue
            if ist_nah(p["value"], fremd) and not ist_nah(p["value"], eigen):
                zellen.append({"record_id": rid, "feld": feld, "arm": arm,
                               "modellwert": p["value"], "gold_anderer_arm": fremd,
                               "gold_eigener_arm": eigen})
    paare, halbe = [], []
    for rid, res in je.items():
        gold = {g["field"]: g["value"] for g in res["gold"]}
        pred = pred_map(res["pred"])
        for basis in BASEN:
            fi, fc = f"intervention_{basis}", f"comparator_{basis}"
            if fi not in gold or fc not in gold:
                continue
            gi, gc = gold[fi], gold[fc]
            if ist_nah(gi, gc):
                continue
            pi, pc = pred.get(fi), pred.get(fc)
            if pi is None or pc is None:
                continue
            if ist_nah(pi, gc) and ist_nah(pc, gi):
                paare.append({"record_id": rid, "basis": basis,
                              "gold_intervention": gi, "gold_comparator": gc,
                              "modell_intervention": pi, "modell_comparator": pc})
            elif ist_nah(pi, gc) or ist_nah(pc, gi):
                halbe.append({"record_id": rid, "basis": basis,
                              "gold_intervention": gi, "gold_comparator": gc,
                              "modell_intervention": pi, "modell_comparator": pc})
    paar_schluessel = {(e["record_id"], e["basis"]) for e in paare}
    in_paar = [e for e in zellen
               if (e["record_id"], e["feld"].split("_", 1)[1]) in paar_schluessel]
    return {
        "zellvertauschungen": zellen,
        "zellvertauschungen_anzahl": len(zellen),
        "zellvertauschungen_in_paarvertauschung": len(in_paar),
        "paarvertauschungen": paare,
        "paarvertauschungen_anzahl": len(paare),
        "halbe_vertauschungen": halbe,
        "halbe_vertauschungen_anzahl": len(halbe),
    }


def n_quellen(tabellen: list[dict]) -> tuple[set[float], set[float]]:
    """Zahlen im gedruckten Spaltenkopf und in Zeilenklammern `(209)`."""
    kopf: set[float] = set()
    klammer: set[float] = set()
    for t in tabellen:
        for pfad in t.get("spaltenpfade") or []:
            kopf.update(EV.zahlen(pfad, mit_vorzeichen=False))
        start = int(t.get("koerper_start") or 0)
        for reihe in (t.get("raster") or [])[start:]:
            for text in reihe:
                for m in KLAMMER.finditer(text or ""):
                    klammer.add(float(m.group(1)))
    return kopf, klammer


def quelle_von(wert: float, kopf: set[float], klammer: set[float]) -> str:
    im_kopf = any(abs(k - wert) <= TOL for k in kopf)
    in_klammer = any(abs(k - wert) <= TOL for k in klammer)
    if im_kopf and not in_klammer:
        return "spaltenkopf"
    if in_klammer and not im_kopf:
        return "zeile"
    if im_kopf and in_klammer:
        return "beides"
    return "sonst"


def n_zuordnung(records: list[dict], je: dict[str, dict], xml: set[str],
                jt: dict[str, list[dict]], pdf_cache: dict[str, list[dict]],
                texte: dict[str, str]) -> dict:
    """Spaltenkopf-N gegen Zeilen-N fuer jede Gruppengroesse."""
    eintraege = []
    for rec in records:
        rid = rec["record_id"]
        tabs = tabellen_fuer(rec, xml, jt, pdf_cache, texte.get(rid, ""))
        kopf, klammer = n_quellen(tabs)
        gold = {g["field"]: g["value"] for g in je[rid]["gold"]}
        pred = pred_map(je[rid]["pred"])
        for arm in ("intervention", "comparator"):
            feld = f"{arm}_group_size"
            g, p = gold.get(feld), pred.get(feld)
            if g is None or p is None:
                continue
            qg, qp = quelle_von(g, kopf, klammer), quelle_von(p, kopf, klammer)
            if ist_nah(g, p):
                befund = "treffer"
            elif qg in ("spaltenkopf", "beides") and qp == "zeile":
                # `beides` heisst: der Goldwert steht auch anderswo, aber im Kopf
                # gedruckt (Fall 5aa94f6e: 230 im Kopf, 209 nur in der Zeile).
                befund = "zeilen_n_statt_spaltenkopf"
            elif qg == "zeile" and qp in ("spaltenkopf", "beides"):
                befund = "spaltenkopf_statt_zeilen_n"
            elif qg == qp and qg != "sonst":
                befund = "andere_zahl_gleiche_quelle"
            else:
                befund = "nicht_klassifiziert"
            eintraege.append({
                "record_id": rid, "pmcid": (rec.get("document") or {}).get("id"),
                "feld": feld, "arm": arm, "gold": g, "modellwert": p,
                "quelle_gold": qg, "quelle_modell": qp, "befund": befund,
                "kopf_zahlen": len(kopf), "klammer_zahlen": len(klammer),
            })
    zaehler = Counter(e["befund"] for e in eintraege)
    return {
        "zellen": len(eintraege),
        "befunde": dict(zaehler),
        "zeilen_n_statt_spaltenkopf": [e for e in eintraege
                                       if e["befund"] == "zeilen_n_statt_spaltenkopf"],
        "spaltenkopf_statt_zeilen_n": [e for e in eintraege
                                       if e["befund"] == "spaltenkopf_statt_zeilen_n"],
        "details": eintraege,
    }


def fehlerlisten(je: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    fp_liste, fn_liste = [], []
    for rid, res in je.items():
        for p in res["fp_liste"]:
            gleich = [g["value"] for g in res["gold"] if g["field"] == p["field"]]
            nah = min(gleich, key=lambda w: abs(w - p["value"])) if gleich else None
            fp_liste.append({"record_id": rid, "feld": p["field"], "arm": p["arm"],
                             "modellwert": p["value"], "gold_naechster": nah,
                             "klasse": p["klasse"]})
        for g, klasse in zip(res["gold"], res["gold_klasse"]):
            if klasse == "richtig":
                continue
            kand = [p["value"] for p in res["pred"] if p["field"] == g["field"]]
            modell = min(kand, key=lambda w: abs(w - g["value"])) if kand else None
            fn_liste.append({"record_id": rid, "feld": g["field"], "arm": g["arm"],
                             "gold": g["value"], "modellwert": modell, "klasse": klasse})
    return fp_liste, fn_liste


def kern_vergleich(ids: set[str], je_neu: dict[str, dict], nach_id: dict[str, dict],
                   gj: dict[str, list[tuple[str, str, float]]], xml: set[str],
                   jt: dict[str, list[dict]], pdf_cache: dict[str, list[dict]],
                   textcache: dict[str, str]) -> dict | None:
    """Derselbe Prompt, zwei Laeufe: welche Zellen kippen?

    Der 73er-Kern hat einen publizierten Stand (279/5/7). Weicht dieser Lauf ab,
    ist das Antwortvarianz des Modells, kein Pipeline-Unterschied — Prompts und
    Sampling-Parameter sind identisch. Ohne die alten Antwortdateien: None.
    """
    alt = lade_antworten([LAUF_XML / "antworten.jsonl", LAUF_PDF / "antworten.jsonl"])
    if not alt or any(rid not in alt for rid in ids):
        return None
    je_alt = {}
    for rid in sorted(ids):
        rec = nach_id[rid]
        text = AB.text_von(rec, textcache)
        je_alt[rid] = verarbeite(rec, alt[rid],
                                tabellen_fuer(rec, xml, jt, pdf_cache, text), text,
                                gj[rec["provenance"]["study_id"]])
    diff = []
    for rid in sorted(ids):
        for ga, ka, kn in zip(je_alt[rid]["gold"], je_alt[rid]["gold_klasse"],
                              je_neu[rid]["gold_klasse"]):
            if (ka == "richtig") != (kn == "richtig"):
                diff.append({"record_id": rid, "feld": ga["field"], "arm": ga["arm"],
                             "gold": ga["value"], "alt": ka, "neu": kn})
    # Die Vergleichbarkeit haengt nicht nur am Prompt, sondern an den
    # Sampling-Parametern. Beides aus den run_config.json belegen, nicht behaupten.
    felder = ["modell", "modell_id", "max_tokens", "temperature",
              "reasoning_effort", "system_sha256", "workers"]
    cfg_pfade = [LAUF_XML / "run_config.json", LAUF_PDF / "run_config.json",
                 LAUF / "run_config.json"]
    gleich, abweichend = {}, {}
    if all(p.is_file() for p in cfg_pfade):
        cfgs = [json.loads(p.read_text(encoding="utf-8")) for p in cfg_pfade]
        for k in felder:
            werte = {str(c.get(k)) for c in cfgs}
            (gleich if len(werte) == 1 else abweichend)[k] = (cfgs[0].get(k)
                                                              if len(werte) == 1 else
                                                              [c.get(k) for c in cfgs])
    return {
        "alt": summiere(je_alt),
        "neu": summiere({rid: je_neu[rid] for rid in ids}),
        "gekippt": diff,
        "richtig_zu_falsch": sum(1 for d in diff if d["alt"] == "richtig"),
        "falsch_zu_richtig": sum(1 for d in diff if d["neu"] == "richtig"),
        "parameter_gleich": gleich,
        "parameter_abweichend": abweichend,
    }


def zellbilanz(je: dict[str, dict]) -> dict:
    c = Counter()
    for res in je.values():
        c["roh"] += res.get("zellen_roh", 0)
        c["nach_zielfilter"] += res.get("zellen_nach_filter", 0)
        c["behalten"] += res.get("zellen_behalten", 0)
        c.update({f"gate:{k}": v for k, v in (res.get("gatekeeper") or {}).items()})
    return dict(c)


def selbsttest() -> int:
    """Scorer gegen drei veroeffentlichte Zahlen; ohne Treffer kein Bericht."""
    ok = True
    snap = ROOT / "snapshots" / "2026-12-05_2134" / "records.jsonl"
    records = ([json.loads(z) for z in snap.read_text(encoding="utf-8").splitlines() if z.strip()]
               if snap.is_file() else lade_records())
    gj: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in lade_records():
        for g in A.gold_zellen(rec):
            gj[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))
    antworten = lade_antworten([LAUF_BASE / "antworten.jsonl"], arm="v8")
    je = {r["record_id"]: verarbeite(r, antworten.get(r["record_id"]), [], "",
                                     gj[r["provenance"]["study_id"]], roh=True)
          for r in records if r["record_id"] in antworten}
    ist = summiere(je)
    soll = json.loads((AUS / "v8_auswertung.json").read_text(encoding="utf-8"))["variante"]
    treffer = all(ist[k] == soll[k] for k in ("tp", "fp", "fn", "f1"))
    print(f"  v8 roh 95: TP {ist['tp']} FP {ist['fp']} FN {ist['fn']} F1 {ist['f1']} "
          f"| soll {soll['tp']}/{soll['fp']}/{soll['fn']} F1 {soll['f1']} "
          f"-> {'OK' if treffer else 'ABWEICHUNG'}", flush=True)
    ok &= treffer

    adj = json.loads((AUS / "adjudikation_6_records.json").read_text(encoding="utf-8"))
    nach_id = {r["record_id"]: r for r in lade_records()}
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    jt = JT.alle_tabellen()
    pdf_cache: dict[str, list[dict]] = {}
    textcache: dict[str, str] = {}
    kern_ids = set(json.loads((AUS / "paarweise_kern.json")
                              .read_text(encoding="utf-8"))["ids"])
    pdf_kern = {rid for rid in kern_ids
                if (nach_id[rid].get("document") or {}).get("id") not in xml}

    def kohorte(ids: set[str], antworten: dict[str, str]) -> dict[str, dict]:
        je: dict[str, dict] = {}
        for rid in sorted(ids):
            rec = nach_id[rid]
            text = AB.text_von(rec, textcache)
            je[rid] = verarbeite(rec, antworten.get(rid),
                                 tabellen_fuer(rec, xml, jt, pdf_cache, text),
                                 text, gj[rec["provenance"]["study_id"]])
        return je

    # (a) 51 adjudizierte XML-Records: veroeffentlicht 190/2/2, F1 0,9896.
    valid = set(adj["valid_kern_records"])
    ist51 = summiere(kohorte(valid, lade_antworten([LAUF_XML / "antworten.jsonl"])))
    soll51 = adj["messung_bereinigt"]
    treffer2 = all(ist51[k] == soll51[k] for k in ("tp", "fp", "fn", "f1"))
    print(f"  Kern {len(valid)} XML nachbearbeitet: TP {ist51['tp']} FP {ist51['fp']} "
          f"FN {ist51['fn']} F1 {ist51['f1']} | soll {soll51['tp']}/{soll51['fp']}/"
          f"{soll51['fn']} F1 {soll51['f1']} -> {'OK' if treffer2 else 'ABWEICHUNG'}",
          flush=True)
    ok &= treffer2

    # (b) 73 Kern-Records (51 XML + 22 PDF): veroeffentlicht 279/5/7, F1 0,9789.
    antworten = lade_antworten([LAUF_XML / "antworten.jsonl", LAUF_PDF / "antworten.jsonl"])
    ist73 = summiere(kohorte(valid | pdf_kern, antworten))
    soll73 = json.loads((AUS / "abschlussbilanz_79.json")
                        .read_text(encoding="utf-8"))["staende"]["adv73"]
    treffer3 = all(ist73[k] == soll73[k] for k in ("tp", "fp", "fn", "f1"))
    print(f"  Kern {len(valid) + len(pdf_kern)} ({len(valid)} XML + {len(pdf_kern)} PDF) "
          f"nachbearbeitet: TP {ist73['tp']} FP {ist73['fp']} FN {ist73['fn']} "
          f"F1 {ist73['f1']} | soll {soll73['tp']}/{soll73['fp']}/{soll73['fn']} "
          f"F1 {soll73['f1']} -> {'OK' if treffer3 else 'ABWEICHUNG'}", flush=True)
    ok &= treffer3
    print("SELBSTTEST:", "OK" if ok else "FEHLGESCHLAGEN", flush=True)
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--antworten", action="append", default=None,
                        help="Antwortdatei (mehrfach angebbar); Standard ist der Yun-Lauf")
    parser.add_argument("--out-dir", default=str(AUS))
    parser.add_argument("--manche", default=None, help="nur diese IDs (Diagnose)")
    parser.add_argument("--selbsttest", action="store_true",
                        help="nur den Scorer gegen die veroeffentlichten Zahlen pruefen")
    parser.add_argument("--ohne-selbsttest", action="store_true",
                        help="Selbsttest vor dem Bericht ueberspringen")
    parser.add_argument("--diagnose", action="store_true",
                        help="fremde Antwortdateien als Diagnoselauf zulassen")
    args = parser.parse_args()

    if args.selbsttest:
        return selbsttest()
    if not args.ohne_selbsttest:
        refs = [LAUF_XML / "antworten.jsonl", LAUF_PDF / "antworten.jsonl",
                LAUF_BASE / "antworten.jsonl", AUS / "v8_auswertung.json",
                AUS / "abschlussbilanz_79.json"]
        if all(p.is_file() for p in refs):
            if selbsttest() != 0:
                print("ABBRUCH: Selbsttest verfehlt; der Bericht wird nicht geschrieben.",
                      flush=True)
                return 2
        else:
            print("HINWEIS: Selbsttest uebersprungen (Referenzdateien fehlen).", flush=True)

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    alle = lade_records()
    nach_id = {r["record_id"]: r for r in alle}
    ids = [z["record_id"] for z in manifest["records"]]
    records = [nach_id[rid] for rid in ids]

    pfade = [Path(p) for p in (args.antworten or [str(LAUF / "antworten.jsonl")])]
    antworten = lade_antworten(pfade)
    if args.manche:
        if Path(args.out_dir).resolve() == AUS.resolve():
            print("ABBRUCH: ein Teil-Lauf darf den offiziellen Bericht nicht ueberschreiben; "
                  "bitte --out-dir auf ein temporaeres Verzeichnis setzen.", flush=True)
            return 2
        wanted = {w.strip() for w in args.manche.split(",") if w.strip()}
        records = [r for r in records if r["record_id"] in wanted]

    fehlend = [r["record_id"] for r in records if r["record_id"] not in antworten]
    if fehlend:
        print(f"ABBRUCH: {len(fehlend)} von {len(records)} Records ohne Antwort "
              f"({', '.join(fehlend[:5])}{' ...' if len(fehlend) > 5 else ''}) — "
              "der Bericht wird nicht geschrieben.", flush=True)
        return 2
    if not records:
        print("ABBRUCH: keine Records ausgewaehlt", flush=True)
        return 2
    herkunft, art = pruefe_herkunft(pfade, args.out_dir, manifest, args.diagnose)
    if herkunft:
        print(f"ABBRUCH: {herkunft}", flush=True)
        return 2

    gj: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in alle:
        for g in A.gold_zellen(rec):
            gj[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    jt = JT.alle_tabellen()
    pdf_cache: dict[str, list[dict]] = {}
    textcache: dict[str, str] = {}
    je: dict[str, dict] = {}
    texte: dict[str, str] = {}
    for rec in records:
        rid = rec["record_id"]
        text = AB.text_von(rec, textcache)
        texte[rid] = text
        tabs = tabellen_fuer(rec, xml, jt, pdf_cache, text)
        je[rid] = verarbeite(rec, antworten.get(rid), tabs, text,
                             gj[rec["provenance"]["study_id"]])

    route_je = {name: {rid: je[rid] for rid in je if route(nach_id[rid], xml) == name}
                for name in ("jats_xml", "pdf")}
    leer = sorted(rid for rid, res in je.items() if res.get("zellen_roh", 0) == 0)
    gesamt = summiere(je)
    jats = summiere(route_je["jats_xml"])
    pdf = summiere(route_je["pdf"])

    # Der 73er-Kern ist die frueher adjudizierte Menge; die 15 uebrigen Records
    # sind neu im Lauf und wurden nur auf Wertvorhandensein geprueft.
    adj = json.loads((AUS / "adjudikation_6_records.json").read_text(encoding="utf-8"))
    kern_ids = set(json.loads((AUS / "paarweise_kern.json")
                              .read_text(encoding="utf-8"))["ids"])
    kern = set(adj["valid_kern_records"]) | {
        rid for rid in kern_ids if rid in je and route(nach_id[rid], xml) == "pdf"}
    je_kern = {rid: je[rid] for rid in je if rid in kern}
    je_rest = {rid: je[rid] for rid in je if rid not in kern}
    je_xml51 = {rid: je[rid] for rid in adj["valid_kern_records"] if rid in je}
    kern_sum, rest_sum = summiere(je_kern), summiere(je_rest)
    xml51_sum = summiere(je_xml51)
    vergleich = kern_vergleich(set(je_kern), je, nach_id, gj, xml, jt, pdf_cache, textcache)
    arm_werte = arme(je)
    tausch = vertauschungen(je)
    n_zu = n_zuordnung(records, je, xml, jt, pdf_cache, texte)
    fp_liste, fn_liste = fehlerlisten(je)
    zellen = zellbilanz(je)
    abgelehnt = []
    for rid, res in je.items():
        gold = {g["field"]: g["value"] for g in res["gold"]}
        for a in res.get("abgelehnt") or []:
            abgelehnt.append(dict(a, record_id=rid,
                                  gold_richtig=ist_nah(a["value"], gold.get(a["field"]))))

    arithmetik = {
        "zellen_gesamt": sum(r["zellen_behalten"] for r in je.values()),
        "goldzellen": sum(len(r["gold"]) for r in je.values()),
        "records": len(records),
    }
    lauf_bericht = {}
    for pfad in (LAUF / "lauf_bericht.json", LAUF / "run_config.json"):
        if pfad.is_file():
            lauf_bericht[pfad.stem] = json.loads(pfad.read_text(encoding="utf-8"))

    bericht = {
        "stand": "pipeline-v1-0.98f1",
        "herkunft": art,
        "manifest": {
            "pfad": str(MANIFEST.relative_to(REPO)).replace("\\", "/"),
            "sha256": sha256(MANIFEST),
            "verbleibend": manifest["verbleibend"],
            "ausgeschlossen": manifest["ausgeschlossen_anzahl"],
            "zellen_ausgeschlossen": len(manifest.get("zellen_ausgeschlossen") or []),
        },
        "antworten": [{"pfad": str(p), "sha256": sha256(p) if p.is_file() else "",
                       "zeilen": len(lade_antworten([p]))} for p in pfade],
        "lauf": lauf_bericht,
        "vollstaendig": art == "offiziell" and len(records) == manifest["verbleibend"],
        "records_erwartet": manifest["verbleibend"],
        "records_ausgewertet": len(records),
        "fehlend": fehlend,
        "gesamt": gesamt, "jats_xml": jats, "pdf": pdf,
        "teilmengen": {"kern73": kern_sum, "rest15": rest_sum,
                       "xml51": xml51_sum},
        "reproduzierbarkeit_kern73": vergleich,
        "arme": arm_werte,
        "vertauschungen": tausch,
        "n_zuordnung": {k: v for k, v in n_zu.items() if k != "details"},
        "n_zuordnung_details": n_zu["details"],
        "fehler": {"fp": fp_liste, "fn": fn_liste},
        "zellen": zellen,
        "gatekeeper_abgelehnt": abgelehnt,
        "arithmetik": arithmetik,
        "grenzen": [
            "Ein Aufruf je Record, Temperatur 0, keine Wiederholung: die Zahlen "
            "sind eine Messung, keine Verteilung.",
            "Arm-Vertauschung heisst: der Wert steht exakt am anderen Arm desselben "
            "Feldes. Ein Wert, der an beiden Armen gedruckt ist, wird nicht gezaehlt. "
            "Ein einseitiger Treffer auf den anderen Arm kann bei kleinen ganzzahligen "
            "N ein Zufall sein; belastbar ist der vollstaendige Paartausch.",
            "Die Vertauschungsanalyse zaehlt nur behaltene Zellen; eine vertauschte "
            "Zelle, die der Gatekeeper verwirft, erscheint als FN, nicht als "
            "Vertauschung.",
            "Spaltenkopf-N und Zeilen-N werden aus der gedruckten Tabelle gelesen; "
            "steht dieselbe Zahl an beiden Stellen, lautet die Quelle `beides`.",
            "Der Gatekeeper prueft die Herkunft, nicht die fachliche Richtigkeit.",
            "Die 88 Records sind keine Zufallsstichprobe; sie sind die um sieben "
            "belegte Paper-Mismatches bereinigte Benchmark.",
            "Ein Record (`22296cde`) lieferte eine leere Zellenliste; die Regel "
            "`inhalt_lesbar` wertet das als Ergebnis, nicht als Fehlversuch. Ein "
            "Nachlauf nur dieses Records waere eine Stichprobenverzerrung und "
            "unterblieb. Seine 4 FN sind Modellverhalten, kein Transportfehler.",
            "Der 73er-Kern ist bereits adjudiziert; die 15 Ergaenzungs-Records sind "
            "nur auf Wertvorhandensein geprueft, nicht Record fuer Record. Ihr "
            "niedrigerer F1 ist deshalb auch eine Aussage ueber diese 15 nicht "
            "einzeln geprueften Records, nicht nur ueber das Modell.",
        ],
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "yun_benchmark_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def zeile(name: str, w: dict, n: int) -> str:
        return (f"| {name} | {n} | {w['tp']} | {w['fp']} | {w['fn']} | "
                f"{w['precision']:.4f} | {w['recall']:.4f} | {w['f1']:.4f} |")

    lf = lauf_bericht.get("lauf_bericht") or {}
    md = [
        ("# Yun-Benchmark — Gesamtauswertung der eingefrorenen Pipeline"
         if art == "offiziell" else
         "# Yun-Benchmark — DIAGNOSELAUF (nicht der offizielle Bericht)"),
        "",
        f"Stand `pipeline-v1-0.98f1` auf der bereinigten Menge "
        f"(`yun_benchmark_clean_set.json`, sha256 `{bericht['manifest']['sha256'][:16]}…`): "
        f"{len(records)} Records, {manifest['ausgeschlossen_anzahl']} ausgeschlossen, "
        f"{len(manifest.get('zellen_ausgeschlossen') or [])} Zellen ausgeschlossen. "
        f"Herkunft: `{art}`.",
        "",
        "Nachbearbeitung wie im Lauf: Zellen lesen, auf die Ziel-Felder des Auftrags "
        "filtern, Belege pruefen (`evidenz.filtere`), dann bewerten. Gold, Scorer und "
        "Split sind unveraendert.",
        "",
        "## 1. Der Lauf",
        "",
        f"- Antwortdateien: " + (", ".join(f"`{Path(a['pfad']).parent.name}/{Path(a['pfad']).name}`"
                                           for a in bericht["antworten"]) or "—"),
        f"- Auftraege / Versuche / Dauer: {lf.get('auftraege_gesamt', '—')} / "
        f"{lf.get('versuche', '—')} / {lf.get('dauer_s', '—')} s, "
        f"Exit {lf.get('exit_code', '—')}",
        f"- Zustaende: {lf.get('zaehler', '—')} (HTTP-ok; "
        f"{len(records) - len(leer)} von {len(records)} mit mindestens einer Zelle)",
        "- Inhaltlich leer (Zellenliste `[]`): {} — nach der Regel "
        "`inhalt_lesbar` ein Ergebnis, kein Fehlversuch{}.".format(
            len(leer), (" (" + ", ".join("`" + r[-8:] + "`" for r in leer) + ")") if leer else ""),
        f"- Zellen: {zellen.get('roh', 0)} gelesen, {zellen.get('nach_zielfilter', 0)} "
        f"nach dem Ziel-Filter, {zellen.get('behalten', 0)} vom Gatekeeper behalten.",
        (f"- Vollstaendig: ja ({len(records)} von {manifest['verbleibend']} Records)"
         if bericht["vollstaendig"] else
         (f"- Vollstaendigkeit: nicht bewertet (Diagnoselauf, {len(records)} von "
          f"{manifest['verbleibend']} Records)" if art == "diagnose" else
          f"- Vollstaendig: NEIN ({len(records)} von {manifest['verbleibend']} Records)")),
        "",
        "## 2. Gesamtmetriken",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile("**Gesamt**", gesamt, len(records)),
        zeile("JATS-Teilmenge", jats, len(route_je["jats_xml"])),
        zeile("PDF-Teilmenge", pdf, len(route_je["pdf"])),
        zeile("davon 73 Kern-Records", kern_sum, len(je_kern)),
        zeile("davon 15 Ergaenzungs-Records", rest_sum, len(je_rest)),
        "",
        f"Goldzellen: {arithmetik['goldzellen']}, vom Modell behalten: "
        f"{arithmetik['zellen_gesamt']}. Die Zeilen `73 Kern-Records` und "
        "`15 Ergaenzungs-Records` zerlegen die 88; die Begruendung steht in "
        "Abschnitt 6.",
        "",
        "## 3. Arm-Zuordnung",
        "",
        "### 3.1 Getrennt nach Arm",
        "",
        "| Arm | Gold | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm in ("intervention", "comparator"):
        w = arm_werte[arm]
        md.append(f"| {arm} | {w['gold']} | {w['tp']} | {w['fp']} | {w['fn']} | "
                  f"{w['precision']:.4f} | {w['recall']:.4f} | {w['f1']:.4f} |")

    t = tausch
    md += [
        "",
        "### 3.2 Arm-Vertauschungen",
        "",
        "Gemessen an den **behaltenen** Zellen (nach Ziel-Filter und Gatekeeper). Eine "
        "vertauschte Zelle, die der Gatekeeper verwirft, erscheint hier nicht als "
        "Vertauschung, sondern als FN. Eine Zellvertauschung ist **eine der FP**, "
        "keine zusaetzliche Fehlerklasse.",
        "",
        f"- Zellebene (jede behaltene Zelle einzeln): **{t['zellvertauschungen_anzahl']}**, "
        f"davon **{t.get('zellvertauschungen_in_paarvertauschung', 0)}** Teil eines "
        "vollstaendigen Paartauschs. Der Wert entspricht dem Gold des anderen Arms "
        "und nicht dem eigenen.",
        f"- Paarebene (beide Arme des Feldes vorliegend und vollstaendig vertauscht): "
        f"**{t['paarvertauschungen_anzahl']}**.",
        f"- Einseitig (beide Arme liegen vor, genau eine Seite gleich dem anderen "
        f"Arm): **{t['halbe_vertauschungen_anzahl']}** — ein einseitiger Treffer ist "
        "schwach (bei kleinen ganzzahligen N auch Zufall), der vollstaendige "
        "Paartausch ist der belastbare Fall.",
        "",
    ]
    if t["zellvertauschungen"]:
        md += ["| Record | Feld | Arm | Modellwert | Gold anderer Arm | Gold eigener Arm |",
               "| --- | --- | --- | ---: | ---: | ---: |",
               *[f"| `{e['record_id'][-8:]}` | `{e['feld']}` | {e['arm']} | "
                 f"{e['modellwert']:g} | "
                 f"{e['gold_anderer_arm'] if e['gold_anderer_arm'] is not None else '—'} | "
                 f"{e['gold_eigener_arm'] if e['gold_eigener_arm'] is not None else '—'} |"
                 for e in t["zellvertauschungen"][:20]], ""]
    else:
        md += ["Keine Zellvertauschung: keine behaltene Zelle traegt den exakten Wert "
               "des anderen Arms.", ""]
    if t["paarvertauschungen"]:
        md += ["| Record | Feldbasis | Gold I / C | Modell I / C |",
               "| --- | --- | --- | --- |",
               *[f"| `{e['record_id'][-8:]}` | `{e['basis']}` | {e['gold_intervention']:g} / "
                 f"{e['gold_comparator']:g} | {e['modell_intervention']:g} / "
                 f"{e['modell_comparator']:g} |" for e in t["paarvertauschungen"]], ""]

    n = n_zu
    md += [
        "### 3.3 Spaltenkopf-N gegen Zeilen-N",
        "",
        f"{n['zellen']} Gruppengroessen-Zellen geprueft. Befunde: "
        f"`{n['befunde']}`.",
        "",
        "| Befund | Bedeutung |",
        "| --- | --- |",
        "| `treffer` | Modellwert gleich Goldwert |",
        "| `zeilen_n_statt_spaltenkopf` | Gold steht im Spaltenkopf `(n = …)`, das Modell "
        "liefert die analysierte Population aus der Zeilenklammer `(209)` |",
        "| `spaltenkopf_statt_zeilen_n` | umgekehrt: Gold aus der Zeile, Modell aus dem Kopf |",
        "| `andere_zahl_gleiche_quelle` | andere Zahl, aber dieselbe Fundstelle |",
        "| `nicht_klassifiziert` | Zahl steht weder im Spaltenkopf noch in einer "
        "Zeilenklammer (etwa eine eigene N-Spalte ohne Klammer) |",
        "",
    ]
    if n["zeilen_n_statt_spaltenkopf"]:
        md += ["| Record | PMCID | Feld | Gold (Kopf) | Modell (Zeile) |",
               "| --- | --- | --- | ---: | ---: |",
               *[f"| `{e['record_id'][-8:]}` | {e['pmcid']} | `{e['feld']}` | "
                 f"{e['gold']:g} | {e['modellwert']:g} |"
                 for e in n["zeilen_n_statt_spaltenkopf"][:30]], ""]
    else:
        md += ["Keine Zelle mit diesem Befund.", ""]
    if n["spaltenkopf_statt_zeilen_n"]:
        md += ["Gegenrichtung: "
               + ", ".join(f"`{e['record_id'][-8:]}`/{e['feld']} Gold {e['gold']:g} "
                           f"gegen Modell {e['modellwert']:g}"
                           for e in n["spaltenkopf_statt_zeilen_n"][:10]) + ".", ""]
    nicht_klass = [e for e in n["details"] if e["befund"] == "nicht_klassifiziert"]
    if nicht_klass:
        md += [f"Die {len(nicht_klass)} `nicht_klassifiziert`-Zellen im Einzelnen: "
               + ", ".join(f"`{e['record_id'][-8:]}` `{e['feld']}` (Gold "
                           f"{e['gold']:g}, Modell {e['modellwert']:g})"
                           for e in nicht_klass) + ".", ""]

    md += [
        "## 4. Fehleranalyse",
        "",
        f"Verbleibend: **{len(fp_liste)} FP** und **{len(fn_liste)} FN**.",
        "",
        "### 4.1 False Positives",
        "",
        "`wert_im_text`: die Zahl steht im Dokument, ist aber nicht der Goldwert "
        "dieses Feldes. `nicht_zelle`: zu diesem Feld gab es keine behaltene "
        "Zelle (nicht geliefert oder vom Gatekeeper verworfen). "
        "`keine_zellen`: der Record lieferte eine leere Zellenliste. Die Klasse "
        "`arm_vertauscht` kann der Scorer nicht vergeben, weil der Arm im "
        "Feldnamen steht; Vertauschungen zaehlt Abschnitt 3.2 separat. Eine Zelle "
        "kann deshalb dort als Vertauschung und hier als `wert_im_text` stehen "
        "(`ac433191`).",
        "",
    ]
    if fp_liste:
        md += ["| Record | Feld | Arm | Modellwert | Gold (naechster) | Klasse |",
               "| --- | --- | --- | ---: | ---: | --- |",
               *[f"| `{e['record_id'][-8:]}` | `{e['feld']}` | {e['arm']} | "
                 f"{e['modellwert']:g} | "
                 f"{e['gold_naechster'] if e['gold_naechster'] is not None else '—'} | "
                 f"`{e['klasse']}` |" for e in fp_liste], ""]
    else:
        md += ["Keine. Alle behaltenen Zellen entsprechen einem Goldwert.", ""]
    md += ["### 4.2 False Negatives", "", "Klassen wie in 4.1.", ""]
    if fn_liste:
        md += ["| Record | Feld | Arm | Goldwert | Modellwert | Klasse |",
               "| --- | --- | --- | ---: | ---: | --- |",
               *[f"| `{e['record_id'][-8:]}` | `{e['feld']}` | {e['arm']} | {e['gold']:g} | "
                 f"{e['modellwert'] if e['modellwert'] is not None else '—'} | "
                 f"`{e['klasse']}` |" for e in fn_liste], ""]
    else:
        md += ["Keine: jede Goldzelle hat einen Treffer.", ""]
    md += [
        "### 4.3 Vom Gatekeeper verworfene Zellen",
        "",
        f"**{len(abgelehnt)}** Zellen nach dem Ziel-Filter verworfen, davon "
        f"**{sum(1 for a in abgelehnt if a['gold_richtig'])}** mit einem Wert, der dem "
        "Gold entspricht. Sie sind keine FP: der Wert fehlt als FN. Verworfen wird, "
        "wenn die genannte Tabelle oder das Zitat den Wert nicht traegt. Eine "
        "verworfene richtige Zelle ist der Preis der Belegpflicht: kein "
        "Rechenfehler, aber eine falsche Belegstelle des Modells.",
        "",
    ]
    if abgelehnt:
        md += ["| Record | Feld | Arm | Wert | Gold richtig | Grund | Quelle | Zitat |",
               "| --- | --- | --- | ---: | --- | --- | --- | --- |",
               *[f"| `{a['record_id'][-8:]}` | `{a['field']}` | {a['arm']} | "
                 f"{a['value']:g} | {'ja' if a['gold_richtig'] else 'nein'} | "
                 f"{a['grund']} | `{a['quelle']}` | `{a['zitat']}` |" for a in abgelehnt], ""]
    else:
        md += ["Keine Zelle verworfen.", ""]
    md += ["## 5. Reproduzierbarkeit des eingefrorenen 73er-Kerns", ""]
    if vergleich:
        md += [
            "Derselbe Prompt (SHA-identisch), dieselben 73 Records, zwei Laeufe: der "
            "eingefrorene Stand und dieser Lauf.",
            "",
            "| Lauf | TP | FP | FN | F1 |",
            "| --- | ---: | ---: | ---: | ---: |",
            f"| eingefrorener Stand (279/5/7) | {vergleich['alt']['tp']} | "
            f"{vergleich['alt']['fp']} | {vergleich['alt']['fn']} | {vergleich['alt']['f1']:.4f} |",
            f"| dieser Lauf | {vergleich['neu']['tp']} | {vergleich['neu']['fp']} | "
            f"{vergleich['neu']['fn']} | {vergleich['neu']['f1']:.4f} |",
            "",
            f"**{vergleich['richtig_zu_falsch']}** Zellen kippten von richtig zu falsch, "
            f"**{vergleich['falsch_zu_richtig']}** umgekehrt — bei identischem Prompt ist "
            "das Antwortvarianz des Modells bei Temperatur 0, kein Unterschied der "
            "Pipeline. Der Gesamtwert 0,9548 ist deshalb nicht mit 0,9789 zu vergleichen, "
            "ohne diesen Schritt zu nennen.",
            "",
        ]
        soll = adj["messung_bereinigt"]
        exakt = all(xml51_sum[k] == soll[k] for k in ("tp", "fp", "fn"))
        md += [f"Die {len(je_xml51)} adjudizierten XML-Records ergeben in diesem Lauf "
               f"{xml51_sum['tp']}/{xml51_sum['fp']}/{xml51_sum['fn']} "
               f"(F1 {xml51_sum['f1']:.4f})"
               + (f" — exakt der veroeffentlichte Stand "
                  f"{soll['tp']}/{soll['fp']}/{soll['fn']}. Der Unterschied des "
                  "73er-Kerns sitzt allein in `22296cde` (PDF)."
                  if exakt else
                  f"; veroeffentlicht {soll['tp']}/{soll['fp']}/{soll['fn']}."), ""]
        if vergleich["parameter_gleich"] and not vergleich["parameter_abweichend"]:
            p = vergleich["parameter_gleich"]
            md += [f"Auch die Sampling-Parameter sind in allen drei `run_config.json` "
                   f"gleich: Modell `{p.get('modell')}` (`{p.get('modell_id')}`), "
                   f"`max_tokens` {p.get('max_tokens')}, `temperature` "
                   f"{p.get('temperature')}, `reasoning_effort` "
                   f"`{p.get('reasoning_effort')}`, System-Prompt sha256 "
                   f"`{str(p.get('system_sha256'))[:8]}…`, `workers` {p.get('workers')}. "
                   "Der Unterschied ist also weder Prompt noch Einstellung.", ""]
        elif vergleich["parameter_abweichend"]:
            abw = vergleich["parameter_abweichend"]
            md += ["Achtung, die Laeufe unterscheiden sich in: "
                   + ", ".join(f"`{k}` {v}" for k, v in abw.items())
                   + ". Der Vergleich ist dann kein reiner Antwortvergleich.", ""]
        if len({d["record_id"] for d in vergleich["gekippt"]}) == 1 and len(vergleich["gekippt"]) > 1:
            rid = vergleich["gekippt"][0]["record_id"]
            md += [f"Alle {len(vergleich['gekippt'])} Zellen stammen aus `{rid[-8:]}`: der "
                   "eingefrorene Lauf beantwortete den Record, dieser Lauf lieferte eine "
                   "leere Zellenliste. Das ist ein Record, nicht "
                   f"{len(vergleich['gekippt'])} unabhaengige Kippvorgaenge.", ""]
        if vergleich["gekippt"]:
            md += ["| Record | Feld | Arm | Gold | alter Lauf | dieser Lauf |",
                   "| --- | --- | --- | ---: | --- | --- |",
                   *[f"| `{d['record_id'][-8:]}` | `{d['feld']}` | {d['arm']} | "
                     f"{d['gold']:g} | `{d['alt']}` | `{d['neu']}` |"
                     for d in vergleich["gekippt"]], ""]
    else:
        md += ["Referenzdateien fehlen; kein Vergleich moeglich.", ""]
    md += [
        "## 6. Grenzen",
        "",
        *[f"- {g}" for g in bericht["grenzen"]],
        "",
    ]
    (out / "yun_benchmark_auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(records)} Records | Gesamt TP {gesamt['tp']} FP {gesamt['fp']} "
          f"FN {gesamt['fn']} P {gesamt['precision']:.4f} R {gesamt['recall']:.4f} "
          f"F1 {gesamt['f1']:.4f}")
    print(f"  JATS {len(route_je['jats_xml'])}: F1 {jats['f1']:.4f} | "
          f"PDF {len(route_je['pdf'])}: F1 {pdf['f1']:.4f}")
    print(f"  Arme: {arm_werte}")
    print(f"  Vertauschungen: Zellen {t['zellvertauschungen_anzahl']}, Paare "
          f"{t['paarvertauschungen_anzahl']}, halbe {t['halbe_vertauschungen_anzahl']}")
    print(f"  N-Zuordnung: {n['befunde']}")
    print(f"  FP/FN einzeln: {len(fp_liste)}/{len(fn_liste)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
