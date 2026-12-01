#!/usr/bin/env python3
"""Phase 23: Aufrufplan fuer den praeregistrierten Vergleich.

Baut die Prompts beider Bedingungen, prueft den Blindcheck und die
Seitenrenderung - ohne Netzwerk. Der Lauf selbst braucht eine ausdrueckliche
Freigabe und ist hier nicht implementiert.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase22_kern import BASIS, lade_schema, lade_v4, vertrag_bauen  # noqa: E402
import phase19_vision as p19  # noqa: E402

ZIEL = BASIS / "phase23_vergleich"
QUELLEN = BASIS / "arxiv_2512.01431" / "primaerstudien"
EFFEKTE = [("S001/R001", "S001.pdf", 7), ("S004/R001", "S004.pdf", 7)]
MODELL, TEMPERATUR, MAX_TOKENS = p19.MODELL, p19.TEMPERATUR, p19.MAX_TOKENS

GOLD_SPALTEN = ["M_treatment", "SD_treatment", "n_treatment", "M_control",
                "SD_control", "n_control", "M_diff", "SE_diff", "odds_ratio",
                "CI_lower_or", "CI_upper_or", "F_value", "df"]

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


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def gold_tokens(ident: str, gold: dict) -> set[str]:
    out = set()
    for spalte in GOLD_SPALTEN:
        for t in re.findall(r"-?\d+[.,]\d+", str(gold[ident].get(spalte) or "")):
            t = t.replace(",", ".")
            if len(t.replace(".", "").replace("-", "")) >= 3:
                out.add(t)
    return out


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v4, schema = lade_v4(), lade_schema()
    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        gold = {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}

    aufrufe, probleme = [], []
    for ident, pdf, seite in EFFEKTE:
        v = vertrag_bauen(ident, v4["effekte"][ident], schema[ident])
        if not v["vollstaendig"]:
            probleme.append(f"{ident}: Vertrag unvollstaendig")
            continue

        # Seitenrenderung pruefen (kein Netz, nur pypdfium2).
        try:
            png = p19.seite_als_png(pdf, seite)
            png_info = {"bytes": len(png), "seite": seite, "pdf": pdf}
        except Exception as e:  # noqa: BLE001
            probleme.append(f"{ident}: Render fehlgeschlagen ({e})")
            png_info = None

        pb = PROMPT_B.format(ident=ident, zielgroesse=v["zielgroesse"],
                             zeitpunkt=v["zeitpunkt"], treatment=v["treatment"],
                             control=v["control"],
                             benoetigt=", ".join(v["benoetigt"]),
                             methode=v["methode"])
        treffer = sorted(t for t in gold_tokens(ident, gold) if t in pb)
        if treffer:
            probleme.append(f"{ident}: Goldwerte im Prompt {treffer}")

        aufrufe.append({
            "id": f"{ident}#A1", "effekt": ident, "bedingung": "A", "schritt": 1,
            "prompt": p19.prompt_a(ident), "prompt_sha256": sha(p19.prompt_a(ident)),
            "png": png_info})
        aufrufe.append({
            "id": f"{ident}#A2", "effekt": ident, "bedingung": "A", "schritt": 2,
            "prompt": "p19.prompt_b(ident, <struktur aus A1>, <tabelle aus A1>, "
                      "<zeile aus A1>)", "prompt_sha256": None, "png": png_info})
        aufrufe.append({
            "id": f"{ident}#B1", "effekt": ident, "bedingung": "B", "schritt": 1,
            "prompt": pb, "prompt_sha256": sha(pb), "png": png_info,
            "blindcheck": {"geprueft": len(gold_tokens(ident, gold)), "treffer": treffer}})
        aufrufe.append({
            "id": f"{ident}#B2", "effekt": ident, "bedingung": "B", "schritt": 2,
            "prompt": "p19.prompt_b(ident, <methode aus Vertrag>, "
                      "<tabelle aus Vertrag>, <zeile aus Vertrag>)",
            "prompt_sha256": None, "png": png_info})

    plan = {
        "phase": 23,
        "status": "geplant, nicht gestartet",
        "freigabe_erforderlich": True,
        "modell": MODELL, "temperatur": TEMPERATUR, "max_tokens": MAX_TOKENS,
        "stichprobe": [e[0] for e in EFFEKTE],
        "aufrufe_gesamt": len(aufrufe),
        "obergrenze": 10,
        "bedingungen": {
            "A": "Phase-19-Prompts (Struktur aus der Tabelle, Werte zur eigenen Struktur)",
            "B": "Vertragsprompt (Kandidaten) + Werteprompt zur Vertragsstruktur",
        },
        "nachgelagert": "phase22_kern (Resolver, Auswahl, Validator) - identisch fuer A und B",
        "probleme": probleme,
        "aufrufe": aufrufe,
    }
    (ZIEL / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2),
                                    encoding="utf-8")

    print(f"Stichprobe: {', '.join(plan['stichprobe'])}")
    print(f"Aufrufe: {len(aufrufe)} (Obergrenze {plan['obergrenze']})")
    for a in aufrufe:
        png = a["png"]["bytes"] if a["png"] else "kein Render"
        print(f"  {a['id']:<16} {a['bedingung']} Schritt {a['schritt']}  "
              f"prompt={str(a['prompt_sha256'])[:8]:<8} png={png}")
    print("Probleme:", probleme or "keine")
    return 1 if probleme else 0


if __name__ == "__main__":
    raise SystemExit(main())
