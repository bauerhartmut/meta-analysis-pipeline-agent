"""Plausibilitaetspruefung aller Zeilen und Vorschlaege eines Review-Laufs.

Read-only: liest `berichte/review.json` und den Volltext-Cache aus
`lauf.db` und schreibt die Befunde nach
`berichte/plausibilitaet_<datum>.json` und `.md`. Am Review-Zustand wird
nichts geaendert.

    python scripts/pruefe_review_korpus.py data/meta_nachbau/ui_demo_20261210
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

from research_agent.meta import review_ui  # noqa: E402
from research_agent.meta.review_pruefung import hat_fehler, pruefe_zeile  # noqa: E402


def _eintrag(art, quelle, text_id, start, quote, werte, entscheidung, db, pico):
    _tid, text = review_ui._volltext(db, [text_id, quelle])
    span_ok = bool(text) and start is not None and int(start) >= 0 and \
        text[int(start):int(start) + len(quote or "")] == quote
    pruefung = pruefe_zeile(text, start, werte, pico, quote) if text else {
        "befunde": [{"stufe": "fehler", "code": "kein_volltext",
                     "text": "Volltext nicht lesbar"}]}
    return {"art": art, "quelle": quelle, "text_id": text_id,
            "entscheidung": entscheidung, "werte": werte,
            "span_ok": span_ok, "quote": quote,
            "kopf": pruefung.get("kopf", ""), "arme": pruefung.get("arme", []),
            "zuordnung": pruefung.get("zuordnung", ""),
            "korrektur": pruefung.get("korrektur"),
            "befunde": pruefung.get("befunde", []),
            "fehler": hat_fehler(pruefung)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verzeichnis")
    args = parser.parse_args(argv)
    basis = Path(args.verzeichnis)
    zustand = json.loads((basis / "berichte" / "review.json").read_text("utf-8"))
    db = str(basis / "lauf.db")
    pico = zustand.get("pico") or {}
    eintraege = []
    for z in zustand.get("zeilen") or []:
        werte = {"e1": z.get("events"), "n1": z.get("n_treatment"),
                 "e2": z.get("events_control"), "n2": z.get("n_control")}
        eintraege.append(_eintrag("zeile", z.get("pmcid") or z.get("source_id"),
                                  z.get("text_id"), z.get("quote_start"),
                                  z.get("quote") or "", werte,
                                  z.get("entscheidung") or "", db, pico))
    for a in zustand.get("abstinenz") or []:
        v = a.get("vorschlag")
        if not v:
            continue
        werte = {k: v.get(k) for k in ("e1", "n1", "e2", "n2")}
        eintraege.append(_eintrag("vorschlag", a.get("source_id"), a.get("text_id"),
                                  v.get("start"), v.get("quote") or "", werte,
                                  "", db, pico))
    frei = [e for e in eintraege if e["art"] == "zeile"
            and e["entscheidung"] in ("human_approved", "human_edited")]
    zusammen = {
        "lauf": zustand.get("lauf"), "verzeichnis": str(basis),
        "geprueft_am": dt.datetime.now(dt.timezone.utc).isoformat(),
        "zeilen": sum(1 for e in eintraege if e["art"] == "zeile"),
        "freigegeben": len(frei),
        "freigegeben_mit_fehler": sum(1 for e in frei if e["fehler"]),
        "vorschlaege": sum(1 for e in eintraege if e["art"] == "vorschlag"),
        "vorschlaege_mit_fehler": sum(1 for e in eintraege
                                      if e["art"] == "vorschlag" and e["fehler"]),
    }
    datum = dt.date.today().strftime("%Y%m%d")
    ziel = basis / "berichte" / ("plausibilitaet_%s" % datum)
    ziel.with_suffix(".json").write_text(json.dumps(
        {"zusammenfassung": zusammen, "eintraege": eintraege},
        ensure_ascii=False, indent=1), "utf-8")
    md = ["# Plausibilitaetspruefung %s" % zusammen["lauf"], "",
          "Read-only gegen `review.json` und den Volltext-Cache; geprueft am %s."
          % zusammen["geprueft_am"], "",
          "- Zeilen: %(zeilen)d, davon freigegeben %(freigegeben)d, "
          "freigegeben mit Fehlerbefund **%(freigegeben_mit_fehler)d**" % zusammen,
          "- Vorschlaege: %(vorschlaege)d, mit Fehlerbefund "
          "%(vorschlaege_mit_fehler)d" % zusammen, ""]
    for e in eintraege:
        w = e["werte"]
        md.append("## %s %s - %s/%s vs %s/%s (%s)" % (
            e["art"], e["quelle"], w.get("e1"), w.get("n1"), w.get("e2"),
            w.get("n2"), e["entscheidung"] or "offen"))
        md.append("")
        md.append("- Beleg: `%s`" % (e["quote"] or "")[:160].replace("|", "\\|"))
        if e["kopf"]:
            md.append("- Kopf: `%s`" % e["kopf"][:160].replace("|", "\\|"))
        for arm in e["arme"]:
            md.append("- Arm %s: n=%s, E=%s, Rolle=%s" % (
                arm["name"], arm["n"], arm["e"], arm["rolle"] or "nicht belegt"))
        if e["zuordnung"]:
            md.append("- Zuordnung: %s" % e["zuordnung"])
        if not e["befunde"]:
            md.append("- keine Befunde")
        for b in e["befunde"]:
            md.append("- **%s** (%s): %s" % (b["stufe"].upper(), b["code"], b["text"]))
        if e["korrektur"]:
            md.append("- Korrektur aus dem Kopf: %(e1)s/%(n1)s vs %(e2)s/%(n2)s"
                      % e["korrektur"])
        md.append("")
    ziel.with_suffix(".md").write_text("\n".join(md), "utf-8")
    print(json.dumps(zusammen, ensure_ascii=False, indent=1))
    print("geschrieben:", ziel.with_suffix(".md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
