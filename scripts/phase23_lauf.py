#!/usr/bin/env python3
"""Phase 23: Runner fuer den praeregistrierten Vergleich.

Aufruf:
    python scripts/phase23_lauf.py --trocken     # kein Netz, nutzt Phase-19-Antworten
    python scripts/phase23_lauf.py --go          # Netz, nur mit PHASE23_FREIGABE=1

Ohne `--go` und ohne gesetzte Freigabe passiert kein Netzzugriff. Der
Trockenlauf prueft die gesamte Kette (Prompt -> Antwort -> Kandidaten ->
Resolver -> Validator) mit gespeicherten Antworten.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase22_kern import (BASIS, auswaehlen, kandidaten_bauen, konstruiere,  # noqa: E402
                          lade_lauf, lade_schema, lade_v4, norm, resolver,
                          validator, vertrag_bauen)
import phase19_vision as p19  # noqa: E402

QUELLEN = p19.QUELLEN
ZIEL = BASIS / "phase23_vergleich"
ROH = ZIEL / "rohdaten"
EFFEKTE = [("S001/R001", "S001.pdf", 7), ("S004/R001", "S004.pdf", 7)]

PROMPT_B = """You see one page of an academic paper. A meta-analysis needs exactly one
effect with this contract:

- target outcome: {zielgroesse}
- timepoint: {zeitpunkt}
- treatment arm: {treatment}
- control arm: {control}
- required statistics: {benoetigt}
- calculation method: {methode}

List every candidate cell on this page that could serve this contract.
Do not compute anything. Do not choose a "best" value.

Answer ONLY with one JSON object per line, no wrapper, no commentary:
{{"id":"{ident}","feld":"<M_treatment|SD_treatment|n_treatment|M_control|SD_control|n_control|M_diff|SE_diff|odds_ratio|F_value|df>","wert":"<value exactly as printed>","einheit":"<unit as printed>","tabelle":"<caption exactly as printed>","zeile":"<row label exactly as printed>","spalte":"<column header exactly as printed>","zeitpunkt":"<pre|post|unbestimmt>","herkunft":"<berichtet|abgeleitet|nicht_verfuegbar>"}}

Rules: `berichtet` only if the number is printed in that cell. If a required
statistic does not appear on the page, answer
{{"id":"{ident}","nicht_verfuegbar":true,"grund":"<one sentence>"}}.
Never infer a unit from the size of a number."""


def zielgroesse_sauber(text: str | None) -> str:
    """'compliance rate (Compliance rate)' -> 'compliance rate'."""
    if not text:
        return ""
    t = text.strip()
    if t.endswith(")") and "(" in t:
        vor, klammer = t.rsplit("(", 1)
        if klammer.rstrip(")").strip().lower() == vor.strip().lower():
            return vor.strip()
    return t


def zeilen_parsen(text: str) -> list[dict]:
    out = []
    for zeile in (text or "").splitlines():
        zeile = zeile.strip()
        if not zeile.startswith("{"):
            continue
        try:
            out.append(json.loads(zeile))
        except json.JSONDecodeError:
            continue
    return out


def kandidaten_aus_antwort(ident: str, antwort: str) -> list[dict]:
    roh = []
    for z in zeilen_parsen(antwort):
        if z.get("nicht_verfuegbar"):
            continue
        if not z.get("feld"):
            continue
        roh.append({"feld": z.get("feld"), "wert": z.get("wert"),
                    "einheit": z.get("einheit"), "tabelle": z.get("tabelle"),
                    "zeile": z.get("zeile"), "spalte": z.get("spalte"),
                    "zeitpunkt": z.get("zeitpunkt"), "herkunft": z.get("herkunft")})
    return kandidaten_bauen(ident, roh)


def tabellenzeile_belegt(pdf: str, caption: str | None) -> bool:
    """Traegt die Caption ohne Tabellennummer den Vertrag trotzdem?

    Regel (abweichung_02.md): Nennt der Kandidat keine Tabellennummer, gilt
    die Tabelle als belegt, wenn seine Caption wortgleich im Quelltext des
    Papers steht. Dann ist es eine echte, gedruckte Caption dieses Papers -
    nur ohne Nummer. Sonst bleibt die Tabellenpruefung offen (Klasse 5).
    """
    if not caption or len(norm(caption)) < 25:
        return False
    txt = QUELLEN / pdf.replace(".pdf", ".txt")
    if not txt.exists():
        return False
    for kod in ("utf-8", "cp1252", "latin-1"):
        try:
            quelle = norm(txt.read_text(encoding=kod))
            break
        except UnicodeDecodeError:
            continue
    else:
        return False
    flach = lambda s: re.sub(r"\s+", "", norm(s))  # noqa: E731
    return flach(caption)[:40] in flach(quelle)


def bewerte(ident: str, kandidaten: list[dict], vertrag: dict, pdf: str) -> dict:
    res = resolver(kandidaten, vertrag)
    aus = auswaehlen(kandidaten, vertrag, res)
    urteil = validator(kandidaten, vertrag, res, aus)
    captions = {k.get("tabelle") for k in kandidaten if k.get("tabelle")}
    belegt = any(tabellenzeile_belegt(pdf, c) for c in captions)
    return {"resolver": res["status"], "auswahl": {k: v["wert"] for k, v in aus["felder"].items()},
            "freigabe": urteil["freigabe"], "codes": urteil["codes"],
            "tabelle_pruefbar": urteil.get("tabelle_pruefbar"),
            "tabelle_durch_caption_belegt": belegt,
            "effekt": konstruiere(vertrag, urteil, aus)}


def trocken() -> int:
    """Kette ohne Netz: gespeicherte Phase-19-Antworten durch den Runner."""
    v4, schema, lauf = lade_v4(), lade_schema(), lade_lauf()
    bericht = {}
    for ident, pdf, _ in EFFEKTE:
        vertrag = vertrag_bauen(ident, v4["effekte"][ident], schema[ident])
        roh = (lauf[ident]["stufe_b"] or {}).get("antwort") or ""
        ks = kandidaten_aus_antwort(ident, roh)
        bericht[ident] = {"kandidaten": len(ks),
                          **bewerte(ident, ks, vertrag, pdf)}
    (ZIEL / "trockenlauf.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    for ident, b in bericht.items():
        print(f"{ident:<12} kandidaten={b['kandidaten']:<3} freigabe={b['freigabe']!s:<5} "
              f"codes={','.join(b['codes']) or '-'}")
    return 0


async def echt() -> int:
    if os.environ.get("PHASE23_FREIGABE") != "1":
        print("Kein Lauf: PHASE23_FREIGABE=1 fehlt. Abbruch ohne Netzzugriff.")
        return 2
    v4, schema = lade_v4(), lade_schema()
    ROH.mkdir(parents=True, exist_ok=True)
    ergebnis = {}
    for ident, pdf, seite in EFFEKTE:
        vertrag = vertrag_bauen(ident, v4["effekte"][ident], schema[ident])
        png = p19.seite_als_png(pdf, seite)

        # Bedingung A: Phase-19-Prompts.
        a1, _ = await p19.frage(png, p19.prompt_a(ident))
        struktur = (zeilen_parsen(a1) or [{}])[0].get("struktur", "unbestimmt")
        tabelle = (zeilen_parsen(a1) or [{}])[0].get("tabelle", "")
        zeile = (zeilen_parsen(a1) or [{}])[0].get("zeile", "")
        a2, _ = await p19.frage(png, p19.prompt_b(ident, struktur, tabelle, zeile))

        # Bedingung B: Vertragsprompt + Werteprompt zur Vertragsstruktur.
        pb = PROMPT_B.format(ident=ident,
                             zielgroesse=zielgroesse_sauber(vertrag["zielgroesse"]),
                             zeitpunkt=vertrag["zeitpunkt"],
                             treatment=vertrag["treatment"], control=vertrag["control"],
                             benoetigt=", ".join(vertrag["benoetigt"]),
                             methode=vertrag["methode"])
        b1, _ = await p19.frage(png, pb)
        b2, _ = await p19.frage(png, p19.prompt_b(ident, vertrag["methode"],
                                                  vertrag["tabelle_soll"],
                                                  vertrag["zeilenlabel_soll"]))

        (ROH / f"{ident.replace('/', '_')}_A1.txt").write_text(a1, encoding="utf-8")
        (ROH / f"{ident.replace('/', '_')}_A2.txt").write_text(a2, encoding="utf-8")
        (ROH / f"{ident.replace('/', '_')}_B1.txt").write_text(b1, encoding="utf-8")
        (ROH / f"{ident.replace('/', '_')}_B2.txt").write_text(b2, encoding="utf-8")

        ergebnis[ident] = {
            "A": bewerte(ident, kandidaten_aus_antwort(ident, a2), vertrag, pdf),
            "B": bewerte(ident, kandidaten_aus_antwort(ident, b1 + "\n" + b2), vertrag, pdf),
            "struktur_A": struktur,
        }
        print(f"{ident}: A freigabe={ergebnis[ident]['A']['freigabe']} "
              f"B freigabe={ergebnis[ident]['B']['freigabe']}")
    (ZIEL / "ergebnis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()
    if a.go:
        return asyncio.run(echt())
    return trocken()


if __name__ == "__main__":
    raise SystemExit(main())
