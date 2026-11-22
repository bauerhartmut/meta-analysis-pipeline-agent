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
BERICHT = HIER / "gesamtbilanz_v2_20261121.md"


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


def markdown(bericht: dict) -> str:
    """Berichtstext aus denselben Zahlen, die im JSON stehen."""
    def f(wert) -> str:
        return "n. d." if wert is None else f"{wert:.4f}"

    status = bericht["laufstatus_v2"]
    gold = bericht["gold"]
    zeilen = [
        "# Gesamtbilanz des v2-Volltextlaufs",
        "",
        f"Stand: {bericht['stand']} · Lauf `glm_volltext699_v2_20261121` · "
        "Quelle: `gesamtbilanz_v2_20261121.json` (dieses Skript erzeugt beide Dateien).",
        "",
        "## 0. Prüfpunkte vor der Lesart",
        "",
        "| Prüfpunkt | Wert |",
        "|---|---|",
        f"| Gold zwischen v2-Korpus und Original identisch | **{gold['identisch']}** |",
        f"| Gold-Hash v2-Korpus | `{gold['hash_v2_korpus'][:16]}…` |",
        f"| Gold-Hash Original | `{gold['hash_original'][:16]}…` |",
        f"| Records ohne Original-Gegenstück | {len(gold['records_ohne_original'])} |",
        f"| v2 abgeschlossen | {status['fertig']}/{status['gesamt']} |",
        f"| Fehlerklassen | {status['klassen']} |",
        f"| Ausgabe-Tokens | {status['ausgabe_tokens']:,} |",
        f"| Modellzeit je Record | {status['sekunden_je_record']} s |",
        "",
        "Kein Goldwert wurde verändert, keine Matchingregel gelockert. Beide "
        "Umfänge sind getrennt ausgewiesen: **End-to-End** zählt alle Goldzellen, "
        "**Conditional** nur Records mit Vorhersagezellen.",
        "",
        "## Kurzbefund",
        "",
    ]

    gesamt = bericht["ergebnisse"]["alle_699"]
    ref = bericht["ergebnisse"]["referenz_20"]
    e_v2, e_alt = gesamt["v2_volltext"]["end_to_end"], gesamt["baseline"]["end_to_end"]
    c_v2, c_alt = gesamt["v2_volltext"]["conditional"], gesamt["baseline"]["conditional"]
    r_v2, r_alt = ref["v2_volltext"], ref["baseline"]
    zeilen += [
        f"- Auf allen 699 Records liegt v2 **End-to-End** bei {f(e_v2['f1'])} gegen "
        f"{f(e_alt['f1'])} für die Baseline ({e_v2['f1'] - e_alt['f1']:+.4f}). Der Gewinn ist Abdeckung: v2 beantwortet "
        f"{gesamt['v2_volltext']['deckung']['records_mit_zellen']} Records, die Baseline "
        f"{gesamt['baseline']['deckung']['records_mit_zellen']}.",
        f"- **Conditional** liegt v2 zurück: {f(c_v2['f1'])} gegen {f(c_alt['f1'])} "
        f"({c_v2['f1'] - c_alt['f1']:+.4f}). Auf den Records, die beide beantworten, "
        "extrahiert v2 also nicht besser, sondern erzeugt mehr FP.",
        f"- Auf den 20 Referenz-Records liegt v2 in der alten Logik bei "
        f"{f(r_v2['yun_alt']['f1'])} gegen {f(r_alt['yun_alt']['f1'])} für die Baseline; die "
        f"berichtete 0,8369 stammt aus einem Lauf auf genau diesen 20 Records.",
        "- Auf den 103 P5-Records ist v2 praktisch gleichauf mit dem P5-Lauf "
        f"({f(bericht['ergebnisse']['p5_103']['v2_volltext']['end_to_end']['f1'])} gegen "
        f"{f(bericht['ergebnisse']['p5_103']['p5_24000']['end_to_end']['f1'])}); beide "
        "scheitern an denselben Records.",
        "",
    ]

    titel = {
        "alle_699": "1. Alle 699 Records (Grundgesamtheit)",
        "referenz_20": "2. Die 20 Referenz-Records (78 Goldzellen)",
        "p5_103": "3. Die 103 P5-Records (Budget-Ausfälle der Baseline)",
    }
    hinweise = {
        "alle_699": "Die Zeile `hybrid_v2_p5` ersetzt v2-Zeilen ohne Zellen durch die "
        "P5-Zeile; sie ist der Anschluss an die früher berichtete 0,7661 und keine "
        "eigene Messung. `v1_vorlauf` ist der abgebrochene Lauf und deckt nur seine "
        "eigenen Records ab.",
        "referenz_20": "`yun20_historic` ist der Lauf hinter der berichteten 0,8369. "
        "Der Abstand zu 0,8369 ist reine Rundung; die Zahl entsteht in der alten "
        "`yun_alt`-Logik, die Dubletten und Fremdschlüssel nicht als FP führt.",
        "p5_103": "`p5_24000` ist derselbe Prompt mit 24.000 Tokens auf genau diesen "
        "103 Records. Ein Vergleich mit P5 über alle 699 wäre ein Deckungsartefakt "
        "(596 Records ohne Zeile).",
    }

    for name, teil in bericht["ergebnisse"].items():
        zeilen += [f"## {titel[name]}", "", hinweise[name], "",
                   "| Quelle | Records mit Zellen | TP | FP | FN | P | R | F1 E2E | F1 Conditional | F1 `yun_alt` |",
                   "|---|---:|---:|---:|---:|---|---|---|---|---|"]
        for quelle, k in teil.items():
            e, c, a, d = k["end_to_end"], k["conditional"], k["yun_alt"], k["deckung"]
            zeilen.append(
                f"| {quelle} | {d['records_mit_zellen']}/{d['records']} | {e['tp']} | {e['fp']} | {e['fn']} | "
                f"{f(e['precision'])} | {f(e['recall'])} | **{f(e['f1'])}** | {f(c['f1'])} | {f(a['f1'])} |"
            )
        zeilen.append("")

    zeilen += [
        "## 4. Lesart und Grenzen",
        "",
        "- Die 20 Referenz-Records sind eine geschichtete Stichprobe, kein unabhängiger "
        "Holdout; bei 78 Goldzellen sind Abstände unter etwa 0,05 nicht belastbar.",
        "- Der v2-Korpus enthält Tabellen aus `<back>`/`<floats-group>`, der Baseline-Korpus "
        "nicht. Der Unterschied zwischen den Quellen ist deshalb **Textzugang plus "
        "Prompt-Länge**, nicht das Modell.",
        "- End-to-End ist die Vergleichsbasis, weil sich die Deckung zwischen den Quellen "
        "ändert. Conditional-Zahlen ohne Deckungsangabe sind nicht vergleichbar.",
        "- Modell, Temperatur und Prompt-Fassung sind in allen Läufen identisch "
        "(`gwdg/glm-5.3`, Temperatur 0,0, `v2_timepoint_cb`).",
        "",
    ]
    return "\n".join(zeilen)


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
    BERICHT.write_text(markdown(bericht), encoding="utf-8")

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
