"""Gesamtbilanz des v2-Volltextlaufs auf 699, 20 Referenz- und 103 P5-Records.

Verglichen wird immer auf identischem Gold und identischer Record-Menge. Die
Quellen unterscheiden sich nur darin, welcher Text dem Modell gezeigt wurde
(Baseline: Abstracts mit Tabellenverweisen, v2: Volltext mit Tabellen) bzw. wie
viel Budget es hatte (P5: 24.000 Tokens auf 103 Ausfall-Records).

Ausgegeben werden fuer jede Record-Menge und jede Quelle:

* End-to-End und Conditional mit der strengen Zellbilanz (Feld + Arm)
* die alte ``yun_alt``-Logik, damit die 0,8369 auf den 20 Records direkt
  daneben steht
* Deckung: Records mit Vorhersagezellen, Goldabdeckung

Zusaetzlich der Laufstatus von v2 und ein Hybrid (v2-Zeile, ersetzt durch die
P5-Zeile, wo v2 keine Zellen liefert), damit die 0,7661 anschlussfaehig bleibt.

Aufruf:
    ../../.venv/bin/python gesamtbilanz_v2_20261121.py
"""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from metriken_20261121 import bewerte, bewerte_yun_alt, gold_zellen, zahl

HIER = Path(__file__).resolve().parent
BENCH = HIER.parents[1]
RECORDS_V2 = BENCH / "records" / "yun699_volltext_v2.jsonl"
RECORDS_ALT = BENCH / "yun_full" / "records" / "yun699.jsonl"
STICHPROBE20 = BENCH / "yun_full" / "stichprobe20.json"

LAEUFE = {
    "v2_volltext": BENCH / "runs" / "glm_volltext699_v2_20261121",
    "baseline": BENCH / "runs" / "glm_auswertung_20261117",
    "v1_vorlauf": BENCH / "runs" / "glm_volltext699_20261121",
    "p5_24000": BENCH / "runs" / "yun699_p5_24000_20261118",
    "yun20_historic": BENCH / "runs" / "yun20_8000_glm_cb_20261116",
}
AUSGABE = HIER / "gesamtbilanz_v2_20261121.json"


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    """Erste Zeile je record_id gewinnt (spaetere Wiederholungen ueberschreiben nicht)."""
    aus: dict[str, dict] = {}
    for zeile in zeilen:
        rid = zeile.get("record_id")
        if rid and str(rid) not in aus:
            aus[str(rid)] = zeile
    return aus


def gold_hash(records: list[dict]) -> str:
    """Stabiler Hash ueber Record-Ids und Goldzellen, unabhaengig von der Reihenfolge."""
    h = hashlib.sha256()
    for record in sorted(records, key=lambda r: str(r["record_id"])):
        h.update(str(record["record_id"]).encode("utf-8"))
        for zelle in gold_zellen(record):
            h.update(
                json.dumps(
                    [zelle.get("field"), zelle.get("arm"), zelle.get("value"), zelle.get("timepoint")],
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
            )
    return h.hexdigest()


def kennzahlen(teil: list[dict], zeilen: dict[str, dict]) -> dict:
    e2e = bewerte(teil, zeilen, umfang="end_to_end")
    cond = bewerte(teil, zeilen, umfang="conditional")
    alt = bewerte_yun_alt(teil, zeilen)
    mit_zellen = sum(1 for r in teil if ((zeilen.get(str(r["record_id"])) or {}).get("predicted") or {}).get("cells"))
    gold = sum(1 for r in teil for c in gold_zellen(r) if zahl(c.get("value")) is not None)
    return {
        "end_to_end": {k: e2e[k] for k in ("tp", "fp", "fn", "fn_ohne_vorhersage", "precision", "recall", "f1")},
        "conditional": {k: cond[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1", "records_bewertet")},
        "yun_alt": {k: alt[k] for k in ("richtig", "falsch", "fehlend", "precision", "recall", "f1")},
        "deckung": {
            "records": len(teil),
            "records_mit_zellen": mit_zellen,
            "goldzellen_bewertbar": gold,
            "zellen": e2e["vorhersagezellen"],
            "zellen_ohne_gold": e2e["zellen_ohne_gold"],
        },
    }


def hybrid(teil: list[dict], haupt: dict[str, dict], ersatz: dict[str, dict]) -> dict[str, dict]:
    """Hauptzeile, aber wo sie keine Zellen hat, die Ersatzzeile."""
    aus = dict(haupt)
    for record in teil:
        rid = str(record["record_id"])
        hat = bool(((haupt.get(rid) or {}).get("predicted") or {}).get("cells"))
        if not hat and rid in ersatz:
            aus[rid] = ersatz[rid]
    return aus


def main() -> None:
    records = lade(RECORDS_V2)
    records_alt = {str(r["record_id"]): r for r in lade(RECORDS_ALT)}
    ids20 = set(json.loads(STICHPROBE20.read_text(encoding="utf-8"))["ids"])

    geladen = {name: index(lade(pfad / "predictions.jsonl")) for name, pfad in LAEUFE.items()}
    ids_p5 = set(geladen["p5_24000"])

    hash_v2 = gold_hash(records)
    hash_alt = gold_hash(list(records_alt.values()))
    # Gold muss zwischen neuem Korpus und Original identisch sein; sonst ist der
    # Vergleich mit den Altzahlen wertlos und das Skript sagt es laut.
    gold_identisch = all(
        json.dumps(gold_zellen(r), sort_keys=True, ensure_ascii=False)
        == json.dumps(gold_zellen(records_alt[str(r["record_id"])]), sort_keys=True, ensure_ascii=False)
        for r in records
        if str(r["record_id"]) in records_alt
    )
    fehlend_im_altkorpus = [str(r["record_id"]) for r in records if str(r["record_id"]) not in records_alt]

    v2 = geladen["v2_volltext"]
    fertig = [r for r in records if str(r["record_id"]) in v2]
    klassen = Counter((z.get("fehlerklasse") or "ok") for z in v2.values())
    tokens = sum((z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0) for z in v2.values())
    # Modellzeit aus den Zeilen selbst; die Verzeichnis-mtime taugt nach einem
    # Neustart nicht als Startzeit (sie stammt vom ersten Anlegen des Laufs).
    modell_s = sum(z.get("elapsed_s") or 0 for z in v2.values())
    je_record_s = modell_s / len(v2) if v2 else 0.0

    mengen = {
        "alle_699": records,
        "referenz_20": [r for r in records if str(r["record_id"]) in ids20],
        "p5_103": [r for r in records if str(r["record_id"]) in ids_p5],
    }
    quellen = {
        "alle_699": ("v2_volltext", "baseline", "v1_vorlauf", "hybrid_v2_p5"),
        "referenz_20": ("v2_volltext", "baseline", "yun20_historic"),
        "p5_103": ("v2_volltext", "p5_24000", "baseline"),
    }

    bericht: dict = {
        "stand": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
        "gold": {
            "hash_v2_korpus": hash_v2,
            "hash_original": hash_alt,
            "identisch": gold_identisch and hash_v2 == hash_alt,
            "records_ohne_original": fehlend_im_altkorpus,
        },
        "laufstatus_v2": {
            "fertig": len(fertig),
            "gesamt": len(records),
            "klassen": dict(klassen),
            "ausgabe_tokens": tokens,
            "modell_sekunden": round(modell_s, 1),
            "sekunden_je_record": round(je_record_s, 2),
            "stunden_je_thread": round(modell_s / 3600, 2),
        },
        "mengen": {name: len(teil) for name, teil in mengen.items()},
        "ergebnisse": {},
    }

    for name, teil in mengen.items():
        bericht["ergebnisse"][name] = {}
        for quelle in quellen[name]:
            if quelle == "hybrid_v2_p5":
                zeilen = hybrid(teil, v2, geladen["p5_24000"])
            else:
                zeilen = geladen[quelle]
            bericht["ergebnisse"][name][quelle] = kennzahlen(teil, zeilen)

    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    def fmt(wert) -> str:
        return "n. d." if wert is None else f"{wert:.4f}"

    print(f"Gold identisch mit Original: {bericht['gold']['identisch']} ({hash_v2[:16]}…)")
    print(f"v2-Lauf: {len(fertig)}/{len(records)} Records, Klassen {dict(klassen)}, "
          f"{tokens:,} Ausgabe-Tokens, {je_record_s:.1f} s Modellzeit je Record")
    for name in mengen:
        print(f"\n{name} ({len(mengen[name])} Records):")
        for quelle, k in bericht["ergebnisse"][name].items():
            e, c, a = k["end_to_end"], k["conditional"], k["yun_alt"]
            print(f"  {quelle:16s} E2E F1 {fmt(e['f1'])} (P {fmt(e['precision'])} R {fmt(e['recall'])}, "
                  f"TP {e['tp']} FP {e['fp']} FN {e['fn']}) | cond F1 {fmt(c['f1'])} | "
                  f"yun_alt F1 {fmt(a['f1'])} | Zellen in {k['deckung']['records_mit_zellen']}/{k['deckung']['records']} Records")
    print(f"\ngespeichert: {AUSGABE}")


if __name__ == "__main__":
    main()
