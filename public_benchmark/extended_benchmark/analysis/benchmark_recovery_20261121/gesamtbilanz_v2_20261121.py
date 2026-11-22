"""Gesamtbilanz des v2-Volltextlaufs auf 699, 20 Referenz- und 103 P5-Records.

Verglichen wird immer auf identischem Gold und identischer Record-Menge. Die
Quellen unterscheiden sich nur darin, welcher Text dem Modell gezeigt wurde
(Baseline: Abstracts mit Tabellenverweisen, v2: Volltext mit Tabellen) bzw. wie
viel Budget es hatte (P5: 24.000 Tokens auf 103 Ausfall-Records).

Fuer v2 gilt seit dem Nachzug vom 22.11.2026 die **zusammengefuehrte
Zeilenmenge**: je ``record_id`` die letzte Zeile mit Zellen, sonst die erste
(``predictions_nachzug_20261122.jsonl``, erzeugt von
``nachzug_bilanz_20261122.py``). Die alte Regel "erste Zeile gewinnt" liest die
Nachzug-Zeilen nicht und meldet deshalb weiter 0,7574; sie steht als
Vergleichsspalte ``v2_erstlauf`` daneben unter derselben Messung. Ein
Selbsttest bricht ab, wenn die zusammengefuehrte Bilanz nicht den gemessenen
Stand trifft.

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
ZUSAMMEN = HIER / "predictions_nachzug_20261122.jsonl"
AUSGABE = HIER / "gesamtbilanz_v2_20261121.json"
BERICHT = HIER / "gesamtbilanz_v2_20261121.md"
QUELLE_NACHZUG = "volltext_v2_nachzug"

# Gemessener Stand der zusammengefuehrten 699er-Bilanz (nachzug_bilanz_20261122).
# Weicht er ab, ist die Predictionsdatei oder die Zusammenfuehrung nicht mehr
# die, ueber die berichtet wurde — dann gibt dieses Skript keine Zahlen aus.
ERWARTET = {
    "end_to_end": {"tp": 2027, "fp": 511, "fn": 746, "f1": 0.7633},
    "conditional": {"tp": 2027, "fp": 511, "fn": 630, "f1": 0.7804, "records_bewertet": 631},
}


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


def index_zusammengefuehrt(zeilen: list[dict]) -> dict[str, dict]:
    """Letzte Zeile mit Zellen je record_id, sonst die erste Zeile.

    Dieselbe Regel wie ``zusammenfuehren`` in ``nachzug_bilanz_20261122.py``.
    Sie ist noetig, weil die 38 Nachzug-Zeilen hinter den Ausfallzeilen stehen:
    ``index()`` wuerde sie nie lesen.
    """
    gruppen: dict[str, list[dict]] = {}
    for zeile in zeilen:
        rid = str(zeile.get("record_id") or "")
        if rid:
            gruppen.setdefault(rid, []).append(zeile)
    aus: dict[str, dict] = {}
    for rid, reihe in gruppen.items():
        mit_zellen = [z for z in reihe if zellen(z)]
        aus[rid] = mit_zellen[-1] if mit_zellen else reihe[0]
    return aus


def zellen(zeile: dict | None) -> list[dict]:
    if not zeile:
        return []
    return list((zeile.get("predicted") or {}).get("cells") or [])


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
        f"| Zeilenmenge v2 | zusammengeführt: {bericht['zeilenmenge']['zusammengefuehrt']} Zeilen "
        "(eine je Record), Rohdatei "
        f"{bericht['zeilenmenge']['roh']} |",
        f"| Regel | je `record_id` die letzte Zeile mit Zellen, sonst die erste |",
        f"| Selbsttest zusammengeführt | **{bericht['pruefung']['ok']}** "
        f"(E2E {bericht['ergebnisse']['alle_699']['v2_volltext']['end_to_end']['f1']:.4f}, "
        f"conditional {bericht['ergebnisse']['alle_699']['v2_volltext']['conditional']['f1']:.4f}) |",
        f"| Nachzug-Zeilen | {bericht['nachzug']['zeilen']} "
        f"({bericht['nachzug']['records_mit_zellen']} mit Zellen) |",
        f"| v2 abgeschlossen (Hauptlauf) | {status['fertig']}/{status['gesamt']} |",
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
        f"({c_v2['f1'] - c_alt['f1']:+.4f}). Das ist ein Zusammensetzungs-Effekt, kein "
        f"Qualitätsverlust: auf den {bericht['conditional_fixpool']['records']} Records, "
        "die schon der Hauptlauf beantwortet hat, steht conditional vorher wie nachher "
        f"bei {f(bericht['conditional_fixpool']['erstlauf_f1'])}. Die vom Nachzug neu "
        "beantworteten Records treffen schlechter als der Schnitt und ziehen die Kennzahl "
        "nach unten; Vergleichsbasis für Aussagen über den Lauf ist End-to-End.",
        f"- Auf den 20 Referenz-Records liegt v2 in der alten Logik bei "
        f"{f(r_v2['yun_alt']['f1'])} gegen {f(r_alt['yun_alt']['f1'])} für die Baseline; die "
        f"berichtete 0,8369 stammt aus einem Lauf auf genau diesen 20 Records.",
        "- Auf den 103 P5-Records liegt v2 vorn: "
        f"{f(bericht['ergebnisse']['p5_103']['v2_volltext']['end_to_end']['f1'])} gegen "
        f"{f(bericht['ergebnisse']['p5_103']['p5_24000']['end_to_end']['f1'])} für den P5-Lauf "
        f"({bericht['ergebnisse']['p5_103']['v2_volltext']['end_to_end']['f1'] - bericht['ergebnisse']['p5_103']['p5_24000']['end_to_end']['f1']:+.4f}). "
        "Der Unterschied ist Abdeckung, nicht Trefferqualität: Precision "
        f"{f(bericht['ergebnisse']['p5_103']['v2_volltext']['end_to_end']['precision'])} gegen "
        f"{f(bericht['ergebnisse']['p5_103']['p5_24000']['end_to_end']['precision'])}, Recall "
        f"{f(bericht['ergebnisse']['p5_103']['v2_volltext']['end_to_end']['recall'])} gegen "
        f"{f(bericht['ergebnisse']['p5_103']['p5_24000']['end_to_end']['recall'])}.",
        "",
    ]

    titel = {
        "alle_699": "1. Alle 699 Records (Grundgesamtheit)",
        "referenz_20": "2. Die 20 Referenz-Records (78 Goldzellen)",
        "p5_103": "3. Die 103 P5-Records (Budget-Ausfälle der Baseline)",
    }
    hinweise = {
        "alle_699": "`v2_volltext` ist die zusammengeführte Zeilenmenge (eine Zeile je "
        "Record). `v2_erstlauf` ist dieselbe Messung mit der alten Regel „erste Zeile "
        "gewinnt“: sie liest die 38 Nachzug-Zeilen nicht und steht nur zum Abgleich dort. "
        "Die Zeile `hybrid_v2_p5` ersetzt v2-Zeilen ohne Zellen durch die P5-Zeile; sie "
        "ist der Anschluss an die früher berichtete 0,7661 und keine eigene Messung. "
        "`v1_vorlauf` ist der abgebrochene Lauf und deckt nur seine eigenen Records ab.",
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
        "- Die 19 vom Nachzug geretteten Records liefen mit 8.000 statt 32.000 Antwort-Tokens. "
        "Für die Bilanz ist das unerheblich (jede Zelle wird gleich gezählt), für die Frage "
        "„warum scheiterte der Hauptlauf“ schon; die Abrechnung steht in "
        "`nachzug_bilanz_20261122.md`.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> None:
    records = lade(RECORDS_V2)
    records_alt = {str(r["record_id"]): r for r in lade(RECORDS_ALT)}
    ids20 = set(json.loads(STICHPROBE20.read_text(encoding="utf-8"))["ids"])

    geladen = {name: index(lade(pfad / "predictions.jsonl")) for name, pfad in LAEUFE.items()}

    # v2 auf der zusammengefuehrten Zeilenmenge. ``index()`` nimmt je Record die
    # erste Zeile und damit fuer die 38 Ausfaelle die Ausfallzeile; die
    # Nachzug-Zeilen stehen hinten und wuerden nie gelesen.
    roh_v2 = lade(LAEUFE["v2_volltext"] / "predictions.jsonl")
    erstlauf_v2 = geladen["v2_volltext"]
    geladen["v2_erstlauf"] = erstlauf_v2
    zusammengefuehrt = index_zusammengefuehrt(roh_v2)
    if len(zusammengefuehrt) != len(erstlauf_v2):
        raise SystemExit(
            f"ABBRUCH: {len(zusammengefuehrt)} statt {len(erstlauf_v2)} Records nach der Zusammenfuehrung"
        )
    geladen["v2_volltext"] = zusammengefuehrt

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

    # Selbsttest: die zusammengefuehrte Bilanz muss den gemessenen Stand treffen.
    zahlen = kennzahlen(records, zusammengefuehrt)
    abweichungen: list[str] = []
    for umfang, soll in ERWARTET.items():
        for feld, wert in soll.items():
            habe = zahlen[umfang].get(feld)
            ok = (round(habe, 4) == wert) if feld == "f1" and habe is not None else (habe == wert)
            if not ok:
                abweichungen.append(f"{umfang}.{feld}: erwartet {wert}, gerechnet {habe}")
    if abweichungen:
        raise SystemExit(
            "ABBRUCH: die zusammengefuehrte 699er-Bilanz trifft nicht den gemessenen Stand:\n  "
            + "\n  ".join(abweichungen)
        )

    # Laufstatus des Hauptlaufs: aus den ersten Zeilen, damit die 19 vom Nachzug
    # ersetzten Zeilen die Kosten des Hauptlaufs nicht verdecken.
    fertig = [r for r in records if str(r["record_id"]) in erstlauf_v2]
    klassen = Counter((z.get("fehlerklasse") or "ok") for z in erstlauf_v2.values())
    tokens = sum(
        (z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0) for z in erstlauf_v2.values()
    )
    # Modellzeit aus den Zeilen selbst; die Verzeichnis-mtime taugt nach einem
    # Neustart nicht als Startzeit (sie stammt vom ersten Anlegen des Laufs).
    modell_s = sum(z.get("elapsed_s") or 0 for z in erstlauf_v2.values())
    je_record_s = modell_s / len(erstlauf_v2) if erstlauf_v2 else 0.0

    nachzug_zeilen = [z for z in roh_v2 if z.get("quelle") == QUELLE_NACHZUG]
    nachzug_ids = {str(z["record_id"]) for z in nachzug_zeilen}
    nachzug_mit_zellen = {rid for rid in nachzug_ids if zellen(zusammengefuehrt.get(rid))}
    nachzug = {
        "zeilen": len(nachzug_zeilen),
        "records": len(nachzug_ids),
        "records_mit_zellen": len(nachzug_mit_zellen),
        "records_weiter_ohne_zellen": len(nachzug_ids - nachzug_mit_zellen),
        "zellen": sum(len(zellen(zusammengefuehrt[rid])) for rid in nachzug_mit_zellen),
        "tokens": sum(
            (z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0) for z in nachzug_zeilen
        ),
        "modell_sekunden": round(sum(z.get("elapsed_s") or 0 for z in nachzug_zeilen), 1),
    }

    # Gegenprobe zur conditional-Zahl: auf den Records, die schon der Hauptlauf
    # beantwortet hat, darf sich nichts bewegt haben.
    fixpool_ids = {rid for rid, z in erstlauf_v2.items() if zellen(z)}
    fixpool = [r for r in records if str(r["record_id"]) in fixpool_ids]
    fixpool_cond = {
        "records": len(fixpool),
        "erstlauf_f1": kennzahlen(fixpool, erstlauf_v2)["conditional"]["f1"],
        "zusammengefuehrt_f1": kennzahlen(fixpool, zusammengefuehrt)["conditional"]["f1"],
    }

    mengen = {
        "alle_699": records,
        "referenz_20": [r for r in records if str(r["record_id"]) in ids20],
        "p5_103": [r for r in records if str(r["record_id"]) in ids_p5],
    }
    quellen = {
        "alle_699": ("v2_volltext", "v2_erstlauf", "baseline", "v1_vorlauf", "hybrid_v2_p5"),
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
        "zeilenmenge": {
            "roh": len(roh_v2),
            "zusammengefuehrt": len(zusammengefuehrt),
            "records": len(records),
            "regel": "je record_id die letzte Zeile mit Zellen, sonst die erste Zeile",
            "datei": ZUSAMMEN.name,
        },
        "pruefung": {
            "ok": True,
            "erwartet": ERWARTET,
            "ist": {k: {m: zahlen[k][m] for m in ("tp", "fp", "fn", "f1")} for k in ERWARTET},
            "abweichungen": abweichungen,
        },
        "laufstatus_v2": {
            "fertig": len(fertig),
            "gesamt": len(records),
            "klassen": dict(klassen),
            "ausgabe_tokens": tokens,
            "modell_sekunden": round(modell_s, 1),
            "sekunden_je_record": round(je_record_s, 2),
            "stunden_je_thread": round(modell_s / 3600, 2),
            "hinweis": "Hauptlauf aus den ersten Zeilen; der Nachzug ist als eigener Block "
                       "ausgewiesen und in nachzug_bilanz_20261122.md abgerechnet.",
        },
        "nachzug": nachzug,
        "conditional_fixpool": fixpool_cond,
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
    print(f"Zeilenmenge v2: {len(roh_v2)} roh -> {len(zusammengefuehrt)} zusammengefuehrt "
          f"({len(records)} Records), Selbsttest {'ok' if not abweichungen else 'FEHLER'}")
    print(f"v2-Hauptlauf: {len(fertig)}/{len(records)} Records, Klassen {dict(klassen)}, "
          f"{tokens:,} Ausgabe-Tokens, {je_record_s:.1f} s Modellzeit je Record")
    print(f"Nachzug: {nachzug['records_mit_zellen']}/{nachzug['records']} Records mit Zellen, "
          f"{nachzug['zellen']} Zellen, {nachzug['tokens']:,} Tokens")
    print(f"conditional auf fixer Grundmenge ({fixpool_cond['records']} Records): "
          f"{fmt(fixpool_cond['erstlauf_f1'])} -> {fmt(fixpool_cond['zusammengefuehrt_f1'])}")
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
