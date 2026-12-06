"""Schritt 56: Stufe 2 — Dekomposition je Record x Tabelle (Vorbereitung).

Ein Aufruf bekommt **eine** Tabelle eines Trials, den Auftrag des Records
(Outcome, Arme, Ziel-Zeitpunkt, Ziel-Felder) und die Regeln, die die
Fehlersektion (Schritt 54) belegt hat:

- Ziel-Felder: nur was der Auftrag verlangt (42 der 50 FP waren Felder, die er
  nicht verlangte),
- Gruppengroesse: randomisiertes/zugeteiltes N je Arm; ein analysiertes N aus
  `mean ± SE (n)` oder eine MMRM-Population ist keine Gruppengroesse,
  Spaltenkopf-N nur, wenn die Zeile kein eigenes N druckt,
- Vorzeichen: aus dem gedruckten Zeichen uebernehmen, auch bei
  "change from baseline",
- Vollstaendigkeit: jede Zeile mit Bezug zum Ziel-Outcome wird entweder
  belegt oder unter `abstain` mit Grund verneint (14 der 22 FN waren Felder,
  die gar nicht ausgegeben wurden).

Ohne `--lauf` wird nichts gesendet: `--pruefen` baut alle Prompts, zaehlt die
Aufrufe und schreibt Hashes. Ein Lauf braucht ausdrueckliche Freigabe
(Kontingent: 2-3 Netzlaeufe je Frage).

Der Nachlauf ist deterministisch und ohne Modell: `filtere_antwort` wendet den
Ziel-Feldsatz und den korrigierten Zitat-Gatekeeper (Schritt 54) an.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

from extended_benchmark import run_extended_extraction as R  # noqa: E402
from research_agent.config import get_config  # noqa: E402

import auftragsstatus as Z  # noqa: E402
import evidenz as EV  # noqa: E402
import jats_eingabe as E  # noqa: E402
import jats_tabellen as JT  # noqa: E402

LAUF = ROOT / "experiments" / "v8" / "run_dekomposition"
MODELL = "glm"
EFFORT = "low"
BUDGET = 12000

REGELN = (
    "\nYou see exactly one table of one trial. Report only the target fields named "
    "above, for the target timepoint named above.\n"
    "Rules (binding):\n"
    "1. Fields: report a field only if it is listed in TARGET FIELDS. If only group "
    "sizes are requested, report no mean and no standard deviation, even if the "
    "table prints them.\n"
    "2. Timepoint: use the column whose header carries the target timepoint. Never "
    "take a value from another timepoint column of the same row.\n"
    "3. Group size: report the number of participants allocated or randomised per "
    "arm. An analysed n (for example the number after a mean such as '2.46 +/- 0.07 "
    "(209)' or a per-protocol subset) is NOT a group size. A header '(n = 41)' is "
    "the arm size of that column; if the row prints its own participant count for "
    "the arm, prefer that count.\n"
    "4. Sign: copy the printed sign. In rows or columns headed 'change from "
    "baseline', 'reduction' or 'decrease', the printed minus sign belongs to the "
    "value; never drop it and never add one that is not printed.\n"
    "5. Completeness: every row of this table that reports the target outcome must "
    "either produce its cells or appear in 'abstain' with the row label and a short "
    "reason. A row you skip without an abstain entry counts as an omission.\n"
    "Answer with one JSON object: {\"cells\": [...], \"abstain\": [{\"row\": \"...\", "
    "\"reason\": \"...\"}]}. An empty cells list is allowed when the table does not "
    "report the outcome; then the abstain list must say why."
)

TEXT_BELEG = (
    "\nThese cells come from the running text: set \"source_table_id\": \"text\" and "
    "quote the sentence verbatim in \"verbatim_quote\"."
)

BELEG = (
    "\nEvidence (binding): every cell names its source. Each cell object carries "
    '"source_table_id": "<the id printed in brackets above this table>", '
    '"row_label": "<the row label copied character for character>", '
    '"col_label": "<the column header path copied character for character>", '
    '"verbatim_quote": "<the exact string from that row that contains the number and '
    'its sign>". Copy the number and its sign from that quote; never retype it. A '
    "cell without a verbatim quote from this table is discarded."
)


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def kern_records(records: list[dict]) -> list[dict]:
    kern = set(json.loads((ROOT / "audits" / "goldluecken_20261205" / "paarweise_kern.json")
                          .read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    return [r for r in records
            if r["record_id"] in kern and (r.get("document") or {}).get("id") in xml]


def text_von(record: dict, cache: dict[str, str]) -> str:
    datei = REPO / ((record.get("document") or {}).get("path") or "")
    if str(datei) not in cache:
        cache[str(datei)] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[str(datei)]


def felder_ohne_tabelle(record: dict, gewaehlt: list[dict]) -> list[str]:
    """Ziel-Felder, fuer die keine gewaehlte Tabelle eine passende Zeile hat.

    Geprueft wird die **Zeile**, nicht der Wert: fuer Zaehlfelder braucht es eine
    Zeile mit Outcome-Bezug und Zahlen, fuer `mean`/`standard_deviation` eine
    solche mit Klammer oder `+-`. Fehlt sie, ist der Wert womoeglich nur im
    Fliesstext gedruckt — dann bekommt der Record einen Textblock. Das ist die
    kalte Stelle aus der Fehlersektion: 7 der 22 FN standen nur im Fliesstext.
    """
    begriffen = E.begriffe(record)
    fehlend = []
    for feld in E.ziel_felder(record, "auftrag"):
        statistik = feld.endswith(("mean", "standard_deviation"))
        gefunden = False
        for t in gewaehlt:
            for zeile in t.get("zeilen") or []:
                label = (zeile.get("label") or "").lower()
                if not label or not any(b in label for b in begriffen):
                    continue
                werte = [w for w in (zeile.get("werte") or [])[1:] if w]
                if statistik:
                    gefunden = any("(" in w or "\u00b1" in w for w in werte)
                else:
                    gefunden = any(any(c.isdigit() for c in w) for w in werte)
                if gefunden:
                    break
            if gefunden:
                break
        if not gefunden:
            fehlend.append(feld)
    return fehlend


def textblock(record: dict, text: str) -> dict:
    """Kompakter Ergebnis-Fliesstext: Absaetze mit den meisten Begriffstreffern."""
    begriffen = E.begriffe(record)
    gewertet = [(E.treffer(p, begriffen), i, p) for i, p in enumerate(E.absaetze_zerlegen(text))]
    gewertet = sorted((a for a in gewertet if a[0] > 0), key=lambda a: (-a[0], a[1]))
    gewaehlt, verbraucht = [], 0
    for _punkte, _i, p in gewertet:
        if verbraucht + len(p) > 6000:
            continue
        gewaehlt.append(p)
        verbraucht += len(p)
        if len(gewaehlt) >= 5:
            break
    return {"kennung": "text", "tabelle": None, "text": "\n\n".join(gewaehlt)[:6000]}


def bloecke(record: dict, tabellen: dict[str, list[dict]], cache: dict[str, str]) -> list[dict]:
    """Ein Block je relevanter Tabelle, plus Textblock fuer offene Felder.

    Dieselbe Tabellenauswahl wie Stufe 1 (`jats_eingabe.waehle_tabellen`), damit
    die Dekomposition nichts anderes sieht als der A/B-Lauf — nur verteilt. Der
    Textblock kommt nur dazu, wenn mindestens ein Ziel-Feld in den gewaehlten
    Tabellen keine passende Zeile hat (oder gar keine Tabelle gewaehlt wurde).
    """
    pmcid = (record.get("document") or {}).get("id") or ""
    text = text_von(record, cache)
    gewaehlt, _ausgelassen = E.waehle_tabellen(tabellen.get(pmcid, []),
                                               E.begriffe(record), int(BUDGET * 0.75))
    liste = [{"kennung": f"t{t['index']}", "tabelle": t, "text": JT.als_text(t)}
             for t in gewaehlt]
    offen = felder_ohne_tabelle(record, gewaehlt)
    # Der Textblock kommt **immer** dazu: 7 der 22 FN aus Arm B standen nur im
    # Fliesstext, und jede Studie nennt ihre Armgroessen auch narrativ. Die
    # Tabellenblaetter gehen trotzdem zuerst raus (siehe `plan`), damit die
    # Hauptmessung nicht an den Textblocken haengt.
    block = textblock(record, text)
    block["offene_felder"] = offen
    if block["text"].strip():
        liste.append(block)
    return liste


def prompt_fuer(record: dict, block: dict) -> str:
    kopf = E.kopfzeile(record, "auftrag")
    if block.get("tabelle") is None:
        teil = ("\nERGEBNIS-ABSCHNITTE (Fliesstext, keine Tabelle):\n"
                f"{block['text']}\n" + TEXT_BELEG)
    else:
        teil = f"\nTABELLE (genau diese):\n{block['text']}\n"
    return kopf + teil + REGELN + BELEG


def plan(records: list[dict]) -> list[dict]:
    tabellen = JT.alle_tabellen()
    cache: dict[str, str] = {}
    auftraege = []
    for rec in records:
        # Tabellen zuerst, Textblock zuletzt: ein Abbruch trifft dann die
        # Ergaenzung, nicht die Hauptmessung.
        bloecke_rec = sorted(bloecke(rec, tabellen, cache),
                             key=lambda b: b["tabelle"] is None)
        for block in bloecke_rec:
            auftraege.append({"record_id": rec["record_id"], "block": block["kennung"],
                              "kennung": f"{rec['record_id']}|{block['kennung']}",
                              "prompt": prompt_fuer(rec, block),
                              "tabelle": (block["tabelle"] or {}).get("id") or "text",
                              "offene_felder": block.get("offene_felder") or [],
                              "ziel_felder": E.ziel_felder(rec, "auftrag")})
    return auftraege


def pruefe(records: list[dict]) -> dict:
    auftraege = plan(records)
    LAUF.mkdir(parents=True, exist_ok=True)
    zeilen = [{
        "record_id": a["record_id"], "block": a["block"], "tabelle": a["tabelle"],
        "prompt_zeichen": len(a["prompt"]),
        "sha": hashlib.sha256(a["prompt"].encode("utf-8")).hexdigest(),
        "hat_felder": "ZIEL-FELDER (" in a["prompt"],
        "hat_regeln": "Completeness" in a["prompt"] and "abstain" in a["prompt"],
        "hat_beleg": "verbatim_quote" in a["prompt"],
    } for a in auftraege]
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8")
    je_record = {}
    for a in auftraege:
        je_record[a["record_id"]] = je_record.get(a["record_id"], 0) + 1
    verteilung = {}
    for n in je_record.values():
        verteilung[n] = verteilung.get(n, 0) + 1
    return {
        "records": len(records), "auftraege": len(auftraege),
        "felder_ok": sum(1 for z in zeilen if z["hat_felder"]),
        "regeln_ok": sum(1 for z in zeilen if z["hat_regeln"]),
        "beleg_ok": sum(1 for z in zeilen if z["hat_beleg"]),
        "prompt_min": min(z["prompt_zeichen"] for z in zeilen),
        "prompt_max": max(z["prompt_zeichen"] for z in zeilen),
        "bloecke_je_record": dict(sorted(verteilung.items())),
        "records_mit_text_block": len({a["record_id"] for a in auftraege if a["block"] == "text"}),
        "text_bloecke": sum(1 for a in auftraege if a["block"] == "text"),
        "records_mit_offenen_feldern": len({a["record_id"] for a in auftraege if a["offene_felder"]}),
    }


def filtere_antwort(content: str, record: dict, tabellen: list[dict],
                    gatekeeper: bool = True) -> dict:
    """Nachlauf: Ziel-Feldsatz und (optional) Zitat-Gatekeeper, ohne Modell."""
    zellen, fehler = EV.parse_zellen(content or "")
    felder = E.ziel_felder(record, "auftrag")
    im_auftrag = E.nur_ziel_felder(zellen, felder)
    verworfen_feld = len(zellen) - len(im_auftrag)
    if gatekeeper:
        behalten, gruende = EV.filtere(im_auftrag, tabellen)
    else:
        behalten, gruende = im_auftrag, {}
    return {"zellen": behalten, "fehler": fehler, "ausserhalb_auftrag": verworfen_feld,
            "gatekeeper": dict(gruende), "ziel_felder": felder}


def schreibe_plan(records: list[dict], befund: dict) -> Path:
    """Plan und Kosten als Markdown — Grundlage fuer die Freigabe."""
    aus = ROOT / "audits" / "goldluecken_20261205"
    aus.mkdir(parents=True, exist_ok=True)
    md = [
        "# Stufe 2 — Dekomposition: Plan und Kosten (kein Lauf)",
        "",
        f"`56_dekomposition.py --pruefen`, {befund['records']} Kern-Records. "
        "Ein Aufruf je (Record x relevante Tabelle); die Auswahl ist dieselbe wie in "
        "`jats_eingabe.waehle_tabellen` (Stufe 1), nur verteilt.",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Records | {befund['records']} |",
        f"| **Aufrufe (API-Kosten)** | **{befund['auftraege']}** |",
        f"| Records mit Textblock statt Tabelle | {befund['records_mit_text_block']} |",
        f"| Prompt-Laenge min / max | {befund['prompt_min']} / {befund['prompt_max']} Zeichen |",
        f"| Ziel-Felder im Prompt | {befund['felder_ok']}/{befund['auftraege']} |",
        f"| Regeln + Abstinenzpflicht | {befund['regeln_ok']}/{befund['auftraege']} |",
        f"| Belegpflicht | {befund['beleg_ok']}/{befund['auftraege']} |",
        "",
        "| Tabellen je Record | Records |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in befund["bloecke_je_record"].items()],
        "",
        "Zum Vergleich: der A/B-Lauf brauchte 114 Aufrufe (57 Records x 2 Arme) mit "
        "13 733-15 254 Zeichen Prompt in Arm B. Die Dekomposition braucht mehr Aufrufe, "
        "aber je Aufruf weniger Kontext.",
        "",
        "## Regeln, die im Prompt stehen",
        "",
        "1. Nur Zielfelder; keine Mean/SD, wenn nur group_size verlangt ist.",
        "2. Zeitpunkt nur aus der Spalte, deren Kopf den Ziel-Zeitpunkt traegt.",
        "3. group_size = zugeteiltes/randomisiertes N je Arm; analysiertes N "
        "(nach `mean +/- SE (n)`) und MMRM-Population sind keine Gruppengroesse; "
        "Spaltenkopf-N nur, wenn die Zeile kein eigenes N druckt.",
        "4. Vorzeichen aus dem gedruckten Zeichen, auch bei 'change from baseline'.",
        "5. Vollstaendigkeit: jede Zeile mit Bezug zum Ziel-Outcome entweder belegen "
        "oder unter `abstain` verneinen.",
        "",
        "## Offene Entscheidung vor dem Lauf",
        "",
        "Die Regel 3 ist bewusst konservativ: sie nimmt das Spaltenkopf-N nur, wenn die "
        "Zeile kein eigenes N druckt. In drei Zellen (Table 2, PMC5433345) goldet der "
        "Standard 38 bzw. 37 Teilnehmer, der Spaltenkopf nennt 41 bzw. 42. Welche Zahl "
        "die richtige ist, entscheidet der Lauf nicht — das braucht eine "
        "Gold-Entscheidung.",
        "",
        "## Was der Lauf nicht zeigt",
        "",
        "- Je Record kommt ein Ergebnis-Fliesstext-Block dazu (Ziel: die 7 FN, die "
        "nur im Fliesstext standen). Die Tabellenblocke laufen zuerst.",
        "- Ohne die Ziel-Felder-Regel im Nenner (Schritt 55: F1 0,9282 im Trockenlauf) "
        "misst Stufe 2 gegen 42 strukturell unerreichbare FP.",
        "- Ein Aufruf je Tabelle erhoeht die Zahl der Zellen; die Precision kann "
        "sinken, wenn mehrere Tabellen dieselbe Zeile zeigen. Der Nachlauf "
        "(`filtere_antwort`) raeumt nur Felder auf, keine Dubletten.",
        "",
    ]
    ziel = aus / "dekomposition.md"
    ziel.write_text("\n".join(md) + "\n", encoding="utf-8")
    return ziel


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pruefen", action="store_true", help="nur Prompts bauen, kein Netz")
    parser.add_argument("--lauf", action="store_true", help="Netzlauf (braucht Freigabe)")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()

    records = kern_records(lade_records())
    befund = pruefe(records)
    print(f"{befund['records']} Records | {befund['auftraege']} Aufrufe | "
          f"Ziel-Felder {befund['felder_ok']}/{befund['auftraege']} | "
          f"Regeln {befund['regeln_ok']}/{befund['auftraege']} | "
          f"Beleg {befund['beleg_ok']}/{befund['auftraege']} | "
          f"Prompts {befund['prompt_min']}-{befund['prompt_max']} Zeichen", flush=True)
    print(f"Blöcke je Record: {befund['bloecke_je_record']} | "
          f"Textblock statt Tabelle: {befund['records_mit_text_block']} Records", flush=True)
    if befund["felder_ok"] != befund["auftraege"] or befund["regeln_ok"] != befund["auftraege"]:
        print("ABBRUCH: Prompt ohne Feld- oder Regelblock", flush=True)
        return 2
    plan_datei = schreibe_plan(records, befund)
    print(f"Plan: {plan_datei.relative_to(ROOT)}", flush=True)
    if not args.lauf:
        print("PRUEFUNG: keine Anfrage gesendet")
        return 0

    auftraege_plan = plan(records)
    spec = dict(R.MODELS[MODELL])
    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    nach_kennung = {a["kennung"]: a for a in auftraege_plan}
    ziel_datei = LAUF / "antworten.jsonl"
    kennungen = [a["kennung"] for a in auftraege_plan]
    zustand = Z.lade_zustand(kennungen, antworten=ziel_datei,
                             pruefe_inhalt=lambda e: bool(str(e.get("content") or "").strip()))
    ausstehend = [k for k in kennungen if zustand[k]["zustand"] is Z.Zustand.OFFEN]
    print(f"{len(kennungen) - len(ausstehend)} erledigt, {len(ausstehend)} offen, "
          f"{args.workers} Threads", flush=True)

    schreibsperre = threading.Lock()
    auftraege = [Z.Auftrag(kennung=k, record_id=nach_kennung[k]["record_id"],
                           arm=nach_kennung[k]["block"]) for k in ausstehend]

    def ruf(auftrag: Z.Auftrag) -> dict:
        ergebnis = dict(R._call_once(spec, nach_kennung[auftrag.kennung]["prompt"], key, base,
                                     timeout=300.0, reasoning_effort=EFFORT))
        ergebnis["reasoning_effort"] = EFFORT
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {"record_id": auftrag.record_id, "block": auftrag.arm, "model": MODELL,
                 "http_status": ergebnis.get("http_status"),
                 "content": ergebnis.get("content") or "",
                 "finish_reason": ergebnis.get("finish_reason"),
                 "completion_tokens": ergebnis.get("completion_tokens"),
                 "reasoning_tokens": ergebnis.get("reasoning_tokens"),
                 "request_id": ergebnis.get("request_id"),
                 "versuche": auftrag.versuche, "elapsed_s": ergebnis.get("elapsed_s")}
        with schreibsperre:
            with ziel_datei.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                fh.flush()

    politik = Z.Politik(max_versuche=4, leer_max_versuche=2,
                        max_parallel=args.workers, start_parallel=args.workers)
    bericht = Z.verarbeite(auftraege, ruf, politik=politik,
                           protokoll=Z.Protokoll(LAUF / "aufrufe.jsonl"),
                           bei_erfolg=bei_erfolg, parallel=args.workers)
    zusammenfassung = bericht.als_dict()
    zusammenfassung.update({"auftraege_gesamt": len(kennungen), "effort": EFFORT})
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
          f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
