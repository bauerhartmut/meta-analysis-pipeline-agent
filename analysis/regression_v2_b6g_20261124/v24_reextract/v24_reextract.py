"""Selektive Neu-Extraktion plausibler V2-Vorhersagen (Experiment 10).

Frage: Lassen sich bereits belegte, plausibel wirkende V2-Werte durch eine
unabhaengige, feldweise Neu-Extraktion korrigieren, ohne mehr richtige Werte
zu zerstoeren?

Ablauf:

    1. Auswahl   Stichprobe plausibler V2-Zellen, je Feld gleich gross und
                 ueber Dokumente gestreut.
    2. Kontext   Feldbezogener Auszug: Tabellenzeilen und Saetze, die Endpunkt
                 oder Arm nennen, mit Kopfpfaden; 7 000 Zeichen Budget.
    3. Extraktion Ein Aufruf je Zelle. Der V2-Wert wird **nicht** gezeigt,
                 damit die zweite Extraktion ihn nicht bestaetigt.
    4. Vergleich  Neu gegen V2 und gegen Gold: korrigiert, geschaedigt,
                 beide falsch, kein Gold.
    5. Varianten  D ersetzt bei Abweichung, E nur bei Deckung zweier Laeufe.

Keine Evidence-Vetos, keine Aenderung an Gold, Matching oder Scorer. Der
V2-Wert dient nur dem Vergleich, nie als Prompt-Inhalt.

Aufruf:
    python .../v24_reextract.py --je-feld 20
    python .../v24_reextract.py --je-feld 20 --lauf 2
    python .../v24_reextract.py --je-feld 3 --trocken
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
V23 = REPO / "analysis/regression_v2_b6g_20261124/v23_twopass"
BASELINE = V23 / "predictions_v23b_dev379.jsonl"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(V23))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"))

import v23_two_pass as w  # noqa: E402
from research_agent.harness_v4.retrieval.index import _without_tables  # noqa: E402
from research_agent.harness_v3.model_run import (  # noqa: E402
    DEFAULT_MODEL,
    TudaChatClient,
    parse_json_reply,
)
from research_agent.harness_v3.evaluation import zahl  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402

KONTEXT_ZEICHEN = 7000

STAT_MUSTER = {
    "mean": r"\bmean|average",
    "standard_deviation": r"\bsd\b|s\.d\.|standard deviation|±",
    "group_size": r"\bn\b|number|patients|participants|randomi[sz]ed",
    "events": r"\bevents?\b|deaths?|responders?|cases?\b",
}

SYSTEM = (
    "Du liest einen klinischen Studienbericht und nennst genau eine Zahl. "
    "Es gelten drei Regeln:\n"
    "1. Nenne nur einen Wert, der woertlich im Dokument steht; erfinde nichts.\n"
    "2. Nimm die gesuchte Kennzahl (Mittelwert, Streuung, Gruppengroesse oder "
    "Ereigniszahl) im genannten Arm. Ein Aenderungswert, ein Standardfehler "
    "oder ein CI-Rand ist diese Kennzahl nicht.\n"
    "3. Wenn das Dokument die Kennzahl nicht nennt oder mehrere Werte gleich "
    "gut passen, antworte mit null beziehungsweise markiere die Mehrdeutigkeit.\n"
    "Antworte nur mit dem JSON-Objekt."
)


def feldkontext(record: Dict[str, Any], document: Any, field: str) -> Tuple[str, Dict[str, int]]:
    """Feldbezogener Auszug: was Endpunkt, Arm oder Kennzahl nennt."""
    terms = q.outcome_terms(record)
    context = record.get("context") or {}
    arm = field.split("_")[0]
    arm_name = str(context.get("intervention" if arm == "intervention" else "comparator") or "")
    alias = q.arm_lexicon(arm_name)
    stat = next((muster for schluessel, muster in STAT_MUSTER.items()
                 if field.endswith(schluessel)), "")
    bloecke: List[Tuple[float, int, str]] = []
    order = 0

    for section in document.sections:
        prose = _without_tables(document, section.text,
                               section.char_start, section.char_end).strip()
        if not prose:
            continue
        kopf = section.heading or ""
        for satz in re.split(r"(?<=[.!?])\s+", prose):
            satz = satz.strip()
            if len(satz) < 30 or not q.NUMBER_RE.search(satz):
                continue
            score = 0.0
            score += 2.0 * q.zeilen_ueberlappung(record, terms, satz)
            if alias and len(alias & set(q.tokens(satz))) >= 1:
                score += 1.5
            if stat and re.search(stat, satz, re.I):
                score += 1.0
            if kopf and re.search(r"\bresult|finding|outcome|efficacy", kopf, re.I):
                score += 0.5
            if score <= 0:
                continue
            bloecke.append((score, order, f"[{kopf}] {satz}" if kopf else satz))
            order += 1

    for table in document.tables:
        caption = f"{table.label} {table.caption}".strip()
        pfade = q.pfade_fuer_tabelle(table)
        for row in table.rows:
            if not row:
                continue
            zeile = " | ".join(
                (f"{' / '.join(pfade[col])}={cell.text}" if col < len(pfade) else cell.text)
                for col, cell in enumerate(row))
            score = 1.0
            score += 2.0 * q.zeilen_ueberlappung(record, terms, zeile[:400])
            score += 1.0 * q.zeilen_ueberlappung(record, terms, caption)
            if stat and re.search(stat, zeile, re.I):
                score += 1.5
            if alias and len(alias & set(q.tokens(zeile))) >= 1:
                score += 0.5
            if not q.NUMBER_RE.search(zeile):
                continue
            bloecke.append((score, order, f"Tabelle {caption} | {zeile}"))
            order += 1

    bloecke.sort(key=lambda item: (-item[0], item[1]))
    gewaehlt, used = [], 0
    for block in bloecke:
        if used + len(block[2]) > KONTEXT_ZEICHEN:
            continue
        gewaehlt.append(block)
        used += len(block[2])
    gewaehlt.sort(key=lambda item: item[1])
    return "\n".join(b[2] for b in gewaehlt), {"bloecke": len(bloecke),
                                              "gewaehlt": len(gewaehlt),
                                              "zeichen": used}


def baue_prompt(record: Dict[str, Any], field: str, kontext: str) -> List[Dict[str, str]]:
    context = record.get("context") or {}
    arm = field.split("_")[0]
    arm_name = str(context.get("intervention" if arm == "intervention" else "comparator") or "")
    zeilen = [
        "Record:",
        f"- Intervention: {context.get('intervention') or ''}",
        f"- Comparator: {context.get('comparator') or ''}",
        f"- Outcome: {context.get('outcome') or ''}",
        f"- Outcome-Typ: {context.get('outcome_type') or ''}",
        f"- Zeitpunkt-Ziel: {(record.get('timepoint') or {}).get('target') or 'nicht angegeben'}",
        "",
        f"Gesuchtes Feld: {field}",
        f"- {w.FELD_BEDEUTUNG[field]}",
        f"- Arm: {arm} ({arm_name})",
        "",
        "Dokumentauszug:",
        "<<<",
        kontext,
        ">>>",
        "",
        "Antworte mit genau diesem JSON:",
        '{"value": 12.3, "stelle": "Tabelle 2, Zeile Anxiety, Woche 8", "mehrdeutig": false}',
        "Wenn die Kennzahl nicht im Auszug steht: {\"value\": null}. "
        "Wenn mehrere Werte gleich gut passen: \"mehrdeutig\": true und den "
        "wahrscheinlichsten Wert.",
    ]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n".join(zeilen)}]


def pruefe(antwort: Any, field: str, bekannt: Dict[str, float]
           ) -> Tuple[Optional[float], str, Optional[str]]:
    """Werteform pruefen. Negative Mittelwerte sind zulaessig (Skalen)."""
    if not isinstance(antwort, dict):
        return None, "", "antwort_kein_objekt"
    wert = antwort.get("value")
    if wert is None:
        return None, "", None
    try:
        nummer = float(wert)
    except (TypeError, ValueError):
        return None, "", "kein_zahlenwert"
    if not math.isfinite(nummer):
        return None, "", "wert_nan"
    stelle = str(antwort.get("stelle") or "")[:200]
    if field.endswith(("group_size", "events")):
        if abs(nummer - round(nummer)) > 1e-9 or nummer < 0:
            return None, stelle, "zaehler_ungueltig"
    if field.endswith("group_size") and nummer == 0:
        return None, stelle, "gruppengroesse_null"
    if field.endswith("standard_deviation") and nummer < 0:
        return None, stelle, "streuung_negativ"
    if field.endswith("_mean") and re.search(
            r"\b(change|changes|delta|difference)\b", stelle, re.I):
        return None, stelle, "aenderungswert_als_mittelwert"
    if field.endswith("_events"):
        arm = field.split("_")[0]
        groesse = bekannt.get(f"{arm}_group_size")
        if groesse is not None and nummer > groesse:
            return None, stelle, "ereignisse_ueber_gruppengroesse"
    return nummer, stelle, None


def kandidatenzellen(je_feld: int) -> List[Dict[str, Any]]:
    """Plausible V2-Zellen, je Feld gleich gross, ueber Dokumente gestreut."""
    records = w.lade_records()
    v2 = w.v2_zellen()
    je_dokument: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for record in records:
        rid = str(record["record_id"])
        doc_id = str((record.get("document") or {}).get("id") or "")
        bekannt = v2.get(rid, {})
        bad = w.unplausible(bekannt)
        for field, wert in bekannt.items():
            if field in bad or field not in w.FIELDS:
                continue
            je_dokument[field][doc_id].append({"record_id": rid, "field": field,
                                              "v2": wert, "document": doc_id})
    auswahl: List[Dict[str, Any]] = []
    for field in w.FIELDS:
        pro_doc = je_dokument[field]
        genommen = 0
        runde = 0
        while genommen < je_feld:
            added = False
            for doc_id in sorted(pro_doc):
                if runde < len(pro_doc[doc_id]) and genommen < je_feld:
                    auswahl.append(pro_doc[doc_id][runde])
                    genommen += 1
                    added = True
            if not added:
                break
            runde += 1
    return auswahl


async def laufe(zellen: Sequence[Dict[str, Any]], *, modell: str, trocken: bool,
                antwort_datei: Path, temperatur: float, max_tokens: int
                ) -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], List[Dict[str, Any]],
                           Dict[str, str]]:
    records = {str(r["record_id"]): r for r in w.lade_records()}
    docs = w.dokumente_laden([records[z["record_id"]] for z in zellen])
    v2 = w.v2_zellen()
    ergebnis: Dict[Tuple[str, str], Dict[str, Any]] = {}
    protokoll: List[Dict[str, Any]] = []
    prompts: Dict[str, str] = {}
    done = {}
    if antwort_datei.exists():
        for line in antwort_datei.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[(str(row["record_id"]), str(row["field"]))] = row
    client = None if trocken else TudaChatClient()
    try:
        with antwort_datei.open("a", encoding="utf-8") as handle:
            for zelle in zellen:
                rid, field = zelle["record_id"], zelle["field"]
                record = records[rid]
                doc = docs[str(record["document"]["id"])]
                kontext, volumen = feldkontext(record, doc, field)
                messages = baue_prompt(record, field, kontext)
                prompts[f"{rid}|{field}"] = messages[1]["content"]
                if trocken:
                    if len(prompts) == 1:
                        (OUT / "prompt_trocken.txt").write_text(
                            messages[1]["content"], encoding="utf-8")
                    protokoll.append({"record_id": rid, "field": field,
                                      "status": "trocken", **volumen})
                    continue
                schluessel = (rid, field)
                if schluessel in done:
                    row = done[schluessel]
                    antwort, tokens = row.get("answer"), row
                else:
                    started = time.monotonic()
                    response = await client.chat(
                        messages, model=modell, temperature=temperatur,
                        max_tokens=max_tokens, reasoning_effort="low")
                    antwort = parse_json_reply(response["content"])
                    tokens = {"record_id": rid, "field": field,
                              "status": "ok" if antwort is not None else "kein_json",
                              "answer": antwort, "model": modell,
                              "prompt_sha": hashlib.sha256(
                                  messages[1]["content"].encode("utf-8")).hexdigest()[:16],
                              "prompt_tokens": response.get("prompt_tokens", 0),
                              "completion_tokens": response.get("completion_tokens", 0),
                              "reasoning_tokens": response.get("reasoning_tokens", 0),
                              "elapsed_s": round(time.monotonic() - started, 2),
                              "finish_reason": response.get("finish_reason", ""),
                              "temperatur": temperatur}
                    handle.write(json.dumps(tokens, ensure_ascii=False) + "\n")
                    handle.flush()
                bekannt = v2.get(rid, {})
                neu, stelle, ablehnung = pruefe(antwort, field, bekannt)
                ergebnis[schluessel] = {
                    "record_id": rid, "field": field, "v2": zelle["v2"],
                    "neu": neu, "stelle": stelle,
                    "mehrdeutig": bool((antwort or {}).get("mehrdeutig"))
                    if isinstance(antwort, dict) else False,
                    "abgelehnt": ([{"grund": ablehnung}] if ablehnung else []),
                }
                protokoll.append({"record_id": rid, "field": field,
                                  "status": tokens.get("status", ""), **volumen,
                                  "prompt_tokens": tokens.get("prompt_tokens", 0),
                                  "completion_tokens": tokens.get("completion_tokens", 0),
                                  "reasoning_tokens": tokens.get("reasoning_tokens", 0),
                                  "elapsed_s": tokens.get("elapsed_s", 0.0),
                                  "neu": ergebnis[schluessel]["neu"]})
    finally:
        if client is not None:
            await client.close()
    return ergebnis, protokoll, prompts


def klassifiziere(record: Dict[str, Any], field: str, wert: float) -> str:
    """Warum ist ein V2-Wert falsch? Nur aus Gold ableitbar, ohne Ermessen."""
    gold = {str(g["field"]): zahl(g.get("value"))
            for g in (record.get("gold") or {}).get("cells") or []
            if zahl(g.get("value")) is not None}
    if not gold:
        return "kein_gold"
    arm = field.split("_")[0]
    anderer_arm = "comparator" if arm == "intervention" else "intervention"
    gegenstueck = f"{anderer_arm}_{field.split('_', 1)[1]}"
    if gegenstueck in gold and abs(gold[gegenstueck] - wert) <= w.TOLERANZ:
        return "armfehler"
    for anderes in w.FIELDS:
        if anderes != field and anderes in gold and abs(gold[anderes] - wert) <= w.TOLERANZ:
            ende = anderes.split("_", 1)[1]
            if anderes.startswith(arm) and ende != field.split("_", 1)[1]:
                return "statistikfehler"
    return "unbekannt"


def bewerte_zellen(zellen: Sequence[Dict[str, Any]],
                   ergebnis: Dict[Tuple[str, str], Dict[str, Any]],
                   zweit: Optional[Dict[Tuple[str, str], Dict[str, Any]]] = None
                   ) -> Dict[str, Any]:
    records = {str(r["record_id"]): r for r in w.lade_records()}
    z = Counter()
    z_e = Counter()
    je_feld: Dict[str, Counter] = defaultdict(Counter)
    klassen: Counter = Counter()
    beispiele: List[Dict[str, Any]] = []
    for zelle in zellen:
        rid, field = zelle["record_id"], zelle["field"]
        eintrag = ergebnis.get((rid, field), {})
        neu = eintrag.get("neu")
        v2 = zelle["v2"]
        record = records[rid]
        gold = {str(g["field"]): zahl(g.get("value"))
                for g in (record.get("gold") or {}).get("cells") or []
                if zahl(g.get("value")) is not None}
        if field not in gold:
            z["kein_gold"] += 1
            je_feld[field]["kein_gold"] += 1
            continue
        wahr = gold[field]
        v2_richtig = abs(v2 - wahr) <= w.TOLERANZ
        if neu is None:
            z["neu_ohne_wert"] += 1
            je_feld[field]["neu_ohne_wert"] += 1
            continue
        neu_richtig = abs(neu - wahr) <= w.TOLERANZ
        if abs(neu - v2) <= w.TOLERANZ:
            z["einig"] += 1
            je_feld[field]["einig"] += 1
            continue
        z["abweichend"] += 1
        je_feld[field]["abweichend"] += 1
        if v2_richtig and not neu_richtig:
            z["geschaedigt"] += 1
            je_feld[field]["geschaedigt"] += 1
            if len(beispiele) < 20:
                beispiele.append({"art": "geschädigt", "record_id": rid, "feld": field,
                                  "v2": v2, "neu": neu, "gold": wahr})
        elif not v2_richtig and neu_richtig:
            z["korrigiert"] += 1
            je_feld[field]["korrigiert"] += 1
            if len(beispiele) < 20:
                beispiele.append({"art": "korrigiert", "record_id": rid, "feld": field,
                                  "v2": v2, "neu": neu, "gold": wahr,
                                  "v2_fehlerklasse": klassifiziere(record, field, v2)})
        else:
            z["beide_falsch"] += 1
            je_feld[field]["beide_falsch"] += 1
        if not v2_richtig:
            klassen[klassifiziere(record, field, v2)] += 1
        if zweit is not None:
            partner = zweit.get((rid, field), {}).get("neu")
            if partner is not None and abs(partner - neu) <= w.TOLERANZ:
                z["deckung_abweichend"] += 1
                # Variante E: ersetzen nur bei Deckung zweier Laeufe.
                z_e["ersetzt"] += 1
                if v2_richtig and not neu_richtig:
                    z_e["geschaedigt"] += 1
                elif not v2_richtig and neu_richtig:
                    z_e["korrigiert"] += 1
                else:
                    z_e["beide_falsch"] += 1
    return {"zaehlung": dict(z),
            "variante_e": dict(z_e),
            "je_feld": {f: dict(c) for f, c in je_feld.items()},
            "v2_fehlerklassen_bei_abweichung": dict(klassen),
            "beispiele": beispiele}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--je-feld", type=int, default=20)
    parser.add_argument("--trocken", action="store_true")
    parser.add_argument("--lauf", type=int, default=1, choices=(1, 2))
    parser.add_argument("--temperatur", type=float, default=None)
    parser.add_argument("--max-tokens", type=int, default=600)
    parser.add_argument("--modell", default=DEFAULT_MODEL)
    parser.add_argument("--ausgabe", default="")
    args = parser.parse_args()

    zellen = kandidatenzellen(args.je_feld)
    stempel = args.ausgabe or ("trocken" if args.trocken else f"f{args.je_feld}")
    lauf_suffix = "" if args.lauf == 1 else "_lauf2"
    antwort_datei = OUT / f"answers_v24{lauf_suffix}_{stempel}.jsonl"
    temperatur = args.temperatur if args.temperatur is not None else (
        0.0 if args.lauf == 1 else 0.7)

    gestartet = time.monotonic()
    ergebnis, protokoll, prompts = asyncio.run(laefe_wrapper(
        zellen, args.modell, args.trocken, antwort_datei, temperatur, args.max_tokens))

    zweit = None
    partner = (OUT / f"answers_v24_{stempel}.jsonl" if args.lauf == 2
               else OUT / f"answers_v24_lauf2_{stempel}.jsonl")
    if partner.exists():
        zweit = {}
        records = {str(r["record_id"]): r for r in w.lade_records()}
        v2 = w.v2_zellen()
        for line in partner.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rid, field = str(row["record_id"]), str(row["field"])
            neu, _, _ = pruefe(row.get("answer"), field, v2.get(rid, {}))
            zweit[(rid, field)] = {"neu": neu}

    analyse = bewerte_zellen(zellen, ergebnis, zweit)
    kosten = {
        "aufrufe": sum(1 for r in protokoll if r.get("status") == "ok"),
        "prompt_tokens": sum(r.get("prompt_tokens", 0) for r in protokoll),
        "completion_tokens": sum(r.get("completion_tokens", 0) for r in protokoll),
        "reasoning_tokens": sum(r.get("reasoning_tokens", 0) for r in protokoll),
        "sekunden": round(time.monotonic() - gestartet, 2),
        "kontext_zeichen_je_zelle": round(
            sum(r.get("zeichen", 0) for r in protokoll) / max(1, len(protokoll)), 1),
    }

    ausgabe = {
        "zweck": "Selektive Neu-Extraktion plausibler V2-Vorhersagen (Experiment 10)",
        "hinweis": ("Der V2-Wert war nicht Teil des Prompts. Gold dient nur der "
                    "Bewertung, nicht der Auswahl. Gold, Matching und Scorer "
                    "unveraendert; Test-Split unberuehrt."),
        "baseline": str(BASELINE.relative_to(REPO)),
        "zellen": len(zellen),
        "je_feld": args.je_feld,
        "lauf": args.lauf,
        "temperatur": temperatur,
        "modell": args.modell,
        "kosten": kosten,
        "analyse": analyse,
        "protokoll": protokoll,
    }
    suffix = f"_{stempel}"
    pfad = OUT / f"v24_reextract{suffix}{lauf_suffix}.json"
    pfad.write_text(json.dumps(ausgabe, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ausgabe.items() if k not in ("protokoll",)},
                     ensure_ascii=False, indent=1)[:3000])
    return 0


async def laefe_wrapper(zellen, modell, trocken, antwort_datei, temperatur, max_tokens):
    return await laufe(zellen, modell=modell, trocken=trocken,
                       antwort_datei=antwort_datei, temperatur=temperatur,
                       max_tokens=max_tokens)


if __name__ == "__main__":
    raise SystemExit(main())
