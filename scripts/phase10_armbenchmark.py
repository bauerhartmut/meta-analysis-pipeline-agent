#!/usr/bin/env python3
"""Phase 10: Zweistufiger Benchmark - Tabellenstruktur und Armzuordnung.

Stufe A liest nur das Seitenbild und gibt Header-Pfade plus Zellen aus.
Stufe B liest nur den Paper-Text und gibt das studienweite Arm-Mapping aus.
Die Verbindung macht der Validator hier, nicht das Modell.

Design und Metriken: data/meta_nachbau/phase10_armbenchmark/praeregistrierung.md
(committet vor dem ersten Aufruf).

Aufruf:
    python scripts/phase10_armbenchmark.py
    python scripts/phase10_armbenchmark.py --trocken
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
ZIEL = ROOT / "data" / "meta_nachbau" / "phase10_armbenchmark"
SEITEN = ZIEL / "seiten"
MODELL = "hessian.ai/qwen3-vl-30b-a3b-instruct-awq"
TEXT_GRENZE = 30000


def norm(text) -> str:
    s = str(text).replace("\u2212", "-").replace("\u03b7", "eta").replace("\u00b2", "2")
    s = s.replace("*", "")
    return re.sub(r"\s+", " ", s).strip().casefold()


def norm_pfad(pfad) -> list[str]:
    return [norm(p) for p in pfad if str(p).strip()]


def prompt_a(fall: dict) -> str:
    zusatz = fall.get("zusatz", "")
    kopf = (f'Read only the table on this page whose caption contains '
            f'"{fall["caption_hinweis"]}".')
    if zusatz:
        kopf += "\n" + zusatz
    return kopf + (
        "\nAnswer ONLY with one JSON object per line - no wrapper, no "
        "commentary, no blank lines.\n"
        "Two kinds of lines:\n"
        '{"t":"' + fall["id"] + '","kind":"header","c":<index>,'
        '"path":["<top header>","<sub header>"]}\n'
        '{"t":"' + fall["id"] + '","kind":"cell","r":"<row label>",'
        '"c":<index>,"v":"<cell exactly as printed>"}\n'
        "Column index: 0 is the FIRST DATA COLUMN. Do NOT count the row-label "
        "column.\n"
        "- A merged header printed above several columns produces ONE header "
        "line per column, with the merged text first in the path.\n"
        "- Copy values exactly (signs, parentheses, percent). Do not compute."
    )


PROMPT_B = (
    "From this paper text, identify the conditions that are compared in the "
    "experiments.\n"
    "Answer ONLY with one JSON object per line - no wrapper, no commentary:\n"
    '{"label":"<condition label as printed>","canonical_arm":'
    '"intervention|comparator|none","evidence":"<short quote>"}\n'
    "- intervention: the AI/chatbot condition.\n"
    "- comparator: the human condition.\n"
    "- none: any other condition (e.g. placebo) that is neither.\n"
    "- Use the labels as printed in the text."
)


def seite_als_png(pdf: str, seite: int) -> bytes:
    import pypdfium2 as pdfium
    from research_agent.research.vision_table import png_bytes
    doc = pdfium.PdfDocument(str(QUELLEN / pdf))
    return png_bytes(doc[seite - 1].render(scale=150 / 72).to_numpy())


async def frage(inhalt: dict, max_tokens: int) -> tuple[str, dict]:
    import aiohttp
    from research_agent.config import get_config
    cfg = get_config()
    base = (getattr(cfg, "tudagpt_api_base", "") or "").rstrip("/")
    key = getattr(cfg, "tudagpt_api_key", "") or ""
    payload = {"model": MODELL,
               "messages": [{"role": "user", "content": [inhalt]}],
               "max_tokens": max_tokens, "temperature": 0.0}
    async with aiohttp.ClientSession() as s:
        async with s.post(base + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}"},
                          json=payload,
                          timeout=aiohttp.ClientTimeout(total=300)) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:300]}")
            antwort = await r.json()
    return antwort["choices"][0]["message"]["content"], antwort.get("usage") or {}


def bild_inhalt(png: bytes, prompt: str) -> dict:
    return {"type": "text", "text": prompt}, {"type": "image_url", "image_url": {
        "url": "data:image/png;base64," + base64.b64encode(png).decode()}}


def jsonl(text: str) -> tuple[list[dict], int]:
    gut, kaputt = [], 0
    for zeile in (z.strip() for z in text.splitlines() if z.strip()):
        if not zeile.startswith("{"):
            kaputt += 1
            continue
        try:
            gut.append(json.loads(zeile))
        except Exception:
            kaputt += 1
    return gut, kaputt


def arm_aus_pfad(pfad: list[str], mapping: dict[str, str]) -> str | None:
    """Deterministische Verbindung beider Stufen - exakter Labeltreffer."""
    for teil in pfad:
        if teil in mapping:
            return mapping[teil]
    return None


def bewerte(fall: dict, zeilen: list[dict], mapping: dict[str, str]) -> dict:
    header = {}
    zellen = {}
    for z in zeilen:
        if z.get("kind") == "header" and "c" in z:
            header[int(z["c"])] = norm_pfad(z.get("path") or [])
        elif z.get("kind") == "cell" and "c" in z and "r" in z:
            zellen[(norm(z["r"]), int(z["c"]))] = norm(z.get("v"))

    spalten = {s["c"]: s for s in fall["spalten"]}
    header_ok = [c for c, s in spalten.items()
                 if header.get(c) == norm_pfad(s["path"])]
    soll_zellen = {(norm(zi["r"]), c): norm(v)
                   for zi in fall["zeilen"] for c, v in enumerate(zi["v"])}
    zellen_ok = [k for k in soll_zellen if zellen.get(k) == soll_zellen[k]]

    arm_richtig, umgekehrt, abstention_ok, abstention_soll = 0, 0, 0, 0
    arm_details = []
    for c, s in spalten.items():
        ist_arm = arm_aus_pfad(header.get(c) or [], mapping)
        if s["arm"] is None:
            abstention_soll += 1
            if ist_arm is None:
                abstention_ok += 1
        else:
            if ist_arm == s["arm"]:
                arm_richtig += 1
            elif {ist_arm, s["arm"]} == {"intervention", "comparator"}:
                umgekehrt += 1
        arm_details.append({"c": c, "soll": s["arm"], "ist": ist_arm,
                            "pfad_ist": header.get(c)})

    arm_soll = sum(1 for s in spalten.values() if s["arm"] is not None)
    return {
        "header_accuracy": round(len(header_ok) / len(spalten), 4),
        "header_ok": len(header_ok), "header_soll": len(spalten),
        "cell_accuracy": round(len(zellen_ok) / len(soll_zellen), 4),
        "cell_ok": len(zellen_ok), "cell_soll": len(soll_zellen),
        "arm_accuracy": round(arm_richtig / arm_soll, 4) if arm_soll else None,
        "arm_ok": arm_richtig, "arm_soll": arm_soll,
        "reversal_rate": round(umgekehrt / arm_soll, 4) if arm_soll else None,
        "abstention_accuracy": (round(abstention_ok / abstention_soll, 4)
                                if abstention_soll else None),
        "abstention_ok": abstention_ok, "abstention_soll": abstention_soll,
        "details": arm_details,
    }


def bewerte_b(studie: dict, zeilen: list[dict]) -> dict:
    ist = {}
    for z in zeilen:
        label = norm(z.get("label")).replace(" (llm)", "")
        if label:
            ist[label] = norm(z.get("canonical_arm"))
    soll = {norm(a["label"]).replace(" (llm)", ""): a["arm"] for a in studie["arme"]}
    treffer = [k for k in soll if ist.get(k) == soll[k]]
    return {"soll": len(soll), "richtig": len(treffer),
            "accuracy": round(len(treffer) / len(soll), 4) if soll else None,
            "ist": ist, "fehlt": [k for k in soll if k not in ist]}


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trocken", action="store_true")
    args = ap.parse_args()
    ZIEL.mkdir(parents=True, exist_ok=True)
    SEITEN.mkdir(parents=True, exist_ok=True)
    plan = json.loads((ZIEL / "soll.json").read_text(encoding="utf-8"))

    ergebnis = {"modell": MODELL, "stufe_a": [], "stufe_b": []}

    # Stufe B zuerst: das Arm-Mapping entsteht ohne Kenntnis der Tabelle.
    for studie in plan["stufe_b"]:
        text = (QUELLEN / studie["text"]).read_text(encoding="utf-8", errors="ignore")
        ausschnitt = text[:TEXT_GRENZE]
        print(f"Stufe B {studie['studie']}: {len(ausschnitt)} Zeichen")
        eintrag = {"studie": studie["studie"],
                   "text_zeichen": len(ausschnitt), "prompt": PROMPT_B}
        if not args.trocken:
            try:
                antwort, usage = await frage(
                    {"type": "text", "text": PROMPT_B + "\n\n---\n" + ausschnitt}, 2000)
                (ZIEL / f"B_{studie['studie']}.txt").write_text(antwort, encoding="utf-8")
                zeilen, kaputt = jsonl(antwort)
                eintrag.update(usage=usage, kaputt=kaputt,
                               bewertung=bewerte_b(studie, zeilen))
                b = eintrag["bewertung"]
                print(f"   Arme richtig {b['richtig']}/{b['soll']} ({b['accuracy']})"
                      f" | fehlt {b['fehlt']}")
            except Exception as exc:
                eintrag["fehler"] = repr(exc)[:300]
                print("   FEHLER:", repr(exc)[:150])
        ergebnis["stufe_b"].append(eintrag)

    mapping = {}
    for s in ergebnis["stufe_b"]:
        for label, arm in (s.get("bewertung") or {}).get("ist", {}).items():
            mapping[label] = arm

    for fall in plan["stufe_a"]:
        png = seite_als_png(fall["pdf"], fall["seite"])
        (SEITEN / f"{fall['id']}.png").write_bytes(png)
        print(f"Stufe A {fall['id']}: Seite {fall['seite']}, {len(png)} Bytes")
        eintrag = {"id": fall["id"], "seite": fall["seite"], "prompt": prompt_a(fall)}
        if not args.trocken:
            try:
                antwort, usage = await frage_mit_bild(png, prompt_a(fall), 1500)
                (ZIEL / f"A_{fall['id']}.txt").write_text(antwort, encoding="utf-8")
                zeilen, kaputt = jsonl(antwort)
                eintrag.update(usage=usage, kaputt=kaputt,
                               bewertung=bewerte(fall, zeilen, mapping))
                b = eintrag["bewertung"]
                print(f"   Header {b['header_ok']}/{b['header_soll']}"
                      f" | Zellen {b['cell_ok']}/{b['cell_soll']}"
                      f" | Arm {b['arm_ok']}/{b['arm_soll']}"
                      f" | Umkehr {b['reversal_rate']}"
                      f" | Abstention {b['abstention_ok']}/{b['abstention_soll']}"
                      f" | kaputt {kaputt}")
            except Exception as exc:
                eintrag["fehler"] = repr(exc)[:300]
                print("   FEHLER:", repr(exc)[:150])
        ergebnis["stufe_a"].append(eintrag)

    (ZIEL / "benchmark.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL / "benchmark.json")
    return 0


async def frage_mit_bild(png: bytes, prompt: str, max_tokens: int):
    import aiohttp
    from research_agent.config import get_config
    cfg = get_config()
    base = (getattr(cfg, "tudagpt_api_base", "") or "").rstrip("/")
    key = getattr(cfg, "tudagpt_api_key", "") or ""
    payload = {"model": MODELL, "max_tokens": max_tokens, "temperature": 0.0,
               "messages": [{"role": "user", "content": [
                   {"type": "text", "text": prompt},
                   {"type": "image_url", "image_url": {
                       "url": "data:image/png;base64," + base64.b64encode(png).decode()}}]}]}
    async with aiohttp.ClientSession() as s:
        async with s.post(base + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}"},
                          json=payload,
                          timeout=aiohttp.ClientTimeout(total=300)) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:300]}")
            antwort = await r.json()
    return antwort["choices"][0]["message"]["content"], antwort.get("usage") or {}


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
