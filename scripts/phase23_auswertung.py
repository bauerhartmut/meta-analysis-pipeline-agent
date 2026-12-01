#!/usr/bin/env python3
"""Phase 23C: Fehler nicht nur als Ablehnung zaehlen.

Fuenf Klassen je Effekt:
  1 korrekte Freigabe
  2 korrekte Ablehnung
  3 falsche Freigabe
  4 unnoetige Ablehnung
  5 nicht entscheidbar (Vertrag unvollstaendig oder Quelle fehlt)

Ein konservativer Validator, der alles ablehnt, verbessert dadurch weder
Abdeckung noch Praezedenz - er erzeugt Klasse 4.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from phase22_kern import (BASIS, auswaehlen, kandidaten_bauen, konstruiere,
                          lade_lauf, lade_schema, lade_v4, norm, resolver,
                          validator, vertrag_bauen, zahl)

ZIEL = BASIS / "phase23_vergleich"


def einheitenbewusst(geliefert: float, gold: float) -> float:
    if abs(gold) <= 1.5 and abs(geliefert) > 1.5:
        return geliefert / 100
    if abs(gold) > 1.5 and abs(geliefert) <= 1.5 and abs(geliefert) > 0:
        return geliefert * 100
    return geliefert


def lade_gold() -> dict:
    """Die Zielwerte - nur fuer die Bewertung, nie fuer den Vertrag."""
    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        return {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}


def antwort_ist_korrekt(ident, ks, vertrag, gold) -> tuple[bool, list[str]]:
    """Haette diese Antwort ohne Validator einen korrekten Effekt ergeben?"""
    gruende = []
    soll = norm(vertrag["zeilenlabel_soll"])
    # Nur Kandidaten der Vertragszeile bewerten - sonst wuerde der erste
    # Pool-Treffer ueber die ganze Antwort entscheiden.
    zeile_ks = [k for k in ks if norm(k.get("zeile")) == soll]
    for f in vertrag["benoetigt"]:
        kand = [k for k in zeile_ks if k["feld"] == f and k["herkunft"] == "berichtet"]
        if not kand:
            gruende.append(f"{f} fehlt")
            continue
        g = zahl(gold.get(f))
        werte = [k["wert"] for k in kand if k["wert"] is not None]
        if g is None or not werte:
            gruende.append(f"{f} unlesbar")
        elif not any(abs(einheitenbewusst(v, g) - g) <= max(5e-4, abs(g) * 1e-6)
                     for v in werte):
            gruende.append(f"{f} {werte[0]} statt {g}")
    if not zeile_ks:
        gruende.append(f"keine Zeile '{vertrag['zeilenlabel_soll']}'")
    return (not gruende), sorted(set(gruende))


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v4, schema, lauf = lade_v4(), lade_schema(), lade_lauf()
    gold = lade_gold()

    klassen = {str(i): [] for i in range(1, 6)}
    details = {}
    for ident, effekt in v4["effekte"].items():
        vertrag = vertrag_bauen(ident, effekt, schema.get(ident))
        if ident not in lauf:
            details[ident] = {"klasse": None, "grund": "keine Antwort vorhanden"}
            continue
        if not vertrag["vollstaendig"] or effekt["status"] in (
                "unresolvable_reference", "quelle_fehlt"):
            grund = ("Vertrag unvollstaendig: " + ", ".join(vertrag["fehlende_angaben"])
                     if not vertrag["vollstaendig"] else f"Referenzstatus {effekt['status']}")
            klassen["5"].append(ident)
            details[ident] = {"klasse": 5, "grund": grund}
            continue

        ks = kandidaten_bauen(ident, (lauf[ident].get("stufe_b") or {}).get("zeilen") or [])
        res = resolver(ks, vertrag)
        aus = auswaehlen(ks, vertrag, res)
        urteil = validator(ks, vertrag, res, aus)
        effekt_wert = konstruiere(vertrag, urteil, aus)
        korrekt, gruende = antwort_ist_korrekt(ident, ks, vertrag, gold[ident])

        if urteil["freigabe"] and korrekt:
            k = 1
        elif urteil["freigabe"] and not korrekt:
            k = 3
        elif not urteil["freigabe"] and korrekt:
            k = 4
        else:
            k = 2
        klassen[str(k)].append(ident)
        details[ident] = {"klasse": k, "freigabe": urteil["freigabe"],
                          "codes": urteil["codes"], "effekt": effekt_wert,
                          "antwort_korrekt": korrekt, "gruende": gruende}

    freigaben = len(klassen["1"]) + len(klassen["3"])
    bewertbar = len(klassen["1"]) + len(klassen["2"]) + len(klassen["3"]) + len(klassen["4"])
    kennzahlen = {
        "praezedenz": round(len(klassen["1"]) / freigaben, 3) if freigaben else None,
        "abdeckung": round(freigaben / bewertbar, 3) if bewertbar else None,
        "korrekte_enthaltung": round(len(klassen["2"]) / (len(klassen["2"]) + len(klassen["4"])), 3)
        if (len(klassen["2"]) + len(klassen["4"])) else None,
        "fehlfreigaberate": round(len(klassen["3"]) / freigaben, 3) if freigaben else None,
    }

    vertragsfaehig = [i for i, v in v4["effekte"].items()
                      if vertrag_bauen(i, v, schema.get(i))["vollstaendig"]]
    out = {"phase": "23C",
           "definition": {str(i): t for i, t in enumerate([
               "", "freigegeben und vollstaendig korrekt", "abgelehnt, obwohl keine "
               "korrekte Konstruktion moeglich war", "freigegeben, aber falsch",
               "abgelehnt, obwohl eine korrekte Konstruktion moeglich gewesen waere",
               "nicht entscheidbar: Vertrag unvollstaendig oder Quelle fehlt"], 1)},
           "klassen": {k: {"effekte": v, "anzahl": len(v)} for k, v in klassen.items()},
           "kennzahlen": kennzahlen,
           "details": details,
           "abdeckung_der_stichprobe": {
               "vertragsfaehig": len(vertragsfaehig),
               "mit_phase19_antwort": len([i for i in vertragsfaehig if i in lauf]),
               "ohne_antwort": [i for i in vertragsfaehig if i not in lauf]}}
    (ZIEL / "fehlerklassen.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    for k in "12345":
        print(f"Klasse {k}: {len(klassen[k])}  {klassen[k]}")
    print("Kennzahlen:", kennzahlen)
    print("Stichprobe:", out["abdeckung_der_stichprobe"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
