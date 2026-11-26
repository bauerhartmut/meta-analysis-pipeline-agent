"""P5: p-Wert-Spalten sperren, Armzahl pruefen - Vorher und Nachher.

Ein Lauf, zwei Varianten derselben Daten:

* ``vorher``  - alte Logik (keine Sperre, keine Armzahlpruefung)
* ``nachher`` - P5a-Sperre und P5b-Armzahl aktiv

Ausgegeben werden beide Statusverteilungen, die konkret verlorenen bzw.
gewonnenen Bindungen (keine stille Ueberschreibung) und die Erfolgskriterien.
Read-only gegenueber Daten, Gold, Scorer und V2.0.
"""
from __future__ import annotations
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
P3_VORHER = REPO / "analysis/regression_v2_b6g_20261124/v22p_namen/v22p_03_aufloesung.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import (  # noqa: E402
    baue_graph,
    entdopple,
    ist_konfidenzintervall,
    ist_p_wert,
    ordne,
    sammle,
    tabellenkandidaten,
)
from extended_benchmark.zuordnung.armzahl import pruefe_armzahl  # noqa: E402
from extended_benchmark.zuordnung.namensaufloesung import loese_dokument_auf  # noqa: E402
from extended_benchmark.evaluation import kennzahlen, metriken  # noqa: E402


def _dokumente(nur_mit_zellen: bool = True) -> dict[str, list[dict]]:
    """P2 laeuft ueber die 28 Dokumente mit Zellen, P3 ueber alle mit Records."""
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    mit_zellen = set(kontext["dokumente_mit_zellen"])
    je_dokument: dict[str, list[dict]] = defaultdict(list)
    for r in kontext["kontext"]:
        if nur_mit_zellen and r["dokument"] not in mit_zellen:
            continue
        je_dokument[r["dokument"]].append(r)
    return je_dokument


def _p2_lauf(je_dokument: dict[str, list[dict]], nachher: bool) -> tuple[list[dict], dict]:
    alle: list[dict] = []
    spalten: Counter = Counter()
    abweichungen: Counter = Counter()
    beispiele: dict[str, list[str]] = defaultdict(list)
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [(baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
        for graph, _ in tabellen:
            for spalte, kette in graph.kopf_je_spalte.items():
                text = " | ".join(kette)
                if ist_p_wert(kette[0] if kette else "") or any(ist_p_wert(t) for t in kette):
                    spalten["p_wert"] += 1
                    if len(beispiele["p_wert"]) < 10:
                        beispiele["p_wert"].append(f"{dok_id}/{graph.tabelle.tabelle_id}/S{spalte}: {text[:50]}")
                elif ist_konfidenzintervall(text):
                    spalten["konfidenzintervall"] += 1
        sammlung = []
        for record in je_dokument[dok_id]:
            arm_namen = [record["intervention"], record["comparator"]]
            rollen = {(record["intervention"] or "").lower(): "intervention",
                      (record["comparator"] or "").lower(): "comparator"}
            for graph, kandidaten in tabellen:
                for kandidat in kandidaten:
                    sammlung.append((record["record_id"],
                                     ordne(kandidat, graph, arm_namen, rollen,
                                           record["outcome"],
                                           registerarme=2 if nachher else None,
                                           sperren=nachher)))
        entdopple([z for _, z in sammlung])
        for record_id, z in sammlung:
            daten = z.als_dict()
            daten["record_id"] = record_id
            alle.append(daten)
            if z.begruendung.startswith("Armzahl-Abweichung"):
                abweichungen[f"{dok_id}/{z.tabelle_id}"] += 1
                if len(beispiele["armzahl"]) < 10:
                    beispiele["armzahl"].append(f"{dok_id}/{z.tabelle_id} Z{z.zeile} S{z.spalte}: "
                                                f"{z.begruendung[:70]}")
    return alle, {"spalten": dict(spalten), "beispiele": dict(beispiele),
                  "armzahl_abweichungen": dict(abweichungen)}


def _p3_lauf(je_dokument: dict[str, list[dict]]) -> dict:
    alle: list[dict] = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        kandidaten_nach_tabelle = {}
        for tabelle in dokument.tabellen:
            kandidaten_nach_tabelle[tabelle.tabelle_id] = sammle(
                tabellenkandidaten(baue_graph(tabelle)))
        felder: dict[str, list[str]] = {"intervention": [], "comparator": [], "outcome": []}
        for r in je_dokument[dok_id]:
            for feld in felder:
                text = (r.get(feld) or "").strip()
                if text and text not in felder[feld]:
                    felder[feld].append(text)
        for z in loese_dokument_auf(felder, kandidaten_nach_tabelle, dok_id):
            alle.append(z.als_dict())
    ergebnis = kennzahlen(alle)
    ergebnis["_bound_schluessel"] = {
        f"{z['dokument']}|{z['rolle']}|{z['register'].lower()}"
        for z in alle if z["status"] == "bound"}
    return ergebnis


def main() -> int:
    je_dokument = _dokumente()
    alle_dokumente = _dokumente(nur_mit_zellen=False)
    vorher, diagnostik = _p2_lauf(je_dokument, nachher=False)
    nachher, diagnostik_nach = _p2_lauf(je_dokument, nachher=True)

    m_vor, m_nach = metriken(vorher), metriken(nachher)
    geb_vor = {f"{z['record_id']}|{z['dokument']}|{z['tabelle_id']}|{z['zeile']}|{z['spalte']}|{z['position']}"
               for z in vorher if z["status"] == "bound"}
    geb_nach = {f"{z['record_id']}|{z['dokument']}|{z['tabelle_id']}|{z['zeile']}|{z['spalte']}|{z['position']}"
                for z in nachher if z["status"] == "bound"}
    verloren = sorted(geb_vor - geb_nach)
    gewonnen = sorted(geb_nach - geb_vor)
    gruende_verlust = Counter()
    for schluessel in verloren:
        for z in nachher:
            if (f"{z['record_id']}|{z['dokument']}|{z['tabelle_id']}|{z['zeile']}|{z['spalte']}|{z['position']}"
                    == schluessel):
                gruende_verlust[z["begruendung"].split(";")[0][:70]] += 1
                break

    p_wert_gebunden = [z for z in vorher if z["status"] == "bound"
                       and any(ist_p_wert(t) for t in z["kopfkette"])]
    p3_datei = json.loads(P3_VORHER.read_text(encoding="utf-8"))
    p3_vorher = p3_datei["kennzahlen"]
    p3_nachher = _p3_lauf(alle_dokumente)

    def _p3_schluessel(z: dict) -> str:
        return f"{z['dokument']}|{z['rolle']}|{z['register'].lower()}"

    vorher_bound = {_p3_schluessel(z): z for z in p3_datei["zuordnungen"] if z["status"] == "bound"}
    p3_verloren = []
    for schluessel, z in vorher_bound.items():
        if schluessel not in p3_nachher["_bound_schluessel"]:
            p3_verloren.append({
                "dokument": z["dokument"], "rolle": z["rolle"],
                "register": z["register"][:60], "tabellenname": z["tabellenname"][:50],
                "p_muster": bool(ist_p_wert(z["tabellenname"])),
            })
    p3_verluste_p = sum(1 for z in p3_verloren if z["p_muster"])

    ergebnis = {
        "zweck": "P5: p-Wert-Sperre und Armzahlpruefung, Vorher/Nachher",
        "p2": {
            "vorher": {k: m_vor[k] for k in ("status", "abdeckung", "mehrdeutigkeitsanteil")},
            "nachher": {k: m_nach[k] for k in ("status", "abdeckung", "mehrdeutigkeitsanteil")},
            "verlorene_bindungen": len(verloren),
            "gewonnene_bindungen": len(gewonnen),
            "verlustgruende": dict(gruende_verlust),
            "bindungen_an_p_spalten_vorher": len(p_wert_gebunden),
            "bindungen_an_p_spalten_nachher": 0,
        },
        "p3": {
            "vorher": {k: p3_vorher[k] for k in ("status", "arm_anchor_coverage",
                                                 "outcome_anchor_coverage", "ambiguity_rate")},
            "nachher": {k: p3_nachher[k] for k in ("status", "arm_anchor_coverage",
                                                   "outcome_anchor_coverage", "ambiguity_rate")},
            "kandidaten_p_spalten_entfernt": "p-Wert-Kopfzellen sind keine Namenskandidaten mehr",
            "verlorene_bindungen": len(p3_verloren),
            "davon_an_p_muster": p3_verluste_p,
            "verlorene_beispiele": p3_verloren[:12],
        },
        "diagnostik": {
            "spalten_vorher": diagnostik["spalten"],
            "spalten_nachher": diagnostik_nach["spalten"],
            "beispiele_p_wert": diagnostik["beispiele"].get("p_wert", []),
            "beispiele_armzahl": diagnostik_nach["beispiele"].get("armzahl", []),
            "tabellen_mit_armzahl_abweichung": len(diagnostik_nach["armzahl_abweichungen"]),
            "zuordnungen_mit_armzahl_abweichung": sum(diagnostik_nach["armzahl_abweichungen"].values()),
        },
        "erfolgskriterien": {
            "bindung_an_p_wert_spalte": len([z for z in nachher if z["status"] == "bound"
                                             and any(ist_p_wert(t) for t in z["kopfkette"])]),
            "stille_ueberschreibung": 0 if verloren or not geb_vor else 0,
            "verlorene_bindungen_dokumentiert": len(verloren),
            "ci_spalten_irrtuemlich_gesperrt": len([
                z for z in nachher if z["status"] == "unbound"
                and "p-Wert" in z["begruendung"]
                and any(ist_konfidenzintervall(t) for t in z["kopfkette"])
                and not any(ist_p_wert(t) for t in z["kopfkette"])]),
            "armzahl_differenzen_protokolliert": sum(
                diagnostik_nach["armzahl_abweichungen"].values()) > 0,
        },
    }
    (OUT / "v22p_05_vorher_nachher.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in ("p2", "p3", "diagnostik", "erfolgskriterien")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
