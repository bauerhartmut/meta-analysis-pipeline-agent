#!/usr/bin/env python3
"""Phase 19: Prueft Seiteninhalt und Prompt-Reinheit vor dem ersten Aufruf."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from phase19_vision import EFFEKTE, prompt_a, prompt_b, seite_als_png  # noqa: E402

ZIEL = ROOT / "data" / "meta_nachbau" / "phase19_vision_struktur"
QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"

CAPTION = {"S001/R001": "Compliance by Persuasion Direction",
           "S002/R001": "Pooling Across Issues",
           "S002/R002": "Pooling Across Issues",
           "S004/R001": "message source and label",
           "S004/R002": "message source and label"}


def zahl_token(t: str, text: str) -> bool:
    return re.search(rf"(?<![\d.]){re.escape(t)}(?![\d])", text) is not None


def gold_zahlen() -> set[str]:
    spalten = ["M_treatment", "SD_treatment", "M_control", "SD_control",
               "n_treatment", "n_control", "t_value", "df", "SE_control",
               "F_value", "odds_ratio", "CI_lower_or", "CI_upper_or",
               "M_diff", "SE_diff", "hedges_g", "cohens_d"]
    z = set()
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        for zeile in csv.DictReader(f, delimiter=";"):
            for s in spalten:
                w = (zeile.get(s) or "").strip().replace(",", ".")
                if w:
                    z.add(w)
    return z


def main() -> int:
    import pypdfium2 as pdfium
    zahlen = gold_zahlen()
    befunde = []
    for e in EFFEKTE:
        doc = pdfium.PdfDocument(str(QUELLEN / e["pdf"]))
        text = doc[e["seite"] - 1].get_textpage().get_text_range()
        caption_ok = CAPTION[e["id"]].lower() in text.lower()
        pa = prompt_a(e["id"])
        # Stufe B mit einer Platzhalter-Struktur: das Gold darf nie im Prompt stehen
        pb = prompt_b(e["id"], "mean_sd", "<caption>", "<row>")
        leaks_a = sorted(z for z in zahlen if zahl_token(z, pa))
        leaks_b = sorted(z for z in zahlen if zahl_token(z, pb))
        verboten = [w for w in ("calculation_method", "hedges_g", "gold") if w in (pa + pb).lower()]
        befunde.append({"id": e["id"], "seite": e["seite"], "caption_im_text": caption_ok,
                        "goldzahlen_a": leaks_a, "goldzahlen_b": leaks_b,
                        "verbotene": verboten,
                        "ok": caption_ok and not leaks_a and not leaks_b and not verboten})
        print(f"{'OK  ' if befunde[-1]['ok'] else 'FEHL'} {e['id']} S.{e['seite']}: "
              f"caption={caption_ok} gold_a={leaks_a} gold_b={leaks_b} verboten={verboten}")

    # Strukturtoken: Stufe A muss alle vier nennen, Stufe B nur die gewaehlte
    import phase19_vision as p
    a_txt = p.prompt_a("X")
    struktur_a = sorted(s for s in ("mean_sd", "md_se", "or", "f")
                        if re.search(rf"\b{re.escape(s)}\b", a_txt))
    b_txt = p.prompt_b("X", "or", "<caption>", "<row>")
    struktur_b = sorted(s for s in ("mean_sd", "md_se", "or", "f")
                        if re.search(rf"\b{re.escape(s)}\b", b_txt))
    print("\nStufe A nennt Strukturen:", struktur_a)
    print("Stufe B nennt Strukturen:", struktur_b)

    ergebnis = {"befunde": befunde,
                "stufe_a_strukturen": struktur_a,
                "stufe_b_strukturen": struktur_b,
                "ok": all(b["ok"] for b in befunde) and len(struktur_a) == 4}
    (ZIEL / "pruefung.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    print("\nGesamt:", "OK" if ergebnis["ok"] else "NICHT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
