#!/usr/bin/env python3
"""Phase 22: Korpuslauf ueber die zwoelf Goldzeilen und die fuenf Antworten."""

from __future__ import annotations

import json
from pathlib import Path

from phase22_kern import (BASIS, auswaehlen, kandidaten_bauen, konstruiere,
                          lade_lauf, lade_schema, lade_v4, resolver, validator,
                          vertrag_bauen)

ZIEL = BASIS / "phase22_architektur"


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v4 = lade_v4()
    schema = lade_schema()
    lauf = lade_lauf()

    vertraege, kandidaten, pruefungen = {}, {}, {}
    for ident, effekt in v4["effekte"].items():
        v = vertrag_bauen(ident, effekt, schema.get(ident))
        vertraege[ident] = v
        if ident not in lauf:
            continue
        ks = kandidaten_bauen(ident, (lauf[ident].get("stufe_b") or {}).get("zeilen") or [])
        kandidaten[ident] = ks
        res = resolver(ks, v)
        aus = auswaehlen(ks, v, res)
        urteil = validator(ks, v, res, aus)
        effekt_wert = konstruiere(v, urteil, aus)
        pruefungen[ident] = {"resolver": res, "auswahl": aus, "urteil": urteil,
                             "effekt": effekt_wert,
                             "freigabe": urteil["freigabe"]}

    # Querschnitt: dieselbe Schaetzung fuer zwei verschiedene Effekte ist
    # kein Zufall, sondern ein Zuordnungsfehler auf Effektebene.
    schaetzungen: dict[tuple, list[str]] = {}
    for ident, ks in kandidaten.items():
        m = next((k["wert"] for k in ks if k["feld"] in ("M_diff", "odds_ratio")), None)
        se = next((k["wert"] for k in ks if k["feld"] == "SE_diff"), None)
        if m is not None:
            schaetzungen.setdefault((round(m, 6), None if se is None else round(se, 6)),
                                    []).append(ident)
    doppelt = {f"{k[0]}|{k[1]}": v for k, v in schaetzungen.items() if len(v) > 1}

    vertragsfaehig = [i for i, v in vertraege.items() if v["vollstaendig"]]
    freigegeben = [i for i, p in pruefungen.items() if p["freigabe"]]
    alle_codes = {}
    for p in pruefungen.values():
        for c in p["urteil"]["codes"]:
            alle_codes[c] = alle_codes.get(c, 0) + 1

    ergebnis = {
        "phase": 22,
        "kein_modellaufruf": True,
        "architekturregel": "Das Modell darf Kandidaten vorschlagen; einen Effekt "
                            "erzeugen darf nur ein vollstaendiger Vertrag, der alle "
                            "Kohaerenzpruefungen besteht.",
        "zusammenfassung": {
            "goldzeilen": len(vertraege),
            "vertragsfaehig": len(vertragsfaehig),
            "geprueft": len(pruefungen),
            "freigegeben": len(freigegeben),
            "verstoesse_je_code": dict(sorted(alle_codes.items())),
        },
        "querschnitt": {"identische_schaetzung_fuer_mehrere_effekte": doppelt,
                        "code": "V13_identische_schaetzung"},
        "dateien": {"vertraege": "vertraege.json", "kandidaten": "kandidaten.json",
                    "pruefungen": "pruefungen.json"},
    }
    (ZIEL / "lauf.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    (ZIEL / "vertraege.json").write_text(
        json.dumps(vertraege, ensure_ascii=False, indent=2), encoding="utf-8")
    (ZIEL / "kandidaten.json").write_text(
        json.dumps(kandidaten, ensure_ascii=False, indent=2), encoding="utf-8")
    (ZIEL / "pruefungen.json").write_text(
        json.dumps(pruefungen, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Goldzeilen: {len(vertraege)}, vertragsfaehig: {len(vertragsfaehig)}")
    for i, v in vertraege.items():
        fehlt = ", ".join(v["fehlende_angaben"]) or "-"
        print(f"  {i:<12} {'ja' if v['vollstaendig'] else 'nein':<5} {fehlt}")
    print(f"\nGeprueft: {len(pruefungen)}, freigegeben: {len(freigegeben)}")
    for i, p in pruefungen.items():
        codes = ",".join(p["urteil"]["codes"]) or "-"
        print(f"  {i:<12} freigabe={p['freigabe']!s:<5} {codes}")
    print("\nVerstoesse je Code:", dict(sorted(alle_codes.items())))
    print("Identische Schaetzung:", doppelt or "keine")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
