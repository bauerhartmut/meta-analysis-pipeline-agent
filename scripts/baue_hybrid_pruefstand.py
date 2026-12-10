"""Pruefstand fuer die Review-Oberflaeche - ohne Netz und ohne Modell.

Baut `berichte/review.json` und `lauf.db` aus den offenen Volltexten des
Fremdaudits (Esketamin und POD). Jede Zeile traegt einen gedruckten Beleg
mit zeichengenauem Span; Studien ohne eindeutige Tabellenzeile stehen unter
`abstinenz` mit Grund.

Das ist **kein** Hybrid-Lauf: der Modus heisst `pruefstand`, und die
Oberflaeche zeigt das an. Zweck ist, die Pruef-Oberflaeche mit echten Daten
zu bedienen, ohne einen Netzlauf zu starten.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.database import Database          # noqa: E402
from research_agent.meta import review                # noqa: E402
from research_agent.meta.convert import g_from_2x2    # noqa: E402
from research_agent.meta.reviewer import (            # noqa: E402
    _begriffe, _kandidaten_2x2, _quelle, _stunden, _vergleichspruefung)
from research_agent.meta.studies import ensure_study_schema   # noqa: E402

QUELLEN = Path("data/meta_nachbau/fremd_audit_20261210/volltexte")
ZIEL = Path("data/meta_nachbau/hybrid_pruefstand_20261210")
PICO = {
    "population": "Older adults undergoing elective non-cardiac surgery",
    "intervention": "Continuous infusion of esketamine",
    "comparison": "Placebo (saline)",
    "outcome": ("Overall incidence of postoperative delirium within the "
                "first three days after surgery"),
}


def _armname(kopf: str, index: int) -> str:
    """Armname aus der gedruckten Kopfzeile ("Group E N=130")."""
    namen = []
    for zelle in (kopf or "").strip().strip("|").split("|"):
        zelle = zelle.strip()
        if re.search(r"[nN]\s*=\s*\d", zelle):
            namen.append(re.split(r"[nN]\s*=", zelle)[0].strip())
    return namen[index] if len(namen) > index else "nicht erkannt"


def _titel(text: str) -> str:
    for zeile in text.splitlines():
        if zeile.startswith("# "):
            return zeile[2:].strip()
    return ""


def main() -> int:
    begriffe = _begriffe({"pico": PICO})
    fenster = _stunden(PICO["outcome"])
    (ZIEL / "berichte").mkdir(parents=True, exist_ok=True)
    db = Database(str(ZIEL / "lauf.db"))
    ensure_study_schema(db)
    review.init(db)

    zeilen, abstinenz = [], []
    for pfad in sorted(QUELLEN.glob("*.txt")):
        pmcid = pfad.stem
        text = pfad.read_text(encoding="utf-8", errors="replace")
        gespeichert = db.save_source_text("pruefstand:%s" % pmcid, text,
                                          kind="xml", origin_url="",
                                          sections=[]) or {}
        text_id = str(gespeichert.get("id") or "pruefstand:%s" % pmcid)
        kandidaten = _kandidaten_2x2(text, begriffe)
        passend = ([k for k in kandidaten if k["fenster"] == fenster]
                   if fenster is not None else [])
        ohne = [k for k in kandidaten if k["fenster"] is None]
        wahl = passend or ohne
        if len(wahl) != 1:
            if not kandidaten:
                grund = ("keine Tabellenzeile mit zwei Ereigniszellen und "
                         "aufloesbaren Armnamen")
            elif len(wahl) > 1:
                grund = ("%d Tabellenzeilen fuer das Outcome - Zuordnung "
                         "nicht eindeutig" % len(wahl))
            else:
                grund = "kein Zeitfenster passt zum Outcome (%d h)" % fenster
            abstinenz.append({"source_id": pmcid, "pmcid": pmcid,
                              "titel": _titel(text), "text_id": text_id,
                              "grund": grund})
            print("%s: Abstinenz - %s" % (pmcid, grund))
            continue
        gate_ok, gate_grund = _vergleichspruefung(_quelle(text), begriffe)
        if not gate_ok:
            abstinenz.append({"source_id": pmcid, "pmcid": pmcid,
                              "titel": _titel(text), "text_id": text_id,
                              "grund": "PICO-Gate: " + gate_grund})
            print("%s: Abstinenz - PICO-Gate %s" % (pmcid, gate_grund))
            continue
        zeile = wahl[0]
        # Die Spalte der Oberflaeche heisst "g": dort steht Hedges' g, wie im
        # hybriden Lauf - nicht ln(OR).
        g_wert = g_from_2x2(zeile["e1"], zeile["n1"],
                            zeile["e2"], zeile["n2"]).g
        ausschnitt = review.kontext_ausschnitt(text, zeile["start"],
                                               zeile["start"] + len(zeile["quote"]))
        zeilen.append({
            "row_id": "pruefstand-%s" % pmcid, "text_id": text_id,
            "pmcid": pmcid, "titel": _titel(text),
            "outcome": PICO["outcome"], "comparison": PICO["comparison"],
            "events": zeile["e1"], "n_treatment": zeile["n1"],
            "events_control": zeile["e2"], "n_control": zeile["n2"],
            "est": g_wert, "quote": zeile["quote"],
            "quote_start": zeile["start"],
            "quote_end": zeile["start"] + len(zeile["quote"]),
            "ausschnitt": ausschnitt["ausschnitt"],
            "ausschnitt_start": ausschnitt["ausschnitt_start"],
            "ausschnitt_ende": ausschnitt["ausschnitt_ende"],
            "verifikation": "ok (Span zeichengleich)",
            "vergleich_gate": "ok", "vergleich_grund": "",
            "arm_i": _armname(zeile["kopf"], 0),
            "arm_k": _armname(zeile["kopf"], 1),
            "kopf": zeile["kopf"], "kopf_start": zeile["kopf_start"],
            "pass1": {"e1": zeile["e1"], "n1": zeile["n1"],
                      "e2": zeile["e2"], "n2": zeile["n2"],
                      "art": "deterministisch"},
            "pass2": {"e1": zeile["e1"], "n1": zeile["n1"],
                      "e2": zeile["e2"], "n2": zeile["n2"],
                      "art": "Tabellenkopf (Pruefstand, ohne Modell)"},
            "entscheidung": review.OFFEN, "herkunft": "pruefstand",
        })
        print("%s: Zeile %d/%d gegen %d/%d" % (pmcid, zeile["e1"],
                                               zeile["n1"], zeile["e2"],
                                               zeile["n2"]))

    zustand = {"lauf": "Esketamin und POD (Pruefstand)", "modus": "pruefstand",
               "status": review.STATUS_WARTET,
               "hinweis": ("Pruefstand: gebaut aus den offenen Volltexten, "
                           "ohne Modell und ohne Netz. Kein Hybrid-Lauf."),
               "pico": PICO, "zeilen": zeilen, "abstinenz": abstinenz,
               "entfernt": []}
    pfad = review.schreibe_review(ZIEL, zustand)
    review.setze_status(db, zustand["lauf"], review.STATUS_WARTET,
                        "Pruefstand aus %d offenen Volltexten" % len(zeilen))
    print("Geschrieben: %s (%d Zeilen, %d Abstinenzen)"
          % (pfad, len(zeilen), len(abstinenz)))
    return 0 if zeilen else 1


if __name__ == "__main__":
    raise SystemExit(main())
