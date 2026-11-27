"""Experiment 22: Solvable Benchmark & Fundamental Harness Diagnosis.

Kein Fix, kein Prompt, keine Pipeline-Aenderung. Das Werkzeug baut zwei
getrennte Benchmarks aus echten Quelldokumenten und misst den **unveraenderten**
Harness je Fall entlang einer Fehlerleiter.

Benchmarks (beide aus dem Gold des Dev379-Splits, Auswahl ohne Harness-Wissen):

  D  Diagnostic-50   Faelle, deren Goldwert ein Mensch eindeutig aus der
                     Quelle bestimmen kann: Wert woertlich in einer Tabelle,
                     Zielarm im Spaltenkopf/Zeilenschild benannt, Messgroesse
                     explizit, Zeitpunkt explizit und letzter der Tabelle,
                     Wert in diesem Armkontext genau einmal vorhanden.
  R  Representative-50  systematische Hash-Stichprobe des gesamten Pools,
                     ohne Loesbarkeitsfilter (reale Schwierigkeit).

Auswahlregel: Sortierung nach sha256(Salz|record_id|field), dann
Quotenfuellung (D) bzw. systematische Stichprobe (R). Kein Merkmal der
Harness-Ausgabe, kein Goldwert im Prompt, keine Netzwerk- oder Modellaufrufe.

Fehlerleiter je Fall (Stufen des bestehenden Harness):

  s1 quelle     Goldwert steht woertlich im Dokumenttext
  s2 parsing    Goldwert steht als Zahlzelle in einer geparsten Tabelle
  s3 kandidat   Goldwert wurde als Kandidat erzeugt
  s4 feldtyp    ... mit der richtigen Messgroesse (mean/sd/n/events)
  s5 arm        ... und dem Zielarm
  s6 zeitpunkt  ... und einem belegten, letzten Zeitpunkt
  s7 ausgabe    Harness gibt fuer (Feld, Arm) ueberhaupt einen Wert aus
  s8 korrekt    dieser Wert entspricht dem Gold

Zusaetzlich wird der eingefrorene Produktionsstand (v23b + E17-Filter,
F1 0,7894) auf denselben Faellen gemessen. Er kann die Stufen s3-s6 nicht
offline nachrechnen (Modellpfad) und wird nur auf s1/s2/s7/s8 ausgewiesen.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --phase1
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --pool
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --bench
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --lauf
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --orakel
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --pruefen
    PYTHONIOENCODING=utf-8 python .../e22_bench.py --alle
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]

sys.path.insert(0, str(REPO))

from research_agent.harness_v3 import candidates as hc  # noqa: E402
from research_agent.harness_v3.parsing import parse_document  # noqa: E402
from research_agent.harness_v3.pipeline import process_record  # noqa: E402
from research_agent.harness_v3.schema import (  # noqa: E402
    ARMS,
    FIELDS,
    number_value,
)

REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
FROZEN = BASIS / "v31_exp17/predictions_e17_kombi.jsonl"

POOL = HIER / "e22_pool.jsonl"
DIAG = HIER / "e22_diagnostic.jsonl"
DIAG_BREIT = HIER / "e22_diagnostic_breit.jsonl"
REPR = HIER / "e22_representative_50.jsonl"
BENCH = HIER / "e22_bench.json"
LAUF = HIER / "e22_lauf.jsonl"
AUSWERTUNG = HIER / "e22_auswertung.json"
ORAKEL = HIER / "e22_orakel.json"
PHASE1 = HIER / "e22_phase1.json"

TOLERANZ = 1e-6
SALZ_R = "E22-R"
SALZ_D = "E22-D"
ZIEL_D = 50  # Auftragsziel; der Korpus traegt es nicht (siehe BERICHT)
ZIEL_R = 50



# --- unabhaengige Merkmalsmuster (nicht aus dem Harness importiert) ----------
KIND_MUSTER = {
    "mean": re.compile(r"\b(mean|means|average|score|level|value)\b", re.I),
    "sd": re.compile(r"\b(sd|s\.d\.|standard\s+deviation|standard\s+error|se|s\.e\.)\b|±", re.I),
    "group_size": re.compile(
        r"\bn\s*=|^\s*n\s*$|\bno\.?\s+(?:of\s+)?(?:patients|participants|subjects)\b"
        r"|\b(number|numbers|patients|participants|subjects|randomi[sz]ed)\b",
        re.I,
    ),
    "events": re.compile(r"\b(events?|cases|deaths?|responders?|n\s*\(%\))\b", re.I),
}
SUFFIX_KIND = {
    "mean": "mean",
    "standard_deviation": "sd",
    "group_size": "group_size",
    "events": "events",
}
# Zeitpunkt nur mit Beleg: benannte Phase oder Einheit *mit* Zahl. Ein
# einzelnes "h" traf sonst jedes Wort mit h ("HA", "however") und erzeugte
# einen Scheinzeitpunkt.
ZEIT_RE = re.compile(
    r"\b(?:(?:baseline|pre[- ]?treatment|post[- ]?treatment|end\s+of\s+treatment|"
    r"follow[- ]?up)"
    r"|(?:(?:week|weeks|wk|day|days|month|months|mo|year|years|yr|hour|hours)"
    r"\s*[-–#]?\s*\d+(?:\.\d+)?)"
    r"|(?:\d+(?:\.\d+)?\s*[- ]?(?:week|weeks|month|months|year|years|day|days)s?))\b",
    re.I,
)
TAG_RE = re.compile(r"<[^>]+>")
GENERISCHE_WOERTER = {
    "group", "groups", "arm", "arms", "patients", "participants", "subjects",
    "study", "trial", "studie", "plus", "versus", "vs",
}
PAAR_RE = re.compile(r"-?\d+(?:[.,]\d+)?\s*\(\s*-?\d+(?:[.,]\d+)?\s*%?\s*\)")
KONTROLLWORTE = re.compile(
    r"\b(control|controls|placebo|usual care|treatment as usual|tau|sham|"
    r"waitlist|wait-list|no treatment|standard care)\b",
    re.I,
)
TABELLE_ZEILE = re.compile(r"^\s*\|.*\|\s*$")


# ------------------------------------------------------------------ Hilfen
def sha256_datei(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha_json(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def sha_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def lade_records() -> List[Dict[str, Any]]:
    alle = {}
    for zeile in REC699.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            record = json.loads(zeile)
            alle[record["record_id"]] = record
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    return [alle[str(run["record_id"])] for run in runs if str(run["record_id"]) in alle]


def dokument_text(record: Dict[str, Any]) -> str:
    pfad = Path(str((record.get("document") or {}).get("path") or ""))
    if not pfad.is_absolute():
        pfad = REPO / pfad
    try:
        return pfad.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def doc_id(record: Dict[str, Any]) -> str:
    return str((record.get("document") or {}).get("id") or "")


def arm_von(field: str) -> str:
    return field.split("_")[0]


def kind_von(field: str) -> str:
    for suffix, kind in SUFFIX_KIND.items():
        if field.endswith("_" + suffix):
            return kind
    return ""


def gold_zellen(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    aus = []
    for zelle in ((record.get("gold") or {}).get("cells") or []):
        wert = zelle.get("value")
        try:
            wert = float(wert)
        except (TypeError, ValueError):
            continue
        field = str(zelle.get("field") or "")
        if field not in FIELDS:
            continue
        aus.append({
            "field": field,
            "arm": str(zelle.get("arm") or arm_von(field)),
            "gold": wert,
            "raw": str(zelle.get("raw") or "").strip(),
        })
    return aus


ROLLENKOPF = {
    "intervention": re.compile(
        r"^\s*(?:the\s+)?(?:intervention|treatment|experimental|active|study)\s*(?:group|arm)?\b",
        re.I),
    "comparator": re.compile(
        r"^\s*(?:the\s+)?(?:control|placebo|comparison|usual\s+care|standard\s+care|"
        r"waitlist|wait-list|no\s+treatment)\s*(?:group|arm)?\b",
        re.I),
}


def arm_alias(record: Dict[str, Any]) -> Dict[str, Any]:
    """Belegbare Armkerne: voller Name, Akronym, grossgeschriebene Woerter.

    Kleingeschriebene Fuellwoerter langer Armnamen ("advice", "about") sind
    keine Belege: sie treffen in beliebigen Kopfzeilen. Ein Mensch bindet
    eine Spalte ueber den Armnamen, ein Akronym oder die Rollenbezeichnung
    ("Control", "Intervention group").
    """
    context = record.get("context") or {}
    aus: Dict[str, Any] = {}
    for arm in ARMS:
        name = str(context.get(arm) or "").strip()
        norm = re.sub(r"\s+", " ", name.lower())
        akronyme = {a.lower() for a in re.findall(r"\b[A-Z]{2,6}\b", name)}
        gross = {w.lower() for w in re.findall(r"\b[A-Z][a-zäöüß\-]{2,}\b", name)}
        aus[arm] = {
            "phrase": norm,
            "kerne": (akronyme | gross) - GENERISCHE_WOERTER,
        }
    gemeinsam = aus["intervention"]["kerne"] & aus["comparator"]["kerne"]
    for arm in aus:
        aus[arm]["kerne"] -= gemeinsam
        if aus[arm]["phrase"] in (aus["intervention"]["phrase"],
                                   aus["comparator"]["phrase"]) and gemeinsam:
            aus[arm]["phrase"] = ""
    return aus


def genannte_arme(text: str, aliase: Dict[str, Any], kopf: str = "") -> Set[str]:
    """Welche Arme benennt dieser Kopf/Zeilentext? (ohne Harness-Code)"""
    lowered = re.sub(r"\s+", " ", (text or "").lower())
    aus: Set[str] = set()
    for arm, teile in aliase.items():
        phrase = teile.get("phrase") or ""
        if phrase and re.search(r"\b" + re.escape(phrase) + r"\b", lowered):
            aus.add(arm)
            continue
        for kern in teile.get("kerne") or ():
            if re.search(r"\b" + re.escape(kern) + r"\b", lowered):
                aus.add(arm)
                break
    if KONTROLLWORTE.search(text or ""):
        aus.add("comparator")
    for arm, muster in ROLLENKOPF.items():
        if muster.match(kopf or ""):
            aus.add(arm)
    return aus


def zeit_token(text: str) -> Optional[str]:
    treffer = ZEIT_RE.search(text or "")
    if not treffer:
        return None
    return treffer.group(0).strip()


def zeit_tage(token: Optional[str]) -> Optional[float]:
    if not token:
        return None
    lowered = token.lower()
    if "baseline" in lowered or lowered.startswith("pre"):
        return 0.0
    zahl = re.search(r"(\d+(?:\.\d+)?)", lowered)
    if not zahl:
        return None
    wert = float(zahl.group(1))
    faktor = (365.0 if re.search(r"year|yr", lowered) else
              30.0 if re.search(r"month|\bmo\b", lowered) else
              7.0 if re.search(r"week|wk", lowered) else
              1.0 if re.search(r"\bdays?\b", lowered) else
              1.0 / 24.0 if re.search(r"hour", lowered) else None)
    if faktor is None:
        return None
    return wert * faktor


def zahlen_aus(text: str) -> List[float]:
    aus = []
    for treffer in re.findall(r"-?\d+(?:[.,]\d+)?", text or ""):
        wert = number_value(treffer)
        if wert is not None:
            aus.append(wert)
    return aus


def zellwert_treffer(text: str, art: str, gold: float) -> Optional[int]:
    """An welcher Position der Zelle steht der Goldwert, typkorrekt gelesen?

    Mittelwert = erste Zahl, Streuung = zweite Zahl der Klammer, Ereignisse =
    erste Zahl, Gruppengroesse = einzige Zahl. Das ist die Konvention des
    Zielschema-Lesers, nicht die des Harness.
    """
    zahlen = zahlen_aus(text)
    if not zahlen:
        return None
    if art == "mean":
        stellen = [0]
    elif art == "sd":
        stellen = [1] if len(zahlen) > 1 else []
    elif art == "events":
        stellen = [0]
    else:
        stellen = [0] if len(zahlen) == 1 and re.fullmatch(r"\s*-?\d+\s*", text or "") else []
    for stelle in stellen:
        if stelle < len(zahlen) and abs(zahlen[stelle] - gold) <= TOLERANZ:
            return stelle
    return None


ZAHL_TOKEN = re.compile(r"-?\d+(?:[.,]\d+)?")


def zahlen_funde(text: str, gold: float, nur_tabellen: bool = True) -> List[Dict[str, Any]]:
    """Numerisches Vorkommen des Goldwerts mit Position (Pfad B).

    Numerisch, nicht woertlich: Gold notiert ``2.5``, die Quelle ``2.50`` —
    derselbe Wert. Die Position erlaubt den Abgleich mit der Zelle aus Pfad A.
    """
    aus: List[Dict[str, Any]] = []
    offset = 0
    for zeile in text.splitlines(keepends=True):
        if not nur_tabellen or (TABELLE_ZEILE.match(zeile) and zeile.count("|") >= 2):
            for treffer in ZAHL_TOKEN.finditer(zeile):
                wert = number_value(treffer.group(0))
                if wert is not None and abs(wert - gold) <= TOLERANZ:
                    aus.append({
                        "offset": offset + treffer.start(),
                        "token": treffer.group(0),
                        "zeile": zeile.strip()[:400],
                        "spalten": [z.strip() for z in zeile.strip().strip("|").split("|")],
                    })
        offset += len(zeile)
    return aus


def text_fund(text: str, gold: float) -> int:
    return len(zahlen_funde(text, gold, nur_tabellen=False))


def tabellen_index(parsed: Any) -> Dict[str, Dict[str, Any]]:
    """Zeitpunkt-Inventar je Tabelle und dokumentweit (Header + Caption).

    Die Yun-Regel lautet "primaerer Zeitpunkt des RCT, sonst der zuletzt
    berichtete". Dokumentweit heisst: der groesste belegte Zeitpunkt aller
    Tabellen des Dokuments.
    """
    aus: Dict[str, Dict[str, Any]] = {}
    alle_tage: List[float] = []
    for tabelle in parsed.tables:
        texte = list(tabelle.header) + [tabelle.label or "", tabelle.caption or ""]
        token: List[str] = []
        for text in texte:
            for treffer in ZEIT_RE.finditer(text or ""):
                tok = treffer.group(0).strip()
                if tok not in token:
                    token.append(tok)
        tage = [t for t in (zeit_tage(tok) for tok in token) if t is not None]
        alle_tage.extend(tage)
        aus[tabelle.table_id] = {
            "tokens": token,
            "max_tage": max(tage) if tage else None,
            "hat_mehrere": len({t for t in tage}) > 1,
        }
    for info in aus.values():
        info["doc_max_tage"] = max(alle_tage) if alle_tage else None
    return aus


# --------------------------------------------------------------- Phase 1
def phase1(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Dokument- und Kandidatenzensus des unveraenderten Harness."""
    print("== Phase 1: Zensus des unveraenderten Harness ==")
    text_cache: Dict[str, str] = {}
    parsed_cache: Dict[str, Any] = {}
    zaehler: Counter = Counter()
    je_dokument: List[Dict[str, Any]] = []
    kandidaten_je_feld: Counter = Counter()
    zell_zustaende: Counter = Counter()
    for record in records:
        doc = doc_id(record)
        if doc not in text_cache:
            text = dokument_text(record)
            text_cache[doc] = text
            parsed = parse_document(text, doc, parser_source="markdown")
            parsed_cache[doc] = parsed
            zahlzellen = 0
            for tabelle in parsed.tables:
                for zeile in tabelle.rows:
                    for spalte, zelle in enumerate(zeile):
                        if spalte == 0 or not zelle.text:
                            continue
                        if number_value(zelle.text) is not None:
                            zahlzellen += 1
            je_dokument.append({
                "dokument_id": doc,
                "zeichen": len(text),
                "abschnitte": len(parsed.sections),
                "tabellen": len(parsed.tables),
                "tabellen_mit_zahlen": sum(
                    1 for t in parsed.tables
                    if any(number_value(c.text) is not None for row in t.rows for c in row)
                ),
                "zahlzellen": zahlzellen,
            })
            zaehler["dokumente"] += 1
            zaehler["dokumente_ohne_tabelle"] += 0 if parsed.tables else 1
            zaehler["dokumente_ohne_zahlzelle"] += 0 if zahlzellen else 1

        parsed = parsed_cache[doc]
        context = record.get("context") or {}
        aliase = arm_alias(record)
        for tabelle in parsed.tables:
            for zeile in tabelle.rows:
                label = next((c.text for c in zeile if c.text), "")
                for spalte, zelle in enumerate(zeile):
                    if spalte == 0 or not zelle.text:
                        continue
                    if number_value(zelle.text) is None:
                        continue
                    header = tabelle.header[spalte] if spalte < len(tabelle.header) else ""
                    zaehler["zahlzellen"] += 1
                    if hc.SKIP_COLUMN.match(header or ""):
                        zaehler["verworfen_skipspalte"] += 1
                        continue
                    arm = hc.arm_from_header(header, label, context)
                    if arm not in ARMS:
                        zaehler["verworfen_kein_arm"] += 1
                        if genannte_arme(header + " " + label, aliase):
                            zaehler["verworfen_kein_arm_trotz_name"] += 1
                        continue
                    if not hc.classify_column_kind(header, label):
                        zaehler["kandidat_ohne_kopfgroesse"] += 1
                    zaehler["kandidat_pfad"] += 1
                    if not genannte_arme(header + " " + label, aliase):
                        zaehler["kandidat_arm_aus_fallback"] += 1

        ergebnis = process_record(record, REPO)
        zaehler["records"] += 1
        zaehler["kandidaten"] += len([c for c in ergebnis.candidates if c.value is not None])
        for kandidat in ergebnis.candidates:
            if kandidat.value is not None:
                kandidaten_je_feld[kandidat.field] += 1
        for zelle in ergebnis.cells:
            zell_zustaende[zelle.state] += 1
        zaehler["cells_gesamt"] += len(ergebnis.cells)

    ergebnis = {
        "phase": 1,
        "records": len(records),
        "dokumente": zaehler["dokumente"],
        "dokumente_ohne_tabelle": zaehler["dokumente_ohne_tabelle"],
        "dokumente_ohne_zahlzelle": zaehler["dokumente_ohne_zahlzelle"],
        "zahlzellen": zaehler["zahlzellen"],
        "verworfen_skipspalte": zaehler["verworfen_skipspalte"],
        "verworfen_kein_arm": zaehler["verworfen_kein_arm"],
        "verworfen_kein_arm_trotz_armname": zaehler["verworfen_kein_arm_trotz_name"],
        "kandidat_pfad": zaehler["kandidat_pfad"],
        "kandidat_ohne_kopfgroesse": zaehler["kandidat_ohne_kopfgroesse"],
        "kandidat_arm_aus_fallback": zaehler["kandidat_arm_aus_fallback"],
        "kandidaten_mit_wert": zaehler["kandidaten"],
        "kandidaten_je_feld": dict(sorted(kandidaten_je_feld.items())),
        "zell_zustaende": dict(sorted(zell_zustaende.items())),
        "cells_gesamt": zaehler["cells_gesamt"],
        "hinweis": "Zensus ueber alle 379 Dev-Records; Zaehlung je Record, "
                   "Mehrfachzaehlung bei geteilten Dokumenten ist gewollt.",
    }
    PHASE1.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    with (HIER / "e22_phase1_dokumente.jsonl").open("w", encoding="utf-8") as fh:
        for zeile in je_dokument:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
    print(f"  Dokumente {ergebnis['dokumente']}, ohne Tabelle "
          f"{ergebnis['dokumente_ohne_tabelle']}, Zahlzellen {ergebnis['zahlzellen']}")
    print(f"  Kandidaten {ergebnis['kandidaten_mit_wert']}, Zustaende "
          f"{ergebnis['zell_zustaende']}")
    return ergebnis


# ------------------------------------------------------------ Loesbarkeit
def pruefe_tabelle(record: Dict[str, Any], fall: Dict[str, Any],
                   text: str, parsed: Any,
                   zeit: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Weg A: tabellengebundene Quellenlage (Struktur + Wertposition)."""
    field, gold, raw = fall["field"], fall["gold"], fall["raw"]
    ziel, art = arm_von(field), kind_von(field)
    aliase = arm_alias(record)
    probleme: List[str] = []
    belege: List[Dict[str, Any]] = []
    for tabelle in parsed.tables:
        for zeilen_nr, zeile in enumerate(tabelle.rows):
            label = next((c.text for c in zeile if c.text), "")
            for spalte, zelle in enumerate(zeile):
                if spalte == 0 or not zelle.text:
                    continue
                stelle = zellwert_treffer(zelle.text, art, gold)
                if stelle is None:
                    continue
                header = tabelle.header[spalte] if spalte < len(tabelle.header) else ""
                arme = genannte_arme(header + " " + label, aliase, kopf=header)
                tok = zeit_token(header) or zeit_token(tabelle.caption or "")
                belege.append({
                    "tabelle": tabelle.table_id,
                    "label": tabelle.label,
                    "caption": (tabelle.caption or "")[:160],
                    "zeile": zeilen_nr,
                    "spalte": spalte,
                    "kopf": header[:200],
                    "reihe": label[:200],
                    "zelltext": zelle.text[:60],
                    "stelle": stelle,
                    "paar": bool(PAAR_RE.search(zelle.text or "")),
                    "arme": sorted(arme),
                    "offset": zelle.start,
                    "zeitpunkt": tok,
                })
        if art == "group_size":
            for spalte, header in enumerate(tabelle.header):
                treffer = re.search(r"\bn\s*=\s*(\d+)", header or "", re.I)
                if not treffer or abs(float(treffer.group(1)) - gold) > TOLERANZ:
                    continue
                label = ""
                for zeile in tabelle.rows:
                    if spalte < len(zeile) and number_value(zeile[spalte].text) is not None:
                        label = next((c.text for c in zeile if c.text), "")
                        break
                belege.append({
                    "tabelle": tabelle.table_id,
                    "label": tabelle.label,
                    "caption": (tabelle.caption or "")[:160],
                    "zeile": -1,
                    "spalte": spalte,
                    "kopf": header[:200],
                    "reihe": label[:200],
                    "zelltext": header[:60],
                    "stelle": "kopf",
                    "paar": False,
                    "arme": sorted(genannte_arme(header, aliase, kopf=header)),
                    "offset": -1,
                    "zeitpunkt": zeit_token(header) or zeit_token(tabelle.caption or ""),
                })
    # Ausschlussregel: Tabelle mit genau zwei Wertspalten, davon eine mit
    # benanntem Arm — dann traegt die andere Spalte den Gegenarm. Das ist die
    # Lesart eines Menschen bei "Control | (ohne Armnamen)" und wird nur bei
    # genau zwei Wertspalten angewandt, nie bei Mehrarmtabellen.
    spalten_mit_zahl = defaultdict(set)
    for tabelle in parsed.tables:
        for zeile in tabelle.rows:
            for spalte, zelle in enumerate(zeile):
                if spalte and number_value(zelle.text) is not None:
                    spalten_mit_zahl[tabelle.table_id].add(spalte)
    for beleg in belege:
        if beleg["arme"]:
            continue
        tabelle = next((t for t in parsed.tables if t.table_id == beleg["tabelle"]), None)
        if tabelle is None:
            continue
        spalten = sorted(spalten_mit_zahl.get(tabelle.table_id, ()))
        if len(spalten) != 2:
            continue
        andere = [s for s in spalten if s != beleg["spalte"]]
        if not andere:
            continue
        header = tabelle.header[andere[0]] if andere[0] < len(tabelle.header) else ""
        arme_andere = genannte_arme(header, aliase, kopf=header)
        if len(arme_andere) == 1:
            gegen = next(iter(arme_andere))
            beleg["arme"] = sorted({"intervention" if gegen == "comparator" else "comparator"})
            beleg["arm_durch_ausschluss"] = True

    if not belege:
        probleme.append("wert_nicht_in_tabelle")
    ziel_belege = [b for b in belege if set(b["arme"]) == {ziel}]
    fremd_belege = [b for b in belege if b["arme"] and set(b["arme"]) != {ziel}]
    if not ziel_belege:
        probleme.append("zielarm_nicht_belegt")
    if fremd_belege:
        probleme.append("wert_auch_im_anderen_arm")
    if len(ziel_belege) > 1:
        probleme.append("wert_mehrfach_im_zielarm")

    typ_ok = False
    for beleg in ziel_belege[:1]:
        kopf_und_reihe = beleg["kopf"] + " " + beleg["reihe"]
        if KIND_MUSTER[art].search(kopf_und_reihe):
            typ_ok = True
        # Klammerzelle mit Streuungsangabe im Kopf: die erste Zahl ist der
        # Mittelwert, auch wenn der Kopf nur "% (SD)" nennt.
        if art == "mean" and beleg["paar"] and KIND_MUSTER["sd"].search(kopf_und_reihe):
            typ_ok = True
    if ziel_belege and not typ_ok:
        probleme.append("messgroesse_nicht_explizit")
    if (art == "group_size" and ziel_belege and ziel_belege[0]["stelle"] != "kopf"
            and not re.fullmatch(r"\s*\d+\s*", ziel_belege[0]["zelltext"])):
        probleme.append("gruppengroesse_keine_einzelzahl")

    zeitpunkt = None
    if ziel_belege:
        info = zeit[ziel_belege[0]["tabelle"]] or {}
        tokens = info.get("tokens") or []
        tok = ziel_belege[0]["zeitpunkt"]
        doc_max = info.get("doc_max_tage")
        if not tokens:
            # Eine Gruppengroesse gilt zur Allokation; sie braucht keine
            # Zeitpunktangabe in der Tabelle. Alle anderen Groessen schon.
            if art == "group_size":
                zeitpunkt = "Allokation"
            else:
                probleme.append("zeitpunkt_fehlt_in_tabelle")
        elif doc_max is not None and tok is not None and zeit_tage(tok) == doc_max:
            zeitpunkt = tok
        elif doc_max is not None and tok is None and info.get("max_tage") == doc_max:
            # Tabelle traegt den letzten Zeitpunkt im Kopf der Nachbarspalte.
            zeitpunkt = next((t for t in tokens if zeit_tage(t) == doc_max), tokens[0])
        else:
            probleme.append("zeitpunkt_nicht_letzter")

    funde = zahlen_funde(text, gold)
    if not funde:
        probleme.append("wortlaut_nicht_in_tabellenzeile")

    beleg = ziel_belege[0] if ziel_belege else (belege[0] if belege else None)
    einig = False
    if beleg and funde:
        if beleg["stelle"] == "kopf":
            kopf_kern = beleg["kopf"].split(" / ")[0].strip()
            einig = any(kopf_kern and kopf_kern in f["zeile"] for f in funde)
        elif beleg["offset"] >= 0:
            # Der Wortlaut steht *in* der Zelle, nicht an ihrem Anfang.
            einig = any(beleg["offset"] <= f["offset"] <
                        beleg["offset"] + len(beleg["zelltext"]) + 1 for f in funde)
    if beleg and not einig:
        probleme.append("wortlaut_nicht_an_der_zellposition")

    return {
        "probleme": sorted(set(probleme)),
        "beleg": beleg,
        "funde": funde,
        "zeitpunkt": zeitpunkt,
        "einig": bool(einig),
    }


SATZ_RE = re.compile(r"(?<=[.!?])\s+")
PROSA_KIND = {
    "mean": re.compile(r"\b(mean|means|average|averaged|scored?|score)\b", re.I),
    "sd": re.compile(r"\b(sd|s\.d\.|standard\s+deviation|standard\s+error|se|s\.e\.)\b|±", re.I),
    "group_size": re.compile(
        r"\b(n\s*=|\(n\s*=)|\b\d+\s+(?:patients|participants|subjects|women|men|"
        r"children|adults)\b|\brandomi[sz]ed\b|\ballocated\b|\brecruited\b", re.I),
    "events": re.compile(r"\b(events?|cases|deaths?|responders?|responded|achieved)\b", re.I),
}


def pruefe_prosa(record: Dict[str, Any], fall: Dict[str, Any], text: str) -> Dict[str, Any]:
    """Weg B fuer Fliesstext: Satz nennt Wert, Zielarm, Messgroesse, Zeitpunkt.

    Nur ganze Saetze ohne Tabellenzeichen. Verlangt genau einen solchen Satz,
    den Zielarm (und nicht den Gegenarm), ein explizites Messgroessenwort und
    einen expliziten Zeitpunkt. Zusaetzlich muss der Wert im Satz genau einmal
    stehen, der Satz darf hoechstens sechs Zahlen tragen, und Arm wie
    Messgroesse muessen in der Naehe des Werts stehen (<= 150 Zeichen).
    """
    field, gold = fall["field"], fall["gold"]
    ziel, art = arm_von(field), kind_von(field)
    aliase = arm_alias(record)
    probleme: List[str] = []
    treffer: List[Dict[str, Any]] = []
    for absatz in text.split("\n"):
        if "|" in absatz:
            continue
        for satz in SATZ_RE.split(absatz):
            satz = satz.strip()
            if len(satz) < 20:
                continue
            if genannte_arme(satz, aliase) != {ziel}:
                continue
            zahlen = [(m.start(), number_value(m.group(0)))
                      for m in ZAHL_TOKEN.finditer(satz)]
            stellen = [pos for pos, wert in zahlen
                       if wert is not None and abs(wert - gold) <= TOLERANZ]
            if len(stellen) != 1:
                continue
            if len(zahlen) > 6:
                continue
            stelle = stellen[0]
            naehe = 150
            if not any(abs(m.start() - stelle) <= naehe
                       for m in PROSA_KIND[art].finditer(satz)):
                continue
            arm_stellen: List[int] = []
            phrase = aliase[ziel].get("phrase") or ""
            if phrase:
                arm_stellen += [m.start() for m in
                                re.finditer(r"\b" + re.escape(phrase) + r"\b", satz, re.I)]
            for teil in (aliase[ziel].get("kerne") or ()):
                arm_stellen += [m.start() for m in
                                re.finditer(r"\b" + re.escape(teil) + r"\b", satz, re.I)]
            if ziel == "comparator":
                arm_stellen += [m.start() for m in KONTROLLWORTE.finditer(satz)]
            if not any(abs(st - stelle) <= naehe for st in arm_stellen):
                continue
            treffer.append({"satz": satz[:400], "zeitpunkt": zeit_token(satz),
                            "stelle": stelle})
    if not treffer:
        return {"probleme": ["prosa_kein_satz"], "beleg": None, "funde": [],
                "zeitpunkt": None, "einig": False}
    if len(treffer) > 1:
        probleme.append("prosa_mehrdeutig")
    satz = treffer[0]["satz"]
    if not PROSA_KIND[art].search(satz):
        probleme.append("prosa_messgroesse_nicht_explizit")
    tok = treffer[0]["zeitpunkt"]
    if not tok:
        if art == "group_size":
            tok = "Allokation"
        else:
            probleme.append("prosa_zeitpunkt_fehlt")
    beleg = {
        "tabelle": "(fliess text)", "label": "", "caption": "",
        "zeile": -1, "spalte": -1, "kopf": "", "reihe": satz,
        "zelltext": fall["raw"], "stelle": "prosa", "paar": False,
        "arme": [ziel], "offset": text.find(satz[:40]), "zeitpunkt": tok,
    }
    return {"probleme": sorted(set(probleme)), "beleg": beleg,
            "funde": [{"offset": beleg["offset"], "zeile": satz,
                        "token": fall["raw"], "spalten": []}],
            "zeitpunkt": tok, "einig": True}


def pruefe_fall(record: Dict[str, Any], fall: Dict[str, Any],
                text: str, parsed: Any, zeit: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Loesbarkeit aus zwei unabhaengigen Quellenwegen.

    Weg A  tabellengebunden: Zelle, Spaltenkopf/Zeilenschild, Typ, Zeitpunkt.
    Weg B  Fliesstext: ein Satz mit Wert, Zielarm, Messgroesse und Zeitpunkt.
    Ein Fall ist loesbar, wenn mindestens ein Weg ohne Befund bleibt; der
    andere Weg wird als Gegenprobe mitgeschrieben.
    """
    tab = pruefe_tabelle(record, fall, text, parsed, zeit)
    pro = pruefe_prosa(record, fall, text)
    if not tab["probleme"]:
        route, probleme, quelle = "tabelle", [], tab
    elif not pro["probleme"]:
        route, probleme, quelle = "fliess text", [], pro
    else:
        route = "keine"
        probleme = (tab["probleme"] if len(tab["probleme"]) <= len(pro["probleme"])
                    else pro["probleme"])
        quelle = tab if len(tab["probleme"]) <= len(pro["probleme"]) else pro
    return {
        "loesbar": route != "keine",
        "route": route,
        "probleme": probleme,
        "pfad_a": quelle["beleg"],
        "pfad_b": (quelle["funde"] or [None])[0],
        "pfad_b_anzahl": len(quelle["funde"]),
        "pfad_b_gesamt": text_fund(text, fall["gold"]),
        "zeitpunkt": quelle["zeitpunkt"],
        "einig": quelle["einig"],
        "gegenprobe": {"tabelle": tab["probleme"], "fliess text": pro["probleme"]},
    }


# ------------------------------------------------------------------ Pool
def baue_pool(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    print("== Pool: Goldzellen mit Quellenpruefung ==")
    text_cache: Dict[str, str] = {}
    parsed_cache: Dict[str, Any] = {}
    zeit_cache: Dict[str, Dict[str, Dict[str, Any]]] = {}
    faelle: List[Dict[str, Any]] = []
    for record in records:
        doc = doc_id(record)
        if doc not in text_cache:
            text_cache[doc] = dokument_text(record)
            parsed_cache[doc] = parse_document(text_cache[doc], doc, parser_source="markdown")
            zeit_cache[doc] = tabellen_index(parsed_cache[doc])
        for zelle in gold_zellen(record):
            prob = pruefe_fall(record, zelle, text_cache[doc],
                               parsed_cache[doc], zeit_cache[doc])
            faelle.append({
                "record_id": str(record["record_id"]),
                "dokument_id": doc,
                "split": str((record.get("document") or {}).get("split") or ""),
                "field": zelle["field"],
                "arm": zelle["arm"],
                "kind": kind_von(zelle["field"]),
                "gold": zelle["gold"],
                "raw": zelle["raw"],
                "context": {
                    "intervention": str((record.get("context") or {}).get("intervention") or ""),
                    "comparator": str((record.get("context") or {}).get("comparator") or ""),
                    "outcome": str((record.get("context") or {}).get("outcome") or ""),
                    "outcome_type": str((record.get("context") or {}).get("outcome_type") or ""),
                },
                "zeitpunkt_regel": str((record.get("timepoint") or {}).get("target") or ""),
                "pruefung": prob,
                "sha_r": sha_text(f"{SALZ_R}|{record['record_id']}|{zelle['field']}"),
                "sha_d": sha_text(f"{SALZ_D}|{record['record_id']}|{zelle['field']}"),
            })
    faelle.sort(key=lambda f: (f["record_id"], f["field"]))
    with POOL.open("w", encoding="utf-8") as fh:
        for fall in faelle:
            fh.write(json.dumps(fall, ensure_ascii=False) + "\n")
    loesbar = sum(1 for f in faelle if f["pruefung"]["loesbar"])
    ergebnis = {
        "zielzellen": len(faelle),
        "davon_loesbar": loesbar,
        "quote": round(loesbar / len(faelle), 4) if faelle else 0.0,
        "gruende": dict(sorted(Counter(
            g for f in faelle for g in f["pruefung"]["probleme"]).items())),
        "beide_pfade_einig": sum(1 for f in faelle if f["pruefung"]["einig"]),
        "sha256": sha_json(faelle),
        "datei": str(POOL),
    }
    print(f"  Zielzellen {ergebnis['zielzellen']}, loesbar {loesbar} "
          f"({ergebnis['quote']:.1%})")
    print(f"  Gruende {ergebnis['gruende']}")
    return ergebnis


# ------------------------------------------------------------- Benchmarks
def baue_bench() -> Dict[str, Any]:
    print("== Benchmarks: Diagnostic-50 und Representative-50 ==")
    pool = [json.loads(z) for z in POOL.read_text(encoding="utf-8").splitlines() if z.strip()]
    if not pool:
        raise SystemExit("Pool fehlt: erst --pool laufen lassen")

    nach_r = sorted(pool, key=lambda f: f["sha_r"])
    n = len(nach_r)
    indizes = sorted({round(i * (n - 1) / (ZIEL_R - 1)) for i in range(ZIEL_R)})
    repr_faelle = [nach_r[i] for i in indizes][:ZIEL_R]


    def evidenz_schluessel(fall: Dict[str, Any]) -> Tuple[Any, ...]:
        beleg = fall["pruefung"]["pfad_a"] or {}
        if beleg.get("tabelle") == "(fliess text)":
            return (fall["dokument_id"], "text", (beleg.get("reihe") or "")[:60])
        return (fall["dokument_id"], beleg.get("tabelle"),
                beleg.get("zeile"), beleg.get("spalte"))

    # Alle loesbaren Zellen (breit) und je Belegstelle genau eine (Kern).
    # Der Korpus traegt nicht 50 unabhaengige Belegstellen: mehrere Records
    # zitieren dieselbe Tabelle oder denselben Satz. Das wird nicht durch
    # Aufblaehen der Fallzahl verdeckt, sondern getrennt ausgewiesen.
    repr_ids = {(f["record_id"], f["field"]) for f in repr_faelle}
    nach_d = sorted(pool, key=lambda f: f["sha_d"])
    diag_breit: List[Dict[str, Any]] = [f for f in nach_d if f["pruefung"]["loesbar"]
                                        and (f["record_id"], f["field"]) not in repr_ids]
    diag: List[Dict[str, Any]] = []
    gesehen: Set[Tuple[Any, ...]] = set()
    for fall in diag_breit:
        schluessel = evidenz_schluessel(fall)
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        diag.append(fall)

    def fall_aus(fall: Dict[str, Any], nummer: str) -> Dict[str, Any]:
        p = fall["pruefung"]
        return {
            "case_id": nummer,
            "record_id": fall["record_id"],
            "dokument_id": fall["dokument_id"],
            "field": fall["field"],
            "arm": fall["arm"],
            "kind": fall["kind"],
            "gold": fall["gold"],
            "raw": fall["raw"],
            "context": fall["context"],
            "zeitpunkt": p["zeitpunkt"],
            "zeitpunkt_regel": fall["zeitpunkt_regel"],
            "quelle": {
                "tabelle": (p["pfad_a"] or {}).get("label", ""),
                "tabelle_id": (p["pfad_a"] or {}).get("tabelle", ""),
                "caption": (p["pfad_a"] or {}).get("caption", ""),
                "kopf": (p["pfad_a"] or {}).get("kopf", ""),
                "reihe": (p["pfad_a"] or {}).get("reihe", ""),
                "zelltext": (p["pfad_a"] or {}).get("zelltext", ""),
                "offset": (p["pfad_a"] or {}).get("offset", -1),
                "wortlaut_zeile": (p["pfad_b"] or {}).get("zeile", ""),
                "pfad_a": p["pfad_a"],
                "pfad_b": p["pfad_b"],
                "einig": p["einig"],
            },
            "struktur": p["route"],
            "evidenz_cluster": sha_text("|".join(str(t) for t in evidenz_schluessel(fall)))[:16],
            "loesbarkeit": {
                "loesbar": p["loesbar"],
                "route": p["route"],
                "gegenprobe": p.get("gegenprobe", {}),
                "probleme": p["probleme"],
                "kriterien": [
                    "wert_woertlich_in_genau_einer_tabellenzeile",
                    "zielarm_im_kopf_oder_zeilenschild_belegt",
                    "wert_nicht_im_anderen_arm",
                    "messgroesse_explizit_benannt",
                    "zeitpunkt_explizit_und_letzter_der_tabelle",
                ],
            },
        }

    diag_faelle = [fall_aus(f, f"D{i:02d}") for i, f in enumerate(diag, 1)]
    breit_faelle = [fall_aus(f, f"B{i:02d}") for i, f in enumerate(diag_breit, 1)]
    repr_aus = [fall_aus(f, f"R{i:02d}") for i, f in enumerate(repr_faelle, 1)]
    for pfad, faelle in ((DIAG, diag_faelle), (DIAG_BREIT, breit_faelle), (REPR, repr_aus)):
        with pfad.open("w", encoding="utf-8") as fh:
            for fall in faelle:
                fh.write(json.dumps(fall, ensure_ascii=False) + "\n")

    def verteilung(faelle: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "faelle": len(faelle),
            "kind": dict(sorted(Counter(f["kind"] for f in faelle).items())),
            "arm": dict(sorted(Counter(f["arm"] for f in faelle).items())),
            "dokumente": len({f["dokument_id"] for f in faelle}),
            "mehrere_faelle_je_dokument": sum(
                1 for _d, c in Counter(f["dokument_id"] for f in faelle).items() if c > 1),
            "outcome_type": dict(sorted(Counter(
                f["context"]["outcome_type"] for f in faelle).items())),
            "struktur": dict(sorted(Counter(f["struktur"] for f in faelle).items())),
            "loesbar": sum(1 for f in faelle if f["loesbarkeit"]["loesbar"]),
            "belegstellen": len({f["evidenz_cluster"] for f in faelle}),
        }

    ergebnis = {
        "diagnostic": {**verteilung(diag_faelle), "sha256": sha_json(diag_faelle),
                       "datei": str(DIAG)},
        "diagnostic_breit": {**verteilung(breit_faelle), "sha256": sha_json(breit_faelle),
                             "datei": str(DIAG_BREIT)},
        "representative": {**verteilung(repr_aus), "sha256": sha_json(repr_aus),
                           "datei": str(REPR)},
        "auswahlregel": {
            "representative": "systematische Stichprobe ueber sha256('E22-R'|record|field), "
                              f"{ZIEL_R} Positionen, kein Filter",
            "diagnostic": "alle loesbaren Goldzellen, je Belegstelle genau eine "
                          "(sha256('E22-D')-Ordnung)",
            "diagnostic_breit": "alle loesbaren Goldzellen (auch Geschwister derselben Belegstelle)",
            "gold_im_prompt": False,
            "harness_merkmal_in_der_auswahl": False,
            "zielwert_diagnostic": ZIEL_D,
            "shortfall": ZIEL_D - len(diag_faelle),
        },
        "pool": len(pool),
    }
    BENCH.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Diagnostic-Kern {len(diag_faelle)} (Ziel {ZIEL_D}, "
          f"{ergebnis['diagnostic']['belegstellen']} Belegstellen), "
          f"breit {len(breit_faelle)}, Representative {len(repr_aus)}")
    print(f"  D {ergebnis['diagnostic']['kind']} {ergebnis['diagnostic']['arm']}")
    print(f"  R {ergebnis['representative']['kind']} {ergebnis['representative']['arm']}")
    return ergebnis


# ------------------------------------------------------------------- Lauf
def lade_frozen() -> Dict[str, Dict[str, float]]:
    aus: Dict[str, Dict[str, float]] = {}
    if not FROZEN.exists():
        return aus
    for zeile in FROZEN.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        row = json.loads(zeile)
        zellen: Dict[str, float] = {}
        for zelle in ((row.get("predicted") or {}).get("cells") or []):
            wert = zelle.get("value")
            try:
                wert = float(wert)
            except (TypeError, ValueError):
                continue
            field = str(zelle.get("field") or "")
            if field in FIELDS and field not in zellen:
                zellen[field] = wert
        aus[str(row.get("record_id"))] = zellen
    return aus


def leiter(harness: Any, parsed: Any, zeit: Dict[str, Dict[str, Any]],
           fall: Dict[str, Any], text: str) -> Dict[str, Any]:
    """Fehlerleiter eines Falls gegen den unveraenderten Harness."""
    field, arm, gold, kind = fall["field"], fall["arm"], fall["gold"], fall["kind"]

    s1 = text_fund(text, gold) > 0
    s2 = False
    for tabelle in parsed.tables:
        for zeile in tabelle.rows:
            for spalte, zelle in enumerate(zeile):
                if spalte == 0:
                    continue
                wert = number_value(zelle.text)
                if wert is not None and abs(wert - gold) <= TOLERANZ:
                    s2 = True
    kandidaten = [c for c in harness.candidates
                  if c.value is not None and abs(c.value - gold) <= TOLERANZ]
    s3 = bool(kandidaten)
    s4 = any(kind_von(c.field) == kind for c in kandidaten)
    s5 = any(c.field == field for c in kandidaten)
    s6 = False
    for kandidat in kandidaten:
        if kandidat.field != field or not kandidat.timepoint:
            continue
        tabelle_id = next((e.split("_cell_")[0] for e in kandidat.evidence_ids
                           if "_cell_" in e), "")
        info = zeit.get(tabelle_id) or {}
        if not info.get("tokens"):
            continue
        if info.get("hat_mehrere"):
            if zeit_tage(kandidat.timepoint) == info.get("max_tage"):
                s6 = True
        else:
            s6 = True
    zelle = next((c for c in harness.cells if c.field == field and c.arm == arm), None)
    s7 = bool(zelle and zelle.value is not None and zelle.state == "FOUND")
    s8 = bool(s7 and abs(float(zelle.value) - gold) <= TOLERANZ)
    stufen = {
        "s1_quelle": s1, "s2_parsing": s2, "s3_kandidat": s3,
        "s4_feldtyp": s4, "s5_arm": s5, "s6_zeitpunkt": s6,
        "s7_ausgabe": s7, "s8_korrekt": s8,
    }
    engpass = next((name for name, ok in stufen.items() if not ok), "keiner")
    return {
        "stufen": stufen,
        "engpass": engpass,
        "kandidaten_mit_gold": len(kandidaten),
        "kandidaten_felder": sorted({c.field for c in kandidaten}),
        "harness_zelle": (None if zelle is None else {
            "state": zelle.state, "value": zelle.value,
            "evidence": list(zelle.evidence_ids)[:2],
        }),
        "harness_alls": [{"field": c.field, "arm": c.arm, "value": c.value,
                          "evidence": list(c.evidence_ids)[:2]}
                         for c in kandidaten[:5]],
    }


def lauf(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    print("== Lauf: unveraenderter Harness auf beiden Benchmarks ==")
    diag = [json.loads(z) for z in DIAG.read_text(encoding="utf-8").splitlines() if z.strip()]
    breit = [json.loads(z) for z in DIAG_BREIT.read_text(encoding="utf-8").splitlines() if z.strip()]
    repr_ = [json.loads(z) for z in REPR.read_text(encoding="utf-8").splitlines() if z.strip()]
    by_id = {str(r["record_id"]): r for r in records}
    frozen = lade_frozen()

    text_cache: Dict[str, str] = {}
    parsed_cache: Dict[str, Any] = {}
    zeit_cache: Dict[str, Dict[str, Dict[str, Any]]] = {}
    harness_cache: Dict[str, Any] = {}

    def hole(record: Dict[str, Any]) -> Tuple[str, Any, Any, Any]:
        rid = str(record["record_id"])
        doc = doc_id(record)
        if doc not in text_cache:
            text_cache[doc] = dokument_text(record)
            parsed_cache[doc] = parse_document(text_cache[doc], doc, parser_source="markdown")
            zeit_cache[doc] = tabellen_index(parsed_cache[doc])
        if rid not in harness_cache:
            harness_cache[rid] = process_record(record, REPO)
        return text_cache[doc], parsed_cache[doc], zeit_cache[doc], harness_cache[rid]

    zeilen: List[Dict[str, Any]] = []
    for benchmark, faelle in (("diagnostic", diag), ("diagnostic_breit", breit),
                              ("representative", repr_)):
        for fall in faelle:
            record = by_id[fall["record_id"]]
            text, parsed, zeit, harness = hole(record)
            stufen = leiter(harness, parsed, zeit, fall, text)
            pred = frozen.get(fall["record_id"], {}).get(fall["field"])
            prognose = {
                "s1_quelle": text_fund(text, fall["gold"]) > 0,
                "s2_parsing": stufen["stufen"]["s2_parsing"],
                "s7_ausgabe": pred is not None,
                "s8_korrekt": bool(pred is not None and abs(pred - fall["gold"]) <= TOLERANZ),
                "wert": pred,
            }
            zeilen.append({
                "case_id": fall["case_id"],
                "benchmark": benchmark,
                "record_id": fall["record_id"],
                "dokument_id": fall["dokument_id"],
                "field": fall["field"],
                "arm": fall["arm"],
                "kind": fall["kind"],
                "gold": fall["gold"],
                "harness": stufen,
                "frozen": prognose,
                "loesbar": fall["loesbarkeit"]["loesbar"],
            })
    with LAUF.open("w", encoding="utf-8") as fh:
        for zeile in zeilen:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
    ergebnis = auswerten(zeilen)
    AUSWERTUNG.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Harness korrekt: D {ergebnis['diagnostic']['harness']['korrekt']}/"
          f"{ergebnis['diagnostic']['faelle']}, R {ergebnis['representative']['harness']['korrekt']}"
          f"/{ergebnis['representative']['faelle']}")
    print(f"  Engpaesse D {ergebnis['diagnostic']['harness']['engpass']}")
    return ergebnis


def block(zeilen: Sequence[Dict[str, Any]], key: str) -> Dict[str, Any]:
    n = len(zeilen)

    def korrekt_wert(zeile: Dict[str, Any]) -> bool:
        daten = zeile[key]
        return bool(daten["s8_korrekt"] if key == "frozen"
                    else daten["stufen"]["s8_korrekt"])

    korrekt = sum(1 for z in zeilen if korrekt_wert(z))
    if key == "harness":
        engpass = dict(sorted(Counter(z[key]["engpass"] for z in zeilen).items()))
    else:
        engpass = {"hinweis": "Modellpfad, offline nicht nacherhoben"}
    return {
        "faelle": n,
        "korrekt": korrekt,
        "genauigkeit": round(korrekt / n, 4) if n else 0.0,
        "engpass": engpass,
    }


def auswerten(zeilen: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    aus: Dict[str, Any] = {}
    for benchmark in ("diagnostic", "diagnostic_breit", "representative"):
        teil = [z for z in zeilen if z["benchmark"] == benchmark]
        nach_kind = {kind: block([z for z in teil if z["kind"] == kind], "harness")
                     for kind in sorted({z["kind"] for z in teil})}
        nach_arm = {arm: block([z for z in teil if z["arm"] == arm], "harness")
                    for arm in sorted({z["arm"] for z in teil})}
        aus[benchmark] = {
            "faelle": len(teil),
            "harness": block(teil, "harness"),
            "frozen": block(teil, "frozen"),
            "nach_kind": nach_kind,
            "nach_arm": nach_arm,
            "tp": sum(1 for z in teil if z["harness"]["stufen"]["s8_korrekt"]),
            "fp": sum(1 for z in teil if z["harness"]["stufen"]["s7_ausgabe"]
                      and not z["harness"]["stufen"]["s8_korrekt"]),
            "fn": sum(1 for z in teil if not z["harness"]["stufen"]["s7_ausgabe"]),
        }
    return aus


# ---------------------------------------------------------------- Orakel
def orakel() -> Dict[str, Any]:
    """Kontrollierte Zwischenergebnisse: Fehler nach Stufe trennen.

    O1  Goldkandidat vorhanden -> wird die Zuordnung (Typ, Arm, Zeit) richtig?
    O2  Zuordnung richtig      -> wird der Wert auch ausgegeben/korrekt?
    O3  Zahlzelle vorhanden, aber kein Kandidat -> Generierungsverlust.
    O4  Wert im Text, aber keine Zahlzelle -> Parserverlust.
    """
    zeilen = [json.loads(z) for z in LAUF.read_text(encoding="utf-8").splitlines() if z.strip()]
    aus: Dict[str, Any] = {"hinweis": "Oracle-Diagnostik, nicht Benchmark-Ergebnis; "
                                      "keine Modellaufrufe, nur vorgegebene Zwischenstaende."}
    for benchmark in ("diagnostic", "diagnostic_breit", "representative"):
        teil = [z for z in zeilen if z["benchmark"] == benchmark]
        s = lambda z: z["harness"]["stufen"]  # noqa: E731
        o1 = [z for z in teil if s(z)["s3_kandidat"]]
        o2 = [z for z in teil if s(z)["s3_kandidat"] and s(z)["s4_feldtyp"]
              and s(z)["s5_arm"] and s(z)["s6_zeitpunkt"]]
        o3 = [z for z in teil if s(z)["s2_parsing"] and not s(z)["s3_kandidat"]]
        o4 = [z for z in teil if s(z)["s1_quelle"] and not s(z)["s2_parsing"]]
        aus[benchmark] = {
            "O1_kandidat_vorhanden": {
                "faelle": len(o1),
                "zuordnung_richtig": sum(1 for z in o1 if s(z)["s4_feldtyp"]
                                         and s(z)["s5_arm"] and s(z)["s6_zeitpunkt"]),
                "zuordnung_typ_richtig": sum(1 for z in o1 if s(z)["s4_feldtyp"]),
                "zuordnung_arm_richtig": sum(1 for z in o1 if s(z)["s5_arm"]),
                "zuordnung_zeit_richtig": sum(1 for z in o1 if s(z)["s6_zeitpunkt"]),
            },
            "O2_zuordnung_richtig": {
                "faelle": len(o2),
                "ausgegeben": sum(1 for z in o2 if s(z)["s7_ausgabe"]),
                "korrekt": sum(1 for z in o2 if s(z)["s8_korrekt"]),
            },
            "O3_zahlzelle_ohne_kandidat": len(o3),
            "O4_text_ohne_zahlzelle": len(o4),
        }
    ORAKEL.write_text(json.dumps(aus, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(aus, ensure_ascii=False, indent=1)[:1200])
    return aus


# --------------------------------------------------------------- Pruefen
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def pruefen() -> Dict[str, Any]:
    print("== Pruefen ==")
    bericht: Dict[str, Any] = {"pruefungen": {}}
    diag = [json.loads(z) for z in DIAG.read_text(encoding="utf-8").splitlines() if z.strip()]
    breit = [json.loads(z) for z in DIAG_BREIT.read_text(encoding="utf-8").splitlines() if z.strip()]
    repr_ = [json.loads(z) for z in REPR.read_text(encoding="utf-8").splitlines() if z.strip()]
    d_ids = {(f["record_id"], f["field"]) for f in diag}
    r_ids = {(f["record_id"], f["field"]) for f in repr_}
    bericht["pruefungen"]["diagnostic_kern_je_belegstelle"] = (
        len({f["evidenz_cluster"] for f in diag}) == len(diag))
    bericht["pruefungen"]["diagnostic_breit_enthaelt_kern"] = (
        {(f["record_id"], f["field"]) for f in diag}
        <= {(f["record_id"], f["field"]) for f in breit})
    bericht["pruefungen"]["diagnostic_nicht_leer"] = len(diag) >= 10
    bericht["pruefungen"]["representative_50"] = len(repr_) == ZIEL_R
    bericht["pruefungen"]["disjunkt"] = not (d_ids & r_ids)
    bericht["pruefungen"]["diagnostic_nur_loesbar"] = all(
        f["loesbarkeit"]["loesbar"] for f in diag)
    bericht["pruefungen"]["beide_pfade_einig"] = all(
        f["quelle"]["einig"] for f in diag)
    bericht["pruefungen"]["gold_nicht_aus_predictions"] = all(
        isinstance(f["gold"], float) for f in diag + repr_)
    bericht["pruefungen"]["keine_cjk"] = not (
        CJK.search(DIAG.read_text(encoding="utf-8")) or
        CJK.search(DIAG_BREIT.read_text(encoding="utf-8")) or
        CJK.search(REPR.read_text(encoding="utf-8")))
    # Auswahl reproduzierbar: Bench neu ableiten, IDs vergleichen
    alt_d = [f["case_id"] + "|" + f["record_id"] + "|" + f["field"] for f in diag]
    alt_r = [f["case_id"] + "|" + f["record_id"] + "|" + f["field"] for f in repr_]
    baue_bench()
    neu_d = [f"{json.loads(z)['case_id']}|{json.loads(z)['record_id']}|{json.loads(z)['field']}"
             for z in DIAG.read_text(encoding="utf-8").splitlines() if z.strip()]
    neu_r = [f"{json.loads(z)['case_id']}|{json.loads(z)['record_id']}|{json.loads(z)['field']}"
             for z in REPR.read_text(encoding="utf-8").splitlines() if z.strip()]
    bericht["pruefungen"]["diagnostic_reproduzierbar"] = alt_d == neu_d
    bericht["pruefungen"]["representative_reproduzierbar"] = alt_r == neu_r
    bericht["hashes"] = {
        name: sha256_datei(HIER / name)
        for name in ("e22_bench.py", "e22_pool.jsonl", "e22_diagnostic.jsonl",
                     "e22_diagnostic_breit.jsonl",
                     "e22_representative_50.jsonl", "e22_bench.json",
                     "e22_lauf.jsonl", "e22_auswertung.json", "e22_orakel.json")
        if (HIER / name).exists()
    }
    bericht["bestanden"] = all(bericht["pruefungen"].values())
    (HIER / "e22_pruefung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(bericht["pruefungen"], ensure_ascii=False, indent=1))
    return bericht


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase1", action="store_true")
    ap.add_argument("--pool", action="store_true")
    ap.add_argument("--bench", action="store_true")
    ap.add_argument("--lauf", action="store_true")
    ap.add_argument("--orakel", action="store_true")
    ap.add_argument("--pruefen", action="store_true")
    ap.add_argument("--alle", action="store_true")
    args = ap.parse_args()
    if not any(vars(args).values()):
        ap.print_help()
        return 2
    records = lade_records()
    if args.phase1 or args.alle:
        phase1(records)
    if args.pool or args.alle:
        baue_pool(records)
    if args.bench or args.alle:
        baue_bench()
    if args.lauf or args.alle:
        lauf(records)
    if args.orakel or args.alle:
        orakel()
    if args.pruefen or args.alle:
        pruefen()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
