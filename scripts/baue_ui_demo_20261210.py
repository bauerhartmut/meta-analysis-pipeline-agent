"""Live-Demo der Review-Workbench: Dexmedetomidin gegen Placebo, POD.

Was dieses Skript tut (ohne Modell, mit Netz):

1. **Zweistufige Suche** bei Europe PMC - erst die Synonyme (breit), dann
   dieselbe Frage auf Open Access und Volltext eingeschraenkt. Beide
   Trefferlisten und ihre Schnittmenge stehen im Zustand.
2. **Volltexte holen** - JATS-XML fuer jede Studie mit PMCID, gewandelt ueber
   `review_upload.text_aus_datei` in denselben Rohtext, den der Reader zeigt.
3. **Lesen wie der Hybrid-Lauf** - `_kandidaten_2x2`, Armnamen aus Kopfzeile
   oder Legende, Prozentprobe, Zeitfenster, PICO-Gate. Ohne eindeutige Zeile
   wird die Studie zur Abstinenz mit Grund.
4. **Prozent-Rueckrechnung** - Zeilen mit `E (p%)`, aber ohne gedruckte
   Armzahl, werden als **Vorschlag (Pruefung noetig)** mit Herleitung
   gespeichert. Die Rueckprobe (`|E/n*100 - p| <= 0.05`) entscheidet.
5. **Zustand schreiben** - `berichte/review.json` mit `modus = hybrid` und
   `status = awaiting_human_review`, damit die Oberflaeche den Zwischenstand
   zeigt.

Die Doppellektuere mit Modell laeuft nicht: `pass2` bleibt leer und ist in
der Zeile so beschriftet. Alles andere ist die deterministische Stufe des
Hybrid-Laufs.

Aufruf:
    .venv/bin/python scripts/baue_ui_demo_20261210.py
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.database import Database                     # noqa: E402
from research_agent.meta import review, review_upload, review_ui  # noqa: E402
from research_agent.meta.convert import g_from_2x2              # noqa: E402
from research_agent.meta.reviewer import (                      # noqa: E402
    _begriffe, _kandidaten_2x2, _quelle, _stunden, _vergleichspruefung)
from research_agent.meta.reading import (                       # noqa: E402
    ereignisse_prosa, outcome_muster)
from research_agent.meta.studies import ensure_study_schema    # noqa: E402

ZIEL = Path("data/meta_nachbau/ui_demo_20261210")
VOLLTEXTE = ZIEL / "volltexte"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"

FORSCHUNGSFRAGE = (
    "Wirksamkeit von Dexmedetomidin gegen Placebo zur Praevention von "
    "postoperativem Delirium (POD) bei aelteren chirurgischen Patientinnen "
    "und Patienten - randomisierte kontrollierte Studien")
PICO = {
    "population": "Older adults undergoing surgery",
    "intervention": "Dexmedetomidine",
    "comparison": "Placebo",
    # Das Kuerzel `POD` gehoert dazu: viele Texte nennen nur die Abkuerzung.
    "outcome": "Postoperative delirium (POD) after surgery",
}
# Stufe 1: Synonyme breit. Stufe 2: dieselbe Frage, nur Open Access mit Volltext.
# Auf Titel/Abstract eingeschraenkt: sonst kommen Leitlinien und Reviews mit
# Erwaehnungen, die keine 2x2-Zeile drucken.
QUERY_1 = ("TITLE_ABS:(dexmedetomidine OR precedex) AND "
           "TITLE_ABS:(\"postoperative delirium\" OR \"delirium after surgery\" "
           "OR \"post-operative delirium\")")
# Stufe 2 zusaetzlich auf Studien einschraenken: Leitlinien und Reviews
# drucken keine 2x2-Zeile.
QUERY_2 = (QUERY_1 + " AND (TITLE_ABS:placebo OR TITLE_ABS:\"controlled trial\" "
           "OR TITLE_ABS:randomised OR TITLE_ABS:randomized)"
           " AND OPEN_ACCESS:Y AND HAS_FT:Y")
MAX_STUDIEN = 12
# Obergrenze fuer Volltextabrufe: die Lesung darf nicht ewig suchen.
MAX_PRUEFUNGEN = 40
_TIMEOUT = 90


def _hole(url: str) -> bytes:
    anfrage = urllib.request.Request(url, headers={
        "User-Agent": "meta-analysis-pipeline-agent/review-ui-demo"})
    with urllib.request.urlopen(anfrage, timeout=_TIMEOUT) as antwort:
        return antwort.read()


def _suche(query: str, seite: int = 50) -> List[dict]:
    """Europe-PMC-Trefferliste (Kerndaten, Relevanz statt Zitierungen)."""
    url = "%s/search?%s" % (EPMC, urllib.parse.urlencode({
        "query": query, "format": "json", "resultType": "core",
        "pageSize": str(seite)}))
    try:
        daten = json.loads(_hole(url).decode("utf-8", "replace"))
    except Exception as exc:                     # Netzfehler: ehrlich leer
        print("Suche fehlgeschlagen: %r" % (exc,))
        return []
    return (daten.get("resultList") or {}).get("result") or []


def _volltext(pmcid: str) -> str:
    """JATS-XML als Text, wie ihn der Reader und die Span-Pruefung sehen."""
    roh = _hole("%s/%s/fullTextXML" % (EPMC, pmcid))
    text, _art, fehler = review_upload.text_aus_datei("%s.xml" % pmcid, roh)
    return "" if fehler else text


def _kern_begriffe(begriffe) -> List[str]:
    """Woerter, die nur das Outcome nennt - nicht auch Population oder Arm.

    Ohne diese Trennung matcht `after surgery` jede Zeile mit `Surgery
    History`; das war eine falsche Zeile in der Demo.
    """
    outcome = {w.lower() for w in (begriffe.get("outcome") or [])}
    fremd = set()
    for feld in ("population", "intervention", "comparison"):
        fremd |= {w.lower() for w in (begriffe.get(feld) or [])}
    kern = [w for w in (begriffe.get("outcome") or [])
            if w.lower() not in fremd and len(w) >= 4 or w.isupper()]
    kern = [w for w in kern if w.lower() not in fremd]
    return kern or list(begriffe.get("outcome") or [])


def _titel(text: str, ersatz: str) -> str:
    for zeile in (text or "").splitlines():
        if zeile.startswith("# "):
            return zeile[2:].strip()[:200]
    return ersatz


def _zeilen_offsets(text: str):
    pos = 0
    for zeile in text.splitlines():
        yield zeile, pos
        pos += len(zeile) + 1


def _vorschlag(text: str, begriffe) -> Optional[dict]:
    """Erster gedruckter `E (p%)`-Block zum Outcome, mit Rueckrechnung."""
    muster = outcome_muster(_kern_begriffe(begriffe))
    if muster is None:
        return None
    for zeile, offset in _zeilen_offsets(text):
        if "|" not in zeile or not muster.search(zeile):
            continue
        treffer = review_ui.prozent_rueckrechnung(zeile)
        if treffer is None:
            continue
        treffer.update({"start": offset,
                        "ende": offset + len(zeile.rstrip()),
                        "label": review_ui._zeilen_label(zeile)})
        return treffer
    return None


def _vorschlag_mit_titel(text: str, begriffe) -> Optional[dict]:
    """`E (p%)`-Zeile, deren Outcome-Wort in der Zeile oder direkt darueber steht."""
    muster = outcome_muster(_kern_begriffe(begriffe))
    if muster is None:
        return None
    zeilen = list(_zeilen_offsets(text))
    for i, (zeile, offset) in enumerate(zeilen):
        if "|" not in zeile:
            continue
        umfeld = [z for z, _ in zeilen[max(0, i - 3):i + 1]]
        if not any(muster.search(z) for z in umfeld):
            continue
        treffer = review_ui.prozent_rueckrechnung(zeile)
        if treffer is None:
            continue
        treffer.update({"start": offset,
                        "ende": offset + len(zeile.rstrip()),
                        "label": review_ui._zeilen_label(zeile)})
        return treffer
    return None


def _armname(kopf: str, index: int) -> str:
    namen = []
    for zelle in (kopf or "").strip().strip("|").split("|"):
        if re.search(r"[nN]\s*=\s*\d", zelle):
            namen.append(re.split(r"[nN]\s*=", zelle.strip())[0].strip())
    return namen[index] if len(namen) > index else "nicht erkannt"


def main() -> int:
    begriffe = _begriffe({"pico": PICO})
    fenster = _stunden(PICO["outcome"])
    VOLLTEXTE.mkdir(parents=True, exist_ok=True)
    (ZIEL / "berichte").mkdir(parents=True, exist_ok=True)

    print("Stufe 1: %s" % QUERY_1)
    treffer_1 = _suche(QUERY_1)
    print("Stufe 2: %s" % QUERY_2)
    treffer_2 = _suche(QUERY_2)
    ids_1 = {str(t.get("pmcid")) for t in treffer_1 if t.get("pmcid")}
    ids_2 = [str(t.get("pmcid")) for t in treffer_2 if t.get("pmcid")]
    print("Treffer: %d / %d, Schnittmenge %d"
          % (len(treffer_1), len(treffer_2), len(ids_1 & set(ids_2))))

    db = Database(str(ZIEL / "lauf.db"))
    ensure_study_schema(db)
    review.init(db)

    zeilen: List[dict] = []
    abstinenz: List[dict] = []
    gesehen = set()
    for nummer, pmcid in enumerate(ids_2):
        if pmcid in gesehen or len(zeilen) >= MAX_STUDIEN:
            continue
        if nummer >= MAX_PRUEFUNGEN:
            break
        gesehen.add(pmcid)
        # Schon geholte Volltexte nicht erneut laden: Netz sparen.
        pfad = VOLLTEXTE / ("%s.txt" % pmcid)
        if pfad.exists():
            text = pfad.read_text(encoding="utf-8", errors="replace")
        else:
            try:
                text = _volltext(pmcid)
            except Exception as exc:
                print("%s: Volltext nicht abrufbar (%r)" % (pmcid, exc))
                continue
            if not text.strip():
                continue
            pfad.write_text(text, encoding="utf-8")
        gespeichert = db.save_source_text("demo:%s" % pmcid, text, kind="xml",
                                          origin_url="", sections=[]) or {}
        text_id = str(gespeichert.get("id") or "demo:%s" % pmcid)
        titel = _titel(text, pmcid)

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
                grund = "kein Zeitfenster passt zum Outcome"
            vorschlag = _vorschlag(text, begriffe)
            if vorschlag is None:
                # Zweiter Weg: Zahlen stehen im Ergebnistext (`12/116 vs
                # 24/116`).
                prosa = ereignisse_prosa(text, dict(begriffe,
                                                   outcome=_kern_begriffe(begriffe)))
                vier = {(p["e1"], p["n1"], p["e2"], p["n2"])
                        for p in prosa}
                if len(vier) == 1:
                    # Mehrere Saetze mit denselben vier Zahlen sind eine
                    # Lesung, keine Auswahl.
                    vorschlag = dict(prosa[0])
                    vorschlag["label"] = (review_ui._zeilen_label(
                        vorschlag["quote"]) or "Ergebnistext")
                    if len(prosa) > 1:
                        vorschlag["herleitung"] += (" (%d Saetze mit den "
                                                   "gleichen Zahlen)"
                                                   % len(prosa))
                elif not prosa:
                    # Dritter Weg: Zahlen in der Tabelle, das Outcome in der
                    # Ueberschrift darueber.
                    vorschlag = _vorschlag_mit_titel(text, begriffe)
            eintrag = {"source_id": pmcid, "pmcid": pmcid, "titel": titel,
                       "text_id": text_id, "grund": grund}
            if vorschlag is not None:
                eintrag["vorschlag"] = vorschlag
                print("%s: Vorschlag %d/%d vs %d/%d (%s)"
                      % (pmcid, vorschlag["e1"], vorschlag["n1"],
                         vorschlag["e2"], vorschlag["n2"], grund))
            else:
                print("%s: Abstinenz - %s" % (pmcid, grund))
            abstinenz.append(eintrag)
            continue
        gate_ok, gate_grund = _vergleichspruefung(_quelle(text), begriffe)
        if not gate_ok:
            print("%s: Abstinenz - PICO-Gate %s" % (pmcid, gate_grund))
            abstinenz.append({"source_id": pmcid, "pmcid": pmcid,
                              "titel": titel, "text_id": text_id,
                              "grund": "PICO-Gate: " + gate_grund})
            continue
        treffer = wahl[0]
        g_wert = g_from_2x2(treffer["e1"], treffer["n1"],
                            treffer["e2"], treffer["n2"]).g
        ausschnitt = review.kontext_ausschnitt(
            text, treffer["start"], treffer["start"] + len(treffer["quote"]))
        zeilen.append({
            "row_id": "demo-%s" % pmcid, "text_id": text_id,
            "pmcid": pmcid, "titel": titel,
            "outcome": PICO["outcome"], "comparison": PICO["comparison"],
            "events": treffer["e1"], "n_treatment": treffer["n1"],
            "events_control": treffer["e2"], "n_control": treffer["n2"],
            "est": g_wert, "quote": treffer["quote"],
            "quote_start": treffer["start"],
            "quote_end": treffer["start"] + len(treffer["quote"]),
            "ausschnitt": ausschnitt["ausschnitt"],
            "ausschnitt_start": ausschnitt["ausschnitt_start"],
            "ausschnitt_ende": ausschnitt["ausschnitt_ende"],
            "verifikation": "ok (Span zeichengleich)",
            "vergleich_gate": "ok", "vergleich_grund": "",
            "arm_i": _armname(treffer["kopf"], 0),
            "arm_k": _armname(treffer["kopf"], 1),
            "kopf": treffer["kopf"], "kopf_start": treffer["kopf_start"],
            "pass1": {"e1": treffer["e1"], "n1": treffer["n1"],
                      "e2": treffer["e2"], "n2": treffer["n2"],
                      "art": "deterministisch"},
            "pass2": None,
            "doppellektuere": "ohne Modell nicht gefahren",
            "entscheidung": review.OFFEN, "herkunft": "ui_demo",
        })
        print("%s: Zeile %d/%d vs %d/%d"
              % (pmcid, treffer["e1"], treffer["n1"],
                 treffer["e2"], treffer["n2"]))

    zustand = {
        "lauf": "Dexmedetomidin und POD (UI-Demo)", "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "hinweis": ("Deterministische Extraktions- und Spanstufe eines "
                    "Hybrid-Laufs; Doppellektuere ohne Modell, pass2 leer."),
        "forschungsfrage": FORSCHUNGSFRAGE, "pico": dict(PICO),
        "suche": {"q1": QUERY_1, "q2": QUERY_2,
                  "q1_treffer": len(treffer_1), "q2_treffer": len(treffer_2),
                  "ueberschneidung": len(ids_1 & set(ids_2))},
        "zeilen": zeilen, "abstinenz": abstinenz,
    }
    review.schreibe_review(ZIEL, zustand)
    review.setze_status(db, zustand["lauf"], review.STATUS_WARTET,
                        "%d Zeilen, %d Abstinenzen/Vorschlaege"
                        % (len(zeilen), len(abstinenz)))
    ergebnis = {"verzeichnis": str(ZIEL), "modus": "hybrid",
                "status": review.STATUS_WARTET,
                "zeilen": len(zeilen),
                "abstinenz": len(abstinenz),
                "vorschlaege": sum(1 for a in abstinenz if a.get("vorschlag")),
                "studien": [z["pmcid"] for z in zeilen],
                "review": str(ZIEL / "berichte" / review.REVIEW_DATEI),
                "hinweis": zustand["hinweis"]}
    (ZIEL / "berichte" / "lauf_ergebnis.json").write_text(
        json.dumps(ergebnis, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print("\nZeilen: %d · Abstinenzen/Vorschlaege: %d"
          % (len(zeilen), len(abstinenz)))
    for z in zeilen:
        print("  %s  %d/%d vs %d/%d" % (z["pmcid"], z["events"],
                                        z["n_treatment"], z["events_control"],
                                        z["n_control"]))
    return 0 if zeilen else 1


if __name__ == "__main__":
    raise SystemExit(main())
