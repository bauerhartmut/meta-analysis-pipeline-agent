#!/usr/bin/env python3
"""Phase 9: Auswertung des Zellvergleichs - strikt und offset-korrigiert.

Die Praeregistrierung verlangt `c` als 0-basierten Index ueber die
**Datenspalten**. Das Modell hat in allen drei Faellen die Labelspalte
mitgezaehlt (c=1 fuer die erste Datenspalte). Das ist ein
Konventionsunterschied, kein Lesefehler - die Werte und Koepfe stimmen.

Deshalb werden zwei Kennzahlen getrennt ausgewiesen:

* **strikt**: `c` genau wie praeregistriert verglichen.
* **offset**: `c-1` fuer Zeilen mit c >= 1 (Modell zaehlt Labelspalte mit).

Die zweite Zahl ersetzt die erste nicht; sie wird als das berichtet, was sie
ist - eine Auswertung unter dokumentierter Konvention.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase9_zellvergleich"


def norm(text: str) -> str:
    s = str(text).replace("\u2212", "-").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def zahl_muster(v: str):
    """M und SD aus '67.52 (20.21)' - sonst None."""
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*\((\d+(?:\.\d+)?)\)$", norm(v))
    return (float(m.group(1)), float(m.group(2))) if m else None


def auswerten(tabelle: dict, zeilen: list[dict], offset: bool) -> dict:
    soll = {}
    for zi in tabelle["zeilen"]:
        for c, v in enumerate(zi["v"]):
            soll[(norm(zi["r"]).casefold(), c)] = (norm(v), norm(tabelle["spalten"][c]))

    ist = {}
    for z in zeilen:
        try:
            c = int(z["c"]) - (1 if offset else 0)
        except Exception:
            continue
        key = (norm(z["r"]).casefold(), c)
        if key in ist:
            continue
        ist[key] = (norm(z["v"]), norm(z["h"]))

    geliefert = [k for k in soll if k in ist]
    korrekt = [k for k in geliefert if ist[k][0] == soll[k][0]]
    kopf = [k for k in geliefert if ist[k][1] == soll[k][1]]
    m_sd_ok = 0
    m_sd_geprueft = 0
    for k in geliefert:
        a, b = zahl_muster(soll[k][0]), zahl_muster(ist[k][0])
        if a and b:
            m_sd_geprueft += 1
            if a == b:
                m_sd_ok += 1
    return {
        "soll_zellen": len(soll),
        "geliefert": len(geliefert),
        "vollstaendigkeit": round(len(geliefert) / len(soll), 4) if soll else 0.0,
        "exakt": len(korrekt),
        "zellgenauigkeit": round(len(korrekt) / len(soll), 4) if soll else 0.0,
        "kopf_richtig": len(kopf),
        "armzuordnung": round(len(kopf) / len(geliefert), 4) if geliefert else 0.0,
        "m_sd_geprueft": m_sd_geprueft,
        "m_sd_richtig": m_sd_ok,
        "abweichungen": [
            {"zeile": k[0], "spalte": k[1], "soll": soll[k][0], "ist": ist[k][0]}
            for k in geliefert if ist[k][0] != soll[k][0]
        ][:8],
    }


def main() -> int:
    plan = json.loads((ZIEL / "soll_zellen.json").read_text(encoding="utf-8"))
    ergebnis = {"faelle": []}
    for tabelle in plan["tabellen"]:
        eintrag = {"id": tabelle["id"], "laeufe": []}
        for lauf in (1, 2):
            pfad = ZIEL / f"{tabelle['id']}_lauf{lauf}.txt"
            if not pfad.exists():
                continue
            roh = [z.strip() for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]
            zeilen, kaputt = [], 0
            for z in roh:
                try:
                    obj = json.loads(z)
                except Exception:
                    kaputt += 1
                    continue
                if all(k in obj for k in ("t", "r", "c", "h", "v")):
                    zeilen.append(obj)
                else:
                    kaputt += 1
            eintrag["laeufe"].append({
                "lauf": lauf,
                "zeilen_gesamt": len(roh),
                "gueltig": len(zeilen),
                "invalid": kaputt,
                "strikt": auswerten(tabelle, zeilen, offset=False),
                "offset": auswerten(tabelle, zeilen, offset=True),
            })
        if len(eintrag["laeufe"]) == 2:
            a = (ZIEL / f"{tabelle['id']}_lauf1.txt").read_text(encoding="utf-8")
            b = (ZIEL / f"{tabelle['id']}_lauf2.txt").read_text(encoding="utf-8")
            eintrag["reproduzierbar"] = (a == b)
        ergebnis["faelle"].append(eintrag)

    (ZIEL / "auswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    for f in ergebnis["faelle"]:
        print(f"== {f['id']} (reproduzierbar: {f.get('reproduzierbar')})")
        for l in f["laeufe"]:
            s, o = l["strikt"], l["offset"]
            print(f"  Lauf {l['lauf']}: gueltig {l['gueltig']}/{l['zeilen_gesamt']}"
                  f" | strikt geliefert {s['geliefert']}/{s['soll_zellen']}"
                  f" korrekt {s['exakt']}"
                  f" | offset korrekt {o['exakt']}/{o['soll_zellen']}"
                  f" ({o['zellgenauigkeit']:.1%})"
                  f" | Koepfe {o['kopf_richtig']}/{o['geliefert']}"
                  f" | M/SD {o['m_sd_richtig']}/{o['m_sd_geprueft']}")
            for ab in o["abweichungen"][:4]:
                print(f"      abweichung {ab['zeile']} c={ab['spalte']}: "
                      f"soll {ab['soll']!r} ist {ab['ist']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
