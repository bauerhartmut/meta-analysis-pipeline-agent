"""Experiment 16: modellgestuetzter, quellgebundener Korrekturpass.

Die 30 Konfliktkandidaten aus Experiment 15 werden eingefroren und mit SHA-256
abgesichert. Danach entscheidet das Modell je Kandidat genau eine von drei
Moeglichkeiten:

    behalten     - der bisherige V2-Wert bleibt,
    ersetzen     - der Wert der belegten Zelle tritt an seine Stelle,
    unentscheidbar.

Der Entscheidungsraum ist geschlossen: als Ersatzwert wird ausschliesslich der
eingefrorene Zellwert akzeptiert. Liefert das Modell eine andere Zahl, gilt der
Kandidat als abgelehnt ("fremdwert") und es wird nichts geaendert - so kann
keine Zahl ohne Quelle in die Vorhersage gelangen.

Kein Gold im Prompt. Baseline, Scorer und bestehende Ergebnisdateien bleiben
unveraendert; geschrieben wird nur `predictions_v30.jsonl`.

Aufruf:
    python .../v30_korrektur.py                 # Freeze pruefen/schreiben
    python .../v30_korrektur.py --trocken       # Prompts schreiben, kein Aufruf
    python .../v30_korrektur.py --lauf          # 30 Modellaufrufe
    python .../v30_korrektur.py --auswerten     # anwenden und bewerten
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V22Q = BASIS / "v22q_tabellenbewusst"
V25 = BASIS / "v25_source_recovery"
V29 = BASIS / "v29_fn_recovery"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25, V29):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import v29_recovery as v29  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions  # noqa: E402

FROZEN = HIER / "kandidaten_frozen.json"
ANTWORTEN = HIER / "antworten_v30.jsonl"
ERGEBNIS = HIER / "v30_korrektur.json"
PRED_OUT = HIER / "predictions_v30.jsonl"
PROMPTS = HIER / "prompts_alle.json"
PROMPT_BEISPIEL = HIER / "prompt_beispiel.txt"

FELD_BEDEUTUNG = {
    "mean": "Mittelwert",
    "standard_deviation": "Standardabweichung",
    "group_size": "Gruppengroesse (Anzahl Teilnehmer)",
    "events": "Anzahl Ereignisse",
}


def feld_bedeutung(field: str) -> str:
    art = field.split("_", 1)[1] if "_" in field else field
    return FELD_BEDEUTUNG.get(art, art)


# ------------------------------------------------------------------ Freeze
def baue_freeze() -> Dict[str, Any]:
    """Die Konfliktkandidaten aus v29 reproduzieren und festschreiben."""
    records = t.lade_records()
    ids = {str(r["record_id"]) for r in records}
    baseline = {rid: row for rid, row
                in merge_predictions(load_jsonl(v29.BASELINE_PRED)).items() if rid in ids}
    _, _, belege, _ = v29.baue(records, baseline, "xml")
    konflikte = [b for b in belege if b["vorher"] is not None]
    konflikte.sort(key=lambda b: (b["record_id"], b["field"]))

    kontext = {str(r["record_id"]): (r.get("context") or {}) for r in records}
    dok = {str(r["record_id"]): str(r["document"]["id"]) for r in records}
    zellen = []
    for b in konflikte:
        rid = b["record_id"]
        ctx = kontext[rid]
        # Bei Gruppengroessen steht der Beleg im Spaltenkopf ("n = 40"),
        # im Datenfeld der Zeile dagegen nichts.
        beleg_aus_kopf = not b["zelltext"]
        text = b["zelltext"] or b["spalten_kopf"]
        assert text, f"Zelle ohne Beleg: {rid} {b['field']}"
        assert abs(b["wert"] - b["vorher"]) > m.TOLERANZ, f"kein Konflikt: {rid} {b['field']}"
        zellen.append({
            "record_id": rid,
            "field": b["field"],
            "arm": b["field"].split("_")[0],
            "feld_bedeutung": feld_bedeutung(b["field"]),
            "outcome": ctx.get("outcome"),
            "outcome_type": ctx.get("outcome_type"),
            "intervention_name": ctx.get("intervention"),
            "comparator_name": ctx.get("comparator"),
            "dokument_id": dok[rid],
            "tabelle_index": b["tabelle_index"],
            "tabelle": b["tabelle"],
            "zeile_index": b["zeile_index"],
            "spalte_index": b["spalte_index"],
            "zeilen_label": b["zeilen_label"],
            "spalten_kopf": b["spalten_kopf"],
            "zelltext": text,
            "beleg_aus_kopf": beleg_aus_kopf,
            "zeitpunkt_tage": b["zeitpunkt_tage"],
            "zellwert": b["wert"],
            "bisheriger_wert": b["vorher"],
        })

    roh = json.dumps(zellen, ensure_ascii=False, sort_keys=True)
    inhalt = {
        "experiment": "16",
        "quelle": "v29_recovery.py --quelle xml, Modus konflikt",
        "regel": "genau eine strukturell gebundene Zelle widerspricht dem V2-Wert",
        "anzahl": len(zellen),
        "sha256": hashlib.sha256(roh.encode("utf-8")).hexdigest(),
        "zellen": zellen,
    }
    FROZEN.write_text(json.dumps(inhalt, ensure_ascii=False, indent=1), encoding="utf-8")
    return inhalt


def lade_freeze() -> Dict[str, Any]:
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    roh = json.dumps(frozen["zellen"], ensure_ascii=False, sort_keys=True)
    ist = hashlib.sha256(roh.encode("utf-8")).hexdigest()
    assert ist == frozen["sha256"], "Freeze beschaedigt: SHA-256 weicht ab"
    return frozen


# ------------------------------------------------------------------ Prompt
SYSTEM = (
    "Du pruefst genau eine Zahl aus einer Studientabelle gegen einen "
    "bisherigen Wert. Es gelten vier Regeln:\n"
    "1. Es gibt genau drei zulaessige Entscheidungen: \"behalten\", "
    "\"ersetzen\" oder \"unentscheidbar\".\n"
    "2. Ersetze nur, wenn Arm, Endpunkt, Zeitpunkt und Groessenart der "
    "genannten Zelle eindeutig zur Anfrage passen.\n"
    "3. Als Ersatzwert ist ausschliesslich der genannte Zellwert zulaessig. "
    "Erfinde niemals eine Zahl.\n"
    "4. Antworte nur mit dem JSON-Objekt, ohne Codeblock."
)


def tabelle_rendern(tabelle: v25.XmlTabelle, ziel_zeile: int, umfeld: int = 6) -> str:
    pfade = [tabelle.kopfpfad(i) for i in range(len(tabelle.kopf[0]) if tabelle.kopf else 0)]
    zeilen = [f"### {tabelle.kopf_text}"]
    for kopf in tabelle.kopf:
        zeilen.append(" | ".join(dict.fromkeys(z for z in kopf if z)))
    unten = min(len(tabelle.koerper), ziel_zeile + umfeld)
    oben = max(0, ziel_zeile - umfeld)
    if oben > 0:
        zeilen.append("... (Zeilen davor ausgelassen)")
    for nummer in range(oben, unten):
        teile = []
        for i, zelle in enumerate(tabelle.koerper[nummer]):
            label = pfade[i] if i < len(pfade) else ""
            teile.append(f"{label}={zelle}" if label and zelle else zelle)
        marke = "  <== geprueft" if nummer == ziel_zeile else ""
        zeilen.append(f"[{nummer}] " + " | ".join(x for x in teile if x) + marke)
    if unten < len(tabelle.koerper):
        zeilen.append("... (Zeilen danach ausgelassen)")
    return "\n".join(zeilen)


def baue_prompt(zelle: Dict[str, Any], tabelle: v25.XmlTabelle) -> List[Dict[str, str]]:
    zeilen = [
        "Studie:",
        f"- Intervention: {zelle['intervention_name'] or ''}",
        f"- Comparator: {zelle['comparator_name'] or ''}",
        f"- Endpunkt: {zelle['outcome']}",
        f"- Endpunkt-Typ: {zelle['outcome_type']}",
        "",
        "Zu pruefendes Feld:",
        f"- {zelle['field']}: {zelle['feld_bedeutung']}",
        f"- Arm: {zelle['arm']}",
        f"- Bisheriger Wert: {zelle['bisheriger_wert']}",
        "",
        "Belegte Zelle, die diesem Wert widerspricht:",
        f"- Tabelle: {zelle['tabelle']}",
        f"- Spaltenkopf: {zelle['spalten_kopf']}",
        f"- Zeilenbeschriftung: {zelle['zeilen_label']}",
        f"- Zelltext: {zelle['zelltext']}",
        f"- Zellwert: {zelle['zellwert']}",
        "",
        "Tabellenauszug aus dem Dokument:",
        "<<<",
        tabelle_rendern(tabelle, zelle["zeile_index"]),
        ">>>",
        "",
        "Antworte mit genau einem dieser JSON-Objekte:",
        '{"entscheidung": "behalten", "begruendung": "..."}',
        '{"entscheidung": "ersetzen", "wert": ' + str(zelle["zellwert"])
        + ', "begruendung": "..."}',
        '{"entscheidung": "unentscheidbar", "begruendung": "..."}',
    ]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n".join(zeilen)}]


def tabelle_holen(dokument_id: str, index: int, cache: Dict[str, Any]) -> v25.XmlTabelle:
    if dokument_id not in cache:
        cache[dokument_id] = v25.xml_laden(dokument_id)[0]
    tabellen = cache[dokument_id]
    for nummer, tabelle in enumerate(tabellen, 1):
        if nummer == index:
            return tabelle
    raise LookupError(f"Tabelle {index} fehlt in {dokument_id}")


def auftraege(frozen: Dict[str, Any]) -> List[tuple]:
    cache: Dict[str, Any] = {}
    aus = []
    for zelle in frozen["zellen"]:
        tabelle = tabelle_holen(zelle["dokument_id"], zelle["tabelle_index"], cache)
        aus.append((zelle, baue_prompt(zelle, tabelle)))
    return aus


# ------------------------------------------------------------------ Lauf
async def lauf() -> int:
    frozen = lade_freeze()
    alle = auftraege(frozen)
    done = set()
    if ANTWORTEN.exists():
        for line in ANTWORTEN.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done.add(f"{row['record_id']}|{row['field']}")
    client = t.TudaChatClient()
    try:
        with ANTWORTEN.open("a", encoding="utf-8") as fh:
            for zelle, messages in alle:
                schluessel = f"{zelle['record_id']}|{zelle['field']}"
                if schluessel in done:
                    continue
                start = time.monotonic()
                antwort = await client.chat(
                    messages, model=t.DEFAULT_MODEL, temperature=0.0,
                    max_tokens=400, reasoning_effort="low")
                geparst = t.parse_json_reply(antwort["content"])
                fh.write(json.dumps({
                    "record_id": zelle["record_id"], "field": zelle["field"],
                    "status": "ok" if geparst is not None else "kein_json",
                    "answer": geparst,
                    "roh": antwort["content"][:400],
                    "modell": t.DEFAULT_MODEL,
                    "prompt_sha": hashlib.sha256(
                        messages[1]["content"].encode("utf-8")).hexdigest()[:16],
                    "prompt_tokens": antwort.get("prompt_tokens", 0),
                    "completion_tokens": antwort.get("completion_tokens", 0),
                    "elapsed_s": round(time.monotonic() - start, 2),
                }, ensure_ascii=False) + "\n")
                fh.flush()
    finally:
        await client.close()
    return 0


# ------------------------------------------------------------------ Auswertung
def entscheidungen() -> Dict[str, Dict[str, Any]]:
    aus: Dict[str, Dict[str, Any]] = {}
    if ANTWORTEN.exists():
        for line in ANTWORTEN.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                aus[f"{row['record_id']}|{row['field']}"] = row
    return aus


def auswerten() -> int:
    frozen = lade_freeze()
    records = t.lade_records()
    ids = {str(r["record_id"]) for r in records}
    baseline = {rid: row for rid, row
                in merge_predictions(load_jsonl(v29.BASELINE_PRED)).items() if rid in ids}
    gold = v29.lade_gold(records)
    ant = entscheidungen()

    zeilen, nach = [], {}
    zaehler = {"korrekt": 0, "falsch": 0, "behalten": 0, "unentscheidbar": 0,
               "fremdwert": 0, "keine_antwort": 0}
    detail: List[Dict[str, Any]] = []
    for rid, row in baseline.items():
        vor, _ = m._aufbereiten(m.vorhersage_zellen(row), "feld_arm")
        zellen = {k[0]: {"field": k[0], "arm": k[1], "value": w} for k, w in vor}
        zeilen.append({"record_id": rid, "model": "v30_korrektur", "_zellen": zellen})
        nach[rid] = zellen

    for zelle in frozen["zellen"]:
        schluessel = f"{zelle['record_id']}|{zelle['field']}"
        antwort = (ant.get(schluessel) or {}).get("answer") or {}
        entscheidung = str(antwort.get("entscheidung") or "").lower()
        soll = gold.get(zelle["record_id"], {}).get(zelle["field"])
        ziel = nach[zelle["record_id"]][zelle["field"]]
        art = "keine_antwort"
        if entscheidung == "ersetzen":
            wert = antwort.get("wert")
            try:
                wert = float(wert)
            except (TypeError, ValueError):
                wert = None
            if wert is None or abs(wert - zelle["zellwert"]) > m.TOLERANZ:
                art = "fremdwert"          # keine Zahl ausserhalb der Zelle
            else:
                ziel["value"] = zelle["zellwert"]
                art = "korrekt" if soll is not None and \
                    abs(soll - zelle["zellwert"]) <= m.TOLERANZ else "falsch"
        elif entscheidung == "behalten":
            art = "behalten"
        elif entscheidung == "unentscheidbar":
            art = "unentscheidbar"
        zaehler[art] += 1
        detail.append({"record_id": zelle["record_id"], "field": zelle["field"],
                       "entscheidung": entscheidung or None, "art": art,
                       "bisher": zelle["bisheriger_wert"],
                       "zellwert": zelle["zellwert"], "gold": soll,
                       "bisher_korrekt": soll is not None and
                       abs(soll - zelle["bisheriger_wert"]) <= m.TOLERANZ,
                       "begruendung": (antwort.get("begruendung") or "")[:200]})

    vorher = m.bewerte(records, baseline, modus="feld_arm",
                       umfang="end_to_end", toleranz=m.TOLERANZ)
    neu = {rid: {"predicted": {"cells": list(z.values())}} for rid, z in nach.items()}
    nachher = m.bewerte(records, neu, modus="feld_arm",
                        umfang="end_to_end", toleranz=m.TOLERANZ)
    ergebnis = {
        "freeze_sha256": frozen["sha256"],
        "kandidaten": frozen["anzahl"],
        "antworten": len(ant),
        "zaehler": zaehler,
        "vorher": {k: vorher[k] for k in ("tp", "fp", "fn", "f1")},
        "nachher": {k: nachher[k] for k in ("tp", "fp", "fn", "f1")},
        "f1_gewinn": round(nachher["f1"] - vorher["f1"], 6),
        "detail": detail,
    }
    ERGEBNIS.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    for z in zeilen:
        zellen = z.pop("_zellen")
        z["predicted"] = {"cells": list(zellen.values())}
    PRED_OUT.write_text("\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n",
                        encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in
                      ("kandidaten", "antworten", "zaehler", "vorher", "nachher",
                       "f1_gewinn")}, ensure_ascii=False, indent=1))
    for d in detail:
        if d["art"] in ("korrekt", "falsch", "fremdwert"):
            print(f"  {d['art']:9}{d['record_id']:14}{d['field'][:28]:28}"
                  f"bisher={d['bisher']:>8g} zelle={d['zellwert']:>8g} gold={d['gold']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--lauf", action="store_true")
    ap.add_argument("--auswerten", action="store_true")
    args = ap.parse_args()

    if args.lauf:
        return asyncio.run(lauf())
    if args.auswerten:
        return auswerten()

    frozen = baue_freeze()
    print(f"Freeze: {frozen['anzahl']} Kandidaten, sha256={frozen['sha256']}")
    alle = auftraege(lade_freeze())
    PROMPTS.write_text(json.dumps(
        [{"record_id": z["record_id"], "field": z["field"], "prompt": p[1]["content"]}
         for z, p in alle], ensure_ascii=False, indent=1), encoding="utf-8")
    PROMPT_BEISPIEL.write_text(alle[0][1][1]["content"], encoding="utf-8")
    print(f"Prompts geschrieben: {len(alle)} (kein Modellaufruf)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
