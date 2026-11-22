"""Gesamtbilanz nach dem Nachzug der 38 Ausfaelle — End-to-End und conditional.

Ausgangslage: Der v2-Volltextlauf hat 699 Records geschrieben, davon 661 mit
Zellen und 38 als Ausfall (33 ``length_ohne_ergebnis``, 5 ``json_kaputt``).
Der Nachzug wiederholt genau diese 38 Records **in derselben Datei** mit
derselben ``--run-id``, aber kleinerem Antwortfenster (8.000 statt 32.000
Tokens) zusaetzlich zum gedeckelten Reparaturaufruf. Damit stehen fuer die 38
Records zwei Zeilen in ``predictions.jsonl``.

Zwei Dinge muessen hier sauber getrennt werden:

1. Die **veroeffentlichte** Bilanz (``fab15b9``) entsteht aus der *ersten*
   Zeile je ``record_id``. Das ist die Regel von ``index()`` in
   ``gesamtbilanz_v2_20261121.py`` und bleibt unangetastet; das Skript rechnet
   sie nach und bricht ab, wenn sie nicht mehr trifft.
2. Die **Nachzug-Bilanz** braucht eine andere Regel, weil die neuen Zeilen
   hinten stehen und von ``index()`` ignoriert wuerden. Sie lautet:

   je ``record_id`` die **letzte Zeile mit Zellen**, sonst die erste Zeile.

   Das ist die einzige Aenderung. Sie beruehrt weder Gold noch Matching: Die
   Zellen werden weiter mit ``metriken_20261121.bewerte`` verglichen, Toleranz
   und Schluessel unveraendert. Ein Record, der auch im Nachzug keine Zelle
   liefert, behaelt seine Ausfallzeile und zaehlt wie bisher als FN.

Die zusammengefuehrte Zeilenmenge wird als
``predictions_nachzug_20261122.jsonl`` (699 Zeilen, eine je Record) abgelegt,
damit spaetere Auswertungen nicht dieselbe Regel neu erfinden muessen.

Aufruf (aus der Repo-Wurzel):
    PYTHONPATH=public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121 \
      .venv/bin/python \
      public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/nachzug_bilanz_20261122.py
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

from metriken_20261121 import bewerte, gold_zellen, zahl

HIER = Path(__file__).resolve().parent
BENCH = HIER.parents[1]
RECORDS = BENCH / "records" / "yun699_volltext_v2.jsonl"
LAUF = BENCH / "runs" / "glm_volltext699_v2_20261121" / "predictions.jsonl"
BASELINE = BENCH / "runs" / "glm_auswertung_20261117" / "predictions.jsonl"
ZUSAMMEN = HIER / "predictions_nachzug_20261122.jsonl"
AUSGABE = HIER / "nachzug_bilanz_20261122.json"
BERICHT = HIER / "nachzug_bilanz_20261122.md"

QUELLE_NACHZUG = "volltext_v2_nachzug"

# Selbsttest: die Bilanz aus `fab15b9`. Weicht sie ab, ist entweder die
# Predictionsdatei oder die Auswertung nicht mehr die, ueber die berichtet
# wurde — dann darf dieses Skript keine neuen Zahlen ausgeben.
ERWARTET = {
    "end_to_end": {"tp": 1989, "fp": 490, "fn": 784, "f1": 0.7574},
    "conditional": {"tp": 1989, "fp": 490, "fn": 592, "records_bewertet": 613, "f1": 0.7862},
}

KENNZAHLEN = ("tp", "fp", "fn", "precision", "recall", "f1", "records_bewertet", "records_mit_zellen")


def lade(pfad: Path) -> list[dict[str, Any]]:
    return [json.loads(zeile) for zeile in pfad.read_text(encoding="utf-8").splitlines() if zeile.strip()]


def erste_je_record(zeilen: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Erste Zeile je record_id — die Regel der veroeffentlichten Bilanz."""
    aus: dict[str, dict[str, Any]] = {}
    for zeile in zeilen:
        rid = str(zeile.get("record_id") or "")
        if rid and rid not in aus:
            aus[rid] = zeile
    return aus


def zellen(zeile: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not zeile:
        return []
    return list((zeile.get("predicted") or {}).get("cells") or [])


def zusammenfuehren(zeilen: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], dict[str, bool]]:
    """Letzte Zeile mit Zellen je record_id, sonst die erste Zeile.

    Rueckgabe: (Zeilen je record_id, Fahne "diese Zeile stammt aus dem Nachzug").
    Die Fahne ist nur dann wahr, wenn die gewaehlte Zeile aus dem Nachzug kommt
    und Zellen hat; sie dient der Kosten- und Wirkungsmessung.
    """
    gruppen: dict[str, list[dict[str, Any]]] = {}
    for zeile in zeilen:
        rid = str(zeile.get("record_id") or "")
        if rid:
            gruppen.setdefault(rid, []).append(zeile)

    aus: dict[str, dict[str, Any]] = {}
    nachzug: dict[str, bool] = {}
    for rid, reihe in gruppen.items():
        mit_zellen = [z for z in reihe if zellen(z)]
        if mit_zellen:
            gewaehlt = mit_zellen[-1]
            nachzug[rid] = gewaehlt.get("quelle") == QUELLE_NACHZUG
        else:
            gewaehlt = reihe[0]
            nachzug[rid] = False
        aus[rid] = gewaehlt
    return aus, nachzug


def bilanz(teil: list[dict[str, Any]], zeilen: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """E2E und conditional mit derselben Funktion wie die veroeffentlichte Bilanz."""
    e2e = bewerte(teil, zeilen, umfang="end_to_end")
    cond = bewerte(teil, zeilen, umfang="conditional")
    return {
        "end_to_end": {k: e2e[k] for k in KENNZAHLEN if k in e2e},
        "conditional": {k: cond[k] for k in KENNZAHLEN if k in cond},
        "goldzellen": e2e["goldzellen"],
        "vorhersagezellen": e2e["vorhersagezellen"],
    }


def selbsttest(zeilen: dict[str, dict[str, Any]], records: list[dict[str, Any]]) -> dict[str, Any]:
    """Rechnet die veroeffentlichte Bilanz nach und prueft sie auf vier Stellen."""
    ist = bilanz(records, zeilen)
    abweichungen: list[str] = []
    for umfang, soll in ERWARTET.items():
        for feld, wert in soll.items():
            habe = ist[umfang].get(feld)
            if feld == "f1":
                ok = habe is not None and round(habe, 4) == wert
            else:
                ok = habe == wert
            if not ok:
                abweichungen.append(f"{umfang}.{feld}: erwartet {wert}, gerechnet {habe}")
    return {"ist": ist, "abweichungen": abweichungen, "ok": not abweichungen}


def main() -> int:
    records = lade(RECORDS)
    alle_zeilen = lade(LAUF)

    roh = erste_je_record(alle_zeilen)
    pruefung = selbsttest(roh, records)
    if not pruefung["ok"]:
        print("ABBRUCH: die veroeffentlichte Bilanz wird nicht nachgerechnet.")
        for abweichung in pruefung["abweichungen"]:
            print("  " + abweichung)
        return 1

    zusammen, nachzug_flag = zusammenfuehren(alle_zeilen)
    fehlend = [str(r["record_id"]) for r in records if str(r["record_id"]) not in zusammen]
    if fehlend:
        print(f"ABBRUCH: {len(fehlend)} Records ohne Zeile, z. B. {fehlend[:5]}")
        return 1
    if len(zusammen) != len(roh):
        print(f"ABBRUCH: {len(zusammen)} statt {len(roh)} Records nach der Zusammenfuehrung")
        return 1

    # Der Nachzug darf nur die 38 Ausfall-Records veraendern. Fuer alle anderen
    # muss die gewaehlte Zeile identisch mit der ersten sein, sonst hat die
    # Zusammenfuehrung stillschweigend mehr getan als vereinbart.
    veraendert = [
        rid for rid in zusammen if json.dumps(zusammen[rid], sort_keys=True) != json.dumps(roh[rid], sort_keys=True)
    ]
    vorher_ausfall = {rid for rid, z in roh.items() if z.get("fehlerklasse")}
    fremd = sorted(set(veraendert) - vorher_ausfall)
    if fremd:
        print(f"ABBRUCH: {len(fremd)} Records ausserhalb der 38 Ausfaelle veraendert: {fremd[:5]}")
        return 1

    ZUSAMMEN.write_text(
        "".join(json.dumps(zusammen[str(r["record_id"])], ensure_ascii=False) + "\n" for r in records),
        encoding="utf-8",
    )

    ausfall_ids = sorted(vorher_ausfall)
    teil_ausfall = [r for r in records if str(r["record_id"]) in vorher_ausfall]
    vorher = bilanz(records, roh)
    nachher = bilanz(records, zusammen)
    nur_ausfall_vorher = bilanz(teil_ausfall, roh)
    nur_ausfall_nachher = bilanz(teil_ausfall, zusammen)

    # Conditional-Grundgesamtheit des Hauptlaufs: die Records, die schon vorher
    # Zellen hatten. Der Nachzug fasst sie nicht an, ihre Zellen sind also
    # identisch. Die Zahl steht hier, damit der Rueckgang der conditional-F1
    # eindeutig als Zusammensetzungs-Effekt lesbar ist und nicht als
    # Verschlechterung der bereits beantworteten Records.
    alt_pool_ids = {rid for rid, zeile in roh.items() if zellen(zeile)}
    alt_pool = [r for r in records if str(r["record_id"]) in alt_pool_ids]
    cond_alt_pool_vorher = bilanz(alt_pool, roh)
    cond_alt_pool_nachher = bilanz(alt_pool, zusammen)
    praez_neu = nur_ausfall_nachher["end_to_end"]["precision"]

    # Zellen, die vor der Zellbilanz herausfallen: Dubletten und Zellen auf
    # Records ohne bewertbares Gold. Sie erklaeren die Differenz zwischen
    # gelieferten Zellen und TP+FP.
    rauschen: dict[str, dict[str, Any]] = {}
    for stand, zeilen_stand in (("vorher", roh), ("nachher", zusammen)):
        rohbilanz = bewerte(records, zeilen_stand, umfang="end_to_end")
        rauschen[stand] = {
            "dubletten_verworfen": rohbilanz.get("dubletten_verworfen"),
            "zellen_ohne_gold": rohbilanz.get("zellen_ohne_gold"),
        }
    ohne_gold_neu = (rauschen["nachher"]["zellen_ohne_gold"] or 0) - (
        rauschen["vorher"]["zellen_ohne_gold"] or 0
    )

    neue_zeilen = [
        z for z in alle_zeilen if z.get("quelle") == QUELLE_NACHZUG and str(z.get("record_id")) in vorher_ausfall
    ]
    je_record_neu: dict[str, dict[str, Any]] = {}
    for zeile in neue_zeilen:
        je_record_neu.setdefault(str(zeile["record_id"]), zeile)  # erste Nachzug-Zeile je Record
    gerettet = [rid for rid in ausfall_ids if zellen(zusammen[rid])]
    weiter = [rid for rid in ausfall_ids if not zellen(zusammen[rid])]

    tokens = sum((z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0) for z in neue_zeilen)
    modell_s = sum(z.get("elapsed_s") or 0 for z in neue_zeilen)
    pfade = Counter(z.get("pfad") or "standard" for z in neue_zeilen)
    klassen_neu = Counter(z.get("fehlerklasse") or "ok" for z in neue_zeilen)

    bericht = {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "regel": "je record_id die letzte Zeile mit Zellen, sonst die erste Zeile",
        "selbsttest": pruefung,
        "nachzug": {
            "zeilen": len(neue_zeilen),
            "records": len(je_record_neu),
            "records_mit_zellen": len(gerettet),
            "records_weiter_ohne_zellen": len(weiter),
            "zellen": sum(len(zellen(zusammen[rid])) for rid in gerettet),
            "klassen": dict(klassen_neu),
            "pfade": dict(pfade),
            "tokens": tokens,
            "tokens_je_record": round(tokens / len(je_record_neu), 1) if je_record_neu else 0.0,
            "modell_sekunden": round(modell_s, 1),
            "weiter_ausfall": weiter,
            "mit_max_tokens": sorted({(z.get("gateway_params") or {}).get("max_tokens") for z in neue_zeilen}),
            "prompt_version": sorted({z.get("prompt_version") for z in neue_zeilen}),
        },
        "veraenderte_records": len(veraendert),
        "ergebnisse": {
            "alle_699": {"vorher": vorher, "nachher": nachher},
            "die_38_ausfaelle": {"vorher": nur_ausfall_vorher, "nachher": nur_ausfall_nachher},
            "conditional_alt_pool": {"vorher": cond_alt_pool_vorher, "nachher": cond_alt_pool_nachher},
        },
        "zellrauschen": rauschen,
    }
    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    def f(wert: float | None) -> str:
        return "n. d." if wert is None else f"{wert:.4f}"

    zeilen_md: list[str] = [
        "# Bilanz nach dem Nachzug der 38 Ausfälle",
        "",
        f"Stand: {bericht['stand']} · Lauf `glm_volltext699_v2_20261121` · "
        "Quelle: `nachzug_bilanz_20261122.json` (dieses Skript erzeugt beide Dateien).",
        "",
        "## 0. Prüfpunkte",
        "",
        "| Prüfpunkt | Wert |",
        "|---|---|",
        f"| Veroeffentlichte Bilanz nachgerechnet | **{pruefung['ok']}** |",
        f"| E2E vorher (Kontrolle 0,7574) | {f(pruefung['ist']['end_to_end']['f1'])} |",
        f"| Conditional vorher (Kontrolle 0,7862) | {f(pruefung['ist']['conditional']['f1'])} |",
        f"| Bewertbare Goldzellen | {pruefung['ist']['goldzellen']} |",
        f"| Veränderte Records | {len(veraendert)} (alle aus den 38) |",
        f"| Zeilen in `predictions.jsonl` | {len(alle_zeilen)} |",
        "",
        "Zusammengeführt wurde mit genau einer Regel: **je `record_id` die letzte Zeile mit Zellen, "
        "sonst die erste Zeile**. Gold, Toleranz, Schlüsselbildung und Matching sind unverändert; "
        "das Skript bricht ab, wenn sich ein Record außerhalb der 38 Ausfälle ändert.",
        "",
        "## 1. Alle 699 Records",
        "",
        "| Umfang | Stand | TP | FP | FN | P | R | F1 | Records bewertet |",
        "|---|---|---:|---:|---:|---|---|---|---:|",
    ]
    for umfang, titel in (("end_to_end", "End-to-End"), ("conditional", "Conditional")):
        for stand in ("vorher", "nachher"):
            k = bericht["ergebnisse"]["alle_699"][stand][umfang]
            zeilen_md.append(
                f"| {titel} | {stand} | {k['tp']} | {k['fp']} | {k['fn']} | {f(k['precision'])} | "
                f"{f(k['recall'])} | **{f(k['f1'])}** | {k.get('records_bewertet', '—')} |"
            )
    e_v, e_n = bericht["ergebnisse"]["alle_699"]["vorher"]["end_to_end"], bericht["ergebnisse"]["alle_699"]["nachher"]["end_to_end"]
    c_v, c_n = (
        bericht["ergebnisse"]["alle_699"]["vorher"]["conditional"],
        bericht["ergebnisse"]["alle_699"]["nachher"]["conditional"],
    )
    zeilen_md += [
        "",
        f"Differenz End-to-End: **{e_n['f1'] - e_v['f1']:+.4f}** "
        f"(TP {e_n['tp'] - e_v['tp']:+d}, FP {e_n['fp'] - e_v['fp']:+d}, FN {e_n['fn'] - e_v['fn']:+d}).",
        "",
        f"Differenz Conditional: **{c_n['f1'] - c_v['f1']:+.4f}** "
        f"(TP {c_n['tp'] - c_v['tp']:+d}, FP {c_n['fp'] - c_v['fp']:+d}, FN {c_n['fn'] - c_v['fn']:+d}). "
        f"Die Grundgesamtheit wächst von {c_v.get('records_bewertet')} auf {c_n.get('records_bewertet')} Records, "
        "weil Records mit neuen Zellen neu in die conditional-Menge kommen. Conditional ist deshalb "
        "nicht mit dem Vorher-Wert allein vergleichbar; die belastbare Zahl für den Gesamtvergleich ist "
        "End-to-End.",
        "",
        f"Gegenprobe auf der **unveränderten Grundgesamtheit** von "
        f"{cond_alt_pool_nachher['conditional'].get('records_bewertet')} Records, die schon vorher Zellen "
        f"hatten: conditional liegt vorher wie nachher bei {f(cond_alt_pool_vorher['conditional']['f1'])} → "
        f"**{f(cond_alt_pool_nachher['conditional']['f1'])}**. Der Rückgang oben ist damit kein Qualitätsverlust "
        f"der bisher beantworteten Records, sondern Folge der Zusammensetzung: die 18 neu beantworteten "
        f"Records treffen mit {f(praez_neu)} genau, gegenüber {f(e_v['precision'])} im Hauptlauf.",
        "",
        "## 2. Nur die 38 Ausfall-Records",
        "",
        "| Umfang | Stand | TP | FP | FN | P | R | F1 |",
        "|---|---|---:|---:|---:|---|---|---|",
    ]
    for umfang, titel in (("end_to_end", "End-to-End"), ("conditional", "Conditional")):
        for stand in ("vorher", "nachher"):
            k = bericht["ergebnisse"]["die_38_ausfaelle"][stand][umfang]
            zeilen_md.append(
                f"| {titel} | {stand} | {k['tp']} | {k['fp']} | {k['fn']} | {f(k['precision'])} | "
                f"{f(k['recall'])} | **{f(k['f1'])}** |"
            )
    n = bericht["nachzug"]
    zeilen_md += [
        "",
        "## 3. Was der Nachzug geliefert hat",
        "",
        "| Größe | Wert |",
        "|---|---:|",
        f"| Nachzug-Zeilen | {n['zeilen']} |",
        f"| davon mit Zellen | **{n['records_mit_zellen']} von {n['records']}** |",
        f"| weiter ohne Zellen | {len(n['weiter_ausfall'])} |",
        f"| Zellen insgesamt | {n['zellen']} |",
        f"| davon als TP gewertet | {nur_ausfall_nachher['end_to_end']['tp']} |",
        f"| davon als FP gewertet | {nur_ausfall_nachher['end_to_end']['fp']} |",
        f"| davon neu ohne bewertbares Gold | {ohne_gold_neu} |",
        f"| Fehlerklassen | {n['klassen']} |",
        f"| Antwortpfad | {n['pfade']} |",
        f"| Ausgabe-Tokens | {n['tokens']:,} ({n['tokens_je_record']} je Record) |",
        f"| Modellzeit gesamt | {n['modell_sekunden']} s |",
        "",
        "Der Nachzug lief mit demselben Prompt-Version-Label und derselben Record-Datei, aber "
        f"mit einem Antwortfenster von {', '.join(str(t) for t in n['mit_max_tokens'])} Tokens statt 32.000 "
        "und dem gedeckelten Reparaturaufruf. Die Textfensterung blieb bei 70.000 Zeichen, weil sie "
        "im vollen Lauf nie bindend war (längstes Dokument 68.372 Zeichen); die Ausfälle waren "
        "Antwortschleifen, keine Textabschneidungen.",
        "",
    ]
    if n["weiter_ausfall"]:
        zeilen_md += ["Weiter ohne Zellen: " + ", ".join(f"`{rid}`" for rid in n["weiter_ausfall"]), ""]

    zeilen_md += [
        "## 4. Lesart und Grenzen",
        "",
        "- Die 38 Records waren zuvor vollständig FN. Jede jetzt gelieferte Zelle kann nur TP oder FP "
        "werden; FN kann nicht steigen. Genau das zeigen die Differenzen oben.",
        "- Conditional wächst um die neu beantworteten Records. Ein Vergleich der conditional-Zahl "
        "vorher/nachher mischt zwei Grundgesamtheiten; für Aussagen über den Lauf gilt End-to-End.",
        "- Der Nachzug hat ein anderes Antwortbudget als der Hauptlauf. Er zeigt, dass diese Records "
        "überhaupt extrahierbar sind, ist aber kein Beleg, dass der Hauptlauf mit 32.000 Tokens "
        "dasselbe geliefert hätte.",
        "- Weiterhin offen: die 164 Goldwerte, die in keinem Dokument stehen (Recall-Obergrenze 0,9409), "
        "und die 32 Records mit gültiger, aber leerer Antwort.",
        "",
    ]
    BERICHT.write_text("\n".join(zeilen_md), encoding="utf-8")

    print(f"Selbsttest: {'ok' if pruefung['ok'] else 'FEHLER'} — E2E {f(pruefung['ist']['end_to_end']['f1'])}, "
          f"conditional {f(pruefung['ist']['conditional']['f1'])}")
    for name in ("alle_699", "die_38_ausfaelle"):
        print(f"\n{name}:")
        for stand in ("vorher", "nachher"):
            e = bericht["ergebnisse"][name][stand]["end_to_end"]
            c = bericht["ergebnisse"][name][stand]["conditional"]
            print(f"  {stand:8s} E2E F1 {f(e['f1'])} (TP {e['tp']} FP {e['fp']} FN {e['fn']}) | "
                  f"cond F1 {f(c['f1'])} (TP {c['tp']} FP {c['fp']} FN {c['fn']}, "
                  f"{c.get('records_bewertet')} Records)")
    print(f"\nNachzug: {n['records_mit_zellen']}/{n['records']} Records mit Zellen, {n['zellen']} Zellen, "
          f"{n['tokens']:,} Tokens, Pfade {n['pfade']}")
    print(f"gespeichert: {AUSGABE.name}, {BERICHT.name}, {ZUSAMMEN.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
