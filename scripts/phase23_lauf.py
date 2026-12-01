#!/usr/bin/env python3
"""Phase 23: Runner fuer den praeregistrierten Vergleich.

Aufruf:
    python scripts/phase23_lauf.py --trocken     # kein Netz, nutzt Phase-19-Antworten
    python scripts/phase23_lauf.py --go          # Netz, nur mit PHASE23_FREIGABE=1

Ohne `--go` und ohne gesetzte Freigabe passiert kein Netzzugriff. Der
Trockenlauf prueft die gesamte Kette (Prompt -> Antwort -> Kandidaten ->
Resolver -> Validator -> Konstruktion) mit gespeicherten Antworten.

Vor dem ersten Netzzugriff prueft `--go` die eingefrorenen Hashes und jeden
instanziierten Prompt gegen die Goldwerte. Rohantwort, Kandidaten und
Entscheidung liegen getrennt; die Auswertung schreibt nie in die Antwort.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase22_kern import (BASIS, kandidaten_bauen, lade_lauf, lade_schema,  # noqa: E402
                          lade_v4, vertrag_bauen)
from phase23_auswertung import bewerte, lade_gold, pdf_vorhanden  # noqa: E402
from phase23_blind import gold_tokens, treffer as blind_treffer  # noqa: E402
from phase23_prompts import prompt_b_bauen, sha  # noqa: E402
import phase19_vision as p19  # noqa: E402

QUELLEN = p19.QUELLEN
ZIEL = BASIS / "phase23_vergleich"
ROH = ZIEL / "rohdaten"
EFFEKTE = [("S001/R001", "S001.pdf", 7), ("S004/R001", "S004.pdf", 7)]

# Ein Eigentuemer fuer die Pflichtliste: der Runner. Das Audit schreibt genau
# diese Liste nach eingefroren.json; eine Teilmenge besteht den Preflight nicht.
PFLICHT_DATEIEN = (
    "scripts/phase22_kern.py", "scripts/phase22_lauf.py",
    "scripts/phase22_tests.py", "scripts/phase19_vision.py",
    "scripts/phase23_prompts.py", "scripts/phase23_auswertung.py",
    "scripts/phase23_lauf.py", "scripts/phase23_plan.py",
    "scripts/phase23_blind.py",
    "data/meta_nachbau/phase21_gold_v4/referenz_v4.json",
    "data/meta_nachbau/phase20_definition/definitionen.json",
    "data/meta_nachbau/phase14_referenzvalidierung/referenz_schema_v1.json",
    "data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv",
    "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.pdf",
    "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf",
    "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.txt",
    "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.txt",
    "data/meta_nachbau/phase23_vergleich/praeregistrierung.md",
    "data/meta_nachbau/phase23_vergleich/nachtrag_01.md",
)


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


def pruefe_eingefroren(pfad: Path | None = None) -> list[str]:
    """Der Lauf darf nur gegen den Stand starten, der auditiert wurde."""
    p = pfad or (ZIEL / "eingefroren.json")
    if not p.exists():
        return [f"{p.name} fehlt - bitte scripts/phase23_audit_vorlauf.py laufen lassen"]
    try:
        daten = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return [f"{p.name} nicht lesbar: {e}"]
    soll = daten.get("dateien") or {}
    if not soll:
        return [f"{p.name} enthaelt keine Dateien"]
    fehlend = [rel for rel in PFLICHT_DATEIEN if rel not in soll]
    if fehlend:
        return [f"{rel} fehlt in {p.name}" for rel in fehlend]
    probleme = []
    for rel, h in soll.items():
        datei = ROOT / rel
        if not datei.exists():
            probleme.append(f"{rel} fehlt")
            continue
        ist = hashlib.sha256(datei.read_bytes()).hexdigest()
        if ist != h:
            probleme.append(f"{rel}: {ist[:12]} statt {h[:12]}")
    return probleme


def pruefe_blind(name: str, prompt: str, gold: dict) -> None:
    treffer = blind_treffer(prompt, gold_tokens(gold))
    if treffer:
        raise RuntimeError(f"Goldwerte im Prompt {name}: {treffer}")


async def frage_mit_wiederholung(png: bytes, prompt: str, name: str,
                                 zaehler: dict, max_versuche: int = 10):
    """Ein HTTP-Fehler darf einen bezahlten Lauf nicht sofort beenden.

    Hoechstens ein Wiederholungsversuch je Aufruf, global hoechstens
    `max_versuche` Versuche (die Praeregistrierung nennt zehn).
    """
    letzter = None
    for versuch in (1, 2):
        if zaehler["versuche"] >= max_versuche:
            raise RuntimeError(f"Obergrenze {max_versuche} Versuche erreicht")
        zaehler["versuche"] += 1
        try:
            return await p19.frage(png, prompt)
        except Exception as e:  # noqa: BLE001 - HTTP/Netzfehler
            letzter = e
            if versuch == 2 or zaehler["versuche"] >= max_versuche:
                raise
            print(f"{name}: Fehler, Wiederholung ({e})")
            await asyncio.sleep(2)
    raise RuntimeError(f"{name}: kein Ergebnis") from letzter


def trocken() -> int:
    """Kette ohne Netz: gespeicherte Phase-19-Antworten durch den Runner."""
    v4, schema, lauf = lade_v4(), lade_schema(), lade_lauf()
    gold = lade_gold()
    bericht = {}
    for ident, pdf, _ in EFFEKTE:
        vertrag = vertrag_bauen(ident, v4["effekte"][ident], schema[ident])
        roh = (lauf[ident]["stufe_b"] or {}).get("antwort") or ""
        ks = kandidaten_aus_antwort(ident, roh)
        bericht[ident] = {"kandidaten_anzahl": len(ks),
                          **bewerte(ident, ks, vertrag, pdf, gold[ident])}
    (ZIEL / "trockenlauf.json").write_text(
        json.dumps({"status": "trockenlauf", "kein_netz": True, "effekte": bericht},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    for ident, b in bericht.items():
        print(f"{ident:<12} kandidaten={b['kandidaten_anzahl']:<3} freigabe={b['freigabe']!s:<5} "
              f"klasse={b['klasse']} codes={','.join(b['codes']) or '-'} "
              f"pool_korrekt={b['pool_korrekt']}")
    return 0


async def echt() -> int:
    if os.environ.get("PHASE23_FREIGABE") != "1":
        print("Kein Lauf: PHASE23_FREIGABE=1 fehlt. Abbruch ohne Netzzugriff.")
        return 2

    probleme = pruefe_eingefroren()
    if probleme:
        print("Kein Lauf: eingefrorene Grundlagen weichen ab.")
        for p in probleme:
            print("  -", p)
        return 3

    v4, schema = lade_v4(), lade_schema()
    ALLE_GOLD = lade_gold()
    ROH.mkdir(parents=True, exist_ok=True)
    ergebnis = {"status": "laufend", "phase": 23, "effekte": {}}
    zaehler = {"versuche": 0}

    for ident, pdf, seite in EFFEKTE:
        vertrag = vertrag_bauen(ident, v4["effekte"][ident], schema[ident])
        if not vertrag["vollstaendig"] or not pdf_vorhanden(ident):
            grund = ("Vertrag unvollstaendig: " + ", ".join(vertrag["fehlende_angaben"])
                     if not vertrag["vollstaendig"] else "PDF fehlt")
            (ZIEL / "abbruch.json").write_text(
                json.dumps({"status": "abgebrochen", "effekt": ident, "grund": grund},
                           ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Kein Lauf: {ident}: {grund}")
            return 4

        gold = ALLE_GOLD[ident]
        png = p19.seite_als_png(pdf, seite)
        kurz = ident.replace("/", "_")
        prompts, antwort_hashes, usage = {}, {}, {}

        def protokoll(name, prompt, antwort, u, ks):
            prompts[name] = sha(prompt)
            antwort_hashes[name] = sha(antwort)
            usage[name] = u
            (ROH / f"{kurz}_{name}.prompt.txt").write_text(prompt, encoding="utf-8")
            (ROH / f"{kurz}_{name}.antwort.txt").write_text(antwort, encoding="utf-8")
            (ROH / f"{kurz}_{name}.kandidaten.json").write_text(
                json.dumps(ks, ensure_ascii=False, indent=2), encoding="utf-8")
            (ROH / f"{kurz}_{name}.meta.json").write_text(
                json.dumps({"prompt_sha256": sha(prompt),
                            "antwort_sha256": sha(antwort), "usage": u},
                           ensure_ascii=False, indent=2), encoding="utf-8")

        # Bedingung A: Phase-19-Prompts.
        pa = p19.prompt_a(ident)
        pruefe_blind("A1", pa, gold)
        a1, u = await frage_mit_wiederholung(png, pa, "A1", zaehler)
        protokoll("A1", pa, a1, u, kandidaten_aus_antwort(ident, a1))
        kopf = (zeilen_parsen(a1) or [{}])[0]
        struktur = kopf.get("struktur", "")
        a2_ks, a2_uebersprungen = [], True
        if struktur and struktur.strip().lower() not in ("unbestimmt", "unklar"):
            pb_a = p19.prompt_b(ident, struktur, kopf.get("tabelle", ""), kopf.get("zeile", ""))
            pruefe_blind("A2", pb_a, gold)
            a2, u = await frage_mit_wiederholung(png, pb_a, "A2", zaehler)
            a2_ks = kandidaten_aus_antwort(ident, a2)
            protokoll("A2", pb_a, a2, u, a2_ks)
            a2_uebersprungen = False

        # Bedingung B: Vertragsprompt + Werteprompt zur Vertragsstruktur.
        pb = prompt_b_bauen(ident, vertrag)
        pruefe_blind("B1", pb, gold)
        b1, u = await frage_mit_wiederholung(png, pb, "B1", zaehler)
        b1_ks = kandidaten_aus_antwort(ident, b1)
        protokoll("B1", pb, b1, u, b1_ks)

        pb_b = p19.prompt_b(ident, vertrag["methode"], vertrag["tabelle_soll"],
                            vertrag["zeilenlabel_soll"])
        pruefe_blind("B2", pb_b, gold)
        b2, u = await frage_mit_wiederholung(png, pb_b, "B2", zaehler)
        b2_ks = kandidaten_aus_antwort(ident, b2)
        protokoll("B2", pb_b, b2, u, b2_ks)

        # Der kombinierte Pool ist ein reiner Parse beider Antworten. Er wird
        # vor jeder Goldberuehrung geschrieben und danach nicht mehr veraendert.
        b_ks = kandidaten_aus_antwort(ident, b1 + "\n" + b2)
        ergebnis["effekte"][ident] = {
            "A": bewerte(ident, a2_ks, vertrag, pdf, gold),
            "B": bewerte(ident, b_ks, vertrag, pdf, gold),
            "struktur_A": struktur, "a2_uebersprungen": a2_uebersprungen,
            "prompt_sha256": prompts, "antwort_sha256": antwort_hashes,
            "usage": usage, "seite": seite, "pdf": pdf,
        }
        (ZIEL / "ergebnis.json").write_text(
            json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{ident}: A klasse={ergebnis['effekte'][ident]['A']['klasse']} "
              f"B klasse={ergebnis['effekte'][ident]['B']['klasse']}")

    ergebnis["versuche"] = zaehler["versuche"]
    ergebnis["status"] = "abgeschlossen"
    (ZIEL / "ergebnis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--trocken", action="store_true")
    g.add_argument("--go", action="store_true")
    a = ap.parse_args()
    if a.go:
        return asyncio.run(echt())
    return trocken()


if __name__ == "__main__":
    raise SystemExit(main())
