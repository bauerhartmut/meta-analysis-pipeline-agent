"""Pilot B: Verifikationsfrage je Tabelle statt offener Zeilenzuordnung.

Neue Aufgabenverteilung:

    Modell   : enthaelt diese Tabelle Daten zum Outcome dieses Records, und wo
               (Zeile/Spalte) - mit Textbeleg.
    Code     : Zahl (aus dem XML-Kandidaten), Arm (binde_arm), Zeitpunkt
               (binde_zeitpunkt), Pruefung gegen die 20 Anker.

Der Prompt enthaelt **keine Zahlen, keinen Ankerarm und keinen Ankerzeitpunkt**.
Er enthaelt die Outcomes der Records des Dokuments und die Tabellenbeschreibung.
Die Anker dienen ausschliesslich der Ergebniskontrolle.

Freigabe: 8 Aufrufe, zwei Dokumente, Cache und Protokoll wie in Pilot A.
Ausgabe: v22p_09_verifikation.json
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"

DOKUMENTE = ("PMC4319071", "PMC5380326")
MODELL = "qwen3.5:35b"
TEMPERATUR = 0.0
SEED = 42
DENKEN = False
KONFIDENZ_SCHWELLE = 0.6

sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from extended_benchmark.zuordnung.arm_binding import binde_arm  # noqa: E402
from extended_benchmark.zuordnung.orientation import bestimme_orientierung  # noqa: E402
from extended_benchmark.zuordnung.timepoint_binding import binde_zeitpunkt  # noqa: E402

_SRC = Path(__file__).with_name("v22p_08_hybrid_pilot.py")
_spec = importlib.util.spec_from_file_location("pilot_a", _SRC)
_pilot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pilot)

SYSTEM = ("You check whether a table from a systematic review article reports a "
          "given outcome. You never invent values and you never guess. "
          "Answer with JSON only.")

AUFTRAG = """Table caption: {caption}
Section heading: {abschnitt}

Column headers (column index: header chain):
{spalten}

Data rows (row index | group label | row label):
{zeilen}

Outcomes of the study records (exact wording from the protocol):
{outcomes}

Task: for each outcome above decide whether THIS table reports it. If it does,
name the row index and/or column index that carries it and quote the text that
supports the decision. If the table reports the outcome only in a footnote or
not at all, say so.

Answer as JSON:
{{"treffer": [{{"outcome": "<outcome from the list>",
               "zeile": <int or null>, "spalte": <int or null>,
               "beleg": "<quoted text from the table>",
               "konfidenz": <0.0-1.0>}}],
  "nicht_enthalten": ["<outcome from the list>"]}}

Rules:
- Never output numbers from the table. Row and column indices only.
- If you are not sure, leave the outcome in "nicht_enthalten" or use a
  confidence below 0.6.
- Do not invent outcomes that are not in the list."""


def _prompt(tabelle, graph, outcomes: list[str]) -> str:
    spalten = "\n".join(f"  S{s}: {' | '.join(kette)}"
                        for s, kette in sorted(graph.kopf_je_spalte.items()))
    zeilen = "\n".join(f"  {z} | {graph.gruppe(z) or '-'} | "
                       f"{graph.label(z) or '(no label)'}" for z in tabelle.datenzeilen)
    return AUFTRAG.format(caption=tabelle.caption or "(no caption)",
                          abschnitt=graph.abschnitt or "-", spalten=spalten,
                          zeilen=zeilen,
                          outcomes="\n".join(f"  - {o}" for o in outcomes))


def _parse(text: str) -> dict:
    try:
        daten = json.loads(text)
    except json.JSONDecodeError:
        return {}
    if not isinstance(daten, dict):
        return {}
    treffer = []
    for eintrag in daten.get("treffer") or []:
        if not isinstance(eintrag, dict) or not eintrag.get("outcome"):
            continue
        zeile = eintrag.get("zeile")
        spalte = eintrag.get("spalte")
        treffer.append({"outcome": str(eintrag["outcome"]).strip(),
                        "zeile": zeile if isinstance(zeile, int) else None,
                        "spalte": spalte if isinstance(spalte, int) else None,
                        "beleg": str(eintrag.get("beleg") or "")[:160],
                        "konfidenz": _pilot._konfidenz(eintrag.get("konfidenz"))})
    return {"treffer": treffer,
            "nicht_enthalten": [str(x) for x in daten.get("nicht_enthalten") or []]}


def _toleranz(text: str) -> float:
    stellen = [len(m) for m in re.findall(r"\d+(?:[.,](\d+))?", text) if m]
    return 0.5 * 10 ** (-max(stellen)) if stellen else 1e-9


def main() -> int:
    kontext_liste = json.loads(KONTEXT.read_text(encoding="utf-8"))["kontext"]
    kontext = {r["record_id"]: r for r in kontext_liste}

    anker = []
    for z in json.loads(ANKER.read_text(encoding="utf-8"))["zeilen"]:
        if z["status"] != "derived" or z["dokument_id"] not in DOKUMENTE:
            continue
        m = re.search(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)",
                      z["fundstelle"].split(" | ")[-1])
        if not m:
            continue
        anker.append(dict(z, pruefwert=float(m.group(2).replace(",", ".")),
                          toleranz=_toleranz(m.group(2))))

    tabellen = []
    for dok_id in DOKUMENTE:
        dokument = lade_dokument(XML / f"{dok_id}.xml")
        outcomes = []
        for r in kontext_liste:
            if r["dokument"] != dok_id:
                continue
            text = (r.get("outcome") or "").strip()
            if text and text not in outcomes:
                outcomes.append(text)
        for tabelle in dokument.tabellen:
            tabellen.append((dok_id, tabelle, baue_graph(tabelle),
                             kandidaten_aus_tabelle(tabelle), outcomes))
    print(f"Tabellen: {len(tabellen)}, Aufrufe geplant: {len(tabellen)}")

    antworten: dict[tuple, dict] = {}
    laeufe = []
    for dok_id, tabelle, graph, kandidaten, outcomes in tabellen:
        prompt = _prompt(tabelle, graph, outcomes)
        try:
            antwort = _pilot.frage(prompt)
        except (urllib.error.URLError, TimeoutError, OSError) as fehler:
            print(f"  FEHLER {dok_id}/{tabelle.tabelle_id}: {fehler}")
            laeufe.append({"dokument": dok_id, "tabelle": tabelle.tabelle_id,
                           "fehler": str(fehler)})
            continue
        geparst = _parse(antwort["antwort_roh"])
        antworten[(dok_id, tabelle.tabelle_id)] = geparst
        laeufe.append({"dokument": dok_id, "tabelle": tabelle.tabelle_id,
                       "prompt_sha": antwort["prompt_sha"],
                       "dauer_s": antwort["dauer_s"],
                       "cache_hit": antwort.get("cache_hit", False),
                       "outcomes_im_prompt": len(outcomes),
                       "treffer": len(geparst.get("treffer", [])),
                       "nicht_enthalten": len(geparst.get("nicht_enthalten", []))})
        print(f"  {dok_id}/{tabelle.tabelle_id}: {len(geparst.get('treffer', []))} "
              f"Treffer, {len(geparst.get('nicht_enthalten', []))} nicht enthalten, "
              f"{antwort['dauer_s']}s")

    zaehler = {"korrekt": 0, "falsch": 0, "mehrdeutig": 0, "abgelehnt": 0,
               "nicht_beantwortet": 0}
    dimensionen = {"zahl": 0, "arm": 0, "outcome": 0, "zeitpunkt": 0}
    faelle = []

    for a in anker:
        dok_id = a["dokument_id"]
        record = kontext.get(a["record_id"], {})
        erwartet_outcome = record.get("outcome", "")
        arm_namen = [record.get("intervention") or "", record.get("comparator") or ""]
        rollen = {(record.get("intervention") or "").lower(): "intervention",
                  (record.get("comparator") or "").lower(): "comparator"}
        erwarteter_arm_name = record.get(a["arm"], "")
        treffer = []

        for d, tabelle, graph, kandidaten, _outcomes in tabellen:
            if d != dok_id:
                continue
            modell = antworten.get((d, tabelle.tabelle_id), {})
            for eintrag in modell.get("treffer", []):
                if not _pilot._gleich(eintrag["outcome"], erwartet_outcome):
                    continue
                if eintrag["konfidenz"] < KONFIDENZ_SCHWELLE:
                    treffer.append({"tabelle": tabelle.tabelle_id,
                                    "abgelehnt": True,
                                    "begruendung": f"Konfidenz "
                                                   f"{eintrag['konfidenz']:.2f}",
                                    "beleg": eintrag["beleg"]})
                    continue
                zeile, spalte = eintrag["zeile"], eintrag["spalte"]
                if zeile is None:
                    treffer.append({"tabelle": tabelle.tabelle_id,
                                    "abgelehnt": True,
                                    "begruendung": "keine Zeile genannt",
                                    "beleg": eintrag["beleg"]})
                    continue
                if zeile not in graph.label_je_zeile and zeile not in {
                        k.zeile for k in kandidaten}:
                    treffer.append({"tabelle": tabelle.tabelle_id,
                                    "abgelehnt": True,
                                    "begruendung": f"Zeile {zeile} existiert nicht",
                                    "beleg": eintrag["beleg"]})
                    continue

                zellen = [k for k in kandidaten
                          if k.zeile == zeile and (spalte is None or k.spalte == spalte)]
                zahl_ok = any(abs(k.zahl - a["pruefwert"]) <= a["toleranz"] + 1e-9
                              for k in zellen)
                orientierung = bestimme_orientierung(graph, arm_namen)
                arm_ok = zeitpunkt_ok = False
                arm_gelesen = zeitpunkt_gelesen = ""
                for kandidat in zellen:
                    if not zahl_ok or abs(kandidat.zahl - a["pruefwert"]) > a["toleranz"] + 1e-9:
                        continue
                    arm = binde_arm(graph, kandidat.zeile, kandidat.spalte,
                                    orientierung, rollen)
                    if arm.status == "bound" and arm.arm == a["arm"]:
                        arm_ok, arm_gelesen = True, arm.arm
                    zt = binde_zeitpunkt(graph, kandidat.zeile, kandidat.spalte)
                    if zt.status == "bound" and zt.zeitpunkt:
                        zeitpunkt_ok, zeitpunkt_gelesen = True, zt.zeitpunkt
                for name, wert in (("zahl", zahl_ok), ("arm", arm_ok),
                                   ("outcome", True), ("zeitpunkt", zeitpunkt_ok)):
                    dimensionen[name] += 1 if wert else 0
                treffer.append({"tabelle": tabelle.tabelle_id,
                                "zeile": zeile, "spalte": spalte,
                                "abgelehnt": False,
                                "konfidenz": eintrag["konfidenz"],
                                "beleg": eintrag["beleg"],
                                "zahl_ok": zahl_ok, "arm_ok": arm_ok,
                                "zeitpunkt_ok": zeitpunkt_ok,
                                "arm_gelesen": arm_gelesen,
                                "zeitpunkt_gelesen": zeitpunkt_gelesen,
                                "vollstaendig": zahl_ok and arm_ok and zeitpunkt_ok})

        vollstaendig = any(t.get("vollstaendig") for t in treffer)
        ohne = bool(treffer) and all(t.get("abgelehnt") for t in treffer)
        if vollstaendig:
            ergebnis = "korrekt"
        elif not treffer:
            ergebnis = "nicht_beantwortet"
        elif ohne:
            ergebnis = "abgelehnt"
        elif len(treffer) > 1:
            ergebnis = "mehrdeutig"
        else:
            ergebnis = "falsch"
        zaehler[ergebnis] += 1
        faelle.append({"record_id": a["record_id"], "dokument": dok_id,
                       "arm": a["arm"], "field": a["field"],
                       "pruefwert": a["pruefwert"],
                       "erwartetes_outcome": erwartet_outcome[:70],
                       "ergebnis": ergebnis, "bewertungen": treffer[:6]})

    ergebnis = {
        "zweck": "Pilot B: Tabelle/Zeile verifizieren, Zahl und Arm deterministisch",
        "freigabe": {"dokumente": list(DOKUMENTE), "modell": MODELL,
                     "temperatur": TEMPERATUR, "seed": SEED, "denken": DENKEN,
                     "konfidenz_schwelle": KONFIDENZ_SCHWELLE,
                     "prompt_ohne": ["Pruefwert", "Ankerarm", "Ankerzeitpunkt"]},
        "aufrufe": len(laeufe),
        "laeufe": laeufe,
        "anker": len(anker),
        "ergebnis": zaehler,
        "treffer_je_dimension": dimensionen,
        "vorher": {"regelbasiert_p6": {"korrekt": 0, "falsch": 0, "mehrdeutig": 20,
                                       "abgelehnt": 0, "nicht_beantwortet": 0},
                   "pilot_a_offen": {"korrekt": 0, "falsch": 10, "mehrdeutig": 10,
                                     "abgelehnt": 0, "nicht_beantwortet": 0}},
        "faelle": faelle,
    }
    (OUT / "v22p_09_verifikation.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
