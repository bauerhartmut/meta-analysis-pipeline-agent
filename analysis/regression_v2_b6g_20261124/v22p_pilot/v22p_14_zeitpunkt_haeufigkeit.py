"""Zeitpunkthaeufigkeit im Yun-Testkorpus (Experiment 1, read-only).

Fuer jeden der 450 Test-Records werden die Zeitlabels aller XML-Tabellen des
Dokuments erhoben und in fuenf Klassen geordnet:

    single_candidate       genau ein bestimmter Post-Zeitpunkt
    multiple_candidates    mehrere bestimmte Post-Zeitpunkte
    baseline_only          nur Baseline/Pre, kein Post-Wert
    no_timepoint_detected  kein Zeitlabel gefunden
    ambiguous              Zeitlabel vorhanden, aber ohne Zahl/Einheit

Keine Zuordnung, kein Modellaufruf, keine Aenderung an Schema, Gold oder Regeln.
Ein `single_candidate` belegt **nicht**, dass dieser Zeitpunkt der gesuchte ist;
die Extraktionsdefinition fehlt und wird hier nicht erfunden.

Ausgabe: v22p_14_zeitpunkt_haeufigkeit.json
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun.jsonl"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402

BASELINE = re.compile(r"(baseline|\bpre\b|pre[\s-]?treatment)", re.IGNORECASE)
POST = re.compile(
    r"(\bpost\b|post[\s-]?test|follow[\s-]?up|end of (study|treatment|intervention)"
    r"|\b\d+[\s-]*(day|week|month|year)s?\b"
    r"|\b(day|week|month|year)[\s-]*\d+\b"
    r"|\b(one|two|three|four|six|eight|twelve)[\s-]*(day|week|month|year)s?\b"
    r"|\bT[1-9]\b)",
    re.IGNORECASE,
)
ZAHL = re.compile(
    r"(\d|\b(one|two|three|four|six|eight|twelve)\b|\bT[1-9]\b)", re.IGNORECASE)


def _norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def klassifiziere(labels: list[str]) -> str:
    """Ordnet eine Menge Zeitlabels einer der fuenf Klassen zu."""
    baseline = [l for l in labels if BASELINE.search(l) and not POST.search(l)]
    post = [l for l in labels if POST.search(l)]
    if not post:
        return "baseline_only" if baseline else "no_timepoint_detected"
    if len(post) == 1:
        # Ein einzelner Post-Wert bleibt ein Kandidat, auch ohne Zeitangabe;
        # die Unspezifiziertheit wird am Record vermerkt, nicht als Klasse.
        return "single_candidate"
    bestimmt = [l for l in post if ZAHL.search(l)]
    unbestimmt = [l for l in post if not ZAHL.search(l)]
    if unbestimmt:
        # Mehrere Post-Labels, eines ohne Zahl/Einheit: nicht aufloesbar,
        # welches den Zielwert traegt.
        return "ambiguous"
    if len({_norm(l) for l in bestimmt}) == 1:
        return "single_candidate"
    return "multiple_candidates"


def selbsttest() -> int:
    faelle = [
        ([], "no_timepoint_detected"),
        (["Baseline"], "baseline_only"),
        (["Pre-treatment", "Baseline"], "baseline_only"),
        (["1-month follow-up"], "single_candidate"),
        (["Baseline", "4-month follow-up"], "single_candidate"),
        (["1-month follow-up", "4-month follow-up"], "multiple_candidates"),
        (["T1", "T2"], "multiple_candidates"),
        (["post"], "single_candidate"),
        (["follow-up"], "single_candidate"),
        (["follow-up", "1 month"], "ambiguous"),
    ]
    for labels, erwartet in faelle:
        ist = klassifiziere(labels)
        if ist != erwartet:
            raise AssertionError(f"{labels}: {ist} statt {erwartet}")
    return len(faelle)


def _labels_je_tabelle(tabelle) -> list[tuple[str, str]]:
    """(Label, Herkunft) fuer alle Zeitlabels einer Tabelle."""
    gefunden: list[tuple[str, str]] = []
    gesehen: set[str] = set()
    graph = baue_graph(tabelle)
    quellen: list[tuple[str, str]] = []
    for spalte in range(tabelle.spalten_anzahl):
        quellen.extend((t, "kopf") for t in tabelle.header_kette(spalte) if t)
    quellen.extend((t, "gruppe") for t in graph.gruppe_je_zeile.values() if t)
    quellen.extend((graph.label_je_zeile.get(z, ""), "zeile")
                   for z in tabelle.datenzeilen)
    if tabelle.caption:
        # Lange Captions sind Saetze, keine Zeitlabels; sie tragen oft mehrere
        # Zeitangaben und wuerden die Zaehlung aufblaehen.
        if len(tabelle.caption.split()) <= 12:
            quellen.append((tabelle.caption, "caption"))
    for text, herkunft in quellen:
        sauber = " ".join(text.split())
        if not sauber or sauber in gesehen:
            continue
        if BASELINE.search(sauber) or POST.search(sauber):
            gesehen.add(sauber)
            gefunden.append((sauber, herkunft))
    return gefunden


def main() -> int:
    geprueft = selbsttest()
    records = []
    for zeile in RECORDS.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            records.append(json.loads(zeile))

    dokumente: dict[str, object] = {}
    zeilen = []
    for r in records:
        dok_id = (r.get("document") or {}).get("id", "")
        if dok_id and dok_id not in dokumente:
            pfad = XML / f"{dok_id}.xml"
            dokumente[dok_id] = lade_dokument(pfad) if pfad.exists() else None
        dok = dokumente.get(dok_id)
        tabellen = dok.tabellen if dok else []

        labels: list[str] = []
        herkuenfte: Counter[str] = Counter()
        je_tabelle = []
        tabellen_einzelkandidat = 0
        for tabelle in tabellen:
            gefunden = _labels_je_tabelle(tabelle)
            eigene = [t for t, _ in gefunden]
            if klassifiziere(eigene) == "single_candidate":
                tabellen_einzelkandidat += 1
            je_tabelle.append({
                "tabelle": tabelle.tabelle_id,
                "labels": eigene,
                "klasse": klassifiziere(eigene),
            })
            for text, herkunft in gefunden:
                herkuenfte[herkunft] += 1
                if text not in labels:
                    labels.append(text)

        klasse = klassifiziere(labels)
        zeilen.append({
            "record_id": r["record_id"],
            "dokument": dok_id,
            "split": (r.get("document") or {}).get("split"),
            "tabellen_im_dokument": len(tabellen),
            "tabellen_mit_zeitlabel": sum(1 for t in je_tabelle if t["labels"]),
            "zeitlabels": labels,
            "herkunft": dict(herkuenfte),
            "labels_je_tabelle": je_tabelle,
            "tabellen_einzelkandidat": tabellen_einzelkandidat,
            "klasse": klasse,
            "post_labels": [l for l in labels if POST.search(l)],
            "post_ohne_zeitangabe": [
                l for l in labels
                if POST.search(l) and not ZAHL.search(l)],
        })

    verteilung = Counter(z["klasse"] for z in zeilen)
    nach_dokument: dict[str, Counter[str]] = defaultdict(Counter)
    for z in zeilen:
        nach_dokument[z["dokument"]][z["klasse"]] += 1
    struktur = Counter()
    for z in zeilen:
        for herkunft in z["herkunft"]:
            struktur[herkunft] += 1

    ergebnis = {
        "zweck": "Zeitpunkthaeufigkeit im Yun-Testkorpus (Experiment 1)",
        "hinweis": ("read-only; single_candidate belegt nicht den gesuchten "
                    "Zeitpunkt, weil die Extraktionsdefinition fehlt"),
        "selbsttest_faelle": geprueft,
        "records": len(zeilen),
        "ohne_tabellen": sum(1 for z in zeilen if z["tabellen_im_dokument"] == 0),
        "ohne_tabellen_je_klasse": dict(Counter(
            z["klasse"] for z in zeilen if z["tabellen_im_dokument"] == 0)),
        "mit_tabelle_verteilung": dict(Counter(
            z["klasse"] for z in zeilen if z["tabellen_im_dokument"] > 0)),
        "records_mit_tabellen_einzelkandidat": sum(
            1 for z in zeilen if z["tabellen_einzelkandidat"]),
        "verteilung": dict(sorted(verteilung.items())),
        "anteile": {k: round(v / max(len(zeilen), 1), 4)
                    for k, v in sorted(verteilung.items())},
        "struktur_herkunft": dict(sorted(struktur.items())),
        "dokumente": len({z["dokument"] for z in zeilen}),
        "nach_dokument": {d: dict(c) for d, c in sorted(nach_dokument.items())},
        "einzelfaelle": zeilen,
    }
    pfad = OUT / "v22p_14_zeitpunkt_haeufigkeit.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("einzelfaelle", "nach_dokument")},
                     ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
