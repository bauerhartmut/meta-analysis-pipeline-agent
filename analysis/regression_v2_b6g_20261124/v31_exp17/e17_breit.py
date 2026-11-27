"""Experiment 17, Phase 4b: breiter Kandidatengenerator (offline, goldfrei).

Der strenge Binder aus Experiment 15 bindet eine Zelle nur, wenn Arm, Outcome,
Messgroesse und Zeitpunkt gemeinsam belegt sind. Er erreicht von den 169 nie
beauftragten FN nur 31. Dieser Generator dreht die Richtung um: er bietet pro
Feld alle typisierten Zahlen der passenden Armspalte an und markiert jede
Herkunft (Zeile, Spalte, Zelltext, Change-Spalte, Zeitpunkt). Die Auswahl
bleibt damit eine Ranking-/Modellentscheidung, aber die Kandidatenmenge ist
nicht mehr durch eine einzelne Bindungsregel abgeschnitten.

Gemessen wird nur, was offline messbar ist:
  * Kandidatenrecall: liegt der Goldwert im Angebot?
  * Top-1 des regelbasierten Rankings,
  * Anzahl Kandidaten je Zelle.

Kein Gold in der Kandidatenliste, kein Modellaufruf, keine Aenderung an
Baseline, Gold oder Scorer.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e17_breit.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V23 = BASIS / "v23_twopass"
V22Q = BASIS / "v22q_tabellenbewusst"
V25 = BASIS / "v25_source_recovery"
V27 = BASIS / "v27_fn_reachability"
V29 = BASIS / "v29_fn_recovery"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25, V27, V29):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import v29_recovery as v29  # noqa: E402

BEWERTUNG = HIER / "kandidaten_e17_bewertung.jsonl"
AUS = HIER / "kandidaten_e17_breit.jsonl"
ERGEBNIS = HIER / "e17_breit.json"

ZAHL = re.compile(r"[-−]?\d+(?:[.,]\d+)?")


def zahlen(text: str) -> List[float]:
    return [float(x.replace("−", "-").replace(",", ".")) for x in ZAHL.findall(text or "")]


def werte_typ(text: str, art: str) -> List[float]:
    """Typisierte Zahlen einer Zelle, woertlich entnommen."""
    z = zahlen(text)
    if not z:
        return []
    if art == "mean":
        return z[:1]
    if art == "sd":
        return z[1:2]
    return [x for x in z if float(x).is_integer()]


def zeilen_text(zeile: List[str]) -> str:
    teile = [z.strip() for z in zeile
             if z and not re.fullmatch(r"[-−]?\d+(?:[.,]\d+)?", z.strip())]
    return " / ".join(dict.fromkeys(teile))[:200]


def breit(record: Dict[str, Any], field: str, tabellen: List[Dict[str, Any]],
          lexikon: q.ArmLexikon) -> List[Dict[str, Any]]:
    arm = field.split("_")[0]
    anderer = "comparator" if arm == "intervention" else "intervention"
    if field.endswith("_mean"):
        art = "mean"
    elif field.endswith("_standard_deviation"):
        art = "sd"
    elif field.endswith("_group_size"):
        art = "n"
    else:
        art = "events"
    terms = q.outcome_terms(record)
    noetig = q.erforderliche_ueberlappung(terms)

    aus: List[Dict[str, Any]] = []
    for tabelle in tabellen:
        pfade, caption = tabelle["pfade"], tabelle["caption"]
        tab_ueber = q.zeilen_ueberlappung(record, terms, caption)
        bekannt = [z for z in
                   ([v29.zeitpunkt_tage(p) for p in pfade]
                    + [v29.zeitpunkt_tage(z[0]) for z in tabelle["zeilen"] if z])
                   if z is not None]
        letzter = max(bekannt) if bekannt else None
        mehrere = len(set(bekannt)) > 1
        for zeilen_nr, zeile in enumerate(tabelle["zeilen"]):
            reihe = zeilen_text(zeile)
            for spalte in range(min(len(pfade), len(zeile))):
                kopf = pfade[spalte]
                if not kopf or v29.KEINE_MESSGROESSE.search(kopf):
                    continue
                if not (v29.GROESSE_KOPF[art].search(kopf)
                        or v29.GROESSE_KOPF[art].search(reihe)):
                    continue
                # Relevanz darf auch im Spaltenkopf stehen (z. B. "Mean snack
                # intake"); die Zeile allein ist bei breiten Tabellen leer.
                zell_ueber = q.zeilen_ueberlappung(
                    record, terms, " / ".join((reihe, kopf, caption)))
                if zell_ueber == 0:
                    continue
                arme = lexikon.arms_of(kopf) | lexikon.arms_of(reihe)
                if arm in arme:
                    rolle = "ziel"
                elif anderer in arme:
                    rolle = "anderer"
                else:
                    continue
                text = zeile[spalte]
                werte = werte_typ(text, art)
                if art == "n":
                    kopf_n = re.search(r"\bn\s*=\s*(\d+)", kopf, re.I)
                    if kopf_n and float(kopf_n.group(1)) not in werte:
                        werte = werte + [float(kopf_n.group(1))]
                for wert in werte:
                    zeit = v29.zeitpunkt_tage(kopf)
                    if zeit is None:
                        zeit = v29.zeitpunkt_tage(reihe)
                    aus.append({
                        "tabelle": f"{tabelle['id']} {caption}".strip()[:120],
                        "zeile": zeilen_nr,
                        "spalte": spalte,
                        "kopf": kopf[:120],
                        "reihe": reihe[:120],
                        "zelltext": (text or "")[:80],
                        "wert": round(float(wert), 6),
                        "rolle": rolle,
                        "change": bool(v29.AENDERUNG.search(kopf)
                                       or v29.AENDERUNG.search(reihe)),
                        "ueberlappung": zell_ueber,
                        "ueberlappung_noetig": noetig,
                        "mehrere_zeitpunkte": mehrere,
                        "zeitpunkt": zeit,
                        "letzter_zeitpunkt": letzter,
                    })
    for k in aus:
        k["zeit_ok"] = (not k["mehrere_zeitpunkte"]) or (
            k["zeitpunkt"] is not None and k["zeitpunkt"] == k["letzter_zeitpunkt"])
        k["overlap_ok"] = k["ueberlappung"] >= k["ueberlappung_noetig"]
        k["arm_ziel"] = k["rolle"] == "ziel"
    return aus


def punkte(k: Dict[str, Any]) -> int:
    p = 0
    p += 4 if k["overlap_ok"] else 0
    p += 2 if k["arm_ziel"] else 0
    p += 2 if k["zeit_ok"] else 0
    p -= 4 if k["change"] else 0
    p += 1 if k["ueberlappung"] > 0 else 0
    return p


def main() -> int:
    zeilen = [json.loads(z) for z in BEWERTUNG.read_text(encoding="utf-8").splitlines() if z.strip()]
    records = {str(r["record_id"]): r for r in t.lade_records()}
    dokumente = t.dokumente_laden(list(records.values()))
    cache: Dict[str, List[Dict[str, Any]]] = {}
    lexika: Dict[str, q.ArmLexikon] = {}

    zaehler: Counter = Counter()
    aus: List[Dict[str, Any]] = []
    kandidaten_je: List[int] = []
    for zeile in zeilen:
        rid = zeile["record_id"]
        field = zeile["field"]
        record = records[rid]
        doc_id = zeile["dokument_id"]
        if doc_id not in cache:
            cache[doc_id] = v29.tabellen_aus_xml(v25.xml_laden(doc_id)[0])
            lexika[doc_id] = q.ArmLexikon(record, dokumente[doc_id])
        kand = breit(record, field, cache[doc_id], lexika[doc_id])
        kand.sort(key=lambda k: (-punkte(k), k["tabelle"], k["zeile"], k["spalte"]))
        kandidaten_je.append(len(kand))
        werte = sorted({round(k["wert"], 6) for k in kand})
        soll = zeile["gold"]
        treffer = soll is not None and round(soll, 6) in werte
        spitze = [k["wert"] for k in kand if punkte(k) == punkte(kand[0])] if kand else []
        spitze = sorted(set(spitze))
        if not kand:
            top1 = "kein_kandidat"
        elif len(spitze) == 1:
            top1 = "richtig" if soll is not None and abs(soll - spitze[0]) <= m.TOLERANZ else "falsch"
        else:
            top1 = "mehrdeutig"
        zaehler["mit_kandidat" if kand else "ohne_kandidat"] += 1
        zaehler["gold_im_angebot" if treffer else "gold_nicht_im_angebot"] += 1
        zaehler[f"top1_{top1}"] += 1
        zaehler[f"klasse_{zeile['klasse']}_{'treffer' if treffer else 'kein_treffer'}"] += 1
        aus.append({
            "record_id": rid,
            "dokument_id": doc_id,
            "field": field,
            "v2_wert": zeile["v2_wert"],
            "klasse_streng": zeile["klasse"],
            "werte": werte,
            "kandidaten": [{k: v for k, v in c.items() if k != "wert"} | {"wert": c["wert"]}
                           for c in kand[:200]],
        })

    roh = json.dumps(aus, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sha = hashlib.sha256(roh.encode("utf-8")).hexdigest()
    with AUS.open("w", encoding="utf-8") as fh:
        for z in aus:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")

    k_max = zaehler["gold_im_angebot"]
    ergebnis = {
        "zellen": len(zeilen),
        "mit_kandidat": zaehler["mit_kandidat"],
        "ohne_kandidat": zaehler["ohne_kandidat"],
        "gold_im_angebot": k_max,
        "quote_gold_im_angebot": round(k_max / len(zeilen), 4),
        "kandidaten_median": sorted(kandidaten_je)[len(kandidaten_je) // 2],
        "kandidaten_max": max(kandidaten_je),
        "top1": {k.replace("top1_", ""): v for k, v in zaehler.items() if k.startswith("top1_")},
        "orakel_obergrenze_f1": round((2254 + 2 * k_max) / 2871, 4),
        "sha256": sha,
        "liste": str(AUS),
    }
    ERGEBNIS.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in
                      ("mit_kandidat", "gold_im_angebot", "top1",
                       "kandidaten_median", "kandidaten_max", "orakel_obergrenze_f1")},
                     ensure_ascii=False))
    print(f"sha256 {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
