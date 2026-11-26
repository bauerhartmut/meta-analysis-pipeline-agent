"""P6: Zeilenidentitaet in der Zuordnungssignatur - Vorher und Nachher.

Drei Staende auf denselben Daten:

    A  P2-Referenz     keine Sperren, entdopple ohne Zeilenidentitaet
    B  P5-Stand        p-Wert-Sperre + Armzahl, entdopple ohne Zeilenidentitaet
    C  P6-Stand        p-Wert-Sperre + Armzahl, entdopple mit Zeilenidentitaet

Zusaetzlich der Konkurrenztest (P6c): bleibt eine Bindung bestehen, wenn man
alle anderen Zeilen entfernt? Bindungen, die nur durch Wegfall eines
Konkurrenten entstehen, sind damit einzeln nachweisbar.

Read-only gegenueber Daten, Gold, Scorer und V2.0.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, entdopple, ordne  # noqa: E402
from extended_benchmark.evaluation import metriken  # noqa: E402


def _dokumente() -> dict[str, list[dict]]:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    erlaubt = set(kontext["dokumente_mit_zellen"])
    je_dokument: dict[str, list[dict]] = defaultdict(list)
    for r in kontext["kontext"]:
        if r["dokument"] in erlaubt:
            je_dokument[r["dokument"]].append(r)
    return je_dokument


def _schluessel(z) -> str:
    return (f"{z.record_id}|{z.dokument}|{z.tabelle_id}|"
            f"{z.zeile}|{z.spalte}|{z.position}")


def _lauf(je_dokument: dict[str, list[dict]], *, p5: bool, p6: bool) -> list:
    alle = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [(baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
        sammlung = []
        for record in je_dokument[dok_id]:
            arm_namen = [record["intervention"], record["comparator"]]
            rollen = {(record["intervention"] or "").lower(): "intervention",
                      (record["comparator"] or "").lower(): "comparator"}
            for graph, kandidaten in tabellen:
                for kandidat in kandidaten:
                    sammlung.append(ordne(kandidat, graph, arm_namen, rollen,
                                          record["outcome"],
                                          registerarme=2 if p5 else None,
                                          sperren=p5, record_id=record["record_id"]))
        entdopple(sammlung, zeilenidentitaet=p6)
        alle.extend(sammlung)
    return alle


def _status(zs: list) -> dict:
    return dict(metriken([z.als_dict() for z in zs])["status"])


def _gebunden(zs: list) -> set[str]:
    return {_schluessel(z) for z in zs if z.status == "bound"}


def _gruende(zs: list, schluessel: set[str]) -> dict[str, int]:
    zaehler: Counter = Counter()
    for z in zs:
        if _schluessel(z) in schluessel:
            zaehler[z.begruendung.split(";")[0][:70]] += 1
    return dict(zaehler)


def _einzeln_gebunden(zs: list) -> set[str]:
    """P6c: jede Bindung allein entdoppelt - ohne jede andere Zeile."""
    einzeln = set()
    for z in zs:
        if z.status != "bound":
            continue
        kopie = [z]
        entdopple(kopie)
        if kopie[0].status == "bound":
            einzeln.add(_schluessel(z))
    return einzeln


def _hash(zs: list) -> str:
    roh = "\n".join(json.dumps(z.als_dict(), ensure_ascii=False, sort_keys=True)
                    for z in sorted(zs, key=_schluessel))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()[:16]


def main() -> int:
    je_dokument = _dokumente()
    a = _lauf(je_dokument, p5=False, p6=False)
    b = _lauf(je_dokument, p5=True, p6=False)
    c = _lauf(je_dokument, p5=True, p6=True)
    c2 = _lauf(je_dokument, p5=True, p6=True)

    ga, gb, gc = _gebunden(a), _gebunden(b), _gebunden(c)
    gewonnen = gc - gb
    verloren = gb - gc
    einzeln = _einzeln_gebunden(c)

    zeilen_belegt = sum(1 for z in c if z.zeile_belegt)
    ergebnis = {
        "zweck": "P6: Zeilenidentitaet in der P2-Signatur",
        "staende": {
            "A_p2_referenz": _status(a),
            "B_p5": _status(b),
            "C_p6": _status(c),
        },
        "referenz_reproduziert": _status(a) == {"unbound": 56710, "ambiguous": 511, "bound": 29},
        "p6": {
            "gewonnen": len(gewonnen),
            "verloren": len(verloren),
            "gewinn_gruende": _gruende(c, gewonnen),
            "verlust_gruende": _gruende(c, verloren),
            "gewinn_beispiele": sorted(gewonnen)[:10],
            "verlust_beispiele": sorted(verloren)[:10],
        },
        "p6c_konkurrenztest": {
            "bindungen_gesamt": len(gc),
            "allein_gebunden": len(einzeln),
            "nur_mit_konkurrenz_gebunden": sorted(gc - einzeln),
            "bindungen_ohne_zeilenbeleg": sum(1 for z in c
                                              if z.status == "bound" and not z.zeile_belegt),
        },
        "zeilenidentitaet": {
            "zuordnungen": len(c),
            "mit_belegter_zeile": zeilen_belegt,
            "anteil": round(zeilen_belegt / max(len(c), 1), 4),
            "mit_gruppenzeile": sum(1 for z in c if z.gruppe),
        },
        "reproduzierbarkeit": {
            "hash_lauf_1": _hash(c),
            "hash_lauf_2": _hash(c2),
            "identisch": _hash(c) == _hash(c2),
        },
    }
    (OUT / "v22p_06_zeilenidentitaet.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ergebnis, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
