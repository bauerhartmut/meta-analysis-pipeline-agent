"""Belegpflicht: Parser und Gatekeeper fuer Zellen mit Herkunft.

Arm B des A/B-Laufs (Schritt 52) verlangt je Zelle
`source_table_id`, `row_label`, `col_label` und `verbatim_quote`. Der Parser in
`run_extended_extraction.parse_cells` wirft unbekannte Schluessel weg (er baut
neue Dicts mit field/arm/value/timepoint), deshalb liest dieser Modul die Zellen
selbst und behaelt die Herkunft.

Der Gatekeeper prueft **nur** das, was die Messung stuetzt:

1. Tabelle existiert im Dokument (oder die Zelle nennt `text`),
2. `verbatim_quote` steht in genau dieser Tabelle,
3. der Zahlenwert steht im Zitat,
4. das Vorzeichen kommt aus dem gedruckten Zeichen (U+2212/U+2013 als Minus).

Der pauschale Baseline-Blocker ist **abgeschaltet**: der Trockenlauf in Schritt
50 hat gezeigt, dass er 13 False Positives entfernt und 13 True Positives kostet
(Gruppen-N steht in Table 1). `baseline_pruefen=True` existiert nur noch fuer
Diagnosen, nicht fuer den Lauf.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

_spez = importlib.util.spec_from_file_location("gate50", SCRIPTS / "50_gatekeeper.py")
G = importlib.util.module_from_spec(_spez)
_spez.loader.exec_module(G)

HERKUNFT = ("source_table_id", "row_label", "col_label", "verbatim_quote")


def parse_zellen(inhalt: str) -> tuple[list[dict], str]:
    """Zellen mit Herkunft; gleiche Gueltigkeitsregeln wie `R.parse_cells`."""
    payload, fehler = R._load_payload(inhalt)
    if payload is None:
        return [], fehler
    roh = payload.get("cells") if isinstance(payload, dict) else None
    if not isinstance(roh, list):
        return [], "keine_zellen"
    zellen = []
    for z in roh:
        if not isinstance(z, dict):
            continue
        feld = str(z.get("field") or "").strip()
        arm = str(z.get("arm") or "").strip()
        if feld not in R.FIELDS or arm not in ("intervention", "comparator"):
            continue
        try:
            wert = float(str(z.get("value")).replace(",", "."))
        except (TypeError, ValueError):
            continue
        zelle = {"field": feld, "arm": arm, "value": wert,
                 "timepoint": str(z.get("timepoint") or "").strip()}
        for k in HERKUNFT:
            zelle[k] = str(z.get(k) or "").strip()
        zellen.append(zelle)
    return zellen, "" if zellen else "keine_verwertbaren_zellen"


def hat_herkunft(zelle: dict) -> bool:
    return all(str(zelle.get(k) or "").strip() for k in HERKUNFT)


def pruefe(zelle: dict, tabellen: list[dict], baseline_pruefen: bool = False) -> tuple[bool, str, float]:
    """(behalten, Grund, Wert mit Vorzeichen der Quelle)."""
    tabelle_id = str(zelle.get("source_table_id") or "").strip()
    if not tabelle_id:
        return False, "ohne source_table_id", zelle["value"]
    if tabelle_id.lower() == "text":
        zitat = str(zelle.get("verbatim_quote") or "")
        if not zitat.strip():
            return False, "kein verbatim_quote", zelle["value"]
        if not any(abs(w - zelle["value"]) <= 1e-9 for w in G.zahlen(zitat)):
            return False, "Zahl steht nicht im Zitat", zelle["value"]
        return True, "", zelle["value"]
    tabelle = next((t for t in tabellen
                    if tabelle_id in (str(t.get("id") or ""), str(t.get("label") or ""))), None)
    if tabelle is None:
        return False, "Tabelle nicht im Dokument", zelle["value"]
    zitat = str(zelle.get("verbatim_quote") or "").strip()
    if not zitat:
        return False, "kein verbatim_quote", zelle["value"]
    texte = [str(z.get("text") or "") for z in tabelle.get("zellen", []) if z.get("text")]
    if not any(zitat in t or t in zitat for t in texte):
        return False, "Zitat steht nicht in der Tabelle", zelle["value"]
    wert = G.vorzeichen_aus_quelle(zitat, zelle["value"])
    if wert is None:
        return False, "Zahl steht nicht im Zitat", zelle["value"]
    if baseline_pruefen:
        herkunft = " ".join([str(tabelle.get("caption") or ""), str(zelle.get("row_label") or "")])
        if G.ist_baseline(herkunft):
            return False, "Baseline-Zeile (nur Diagnose)", wert
    return True, "", wert


def filtere(zellen: list[dict], tabellen: list[dict],
            baseline_pruefen: bool = False) -> tuple[list[dict], Counter]:
    """Gatekeeper ueber eine Zellenliste; gibt behaltene Zellen und Gruende."""
    gruende: Counter = Counter()
    behalten = []
    for z in zellen:
        ok, grund, wert = pruefe(z, tabellen, baseline_pruefen)
        if ok:
            behalten.append({"field": z["field"], "arm": z["arm"], "value": wert,
                             "timepoint": z.get("timepoint", "")})
            gruende["behalten"] += 1
        else:
            gruende[grund] += 1
    return behalten, gruende
