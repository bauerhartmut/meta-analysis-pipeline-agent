#!/usr/bin/env python3
"""Phase 19: Struktur vor Werten, Vision, zwei Stufen.

Praeregistrierung: data/meta_nachbau/phase19_vision_struktur/praeregistrierung.md
Kein Gold im Prompt. Stufe B bekommt nur die eigene Antwort aus Stufe A.

Aufruf:
    python scripts/phase19_vision.py --trocken
    python scripts/phase19_vision.py --pilot
    python scripts/phase19_vision.py --voll
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase19_vision_struktur"
MODELL = "hessian.ai/qwen3-vl-30b-a3b-instruct-awq"
MAX_TOKENS = 900
TEMPERATUR = 0.0

# Seiten aus soll_zellen.json (Phase 9, vor dem Lauf festgelegt)
EFFEKTE = [
    {"id": "S001/R001", "pdf": "S001.pdf", "seite": 7, "tabelle": "Table 1"},
    {"id": "S002/R001", "pdf": "S002.pdf", "seite": 28, "tabelle": "A.11"},
    {"id": "S002/R002", "pdf": "S002.pdf", "seite": 28, "tabelle": "A.11"},
    {"id": "S004/R001", "pdf": "S004.pdf", "seite": 7, "tabelle": "Table 2"},
    {"id": "S004/R002", "pdf": "S004.pdf", "seite": 7, "tabelle": "Table 2"},
]

FELDER = {
    "mean_sd": ["M_treatment", "SD_treatment", "M_control", "SD_control",
                "n_treatment", "n_control"],
    "md_se": ["M_diff", "SE_diff"],
    "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
    "f": ["F_value", "df"],
}


def prompt_a(ident: str) -> str:
    return (
        "You see one page of an academic paper. Identify the table that reports "
        "the PRIMARY effect of this study (the main experimental comparison), not "
        "an additional or secondary analysis.\n"
        "Decide the effect structure from what the table actually reports:\n"
        "- mean_sd: group means and standard deviations per arm\n"
        "- md_se: a mean difference together with its standard error\n"
        "- or: an odds ratio with confidence interval\n"
        "- f: an F statistic with degrees of freedom as the primary result\n"
        "Rules: a reported F statistic from an additional ANOVA does NOT make the "
        "structure `f`. A reported difference does NOT make it `md_se` when the "
        "table's primary presentation is group means and standard deviations.\n"
        "Answer ONLY with one JSON object per line, no wrapper, no commentary:\n"
        f'{{"id":"{ident}","tabelle":"<caption exactly as printed>",'
        '"zeile":"<row label exactly as printed>","struktur":"<mean_sd|md_se|or|f>",'
        '"beleg":"<the column headers that show this>",'
        '"begruendung":"<one sentence>"}}\n'
        "Do not guess. If the table cannot be identified, use "
        '"struktur":"unbestimmt".'
    )


def prompt_b(ident: str, struktur: str, tabelle: str, zeile: str) -> str:
    felder = ", ".join(FELDER.get(struktur, []))
    return (
        "You see one page of an academic paper. Read the printed values from the "
        f'table "{tabelle}", row "{zeile}".\n'
        f"The effect structure is `{struktur}`; required fields: {felder}.\n"
        "Answer ONLY with one JSON object per line, no wrapper, no commentary:\n"
        f'{{"id":"{ident}","feld":"<field>","wert":"<value exactly as printed>",'
        '"einheit":"<unit as printed>","tabelle":"<caption>","zeile":"<row>",'
        '"spalte":"<column header>",'
        '"herkunft":"<berichtet|abgeleitet|nicht_verfuegbar>"}}\n'
        "Rules: `berichtet` only if the number is printed in that cell. If you "
        "compute anything (for example a standard error from a mean difference and "
        "a t value), you MUST set `herkunft` to `abgeleitet`. If a value is not "
        "printed, set `herkunft` to `nicht_verfuegbar` and give no number. Copy "
        "signs, decimals and percent exactly as printed. Never infer a unit from "
        "the size of a number."
    )


def seite_als_png(pdf: str, seite: int) -> bytes:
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
    payload = {"model": MODELL, "temperature": TEMPERATUR, "max_tokens": MAX_TOKENS,
               "messages": [{"role": "user", "content": [
                   {"type": "text", "text": prompt},
                   {"type": "image_url", "image_url": {
                       "url": "data:image/png;base64," + base64.b64encode(png).decode()}},
               ]}]}
    async with aiohttp.ClientSession() as s:
        async with s.post(base + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}"}, json=payload,
                          timeout=aiohttp.ClientTimeout(total=300)) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:200]}")
            ant = await r.json()
    return ant["choices"][0]["message"]["content"], (ant.get("usage") or {})


def zeilen(text: str) -> tuple[list[dict], dict]:
    gut, kaputt = [], []
    for z in (x.strip() for x in text.splitlines() if x.strip()):
        if not z.startswith("{"):
            kaputt.append(z[:80])
            continue
        try:
            gut.append(json.loads(z))
        except Exception:
            kaputt.append(z[:80])
    return gut, {"zeilen": len(gut) + len(kaputt), "gueltig": len(gut),
                 "invalid": len(kaputt), "beispiele": kaputt[:2]}


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--trocken", action="store_true")
    g.add_argument("--pilot", action="store_true")
    g.add_argument("--voll", action="store_true")
    a = ap.parse_args()
    ZIEL.mkdir(parents=True, exist_ok=True)

    if a.trocken:
        for e in EFFEKTE:
            for stufe, p in (("A", prompt_a(e["id"])), ("B", None)):
                if stufe == "B":
                    continue
                (ZIEL / f"payload_{stufe}_{e['id'].replace('/', '_')}.txt").write_text(
                    p, encoding="utf-8")
            png = seite_als_png(e["pdf"], e["seite"])
            h = hashlib.sha256(png).hexdigest()
            (ZIEL / f"seite_{e['id'].replace('/', '_')}.json").write_text(
                json.dumps({"id": e["id"], "pdf": e["pdf"], "seite": e["seite"],
                            "png_sha256": h, "png_bytes": len(png)}, indent=2),
                encoding="utf-8")
            print(f"{e['id']}: Seite {e['seite']} -> {len(png)} Bytes, sha {h[:16]}…")
        print("Payloads (Stufe A) und Seitenhashes geschrieben.")
        return 0

    ziel = EFFEKTE[:1] if a.pilot else EFFEKTE

    async def laufen():
        out = []
        for e in ziel:
            png = seite_als_png(e["pdf"], e["seite"])
            pa = prompt_a(e["id"])
            ant_a, u_a = await frage(png, pa)
            za, sa = zeilen(ant_a)
            kopf = za[0] if za else {}
            struktur = (kopf.get("struktur") or "unbestimmt").strip()
            tabelle = (kopf.get("tabelle") or "").strip()
            zeile = (kopf.get("zeile") or "").strip()
            print(f"  {e['id']} A: struktur={struktur} tabelle={tabelle!r} "
                  f"({sa['gueltig']} Zeilen)")

            pb = prompt_b(e["id"], struktur, tabelle, zeile)
            ant_b, u_b = await frage(png, pb)
            zb, sb = zeilen(ant_b)
            print(f"  {e['id']} B: {sb['gueltig']} Zeilen, "
                  f"{sum(1 for z in zb if z.get('herkunft') == 'abgeleitet')} abgeleitet")
            out.append({"id": e["id"], "seite": e["seite"], "pdf": e["pdf"],
                        "stufe_a": {"antwort": ant_a, "zeilen": za, "parse": sa,
                                    "prompt_sha256": hashlib.sha256(pa.encode()).hexdigest(),
                                    "usage": u_a},
                        "stufe_b": {"antwort": ant_b, "zeilen": zb, "parse": sb,
                                    "prompt_sha256": hashlib.sha256(pb.encode()).hexdigest(),
                                    "usage": u_b,
                                    "struktur_aus_a": struktur}})
        return out

    ergebnis = asyncio.run(laufen())
    name = "pilot.json" if a.pilot else "lauf.json"
    (ZIEL / name).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                             encoding="utf-8")
    print("geschrieben:", ZIEL / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
