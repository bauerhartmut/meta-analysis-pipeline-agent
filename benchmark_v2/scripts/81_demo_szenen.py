"""Schritt 81: Szenen fuer die Live-Demo des Yun-662-Agenten.

Eine Szene ist alles, was der Agent zu einem Record getan hat, aus echten
Artefakten rekonstruiert:

- das geroutete Material (Markdown-Text plus ausgewaehlte JATS-Tabellen),
- der tatsaechliche Prompt (Laenge, SHA-256, Abgleich mit dem Lauf),
- die Antwort samt Dauer, Tokens und Finish-Grund,
- jede extrahierte Zelle mit Feld, Arm, Wert, Zeitpunkt, Zeilen-/Spaltenlabel
  und dem `verbatim_quote`,
- die Fundstelle des Zitats im Material (Position und Kontext).

Es gibt keinen Modellaufruf. `--pruefen` baut alle vorhandenen Antworten und
berichtet, wie viele Zitate im Material auffindbar sind.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

import jats_tabellen as JT  # noqa: E402
from extended_benchmark import run_extended_extraction as R  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set_v2.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
VOLL = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
XML = REPO / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
INBOX = ROOT.parent / "benchmark_v2" / "demo" / "volltexte"

BUDGET = 14000 - 256
PROMPT_LIMIT = 60000
ZITAT_KONTEXT = 420


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S71 = _modul("yun71", "71_yun699_v2_auswertung.py")
S68 = S71.S68
V = _modul("yun_variante", "jats_eingabe_variante.py")


def lade(pfad: Path) -> list[dict]:
    try:
        roh = pfad.read_text(encoding="utf-8")
    except OSError:
        return []
    aus = []
    for z in roh.splitlines():
        z = z.strip()
        if not z:
            continue
        try:
            aus.append(json.loads(z))
        except json.JSONDecodeError:
            continue
    return aus


def normalisiere(text: str) -> tuple[str, list[int]]:
    """Leerraum auf ein Zeichen reduzieren; Map normalisiert -> Originalindex."""
    zeichen: list[str] = []
    karte: list[int] = []
    for i, c in enumerate(text):
        if c.isspace():
            if zeichen and zeichen[-1] == " ":
                continue
            zeichen.append(" ")
        else:
            zeichen.append(c)
        karte.append(i)
    start, ende = 0, len(zeichen)
    while start < ende and zeichen[start] == " ":
        start += 1
    while ende > start and zeichen[ende - 1] == " ":
        ende -= 1
    return "".join(zeichen[start:ende]), karte[start:ende]


def finde_zitat(text: str, quote: str) -> dict:
    """Erste Fundstelle des Zitats; ohne Treffer bleibt die Position leer."""
    norm, karte = normalisiere(text)
    q = " ".join(quote.split())
    if not q or not karte:
        return {"gefunden": False, "position": None, "ausschnitt": ""}
    pos = norm.find(q)
    if pos < 0:
        return {"gefunden": False, "position": None, "ausschnitt": ""}
    start = karte[pos]
    ende = karte[min(len(karte) - 1, pos + len(q) - 1)] + 1
    links = max(0, start - ZITAT_KONTEXT)
    rechts = min(len(text), ende + ZITAT_KONTEXT)
    return {
        "gefunden": True,
        "position": [start, ende],
        "ausschnitt": text[links:rechts].strip(),
        "davor": text[links:start][-90:],
        "danach": text[ende:rechts][:90],
    }


class Umgebung:
    def __init__(self) -> None:
        self.manifest = json.loads(SET.read_text(encoding="utf-8"))
        self.config = json.loads((LAUF / "run_config.json").read_text(encoding="utf-8"))
        self.records = {r["record_id"]: r for r in lade(RECORDS)}
        self.voll = {r["record_id"]: r for r in lade(VOLL)}
        self.tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in XML.glob("*.xml")}
        self.hashes = {z["record_id"]: z["sha"] for z in lade(LAUF / "prompt_hashes.jsonl")}
        self.reihenfolge = [r for r in self.config.get("reihenfolge", [])
                            if r in {z["record_id"] for z in self.manifest["records"]}]
        self._texte: dict[str, str] = {}

    def eintrag(self, record_id: str) -> dict:
        for z in self.manifest["records"]:
            if z["record_id"] == record_id:
                return z
        return {}

    def text(self, record_id: str) -> str:
        if record_id in self._texte:
            return self._texte[record_id]
        rec = self.records[record_id]
        if self.eintrag(record_id).get("route") == "jats_xml":
            text = S68.text_von(self.voll[record_id], self._texte)
        else:
            text = S68.text_von(rec, self._texte)
        self._texte[record_id] = text
        return text

    def material(self, record_id: str) -> str:
        e = self.eintrag(record_id)
        text = self.text(record_id)
        if e.get("route") == "jats_xml":
            pmcid = str((self.records[record_id].get("document") or {}).get("id") or "")
            tabs = self.tabellen.get(pmcid, [])
            if tabs:
                text += "\n\n" + "\n\n".join(JT.als_text(t) for t in tabs)
        return text

    def prompt(self, record_id: str) -> tuple[str, dict]:
        rec = dict(self.records[record_id])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=record_id)
        e = self.eintrag(record_id)
        tabs = self.tabellen.get(str(e.get("pmcid") or ""), []) \
            if e.get("route") == "jats_xml" else []
        eingabe = V.baue_eingabe_variante(rec, tabs, self.text(record_id),
                                          budget=BUDGET, felder_quelle="auftrag")
        ziel = str(((rec.get("timepoint") or {}).get("target")) or "").strip()
        ziel = "" if "not stated" in ziel.lower() else ziel
        basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                     target_timepoint=ziel or None, fallback=True, cell_timepoint=True,
                     group_size_mode="aus", quellenzeile=True, n_explizit=False)
        prompt = R.build_prompt(rec, eingabe["text"], **basis) + _beleg()
        return prompt, eingabe


def _beleg() -> str:
    import importlib.util as iu
    spez = iu.spec_from_file_location("ab52", SCRIPTS / "52_ab_lauf.py")
    modul = iu.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul.BELEG


def lese_zellen(content: str) -> tuple[list[dict], str]:
    """Zellen wie `R.parse_cells`, aber mit allen Antwortfeldern.

    `parse_cells` behaelt nur Feld, Arm, Wert und Zeitpunkt; fuer die Demo
    brauchen wir `verbatim_quote`, `row_label`, `col_label` und
    `source_table_id`. Die Gueltigkeit kommt trotzdem aus `parse_cells`.
    """
    geprueft, fehler = R.parse_cells(content)
    if not geprueft:
        return [], fehler
    payload, _fehler = R._load_payload(content)
    roh = payload.get("cells") if isinstance(payload, dict) else None
    if not isinstance(roh, list):
        return geprueft, fehler
    gueltig = {(c["field"], c.get("arm"), round(float(c["value"]), 9))
               for c in geprueft}
    aus = []
    for c in roh:
        if not isinstance(c, dict):
            continue
        try:
            wert = float(str(c.get("value")).replace(",", "."))
        except (TypeError, ValueError):
            continue
        if (str(c.get("field") or "").strip(), c.get("arm"), round(wert, 9)) not in gueltig:
            continue
        aus.append({
            "field": str(c.get("field") or "").strip(),
            "arm": c.get("arm"),
            "value": wert,
            "timepoint": c.get("timepoint") or "",
            "source_table_id": c.get("source_table_id") or "",
            "row_label": c.get("row_label") or "",
            "col_label": c.get("col_label") or "",
            "verbatim_quote": c.get("verbatim_quote") or "",
        })
    return aus, fehler


# Urteile des Scorers in Klartext. Eine Demo, die nur "Fehler" schreibt, sagt
# nichts; deshalb wird jede Klasse benannt, die `A.analysiere` vergibt.
KLASSE_TEXT = {
    "richtig": "Treffer",
    "arm_vertauscht": "Arm vertauscht",
    "feld_vertauscht": "Feld vertauscht",
    "falsche_zeile": "falsche Zeile der Studie",
    # Die Klasse prueft nur den Abstand (<=1 %), nicht die Ursache; deshalb
    # heisst sie hier auch so und nicht "Rundungsfehler".
    "rundung_oder_format": "knapp daneben (Abstand <= 1 %)",
    "wert_im_text": "Zahl steht im Text, nicht als Zelle",
    "vorzeichen_abweichend": "Vorzeichen abweichend",
    "wert_nicht_im_text": "Wert nirgends im Text",
    "nicht_zelle": "im Text, nicht als Zelle",
    "nicht_extrahiert": "Goldzelle nicht extrahiert",
    "keine_zellen": "Antwort ohne Zellen",
    "kein_aufruf": "kein Aufruf",
    "offen": "ohne Urteil",
}


def beweise(rec: dict, zellen: list[dict], material: str) -> dict:
    """Zellbeweis: Gold-Wert, Modellwert und Urteil des Scorers je Zelle.

    Der Abgleich ist derselbe wie in `79`: `A.analysiere` auf den Zielfeldern,
    Toleranz `A.TOL`, Gold unveraendert. Der Scorer liefert nur die Klasse je
    Goldzelle, nicht den zugeordneten Modellwert; die Paarung wird hier
    nachgezogen und die Trefferzahl gegen `summiere()["tp"]` geprueft, damit
    die Demo nicht anders zaehlt als die Auswertung.
    """
    A = S71.A
    rec2 = dict(rec)
    rec2["provenance"] = dict(rec.get("provenance") or {}, study_id=rec["record_id"])
    ziel = S71.JE.ziel_felder(rec2, "auftrag")
    gefiltert = S71.JE.nur_ziel_felder(
        [{"field": c.get("field"), "arm": c.get("arm"), "value": c.get("value")}
         for c in zellen if c.get("value") is not None], ziel)
    pred = [{"field": c.get("field"), "arm": c.get("arm") or "",
             "value": float(c["value"])} for c in gefiltert]
    gold = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
            for c in ((rec.get("gold") or {}).get("cells") or [])]
    res = A.analysiere(rec2, {"predicted": {"cells": gefiltert}}, material, gold)

    zitate: dict[tuple, str] = {}
    for c in zellen:
        if c.get("value") is None:
            continue
        zitate.setdefault((c.get("field"), c.get("arm") or "",
                           round(float(c["value"]), 9)), str(c.get("verbatim_quote") or ""))

    zeilen: list[dict] = []
    benutzt: set[int] = set()
    treffer = 0
    for idx, g in enumerate(res["gold"]):
        klasse = res["gold_klasse"][idx]
        partner = None
        nah = [(abs(pred[i]["value"] - g["value"]), i) for i in range(len(pred))
               if i not in benutzt and pred[i]["field"] == g["field"]]
        if nah:
            d, i = min(nah)
            if d <= A.TOL:
                benutzt.add(i)
                partner = i
        if klasse == "richtig":
            if partner is None:
                raise RuntimeError(f"Paarung weicht vom Scorer ab: {rec['record_id']} "
                                   f"{g['field']}={g['value']:g}")
            treffer += 1
        elif partner is None:
            # Kein Wert im Feld: der naechste verbliebene zeigt, was das Modell
            # stattdessen lieferte (oder eben nichts).
            rest = [(abs(pred[i]["value"] - g["value"]), i) for i in range(len(pred))
                    if i not in benutzt and pred[i]["field"] == g["field"]]
            if rest:
                partner = min(rest)[1]
        p = pred[partner] if partner is not None else None
        abstand = abs(p["value"] - g["value"]) if p else None
        zeilen.append({
            "art": "gold", "field": g["field"], "status": klasse,
            "status_text": KLASSE_TEXT.get(klasse, klasse),
            "gold_arm": g["arm"], "gold_value": g["value"],
            "modell_arm": p["arm"] if p else "",
            "modell_value": p["value"] if p else None,
            "abstand": round(abstand, 6) if abstand is not None else None,
            # Der Scorer vergleicht nur das Feld, nicht den Arm. Wo das Modell
            # den Arm anders benennt, ist die Zelle trotzdem "richtig"; das
            # wird hier sichtbar gemacht statt stillschweigend gezaehlt.
            "arm_hinweis": bool(p and p["arm"] and p["arm"] != g["arm"]
                                and klasse == "richtig"),
            # `treffer` liefert die Fundstellen, nicht bool; hier reicht, ob es
            # eine gibt (Stufe 2 aus `79`: Wert irgendwo im Material).
            "im_text": bool(S71.treffer(material, f"{g['value']:g}")),
            "zitat": zitate.get((g["field"], (p or {}).get("arm") or "",
                                 round(p["value"], 9)), "") if p else "",
        })

    for fp in res["fp_liste"]:
        wert = float(fp["value"])
        doppelt = any(z["field"] == fp["field"] and z["modell_value"] is not None
                      and round(z["modell_value"], 9) == round(wert, 9) for z in zeilen)
        if doppelt:
            continue
        zeilen.append({
            "art": "fp", "field": fp["field"], "status": fp["klasse"],
            "status_text": KLASSE_TEXT.get(fp["klasse"], fp["klasse"]),
            "gold_arm": "", "gold_value": None,
            "modell_arm": fp["arm"], "modell_value": wert,
            "abstand": None, "arm_hinweis": False, "im_text": False,
            "zitat": zitate.get((fp["field"], fp["arm"], round(wert, 9)), ""),
        })

    summe = A.summiere({"record": res})
    if treffer != summe["tp"]:
        raise RuntimeError(f"Trefferzahl {treffer} != Scorer {summe['tp']} "
                           f"bei {rec['record_id']}")
    return {
        "bilanz": {
            **summe, "treffer": treffer, "gold": len(res["gold"]),
            "gold_belegt": sum(1 for z in zeilen
                               if z["art"] == "gold" and z["im_text"]),
            "tp_belegt": sum(1 for z in zeilen if z["art"] == "gold"
                             and z["im_text"] and z["status"] == "richtig"),
            "modellzellen": len(pred),
            "zusaetze": len(zeilen) - len(res["gold"]),
        },
        "zeilen": zeilen,
    }


def kontext(rec: dict) -> dict:
    c = rec.get("context") or {}
    ziel = str(((rec.get("timepoint") or {}).get("target")) or "").strip()
    return {
        "intervention": c.get("intervention") or "not stated",
        "comparator": c.get("comparator") or "not stated",
        "outcome": c.get("outcome") or "not stated",
        "outcome_type": c.get("outcome_type") or "unknown",
        "zeitpunkt": ziel,
    }


def szene(zeile: dict, umgebung: Umgebung) -> dict:
    rid = zeile["record_id"]
    e = umgebung.eintrag(rid)
    rec = umgebung.records[rid]
    material = umgebung.material(rid)
    prompt, eingabe = umgebung.prompt(rid)
    sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    erwartet = umgebung.hashes.get(rid)
    zellen, fehler = lese_zellen(str(zeile.get("content") or ""))
    zellen = [{**z, **finde_zitat(material, str(z.get("verbatim_quote") or ""))}
              for z in zellen]
    quotes = sum(1 for z in zellen if z["gefunden"])
    tabs = umgebung.tabellen.get(str(e.get("pmcid") or ""), [])
    return {
        "id": f"lauf:{rid}", "quelle": "lauf",
        "ts": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "record_id": rid, "route": e.get("route") or zeile.get("route"),
        "kontext": kontext(rec),
        "studie": {
            "pmcid": e.get("pmcid"),
            "gold_zellen": e.get("gold_zellen") or 0,
            "gold_input": e.get("gold_input") or 0,
            "gold_material": e.get("gold_material") or 0,
            "tabellen": len(e.get("tabellen_ids") or []),
            "tabellen_ids": e.get("tabellen_ids") or [],
            "text_zeichen": e.get("text_zeichen") or 0,
            "eingabe_zeichen": e.get("eingabe_zeichen") or 0,
        },
        "material": {
            "zeichen": len(material),
            "absaetze": material.count("\n\n") + 1,
            "tabellen": [{"kuerzel": t.get("kuerzel"), "zeichen": len(JT.als_text(t)),
                          "zeilen": t.get("zeilen"), "spalten": t.get("spalten")}
                         for t in tabs],
            "text": material,
        },
        "prompt": {
            "zeichen": len(prompt), "sha": sha,
            "verifiziert": bool(erwartet) and sha == erwartet,
            "budget": BUDGET, "limit": PROMPT_LIMIT,
            "eingabe_zeichen": eingabe["zeichen"],
        },
        "antwort": {
            "dauer_s": zeile.get("elapsed_s"),
            "completion_tokens": zeile.get("completion_tokens"),
            "reasoning_tokens": zeile.get("reasoning_tokens"),
            "finish_reason": zeile.get("finish_reason"),
            "http_status": zeile.get("http_status"),
            "versuche": zeile.get("versuche"),
            "content_zeichen": len(str(zeile.get("content") or "")),
        },
        "zellen": zellen,
        "beweis": beweise(rec, zellen, material),
        "bilanz": {
            "zellen": len(zellen), "felder": len({z["field"] for z in zellen}),
            "quotes_gefunden": quotes, "quotes_gesamt": len(zellen),
            "quote_quote": round(quotes / len(zellen), 4) if zellen else 0.0,
            "arme": sorted({z.get("arm") or "intervention" for z in zellen}),
            "fehler": fehler or "",
        },
    }


def aktuelle_antworten() -> dict[str, dict]:
    letzte = {}
    for z in lade(LAUF / "antworten.jsonl"):
        letzte[z["record_id"]] = z
    return letzte


def uebersicht(umgebung: Umgebung) -> list[dict]:
    letzte = aktuelle_antworten()
    aus = []
    for rid in umgebung.reihenfolge or list(letzte):
        if rid not in letzte:
            continue
        rec = umgebung.records[rid]
        aus.append({
            "id": f"lauf:{rid}", "record_id": rid,
            "route": umgebung.eintrag(rid).get("route"),
            "outcome_type": (rec.get("context") or {}).get("outcome_type"),
            "outcome": (rec.get("context") or {}).get("outcome"),
            "gold_zellen": umgebung.eintrag(rid).get("gold_zellen") or 0,
            "dauer_s": letzte[rid].get("elapsed_s"),
            "completion_tokens": letzte[rid].get("completion_tokens"),
            "finish_reason": letzte[rid].get("finish_reason"),
        })
    return aus


def szene_fuer_datei(pfad: Path, umgebung: Umgebung) -> tuple[dict | None, str]:
    """Eingabe aus dem Demo-Ordner: bekannter Corpus-Record oder Sidecar-JSON."""
    stem = pfad.stem
    rid = next((r for r in umgebung.records
                if umgebung.eintrag(r).get("pmcid") == stem or r == stem), None)
    zeile = {"record_id": rid or stem, "content": "", "elapsed_s": None,
             "completion_tokens": None, "reasoning_tokens": None,
             "finish_reason": None, "http_status": None, "versuche": 0}
    if rid is None:
        sidecar = pfad.with_suffix(".json")
        if not sidecar.exists():
            return None, ("Unbekannter Volltext: bitte die Studien-Metadaten als "
                          f"`{sidecar.name}` daneben legen (intervention, comparator, "
                          "outcome, outcome_type).")
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        rec = {
            "record_id": stem,
            "document": {"id": stem, "path": str(pfad.relative_to(REPO)),
                          "source": "jats_xml"},
            "context": {k: meta.get(k) for k in
                        ("intervention", "comparator", "outcome", "outcome_type")},
            "provenance": {"study_id": stem},
            "gold": {"cells": []},
        }
        umgebung.records[stem] = rec
        umgebung.tabellen[stem] = JT.tabellen_aus_datei(pfad)
        umgebung._texte.pop(stem, None)
        daten = szene_fuer_unbekannt(stem, umgebung)
        daten["neu"] = True
    else:
        e = umgebung.eintrag(rid)
        if e.get("route") == "jats_xml":
            umgebung.tabellen[str(e.get("pmcid") or "")] = JT.tabellen_aus_datei(pfad)
        umgebung._texte.pop(rid, None)
        bekannt = aktuelle_antworten().get(rid)
        daten = szene(bekannt or zeile, umgebung)
        daten["neu"] = False
        daten["hat_antwort"] = bekannt is not None
    daten["id"] = f"datei:{daten['record_id']}"
    daten["quelle"] = "datei"
    daten["datei"] = str(pfad.relative_to(REPO))
    return daten, ""


def szene_fuer_unbekannt(rid: str, umgebung: Umgebung) -> dict:
    rec = dict(umgebung.records[rid])
    rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
    text = S68.text_von(rec, umgebung._texte)
    tabs = umgebung.tabellen.get(rid, [])
    material = text + ("\n\n" + "\n\n".join(JT.als_text(t) for t in tabs) if tabs else "")
    ziel = str(((rec.get("timepoint") or {}).get("target")) or "").strip()
    ziel = "" if "not stated" in ziel.lower() else ziel
    basis = dict(limit=PROMPT_LIMIT, absolute_counts=False, last_timepoint=False,
                 target_timepoint=ziel or None, fallback=True, cell_timepoint=True,
                 group_size_mode="aus", quellenzeile=True, n_explizit=False)
    prompt = R.build_prompt(rec, material, **basis) + _beleg()
    return {
        "id": f"datei:{rid}", "quelle": "datei",
        "record_id": rid, "route": "jats_xml", "kontext": kontext(rec),
        "studie": {"pmcid": rid, "gold_zellen": 0, "gold_input": 0,
                    "gold_material": 0, "tabellen": len(tabs), "tabellen_ids": [],
                    "text_zeichen": len(text), "eingabe_zeichen": len(material)},
        "material": {"zeichen": len(material), "absaetze": material.count("\n\n") + 1,
                      "tabellen": [{"kuerzel": t.get("kuerzel"),
                                     "zeichen": len(JT.als_text(t)),
                                     "zeilen": t.get("zeilen"),
                                     "spalten": t.get("spalten")} for t in tabs],
                      "text": material},
        "prompt": {"zeichen": len(prompt),
                    "sha": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                    "verifiziert": False, "budget": BUDGET, "limit": PROMPT_LIMIT,
                    "eingabe_zeichen": len(material)},
        "antwort": {"dauer_s": None, "completion_tokens": None,
                     "reasoning_tokens": None, "finish_reason": None,
                     "http_status": None, "versuche": 0, "content_zeichen": 0},
        "zellen": [],
        "beweis": {"bilanz": {"tp": 0, "fp": 0, "fn": 0, "treffer": 0, "gold": 0,
                              "gold_belegt": 0, "tp_belegt": 0, "modellzellen": 0,
                              "zusaetze": 0}, "zeilen": []},
        "bilanz": {"zellen": 0, "felder": 0, "quotes_gefunden": 0,
                                  "quotes_gesamt": 0, "quote_quote": 0.0,
                                  "arme": [], "fehler": "neu"},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true",
                        help="alle vorhandenen Antworten bauen, kein Netz")
    parser.add_argument("--record", default=None, help="nur diesen Record zeigen")
    args = parser.parse_args()
    umgebung = Umgebung()
    letzte = aktuelle_antworten()
    ids = [args.record] if args.record else list(letzte)
    if args.record and args.record not in umgebung.records:
        print(f"ABBRUCH: unbekannter Record {args.record}", flush=True)
        return 2
    gefunden = gesamt = 0
    b_tp = b_fp = b_fn = b_gold = 0
    for rid in ids:
        daten = szene(letzte[rid], umgebung)
        gefunden += daten["bilanz"]["quotes_gefunden"]
        gesamt += daten["bilanz"]["quotes_gesamt"]
        b = daten["beweis"]["bilanz"]
        b_tp += b["tp"]
        b_fp += b["fp"]
        b_fn += b["fn"]
        b_gold += b["gold"]
        if args.record:
            print(json.dumps({k: daten[k] for k in
                              ("id", "record_id", "kontext", "prompt", "antwort",
                               "bilanz")}, ensure_ascii=False, indent=1))
            print(f"Material {daten['material']['zeichen']} Zeichen, "
                  f"{len(daten['material']['tabellen'])} Tabellen")
            for z in daten["zellen"]:
                print(f"  {z['field']}: {z['value']:g} | {z.get('arm')} | "
                      f"Zitat {'gefunden' if z['gefunden'] else 'NICHT im Text'}")
            b = daten["beweis"]
            print(f"Beweis: {b['bilanz']['treffer']}/{b['bilanz']['gold']} Goldzellen "
                  f"| TP {b['bilanz']['tp']} FP {b['bilanz']['fp']} "
                  f"FN {b['bilanz']['fn']} | F1 {b['bilanz']['f1']:.4f}")
            for zl in b["zeilen"]:
                g = f"{zl['gold_value']:g}" if zl["gold_value"] is not None else "—"
                m = f"{zl['modell_value']:g}" if zl["modell_value"] is not None else "—"
                print(f"  {zl['field']}: Gold {g} -> Modell {m} | {zl['status_text']}")
    if b_gold:
        p = b_tp / (b_tp + b_fp) if b_tp + b_fp else 0.0
        r = b_tp / (b_tp + b_fn) if b_tp + b_fn else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        print(f"Beweis: {b_tp}/{b_gold} Goldzellen getroffen | TP {b_tp} FP {b_fp} "
              f"FN {b_fn} | P {p:.4f} R {r:.4f} F1 {f1:.4f}", flush=True)
    print(f"{len(ids)} Szenen | Zitate im Text: {gefunden}/{gesamt} "
          f"({gefunden / gesamt:.1%})" if gesamt else "keine Zellen", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
