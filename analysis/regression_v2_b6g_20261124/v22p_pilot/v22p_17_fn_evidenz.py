"""V2-FN-Tabellenevidenz-Diagnose auf Dev379 (Experiment 4, read-only).

Fuer jede der 385 V2-False-Negatives (Dev379, V2 v2_timepoint_cb Nachzug)
wird geprueft, ob der Goldwert in den XML-Tabellen vorkommt und ob die
Fundstelle unabhaengig belegbar eindeutig ist. Klassen:

    table_exact_unique   genau ein Fund, Outcome/Arm/Zeitpunkt belegt
    table_multiple       mehrere Funde (oder Fund ohne unabhaengiges Target)
    table_wrong_timepoint Funde nur an anderen Zeitpunkten
    table_wrong_arm      Wert da, Armzuordnung unklar
    table_wrong_outcome  Wert da, Outcome-Zuordnung unklar
    text_only            nur im Fliesstext, nicht in Tabellen
    not_found            nirgends gefunden
    not_comparable       kein Vergleich moeglich

Prioritaet: not_comparable > not_found/text_only > wrong_outcome >
wrong_arm > wrong_timepoint > multiple > exact_unique.

Target-Versorgung (nur unabhaengige Quellen; die timepoint-Regel
"primaerer/letzter Zeitpunkt" in yun699_volltext_v2 wird IGNORIERT, weil sie
vom Tabelleninhalt abhaengt): manuelle Dev-Annotation (43 Records, Test
ausgeschlossen) und Zeitpunkt aus dem Outcome-Titel. Ohne Target ist keine
Einstufung als exact_unique moeglich.

Wertvergleich exakt nach Scorer-Logik (zahl, TOLERANZ 1e-6, Import).
Die Goldwertsuche ist ein Diagnoseinstrument, kein Korrektheitsbeweis.

Kontrollgruppe: alle V2-TP auf Dev379 durchlaufen denselben Baum.

Keine Modellaufrufe, keine Annotationen, keine Aenderung an Gold, Scorer,
Schema, Predictions oder Regeln.

Ausgabe: v22p_17_fn_evidenz.json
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
    CAPTION_ZEIT,
    passt_zum_ziel,
    zahlen_im_text,
    _spalten_zeitlabel,
    _tkey,
    _zeilen_zeitlabel,
)

AUSGESCHLOSSEN_TEST = {"yun2024:150", "yun2024:168", "yun2024:325", "yun2024:328"}


def _woerter(text: str) -> set[str]:
    """Woerter ab vier Zeichen (Wortpruefung aus v22p_08b, Messentscheidung)."""
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())}


def outcome_belegt(outcome: str, struktur: str) -> tuple[bool, str]:
    """Outcome-Bezug einer Fundstelle (streng: langes Wort oder zwei Treffer)."""
    ow, sw = _woerter(outcome), _woerter(struktur)
    gemeinsam = ow & sw
    if not gemeinsam:
        return False, "kein_gemeinsames_wort"
    if any(len(w) >= 6 for w in gemeinsam) or len(gemeinsam) >= 2:
        return True, "belegt:" + ",".join(sorted(gemeinsam)[:4])
    return False, "nur_kurze_woerter:" + ",".join(sorted(gemeinsam)[:4])


ARM_ROLLEN = {
    "intervention": {"intervention"},
    "comparator": {"comparator", "control", "placebo"},
}


def arm_belegt(arm: str, intervention: str, comparator: str, label: str) -> tuple[bool, str]:
    """Arm-Bezug einer Fundstelle (Messentscheidung, dokumentiert).

    Belegt, wenn das Label den Record-Armnamen oder genau die passende
    generische Rolle traegt. Beide Arme im Label (Klammerzellen) = unklar.
    Klammern bleiben erhalten, weil sie oft den zweiten Arm nennen;
    _tkey wuerde sie entfernen.
    """
    lab = " ".join((label or "").lower().replace("-", " ").split())
    if not lab:
        return False, "kein_label"
    name = intervention if arm == "intervention" else comparator
    namens_woerter = [w for w in _woerter(name) if len(w) >= 5]
    hat_name = any(w in lab for w in namens_woerter)
    rollen = ARM_ROLLEN.get(arm, set())
    andere = ARM_ROLLEN.get("comparator" if arm == "intervention"
                            else "intervention", set())
    hat_rolle = any(r in lab.split() or r in lab for r in rollen)
    hat_andere = any(r in lab for r in andere)
    if hat_name and not hat_andere:
        return True, "armname:" + name[:40]
    if hat_rolle and not hat_andere and not hat_name:
        return True, "rolle"
    if (hat_name or hat_rolle) and hat_andere:
        return False, "beide_arme_im_label"
    return False, "kein_armbezug"


def _outcome_titel_zeitpunkt(outcome: str) -> str:
    """Zeitpunkt aus dem Outcome-Titel (unabhaengig von Tabellen)."""
    if re.search(r"\bbaseline\b", outcome or "", re.IGNORECASE):
        return "baseline"
    try:
        from annotate_timepoints import zeitpunkt_aus_outcome  # noqa: E402
        return zeitpunkt_aus_outcome(outcome or "")
    except Exception:
        return ""


def klassifiziere(soll: float | None, target: str, funde: list[dict],
                  hat_tabelle: bool, texttreffer: bool, outcome: str,
                  arm: str, intervention: str, comparator: str,
                  struktur: str) -> tuple[str, str]:
    """Entscheidungsbaum fuer eine FN-Zelle (Prioritaet siehe Modulkopf)."""
    if soll is None:
        return "not_comparable", "goldwert_unlesbar"
    if not hat_tabelle:
        return "not_comparable", "keine_tabelle"
    if not funde:
        return ("text_only", "nur_fliesstext") if texttreffer else ("not_found", "kein_fund")
    ok_out, grund_out = outcome_belegt(outcome, struktur)
    if not ok_out:
        return "table_wrong_outcome", grund_out
    belegte = []
    for f in funde:
        ok_arm, _ = arm_belegt(arm, intervention, comparator,
                               (f.get("spalten_voll") or "") + " "
                               + (f.get("zeilen_voll") or ""))
        if ok_arm:
            belegte.append(f)
    if not belegte:
        return "table_wrong_arm", "arm_unklar_an_allen_funden"
    if not (target or "").strip():
        return "table_multiple", "fund_ohne_unabhaengiges_target"
    mit_zeit = [f for f in belegte if f["label"]]
    if not mit_zeit:
        return "table_multiple", "funde_ohne_zeitbezug"
    am_ziel = [f for f in mit_zeit if f["am_target"]]
    if not am_ziel:
        return "table_wrong_timepoint", "nur_andere_zeitpunkte"
    labels = {_tkey(f["label"]) for f in mit_zeit}
    if len(mit_zeit) == 1:
        return "table_exact_unique", "ein_fund_am_ziel"
    if len(labels) == 1:
        return "table_multiple", "mehrere_funde_gleicher_zeitpunkt"
    return "table_multiple", "funde_an_mehreren_zeitpunkten"


def selbsttest() -> int:
    n = 0
    assert outcome_belegt("High-energy snack intake", "High-energy snacks (pieces)")[0]
    n += 1
    assert not outcome_belegt("High-energy snack intake", "Fruit (pieces)")[0]
    n += 1
    assert not outcome_belegt("Body weight", "change from baseline")[0]
    n += 1
    assert arm_belegt("intervention", "Vitamin D supplementation", "Placebo",
                       "Mean of Vitamin D group")[0]
    n += 1
    assert not arm_belegt("intervention", "Vitamin D supplementation", "Placebo",
                           "Mean±SD of Post-test; Intervention (control)")[0]
    n += 1
    assert not arm_belegt("comparator", "Drug", "Placebo", "")[0]
    n += 1
    assert klassifiziere(None, "T", [], True, False, "O", "intervention",
                         "I", "C", "S")[0] == "not_comparable"
    n += 1
    assert klassifiziere(1.0, "T", [], False, False, "O", "intervention",
                         "I", "C", "S")[0] == "not_comparable"
    n += 1
    assert klassifiziere(1.0, "T", [], True, True, "O", "intervention",
                         "I", "C", "S")[0] == "text_only"
    n += 1
    assert klassifiziere(1.0, "T", [], True, False, "O", "intervention",
                         "I", "C", "S")[0] == "not_found"
    n += 1
    return n


def _fn_tp_mengen(records: list[dict], preds: dict) -> tuple[list, list]:
    """FN- und TP-Goldzellen exakt nach bewerte-Logik (feld_arm, 1:1)."""
    fn_zellen, tp_zellen = [], []
    for r in records:
        rid = r["record_id"]
        gold = [g for g in ((r.get("gold") or {}).get("cells")) or []
                if zahl(g.get("value")) is not None]
        vor = []
        for c in ((((preds.get(rid) or {}).get("predicted")) or {}).get("cells")) or []:
            w = zahl(c.get("value"))
            if w is not None:
                vor.append((schluessel(c, "feld_arm"), w))
        frei = [True] * len(vor)
        for g in gold:
            soll = zahl(g.get("value"))
            key = schluessel(g, "feld_arm")
            treffer = None
            for i, (vk, w) in enumerate(vor):
                if frei[i] and vk == key and abs(w - soll) <= TOLERANZ:
                    treffer = i
                    break
            if treffer is None:
                fn_zellen.append((r, g))
            else:
                frei[treffer] = False
                tp_zellen.append((r, g))
    return fn_zellen, tp_zellen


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


def _untersuche(paar: tuple[dict, dict], dokumente: dict, manuell: dict) -> dict:
    r, gz = paar
    rid = r["record_id"]
    dok_id = (r.get("document") or {}).get("id", "")
    if dok_id and dok_id not in dokumente:
        pfad = XML / f"{dok_id}.xml"
        dokumente[dok_id] = lade_dokument(pfad) if pfad.exists() else None
    dok = dokumente.get(dok_id)
    tabellen = dok.tabellen if dok else []
    soll = zahl(gz.get("value"))
    feld = str(gz.get("field", ""))
    arm = arm_von(gz)
    ctx = r.get("context") or {}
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
                zelle = tabelle.zelle(z, s)
                if zelle is None or not str(zelle.text or "").strip():
                    continue
                if soll is None:
                    continue
                zl_voll = ("" if header else
                             " ".join(t for t in (
                                 graph.label_je_zeile.get(z, ""),
                                 graph.gruppe_je_zeile.get(z, "")) if t))
                for n, prozent in zahlen_im_text(str(zelle.text)):
                    if abs(n - soll) <= TOLERANZ:
                        sp_label = sp_cache[s]
                        label = sp_label or zl
                        funde.append({
                            "tabelle": tabelle.tabelle_id,
                            "zeile": z, "spalte": s,
                            "bereich": "header" if header else "daten",
                            "zelltext": str(zelle.text)[:160],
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
        teile += [sp for t in tabellen for sp in
                  [sp for s in range(t.spalten_anzahl)
                   for sp in t.header_kette(s)]]
        teile += list(graph.label_je_zeile.values())
        teile += list(graph.gruppe_je_zeile.values())
        struktur += " ".join(t for t in teile if t) + " "

    texttreffer = False
    md_pfad = REPO / ((r.get("document") or {}).get("path") or "")
    if md_pfad.exists() and soll is not None:
        try:
            text = md_pfad.read_text(encoding="utf-8", errors="replace")
            texttreffer = any(abs(n - soll) <= TOLERANZ
                              for n, _ in zahlen_im_text(text))
        except OSError:
            texttreffer = False

    klasse, grund = klassifiziere(soll, target, funde, bool(tabellen),
                                  texttreffer, outcome, arm,
                                  intervention, comparator, struktur)
    caption_zeit = any(CAPTION_ZEIT.search(
        " ".join((t.caption or "") for t in tabellen)) for _ in [0]) \
        if funde else False
    return {
        "record_id": rid, "dokument": dok_id, "feld": feld, "arm": arm,
        "goldwert": gz.get("value"), "outcome": outcome[:120],
        "target": target, "target_quelle":
        "manuell" if rid in manuell else ("outcome_titel" if target else "kein"),
        "klasse": klasse, "grund": grund,
        "fundstellen": len(funde), "funde": funde,
        "texttreffer": texttreffer, "caption_zeit": caption_zeit,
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
    fn_paare, tp_paare = _fn_tp_mengen(records, preds)

    manuell = _manuelle_targets()
    dokumente: dict = {}
    fn_zeilen = [_untersuche(p, dokumente, manuell) for p in fn_paare]
    tp_zeilen = [_untersuche(p, dokumente, manuell) for p in tp_paare]

    def verteilung(zeilen: list[dict]) -> dict:
        return dict(sorted(Counter(z["klasse"] for z in zeilen).items()))

    def schnitt(zeilen: list[dict], merkmal: str) -> dict:
        return {k: dict(sorted(Counter(
            z["klasse"] for z in zeilen if z[merkmal] == k).items()))
            for k in sorted({z[merkmal] for z in zeilen})}

    ergebnis = {
        "zweck": "V2-FN-Tabellenevidenz-Diagnose auf Dev379 (Experiment 4)",
        "hinweis": ("Goldwertsuche ist Diagnose, kein Korrektheitsbeweis; "
                    "die timepoint-Regel wird ignoriert; ohne unabhaengiges "
                    "Target keine exact_unique-Einstufung; Target aus Outcome-"
                    "Titel oder manueller Dev-Annotation (Test ausgeschlossen)"),
        "selbsttest_faelle": geprueft,
        "dev379_records": len(records),
        "v2_bilanz": {"tp": bilanz["tp"], "fp": bilanz["fp"],
                      "fn": bilanz["fn"]},
        "erwartet": {"tp": 1086, "fp": 261, "fn": 385},
        "bilanz_konsistent": (bilanz["tp"], bilanz["fp"], bilanz["fn"])
        == (1086, 261, 385),
        "fn_gesamt": len(fn_zeilen),
        "tp_gesamt": len(tp_zeilen),
        "verteilung_fn": verteilung(fn_zeilen),
        "verteilung_tp_kontrolle": verteilung(tp_zeilen),
        "fn_nach_feldtyp": schnitt(fn_zeilen, "feld"),
        "fn_nach_arm": schnitt(fn_zeilen, "arm"),
        "fn_nach_targetquelle": schnitt(fn_zeilen, "target_quelle"),
        "rekonstruierbar": [z for z in fn_zeilen
                            if z["klasse"] == "table_exact_unique"],
        "fn": fn_zeilen,
        "tp_kontrolle": [{k: (v if k != "funde" else v[:2])
                          for k, v in z.items()} for z in tp_zeilen],
    }
    pfad = OUT / "v22p_17_fn_evidenz.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("fn", "tp_kontrolle", "rekonstruierbar",
                                   "fn_nach_feldtyp")},
                     ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
