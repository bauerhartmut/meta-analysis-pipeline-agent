#!/usr/bin/env python3
"""Phase 2B, Diagnose: wo verliert die Textauswahl die Fundstelle?

Rein deterministisch, KEIN Modellaufruf. Die Kette wird so nachgebaut, wie
der Pipeline-Lauf sie ausfuehrt:

    pdftotext -layout -> pdf_text.normalize -> split_sections(text)
    -> augment_document_text(text)  [Tabellenbloecke werden ANGEHAENGT]
    -> EffectExtractor._messages(body=augmentiert, sections=aus dem Original)
    -> select_text(...)   [alt]   /   select_text_for_effects(...)  [neu]

Die Nachbildung der alten Auswahlschleife wird gegen `select_text` geprueft;
nur wenn beide Ausgaben identisch sind, ist die Spur (welcher Absatz wurde
gewaehlt, welcher abgeschnitten) belastbar.

Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_textauswahl_diagnose.py
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.fulltext import (  # noqa: E402
    SECTION_PRIORITY, _terms, paragraphs, select_text, select_text_for_effects,
    split_sections,
)
from research_agent.research.table_extractor import (  # noqa: E402
    augment_document_text,
)

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
QUELLE = BASE / "primaerstudien" / "S001.txt"
ZIEL = BASE / "daten" / "textauswahl_diagnose.json"

BUDGET = 24000
TOPIC = ("persuasive power of large language models compared with human "
         "communicators: effect of AI-generated messages on compliance, "
         "attitude change and policy support")

# Die Werte, die im Gold-Datensatz aus S001 stammen.
NEEDLES = ("67.52", "59.91", "7.61", "695")


def nachbildung(body: str, terms, budget: int, sections) -> tuple[list[dict], list[dict]]:
    """Kopie der Auswahlschleife aus fulltext.select_text, mit Spur.

    Returns (gewaehlte Absaetze, alle bewerteten Absaetze).
    """
    wanted = _terms(terms)
    scored: list[dict] = []
    for section in sections:
        if section.get("is_references"):
            continue
        priority = SECTION_PRIORITY.get(str(section.get("key", "")), 0.5)
        for chunk in paragraphs(body, int(section.get("start", 0)),
                                int(section.get("end", len(body)))):
            lowered = chunk["text"].lower()
            hits = sum(lowered.count(term) for term in wanted)
            scored.append({**chunk, "score": priority + 2.0 * hits,
                           "section": section.get("key"), "priority": priority,
                           "hits": hits})

    chosen: list[dict] = []
    used = 0
    for chunk in sorted(scored, key=lambda c: (-c["score"], c["start"])):
        size = len(chunk["text"]) + 2
        if used + size > budget:
            room = budget - used
            if room < 500:
                continue
            head = chunk["text"][: room - 2]
            chosen.append({**chunk, "text": head, "truncated": True})
            used += len(head) + 2
            break
        chosen.append({**chunk, "truncated": False})
        used += size
        if used >= budget * 0.95:
            break
    chosen.sort(key=lambda c: c["start"])
    return chosen, scored


def fenster(text: str, start: int, stop: int) -> str:
    return text[max(0, start):max(0, stop)].replace("\r", "")


def main() -> int:
    if not QUELLE.exists():
        print("fehlt:", QUELLE, "(pdftotext-Abzug des PDF)")
        return 2

    text = pdf_normalize(QUELLE.read_text(encoding="utf-8", errors="replace"))
    sections = split_sections(text)
    aug, bloecke = augment_document_text(text)
    gewaehlt, bewertet = nachbildung(aug, TOPIC.split(), BUDGET, sections)
    auswahl = select_text(aug, TOPIC.split(), BUDGET, sections)
    nachbau_text = "\n\n".join(c["text"] for c in gewaehlt)

    # Beweis, dass die Spur die echte Funktion abbildet.
    identisch = (nachbau_text == auswahl)

    neu = select_text_for_effects(aug, TOPIC.split(), BUDGET, sections)

    # Absaetze und ihre Groesse - ein Absatz ist bei pdftotext oft eine Seite.
    alle_absaetze = []
    for section in sections:
        if section.get("is_references"):
            continue
        for chunk in paragraphs(text, int(section["start"]), int(section["end"])):
            alle_absaetze.append({**chunk, "section": section.get("key")})
    groessen = [len(c["text"]) for c in alle_absaetze] or [0]

    # Der Absatz, der die Fundstelle traegt, und sein Schicksal.
    ziel_absatz = None
    erste = next((m.start() for m in re.finditer(r"67\.52", text)), None)
    if erste is not None:
        for chunk in alle_absaetze:
            if chunk["start"] <= erste < chunk["end"]:
                ziel_absatz = {
                    "start": chunk["start"], "end": chunk["end"],
                    "laenge": len(chunk["text"]), "section": chunk["section"],
                }
                break

    gewaehlt_starts = {c["start"] for c in gewaehlt}
    ziel_score = next((c for c in bewertet
                       if erste is not None and c["start"] <= erste < c["end"]),
                      None)
    top_kandidaten = [{
        "start": c["start"], "laenge": len(c["text"]), "score": round(c["score"], 2),
        "hits": c["hits"], "section": c.get("section"),
        "gewaehlt": c["start"] in gewaehlt_starts,
    } for c in sorted(bewertet, key=lambda c: (-c["score"], c["start"]))[:8]]

    funde = []
    for needle in NEEDLES:
        stellen = [m.start() for m in re.finditer(re.escape(needle), text)]
        funde.append({
            "wert": needle,
            "vorkommen_im_volltext": len(stellen),
            "erste_stelle": stellen[0] if stellen else None,
            "im_prompt_alt": needle in auswahl,
            "im_prompt_neu": needle in neu,
        })

    gewaehlt_spans = [{
        "start": c["start"], "laenge": len(c["text"]), "score": round(c["score"], 2),
        "section": c.get("section"), "hits": c.get("hits"),
        "truncated": c.get("truncated", False),
    } for c in gewaehlt]
    gewaehlt_gesamt = sum(c["laenge"] for c in gewaehlt_spans)

    # Der angehaengte Tabellenteil: ausserhalb jeder Section?
    section_ende = max((int(s["end"]) for s in sections), default=0)
    tabellen_start = len(text)
    tabellen_laenge = len(aug) - len(text)

    bericht = {
        "quelle": str(QUELLE.relative_to(ROOT)),
        "zeichen_volltext": len(text),
        "zeichen_augmentiert": len(aug),
        "budget": BUDGET,
        "abschnitte": [{
            "key": s.get("key"), "start": int(s["start"]), "end": int(s["end"]),
            "laenge": int(s["end"]) - int(s["start"]),
            "prioritaet": SECTION_PRIORITY.get(str(s.get("key")), 0.5),
            "referenzen": bool(s.get("is_references")),
        } for s in sections],
        "abschnitte_ende": section_ende,
        "tabellen": {
            "bloecke": len(bloecke),
            "angehaengte_zeichen": tabellen_laenge,
            "liegt_ausserhalb_der_abschnitte": tabellen_start >= section_ende,
            "alt_im_prompt": any(f"[[{b.table_label}|" in auswahl for b in bloecke),
            "neu_im_prompt": [b.table_label for b in bloecke
                              if b.table_label in neu],
            "bloecke_detail": [{
                "label": b.table_label, "start": b.start, "end": b.end,
                "zeilen": b.n_lines, "effektzellen": len(b.effect_cells),
            } for b in bloecke],
        },
        "absaetze": {
            "anzahl": len(alle_absaetze),
            "median_zeichen": int(statistics.median(groessen)),
            "max_zeichen": max(groessen),
            "ueber_budget": sum(1 for g in groessen if g > BUDGET),
            "groesste": sorted(
                ({"start": c["start"], "laenge": len(c["text"]),
                  "section": c["section"]} for c in alle_absaetze),
                key=lambda c: -c["laenge"])[:5],
        },
        "fundstellen": funde,
        "ziel_absatz": ziel_absatz,
        "alt": {
            "nachbau_identisch_mit_select_text": identisch,
            "absaetze_gewaehlt": len(gewaehlt_spans),
            "zeichen_gewaehlt": gewaehlt_gesamt,
            "budget_ausgeschoepft": round(gewaehlt_gesamt / BUDGET, 4),
            "abgeschnitten": [c for c in gewaehlt_spans if c["truncated"]],
            "ziel_absatz_score": (None if ziel_score is None
                                  else round(ziel_score["score"], 2)),
            "ziel_absatz_hits": (None if ziel_score is None else ziel_score["hits"]),
            "ziel_absatz_gewaehlt": (False if ziel_score is None
                                     else ziel_score["start"] in gewaehlt_starts),
            "top_kandidaten": top_kandidaten,
            "spans": gewaehlt_spans,
        },
        "neu": {
            "zeichen": len(neu),
            "budget_ausgeschoepft": round(len(neu) / BUDGET, 4),
            "fundstellen": [f["wert"] for f in funde if f["im_prompt_neu"]],
        },
        "fenster_um_fundstelle": fenster(text, (erste or 0) - 400, (erste or 0) + 700),
    }

    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Volltext: %d Zeichen | augmentiert: %d (+%d Tabellen)"
          % (len(text), len(aug), tabellen_laenge))
    print("Abschnitte: %d | Ende des letzten Abschnitts: %d"
          % (len(sections), section_ende))
    print("Absaetze: %d | Median %d | max %d | > Budget: %d"
          % (len(alle_absaetze), int(statistics.median(groessen)), max(groessen),
             sum(1 for g in groessen if g > BUDGET)))
    print("ALT: %d Absaetze, %d Zeichen (%.1f %% des Budgets), Nachbau == select_text: %s"
          % (len(gewaehlt_spans), gewaehlt_gesamt,
             100.0 * gewaehlt_gesamt / BUDGET, identisch))
    print("Abgeschnitten: %d" % len(bericht["alt"]["abgeschnitten"]))
    print("NEU: %d Zeichen (%.1f %% des Budgets)"
          % (len(neu), 100.0 * len(neu) / BUDGET))
    for f in funde:
        print("  %-6s Volltext %2d x (erste Stelle %s) | alt: %s | neu: %s"
              % (f["wert"], f["vorkommen_im_volltext"], f["erste_stelle"],
                 f["im_prompt_alt"], f["im_prompt_neu"]))
    print("Tabellenbloecke: %d, %d Zeichen, ausserhalb der Abschnitte: %s"
          % (len(bloecke), tabellen_laenge, tabellen_start >= section_ende))
    print("  im Prompt alt: %s | neu: %s"
          % (bericht["tabellen"]["alt_im_prompt"],
             ", ".join(bericht["tabellen"]["neu_im_prompt"]) or "keiner"))
    if ziel_absatz:
        print("Zielabsatz: %d..%d (%d Zeichen, Abschnitt %s)"
              % (ziel_absatz["start"], ziel_absatz["end"], ziel_absatz["laenge"],
                 ziel_absatz["section"]))
    print("\ngeschrieben:", ZIEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
