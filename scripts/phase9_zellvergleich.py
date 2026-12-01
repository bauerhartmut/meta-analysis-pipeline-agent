#!/usr/bin/env python3
"""Phase 9: Zellgenauer Vergleich Text-LLM / deterministischer Leser / Vision.

Design steht in `data/meta_nachbau/phase9_zellvergleich/praeregistrierung.md`
und wurde vor dem ersten Aufruf committet. Hier wird nichts nachjustiert.

Der Vision-Arm bekommt einen **strikten, flachen** Prompt: eine JSON-Zeile pro
gedruckter Zelle. Grund aus Phase 8: verschachteltes JSON entartete (doppelte
Schluessel, fehlende Klammern, Wiederholungsschleifen). Ein Objekt pro Zeile
ist zeilenweise validierbar.

Das Modell transkribiert nur. Das Parsen von M/SD/Koeffizient/SE/p ist
deterministisch und passiert hier, nicht im Modell.

Aufruf:
    python scripts/phase9_zellvergleich.py --durchgaenge 2
    python scripts/phase9_zellvergleich.py --trocken
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase9_zellvergleich"
CACHE = ROOT / "data" / "meta_nachbau" / "phase8_pfadvergleich" / "seiten"
SEITEN = ZIEL / "seiten"
MODELL = "hessian.ai/qwen3-vl-30b-a3b-instruct-awq"


def norm(text: str) -> str:
    """Die DEFININERTE Normalisierung - vor dem Lauf festgelegt."""
    s = str(text).replace("\u2212", "-").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def prompt_fuer(tabelle: dict) -> str:
    zusatz = tabelle.get("zusatz", "")
    return (
        "Read only the table on this page whose caption contains "
        f'"{tabelle["caption_hinweis"]}".\n'
        f"{zusatz}\n" if zusatz else
        "Read only the table on this page whose caption contains "
        f'"{tabelle["caption_hinweis"]}".\n'
    ) + (
        "Answer ONLY with one JSON object per line - no list, no wrapper, no "
        "commentary, no empty lines.\n"
        "One line per printed data cell:\n"
        '{"t":"' + tabelle["id"] + '","r":"<row label exactly as printed>",'
        '"c":<0-based index over the data columns>,'
        '"h":"<column header exactly as printed>",'
        '"v":"<cell content exactly as printed>"}\n'
        "- Copy signs, decimals, parentheses and percent exactly as printed.\n"
        "- Do not compute, do not convert, do not repeat earlier lines.\n"
        "- Output every data cell of the rows, in reading order."
    )


def seite_als_png(pdf: str, seite: int) -> bytes:
    """Phase-8-Cache wiederverwenden, wenn vorhanden."""
    for alt in CACHE.glob("*.png"):
        if alt.stat().st_size > 0 and f"{pdf.split('.')[0].lower()}" in alt.name.lower():
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(str(QUELLEN / pdf))
            seite_im_cache = 7 if "S001" in alt.name else 28 if "S002" in alt.name else None
            if seite_im_cache == seite:
                return alt.read_bytes()
    import pypdfium2 as pdfium
    from research_agent.research.vision_table import png_bytes
    doc = pdfium.PdfDocument(str(QUELLEN / pdf))
    return png_bytes(doc[seite - 1].render(scale=150 / 72).to_numpy())


async def frage(png: bytes, prompt: str) -> tuple[str, dict]:
    import aiohttp
    from research_agent.config import get_config

    cfg = get_config()
    base = (getattr(cfg, "tudagpt_api_base", "") or "").rstrip("/")
    key = getattr(cfg, "tudagpt_api_key", "") or ""
    payload = {
        "model": MODELL,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(png).decode()}},
        ]}],
        "max_tokens": 3000,
        "temperature": 0.0,
    }
    async with aiohttp.ClientSession() as s:
        async with s.post(base + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}"},
                          json=payload,
                          timeout=aiohttp.ClientTimeout(total=300)) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:300]}")
            antwort = await r.json()
    return antwort["choices"][0]["message"]["content"], antwort.get("usage") or {}


def zeilen_lesen(text: str) -> tuple[list[dict], dict]:
    """Zeilenweise Validierung. Keine Reparatur - was nicht parst, parst nicht."""
    roh = [z.strip() for z in text.splitlines() if z.strip()]
    gut, kaputt = [], []
    for zeile in roh:
        if not zeile.startswith("{"):
            kaputt.append({"grund": "kein JSON-Objekt", "text": zeile[:80]})
            continue
        try:
            obj = json.loads(zeile)
        except Exception as exc:
            kaputt.append({"grund": type(exc).__name__, "text": zeile[:80]})
            continue
        if not all(k in obj for k in ("t", "r", "c", "h", "v")):
            kaputt.append({"grund": "Feld fehlt", "text": zeile[:80]})
            continue
        gut.append(obj)
    return gut, {"zeilen_gesamt": len(roh), "gueltig": len(gut),
                 "invalid": len(kaputt), "beispiele": kaputt[:5]}


def vergleiche(tabelle: dict, ist: list[dict]) -> dict:
    """Zellvergleich gegen die vorab festgelegten Sollwerte."""
    soll = {}
    soll_kopf = {}
    for zi in tabelle["zeilen"]:
        for c, v in enumerate(zi["v"]):
            key = (norm(zi["r"]).casefold(), c)
            soll[key] = norm(v)
            soll_kopf[key] = norm(tabelle["spalten"][c])

    ist_map, dubletten = {}, 0
    for z in ist:
        try:
            key = (norm(z["r"]).casefold(), int(z["c"]))
        except Exception:
            continue
        if key in ist_map:
            dubletten += 1
            continue
        ist_map[key] = {"v": norm(z["v"]), "h": norm(z["h"])}

    geliefert = [k for k in soll if k in ist_map]
    korrekt = [k for k in geliefert if ist_map[k]["v"] == soll[k]]
    kopf_ok = [k for k in geliefert if ist_map[k]["h"] == soll_kopf[k]]

    fehler = []
    for k in geliefert:
        if ist_map[k]["v"] != soll[k]:
            fehler.append({"zeile": k[0], "spalte": k[1],
                           "soll": soll[k], "ist": ist_map[k]["v"]})
    return {
        "soll_zellen": len(soll),
        "geliefert": len(geliefert),
        "vollstaendigkeit": round(len(geliefert) / len(soll), 4) if soll else 0,
        "exakt_korrekt": len(korrekt),
        "zellgenauigkeit": round(len(korrekt) / len(soll), 4) if soll else 0,
        "kopf_korrekt": len(kopf_ok),
        "armzuordnung": round(len(kopf_ok) / len(geliefert), 4) if geliefert else 0,
        "dubletten": dubletten,
        "fehler": fehler[:10],
    }


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--durchgaenge", type=int, default=2)
    ap.add_argument("--trocken", action="store_true")
    args = ap.parse_args()

    ZIEL.mkdir(parents=True, exist_ok=True)
    SEITEN.mkdir(parents=True, exist_ok=True)
    plan = json.loads((ZIEL / "soll_zellen.json").read_text(encoding="utf-8"))

    ergebnis = {"modell": MODELL, "durchgaenge": args.durchgaenge, "faelle": []}
    for tabelle in plan["tabellen"]:
        png = seite_als_png(tabelle["pdf"], tabelle["seite"])
        (SEITEN / f"{tabelle['id']}.png").write_bytes(png)
        print(f"{tabelle['id']}: Seite {tabelle['seite']}, {len(png)} Bytes")
        eintrag = {"id": tabelle["id"], "seite": tabelle["seite"],
                   "prompt": prompt_fuer(tabelle), "laeufe": []}
        if args.trocken:
            ergebnis["faelle"].append(eintrag)
            continue
        for lauf in range(1, args.durchgaenge + 1):
            try:
                text, usage = await frage(png, prompt_fuer(tabelle))
            except Exception as exc:
                eintrag["laeufe"].append({"lauf": lauf, "fehler": repr(exc)[:300]})
                print("   Lauf %d FEHLER: %s" % (lauf, repr(exc)[:150]))
                continue
            (ZIEL / f"{tabelle['id']}_lauf{lauf}.txt").write_text(text, encoding="utf-8")
            gut, statistik = zeilen_lesen(text)
            bewertung = vergleiche(tabelle, gut)
            eintrag["laeufe"].append({"lauf": lauf, "usage": usage,
                                      "format": statistik, "bewertung": bewertung,
                                      "roh_zeichen": len(text)})
            print("   Lauf %d: %d gueltig / %d Zeilen | geliefert %d/%d | korrekt %d | "
                  "Koepfe %d" % (lauf, statistik["gueltig"], statistik["zeilen_gesamt"],
                                 bewertung["geliefert"], bewertung["soll_zellen"],
                                 bewertung["exakt_korrekt"], bewertung["kopf_korrekt"]))
        ergebnis["faelle"].append(eintrag)

    (ZIEL / "zellvergleich.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL / "zellvergleich.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
