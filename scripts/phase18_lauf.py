#!/usr/bin/env python3
"""Phase 18: kontrollierter Vergleich altes gegen neues Schema.

Design: data/meta_nachbau/phase18_schemavergleich/praeregistrierung.md,
committet vor dem ersten Aufruf.

Beide Konfigurationen bekommen denselben Textausschnitt, dasselbe Modell,
dieselbe Temperatur und dasselbe Tokenlimit. Einziger Unterschied: der Prompt.

Aufruf:
    python scripts/phase18_lauf.py --trocken     # Payloads schreiben, kein Aufruf
    python scripts/phase18_lauf.py --pilot       # 1 Effekt, beide Konfigurationen
    python scripts/phase18_lauf.py --voll        # alle lauffaehigen Effekte
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase18_schemavergleich"
MODELL = "hessian.ai/qwen3-vl-30b-a3b-instruct-awq"
VOR, NACH = 40, 25          # Fenster laut Praeregistrierung
MAX_TOKENS = 1200
TEMPERATUR = 0.0

# Explizite Anker (Praeregistrierung, Abschnitt Textbasis). Gesetzt vor dem
# ersten Aufruf, unabhaengig von Ergebnissen. Begruendung: Tabellenzeile, nicht Wert.
ANKER = {
    "S001/R001": ("S001.txt", 251, "Table 1"),
    "S002/R001": ("S002.txt", 356, "Tabelle A.11"),
    "S002/R002": ("S002.txt", 357, "Tabelle A.11"),
    "S004/R001": ("S004.txt", 337, "Table 2"),
    "S004/R002": ("S004.txt", 337, "Table 2"),
}

FELDER = {
    "mean_sd": ["M_treatment", "SD_treatment", "M_control", "SD_control",
                "n_treatment", "n_control"],
    "md_se": ["M_diff", "SE_diff"],
    "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
    "f": ["F_value", "df"],
}


import re


def anker_aus_caption(datei: Path, caption: str) -> int | None:
    """Erste Zeile, die mit der genannten Tabellen-Caption beginnt."""
    m = re.search(r"Tab(?:le)?\.?\s*(\d+)", caption or "")
    if not m:
        return None
    muster = re.compile(rf"^\s*Table\s*{m.group(1)}\b", re.IGNORECASE)
    for i, z in enumerate(datei.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if muster.match(z):
            return i
    return None


def effekte() -> list[dict]:
    """Textbasis-Regel (Praeregistrierung, Abschnitt Textbasis):
    1. Anker aus `source_location` (S00x.txt:Zeile), wenn vorhanden.
    2. Sonst erste Zeile, die mit der in `source_quote` genannten Tabellen-
       Caption beginnt.
    3. Sonst kein Anker -> UNSCORABLE, nicht FN.
    """
    schema = json.loads((REF / "referenz_schema_v1.json").read_text(encoding="utf-8"))
    out = []
    for e in schema["effekte"]:
        datei = zeile = caption = None
        for w in e.get("werte", []):
            sl = w.get("source_location") or ""
            if ".txt:" in sl:
                datei, zl = sl.split(":")[0], sl.split(":")[1]
                zeile = int(zl)
                break
            if datei is None and sl.lower().endswith(".txt"):
                datei = sl
        if datei is None:
            datei = f"{e['id'].split('/')[0]}.txt"
        pfad = QUELLEN / datei
        if zeile is None and pfad.exists():
            for w in e.get("werte", []):
                q = w.get("source_quote") or ""
                if re.search(r"Tab(?:le)?\.?\s*\d+", q):
                    caption = q
                    zeile = anker_aus_caption(pfad, q)
                    if zeile:
                        break
        if e["id"] in ANKER:
            datei, zeile, caption = ANKER[e["id"]]
            pfad = QUELLEN / datei
        out.append({"id": e["id"], "struktur_gold": e["calculation_method"],
                    "quelle": datei, "zeile": zeile, "caption": caption,
                    "lauffaehig": bool(pfad.exists() and zeile)})
    return out


def lies(pfad: Path) -> str:
    """Quellen sind teils cp1252, teils UTF-8. Kein errors='replace':
    Ersatzzeichen wuerden still Text zerstoeren (S004: zwei U+FFFD)."""
    roh = pfad.read_bytes()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return roh.decode(enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"nicht dekodierbar: {pfad}")


def fenster(quelle: str, zeile: int) -> str:
    zeilen = lies(QUELLEN / quelle).splitlines()
    a = max(0, zeile - 1 - VOR)
    b = min(len(zeilen), zeile - 1 + NACH)
    return "\n".join(zeilen[a:b])


def prompt_alt(text: str, ident: str) -> str:
    return (
        "Extract the effect data of the main result for this study from the text below.\n"
        "Answer ONLY with one JSON object per line - no list, no wrapper, no commentary.\n"
        f'{{"id":"{ident}","feld":"<field name>","wert":"<value exactly as printed>"}}\n'
        "Use field names such as M_treatment, SD_treatment, M_control, SD_control, "
        "n_treatment, n_control, M_diff, SE_diff, odds_ratio, CI_lower_or, CI_upper_or, "
        "F_value, df - whichever are present.\n"
        "Copy signs, decimals, percent signs and parentheses exactly as printed.\n"
        "Do not compute, do not convert, do not invent values.\n\n"
        "TEXT:\n" + text
    )


def prompt_neu(text: str, ident: str) -> str:
    return (
        "Extract the effect data of the main result for this study from the text below.\n"
        "FIRST decide the effect structure yourself from the text. Allowed values: "
        "mean_sd, md_se, or, f.\n"
        "Answer ONLY with one JSON object per line - no list, no wrapper, no commentary.\n"
        f'First line: {{"id":"{ident}","struktur":"<mean_sd|md_se|or|f>"}}\n'
        'Then one line per required field of that structure:\n'
        f'{{"id":"{ident}","feld":"<field name>","wert":"<value>","einheit":"<unit>",'
        '"status":"<present|missing|not_applicable|unresolved|unverified>",'
        '"zitat":"<short quote from the text>"}}\n'
        "Required fields: mean_sd -> M_treatment, SD_treatment, M_control, SD_control, "
        "n_treatment, n_control; md_se -> M_diff, SE_diff; "
        "or -> odds_ratio, CI_lower_or, CI_upper_or; f -> F_value, df.\n"
        "Status meanings: present = printed and certain; missing = required but not "
        "found; not_applicable = this field does not belong to this structure; "
        "unresolved = printed but ambiguous; unverified = found but the source is not "
        "sufficient. Use not_applicable only for fields outside the structure.\n"
        "Give a unit for every numeric value. Never infer a unit from the size of a "
        "number. Do not compute, do not convert, do not invent values.\n\n"
        "TEXT:\n" + text
    )


async def frage(prompt: str) -> tuple[str, dict]:
    import aiohttp
    from research_agent.config import get_config

    cfg = get_config()
    base = (getattr(cfg, "tudagpt_api_base", "") or "").rstrip("/")
    key = getattr(cfg, "tudagpt_api_key", "") or ""
    payload = {"model": MODELL, "temperature": TEMPERATUR, "max_tokens": MAX_TOKENS,
               "messages": [{"role": "user", "content": prompt}]}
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
    roh = [z.strip() for z in text.splitlines() if z.strip()]
    for z in roh:
        if not z.startswith("{"):
            kaputt.append(z[:80])
            continue
        try:
            o = json.loads(z)
            gut.append(o)
        except Exception:
            kaputt.append(z[:80])
    return gut, {"zeilen": len(roh), "gueltig": len(gut), "invalid": len(kaputt),
                 "beispiele": kaputt[:3]}


async def lauf(effekt: dict, konfig: str) -> dict:
    text = fenster(effekt["quelle"], effekt["zeile"])
    p = prompt_alt(text, effekt["id"]) if konfig == "alt" else prompt_neu(text, effekt["id"])
    antwort, usage = await frage(p)
    gut, stat = zeilen(antwort)
    return {"id": effekt["id"], "konfiguration": konfig, "antwort": antwort,
            "zeilen": gut, "parse": stat, "usage": usage,
            "prompt_sha256": hashlib.sha256(p.encode()).hexdigest()}


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--trocken", action="store_true")
    g.add_argument("--pilot", action="store_true")
    g.add_argument("--voll", action="store_true")
    ap.add_argument("--nur", default=None, help="nur diese Studie, z.B. S004")
    a = ap.parse_args()

    ZIEL.mkdir(parents=True, exist_ok=True)
    alle = effekte()
    bereit = [e for e in alle if e["lauffaehig"]]
    print(f"Effekte: {len(alle)}, lauffaehig: {len(bereit)}")
    for e in alle:
        print(f"  {e['id']:<12} {e['struktur_gold']:<8} {e['quelle'] or '-':<10} "
              f"Zeile {e['zeile']} {'OK' if e['lauffaehig'] else 'OHNE DOKUMENT'}")

    if a.trocken:
        for e in bereit:
            text = fenster(e["quelle"], e["zeile"])
            for konfig, fn in (("alt", prompt_alt), ("neu", prompt_neu)):
                p = fn(text, e["id"])
                (ZIEL / f"payload_{konfig}_{e['id'].replace('/', '_')}.txt").write_text(
                    p, encoding="utf-8")
        print(f"\nPayloads geschrieben: {len(bereit) * 2} Dateien in {ZIEL}")
        return 0

    ziel_effekte = bereit[:1] if a.pilot else bereit
    if a.nur:
        ziel_effekte = [e for e in bereit if e["id"].startswith(a.nur)]
    async def sammeln():
        ergebnis = []
        for e in ziel_effekte:
            for konfig in ("alt", "neu"):
                r = await lauf(e, konfig)
                ergebnis.append(r)
                print(f"  {e['id']} {konfig}: {r['parse']['gueltig']} Zeilen gueltig, "
                      f"{r['parse']['invalid']} invalid, tokens {r['usage'].get('total_tokens')}")
        return ergebnis

    ergebnis = asyncio.run(sammeln())
    name = "pilot.json" if a.pilot else (f"lauf_{a.nur}.json" if a.nur else "lauf.json")
    (ZIEL / name).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                             encoding="utf-8")
    print("geschrieben:", ZIEL / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
