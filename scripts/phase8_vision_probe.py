#!/usr/bin/env python3
"""Phase 8: Offene Vision-Lesung gegen zwei belegte Fehlerfaelle.

Warum: Der Textpfad liest S001 Tabelle 1 Zelle fuer Zelle (20/20 belegt), kann
die zusammengefassten Spaltenkoepfe aber nicht zuordnen (`mit_arm: 0` in
`phase3_msd_messung.json`). Bei S002 liest er das Vorzeichen falsch
(Harness +0,001 / +0,059; gedruckt -0,001 / -0,059). Beides sind Faelle, in
denen ein offener Bildleser helfen koennte - und beide sind nachpruefbar.

Der Test ist bewusst offen: Der Prompt verlangt die Tabellenstruktur (Bild-
unterschrift, Spaltenkoepfe, zusammengefasste Kopfzeilen, Zeilen), NICHT ein
festes Feldschema. Damit unterscheidet er sich vom starren
`_EXTRACT_PROMPT` in `research_agent/research/vision_table.py`, der Arme und
Fallzahlen gar nicht abfragt.

Kein Sollwert steht im Prompt - sonst waere der Test zirkulaer. Der Abgleich
passiert erst danach, lokal, gegen die gedruckten Werte.

Aufruf:
    python scripts/phase8_vision_probe.py            # rendert + fragt
    python scripts/phase8_vision_probe.py --trocken  # nur rendern, kein Aufruf
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase8_pfadvergleich"
SEITEN = ZIEL / "seiten"

# Offener Prompt: Struktur statt Schema. Keine gesuchten Zahlen.
PROMPT = (
    "Read this page carefully, including its tables. Answer ONLY with JSON:\n"
    '{"tables": [{"caption": "...", "columns": ["..."], '
    '"merged_headers": [{"text": "...", "covers_columns": [0, 1]}], '
    '"rows": [{"label": "...", "cells": ["..."]}]}]}\n'
    "- Transcribe the column headers exactly as printed, in order.\n"
    "- A header printed once above several columns is a merged header: name the\n"
    "  columns it covers by index.\n"
    "- Give every row with its label and one cell string per column, exactly as\n"
    "  printed (keep signs, decimals, parentheses such as '67.52 (20.21)').\n"
    "- Do not compute, do not convert, do not fill gaps. If a cell is empty, use\n"
    '  "".'
)

# Fall A: S001 Tabelle 1 - Arme trotz belegter Zellen nicht zugeordnet.
# Fall B: S002 Tabelle A.11 - Vorzeichen im Textpfad verloren.
FAELLE = [
    {
        "id": "A_s001_tabelle1",
        "pdf": "S001.pdf",
        "seite": 7,
        "frage": "Werden die Arme (LLM/Human) den Werten 67.52 und 59.91 "
                 "zugeordnet, die der deterministische Parser nur als Zellen "
                 "sieht?",
        "soll": {"werte": ["67.52", "20.21", "59.91", "19.44"],
                 "zuordnung": {"67.52": "LLM/Chatbot-Arm", "59.91": "Human-Arm"},
                 "n": ["354", "354"]},
    },
    {
        "id": "B_s002_tabelle_a11",
        "pdf": "S002.pdf",
        "seite": 28,
        "frage": "Liest die offene Bildlesung das gedruckte Minus "
                 "(-0.001 / -0.059), das der Textpfad als +0.001 / +0.059 "
                 "ausgab?",
        "soll": {"werte": ["-0.001", "-0.059"],
                 "zuordnung": {"-0.001": "Binary DVs", "-0.059": "Scale DVs"}},
    },
]


def rendern(pdf: str, seite: int) -> tuple[bytes, int, int]:
    import pypdfium2 as pdfium
    from research_agent.research.vision_table import png_bytes

    doc = pdfium.PdfDocument(str(QUELLEN / pdf))
    bmp = doc[seite - 1].render(scale=150 / 72)
    arr = bmp.to_numpy()
    return png_bytes(arr), arr.shape[1], arr.shape[0]


async def frage_modell(png: bytes) -> tuple[str, dict]:
    import aiohttp
    from research_agent.config import get_config

    cfg = get_config()
    base = (getattr(cfg, "tudagpt_api_base", "") or "").rstrip("/")
    key = getattr(cfg, "tudagpt_api_key", "") or ""
    if not base or not key:
        raise RuntimeError("Vision-Endpunkt nicht konfiguriert")
    payload = {
        "model": "hessian.ai/qwen3-vl-30b-a3b-instruct-awq",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(png).decode()}},
        ]}],
        "max_tokens": 1600,
        "temperature": 0.0,
    }
    async with aiohttp.ClientSession() as s:
        async with s.post(base + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}"},
                          json=payload,
                          timeout=aiohttp.ClientTimeout(total=240)) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:300]}")
            antwort = await r.json()
    text = antwort["choices"][0]["message"]["content"]
    usage = antwort.get("usage") or {}
    return text, usage


def pruefe(fall: dict, text: str) -> dict:
    """Reiner Stringabgleich gegen die gedruckten Werte - keine Bewertung."""
    kompakt = text.replace(" ", "")
    treffer = {}
    for wert in fall["soll"]["werte"]:
        treffer[wert] = wert in kompakt or wert.replace(".", ",") in kompakt
    try:
        daten = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except Exception:
        daten = None
    arm_zuordnung = {}
    if daten:
        for tabelle in daten.get("tables", []):
            spalten = [str(c) for c in tabelle.get("columns", [])]
            for zeile in tabelle.get("rows", []):
                zellen = [str(c) for c in zeile.get("cells", [])]
                for wert in fall["soll"]["werte"]:
                    if any(wert.replace("-", "") in z.replace(" ", "") for z in zellen):
                        arm_zuordnung[wert] = spalten[:len(zellen)]
    return {"werte_gefunden": treffer,
            "alle_werte": all(treffer.values()),
            "spaltenkoepfe_je_wert": arm_zuordnung,
            "json_parsebar": daten is not None,
            "antwort_zeichen": len(text)}


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trocken", action="store_true", help="nur rendern")
    args = ap.parse_args()
    ZIEL.mkdir(parents=True, exist_ok=True)
    SEITEN.mkdir(parents=True, exist_ok=True)

    ergebnis = {"modus": "offen - Struktur statt Schema",
                "prompt": PROMPT, "faelle": []}
    for fall in FAELLE:
        png, breite, hoehe = rendern(fall["pdf"], fall["seite"])
        pfad = SEITEN / f"{fall['id']}.png"
        pfad.write_bytes(png)
        eintrag = {"id": fall["id"], "pdf": fall["pdf"], "seite": fall["seite"],
                   "frage": fall["frage"], "soll": fall["soll"],
                   "bild": f"{breite}x{hoehe}", "png_bytes": len(png)}
        print(f"{fall['id']}: Seite {fall['seite']} gerendert "
              f"({breite}x{hoehe}, {len(png)} Bytes)")
        if not args.trocken:
            try:
                text, usage = await frage_modell(png)
                (ZIEL / f"{fall['id']}_antwort.txt").write_text(text, encoding="utf-8")
                eintrag["usage"] = usage
                eintrag["pruefung"] = pruefe(fall, text)
                print("   Werte gefunden:", eintrag["pruefung"]["werte_gefunden"],
                      "| alle:", eintrag["pruefung"]["alle_werte"])
                print("   Tokens:", usage)
            except Exception as exc:
                eintrag["fehler"] = repr(exc)[:300]
                print("   FEHLER:", repr(exc)[:200])
        ergebnis["faelle"].append(eintrag)

    (ZIEL / "vision_probe.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL / "vision_probe.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
