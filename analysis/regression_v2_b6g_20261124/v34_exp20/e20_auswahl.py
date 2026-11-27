"""Experiment 20: kontrollierte Kandidatenselektion.

Das Modell waehlt aus den in E19 vollstaendig qualifizierten Kandidaten genau
einen Wert oder enthaelt sich. Es erzeugt keine Zahlen, aendert keine Arm- oder
Typzuordnung und sieht kein Gold.

Ablauf:

    --bauen      Eingabe aus E18-Kandidaten + E19-Armaufloesung einfrieren
    --trocken    Prompts schreiben, kein Modellaufruf
    --lauf       zwei unabhaengige Selektionslaeufe je Zelle
    --auswerten  Entscheidungen anwenden und getrennt bilanzieren

Grundmenge sind alle Zellen mit mindestens einem qualifizierten Kandidaten
(goldfreies Kriterium), nicht nur die Zellen, in denen Gold liegt: sonst waere
die Auswahl goldgesteuert und die Enthaltung auf den risikofreien Faellen
ungetestet. Die 33 goldhaltigen Zellen werden in der Auswertung separat
ausgewiesen.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e20_auswahl.py --bauen --trocken
    PYTHONIOENCODING=utf-8 python .../e20_auswahl.py --lauf
    PYTHONIOENCODING=utf-8 python .../e20_auswahl.py --auswerten
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V22Q = BASIS / "v22q_tabellenbewusst"
V25 = BASIS / "v25_source_recovery"
V31 = BASIS / "v31_exp17"
V32 = BASIS / "v32_exp18"
V33 = BASIS / "v33_exp19"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25, V31, V32, V33):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import e19_arm as e19  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, score_cells  # noqa: E402
from research_agent.harness_v3.model_run import (  # noqa: E402
    DEFAULT_MODEL,
    TudaChatClient,
)

QUELLE = V32 / "e18_a_kandidaten.jsonl"
EINGABE = HIER / "e20_eingabe.jsonl"
EINGABE_META = HIER / "e20_eingabe.json"
PROMPTS = HIER / "e20_prompts.json"
ANTWORTEN = HIER / "e20_antworten.jsonl"
AUSWERTUNG = HIER / "e20_auswertung.json"
PRED_52 = HIER / "predictions_e20_alle.jsonl"
PRED_33 = HIER / "predictions_e20_goldzellen.jsonl"

BASELINE = V23 / "predictions_v23b_dev379.jsonl"
KOMBI = V31 / "predictions_e17_kombi.jsonl"
BEWERTUNG = V31 / "kandidaten_e17_bewertung.jsonl"

# Gold ausschliesslich fuer die Auswertung; nie im Prompt.
GOLD_ROH: List[Dict[str, Any]] = [
    json.loads(z) for z in BEWERTUNG.read_text(encoding="utf-8").splitlines() if z.strip()
]
VOR: Dict[str, Dict[str, Any]] = {str(r["record_id"]): r for r in load_jsonl(str(KOMBI))}

FELD_TEXT = {
    "intervention_mean": "Mittelwert (mean) der Interventionsgruppe",
    "intervention_standard_deviation": "Standardabweichung (SD) der Interventionsgruppe",
    "comparator_mean": "Mittelwert (mean) der Kontrollgruppe",
    "comparator_standard_deviation": "Standardabweichung (SD) der Kontrollgruppe",
    "intervention_group_size": "Gruppengroesse (n) der Interventionsgruppe",
    "comparator_group_size": "Gruppengroesse (n) der Kontrollgruppe",
    "intervention_events": "Ereigniszahl (events) der Interventionsgruppe",
    "comparator_events": "Ereigniszahl (events) der Kontrollgruppe",
    "intervention_events_total": "Grundgesamtheit (events total) der Interventionsgruppe",
    "comparator_events_total": "Grundgesamtheit (events total) der Kontrollgruppe",
}

SYSTEM = (
    "Du pruefst Tabellen einer Meta-Analyse. Du waehlst aus einer vorgelegten "
    "Kandidatenliste hoechstens einen Zahlenwert aus oder enthaeltst dich. "
    "Du erfindest keine Zahlen, rechnest nicht und aenderst keine Zuordnungen. "
    "Enthaltung ist der Normalfall; waehle nur, wenn Tabellenkopf, Zeile und "
    "Zelltext den Wert eindeutig fuer das genannte Feld und den genannten Arm belegen."
)


def sha(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def kuerzen(text: Any, n: int) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def baue_zellen() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Eingabe aus E18-Kandidaten, Arm erneut ueber E19-Resolver. Kein Gold."""
    roh = [json.loads(z) for z in QUELLE.read_text(encoding="utf-8").splitlines() if z.strip()]
    records = {str(r["record_id"]): r for r in t.lade_records()}
    docs = t.dokumente_laden(list(records.values()))
    tab_cache: Dict[str, List[v25.XmlTabelle]] = {}
    prosa_cache: Dict[str, str] = {}
    resolver_cache: Dict[Tuple[str, str], e19.Resolver] = {}

    def resolver(doc: str, rid: str) -> e19.Resolver:
        if doc not in tab_cache:
            tab_cache[doc], prosa_cache[doc] = v25.xml_laden(doc)[0], v25.xml_laden(doc)[1]
        key = (doc, rid)
        if key not in resolver_cache:
            resolver_cache[key] = e19.Resolver(records[rid], tab_cache[doc], prosa_cache[doc])
        return resolver_cache[key]

    def spaltenpfad(tabellen: List[v25.XmlTabelle], titel: str, spalte: Any) -> str:
        """Kopfpfad inklusive Zeitpunkt/Ueberkopf, damit die Spalte eindeutig ist."""
        kurz = re.sub(r"\s+", " ", str(titel or "")).strip()[:40]
        for tab in tabellen:
            if tab.kopf_text.startswith(kurz[:25]) or kurz.startswith(tab.kopf_text[:25]):
                try:
                    return kuerzen(tab.kopfpfad(int(spalte)), 160)
                except Exception:  # noqa: BLE001
                    return ""
        return ""

    zellen: List[Dict[str, Any]] = []
    for a in roh:
        rid = str(a["record_id"])
        feld = str(a["field"])
        ziel = feld.split("_")[0]
        res = resolver(str(a["dokument_id"]), rid)
        treffer = []
        for k in a["kandidaten"]:
            # gleiche Qualifikationsbasis wie E19: Typ aus Kopf/Zeile, kein Change
            if k.get("typ_quelle") not in ("kopf", "zeile") or k.get("change"):
                continue
            arm = e19.arm_fuer(k, res, feld)
            if arm["arm"] != ziel or arm["ambiguous"]:
                continue
            treffer.append({
                "wert": float(k["wert"]),
                "tabelle": str(k.get("tabelle") or ""),
                "zeile": str(k.get("reihe") or ""),
                "spalte": str(k.get("kopf") or ""),
                "spaltenpfad": spaltenpfad(tab_cache[str(a["dokument_id"])],
                                           str(k.get("tabelle") or ""), k.get("spalte")),
                "zelltext": str(k.get("zelltext") or ""),
                "arm_evidenz": arm["evidenz"],
            })
        if not treffer:
            continue
        gruppen: Dict[float, List[Dict[str, Any]]] = defaultdict(list)
        for k in treffer:
            gruppen[round(k["wert"], 6)].append(k)
        werte = sorted(gruppen)
        kandidaten = []
        for i, wert in enumerate(werte):
            belege = []
            gesehen = set()
            for k in gruppen[wert]:
                zeile = (kuerzen(k["tabelle"], 80), kuerzen(k["zeile"], 140),
                         kuerzen(k["spalte"], 80), kuerzen(k["zelltext"], 60),
                         k["spaltenpfad"])
                if zeile in gesehen:
                    continue
                gesehen.add(zeile)
                belege.append({"tabelle": zeile[0], "zeile": zeile[1],
                               "spalte": zeile[2], "zelle": zeile[3],
                               "spaltenpfad": zeile[4]})
                if len(belege) >= 2:
                    break
            kandidaten.append({"id": f"K{i + 1:02d}", "wert": wert, "belege": belege})

        evidenz = []
        for e in treffer[0]["arm_evidenz"]:
            s = {"art": e["art"], "arm": e["arm"], "beleg": kuerzen(e["beleg"], 200)}
            if s not in evidenz:
                evidenz.append(s)
        ctx = records[rid].get("context") or {}
        zeit = records[rid].get("timepoint") or {}
        zellen.append({
            "record_id": rid,
            "dokument_id": str(a["dokument_id"]),
            "field": feld,
            "zielarm": ziel,
            "outcome": str(ctx.get("outcome") or ""),
            "intervention": str(ctx.get("intervention") or ""),
            "comparator": str(ctx.get("comparator") or ""),
            "zeitpunkt_regel": kuerzen(zeit.get("target") or "", 200),
            "feldtext": FELD_TEXT.get(feld, feld),
            "kandidaten": kandidaten,
            "arm_evidenz": evidenz[:4],
            "vorkommen": len(treffer),
        })

    zellen.sort(key=lambda z: (z["record_id"], z["field"]))
    meta = {
        "zellen": len(zellen),
        "kandidaten": sum(len(z["kandidaten"]) for z in zellen),
        "kandidaten_median": sorted(len(z["kandidaten"]) for z in zellen)[len(zellen) // 2],
        "kandidaten_max": max(len(z["kandidaten"]) for z in zellen),
        "sha_eingabe": sha(zellen),
        "quelle": str(QUELLE.relative_to(REPO)).replace("\\", "/"),
        "gold_im_prompt": False,
    }
    return zellen, meta


def prompt_fuer(z: Dict[str, Any]) -> List[Dict[str, str]]:
    zeilen = [
        f"Dokument: {z['dokument_id']}",
        f"Zielzelle: {z['record_id']} / {z['field']}",
        f"Feld: {z['feldtext']}",
        f"Zielarm: {'Intervention' if z['zielarm'] == 'intervention' else 'Kontrolle'}",
        f"Outcome: {z['outcome'] or '-'}",
        f"Intervention: {z['intervention'] or '-'} | Kontrolle: {z['comparator'] or '-'}",
        f"Zielzeitpunkt: {z['zeitpunkt_regel'] or '-'}",
        "",
        "Beleg fuer die Armzuordnung der Zieltabelle:",
    ]
    for e in z["arm_evidenz"]:
        zeilen.append(f"- {e['art']} ({e['arm']}): {e['beleg']}")
    zeilen += ["", "Kandidaten (nur diese Werte sind zulaessig):"]
    for k in z["kandidaten"]:
        zeilen.append(f"{k['id']}  {k['wert']}")
        for b in k["belege"]:
            zeilen.append(
                f"    Tabelle: {b['tabelle']} | Zeile: {b['zeile']} | "
                f"Spalte: {b['spalte']} | Spaltenpfad: {b['spaltenpfad'] or '-'} | "
                f"Zelle: {b['zelle']}"
            )
    zeilen += [
        "",
        "Hinweis: Die Liste enthaelt auch Werte anderer Zeitpunkte und Nachbarzeilen. "
        "Change-Werte, Standardfehler und Differenzen sind keine Kandidaten. Nur ein Wert, "
        "der als " + z["feldtext"] + " im Zielarm zum Zielzeitpunkt belegt ist, ist richtig.",
        "",
        "Aufgabe: Waehle genau dann einen Kandidaten, wenn Tabelle, Zeile und Zelltext "
        "diesen Wert eindeutig belegen. Sonst ABSTAIN. Keine andere Zahl, keine Rechnung.",
        'Antworte ausschliesslich als JSON: {"wahl": "K01" oder "ABSTAIN", '
        '"begruendung": "kurz, mit Bezug auf Zeile/Spalte/Zelle"}',
    ]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n".join(zeilen)}]


def wahl_lesen(content: str, gueltig: set) -> Tuple[Optional[str], str]:
    """Nur K## oder ABSTAIN; alles andere ist Enthaltung."""
    text = (content or "").strip()
    if not text:
        return None, "leer"
    m_json = re.search(r"\{.*\}", text, re.S)
    if m_json:
        try:
            daten = json.loads(m_json.group(0))
            roh = str(daten.get("wahl") or "").strip().upper().replace(" ", "")
        except Exception:  # noqa: BLE001
            roh = text.upper()
    else:
        roh = text.upper()
    if roh in ("ABSTAIN", "ENTHALTUNG", "KEINE"):
        return "ABSTAIN", "modell"
    treffer = re.fullmatch(r"K?0*(\d{1,3})", roh)
    if treffer and f"K{int(treffer.group(1)):02d}" in gueltig:
        return f"K{int(treffer.group(1)):02d}", "modell"
    return None, "ungueltig"


def lade_antworten() -> Dict[Tuple[str, str, str], Dict[str, Any]]:
    out: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    if not ANTWORTEN.exists():
        return out
    for zeile in ANTWORTEN.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        row = json.loads(zeile)
        out[(row["record_id"], row["field"], row["lauf"])] = row
    return out


async def lauf(zellen: List[Dict[str, Any]], prompt_sha: Dict[str, str]) -> int:
    vorhanden = lade_antworten()
    client = TudaChatClient()
    sperre = asyncio.Semaphore(6)
    offen = []
    for z in zellen:
        for seite in ("A", "B"):
            if (z["record_id"], z["field"], seite) in vorhanden:
                continue
            offen.append((z, seite))
    print(json.dumps({"offen": len(offen), "vorhanden": len(vorhanden),
                      "modell": DEFAULT_MODEL}, ensure_ascii=False))
    if not offen:
        await client.close()
        return 0

    with ANTWORTEN.open("a", encoding="utf-8") as fh:
        async def eine(z: Dict[str, Any], seite: str) -> None:
            async with sperre:
                messages = prompt_fuer(z)
                antwort = await client.chat(
                    messages, model=DEFAULT_MODEL, temperature=0.0,
                    max_tokens=1500, reasoning_effort="low",
                )
                zeile = {
                    "record_id": z["record_id"],
                    "field": z["field"],
                    "lauf": seite,
                    "prompt_sha": prompt_sha[f"{z['record_id']}|{z['field']}"],
                    "modell": DEFAULT_MODEL,
                    "temperatur": 0.0,
                    "wahl_roh": (antwort.get("content") or "").strip(),
                    "finish_reason": antwort.get("finish_reason"),
                    "sekunden": antwort.get("seconds"),
                    "prompt_tokens": antwort.get("prompt_tokens"),
                    "completion_tokens": antwort.get("completion_tokens"),
                    "fehler": antwort.get("error", ""),
                    "zeit": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                fh.flush()

        await asyncio.gather(*(eine(z, s) for z, s in offen))
    await client.close()
    return len(offen)


def entscheidungen(zellen: List[Dict[str, Any]],
                   antworten: Dict[Tuple[str, str, str], Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for z in zellen:
        gueltig = {k["id"] for k in z["kandidaten"]}
        paare = {}
        for seite in ("A", "B"):
            row = antworten.get((z["record_id"], z["field"], seite))
            if not row:
                paare[seite] = (None, "fehlt")
                continue
            if row.get("fehler"):
                paare[seite] = (None, "fehler")
                continue
            paare[seite] = wahl_lesen(row.get("wahl_roh", ""), gueltig)
        (wa, ga), (wb, gb) = paare["A"], paare["B"]
        if wa != wb:
            status, wahl = "uneinig", None
        elif wa == "ABSTAIN":
            status, wahl = "enthaltung", None
        elif wa is None:
            status, wahl = "ungueltig", None
        else:
            status, wahl = "auswahl", wa
        wert = next((k["wert"] for k in z["kandidaten"] if k["id"] == wahl), None)
        out.append({
            "record_id": z["record_id"],
            "dokument_id": z["dokument_id"],
            "field": z["field"],
            "zielarm": z["zielarm"],
            "kandidaten": len(z["kandidaten"]),
            "lauf_a": wa, "grund_a": ga,
            "lauf_b": wb, "grund_b": gb,
            "status": status,
            "wahl": wahl,
            "wert": wert,
        })
    return out


def ersetze(rows: List[Dict[str, Any]], ents: List[Dict[str, Any]],
            schutz: set) -> List[Dict[str, Any]]:
    neu = copy.deepcopy(rows)
    index = {str(r["record_id"]): r for r in neu}
    for e in ents:
        if e["status"] != "auswahl" or e["wert"] is None:
            continue
        if (e["record_id"], e["field"]) in schutz:
            continue
        row = index.get(e["record_id"])
        if row is None:
            continue
        pred = row.setdefault("predicted", {}).setdefault("cells", [])
        ziel = next((c for c in pred if c.get("field") == e["field"]), None)
        if ziel is None:
            pred.append({"field": e["field"], "arm": e["zielarm"], "value": e["wert"]})
        else:
            ziel["value"] = e["wert"]
    for r in neu:
        r["model"] = "e20_auswahl"
    return neu


def bilanz(records: List[Dict[str, Any]], rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    preds = {str(r["record_id"]): r for r in rows}
    res = score_cells(records, preds)
    e2e = res["end_to_end"]
    return {"tp": e2e["tp"], "fp": e2e["fp"], "fn": e2e["fn"],
            "f1": round(e2e["f1"], 6), "precision": e2e.get("precision"),
            "recall": e2e.get("recall")}


def zellbilanz(records: List[Dict[str, Any]], rows: List[Dict[str, Any]],
               zellen: List[Dict[str, Any]], ents: List[Dict[str, Any]]) -> Dict[str, Any]:
    pred_vor = {str(r["record_id"]): r for r in load_jsonl(str(KOMBI))}
    pred_nach = {str(r["record_id"]): r for r in rows}
    schutz = {(e["record_id"], e["field"]) for e in ents if e.get("geschuetzt")}
    gold = {(z["record_id"], z["field"]): z.get("gold") for z in GOLD_ROH}
    ents_index = {(e["record_id"], e["field"]): e for e in ents}

    zaehler = Counter()
    je_feld = defaultdict(Counter)
    je_dok = defaultdict(Counter)
    gut = schlecht = 0
    for z in zellen:
        rid, feld = z["record_id"], z["field"]
        soll = gold.get((rid, feld))
        for phase, preds, name in (("vor", pred_vor, "vor"), ("nach", pred_nach, "nach")):
            wert = None
            for c in (preds.get(rid, {}).get("predicted", {}) or {}).get("cells", []):
                if c.get("field") == feld:
                    wert = m.zahl(c.get("value"))
            if soll is None:
                status = "ohne_gold"
            elif wert is None:
                status = "fn"
            elif abs(wert - soll) <= m.TOLERANZ:
                status = "tp"
            else:
                status = "fp"
            zaehler[f"{name}_{status}"] += 1
            if name == "nach":
                je_feld[feld][status] += 1
                je_dok[z["dokument_id"]][status] += 1
        e = ents_index.get((rid, feld))
        if e is not None and soll is not None:
            if e["status"] == "auswahl" and e["wert"] is not None:
                if abs(e["wert"] - soll) <= m.TOLERANZ:
                    gut += 1
                else:
                    schlecht += 1
    return {
        "zellen": len(zellen),
        "bilanz": dict(zaehler),
        "auswahl_richtig": gut,
        "auswahl_falsch": schlecht,
        "praezision_auswahl": round(gut / (gut + schlecht), 4) if gut + schlecht else None,
        "je_feld": {k: dict(v) for k, v in sorted(je_feld.items())},
        "je_dokument": {k: dict(v) for k, v in sorted(je_dok.items())},
        "schutz_tp": len(schutz),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bauen", action="store_true")
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--lauf", action="store_true")
    ap.add_argument("--auswerten", action="store_true")
    args = ap.parse_args()

    if args.bauen:
        zellen, meta = baue_zellen()
        with EINGABE.open("w", encoding="utf-8") as fh:
            for z in zellen:
                fh.write(json.dumps(z, ensure_ascii=False) + "\n")
        EINGABE_META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(meta, ensure_ascii=False))

    if args.trocken:
        zellen = [json.loads(z) for z in EINGABE.read_text(encoding="utf-8").splitlines() if z.strip()]
        prompts = {}
        for z in zellen:
            messages = prompt_fuer(z)
            prompts[f"{z['record_id']}|{z['field']}"] = {
                "messages": messages,
                "sha": sha(messages),
                "gold_im_prompt": any("gold" in t.lower() for t in
                                      [messages[0]["content"], messages[1]["content"]]),
            }
        PROMPTS.write_text(json.dumps(prompts, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"zellen": len(prompts),
                          "prompt_sha": sha(prompts),
                          "max_zeichen": max(len(p["messages"][1]["content"]) for p in prompts.values()),
                          "prompt_tokens_geschaetzt": sum(len(p["messages"][1]["content"]) // 4 for p in prompts.values()),
                          "gold_marker": sum(1 for p in prompts.values() if p["gold_im_prompt"])},
                         ensure_ascii=False))

    if args.lauf:
        zellen = [json.loads(z) for z in EINGABE.read_text(encoding="utf-8").splitlines() if z.strip()]
        prompts = json.loads(PROMPTS.read_text(encoding="utf-8"))
        prompt_sha = {k: v["sha"] for k, v in prompts.items()}
        aufrufe = asyncio.run(lauf(zellen, prompt_sha))
        print(json.dumps({"aufrufe": aufrufe}, ensure_ascii=False))

    if args.auswerten:
        zellen = [json.loads(z) for z in EINGABE.read_text(encoding="utf-8").splitlines() if z.strip()]
        ents = entscheidungen(zellen, lade_antworten())

        records = t.lade_records()
        rec = {str(r["record_id"]): r for r in records}
        schutz = set()
        goldzellen = set()
        for z in zellen:
            rid, feld = z["record_id"], z["field"]
            gold = [c for c in m.gold_zellen(rec[rid]) if m.zahl(c.get("value")) is not None]
            soll = None
            for c in gold:
                if m.schluessel(c, "feld_arm") == (feld, z["zielarm"]):
                    soll = m.zahl(c["value"])
            if soll is None:
                continue
            goldzellen.add((rid, feld))
            for c in (VOR.get(rid, {}).get("predicted", {}) or {}).get("cells", []):
                if c.get("field") == feld and m.zahl(c.get("value")) is not None:
                    if abs(m.zahl(c["value"]) - soll) <= m.TOLERANZ:
                        schutz.add((rid, feld))
        for e in ents:
            e["geschuetzt"] = (e["record_id"], e["field"]) in schutz

        rows_base = load_jsonl(str(BASELINE))
        rows_kombi = load_jsonl(str(KOMBI))
        rows_alle = ersetze(rows_kombi, ents, schutz)
        ents_gold = [e for e in ents if (e["record_id"], e["field"]) in goldzellen]
        rows_gold = ersetze(rows_kombi, ents_gold, schutz)
        PRED_52.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows_alle) + "\n",
                           encoding="utf-8")
        PRED_33.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows_gold) + "\n",
                           encoding="utf-8")

        ergebnis = {
            "entscheidungen": {
                "zellen": len(ents),
                "auswahl": sum(1 for e in ents if e["status"] == "auswahl"),
                "enthaltung": sum(1 for e in ents if e["status"] == "enthaltung"),
                "uneinig": sum(1 for e in ents if e["status"] == "uneinig"),
                "ungueltig": sum(1 for e in ents if e["status"] == "ungueltig"),
                "goldzellen": len(goldzellen),
                "schutz_tp": len(schutz),
            },
            "gesamt": {
                "baseline": bilanz(records, rows_base),
                "kombi": bilanz(records, rows_kombi),
                "e20_alle": bilanz(records, rows_alle),
                "e20_goldzellen": bilanz(records, rows_gold),
            },
            "zellbilanz_alle": zellbilanz(records, rows_alle, zellen, ents),
            "zellbilanz_gold": zellbilanz(records, rows_gold,
                                          [z for z in zellen
                                           if (z["record_id"], z["field"]) in goldzellen],
                                          ents_gold),
            "entscheidungen_detail": ents,
            "sha_eingabe": json.loads(EINGABE_META.read_text(encoding="utf-8"))["sha_eingabe"],
            "sha_prompts": sha(json.loads(PROMPTS.read_text(encoding="utf-8"))),
            "modell": DEFAULT_MODEL,
        }
        AUSWERTUNG.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: ergebnis[k] for k in ("entscheidungen", "gesamt")},
                         ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
