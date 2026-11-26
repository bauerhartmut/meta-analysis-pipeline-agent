"""Pilot A: semantische Tabellenzuordnung durch ein Sprachmodell.

Freigabe: nur PMC4319071 und PMC5380326, nur Tabellen mit Ankerwerten.

Bedingungen der Freigabe:

1. Jede Antwort wird gecacht (Datei je Prompt-Hash, inkl. Modell, Temperatur,
   Seed und Thinking-Schalter im Hash).
2. Temperatur 0, Seed fix, Thinking aus, vollstaendiges Protokoll.
3. Tabellenstruktur und Zahlenextraktion bleiben deterministisch: das Modell
   sieht **keine Zahlen** und liefert **keine Zahlen**.
4. Das Modell entscheidet ausschliesslich die Semantik: welche Dimension die
   Arme traegt, welche den Zeitpunkt, welches Outcome eine Zeile und welcher
   Arm/Zeitpunkt eine Spalte beschreibt.
5. Jede Zuordnung wird gegen Anker-Arm, Record-Outcome und die XML-Struktur
   geprueft; Zelle und Zahl allein genuegen nicht.
6. Unsichere Zuordnungen (Konfidenz < Schwelle, Arm/Outcome unklar) werden
   abgelehnt und nicht als Treffer gezaehlt.
7. Gold, Scorer, V2.0 bleiben unberuehrt.
8. Keine weiteren Dokumente, keine Produktionsintegration.

Ausgabe: v22p_08_pilot.json, protokoll.jsonl, cache/
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
CACHE = OUT / "cache"
PROTOKOLL = OUT / "protokoll.jsonl"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"

DOKUMENTE = ("PMC4319071", "PMC5380326")
MODELL = "qwen3.5:35b"
HOST = "http://127.0.0.1:11434"
TEMPERATUR = 0.0
SEED = 42
DENKEN = False
KONFIDENZ_SCHWELLE = 0.6

sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402

SYSTEM = ("You interpret the layout of tables from systematic review articles. "
          "You never invent values and you never guess. Answer with JSON only.")

AUFTRAG = """Table caption: {caption}
Section heading: {abschnitt}

Column headers (column index: header chain, top level first):
{spalten}

Data rows (row index | group label above the row | row label):
{zeilen}

Task, in two parts:
A) For each of the three dimensions - arm, outcome, time point - say where it
   is carried: "zeile" (row labels), "spalte" (column headers), "keine" (not
   stated) or "unklar" (cannot decide).
B) Then fill the row and column records with what they actually carry.

Answer as JSON:
{{"arm_dimension": "zeile" | "spalte" | "keine" | "unklar",
  "outcome_dimension": "zeile" | "spalte" | "keine" | "unklar",
  "zeitpunkt_dimension": "zeile" | "spalte" | "keine" | "unklar",
  "zeilen": [{{"zeile": <int>, "outcome": "<variable wording, no statistic label>",
              "arm": "<arm wording if the row carries it, else empty>",
              "zeitpunkt": "<time point if the row carries it, else empty>",
              "konfidenz": <0.0-1.0>}}],
  "spalten": [{{"spalte": <int>, "outcome": "<variable wording, no statistic label>",
               "arm": "<arm if the column carries it, else empty>",
               "zeitpunkt": "<time point if the column carries it, else empty>",
               "konfidenz": <0.0-1.0>}}]}}

Rules:
- Use the exact wording of the table; never output numbers, statistics or
  estimates. Put the variable name only - never "Mean (SE)", "SD", "P-value"
  or similar labels.
- If a decision is not supported by the text above, use "" or "unklar" and a
  confidence of 0.0.
- Every listed row and every listed column must appear exactly once."""


def _prompt(tabelle, graph) -> str:
    spalten = "\n".join(f"  S{s}: {' | '.join(kette)}"
                        for s, kette in sorted(graph.kopf_je_spalte.items()))
    zeilen = []
    for zeile in tabelle.datenzeilen:
        zeilen.append(f"  {zeile} | {graph.gruppe(zeile) or '-'} | "
                      f"{graph.label(zeile) or '(no label)'}")
    return AUFTRAG.format(caption=tabelle.caption or "(no caption)",
                          abschnitt=graph.abschnitt or "-",
                          spalten=spalten, zeilen="\n".join(zeilen))


def _hash(prompt: str) -> str:
    roh = json.dumps({"modell": MODELL, "temp": TEMPERATUR, "seed": SEED,
                      "denken": DENKEN, "prompt": prompt},
                     ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def frage(prompt: str) -> dict:
    """Antwort aus dem Cache oder vom Modell; jede Antwort wird protokolliert."""
    schluessel = _hash(prompt)
    pfad = CACHE / f"{schluessel}.json"
    if pfad.exists():
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        daten["cache_hit"] = True
        with PROTOKOLL.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"prompt_sha": schluessel, "cache_hit": True,
                                 "antwort_roh": daten["antwort_roh"]},
                                ensure_ascii=False) + "\n")
        return daten

    nutzlast = {
        "model": MODELL, "stream": False, "format": "json", "think": DENKEN,
        "options": {"temperature": TEMPERATUR, "seed": SEED, "num_predict": 4096},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": prompt}],
    }
    start = time.time()
    anfrage = urllib.request.Request(
        f"{HOST}/api/chat", data=json.dumps(nutzlast).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(anfrage, timeout=900) as antwort:
        roh = json.loads(antwort.read().decode("utf-8"))
    dauer = round(time.time() - start, 2)
    daten = {"prompt_sha": schluessel, "modell": MODELL,
             "temperatur": TEMPERATUR, "seed": SEED, "denken": DENKEN,
             "dauer_s": dauer, "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "antwort_roh": (roh.get("message") or {}).get("content", ""),
             "prompt": prompt}
    CACHE.mkdir(exist_ok=True)
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    with PROTOKOLL.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({**daten, "cache_hit": False}, ensure_ascii=False) + "\n")
    return daten


def _parse(text: str) -> dict:
    try:
        daten = json.loads(text)
    except json.JSONDecodeError:
        return {}
    if not isinstance(daten, dict):
        return {}
    zeilen: dict[int, dict] = {}
    for eintrag in daten.get("zeilen") or []:
        if isinstance(eintrag, dict) and eintrag.get("zeile") is not None:
            try:
                zeilen[int(eintrag["zeile"])] = eintrag
            except (TypeError, ValueError):
                continue
    spalten: dict[int, dict] = {}
    for eintrag in daten.get("spalten") or []:
        if isinstance(eintrag, dict) and eintrag.get("spalte") is not None:
            try:
                spalten[int(eintrag["spalte"])] = eintrag
            except (TypeError, ValueError):
                continue
    return {"arm_dimension": (daten.get("arm_dimension") or "unklar"),
            "outcome_dimension": (daten.get("outcome_dimension") or "unklar"),
            "zeitpunkt_dimension": (daten.get("zeitpunkt_dimension") or "unklar"),
            "zeilen": zeilen, "spalten": spalten}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _gleich(a: str, b: str) -> bool:
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def _konfidenz(wert) -> float:
    try:
        return float(wert)
    except (TypeError, ValueError):
        return 0.0


def _toleranz(text: str) -> float:
    stellen = [len(m) for m in re.findall(r"\d+(?:[.,](\d+))?", text) if m]
    return 0.5 * 10 ** (-max(stellen)) if stellen else 1e-9


def _anker_liste() -> list[dict]:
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
    return anker


def _semantik(modell: dict, zeile: int, spalte: int) -> dict:
    """Zieht Arm, Outcome und Zeitpunkt aus der vom Modell benannten Dimension."""
    arm_dim = (modell.get("arm_dimension") or "unklar").strip().lower()
    zt_dim = (modell.get("zeitpunkt_dimension") or "unklar").strip().lower()
    z = (modell.get("zeilen") or {}).get(zeile, {})
    s = (modell.get("spalten") or {}).get(spalte, {})

    arm, arm_konf = "", 0.0
    if arm_dim == "zeile":
        arm, arm_konf = (z.get("arm") or "").strip(), _konfidenz(z.get("konfidenz"))
    elif arm_dim == "spalte":
        arm, arm_konf = (s.get("arm") or "").strip(), _konfidenz(s.get("konfidenz"))

    zt, zt_konf = "", 0.0
    if zt_dim == "zeile":
        zt, zt_konf = (z.get("zeitpunkt") or "").strip(), _konfidenz(z.get("konfidenz"))
    elif zt_dim == "spalte":
        zt, zt_konf = (s.get("zeitpunkt") or "").strip(), _konfidenz(s.get("konfidenz"))

    out_dim = (modell.get("outcome_dimension") or "unklar").strip().lower()
    if out_dim == "spalte":
        outcome = (s.get("outcome") or "").strip()
    elif out_dim == "zeile":
        outcome = (z.get("outcome") or "").strip()
    else:
        outcome = (z.get("outcome") or s.get("outcome") or "").strip()
    # Das Modell nennt ggf. die ganze Kopfkette; der Variablenname ist das erste
    # Segment vor einem Statistiklabel.
    outcome = outcome.split(" | ")[0].strip()
    konfidenz = min([k for k in (_konfidenz(z.get("konfidenz")), arm_konf, zt_konf) if k] or [0.0])
    return {"arm": arm, "outcome": outcome, "zeitpunkt": zt,
            "arm_dimension": arm_dim, "zeitpunkt_dimension": zt_dim,
            "konfidenz": konfidenz}


def main() -> int:
    anker = _anker_liste()
    werte_je_dok: dict[str, list[float]] = {}
    for a in anker:
        werte_je_dok.setdefault(a["dokument_id"], []).append(a["pruefwert"])

    tabellen = []
    for dok_id in DOKUMENTE:
        dokument = lade_dokument(XML / f"{dok_id}.xml")
        for tabelle in dokument.tabellen:
            kandidaten = kandidaten_aus_tabelle(tabelle)
            trifft = any(abs(k.zahl - w) <= 1e-9 + 0.005
                         for k in kandidaten for w in werte_je_dok.get(dok_id, []))
            if trifft:
                tabellen.append((dok_id, tabelle, baue_graph(tabelle), kandidaten))
    print("Tabellen mit Ankerwerten:", [t[1].tabelle_id for t in tabellen])

    semantik: dict[tuple, dict] = {}
    laeufe = []
    for dok_id, tabelle, graph, kandidaten in tabellen:
        prompt = _prompt(tabelle, graph)
        try:
            antwort = frage(prompt)
        except (urllib.error.URLError, TimeoutError, OSError) as fehler:
            print(f"  FEHLER {dok_id}/{tabelle.tabelle_id}: {fehler}")
            laeufe.append({"dokument": dok_id, "tabelle": tabelle.tabelle_id,
                           "fehler": str(fehler)})
            continue
        modell = _parse(antwort["antwort_roh"])
        laeufe.append({"dokument": dok_id, "tabelle": tabelle.tabelle_id,
                       "prompt_sha": antwort["prompt_sha"],
                       "dauer_s": antwort["dauer_s"],
                       "cache_hit": antwort.get("cache_hit", False),
                       "zeilen_im_prompt": len(tabelle.datenzeilen),
                       "zeilen_beantwortet": len(modell.get("zeilen", {})),
                       "spalten_beantwortet": len(modell.get("spalten", {})),
                       "arm_dimension": modell.get("arm_dimension"),
                       "outcome_dimension": modell.get("outcome_dimension"),
                       "zeitpunkt_dimension": modell.get("zeitpunkt_dimension"),
                       "antwort_gueltig": bool(modell.get("zeilen"))})
        print(f"  {dok_id}/{tabelle.tabelle_id}: {len(modell.get('zeilen', {}))}/"
              f"{len(tabelle.datenzeilen)} Zeilen, Arm-Dimension "
              f"{modell.get('arm_dimension')}, {antwort['dauer_s']}s")
        semantik[(dok_id, tabelle.tabelle_id)] = modell

    kontext = {r["record_id"]: r
               for r in json.loads(KONTEXT.read_text(encoding="utf-8"))["kontext"]}

    zaehler = {"korrekt": 0, "falsch": 0, "mehrdeutig": 0, "abgelehnt": 0,
               "nicht_beantwortet": 0}
    dimensionen = {"zahl": 0, "arm": 0, "outcome": 0, "zeitpunkt": 0}
    faelle = []

    for a in anker:
        dok_id = a["dokument_id"]
        erwartet_outcome = kontext.get(a["record_id"], {}).get("outcome", "")
        treffer = []
        for d, tabelle, graph, kandidaten in tabellen:
            if d != dok_id:
                continue
            modell = semantik.get((d, tabelle.tabelle_id), {})
            for kandidat in kandidaten:
                if abs(kandidat.zahl - a["pruefwert"]) > a["toleranz"] + 1e-9:
                    continue
                if not (modell.get("zeilen") or {}):
                    treffer.append({"tabelle": tabelle.tabelle_id,
                                    "zeile": kandidat.zeile, "spalte": kandidat.spalte,
                                    "abgelehnt": True, "ohne_antwort": True,
                                    "begruendung": "Modellantwort fehlt oder ist abgeschnitten"})
                    continue
                s = _semantik(modell, kandidat.zeile, kandidat.spalte)
                # Der Ankerarm (intervention/comparator) wird deterministisch auf
                # den Armnamen des Records abgebildet; das Modell nennt das
                # Tabellenwort, nicht unsere Vokabel.
                arm_name_record = kontext.get(a["record_id"], {}).get(a["arm"], "")
                abgelehnt = (s["konfidenz"] < KONFIDENZ_SCHWELLE
                             or not _norm(s["arm"])
                             or not s["outcome"])
                if abgelehnt:
                    treffer.append({"tabelle": tabelle.tabelle_id,
                                    "zeile": kandidat.zeile, "spalte": kandidat.spalte,
                                    "abgelehnt": True, "konfidenz": s["konfidenz"],
                                    "arm": s["arm"], "outcome": s["outcome"][:50],
                                    "begruendung": f"Konfidenz {s['konfidenz']:.2f}, "
                                                   f"Arm '{s['arm']}'"})
                    continue
                arm_ok = _gleich(s["arm"], arm_name_record)
                outcome_ok = _gleich(s["outcome"], erwartet_outcome)
                struktur = " ".join([graph.label(kandidat.zeile),
                                     graph.gruppe(kandidat.zeile),
                                     " ".join(graph.kopf(kandidat.spalte))])
                zeitpunkt_ok = bool(s["zeitpunkt"]) and _gleich(s["zeitpunkt"], struktur)
                zahl_ok = True  # Kandidat traegt den Wert, nicht das Modell
                voll = arm_ok and outcome_ok and zeitpunkt_ok and zahl_ok
                for name, wert in (("zahl", zahl_ok), ("arm", arm_ok),
                                   ("outcome", outcome_ok), ("zeitpunkt", zeitpunkt_ok)):
                    dimensionen[name] += 1 if wert else 0
                treffer.append({"tabelle": tabelle.tabelle_id,
                                "zeile": kandidat.zeile, "spalte": kandidat.spalte,
                                "abgelehnt": False, "konfidenz": s["konfidenz"],
                                "arm": s["arm"], "outcome": s["outcome"][:60],
                                "zeitpunkt": s["zeitpunkt"][:40],
                                "arm_dimension": s["arm_dimension"],
                                "zeitpunkt_dimension": s["zeitpunkt_dimension"],
                                "arm_ok": arm_ok, "outcome_ok": outcome_ok,
                                "zeitpunkt_ok": zeitpunkt_ok, "zahl_ok": zahl_ok,
                                "vollstaendig": voll})

        vollstaendig = any(t.get("vollstaendig") for t in treffer)
        alle_abgelehnt = bool(treffer) and all(t.get("abgelehnt") for t in treffer)
        ohne_antwort = bool(treffer) and all(t.get("ohne_antwort") for t in treffer)
        if vollstaendig:
            ergebnis = "korrekt"
        elif not treffer or ohne_antwort:
            ergebnis = "nicht_beantwortet"
        elif alle_abgelehnt:
            ergebnis = "abgelehnt"
        elif len(treffer) > 1:
            ergebnis = "mehrdeutig"
        else:
            ergebnis = "falsch"
        zaehler[ergebnis] += 1
        faelle.append({"record_id": a["record_id"], "dokument": dok_id,
                       "arm": a["arm"], "field": a["field"],
                       "pruefwert": a["pruefwert"],
                       "erwartetes_outcome": erwartet_outcome[:60],
                       "ergebnis": ergebnis, "bewertungen": treffer[:6],
                       "kandidaten": len(treffer)})

    ergebnis = {
        "zweck": "Pilot A: semantische Zuordnung (Arm/Outcome/Zeitpunkt) durch Modell",
        "freigabe": {"dokumente": list(DOKUMENTE), "modell": MODELL,
                     "temperatur": TEMPERATUR, "seed": SEED, "denken": DENKEN,
                     "konfidenz_schwelle": KONFIDENZ_SCHWELLE,
                     "zahlenextraktion": "deterministisch aus dem XML"},
        "tabellen": [t[1].tabelle_id for t in tabellen],
        "laeufe": laeufe,
        "anker": len(anker),
        "ergebnis": zaehler,
        "treffer_je_dimension": dimensionen,
        "vorher_regelbasiert": {"korrekt": 0, "mehrdeutig": 20, "falsch": 0,
                                "abgelehnt": 0, "nicht_beantwortet": 0},
        "faelle": faelle,
    }
    (OUT / "v22p_08_pilot.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
