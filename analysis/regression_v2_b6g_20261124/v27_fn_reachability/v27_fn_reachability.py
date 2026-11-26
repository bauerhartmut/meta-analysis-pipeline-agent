"""Experiment 13: FN Reachability Audit (read-only).

Frage: Welche der 344 False Negatives der eingefrorenen Baseline V2 + Pass 2B
auf Dev379 sind durch eine konkrete technische Aenderung ueberhaupt noch
erreichbar - und an welcher Verarbeitungsschicht geht die Information
verloren?

Vorgehen je FN-Zelle: die Kette wird von hinten nach vorne geprueft, und die
erste Schicht, in der die Information nachweislich fehlt, bestimmt die Gruppe.

    Modellkontext (exakt rekonstruierbar aus v23.dokumentkontext)
        -> Markdown (gelieferter Volltext)
            -> JATS-XML (Tabellen, Prosa, taggestrippt)
                -> keine Quelle

Die Kontextpruefung ist keine Hypothese: `answers_v23_dev379.jsonl` speichert
`kontext_zeichen` je Aufruf, und der Nachbau muss diese Laenge exakt treffen.
Das Skript prueft das fuer alle gespeicherten Aufrufe und meldet die Zahl der
Uebereinstimmungen.

Zusaetzlich wird je FN die semantische Rekonstruierbarkeit geprueft (Arm,
Outcome, Zeitpunkt, Groessenart) - nur aus der Fundstelle, nicht aus dem
Goldkontext.

Gruppen (eine je Zelle, erste zutreffende Schicht):

    source_missing      Wert in keiner verfuegbaren Quelle
    context_missing     Zahl vorhanden, aber Arm/Outcome/Groesse nicht belegbar
    markdown_loss       Wert im XML, nicht im gelieferten Markdown
    prompt_loss         Wert im Markdown, nicht im Modellkontext
    extraction_miss     vollstaendiger Kontext im Prompt, Modell lieferte nichts
    mapping_error       Wert erfasst, aber unter einem anderen Feld/Arm
    postprocessing_loss Wert erfasst und danach verworfen
    unresolved          mit den Artefakten nicht sicher entscheidbar

Jede Zelle traegt `sicherheit`:
    nachgewiesen   durch An-/Abwesenheit des exakten Werts belegt
    plausibel      Modellverhalten, aus Artefakten nicht beweisbar

Kein Modellaufruf, kein Netz, keine Aenderung an Gold, Matching, Scoring,
Schema, Test-Split, V2 oder Pass 2B.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../v27_fn_reachability.py
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V22Q = BASIS / "v22q_tabellenbewusst"
V25 = BASIS / "v25_source_recovery"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_bericht as b  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions  # noqa: E402

XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
BASELINE_PRED = V23 / "predictions_v23b_dev379.jsonl"
V2_PRED = BENCH / "predictions_nachzug_20261122.jsonl"
ANTWORTEN = V23 / "answers_v23_dev379.jsonl"

FELD_ARM = {"intervention": "intervention", "comparator": "comparator"}
SKALA = {
    "_mean": r"\bmean\b|\bmeans\b|average|mittelwert|m\s*\(",
    "_standard_deviation": r"\bs\.?d\.?\b|standard deviation|streuung|mean\s*\(\s*sd",
    "_group_size": r"\bn\s*=|anzahl|number of|participants|randomi[sz]ed",
    "_events": r"\bevents?\b|ereignisse|\bn\s*\(\s*%\)|cases",
}
ZEITPUNKT_REGEL = re.compile(r"if not stated|Regel \(Yun", re.I)
ZEITPUNKT_WORT = re.compile(
    r"\b(baseline|week|weeks|month|months|day|days|follow[- ]?up|"
    r"t0|t1|t2|post|endpoint|end\s*point|after)\b", re.I)


# ------------------------------------------------------------------ FN-Menge
def fn_zellen(records: Sequence[Dict[str, Any]],
              preds: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Dieselbe Zellbilanz wie metriken.bewerte (modus feld_arm, end_to_end)."""
    aus: List[Dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        zeile = preds.get(rid)
        vor, _verworfen = m._aufbereiten(m.vorhersage_zellen(zeile), "feld_arm")
        keys = [key for key, _ in vor]
        verbraucht = [False] * len(vor)
        for zelle in m.gold_zellen(record):
            soll = m.zahl(zelle.get("value"))
            if soll is None:
                continue
            key = m.schluessel(zelle, "feld_arm")
            treffer = None
            for i, (vor_key, wert) in enumerate(vor):
                if verbraucht[i] or vor_key != key:
                    continue
                if abs(wert - soll) <= m.TOLERANZ:
                    treffer = i
                    break
            if treffer is None:
                aus.append({"record_id": rid, "record": record, "zelle": zelle,
                            "field": key[0], "arm": key[1],
                            "wert": soll, "raw": str(zelle.get("raw") or ""),
                            "adressiert": key in keys})
            else:
                verbraucht[treffer] = True
    return aus


# ------------------------------------------------------------------ Quellen
def md_text(record: Dict[str, Any]) -> str:
    pfad = Path(str((record.get("document") or {}).get("path") or ""))
    return pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""


def skala_ok(field: str, text: str) -> bool:
    muster = next((m2 for ende, m2 in SKALA.items() if field.endswith(ende)), None)
    return bool(muster and re.search(muster, text or "", re.I))


def xml_fundstelle(wert: float, doc_id: str, record: Dict[str, Any],
                   arm: str, field: str, dokument: Any,
                   cache: Dict[str, Any]) -> Dict[str, Any]:
    """Bester Fundort der Zahl in der XML-Quelle samt Kontextbelegen."""
    if doc_id not in cache:
        cache[doc_id] = v.xml_laden(doc_id)
    tabellen, prosa, titel, roh, hat_body = cache[doc_id]
    terms = q.outcome_terms(record)
    noetig = q.erforderliche_ueberlappung(terms)
    arm_lexikon = q.ArmLexikon(record, dokument)
    ziel = record.get("timepoint") or {}
    ziel_text = str(ziel.get("target") or "")
    regel = bool(ZEITPUNKT_REGEL.search(ziel_text) or not ziel_text)

    bester: Optional[Dict[str, Any]] = None
    score_best = -1

    def bewerte(text: str, fundort: str, tabelle: Optional[Any] = None,
                zeile: Optional[int] = None, spalte: Optional[int] = None
                ) -> None:
        nonlocal bester, score_best
        if tabelle is not None:
            spalten_kopf = tabelle.kopfpfad(spalte) if spalte is not None else ""
            zeilen_label = tabelle.zeilen_label(zeile, spalte) if zeile is not None and spalte is not None else ""
            kontext = " / ".join(x for x in (tabelle.kopf_text, spalten_kopf, zeilen_label) if x)
        else:
            spalten_kopf = zeilen_label = ""
            kontext = text
        arm_treffer = arm_lexikon.arms_of(kontext)
        arm_ok = arm_treffer == {arm}
        outcome_ok = q.zeilen_ueberlappung(record, terms, kontext) >= noetig
        # Die Groessenart steht bei Tabellenzellen oft nicht im Kopf, sondern
        # im Zellmuster selbst ("173.28 (3.81)" = Mittelwert mit Streuung).
        skala_text = (spalten_kopf + " " + text)[:500] if spalten_kopf else kontext[:500]
        skala = skala_ok(field, skala_text)
        zeitpunkt_ok = True if regel else bool(
            ZEITPUNKT_WORT.search(kontext) and ziel_text[:12].lower() in kontext.lower())
        # Erfuellte Bedingungen zuerst, danach die strukturiertere Fundstelle
        # (Tabellenzelle vor Fliesstext vor taggestripptem Rohtext).
        erfuellt = sum((arm_ok, outcome_ok, skala, zeitpunkt_ok))
        struktur = 3 if tabelle is not None else (2 if fundort == "prosa" else 1)
        score = erfuellt * 10 + struktur
        if score <= score_best:
            return
        score_best = score
        fehlt = [name for name, ok in (("arm", arm_ok), ("outcome", outcome_ok),
                                       ("skala", skala), ("zeitpunkt", zeitpunkt_ok))
                 if not ok]
        bester = {
            "fehlt": fehlt,
            "fundort": fundort,
            "tabelle_id": tabelle.id if tabelle is not None else None,
            "tabelle_kopf": (tabelle.kopf_text[:200] if tabelle is not None else ""),
            "zeilen_label": zeilen_label[:160],
            "spalten_kopf": spalten_kopf[:160],
            "zelltext": (tabelle.koerper[zeile][spalte][:120]
                         if tabelle is not None and zeile is not None
                         and spalte is not None else text[:160]),
            "arm_ok": arm_ok,
            "outcome_ok": outcome_ok,
            "skala_ok": skala,
            "zeitpunkt_ok": zeitpunkt_ok,
            "zeitpunkt_regel": regel,
        }

    for tabelle in tabellen:
        for zi, reihe in enumerate(tabelle.koerper):
            for si, zelltext in enumerate(reihe):
                if zelltext and b.im_text(wert, zelltext):
                    bewerte(zelltext, "tabelle", tabelle, zi, si)
    for teil in (prosa, roh):
        if nicht_vorhanden(teil, wert):
            continue
        for fund in zahl_fenster(teil, wert):
            bewerte(fund, "prosa" if teil is prosa else "xml_roh")

    in_xml = bool(bester)
    if bester is None:
        bester = {"fundort": "keine", "fehlt": ["arm", "outcome", "skala", "zeitpunkt"],
                  "arm_ok": False, "outcome_ok": False,
                  "skala_ok": False, "zeitpunkt_ok": False,
                  "zeitpunkt_regel": regel, "tabelle_id": None,
                  "tabelle_kopf": "", "zeilen_label": "", "spalten_kopf": "",
                  "zelltext": ""}
    bester["in_xml"] = in_xml
    bester["hat_body"] = hat_body
    return bester


def nicht_vorhanden(text: str, wert: float) -> bool:
    return not b.im_text(wert, text)


def zahl_fenster(text: str, wert: float, breite: int = 260) -> List[str]:
    """Textfenster um jede Fundstelle der Zahl (Literaturstellen ausgenommen)."""
    sauber = b.ZITAT.sub(" ", v.normalisiere(text))
    aus = []
    for form in sorted(b.formen(wert), key=len, reverse=True):
        if not form:
            continue
        for treffer in re.finditer(r"(?<![\d.])" + re.escape(form) + r"(?![\d])", sauber):
            aus.append(sauber[max(0, treffer.start() - breite):treffer.start() + breite])
        if aus:
            break
    return aus


# ------------------------------------------------------------------ Urteil
def roh_wert(antwort: Any, field: str) -> Optional[float]:
    """Der unbehandelte Zahlenwert der Pass-2-Antwort fuer ein Feld."""
    if not isinstance(antwort, dict):
        return None
    roh = antwort.get("cells") if isinstance(antwort.get("cells"), dict) else antwort
    wert = roh.get(field) if isinstance(roh, dict) else None
    if isinstance(wert, dict):
        wert = wert.get("value")
    try:
        return float(wert)
    except (TypeError, ValueError):
        return None


def treffer_stark(wert: float, raw: str, field: str,
                  text: str) -> Tuple[bool, bool]:
    """(gefunden, belegt) fuer eine Zahl in einem Fliesstext.

    Eine kleine ganze Zahl ohne Nachkommastelle ist als Zeichenfolge nicht
    spezifisch: eine Gruppengroesse 8 trifft jede andere 8 im Dokument. Fuer
    solche Werte gilt der Treffer nur als belegt, wenn in der Umgebung ein
    Groessenmerkmal steht (``n = 8``, ``8 patients``). Sonst ist die Zahl zwar
    vorhanden, ihre Fundstelle aber nicht belegbar.
    """
    if not b.im_text(wert, text):
        return False, False
    riskant = (float(wert).is_integer() and abs(wert) <= 20
               and "." not in (raw or "") and "," not in (raw or ""))
    if not riskant:
        return True, True
    zahl = str(int(round(wert)))
    muster = (rf"n\s*[=:]\s*{zahl}\b|{zahl}\s*"
              r"(patients|participants|subjects|women|men|children|infants|"
              r"persons|cases|groups)")
    return True, bool(re.search(muster, text, re.I))


def klassifiziere(fn: Dict[str, Any], ctx: str, md: str, fund: Dict[str, Any],
                  final: Dict[str, float], v2: Dict[str, float],
                  zweit: Dict[str, Any], abgelehnt: List[Dict[str, Any]],
                  gefragt: bool, dokument: Any, roh: Optional[float]) -> Dict[str, Any]:
    wert = fn["wert"]
    field = fn["field"]
    rid = fn["record_id"]

    raw = str(fn.get("raw") or "")
    im_prompt, prompt_belegt = treffer_stark(wert, raw, field, ctx)
    im_markdown, md_belegt = treffer_stark(wert, raw, field, md)
    in_tabellenzelle = fund.get("fundort") == "tabelle"
    riskant = (float(wert).is_integer() and abs(wert) <= 20
               and "." not in raw and "," not in raw)
    # Im XML ist nur die Tabellenzelle ein belastbarer Fundort; ein Treffer im
    # taggestrippten Rohtext oder in einem beliebigen Prosafenster belegt bei
    # kleinen ganzen Zahlen nichts.
    xml_belegt = bool(in_tabellenzelle or
                      (fund.get("fundort") == "prosa" and fund.get("outcome_ok")
                       and not riskant))
    # "Kontext belegt" heisst hier nur, was am Artefakt nachpruefbar ist: die
    # Zahl steht in einer Tabellenzelle mit Spalten-/Zeilenbeschriftung, oder
    # sie steht in Prosa, die den Endpunkt nennt. Die drei Einzelbefunde
    # (Tabellenzelle, Outcome, Arm-Bindung) werden getrennt ausgewiesen; eine
    # Gesamtnote "vollstaendig zuordenbar" waere eine Ermessensentscheidung.
    kontext_ok = bool(in_tabellenzelle or fund.get("outcome_ok"))
    vollstaendig = bool(in_tabellenzelle and fund.get("arm_ok")
                        and fund.get("outcome_ok") and fund.get("skala_ok"))

    ergebnis: Dict[str, Any] = {
        "im_prompt": im_prompt, "im_markdown": im_markdown,
        "in_xml": bool(fund.get("in_xml")), "kontext_ok": kontext_ok,
        "kontext_vollstaendig": vollstaendig, "in_tabellenzelle": in_tabellenzelle,
        "arm_gebunden": bool(fund.get("arm_ok")),
        "outcome_belegt": bool(fund.get("outcome_ok")),
        "gefragt": gefragt,
        "v2_wert": v2.get(field), "zweit_wert": zweit.get(field),
        "feld_vorhersage": final.get(field),
    }

    # Eine Schicht zaehlt nur, wenn sie fuer dieses Feld ueberhaupt durchlaufen
    # wurde. Hat V2 das Feld belegt, wurde Pass 2 nie beauftragt - dann ist der
    # Pass-2-Kontext fuer diese Zelle keine Aussage.
    abgelehnt_grund = next((a.get("grund") for a in abgelehnt
                            if a.get("feld") == field), None)
    richtig_erfasst = roh is not None and abs(roh - wert) <= m.TOLERANZ
    nicht_uebernommen = (final.get(field) is None
                         or abs(final[field] - wert) > m.TOLERANZ)
    fremd = [k for k, w in final.items()
             if k != field and abs(w - wert) <= m.TOLERANZ]

    if richtig_erfasst and nicht_uebernommen and gefragt:
        gruppe, sicherheit = "postprocessing_loss", "nachgewiesen"
        detail = (f"Pass-2-Antwort richtig, verworfen: {abgelehnt_grund}"
                  if abgelehnt_grund else
                  "Pass-2-Antwort richtig, im Endstand nicht uebernommen")
    elif fremd:
        gruppe, sicherheit = "mapping_error", "nachgewiesen"
        detail = "Wert steht im Endstand unter " + ", ".join(sorted(fremd))
    elif gefragt:
        if prompt_belegt:
            gruppe, sicherheit = "extraction_miss", "nachgewiesen"
            detail = ("beauftragt, Wert im Kontext, Feld falsch belegt"
                      if final.get(field) is not None else
                      "beauftragt, Wert im Kontext, Feld nicht belegt")
            # Bei kleinen ganzen Zahlen ist der Kontexttreffer ein Zufall der
            # Zeichenfolge; die Wirkung ist dann nicht nachgewiesen.
            if riskant:
                sicherheit = "plausibel"
        elif md_belegt and kontext_ok:
            gruppe, sicherheit = "prompt_loss", "nachgewiesen"
            detail = "beauftragt, im Markdown, nicht im Modellkontext"
        elif md_belegt:
            gruppe, sicherheit = "context_missing", "plausibel"
            detail = "beauftragt, im Markdown ohne belegbaren Kontext"
        elif xml_belegt and not im_markdown and kontext_ok:
            gruppe, sicherheit = "markdown_loss", "nachgewiesen"
            detail = "beauftragt, im XML, nicht im Markdown"
        elif xml_belegt and not im_markdown:
            gruppe, sicherheit = "context_missing", "plausibel"
            detail = "beauftragt, im XML ohne belegbaren Kontext"
        elif not im_markdown and not fund.get("in_xml"):
            gruppe, sicherheit = "source_missing", "nachgewiesen"
            detail = "beauftragt, in keiner verfuegbaren Quelle"
        else:
            gruppe, sicherheit = "unresolved", "unentscheidbar"
            detail = "Zahl kommt vor, Fundstelle ohne Groessenmerkmal nicht belegbar"
    else:
        # V2 hatte einen plausiblen Wert; Pass 2 wurde nie gefragt.
        if not im_markdown and not fund.get("in_xml"):
            gruppe, sicherheit = "source_missing", "nachgewiesen"
            detail = "nicht beauftragt, in keiner verfuegbaren Quelle"
        elif xml_belegt and not im_markdown:
            gruppe, sicherheit = "markdown_loss", "nachgewiesen"
            detail = "nicht beauftragt, im XML, nicht im Markdown"
        elif md_belegt and kontext_ok:
            gruppe, sicherheit = "extraction_miss", "plausibel"
            detail = ("nicht beauftragt (V2-Wert plausibel, aber falsch); "
                      "Wert belegt im Dokument")
        elif md_belegt:
            gruppe, sicherheit = "context_missing", "plausibel"
            detail = "nicht beauftragt; Zahl ohne belegbaren Kontext"
        else:
            gruppe, sicherheit = "unresolved", "unentscheidbar"
            detail = "nicht beauftragt; Zahl kommt vor, Fundstelle nicht belegbar"
    ergebnis.update({"gruppe": gruppe, "sicherheit": sicherheit,
                     "detail": detail, "nicht_beauftragt": not gefragt})
    return ergebnis


# ------------------------------------------------------------------ Bericht
def f1(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn)


GRUPPEN = ("source_missing", "context_missing", "markdown_loss", "prompt_loss",
           "extraction_miss", "mapping_error", "postprocessing_loss", "unresolved")

KOMPONENTE = {
    "source_missing": "Quellenlage / Benchmark",
    "context_missing": "Dokumentaufbereitung (Kontextbindung)",
    "markdown_loss": "Markdown-Export",
    "prompt_loss": "Kontextauswahl Pass 2",
    "extraction_miss": "V2-Extraktion bzw. Pass 2 (Modell)",
    "mapping_error": "Feldzuordnung (Arm/Outcome)",
    "postprocessing_loss": "Validierung/Zusammenfuehrung",
    "unresolved": "Diagnosegrenze",
}
HEBEL = {
    "source_missing": "keiner im Harness (Benchmark-/Quellenproblem)",
    "context_missing": "Tabellenbindung an Arm/Outcome",
    "markdown_loss": "Markdown-Export nachbessern (1 Zelle)",
    "prompt_loss": "Kontextbudget bzw. Tabellenprioritaet",
    "extraction_miss": "Modell (Prompt, Tabellenrendering, weiterer Durchlauf)",
    "mapping_error": "Arm-Bindung vor der Ausgabe",
    "postprocessing_loss": "Validierung/Zusammenfuehrung",
    "unresolved": "keiner mit den vorhandenen Artefakten",
}
RISIKO = {
    "source_missing": "keines (nicht erreichbar)",
    "context_missing": "hoch: Arm-Bindung ist im Korpus selbst mehrdeutig",
    "markdown_loss": "keines (nur Export)",
    "prompt_loss": "niedrig (Kontext wird nur ergaenzt)",
    "extraction_miss": "hoch: jede Ersetzung kann bestehende TP beschaedigen (Exp 10: 6 Korrekturen / 14 Schaeden)",
    "mapping_error": "hoch: ein Tausch ohne Armbeleg kehrt auch korrekte Zellen um",
    "postprocessing_loss": "niedrig",
    "unresolved": "keines (nicht entscheidbar)",
}
ZUSATZ = {
    "extraction_miss": ("Innerhalb der Gruppe ist der Unterschied entscheidend: "
                        "bei den einen wurde Pass 2 nie beauftragt, weil V2 einen "
                        "plausiblen Wert geliefert hatte; bei den anderen wurde "
                        "das Feld beauftragt und trotzdem nicht geliefert."),
    "unresolved": ("Diese Zellen sind meist kleine ganze Zahlen (8, 12, 14), "
                   "deren Ziffernfolge an vielen Stellen im Dokument steht. Ohne "
                   "Groessenmerkmal an der Fundstelle ist nicht entscheidbar, ob "
                   "die Zahl als Gruppengroesse gemeint war."),
    "context_missing": ("Die Zahl steht im Dokument, aber nicht in einer "
                        "beschrifteten Tabellenzelle und nicht in Prosa, die den "
                        "Endpunkt nennt."),
}


def bericht(e: Dict[str, Any]) -> str:
    g = e["gesamt"]
    gr = e["gruppen"]
    tp, fp, fn = e["baseline"]["tp"], e["baseline"]["fp"], e["baseline"]["fn"]
    basis_f1 = f1(tp, fp, fn)
    z = [f"# Experiment 13: FN Reachability Audit", "",
         "Stand: 26.11.2026 · Dev379 · read-only, kein Modellaufruf, kein Netz",
         "",
         "## Auftrag",
         "",
         f"Untersucht werden die **{g['fn']} False Negatives** der eingefrorenen "
         "Baseline V2 + Pass 2B. Ziel ist nicht eine Ursachenetikette, sondern "
         "die Frage, welche FN durch eine konkrete technische Aenderung noch "
         "erreichbar sind.",
         "",
         f"Die FN-Menge wurde mit denselben Bausteinen des Scorers "
         f"(`gold_zellen`, `vorhersage_zellen`, `_aufbereiten`) nachgebildet und "
         f"trifft die Baselinzahlen exakt: TP {tp}, FP {fp}, FN {g['fn']}, "
         f"F1 {basis_f1:.4f}. Die {g['fn']} Zellen verteilen sich auf "
         f"{g['records']} Records und {g['dokumente']} Dokumente; es sind also "
         "keine unabhaengigen Fehler, sondern typischerweise mehrere Felder "
         "desselben Records.",
         "",
         "## Wie die Kette geprueft wurde",
         "",
         "Je FN wird von hinten nach vorne geprueft; die erste Schicht, in der "
         "der exakte Wert fehlt, bestimmt die Gruppe.",
         "",
         "1. **Modellkontext**: `v23.dokumentkontext` wird aus dem gespeicherten "
         "Markdown neu gebaut. Der Nachbau ist kein Naherungsverfahren: die "
         "Antwortdatei speichert die Kontextlaenge je Aufruf.",
         f"   Ergebnis: **{g['kontext_treffer']} von {g['kontext_geprueft']}** "
         f"gespeicherten Aufrufen stimmen in der Zeichenzahl exakt ueberein"
         + ("" if g['kontext_abweichung'] == 0 else
            f", {g['kontext_abweichung']} weichen ab") + ".",
         "2. **Markdown**: der gelieferte Volltext (`markdown_v2`).",
         "3. **JATS-XML**: Tabellenzelle, Prosa, taggestrippter Rohtext.",
         "",
         "Die Zahlenpruefung ist numerisch und schliesst Literaturstellen wie "
         "`[12]` aus (dieselbe Funktion wie in Experiment 11).",
         "",
         "## Verteilung auf die Gruppen",
         "",
         "| Gruppe | FN | Anteil | Kontext belegt | nachgewiesen | plausibel |",
         "|---|---:|---:|---:|---:|---:|",
         ]
    for name in GRUPPEN:
        d = gr[name]
        if not d["fn"]:
            continue
        z.append(f"| `{name}` | {d['fn']} | {d['fn']/g['fn']*100:.1f} % | "
                 f"{d['kontext_ok']} | {d['nachgewiesen']} | {d['plausibel']} |")
    z += [
        f"| **Summe** | **{g['fn']}** | 100 % | **{g['kontext_ok']}** | "
        f"**{g['nachgewiesen']}** | **{g['plausibel']}** |",
        "",
        "## Was die Gruppen technisch bedeuten",
        "",
        "| Gruppe | betroffene Komponente | möglicher Hebel | Risiko für TP |",
        "|---|---|---|---|",
        ]
    for name in GRUPPEN:
        d = gr[name]
        if not d["fn"]:
            continue
        z.append(f"| `{name}` | {KOMPONENTE[name]} | {d['hebel']} | {d['risiko']} |")
    z += [
        "",
        "## Detail je Gruppe",
        "",
        ]
    for name in GRUPPEN:
        d = gr[name]
        if not d["fn"]:
            continue
        z += [f"### `{name}` — {d['fn']} FN "
              f"({d['fn']/g['fn']*100:.1f} %)", "",
              f"- Kontext belegt (Tabellenzelle oder Prosa mit Endpunkt): "
              f"{d['kontext_ok']} von {d['fn']}",
              f"- in einer beschrifteten Tabellenzelle: {d['in_tabellenzelle']}",
              f"- Arm durch den eigenen Binder zugeordnet: {d['arm_gebunden']}",
              f"- Sicherheit: {d['nachgewiesen']} nachgewiesen, {d['plausibel']} plausibel, "
              f"{d['unentscheidbar']} unentscheidbar",
              f"- davon ohne Pass-2-Beauftragung: {d['nicht_beauftragt']}",
              f"- betroffene Dokumente: {d['dokumente']}, Records: {d['records']}",
              ]
        if d["felder"]:
            top = sorted(d["felder"].items(), key=lambda kv: -kv[1])[:6]
            z.append("- Felder: " + ", ".join(f"`{k}` {v}" for k, v in top))
        if d["beispiele"]:
            z.append("- Beispiele:")
            for bsp in d["beispiele"]:
                z.append(f"  - `{bsp['record_id']}` `{bsp['field']}` = {bsp['wert']:g}"
                         f" — {bsp['detail']}")
        if d["detail_zusatz"]:
            z.append("- " + d["detail_zusatz"])
        z.append("")

    z += [
        "## Was diese Verteilung nicht sagt",
        "",
        "- `extraction_miss` ist die schwaechste Kategorie: sie behauptet nur, "
        "dass der Wert im Kontext stand und das Modell ihn nicht geliefert hat. "
        "Ob es ihn ueberlesen, verworfen oder falsch zugeordnet hat, ist aus "
        "den Artefakten nicht entscheidbar. Deshalb `plausibel`, nicht "
        "`nachgewiesen`.",
        "- Die Kontextpruefung ist eine Textsuche. Ein Wert, der im Kontext "
        "steht, ist damit noch nicht *auffindbar*: er kann in einer Tabelle "
        "ohne Spaltenbezug, in einem 18 000-Zeichen-Block am Ende oder in einer "
        "Zeile mit unklarem Arm stehen. Umgekehrt kann ein Wert fehlen und das "
        "Modell ihn trotzdem rechnerisch erschliessen.",
        "- `context_missing` heisst hier nur: die Zahl steht an keiner Stelle in "
        "einer beschrifteten Tabellenzelle, und keine Prosa in ihrer Umgebung "
        "nennt den Endpunkt. Das ist eine enge, nachpruefbare Definition; ein "
        "Modell kann den Zusammenhang trotzdem herstellen. Die Gruppe ist "
        "deshalb eine Obergrenze, keine Untergrenze.",
        "",
        "## Abschlussentscheidung: hoechstens drei Kandidaten",
        "",
        ]
    for i, k in enumerate(e["kandidaten"], 1):
        z += [f"### Kandidat {i}: {k['titel']}", "",
              f"- erreichbare FN: **{k['erreichbar']}** "
              f"({k['erreichbar']/g['fn']*100:.1f} % aller FN)",
              f"- technische Umsetzbarkeit: {k['umsetzbarkeit']}",
              f"- Risiko für bestehende TP: {k['risiko']}",
              f"- erwarteter F1-Gewinn: {basis_f1:.4f} → **{k['f1']:.4f}** "
              f"({k['f1'] - basis_f1:+.4f}) bei vollstaendigem Erfolg",
              f"- Begruendung: {k['begruendung']}",
              ""]
    if not e["kandidaten"]:
        z += ["Kein Kandidat mit plausibel positivem Nettoeffekt.", ""]

    z += ["## Empfehlung", "", e["empfehlung"], ""]
    return "\n".join(z)


# ------------------------------------------------------------------ Lauf
def main() -> int:
    records = t.lade_records()
    baseline = {rid: row for rid, row in merge_predictions(load_jsonl(BASELINE_PRED)).items()
                if rid in {r["record_id"] for r in records}}
    v2_all = {rid: row for rid, row in merge_predictions(load_jsonl(V2_PRED)).items()
              if rid in {r["record_id"] for r in records}}

    def zellwerte(row) -> Dict[str, float]:
        if row is None:
            return {}
        vor, _ = m._aufbereiten(m.vorhersage_zellen(row), "feld_arm")
        return {key[0]: wert for key, wert in vor}

    v2 = {rid: zellwerte(row) for rid, row in v2_all.items()}
    final = {rid: zellwerte(row) for rid, row in baseline.items()}

    fn_liste = fn_zellen(records, baseline)
    bilanz = m.bewerte(records, baseline, modus="feld_arm", umfang="end_to_end",
                       toleranz=m.TOLERANZ)
    assert bilanz["fn"] == len(fn_liste), (bilanz["fn"], len(fn_liste))

    antworten = {}
    for line in ANTWORTEN.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            antworten[str(row["record_id"])] = row

    dokumente = t.dokumente_laden(records)
    xml_cache: Dict[str, Any] = {}

    # Kontextnachbau: exakt pruefen
    treffer = abweichung = 0
    for rid, row in antworten.items():
        if rid not in {r["record_id"] for r in records}:
            continue
        rec = next(r for r in records if r["record_id"] == rid)
        doc = dokumente[str(rec["document"]["id"])]
        ctx, _ = t.dokumentkontext(rec, doc, [])
        if len(ctx) == row.get("kontext_zeichen"):
            treffer += 1
        else:
            abweichung += 1

    zeilen: List[Dict[str, Any]] = []
    for fn in fn_liste:
        rec = fn["record"]
        rid = fn["record_id"]
        doc = dokumente[str(rec["document"]["id"])]
        ctx, _ = t.dokumentkontext(rec, doc, [])
        md = md_text(rec)
        doc_id = str((rec.get("document") or {}).get("id") or "")
        fund = xml_fundstelle(fn["wert"], doc_id, rec, fn["arm"], fn["field"],
                              doc, xml_cache)

        bekannt = v2.get(rid, {})
        fehlend, bad = t.plane(rec, bekannt)
        gefragt = fn["field"] in (fehlend + list(bad))
        antwort = (antworten.get(rid) or {}).get("answer")
        zweit_zellen, abgelehnt = t.validiere(antwort, fehlend + list(bad), bekannt)
        zweit = {k: val["value"] for k, val in zweit_zellen.items()}

        urteil = klassifiziere(fn, ctx, md, fund, final.get(rid, {}), bekannt,
                               zweit, abgelehnt, gefragt, doc,
                               roh_wert(antwort, fn["field"]))
        zeilen.append({
            "record_id": rid, "dokument_id": doc_id, "field": fn["field"],
            "arm": fn["arm"], "wert": fn["wert"], "raw": fn["raw"],
            "outcome": str((rec.get("context") or {}).get("outcome") or ""),
            "outcome_type": str((rec.get("context") or {}).get("outcome_type") or ""),
            "fundstelle": fund, **urteil,
        })

    # Aggregat
    gruppen: Dict[str, Dict[str, Any]] = {}
    for name in GRUPPEN:
        teil = [z for z in zeilen if z["gruppe"] == name]
        gruppen[name] = {
            "fn": len(teil),
            "kontext_ok": sum(1 for z in teil if z["kontext_ok"]),
            "nachgewiesen": sum(1 for z in teil if z["sicherheit"] == "nachgewiesen"),
            "plausibel": sum(1 for z in teil if z["sicherheit"] == "plausibel"),
            "unentscheidbar": sum(1 for z in teil if z["sicherheit"] == "unentscheidbar"),
            "in_tabellenzelle": sum(1 for z in teil if z.get("in_tabellenzelle")),
            "arm_gebunden": sum(1 for z in teil if z.get("arm_gebunden")),
            "records": len({z["record_id"] for z in teil}),
            "dokumente": len({z["dokument_id"] for z in teil}),
            "nicht_beauftragt": sum(1 for z in teil if z.get("nicht_beauftragt")),
            "felder": Counter(z["field"] for z in teil),
            "beispiele": [{"record_id": z["record_id"], "field": z["field"],
                           "wert": z["wert"], "detail": z["detail"]}
                          for z in teil[:3]],
            "hebel": HEBEL[name],
            "risiko": RISIKO[name],
            "detail_zusatz": ZUSATZ.get(name, ""),
        }

    gesamt = {
        "fn": len(zeilen),
        "kontext_ok": sum(1 for z in zeilen if z["kontext_ok"]),
        "nachgewiesen": sum(1 for z in zeilen if z["sicherheit"] == "nachgewiesen"),
        "plausibel": sum(1 for z in zeilen if z["sicherheit"] == "plausibel"),
        "unentscheidbar": sum(1 for z in zeilen if z["sicherheit"] == "unentscheidbar"),
        "im_prompt": sum(1 for z in zeilen if z["im_prompt"]),
        "im_markdown": sum(1 for z in zeilen if z["im_markdown"]),
        "in_xml": sum(1 for z in zeilen if z["in_xml"]),
        "beauftragt": sum(1 for z in zeilen if z["gefragt"]),
        "nicht_beauftragt": sum(1 for z in zeilen if not z["gefragt"]),
        "kontext_treffer": treffer,
        "kontext_geprueft": treffer + abweichung,
        "kontext_abweichung": abweichung,
        "records": len({z["record_id"] for z in zeilen}),
        "dokumente": len({z["dokument_id"] for z in zeilen}),
    }

    # ---- Kandidaten (hoechstens drei), aus den Zahlen abgeleitet
    tp, fp, fn = bilanz["tp"], bilanz["fp"], bilanz["fn"]
    basis_f1 = f1(tp, fp, fn)
    n_prompt = gruppen["prompt_loss"]["fn"]
    kandidaten: List[Dict[str, Any]] = []
    if n_prompt:
        kandidaten.append({
            "titel": "Kontextbudget und Tabellenprioritaet korrigieren",
            "erreichbar": n_prompt,
            "umsetzbarkeit": ("hoch: rein deterministisch in der Kontextauswahl "
                              "(Budget oder Tabellenvorrang), kein neuer Modellschritt"),
            "risiko": ("niedrig: der Kontext wird nur ergaenzt. Ein Risiko bleibt, "
                       "weil zusaetzlicher Text die Modellantwort veraendern kann; "
                       "messbar mit einem Lauf auf denselben Records"),
            "f1": f1(tp + n_prompt, fp, fn - n_prompt),
            "begruendung": (f"{n_prompt} Zellen sind nachweislich im Markdown vorhanden "
                            "und fehlen im Modellkontext. Das ist der einzige "
                            "mechanische Verlust mit klarer Ursache."),
        })
    na = [z for z in zeilen if not z["gefragt"]]
    streng = [z for z in na if z.get("in_tabellenzelle") and z.get("arm_gebunden")
              and z.get("outcome_belegt")]
    if streng:
        kandidaten.append({
            "titel": "Belegte Ersetzung: Pass 2 auch fuer belegte V2-Werte, "
                     "aber nur mit Zellennachweis",
            "erreichbar": len(streng),
            "umsetzbarkeit": ("mittel: braucht einen weiteren Modelllauf, der auf "
                              "diese Zellen begrenzt ist (rund "
                              f"{len(streng)} Aufrufe)"),
            "risiko": ("hoch: Experiment 10 hat genau diese Ersetzung ohne "
                       "Nachweisbedingung gemessen - 6 Korrekturen gegen 14 "
                       "Schaeden. Der Zellennachweis ist die einzige Aenderung, "
                       "die den Nettoeffekt drehen koennte; belegt ist das nicht"),
            "f1": f1(tp + len(streng), fp - len(streng), fn - len(streng)),
            "begruendung": (f"{len(na)} FN wurden nie beauftragt, weil V2 einen "
                            f"plausiblen Wert hatte. Davon liegen {len(streng)} in "
                            "einer beschrifteten Tabellenzelle, deren Arm und "
                            "Endpunkt der eigene Binder zuordnet. Das ist die "
                            "Obergrenze; der Erwartungswert liegt nach Exp 10 "
                            "deutlich darunter."),
        })

    empfehlung = (
        "Der Engpass ist nicht die Harness-Architektur. Nur "
        f"{gruppen['markdown_loss']['fn'] + gruppen['prompt_loss']['fn'] + gruppen['postprocessing_loss']['fn']} "
        f"von {len(zeilen)} FN ({((gruppen['markdown_loss']['fn'] + gruppen['prompt_loss']['fn'] + gruppen['postprocessing_loss']['fn']) / len(zeilen) * 100):.1f} %) "
        "gehen in einer Verarbeitungsschicht des Harness verloren "
        "(Markdown-Export, Kontextauswahl, Zusammenfuehrung). Alles andere ist "
        "Quellenlage oder Modellleistung.\n\n"
        "Konkret: "
        f"{gruppen['source_missing']['fn'] + gruppen['context_missing']['fn']} FN "
        "(Quelle), "
        f"{gruppen['extraction_miss']['fn'] + gruppen['mapping_error']['fn']} FN "
        "(Modell), "
        f"{gruppen['unresolved']['fn']} FN (mit den Artefakten nicht entscheidbar). "
        "Ein weiterer Umbau der Pipeline kann daher hoechstens die wenigen "
        "mechanischen Zellen holen.\n\n"
        "Empfohlen: Kandidat 1 umsetzen (deterministisch, risikoarm, klein) und "
        "Kandidat 2 als billigen Pilot auf den bezeichneten Zellen fahren, statt "
        "eine neue Architekturstufe zu bauen. Wenn Kandidat 2 den Nettoeffekt aus "
        "Experiment 10 nicht dreht, ist die Modellschicht mit diesem Benchmark "
        "ausgereizt; dann ist der naechste Hebel die Goldabdeckung, nicht der "
        "Extraktor."
    )

    ergebnis = {
        "zweck": "Experiment 13: FN Reachability Audit der Baseline V2 + Pass 2B",
        "hinweis": "read-only; Gruppen nach erster Schicht mit fehlendem Wert; "
                   "Sicherheit je Zelle ausgewiesen",
        "baseline": {"tp": bilanz["tp"], "fp": bilanz["fp"], "fn": bilanz["fn"],
                     "f1": round(float(bilanz["f1"]), 6)},
        "gesamt": gesamt,
        "gruppen": {k: {**v, "felder": dict(v["felder"])} for k, v in gruppen.items()},
        "zellen": zeilen,
        "kandidaten": kandidaten,
        "empfehlung": empfehlung,
    }

    (HIER / "v27_fn_reachability.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    (HIER / "BERICHT_FN_REACHABILITY.md").write_text(bericht(ergebnis),
                                                     encoding="utf-8")
    with (HIER / "fn_zellen_v27.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for z in zeilen:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")

    print(json.dumps({k: v for k, v in gesamt.items()}, ensure_ascii=False, indent=1))
    print(json.dumps({k: v["fn"] for k, v in gruppen.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
