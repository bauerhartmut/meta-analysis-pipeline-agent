"""Zerlegung der zusaetzlichen FP des v2-Laufs, offline und ohne Goldaenderung.

Frage: Woher kommen die FP, die v2 gegenueber der Baseline zusaetzlich erzeugt —
und wie viele davon liegen ueberhaupt auf Records, die **beide** Quellen
beantwortet haben?

Die Gesamtdifferenz (FP v2 minus FP Baseline) hat drei Quellen, die getrennt
ausgewiesen werden:

* ``gemeinsam`` - beide Quellen haben Vorhersagezellen. Zusaetzlich sind hier
  nur die v2-FP, die in der Baseline **kein** Gegenstueck mit gleichem
  Schluessel und Wert haben.
* ``nur_v2`` - nur v2 hat Zellen. Jede FP dort ist automatisch zusaetzlich,
  weil die Baseline an diesen Records nichts ausgegeben hat.
* ``nur_baseline`` - nur die Baseline hat Zellen; hier kann v2 keine FP
  erzeugen, die Baseline-FP dieser Gruppe zaehlen aber in ihre Gesamtzahl.

Jede zusaetzliche Zelle bekommt genau eine Ursache, in fester Reihenfolge:

1. ``schluessel_ohne_gold`` - Schluessel existiert im Gold des Records nicht
2. ``dublette`` - derselbe Schluessel war in der Vorhersage schon belegt
3. ``wert_anderer_schluessel`` - Wert ist ein Goldwert eines anderen
   Schluessels desselben Records (Zeilen-/Arm-/Zeitpunktbindung)
4. ``wert_anderer_record`` - Wert ist ein Goldwert desselben Schluessels in
   einem anderen Record derselben Publikation
5. ``skalierung`` - Wert passt zum Goldwert ueber Faktor 100 oder ueber die
   vorhergesagte Gruppengroesse (Prozent statt Anzahl o. ae.)
6. ``wert_im_dokument`` - Wert steht als Zahl im Dokument, ist aber an diesem
   Schluessel falsch
7. ``wert_nicht_im_dokument`` - Wert steht nirgends im Dokument

Die Reihenfolge ist eine Heuristik: Eine Zelle kann mehrere Merkmale tragen,
gezaehlt wird das erste zutreffende. Das steht so auch im Bericht.

Datengrundlage ist die **zusammengefuehrte Zeilenmenge** des Laufs
(``index_zusammengefuehrt``: je ``record_id`` die letzte Zeile mit Zellen, sonst
die erste). Die alte Regel "erste Zeile gewinnt" liest die 38 Nachzug-Zeilen
nicht und rechnet deshalb mit weniger FP; sie wird als ``vergleich_erstlauf``
mitgefuehrt, damit der Unterschied sichtbar bleibt. Ein Selbsttest bricht ab,
wenn TP/FP nicht den Stand von ``gesamtbilanz_v2_20261121.json`` treffen.

Aufruf:
    ../../.venv/bin/python fp_zerlegung_20261121.py
"""

from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from metriken_20261121 import TOLERANZ, gold_zellen, schluessel, vorhersage_zellen, zahl

HIER = Path(__file__).resolve().parent
BENCH = HIER.parents[1]
REPO = BENCH.parents[1]
RECORDS = BENCH / "records" / "yun699_volltext_v2.jsonl"
V2 = BENCH / "runs" / "glm_volltext699_v2_20261121" / "predictions.jsonl"
BASELINE = BENCH / "runs" / "glm_auswertung_20261117" / "predictions.jsonl"
ZUSAMMEN = HIER / "predictions_nachzug_20261122.jsonl"
AUSGABE = HIER / "fp_zerlegung_20261121.json"
BERICHT = HIER / "fp_zerlegung_20261121.md"
GESAMT = HIER / "gesamtbilanz_v2_20261121.json"

# Gemessener Stand der zusammengefuehrten 699er-Bilanz (conditional; wie hier
# zaehlen Records ohne numerisches Gold keine FP). Weicht er ab, ist die
# Predictionsdatei nicht mehr die, ueber die berichtet wurde.
ERWARTET = {"tp": 2027, "fp": 511}

TEXT: dict[str, str] = {}


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    """Erste Zeile je record_id gewinnt (Erstlauf-Stand, fuer den Vergleich)."""
    aus: dict[str, dict] = {}
    for zeile in zeilen:
        rid = str(zeile.get("record_id") or "")
        if rid and rid not in aus:
            aus[rid] = zeile
    return aus


def index_zusammengefuehrt(zeilen: list[dict]) -> dict[str, dict]:
    """Letzte Zeile mit Zellen je record_id, sonst die erste Zeile.

    Dieselbe Regel wie ``index_zusammengefuehrt`` in
    ``gesamtbilanz_v2_20261121.py`` und ``zusammenfuehren`` in
    ``nachzug_bilanz_20261122.py``. ``index()`` liest die 38 Nachzug-Zeilen nie,
    weil sie hinter den Ausfallzeilen stehen.
    """
    gruppen: dict[str, list[dict]] = {}
    for zeile in zeilen:
        rid = str(zeile.get("record_id") or "")
        if rid:
            gruppen.setdefault(rid, []).append(zeile)
    aus: dict[str, dict] = {}
    for rid, reihe in gruppen.items():
        mit_zellen = [z for z in reihe if ((z.get("predicted") or {}).get("cells"))]
        aus[rid] = mit_zellen[-1] if mit_zellen else reihe[0]
    return aus


def dokumenttext(record: dict) -> str:
    """Text des Dokuments, einmal je Publikation geladen."""
    doc = record.get("document") or {}
    pfad = doc.get("path") or ""
    key = str(doc.get("id") or pfad)
    if key not in TEXT:
        try:
            TEXT[key] = (REPO / pfad).read_text(encoding="utf-8")
        except OSError:
            TEXT[key] = ""
    return TEXT[key]


def im_text(text: str, wert: float) -> bool:
    if not text:
        return False
    formen = {f"{wert:g}", f"{wert:.1f}", f"{wert:.2f}", f"{wert:.3f}"}
    for form in formen | {f.replace(".", ",") for f in formen}:
        if form in text:
            return True
    return False


def zellbilanz(record: dict, zeile: dict | None) -> tuple[list[dict], list[dict]]:
    """(TP-Schluessel, FP-Zellen) nach der strengen Zellbilanz (Feld + Arm)."""
    gold = [(schluessel(c, "feld_arm"), zahl(c.get("value"))) for c in gold_zellen(record)]
    gold_num = [(k, v) for k, v in gold if v is not None]
    if not gold_num:
        return [], []

    vor = []
    for i, zelle in enumerate(vorhersage_zellen(zeile)):
        wert = zahl(zelle.get("value"))
        if wert is not None:
            vor.append({"i": i, "key": schluessel(zelle, "feld_arm"), "wert": wert})

    verbraucht = [False] * len(vor)
    tp: list[dict] = []
    for key, soll in gold_num:
        for eintrag in vor:
            if verbraucht[eintrag["i"]] or eintrag["key"] != key:
                continue
            if abs(eintrag["wert"] - soll) <= TOLERANZ:
                verbraucht[eintrag["i"]] = True
                tp.append({"key": key, "wert": soll})
                break

    gold_keys = {k for k, _v in gold_num}
    fp = [dict(eintrag, gold_keys=gold_keys) for eintrag in vor if not verbraucht[eintrag["i"]]]
    fp.sort(key=lambda e: e["i"])
    return tp, fp


def klassifiziere(
    record: dict,
    fp: dict,
    belegte: set[tuple[str, ...]],
    gold_je_record: dict[str, dict[tuple[str, ...], float]],
    gold_je_pmc: dict[str, dict[str, dict[tuple[str, ...], float]]],
    gruppen: dict[str, float],
) -> dict[str, Any]:
    key, wert = fp["key"], fp["wert"]
    feld, arm = key[0], key[1]
    if key not in fp["gold_keys"]:
        return {"ursache": "schluessel_ohne_gold"}
    if key in belegte:
        return {"ursache": "dublette"}

    eigene = gold_je_record.get(str(record["record_id"]), {})
    for anderer_key, anderer_wert in eigene.items():
        if anderer_key != key and abs(anderer_wert - wert) <= TOLERANZ:
            return {"ursache": "wert_anderer_schluessel", "von": list(anderer_key)}

    pmc = str((record.get("document") or {}).get("id") or "")
    for rid, werte in gold_je_pmc.get(pmc, {}).items():
        if rid != str(record["record_id"]) and key in werte and abs(werte[key] - wert) <= TOLERANZ:
            return {"ursache": "wert_anderer_record", "von": rid}

    soll = eigene.get(key)
    if soll is not None:
        for faktor in (100.0, 0.01):
            if abs(wert * faktor - soll) <= max(TOLERANZ, abs(soll) * 0.005):
                return {"ursache": "skalierung", "faktor": round(1 / faktor)}
        n = gruppen.get(arm)
        if n and float(n).is_integer():
            if abs(wert / n - soll) <= max(TOLERANZ, abs(soll) * 0.01):
                return {"ursache": "skalierung", "faktor": f"1/{int(n)}"}
            if abs(wert * n - soll) <= max(TOLERANZ, abs(soll) * 0.01):
                return {"ursache": "skalierung", "faktor": int(n)}

    if im_text(dokumenttext(record), wert):
        return {"ursache": "wert_im_dokument"}
    return {"ursache": "wert_nicht_im_dokument"}


def gruppen_von(record: dict, zeile: dict | None) -> dict[str, float]:
    aus: dict[str, float] = {}
    for zelle in vorhersage_zellen(zeile):
        feld = str(zelle.get("field") or "")
        if not feld.endswith("group_size"):
            continue
        arm = str(zelle.get("arm") or ("intervention" if feld.startswith("intervention") else "comparator"))
        wert = zahl(zelle.get("value"))
        if wert is not None:
            aus[arm] = wert
    return aus


def zerlege(v2: dict[str, dict]) -> dict[str, Any]:
    """Vollstaendige Zerlegung fuer genau eine v2-Zeilenmenge.

    Laedt Records, Baseline und Gold selbst, damit derselbe Code sowohl auf der
    zusammengefuehrten Zeilenmenge als auch auf dem Erstlauf laufen kann.
    """
    records = lade(RECORDS)
    alt = index(lade(BASELINE))

    gold_je_record: dict[str, dict[tuple[str, ...], float]] = {}
    gold_je_pmc: dict[str, dict[str, dict[tuple[str, ...], float]]] = defaultdict(dict)
    for record in records:
        rid = str(record["record_id"])
        werte = {
            schluessel(c, "feld_arm"): zahl(c.get("value"))
            for c in gold_zellen(record)
            if zahl(c.get("value")) is not None
        }
        gold_je_record[rid] = werte
        gold_je_pmc[str((record.get("document") or {}).get("id") or "")][rid] = werte

    def hat_zellen(zeile: dict | None) -> bool:
        return bool(((zeile or {}).get("predicted") or {}).get("cells"))

    gruppen: dict[str, list[dict]] = {"gemeinsam": [], "nur_v2": [], "nur_baseline": []}
    for record in records:
        rid = str(record["record_id"])
        n_v2, n_alt = hat_zellen(v2.get(rid)), hat_zellen(alt.get(rid))
        if n_v2 and n_alt:
            gruppen["gemeinsam"].append(record)
        elif n_v2:
            gruppen["nur_v2"].append(record)
        elif n_alt:
            gruppen["nur_baseline"].append(record)

    ergebnis: dict[str, Any] = {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "geltung": "v2-Lauf glm_volltext699_v2_20261121 gegen Baseline glm_auswertung_20261117, "
                   "Gold unveraendert, kein Netzaufruf",
        "gruppen": {},
    }
    alle_zusatz: list[dict] = []
    summen = {"fp_v2": 0, "fp_baseline": 0, "tp_v2": 0, "tp_baseline": 0}

    for name, teil in gruppen.items():
        zusatz: list[dict] = []
        fp_v2_sum = fp_alt_sum = tp_v2_sum = tp_alt_sum = 0
        for record in teil:
            rid = str(record["record_id"])
            tp_v2, fp_v2 = zellbilanz(record, v2.get(rid))
            tp_alt, fp_alt = zellbilanz(record, alt.get(rid))
            tp_v2_sum += len(tp_v2)
            tp_alt_sum += len(tp_alt)
            fp_v2_sum += len(fp_v2)
            fp_alt_sum += len(fp_alt)

            if name == "gemeinsam":
                reste = [dict(e, frei=True) for e in fp_alt]
                for eintrag in fp_v2:
                    gegen = False
                    for kandidat in reste:
                        if kandidat["frei"] and kandidat["key"] == eintrag["key"] and abs(kandidat["wert"] - eintrag["wert"]) <= TOLERANZ:
                            kandidat["frei"] = False
                            gegen = True
                            break
                    eintrag["auch_baseline"] = gegen
                zu_pruefen = [e for e in fp_v2 if not e["auch_baseline"]]
            else:
                zu_pruefen = fp_v2

            vor_gruppe = gruppen_von(record, v2.get(rid))
            belegte: set[tuple[str, ...]] = set()
            for eintrag in fp_v2:
                if any(e is eintrag for e in zu_pruefen):
                    info = klassifiziere(record, eintrag, belegte, gold_je_record, gold_je_pmc, vor_gruppe)
                    zusatz.append(
                        {
                            "record_id": rid,
                            "pmc": str((record.get("document") or {}).get("id") or ""),
                            "gruppe": name,
                            "feld": eintrag["key"][0],
                            "arm": eintrag["key"][1],
                            "wert": eintrag["wert"],
                            **info,
                        }
                    )
                belegte.add(eintrag["key"])

        ergebnis["gruppen"][name] = {
            "records": len(teil),
            "tp_v2": tp_v2_sum,
            "tp_baseline": tp_alt_sum,
            "fp_v2": fp_v2_sum,
            "fp_baseline": fp_alt_sum,
            "zusatz_fp": len(zusatz),
            "baseline_fp_ohne_gegenstueck": fp_alt_sum - sum(
                1 for e in fp_v2 if e.get("auch_baseline")
            ) if name == "gemeinsam" else None,
            "je_feld": dict(Counter(e["feld"] for e in zusatz).most_common()),
            "je_arm": dict(Counter(e["arm"] for e in zusatz).most_common()),
            "je_ursache": dict(Counter(e["ursache"] for e in zusatz).most_common()),
            "je_feld_ursache": {
                f"{feld}|{ursache}": n
                for (feld, ursache), n in Counter((e["feld"], e["ursache"]) for e in zusatz).most_common()
            },
            "je_feld_arm": {
                f"{feld}|{arm}": n
                for (feld, arm), n in Counter((e["feld"], e["arm"]) for e in zusatz).most_common()
            },
        }
        summen["fp_v2"] += fp_v2_sum
        summen["fp_baseline"] += fp_alt_sum
        summen["tp_v2"] += tp_v2_sum
        summen["tp_baseline"] += tp_alt_sum
        alle_zusatz += zusatz

    gemeinsam = ergebnis["gruppen"]["gemeinsam"]
    baseline_tp_ohne_v2 = 0
    for record in gruppen["gemeinsam"]:
        rid = str(record["record_id"])
        tp_alt, _ = zellbilanz(record, alt.get(rid))
        tp_v2, _ = zellbilanz(record, v2.get(rid))
        v2_keys = {tuple(t["key"]) for t in tp_v2}
        baseline_tp_ohne_v2 += sum(1 for t in tp_alt if tuple(t["key"]) not in v2_keys)

    ergebnis["summen"] = {
        **summen,
        "fp_differenz": summen["fp_v2"] - summen["fp_baseline"],
        "zusatz_fp_gesamt": len(alle_zusatz),
        "baseline_tp_ohne_v2_tp_gemeinsam": baseline_tp_ohne_v2,
    }
    ergebnis["beispiele"] = sorted(alle_zusatz, key=lambda e: (e["gruppe"], e["ursache"], e["feld"]))[:30]
    return ergebnis


def main() -> None:
    records = lade(RECORDS)
    roh = lade(V2)
    erstlauf = index(roh)
    zusammengefuehrt = index_zusammengefuehrt(roh)
    if len(zusammengefuehrt) != len(records):
        raise SystemExit(
            f"ABBRUCH: {len(zusammengefuehrt)} statt {len(records)} Records nach der Zusammenfuehrung"
        )

    jetzt = zerlege(zusammengefuehrt)
    vorher = zerlege(erstlauf)

    # Selbsttest: die zusammengefuehrte Zerlegung muss den gemessenen Stand der
    # Gesamtbilanz treffen. Sonst ist die Predictionsdatei nicht mehr die, ueber
    # die berichtet wurde, und dieses Skript gibt keine Zahlen aus.
    gesamt = json.loads(GESAMT.read_text(encoding="utf-8"))
    veroeffentlicht = gesamt["ergebnisse"]["alle_699"]["v2_volltext"]["conditional"]
    def ist_summe(feld: str) -> int:
        return jetzt["summen"]["tp_v2" if feld == "tp" else "fp_v2"]

    abweichungen: list[str] = []
    for feld, soll in ERWARTET.items():
        habe = ist_summe(feld)
        if habe != soll:
            abweichungen.append(f"{feld}: erwartet {soll}, gerechnet {habe}")
    for feld in ("tp", "fp"):
        if ist_summe(feld) != veroeffentlicht[feld]:
            abweichungen.append(
                f"{feld}: gesamtbilanz_v2_20261121.json sagt {veroeffentlicht[feld]}, "
                f"diese Zerlegung rechnet {ist_summe(feld)}"
            )
    if abweichungen:
        raise SystemExit(
            "ABBRUCH: die Zerlegung trifft nicht den gemessenen Stand der "
            "zusammengefuehrten 699er-Bilanz:\n  " + "\n  ".join(abweichungen)
        )

    ergebnis: dict[str, Any] = {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "geltung": "v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten "
                   "Zeilenmenge gegen Baseline glm_auswertung_20261117, Gold "
                   "unveraendert, kein Netzaufruf",
        "zeilenmenge": {
            "roh": len(roh),
            "zusammengefuehrt": len(zusammengefuehrt),
            "records": len(records),
            "regel": "je record_id die letzte Zeile mit Zellen, sonst die erste Zeile",
            "datei": ZUSAMMEN.name,
        },
        "pruefung": {
            "ok": True,
            "erwartet": ERWARTET,
            "ist": {"tp": jetzt["summen"]["tp_v2"], "fp": jetzt["summen"]["fp_v2"]},
            "stimmig_mit_gesamtbilanz": True,
        },
        "gruppen": jetzt["gruppen"],
        "summen": jetzt["summen"],
        "beispiele": jetzt["beispiele"],
        "vergleich_erstlauf": vorher,
    }

    AUSGABE.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    BERICHT.write_text(markdown(ergebnis), encoding="utf-8")

    s = ergebnis["summen"]
    gemeinsam = ergebnis["gruppen"]["gemeinsam"]
    print(f"Zeilenmenge v2: {len(roh)} roh -> {len(zusammengefuehrt)} zusammengefuehrt "
          f"({len(records)} Records), Selbsttest ok: TP {s['tp_v2']} FP {s['fp_v2']}")
    print(f"Erstlauf (erste Zeile): TP {vorher['summen']['tp_v2']} "
          f"FP {vorher['summen']['fp_v2']}")
    print(f"Records-Gruppen: gemeinsam {gemeinsam['records']}, "
          f"nur v2 {ergebnis['gruppen']['nur_v2']['records']}, "
          f"nur Baseline {ergebnis['gruppen']['nur_baseline']['records']}")
    print(f"FP v2 {s['fp_v2']} / Baseline {s['fp_baseline']} / Differenz {s['fp_differenz']:+d}")
    print(f"Zusaetzliche FP gesamt {s['zusatz_fp_gesamt']}: "
          f"gemeinsam {gemeinsam['zusatz_fp']}, nur v2 {ergebnis['gruppen']['nur_v2']['zusatz_fp']}")
    for name in ("gemeinsam", "nur_v2"):
        g = ergebnis["gruppen"][name]
        print(f"  {name}: je Feld {g['je_feld']}")
        print(f"           je Arm {g['je_arm']}")
        print(f"           je Ursache {g['je_ursache']}")
    print(f"gespeichert: {AUSGABE}")
    print(f"gespeichert: {BERICHT}")


def markdown(bericht: dict) -> str:
    s = bericht["summen"]
    g = bericht["gruppen"]
    gemeinsam, nur_v2 = g["gemeinsam"], g["nur_v2"]
    zm = bericht["zeilenmenge"]
    vor = bericht["vergleich_erstlauf"]

    zeilen = [
        "# Zusaetzliche FP des v2-Laufs: Zerlegung nach Feld, Arm und Ursache",
        "",
        f"Stand: {bericht['stand']} · {bericht['geltung']}",
        "",
        "Quelle: `fp_zerlegung_20261121.json`; dieses Skript erzeugt beide Dateien.",
        "",
        "## 0. Zeilenmenge und Selbsttest",
        "",
        "| Prüfpunkt | Wert |",
        "|---|---|",
        f"| Zeilenmenge v2 | {zm['roh']} roh -> **{zm['zusammengefuehrt']} zusammengefuehrt** |",
        f"| Regel | {zm['regel']} |",
        f"| Selbsttest | **{bericht['pruefung']['ok']}** — TP {bericht['pruefung']['ist']['tp']}, "
        f"FP {bericht['pruefung']['ist']['fp']}, deckungsgleich mit `gesamtbilanz_v2_20261121.json` |",
        "",
        "Alle Zahlen unten stehen auf der zusammengefuehrten Zeilenmenge. Der alte "
        "Stand („erste Zeile je record_id“) ist zum Abgleich mitgefuehrt, weil er die "
        "19 vom Nachzug geretteten Records nicht liest:",
        "",
        "| Groesse | Erstlauf (erste Zeile) | zusammengefuehrt | Differenz |",
        "|---|---:|---:|---:|",
        f"| FP v2 | {vor['summen']['fp_v2']} | **{s['fp_v2']}** | "
        f"{s['fp_v2'] - vor['summen']['fp_v2']:+d} |",
        f"| TP v2 | {vor['summen']['tp_v2']} | **{s['tp_v2']}** | "
        f"{s['tp_v2'] - vor['summen']['tp_v2']:+d} |",
        f"| Records in `gemeinsam` | {vor['gruppen']['gemeinsam']['records']} | "
        f"{gemeinsam['records']} | "
        f"{gemeinsam['records'] - vor['gruppen']['gemeinsam']['records']:+d} |",
        f"| Records in `nur_v2` | {vor['gruppen']['nur_v2']['records']} | "
        f"{nur_v2['records']} | "
        f"{nur_v2['records'] - vor['gruppen']['nur_v2']['records']:+d} |",
        f"| Zusaetzliche FP gesamt | {vor['summen']['zusatz_fp_gesamt']} | "
        f"{s['zusatz_fp_gesamt']} | "
        f"{s['zusatz_fp_gesamt'] - vor['summen']['zusatz_fp_gesamt']:+d} |",
        "",
        "## 1. Wo die FP-Differenz entsteht",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| FP v2 (alle 699) | {s['fp_v2']} |",
        f"| FP Baseline (alle 699) | {s['fp_baseline']} |",
        f"| Differenz | **{s['fp_differenz']:+d}** |",
        f"| davon auf gemeinsam beantworteten Records | {gemeinsam['zusatz_fp']} |",
        f"| davon auf Records, die nur v2 beantwortet hat | {nur_v2['zusatz_fp']} |",
        "",
        "**Die Praemisse stimmt so nicht.** Die FP-Differenz von "
        f"{s['fp_differenz']:+d} Zellen entsteht nicht auf den gemeinsam beantworteten "
        "Records, sondern ueberwiegend auf den Records, die die Baseline gar nicht "
        "bearbeitet hat: dort hat die Baseline null FP, jede v2-Zelle ist automatisch "
        "zusaetzlich. Auf den gemeinsam beantworteten Records stehen "
        f"{gemeinsam['zusatz_fp']} v2-Zellen ohne Gegenstueck in der Baseline und "
        f"{gemeinsam['baseline_fp_ohne_gegenstueck']} Baseline-Zellen ohne Gegenstueck in v2; "
        f"netto also {gemeinsam['fp_v2'] - gemeinsam['fp_baseline']:+d} FP.",
        "",
        "| Gruppe | Records | TP v2 | TP Baseline | FP v2 | FP Baseline |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, label in (("gemeinsam", "beide antworten"), ("nur_v2", "nur v2 antwortet"), ("nur_baseline", "nur Baseline antwortet")):
        e = g[name]
        zeilen.append(
            f"| {label} | {e['records']} | {e['tp_v2']} | {e['tp_baseline']} | {e['fp_v2']} | {e['fp_baseline']} |"
        )
    zeilen += [
        "",
        f"Baseline-TP auf gemeinsam beantworteten Records, fuer die v2 am selben "
        f"Schluessel keinen TP hat: **{s['baseline_tp_ohne_v2_tp_gemeinsam']}**.",
        "",
        "## 2. Zusaetzliche FP auf gemeinsam beantworteten Records",
        "",
        f"Grundgesamtheit: {gemeinsam['records']} Records, {gemeinsam['zusatz_fp']} Zellen ohne "
        "Gegenstueck in der Baseline.",
        "",
        "### 2.1 Nach Feld",
        "",
        "| Feld | Zellen |",
        "|---|---:|",
    ]
    for feld, n in gemeinsam["je_feld"].items():
        zeilen.append(f"| `{feld}` | {n} |")
    zeilen += ["", "### 2.2 Nach Arm", "", "| Arm | Zellen |", "|---|---:|"]
    for arm, n in gemeinsam["je_arm"].items():
        zeilen.append(f"| {arm or 'ohne Arm'} | {n} |")
    zeilen += ["", "### 2.3 Nach Ursache", "", "| Ursache | Zellen | Anteil |", "|---|---:|---:|"]
    for ursache, n in gemeinsam["je_ursache"].items():
        anteil = n / gemeinsam["zusatz_fp"] if gemeinsam["zusatz_fp"] else 0
        zeilen.append(f"| `{ursache}` | {n} | {anteil:.1%} |")
    zeilen += ["", "### 2.4 Feld mal Ursache", "", "| Feld | Ursache | Zellen |", "|---|---|---:|"]
    for schluessel_text, n in gemeinsam["je_feld_ursache"].items():
        feld, ursache = schluessel_text.split("|", 1)
        zeilen.append(f"| `{feld}` | `{ursache}` | {n} |")
    zeilen += ["", "### 2.5 Feld mal Arm", "", "| Feld | Arm | Zellen |", "|---|---|---:|"]
    for schluessel_text, n in gemeinsam["je_feld_arm"].items():
        feld, arm = schluessel_text.split("|", 1)
        zeilen.append(f"| `{feld}` | {arm or 'ohne Arm'} | {n} |")

    zeilen += [
        "",
        "## 3. Zusaetzliche FP auf Records, die nur v2 beantwortet hat",
        "",
        f"{nur_v2['records']} Records, {nur_v2['zusatz_fp']} Zellen. Die Baseline hat an "
        "diesen Records nichts ausgegeben, jede FP ist deshalb zusaetzlich — hier zahlt "
        "v2 den Preis fuer die zusaetzliche Abdeckung.",
        "",
        "| Feld | Zellen |",
        "|---|---:|",
    ]
    for feld, n in nur_v2["je_feld"].items():
        zeilen.append(f"| `{feld}` | {n} |")
    zeilen += ["", "| Arm | Zellen |", "|---|---:|"]
    for arm, n in nur_v2["je_arm"].items():
        zeilen.append(f"| {arm or 'ohne Arm'} | {n} |")
    zeilen += ["", "| Ursache | Zellen | Anteil |", "|---|---:|---:|"]
    for ursache, n in nur_v2["je_ursache"].items():
        anteil = n / nur_v2["zusatz_fp"] if nur_v2["zusatz_fp"] else 0
        zeilen.append(f"| `{ursache}` | {n} | {anteil:.1%} |")

    zeilen += [
        "",
        "## 4. Wie die Ursachen bestimmt werden",
        "",
        "Jede Zelle bekommt genau eine Ursache, geprueft in fester Reihenfolge: "
        "`schluessel_ohne_gold` → `dublette` → `wert_anderer_schluessel` → "
        "`wert_anderer_record` → `skalierung` → `wert_im_dokument` → "
        "`wert_nicht_im_dokument`. Eine Zelle kann mehrere Merkmale tragen; gezaehlt "
        "wird das erste zutreffende. `wert_im_dokument` und `wert_nicht_im_dokument` "
        "beruhen auf einer Textsuche nach der Zahl im Markdown des Dokuments "
        "(mehrere Schreibweisen), nicht auf einer Satzanalyse. Das ist eine Heuristik, "
        "keine Einzelfallpruefung.",
        "",
        "## 5. Beispiele (maximal 30, nach Gruppe und Ursache sortiert)",
        "",
        "| Gruppe | Record | PMC | Feld | Arm | Wert | Ursache |",
        "|---|---|---|---|---|---:|---|",
    ]
    for eintrag in bericht["beispiele"]:
        zusatz = ""
        if eintrag["ursache"] == "wert_anderer_schluessel":
            zusatz = f" (von `{'.'.join(eintrag.get('von') or [])}`)"
        elif eintrag["ursache"] == "wert_anderer_record":
            zusatz = f" (von {eintrag.get('von')})"
        elif eintrag["ursache"] == "skalierung":
            zusatz = f" (Faktor {eintrag.get('faktor')})"
        zeilen.append(
            f"| {eintrag['gruppe']} | {eintrag['record_id']} | {eintrag['pmc']} | `{eintrag['feld']}` | "
            f"{eintrag['arm']} | {eintrag['wert']:g} | `{eintrag['ursache']}`{zusatz} |"
        )
    zeilen.append("")
    return "\n".join(zeilen)


if __name__ == "__main__":
    main()
