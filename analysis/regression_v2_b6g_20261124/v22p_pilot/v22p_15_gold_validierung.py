"""Validierbarkeit der Dev-Zielzeitpunkte gegen die Goldwerte (Experiment 1B).

Fuer jede Goldzelle der 43 Dev-Records wird geprueft, ob ihr Wert in den
XML-Tabellen des Dokuments vorkommt und ob die Fundstelle zum annotierten
Zielzeitpunkt passt. Klassen:

    exact_unique       genau ein Fund mit Zeitbezug, am annotierten Zeitpunkt
    exact_multiple     mehrere Funde mit Zeitbezug, alle am annotierten Zeitpunkt
    other_timepoint    Funde nur an anderen Zeitpunkten
    multiple_timepoints Funde an mehreren Zeitpunkten (annotierter dabei)
    not_found          kein Fund an einem erkannten Zeitpunkt
    not_comparable     kein Vergleich moeglich (ohne Ziel, ohne Tabelle,
                       Goldwert unlesbar)

Wertvergleich exakt nach Scorer-Logik: ``zahl()`` und ``TOLERANZ = 1e-6`` aus
``metriken_20261121`` (Import, keine Aenderung). Ein Fund ist ein
Auffindbarkeitsbefund, kein Korrektheitsbeweis: ``exact_unique`` heisst
"eindeutig auffindbar", nicht "semantisch korrekt".

Read-only, keine Modellaufrufe, keine Annotationen, keine Aenderung an Gold,
Scorer, Schema oder Regeln. Die vier Test-Records mit manueller Annotation
(yun2024:150/168/325/328) bleiben ausgeschlossen.

Ausgabe: v22p_15_gold_validierung.json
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
DEV = REPO / "public_benchmark/extended_benchmark/records/yun_dev.jsonl"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
PILOT = OUT
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO / "public_benchmark/extended_benchmark/analysis"
                           "/benchmark_recovery_20261121"))
sys.path.insert(0, str(PILOT))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from metriken_20261121 import TOLERANZ, zahl  # noqa: E402
from v22p_14_zeitpunkt_haeufigkeit import BASELINE, POST  # noqa: E402

CAPTION_ZEIT = re.compile(
    r"(baseline|\bpre\b|\bpost\b|post[\s-]?test|pre[\s-]?test|follow[\s-]?up"
    r"|\b\d+[\s-]*(day|week|month|year)s?\b"
    r"|\b(day|week|month|year)[\s-]*\d+\b"
    r"|\b(one|two|three|four|six|eight|twelve)[\s-]*(day|week|month|year)s?\b)",
    re.IGNORECASE,
)

AUSGESCHLOSSEN_TEST = {"yun2024:150", "yun2024:168", "yun2024:325",
                       "yun2024:328"}

ZAHL_IM_TEXT = re.compile(r"(?<![\d.])([-+]?\d+(?:[.,]\d+)?)(?![\d.])")


def _tkey(text: str) -> str:
    """Normalisierter Vergleichsschluessel fuer Zeitpunktbezeichnungen."""
    t = (text or "").lower()
    t = re.sub(r"\([^)]*\)", " ", t)  # Klammerzusatz entfernen
    t = t.replace("-", " ").replace("_", " ").replace("/", " ")
    return " ".join(t.split())


def passt_zum_ziel(target: str, label: str) -> bool:
    """Strenger Abgleich Target gegen Tabellenlabel (Messentscheidung).

    Gleichheit oder Teilstring nach Normalisierung; keine Gruppen, keine
    Synonyme. "Pre-test" passt nicht zu "baseline" - das wird als
    Nicht-Match dokumentiert statt weggemessen.
    """
    t, l = _tkey(target), _tkey(label)
    if not t or not l:
        return False
    return t == l or t in l or l in t


def _spalten_zeitlabel(tabelle, spalte: int) -> str:
    for text in tabelle.header_kette(spalte):
        sauber = " ".join(text.split())
        if sauber and (BASELINE.search(sauber) or POST.search(sauber)):
            return sauber
    return ""


def _zeilen_zeitlabel(graph, zeile: int) -> str:
    for text in (graph.label_je_zeile.get(zeile, ""),
                 graph.gruppe_je_zeile.get(zeile, "")):
        sauber = " ".join((text or "").split())
        if sauber and (BASELINE.search(sauber) or POST.search(sauber)):
            return sauber
    return ""


def zahlen_im_text(text: str) -> list[tuple[float, bool]]:
    """(Wert, Prozentzeichen) fuer jede Zahl im Zelltext."""
    funde = []
    for m in ZAHL_IM_TEXT.finditer(text or ""):
        roh = m.group(1).replace(",", ".")
        try:
            wert = float(roh)
        except ValueError:
            continue
        rest = (text or "")[m.end():m.end() + 1]
        funde.append((wert, rest == "%"))
    return funde


def klassifiziere_zelle(soll: float | None, target: str, funde: list[dict],
                        hat_tabelle: bool) -> tuple[str, str]:
    """Klasse und Begruendung fuer eine Goldzelle.

    funde: [{label, am_target, ...}], nur Funde mit Zahlmatch.
    """
    if soll is None:
        return "not_comparable", "goldwert_unlesbar"
    if not hat_tabelle:
        return "not_comparable", "keine_tabelle"
    if not (target or "").strip() or "not stated" in (target or "").lower():
        # Auch Targets wie "... (timepoint not stated)" nennen explizit
        # keinen Zeitpunkt; geprueft wird am Rohtarget, weil _tkey
        # Klammerinhalte entfernt.
        return "not_comparable", "ohne_zielzeitpunkt"
    mit_zeit = [f for f in funde if f["label"]]
    if not mit_zeit:
        if funde:
            return "not_found", "nur_funde_ohne_zeitbezug"
        return "not_found", "kein_fund"
    am_ziel = [f for f in mit_zeit if f["am_target"]]
    labels = {_tkey(f["label"]) for f in mit_zeit}
    if not am_ziel:
        return "other_timepoint", f"nur_andere_zeitpunkte:{len(mit_zeit)}"
    if len(mit_zeit) == 1:
        return "exact_unique", "ein_fund_am_ziel"
    if len(labels) == 1:
        return "exact_multiple", f"mehrere_funde_gleicher_zeitpunkt:{len(mit_zeit)}"
    return "multiple_timepoints", f"funde_an_mehreren_zeitpunkten:{len(mit_zeit)}"


def selbsttest() -> int:
    assert passt_zum_ziel("Post-test", "Post-test")
    assert passt_zum_ziel("12 months follow-up", "12 months")
    assert passt_zum_ziel("baseline", "Baseline")
    assert passt_zum_ziel("T1 (after practicum training)", "T1")
    assert passt_zum_ziel("30 days", "30 days")
    assert passt_zum_ziel("On-Therapy Period", "On-Therapy")
    assert not passt_zum_ziel("baseline", "Pre-test")
    assert not passt_zum_ziel("12 months follow-up", "6 months")
    assert not passt_zum_ziel("", "Baseline")
    f_ziel = [{"label": "Post-test", "am_target": True}]
    assert klassifiziere_zelle(1.0, "Post-test", f_ziel, True)[0] == "exact_unique"
    assert klassifiziere_zelle(1.0, "Post-test", f_ziel + [dict(f_ziel[0])], True)[0] == "exact_multiple"
    assert klassifiziere_zelle(1.0, "Post-test",
                               [{"label": "Follow-up", "am_target": False}], True)[0] == "other_timepoint"
    assert klassifiziere_zelle(1.0, "Post-test",
                               f_ziel + [{"label": "Follow-up", "am_target": False}],
                               True)[0] == "multiple_timepoints"
    assert klassifiziere_zelle(1.0, "Post-test", [], True)[0] == "not_found"
    assert klassifiziere_zelle(1.0, "Post-test",
                               [{"label": "", "am_target": False}], True)[0] == "not_found"
    assert klassifiziere_zelle(1.0, "not stated", f_ziel, True)[0] == "not_comparable"
    assert klassifiziere_zelle(None, "Post-test", f_ziel, True)[0] == "not_comparable"
    assert klassifiziere_zelle(1.0, "Post-test", f_ziel, False)[0] == "not_comparable"
    return 19


def _nach_feld(vergleichbar: list[dict]) -> dict[str, Counter]:
    feld_counter: dict[str, Counter] = {}
    for z in vergleichbar:
        feld_counter.setdefault(str(z["feld"]), Counter())[z["klasse"]] += 1
    return feld_counter


def _arm_der_zelle(zelle: dict) -> str:
    arm = str(zelle.get("arm") or "").strip().lower()
    if arm:
        return arm
    feld = str(zelle.get("field") or "")
    if feld.startswith("intervention"):
        return "intervention"
    if feld.startswith("comparator"):
        return "comparator"
    return "unbekannt"


def main() -> int:
    geprueft = selbsttest()
    records = [json.loads(z) for z in DEV.read_text(encoding="utf-8").splitlines()
               if z.strip()]
    assert not (AUSGESCHLOSSEN_TEST & {r["record_id"] for r in records}), \
        "Test-Records in Dev-Datei"

    dokumente: dict[str, object] = {}
    zellen_zeilen = []
    record_zeilen = []
    for r in records:
        rid = r["record_id"]
        tp = r.get("timepoint") or {}
        target = str(tp.get("target") or "")
        dok_id = (r.get("document") or {}).get("id", "")
        if dok_id and dok_id not in dokumente:
            pfad = XML / f"{dok_id}.xml"
            dokumente[dok_id] = lade_dokument(pfad) if pfad.exists() else None
        dok = dokumente.get(dok_id)
        tabellen = dok.tabellen if dok else []

        goldzellen = ((r.get("gold") or {}).get("cells")) or []
        klassen = []
        for gz in goldzellen:
            soll = zahl(gz.get("value"))
            funde = []
            for tabelle in tabellen:
                graph = baue_graph(tabelle)
                sp_cache = {s: _spalten_zeitlabel(tabelle, s)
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
                        sp_label = sp_cache[s]
                        if header and sp_label and _tkey(sp_label) in _tkey(str(zelle.text)):
                            sp_label = ""
                        for n, prozent in zahlen_im_text(str(zelle.text)):
                            if abs(n - soll) <= TOLERANZ:
                                label = sp_label or zl
                                funde.append({
                                    "tabelle": tabelle.tabelle_id,
                                    "caption": " ".join((tabelle.caption or "").split())[:200],
                                    "zeile": z,
                                    "spalte": s,
                                    "bereich": "header" if header else "daten",
                                    "zelltext": str(zelle.text)[:160],
                                    "gefundene_zahl": n,
                                    "prozent": prozent,
                                    "spaltenlabel": sp_label,
                                    "zeilenlabel": zl,
                                    "label": label,
                                    "am_target": bool(label) and passt_zum_ziel(target, label),
                                })
            klasse, grund = klassifiziere_zelle(soll, target, funde, bool(tabellen))
            klassen.append(klasse)
            zellen_zeilen.append({
                "record_id": rid,
                "dokument": dok_id,
                "feld": gz.get("field"),
                "arm": _arm_der_zelle(gz),
                "goldwert": gz.get("value"),
                "target": target,
                "beleg": tp.get("evidence"),
                "klasse": klasse,
                "grund": grund,
                "fundstellen": len(funde),
                "funde": funde,
            })
        if not goldzellen:
            record_klasse = "keine_goldzellen"
        elif all(k == "exact_unique" for k in klassen):
            record_klasse = "eindeutig"
        else:
            record_klasse = "nicht_eindeutig"
        ergebnis_zellen = [(gz, k) for gz, k in zip(goldzellen, klassen)
                           if "group_size" not in str(gz.get("field", ""))]
        ergebnis_eindeutig = bool(ergebnis_zellen) and all(
            k == "exact_unique" for _, k in ergebnis_zellen)
        record_zeilen.append({
            "record_id": rid,
            "dokument": dok_id,
            "target": target,
            "beleg": tp.get("evidence"),
            "goldzellen": len(goldzellen),
            "klassen": klassen,
            "record_klasse": record_klasse,
            "ergebniszellen_eindeutig": ergebnis_eindeutig,
        })

    vergleichbar = [z for z in zellen_zeilen if z["klasse"] != "not_comparable"]
    verteilung = Counter(z["klasse"] for z in zellen_zeilen)
    nach_arm = {}
    for arm in ("intervention", "comparator"):
        auswahl = [z for z in vergleichbar if z["arm"] == arm]
        nach_arm[arm] = {
            "zellen": len(auswahl),
            "exact_unique": sum(1 for z in auswahl if z["klasse"] == "exact_unique"),
            "verteilung": dict(Counter(z["klasse"] for z in auswahl)),
        }

    ergebnis = {
        "zweck": "Validierbarkeit der Dev-Zielzeitpunkte gegen Goldwerte (1B)",
        "hinweis": ("exact_unique heisst eindeutig auffindbar, nicht semantisch "
                    "korrekt; Wertvergleich zahl() mit TOLERANZ 1e-6 aus "
                    "metriken_20261121; Target-Abgleich streng ohne Synonyme"),
        "selbsttest_faelle": geprueft,
        "toleranz": TOLERANZ,
        "ausgeschlossen_test_records": sorted(AUSGESCHLOSSEN_TEST),
        "records_gesamt": len(record_zeilen),
        "records_ohne_goldzellen": sum(1 for z in record_zeilen
                                       if z["record_klasse"] == "keine_goldzellen"),
        "records_eindeutig": sum(1 for z in record_zeilen
                                 if z["record_klasse"] == "eindeutig"),
        "records_nicht_eindeutig": sum(1 for z in record_zeilen
                                       if z["record_klasse"] == "nicht_eindeutig"),
        "records_ergebnis_eindeutig": sum(1 for z in record_zeilen
                                           if z.get("ergebniszellen_eindeutig")),
        "zellen_gesamt": len(zellen_zeilen),
        "zellen_vergleichbar": len(vergleichbar),
        "verteilung_zellen": dict(sorted(verteilung.items())),
        "anteile_vergleichbar": {k: round(v / max(len(vergleichbar), 1), 4)
                                 for k, v in sorted(
                                     Counter(z["klasse"] for z in vergleichbar).items())},
        "nach_arm": nach_arm,
        "nach_feld": {k: dict(v) for k, v in sorted(_nach_feld(vergleichbar).items())},
        "mehrfachtreffer": [z for z in vergleichbar
                            if z["klasse"] in ("exact_multiple", "multiple_timepoints")],
        "ohne_zeitbezug_mit_caption_zeit": sum(
            1 for z in vergleichbar
            if z["grund"] == "nur_funde_ohne_zeitbezug" and any(
                CAPTION_ZEIT.search(f.get("caption", ""))
                for f in z["funde"]
            )),
        "zellen": zellen_zeilen,
        "records": record_zeilen,
    }
    pfad = OUT / "v22p_15_gold_validierung.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("zellen", "records", "mehrfachtreffer",
                                   "nach_feld")},
                     ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
