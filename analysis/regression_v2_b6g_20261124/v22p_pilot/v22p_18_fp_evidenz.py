"""V2-FP-Evidenz-Diagnose auf Dev379 (Experiment 5, read-only).

Fuer jede der 261 V2-False-Positives (Dev379, V2 v2_timepoint_cb Nachzug)
wird geprueft, ob der vorhergesagte Wert in den XML-Tabellen oder im
Fliesstext belegt ist und ob die Fundstelle zu Outcome, Arm und Zeitpunkt
passt. Gleiche Pruefung fuer die 1086 V2-True-Positives als Kontrolle.

Klassen (genau eine primaere je Prediction):

    directly_supported       genau ein Tabellenfund, Outcome/Arm/Zeit belegt
    supported_with_context   Tabellenfund mit Arm/Outcome-Beleg ohne
                             unabhaengiges Target, oder nur Fliesstexttreffer
    directly_contradicted    Wert steht in der Tabelle eindeutig beim
                             Gegen-Arm (andere Armrolle belegt, eigene nicht)
    wrong_arm                Wert da, aber kein Fund belegt den
                             vorhergesagten Arm
    wrong_outcome            Wert da, aber Outcome-Bezug der Fundstelle fehlt
    wrong_timepoint          Outcome/Arm belegt, Target vorhanden, aber Funde
                             nur an anderen Zeitpunkten
    ambiguous                Outcome/Arm belegt, mehrere Funde oder Funde ohne
                             Zeitbezug bei vorhandenem Target
    no_evidence_found        weder Tabelle noch Fliesstext enthaelt den Wert
    not_comparable           keine Tabelle im Dokument

Prioritaet: not_comparable > wrong_outcome > directly_contradicted /
wrong_arm > wrong_timepoint > directly_supported > ambiguous >
supported_with_context / no_evidence_found.

Target-Versorgung (nur unabhaengige Quellen; die timepoint-Regel
"primaerer/letzter Zeitpunkt" in yun699_volltext_v2 wird IGNORIERT, weil sie
vom Tabelleninhalt abhaengt): manuelle Dev-Annotation (43 Records, Test
ausgeschlossen) und Zeitpunkt aus dem Outcome-Titel. Ohne Target ist keine
Einstufung als directly_supported moeglich; solche Faelle fallen nach
Arm/Outcome-Beleg unter supported_with_context oder ambiguous.

Wertvergleich exakt nach Scorer-Logik (zahl, TOLERANZ 1e-6, Import).
Die Fundsuche ist ein Diagnoseinstrument, kein Korrektheitsbeweis; ein Fund
belegt keine semantische Richtigkeit. Fehlende Evidenz (no_evidence_found)
ist kein Beweis fuer eine falsche Extraktion und kein automatisches Veto.

FP-Mengen exakt nach bewerte-Logik (feld_arm, 1:1, Greedy): Goldzellen mit
Zahlverbrauch, unverbrauchte Vorhersagezellen sind FP. Records ohne
bewertbare Goldzelle zaehlen nicht (zellen_ohne_gold). TP-Kontrolle mit
derselben Fundsuche am vorhergesagten Wert (bei TP identisch zum Goldwert
bis TOLERANZ).

Keine Modellaufrufe, keine Annotationen, keine Aenderung an Gold, Scorer,
Schema, Predictions, Regeln oder Veto-Mechanismen. Nur Diagnose.

Ausgabe: v22p_18_fp_evidenz.json
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
DEV43 = REPO / "public_benchmark/extended_benchmark/records/yun_dev.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
PILOT = OUT
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO / "public_benchmark/extended_benchmark"))
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(PILOT))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from metriken_20261121 import TOLERANZ, arm_von, schluessel, zahl  # noqa: E402
from v22p_15_gold_validierung import (  # noqa: E402
    passt_zum_ziel,
    zahlen_im_text,
    _spalten_zeitlabel,
    _tkey,
    _zeilen_zeitlabel,
)
from v22p_17_fn_evidenz import (  # noqa: E402
    _manuelle_targets as _manuelle_targets_fn,  # noqa: F401 (Referenz, ungenutzt)
    _outcome_titel_zeitpunkt,
    arm_belegt,
    outcome_belegt,
)

AUSGESCHLOSSEN_TEST = {"yun2024:150", "yun2024:168", "yun2024:325", "yun2024:328"}


def _manuelle_targets() -> dict[str, str]:
    ziele = {}
    for z in DEV43.read_text(encoding="utf-8").splitlines():
        if not z.strip():
            continue
        r = json.loads(z)
        if r["record_id"] in AUSGESCHLOSSEN_TEST:
            continue
        tp = r.get("timepoint") or {}
        if (tp.get("annotated") or tp.get("quelle")) and tp.get("target"):
            ziele[r["record_id"]] = str(tp["target"])
    return ziele


def klassifiziere_fp(wert: float | None, target: str, funde: list[dict],
                     hat_tabelle: bool, texttreffer: bool, outcome: str,
                     arm: str, intervention: str, comparator: str,
                     struktur: str) -> tuple[str, str]:
    """Entscheidungsbaum fuer eine V2-Prediction (Prioritaet siehe Modulkopf)."""
    if wert is None:
        return "not_comparable", "vorhersagwert_unlesbar"
    if not hat_tabelle:
        return "not_comparable", "keine_tabelle"
    if not funde:
        if texttreffer:
            return "supported_with_context", "nur_fliesstext"
        return "no_evidence_found", "weder_tabelle_noch_text"
    ok_out, grund_out = outcome_belegt(outcome, struktur)
    if not ok_out:
        return "wrong_outcome", grund_out
    belegte, gegen_belegte = [], []
    gegen = "comparator" if arm == "intervention" else (
        "intervention" if arm == "comparator" else "")
    for f in funde:
        label = (f.get("spalten_voll") or "") + " " + (f.get("zeilen_voll") or "")
        ok_arm, _ = arm_belegt(arm, intervention, comparator, label)
        if ok_arm:
            belegte.append(f)
            continue
        if gegen:
            ok_gegen, _ = arm_belegt(gegen, intervention, comparator, label)
            if ok_gegen:
                gegen_belegte.append(f)
    if not belegte:
        if gegen_belegte:
            return "directly_contradicted", "wert_eindeutig_beim_gegen_arm"
        return "wrong_arm", "arm_unklar_an_allen_funden"
    if not (target or "").strip():
        return "supported_with_context", "fund_ohne_unabhaengiges_target"
    mit_zeit = [f for f in belegte if f["label"]]
    if not mit_zeit:
        return "ambiguous", "belegte_funde_ohne_zeitbezug"
    am_ziel = [f for f in mit_zeit if f["am_target"]]
    if not am_ziel:
        return "wrong_timepoint", "nur_andere_zeitpunkte"
    if len(mit_zeit) == 1:
        return "directly_supported", "ein_fund_am_ziel"
    labels = {_tkey(f["label"]) for f in mit_zeit}
    if len(labels) == 1:
        return "ambiguous", "mehrere_funde_gleicher_zeitpunkt"
    return "ambiguous", "funde_an_mehreren_zeitpunkten"


def selbsttest() -> int:
    n = 0
    assert klassifiziere_fp(None, "T", [], True, False, "O", "intervention",
                            "I", "C", "S")[0] == "not_comparable"
    n += 1
    assert klassifiziere_fp(1.0, "T", [], False, False, "O", "intervention",
                            "I", "C", "S")[0] == "not_comparable"
    n += 1
    assert klassifiziere_fp(1.0, "T", [], True, True, "O", "intervention",
                            "I", "C", "S")[0] == "supported_with_context"
    n += 1
    assert klassifiziere_fp(1.0, "T", [], True, False, "O", "intervention",
                            "I", "C", "S")[0] == "no_evidence_found"
    n += 1
    f = [{"label": "Post-test", "am_target": True, "spalten_voll": "x",
          "zeilen_voll": "y"}]
    # Outcome ohne Beleg -> wrong_outcome (Struktur ohne Outcome-Wort)
    assert klassifiziere_fp(1.0, "Post-test", f, True, False, "Body weight",
                            "intervention", "Vitamin D", "Placebo",
                            "ganz andere Struktur worte")[0] == "wrong_outcome"
    n += 1
    # Gegen-Arm belegt -> directly_contradicted
    f2 = [{"label": "Post-test", "am_target": True,
           "spalten_voll": "Placebo group mean", "zeilen_voll": "Post-test"}]
    k, _ = klassifiziere_fp(1.0, "Post-test", f2, True, False, "Placebo group",
                            "intervention", "Vitamin D supplementation",
                            "Placebo",
                            "Placebo group mean Post-test Vitamin D")
    assert k == "directly_contradicted", k
    n += 1
    # Vorhergesagter Arm nirgends belegt -> wrong_arm
    f3 = [{"label": "Post-test", "am_target": True,
           "spalten_voll": "Total sample", "zeilen_voll": "Post-test"}]
    k, _ = klassifiziere_fp(1.0, "Post-test", f3, True, False, "Total sample",
                            "intervention", "Vitamin D supplementation",
                            "Placebo", "Total sample Post-test")
    assert k == "wrong_arm", k
    n += 1
    # Arm belegt, kein Target -> supported_with_context
    f4 = [{"label": "Post-test", "am_target": False,
           "spalten_voll": "Vitamin D group", "zeilen_voll": "Post-test"}]
    k, _ = klassifiziere_fp(1.0, "", f4, True, False, "Vitamin D group",
                            "intervention", "Vitamin D supplementation",
                            "Placebo", "Vitamin D group Post-test")
    assert k == "supported_with_context", k
    n += 1
    # Arm belegt, Target vorhanden, nur andere Zeitpunkte -> wrong_timepoint
    f5 = [{"label": "Baseline", "am_target": False,
           "spalten_voll": "Vitamin D group", "zeilen_voll": "Baseline"}]
    k, _ = klassifiziere_fp(1.0, "Post-test", f5, True, False,
                            "Vitamin D group", "intervention",
                            "Vitamin D supplementation", "Placebo",
                            "Vitamin D group Baseline Post-test")
    assert k == "wrong_timepoint", k
    n += 1
    # Ein Fund am Ziel -> directly_supported
    f6 = [{"label": "Post-test", "am_target": True,
           "spalten_voll": "Vitamin D group", "zeilen_voll": "Post-test"}]
    k, _ = klassifiziere_fp(1.0, "Post-test", f6, True, False,
                            "Vitamin D group", "intervention",
                            "Vitamin D supplementation", "Placebo",
                            "Vitamin D group Post-test")
    assert k == "directly_supported", k
    n += 1
    # Mehrere Funde -> ambiguous
    f7 = [dict(f6[0]), dict(f6[0])]
    f7[1] = dict(f7[1])
    f7[1]["label"] = "Follow-up"
    f7[1]["am_target"] = False
    k, _ = klassifiziere_fp(1.0, "Post-test", f7, True, False,
                            "Vitamin D group", "intervention",
                            "Vitamin D supplementation", "Placebo",
                            "Vitamin D group Post-test Follow-up")
    assert k == "ambiguous", k
    n += 1
    return n


def _fp_tp_mengen(records: list[dict], preds: dict):
    """FP- und TP-Predictions exakt nach bewerte-Logik (feld_arm, 1:1).

    Gibt (fp_zeilen, tp_zeilen) zurueck: fp_zeilen als (record, pred_zelle,
    goldwert_gleicher_key_oder_None, fp_typ); tp_zeilen als
    (record, pred_zelle, gold_zelle).
    """
    fp_zeilen, tp_zeilen = [], []
    for r in records:
        gold = [g for g in ((r.get("gold") or {}).get("cells")) or []
                if zahl(g.get("value")) is not None]
        if not gold:
            continue  # wie bewerte: zellen_ohne_gold, keine FP
        vor = []
        for c in ((((preds.get(r["record_id"]) or {}).get("predicted")) or {}).get("cells")) or []:
            w = zahl(c.get("value"))
            if w is not None:
                vor.append((c, schluessel(c, "feld_arm"), w))
        frei = [True] * len(vor)
        gold_keys = {schluessel(g, "feld_arm") for g in gold}
        verbraucht_fuer = {}
        for g in gold:
            soll = zahl(g.get("value"))
            key = schluessel(g, "feld_arm")
            treffer = None
            for i, (_, vk, w) in enumerate(vor):
                if frei[i] and vk == key and abs(w - soll) <= TOLERANZ:
                    treffer = i
                    break
            if treffer is not None:
                frei[treffer] = False
                verbraucht_fuer[treffer] = g
                tp_zeilen.append((r, vor[treffer][0], g))
        goldwerte = {}
        for g in gold:
            goldwerte.setdefault(schluessel(g, "feld_arm"), zahl(g.get("value")))
        for i, (c, vk, w) in enumerate(vor):
            if not frei[i]:
                continue
            if vk not in gold_keys:
                typ = "fp_fremdschluessel"
            elif any(not frei[j] and vor[j][1] == vk for j in range(len(vor))):
                typ = "fp_dublette"
            else:
                typ = "fp_wert"
            fp_zeilen.append((r, c, goldwerte.get(vk), typ))
    return fp_zeilen, tp_zeilen


def _untersuche(record: dict, zelle: dict, dokumente: dict, manuell: dict) -> dict:
    rid = record["record_id"]
    dok_id = (record.get("document") or {}).get("id", "")
    if dok_id and dok_id not in dokumente:
        pfad = XML / f"{dok_id}.xml"
        dokumente[dok_id] = lade_dokument(pfad) if pfad.exists() else None
    dok = dokumente.get(dok_id)
    tabellen = dok.tabellen if dok else []
    pred_wert = zahl(zelle.get("value"))
    feld = str(zelle.get("field", ""))
    arm = arm_von(zelle)
    ctx = record.get("context") or {}
    outcome = str(ctx.get("outcome", ""))
    intervention = str(ctx.get("intervention", ""))
    comparator = str(ctx.get("comparator", ""))
    target = manuell.get(rid, "") or _outcome_titel_zeitpunkt(outcome)

    funde, strukturen = [], []
    graphen = {}
    for tabelle in tabellen:
        graph = baue_graph(tabelle)
        graphen[tabelle.tabelle_id] = graph
        sp_cache = {s: _spalten_zeitlabel(tabelle, s)
                    for s in range(tabelle.spalten_anzahl)}
        sp_voll = {s: " | ".join(tabelle.header_kette(s))
                   for s in range(tabelle.spalten_anzahl)}
        for z in range(tabelle.zeilen_anzahl):
            header = z in tabelle.header_zeilen
            zl = "" if header else _zeilen_zeitlabel(graph, z)
            for s in range(tabelle.spalten_anzahl):
                zelle_t = tabelle.zelle(z, s)
                if zelle_t is None or not str(zelle_t.text or "").strip():
                    continue
                if pred_wert is None:
                    continue
                zl_voll = ("" if header else
                           " ".join(t for t in (
                               graph.label_je_zeile.get(z, ""),
                               graph.gruppe_je_zeile.get(z, "")) if t))
                for n, prozent in zahlen_im_text(str(zelle_t.text)):
                    if abs(n - pred_wert) <= TOLERANZ:
                        sp_label = sp_cache[s]
                        label = sp_label or zl
                        funde.append({
                            "tabelle": tabelle.tabelle_id,
                            "zeile": z, "spalte": s,
                            "bereich": "header" if header else "daten",
                            "zelltext": str(zelle_t.text)[:160],
                            "prozent": prozent,
                            "spaltenlabel": sp_label, "zeilenlabel": zl,
                            "spalten_voll": sp_voll[s][:200],
                            "zeilen_voll": zl_voll[:200],
                            "label": label,
                            "am_target": bool(label) and bool(target)
                            and passt_zum_ziel(target, label),
                        })

    struktur = ""
    for tabelle in tabellen:
        graph = graphen[tabelle.tabelle_id]
        teile = [tabelle.caption or "", getattr(graph, "abschnitt", "")]
        teile += [sp for s in range(tabelle.spalten_anzahl)
                  for sp in tabelle.header_kette(s)]
        teile += list(graph.label_je_zeile.values())
        teile += list(graph.gruppe_je_zeile.values())
        struktur += " ".join(t for t in teile if t) + " "

    texttreffer = False
    md_pfad = REPO / ((record.get("document") or {}).get("path") or "")
    if md_pfad.exists() and pred_wert is not None:
        try:
            text = md_pfad.read_text(encoding="utf-8", errors="replace")
            texttreffer = any(abs(n - pred_wert) <= TOLERANZ
                              for n, _ in zahlen_im_text(text))
        except OSError:
            texttreffer = False

    klasse, grund = klassifiziere_fp(pred_wert, target, funde, bool(tabellen),
                                     texttreffer, outcome, arm,
                                     intervention, comparator, struktur)
    return {
        "record_id": rid, "dokument": dok_id, "feld": feld, "arm": arm,
        "vorhersagwert": zelle.get("value"), "outcome": outcome[:120],
        "target": target, "target_quelle":
        "manuell" if rid in manuell else ("outcome_titel" if target else "kein"),
        "klasse": klasse, "grund": grund,
        "fundstellen": len(funde), "funde": funde,
        "texttreffer": texttreffer,
    }


def main() -> int:
    geprueft = selbsttest()
    alle = {}
    for z in REC699.read_text(encoding="utf-8").splitlines():
        if z.strip():
            r = json.loads(z)
            alle[r["record_id"]] = r
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    dev_ids = [str(x.get("record_id")) for x in runs]
    records = [alle[k] for k in dev_ids if k in alle]
    preds = {}
    for z in V2.read_text(encoding="utf-8").splitlines():
        if z.strip():
            r = json.loads(z)
            preds[r["record_id"]] = r

    from metriken_20261121 import bewerte  # noqa: E402
    bilanz = bewerte(records, preds, modus="feld_arm",
                     umfang="end_to_end", toleranz=TOLERANZ)
    fp_paare, tp_paare = _fp_tp_mengen(records, preds)

    manuell = _manuelle_targets()
    dokumente: dict = {}
    fp_zeilen = []
    for (r, c, goldwert, typ) in fp_paare:
        d = _untersuche(r, c, dokumente, manuell)
        d["goldwert_gleicher_key"] = goldwert
        d["fp_typ"] = typ
        fp_zeilen.append(d)
    tp_zeilen = [_untersuche(r, c, dokumente, manuell) for (r, c, _) in tp_paare]

    def verteilung(zeilen: list[dict]) -> dict:
        return dict(sorted(Counter(z["klasse"] for z in zeilen).items()))

    def schnitt(zeilen: list[dict], merkmal: str) -> dict:
        return {str(k): dict(sorted(Counter(
            z["klasse"] for z in zeilen if str(z[merkmal]) == str(k)).items()))
            for k in sorted({str(z[merkmal]) for z in zeilen})}

    veto_kandidaten = {"directly_contradicted", "wrong_arm", "wrong_outcome",
                       "wrong_timepoint"}
    fp_veto = [z for z in fp_zeilen if z["klasse"] in veto_kandidaten]
    tp_veto = [z for z in tp_zeilen if z["klasse"] in veto_kandidaten]
    fp_ablehnung = [z for z in fp_zeilen if z["klasse"] == "directly_contradicted"]
    tp_ablehnung = [z for z in tp_zeilen if z["klasse"] == "directly_contradicted"]
    fp_gestuetzte = [z for z in fp_zeilen if z["klasse"] == "directly_supported"]
    tp_gestuetzte = [z for z in tp_zeilen if z["klasse"] == "directly_supported"]

    ergebnis = {
        "zweck": "V2-FP-Evidenz-Diagnose auf Dev379 (Experiment 5)",
        "hinweis": ("Fundsuche ist Diagnose, kein Korrektheitsbeweis; "
                    "die timepoint-Regel wird ignoriert; ohne unabhaengiges "
                    "Target keine directly_supported-Einstufung; Target aus "
                    "Outcome-Titel oder manueller Dev-Annotation (Test "
                    "ausgeschlossen); no_evidence_found ist kein Veto-Grund."),
        "selbsttest_faelle": geprueft,
        "dev379_records": len(records),
        "v2_bilanz": {"tp": bilanz["tp"], "fp": bilanz["fp"],
                      "fn": bilanz["fn"]},
        "erwartet": {"tp": 1086, "fp": 261, "fn": 385},
        "bilanz_konsistent": (bilanz["tp"], bilanz["fp"], bilanz["fn"])
        == (1086, 261, 385),
        "fp_rekonstruiert": len(fp_zeilen),
        "tp_rekonstruiert": len(tp_zeilen),
        "fp_bilanz_detail": {"fp_wert": bilanz["fp_wert"],
                             "fp_fremdschluessel": bilanz["fp_fremdschluessel"],
                             "fp_dublette": bilanz["fp_dublette"]},
        "verteilung_fp": verteilung(fp_zeilen),
        "verteilung_tp_kontrolle": verteilung(tp_zeilen),
        "fp_nach_feldtyp": schnitt(fp_zeilen, "feld"),
        "fp_nach_arm": schnitt(fp_zeilen, "arm"),
        "fp_nach_typ": schnitt(fp_zeilen, "fp_typ"),
        "fp_nach_targetquelle": schnitt(fp_zeilen, "target_quelle"),
        "tp_nach_feldtyp": schnitt(tp_zeilen, "feld"),
        "veto_kandidaten": sorted(veto_kandidaten),
        "hypothetisch_veto_weit": {
            "fp_getroffen": len(fp_veto),
            "tp_verloren": len(tp_veto),
            "precision_unter_getroffenen": (
                round(len(tp_veto) / max(len(fp_veto) + len(tp_veto), 1), 4)),
        },
        "hypothetisch_veto_eng": {
            "fp_getroffen": len(fp_ablehnung),
            "tp_verloren": len(tp_ablehnung),
        },
        "direkt_gestuetzt": {"fp": len(fp_gestuetzte), "tp": len(tp_gestuetzte)},
        "fp": fp_zeilen,
        "tp_kontrolle": [{k: (v if k != "funde" else v[:2])
                          for k, v in z.items()} for z in tp_zeilen],
    }
    pfad = OUT / "v22p_18_fp_evidenz.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("fp", "tp_kontrolle")},
                     ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
