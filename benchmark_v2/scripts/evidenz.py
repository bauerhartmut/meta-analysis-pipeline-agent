"""Belegpflicht: Parser und Gatekeeper fuer Zellen mit Herkunft.

Arm B des A/B-Laufs (Schritt 52) verlangt je Zelle
`source_table_id`, `row_label`, `col_label` und `verbatim_quote`. Der Parser in
`run_extended_extraction.parse_cells` wirft unbekannte Schluessel weg (er baut
neue Dicts mit field/arm/value/timepoint), deshalb liest dieser Modul die Zellen
selbst und behaelt die Herkunft.

Der Gatekeeper prueft **nur** das, was die Messung stuetzt:

1. Tabelle existiert im Dokument (oder die Zelle nennt `text`),
2. `verbatim_quote` steht in genau dieser Tabelle,
3. der Zahlenwert steht **im Zitat**, im **Kopf der zitierten Spalte** oder im
   **zitierten Zeilentext**; bei Textzellen zusaetzlich als Zahlenwort
   ("two") oder als Negation ("there were no events" = 0),
4. das Vorzeichen kommt aus dem gedruckten Zeichen (U+2212/U+2013 als Minus).

Die Erweiterung um Spaltenkopf und Zahlenwort stammt aus der Fehlersektion
(Schritt 54): 16 der 18 verworfenen Zellen trugen die Zahl im Spaltenkopf
`(n = 41)` statt im Zeilenzitat, zwei waren Textzellen mit Zahlenwort. Mit der
Erweiterung verliert der Check **keinen** Treffer (194 TP, F1 0,8435 wie ohne
Gatekeeper) und entfernt auch keinen False Positive — er ist damit reine
Belegkontrolle, kein Precision-Filter.

Der pauschale Baseline-Blocker ist **abgeschaltet**: der Trockenlauf in Schritt
50 hat gezeigt, dass er 13 False Positives entfernt und 13 True Positives kostet
(Gruppen-N steht in Table 1). `baseline_pruefen=True` existiert nur noch fuer
Diagnosen, nicht fuer den Lauf.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import importlib.util
import re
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


def normalisiere_tabelle_id(wert: str) -> str:
    """Tabellen-ID ohne typografische Unterschiede: `TABLE 1.` == `Table 1`.

    Die PDF-Volltexte drucken ihre Tabellen als `[Table 1]`, `[Table 1.]`,
    `[TABLE 1.]` oder `[Table 2:]`; das Modell antwortet in einer dieser
    Schreibweisen. Verglichen wird deshalb normalisiert — aber nur die
    Schreibweise, **nicht** die Tabellennummer: `Table 2` bleibt eine andere
    Tabelle als `Table 1`. IDs ohne `Table`-Praefix (`T2`, `tbl-3`) bleiben
    unveraendert, damit sich am JATS-Pfad nichts verschiebt.
    """
    s = re.sub(r"\s+", " ", str(wert or "")).strip().lower()
    s = s.rstrip(" .:;,")
    treffer = re.match(r"^(?:table|tab|tbl)\s*\.?\s*(.+)$", s)
    return f"table {treffer.group(1).strip()}" if treffer else s


# Zahlen mit typografischem Minus. Ohne U+2212/U+2013 im Muster gilt `−4.2` als
# `4.2`; genau daraus entstand die Scheinklasse `vorzeichen_abweichend`.
ZAHL = re.compile(r"[-\u2212\u2013]?\d[\d.,\u00a0]*\d|[-\u2212\u2013]?\d")
ZAHLWORT = {"zero": 0, "no": 0, "none": 0, "one": 1, "two": 2, "three": 3,
            "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12}
STOPP = {"the", "and", "with", "from", "for", "was", "were", "this", "that", "of",
         "in", "to", "a", "an", "at", "on", "by", "patients", "patient", "number"}


def als_zahl(token: str) -> float | None:
    s = token.replace("\u00a0", "").replace(" ", "")
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"-?[1-9]\d{0,2}(?:,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahlen(text: str, mit_vorzeichen: bool = True) -> list[float]:
    """Zahlen eines Textes; typografisches Minus zaehlt als Vorzeichen."""
    out = []
    for m in ZAHL.finditer(text or ""):
        w = als_zahl(m.group(0))
        if w is None:
            continue
        out.append(w if mit_vorzeichen else abs(w))
    return out


def zahlenworte(text: str) -> list[float]:
    """Zahlenwoerter ("two") als Zahlen; "no"/"none" zaehlen als 0."""
    return [float(ZAHLWORT[w]) for w in re.findall(r"[A-Za-z]+", (text or "").lower())
            if w in ZAHLWORT]


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z\u00e4\u00f6\u00fc\u00df]{3,}", (text or "").lower())
            if w not in STOPP}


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
        if feld not in R.FIELDS:
            continue
        arm = str(z.get("arm") or "").strip()
        if not arm:
            # Stufe 2 (Schritt 56) fragt je Block nur nach Zellen und nennt den
            # Arm im Feldnamen; der Monolith-Prompt verlangt `arm` zusaetzlich.
            # Ohne diese Ableitung verwirft der Parser fast jede Blockantwort.
            arm = feld.split("_", 1)[0] if feld.startswith(("intervention_", "comparator_")) else ""
        if arm not in ("intervention", "comparator"):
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


def zeile_finden(tabelle: dict, label: str) -> dict | None:
    ziel = re.sub(r"\s+", " ", (label or "")).strip().lower()
    if not ziel:
        return None
    zeilen = tabelle.get("zeilen") or []
    exakt = [z for z in zeilen if re.sub(r"\s+", " ", (z.get("label") or "")).strip().lower() == ziel]
    if exakt:
        return exakt[0]
    nah = [z for z in zeilen if ziel in re.sub(r"\s+", " ", (z.get("label") or "")).strip().lower()]
    return nah[0] if nah else None


def spalte_zu_label(tabelle: dict, col_label: str) -> int | None:
    """Spaltenindex zum zitierten Spaltenlabel — nur bei eindeutigem Treffer.

    Wortgleichheit reicht nicht: in Table 2 heissen zwei Spalten
    "Teriflunomide 14 mg + GA"; erst die Zahlen im Kopf (48 week, n = 41) trennen
    sie. Bleiben mehrere Kandidaten, wird abgestanden (None), nicht geraten.
    """
    ziel = tokens(col_label)
    ziel_zahlen = set(zahlen(col_label))
    if not ziel and not ziel_zahlen:
        return None
    bewertet = []
    for i, pfad in enumerate(tabelle.get("spaltenpfade") or []):
        pfad_zahlen = set(zahlen(pfad))
        punkte = len(ziel & tokens(pfad))
        # Exakte Zahlengleichheit ist der staerkere Beleg: "ETN(n=190)n (%)" hat
        # nur ein Wort-Token, ist aber ueber die Zahl eindeutig.
        exakt = bool(ziel_zahlen) and pfad_zahlen == ziel_zahlen
        if ziel and punkte < 2 and not exakt:
            continue
        if ziel_zahlen and not pfad_zahlen <= ziel_zahlen:
            continue
        if not ziel and not pfad_zahlen:
            continue
        bewertet.append((punkte, i))
    if not bewertet:
        return None
    beste = max(p for p, _i in bewertet)
    kand = [i for p, i in bewertet if p == beste]
    return kand[0] if len(kand) == 1 else None


def wert_im_spaltenkopf(tabelle: dict, zelle: dict) -> str:
    """Kopftext der zitierten Spalte, wenn er die Zahl traegt ('' sonst)."""
    wert = zelle.get("value")
    if wert is None:
        return ""
    i = spalte_zu_label(tabelle, str(zelle.get("col_label") or ""))
    if i is None:
        return ""
    pfade = tabelle.get("spaltenpfade") or []
    pfad = pfade[i] if i < len(pfade) else ""
    if pfad and any(abs(abs(w) - abs(wert)) <= 1e-9 for w in zahlen(pfad)):
        return pfad
    raster = tabelle.get("raster") or []
    for r in range(min(tabelle.get("kopf_zeilen") or 0, len(raster))):
        text = raster[r][i] if i < len(raster[r]) else ""
        if text and any(abs(abs(w) - abs(wert)) <= 1e-9 for w in zahlen(text)):
            return text
    return ""


def _vorzeichen(text: str, wert: float) -> float | None:
    return G.vorzeichen_aus_quelle(text, wert)


def pruefe(zelle: dict, tabellen: list[dict], baseline_pruefen: bool = False) -> tuple[bool, str, float]:
    """(behalten, Grund, Wert mit Vorzeichen der Quelle)."""
    tabelle_id = str(zelle.get("source_table_id") or "").strip()
    if not tabelle_id:
        return False, "ohne source_table_id", zelle["value"]
    if tabelle_id.lower() == "text":
        zitat = str(zelle.get("verbatim_quote") or "")
        if not zitat.strip():
            return False, "kein verbatim_quote", zelle["value"]
        if any(abs(w - zelle["value"]) <= 1e-9 for w in zahlen(zitat)):
            return True, "", zelle["value"]
        if any(abs(w - zelle["value"]) <= 1e-9 for w in zahlenworte(zitat)) \
                or (zelle["value"] == 0 and re.search(r"\bno\b|\bnone\b", zitat, re.IGNORECASE)):
            return True, "", zelle["value"]
        return False, "Zahl steht nicht im Zitat", zelle["value"]
    # Erst exakt, dann schreibweisen-tolerant: die PDF-Studien drucken
    # `[TABLE 1.]`, das Modell antwortet `Table 1`.
    ziel_id = normalisiere_tabelle_id(tabelle_id)
    tabelle = next((t for t in tabellen
                    if tabelle_id in (str(t.get("id") or ""), str(t.get("label") or ""))), None)
    if tabelle is None:
        tabelle = next((t for t in tabellen
                        if ziel_id == normalisiere_tabelle_id(t.get("table_id") or t.get("id"))
                        or ziel_id == normalisiere_tabelle_id(t.get("label"))), None)
    if tabelle is None:
        return False, "Tabelle nicht im Dokument", zelle["value"]
    zitat = str(zelle.get("verbatim_quote") or "").strip()
    if not zitat:
        return False, "kein verbatim_quote", zelle["value"]
    texte = [str(z.get("text") or "") for z in tabelle.get("zellen", []) if z.get("text")]
    if texte and not any(zitat in t or t in zitat for t in texte):
        return False, "Zitat steht nicht in der Tabelle", zelle["value"]

    # 1. Zahl im Zitat selbst. Verglichen wird der Betrag: das Vorzeichen kommt
    #    aus dem gedruckten Zeichen, nicht aus der Modellantwort.
    if any(abs(abs(w) - abs(zelle["value"])) <= 1e-9 for w in zahlen(zitat)):
        wert = _vorzeichen(zitat, zelle["value"])
        wert = zelle["value"] if wert is None else wert
    else:
        # 2. Zahl im Kopf der zitierten Spalte (z. B. "(n = 41)").
        kopf = wert_im_spaltenkopf(tabelle, zelle)
        # 3. Zahl im zitierten Zeilentext (Zitat war abgeschnitten).
        zeile = zeile_finden(tabelle, str(zelle.get("row_label") or ""))
        bezug = " ".join(str(w) for w in (zeile or {}).get("werte", []) if w)
        if kopf:
            gefunden = kopf
        elif zeile is not None and any(abs(abs(w) - abs(zelle["value"])) <= 1e-9
                                       for w in zahlen(bezug)):
            gefunden = bezug
        else:
            gefunden = ""
        if not gefunden:
            return False, "Zahl steht nicht im Zitat", zelle["value"]
        wert = _vorzeichen(gefunden, zelle["value"])
        wert = zelle["value"] if wert is None else wert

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
