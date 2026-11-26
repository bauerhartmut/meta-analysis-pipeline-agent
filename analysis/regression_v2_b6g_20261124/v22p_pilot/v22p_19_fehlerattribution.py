"""V2-Fehlerattribution auf Dev379 (Experiment 6, read-only).

Frage: Welche der 261 V2-False-Positives entstehen durch systematische,
korrigierbare Fehler von V2 - und welche sind Folgen der Gold-Annotation oder
des Matchings?

Anders als Experiment 5 wird hier KEINE Zeitpunkt- oder Arm-Semantik
abgeleitet. Die Attribution nutzt ausschliesslich exakte Wertvergleiche:

* Steht der vorhergesagte Wert im Dokument (Tabellenzelle oder Markdown)?
* Steht der Goldwert derselben Adresse im Dokument?
* Steht der vorhergesagte Wert an einer anderen Goldadresse desselben
  Records (Zuordnung/Matching)?
* Unterscheiden sich Vorhersage und Gold nur um einen Skalenfaktor
  (Einheiten-/Statistikfehler)?

Der Dokumentindex ist ein Nachweis der Zahl, kein Korrektheitsbeweis: eine
Zahl kann im Dokument stehen und dennoch den falschen Zeitpunkt oder Arm
meinen. Deshalb bleiben die Klassen als Kandidaten formuliert.

Klassen (genau eine primaere je FP):

    zuordnungsfehler         Wert ist ein Goldwert desselben Records, steht
                             aber an einer anderen Adresse (Arm/Outcome) -
                             Modellfehler, durch Adressierung korrigierbar
    interpretationsfehler    Wert und Goldwert stehen beide im Dokument, beide
                             in derselben Tabelle oder nur um einen
                             Skalenfaktor verschieden (falsche Auswahl:
                             Zeitpunkt/Statistik/Einheit)
    extraktionsfehler        Vorhersagewert steht nicht im Dokument, der
                             Goldwert schon (falsche Zahl gelesen/erzeugt)
    gold_matching_artefakt   Vorhersagewert ist im Dokument belegt, der
                             Goldwert nicht - oder der Gold-Key fehlt ganz.
                             Die Antwort ist quellenvertretbar, die Bewertung
                             goldabhaengig; nicht durch V2 korrigierbar
    nicht_entscheidbar       Beide Werte stehen irgendwo im Dokument, aber in
                             verschiedenen Tabellen/Text - ohne Adressbezug
                             ist Extraktion nicht von Auswahl zu trennen
    nicht_korrigierbar       Weder Vorhersage- noch Goldwert im Dokument
                             (Abbildung/Scan/fehlende Quelle), oder Wert
                             unlesbar - keine Entscheidung moeglich
    mehrdeutig               Trivialwert (0/1/10/100 ...), der an vielen
                             Goldadressen vorkommt; Kollision nicht
                             unterscheidbar

Prioritaet: nicht_korrigierbar/unlesbar > mehrdeutig (Trivialwert) >
zuordnungsfehler > interpretationsfehler (gleiche Tabelle/Skala) >
gold_matching_artefakt > nicht_entscheidbar > extraktionsfehler.

Zusaetzlich wird dieselbe Signalmenge auf die 1086 TP angewandt. Das ist die
eigentliche Kontrolle: Wenn Goldwerte bei TP genauso oft im Dokument fehlen
wie bei FP, dann ist "Goldwert unbelegt" kein FP-spezifisches Artefakt,
sondern eine Eigenschaft der Quellen- und Goldabdeckung.

Keine Modellaufrufe, keine Annotationen, keine Aenderung an Gold, Scorer,
Schema, Predictions oder Regeln. Keine neuen Synonyme, kein Mapping.

Ausgabe: v22p_19_fehlerattribution.json
"""
from __future__ import annotations

import bisect
import hashlib
import json
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
EVIDENZ = OUT / "v22p_18_fp_evidenz.json"
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO / "public_benchmark/extended_benchmark"))
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(OUT))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from metriken_20261121 import TOLERANZ, arm_von, schluessel, zahl  # noqa: E402
from v22p_15_gold_validierung import zahlen_im_text  # noqa: E402
from v22p_18_fp_evidenz import _fp_tp_mengen  # noqa: E402

ERWARTET = (1086, 261, 385)
KLASSEN = ("zuordnungsfehler", "interpretationsfehler", "extraktionsfehler",
           "gold_matching_artefakt", "nicht_entscheidbar",
           "nicht_korrigierbar", "mehrdeutig")
TRIVIAL = {0.0, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0}
SKALEN = (100.0, 0.01, 1000.0, 0.001, 10.0, 0.1)


def _nahe(sortiert: list[float], wert: float) -> bool:
    i = bisect.bisect_left(sortiert, wert)
    for j in (i - 1, i):
        if 0 <= j < len(sortiert) and abs(sortiert[j] - wert) <= TOLERANZ:
            return True
    return False


def _basis(feld: str) -> str:
    """Feld ohne Arm-Praefix (intervention_mean -> mean)."""
    for p in ("intervention_", "comparator_"):
        if feld.startswith(p):
            return feld[len(p):]
    return feld


def _skala(vor: float, soll: float) -> float | None:
    """Skalenverhaeltnis (Einheit/Statistik) innerhalb 2 Prozent."""
    if not vor or not soll:
        return None
    r = vor / soll
    for s in SKALEN:
        if abs(r - s) / s <= 0.02:
            return s
    return None


def _dokument_index(record: dict, cache: dict) -> tuple[list[float], list[float], list[list[float]], bool]:
    """(alle Tabellenzahlen, Textzahlen, Zahlen je Tabelle, hat_tabelle).

    Die Zahlen je Tabelle erlauben die Frage, ob Vorhersage- und Goldwert in
    derselben Tabelle stehen. Das ist ein staerkeres Signal als "irgendwo im
    Dokument", weil ein Dokument hunderte Zahlen enthaelt (Alter, p-Werte, n).
    """
    dok_id = (record.get("document") or {}).get("id", "")
    if dok_id in cache:
        return cache[dok_id]
    pfad = XML / f"{dok_id}.xml"
    dok = lade_dokument(pfad) if (dok_id and pfad.exists()) else None
    tab: list[float] = []
    je_tabelle: list[list[float]] = []
    hat_tabelle = bool(dok and dok.tabellen)
    if dok:
        for tabelle in dok.tabellen:
            zahlen_t: list[float] = []
            for z in range(tabelle.zeilen_anzahl):
                for s in range(tabelle.spalten_anzahl):
                    zelle = tabelle.zelle(z, s)
                    if zelle is None or not str(zelle.text or "").strip():
                        continue
                    zahlen_t += [n for n, _ in zahlen_im_text(str(zelle.text))]
            tab += zahlen_t
            je_tabelle.append(sorted(zahlen_t))
    txt: list[float] = []
    md_pfad = REPO / ((record.get("document") or {}).get("path") or "")
    if md_pfad.exists():
        try:
            text = md_pfad.read_text(encoding="utf-8", errors="replace")
            txt = [n for n, _ in zahlen_im_text(text)]
        except OSError:
            txt = []
    cache[dok_id] = (sorted(tab), sorted(txt), je_tabelle, hat_tabelle)
    return cache[dok_id]


def attributiere(vor: float | None, soll: float | None, key: tuple[str, ...],
                  gold: list[tuple[tuple[str, ...], float]],
                  tab: list[float], txt: list[float],
                  hat_tabelle: bool, fp_typ: str,
                  je_tabelle: list[list[float]] | None = None) -> dict:
    """Entscheidungsbaum der Wertattribution.

    key ist die vorhergesagte Adresse, gold die Liste aller numerischen
    Goldzellen des Records als (Schluessel, Wert).
    """
    if vor is None:
        return {"klasse": "nicht_korrigierbar", "grund": "vorhersagewert_unlesbar",
                "vor_im_dokument": False, "soll_im_dokument": False,
                "vor_in_tabelle": False, "soll_in_tabelle": False,
                "anderer_key": "", "skala": None, "trivial": False}
    vor_tab, vor_txt = _nahe(tab, vor), _nahe(txt, vor)
    vor_dok = vor_tab or vor_txt
    soll_tab = _nahe(tab, soll) if soll is not None else False
    soll_txt = _nahe(txt, soll) if soll is not None else False
    soll_dok = soll_tab or soll_txt
    andere = [(k, v) for (k, v) in gold if k != key and abs(v - vor) <= TOLERANZ]
    gemeinsam = {"klasse": "", "grund": "", "vor_im_dokument": vor_dok,
                 "soll_im_dokument": soll_dok, "vor_in_tabelle": vor_tab,
                 "soll_in_tabelle": soll_tab, "trivial": vor in TRIVIAL,
                 "anderer_key": "", "skala": None, "fremdschluessel": fp_typ == "fp_fremdschluessel"}
    if vor in TRIVIAL and andere:
        return {**gemeinsam, "klasse": "mehrdeutig",
                "grund": "trivialwert_an_mehreren_adressen",
                "anderer_key": str(andere[0][0])}
    if andere:
        arm_tausch = [k for k, _ in andere
                      if _basis(k[0]) == _basis(key[0]) and k[1] != key[1]]
        return {**gemeinsam, "klasse": "zuordnungsfehler",
                "grund": ("armvertauschung" if arm_tausch
                          else "wert_steht_an_anderer_goldadresse"),
                "anderer_key": str(andere[0][0]),
                "armvertauschung": bool(arm_tausch)}
    if soll is None:
        if vor_dok:
            return {**gemeinsam, "klasse": "gold_matching_artefakt",
                    "grund": "gold_key_fehlt_wert_belegt",
                    "signal_stark": vor_tab}
        return {**gemeinsam, "klasse": "extraktionsfehler",
                "grund": "wert_nicht_im_dokument"}
    skala = _skala(vor, soll)
    if skala is not None and vor_dok and not soll_dok:
        return {**gemeinsam, "klasse": "interpretationsfehler",
                "grund": f"skalenfaktor_{skala:g}", "skala": skala}
    if vor_dok and not soll_dok:
        return {**gemeinsam, "klasse": "gold_matching_artefakt",
                "grund": "vorhersage_belegt_gold_unbelegt"}
    if vor_dok and soll_dok:
        rel = abs(vor - soll) / abs(soll) if soll else None
        gemeinsam_tabelle = any(_nahe(t, vor) and _nahe(t, soll)
                                for t in (je_tabelle or []))
        if rel is not None and rel < 0.01:
            return {**gemeinsam, "klasse": "interpretationsfehler",
                    "grund": "rundungsnah", "rel_abweichung": round(rel, 6)}
        if gemeinsam_tabelle:
            return {**gemeinsam, "klasse": "interpretationsfehler",
                    "grund": "beide_in_derselben_tabelle",
                    "rel_abweichung": round(rel, 6) if rel is not None else None}
        return {**gemeinsam, "klasse": "nicht_entscheidbar",
                "grund": "beide_belegt_ohne_adressbezug"}
    if soll_dok:
        return {**gemeinsam, "klasse": "extraktionsfehler",
                "grund": "vorhersage_unbelegt_gold_belegt"}
    return {**gemeinsam, "klasse": "nicht_korrigierbar",
            "grund": "keine_tabelle" if not hat_tabelle else "keine_quelle_beide"}


def selbsttest() -> int:
    n = 0
    g = [(("intervention_mean", "intervention"), 9.0),
         (("comparator_mean", "comparator"), 6.0)]
    # Wert steht an der Gegen-Arm-Adresse -> zuordnungsfehler
    k = attributiere(6.0, 9.0, ("intervention_mean", "intervention"), g,
                     [1.0], [1.0], True, "fp_wert")
    assert k["klasse"] == "zuordnungsfehler" and k["armvertauschung"], k
    n += 1
    # Trivialwert an mehreren Adressen -> mehrdeutig
    gt = [(("intervention_mean", "intervention"), 9.0),
          (("comparator_mean", "comparator"), 1.0)]
    k = attributiere(1.0, 9.0, ("intervention_mean", "intervention"), gt,
                     [1.0], [1.0], True, "fp_wert")
    assert k["klasse"] == "mehrdeutig", k
    n += 1
    # Beide Werte in derselben Tabelle -> interpretationsfehler
    k = attributiere(4.0, 3.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 3.0)],
                     [3.0, 4.0], [], True, "fp_wert", [[3.0, 4.0]])
    assert k["klasse"] == "interpretationsfehler", k
    n += 1
    # Beide im Dokument, aber ohne gemeinsame Tabelle -> nicht_entscheidbar
    k = attributiere(4.0, 3.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 3.0)],
                     [3.0, 4.0], [], True, "fp_wert", [[3.0], [4.0]])
    assert k["klasse"] == "nicht_entscheidbar", k
    n += 1
    # Skalenfaktor 100, Gold nicht im Dokument -> interpretationsfehler
    k = attributiere(0.42, 42.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 42.0)],
                     [], [0.42], True, "fp_wert")
    assert k["klasse"] == "interpretationsfehler" and k["skala"] == 0.01, k
    n += 1
    # Vorhersage belegt, Gold nicht -> gold_matching_artefakt
    k = attributiere(4.0, 3.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 3.0)],
                     [4.0], [], True, "fp_wert")
    assert k["klasse"] == "gold_matching_artefakt", k
    n += 1
    # Nur Gold belegt -> extraktionsfehler
    k = attributiere(4.0, 3.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 3.0)],
                     [3.0], [], True, "fp_wert")
    assert k["klasse"] == "extraktionsfehler", k
    n += 1
    # Weder noch -> nicht_korrigierbar
    k = attributiere(4.0, 3.0, ("intervention_mean", "intervention"),
                     [(("intervention_mean", "intervention"), 3.0)],
                     [], [], True, "fp_wert")
    assert k["klasse"] == "nicht_korrigierbar", k
    n += 1
    # Fremdschluessel ohne Goldwert, Wert belegt -> gold_matching_artefakt
    k = attributiere(4.0, None, ("intervention_mean", "intervention"),
                     [], [4.0], [], True, "fp_fremdschluessel")
    assert k["klasse"] == "gold_matching_artefakt", k
    n += 1
    return n


def _positionen(record: dict, vor: float, soll: float | None) -> tuple[list, list]:
    """Erste Fundstellen von Vorhersage- und Goldwert als (Tabelle, Zeile, Spalte).

    Nur fuer die Nachanalyse der same-table-Faelle; kein Cache, weil selten.
    """
    dok_id = (record.get("document") or {}).get("id", "")
    pfad = XML / f"{dok_id}.xml"
    dok = lade_dokument(pfad) if (dok_id and pfad.exists()) else None
    treffer_v, treffer_g = [], []
    if not dok:
        return treffer_v, treffer_g
    for tabelle in dok.tabellen:
        for z in range(tabelle.zeilen_anzahl):
            for s in range(tabelle.spalten_anzahl):
                zelle = tabelle.zelle(z, s)
                if zelle is None or not str(zelle.text or "").strip():
                    continue
                zahlen = [n for n, _ in zahlen_im_text(str(zelle.text))]
                if any(abs(n - vor) <= TOLERANZ for n in zahlen):
                    treffer_v.append((tabelle.tabelle_id, z, s))
                if soll is not None and any(abs(n - soll) <= TOLERANZ
                                            for n in zahlen):
                    treffer_g.append((tabelle.tabelle_id, z, s))
    return treffer_v, treffer_g


def _evidenz_klassen() -> dict[tuple, deque]:
    """Exp.-5-Klassen je FP-Zelle in Originalreihenfolge (Cross-Tab)."""
    if not EVIDENZ.exists():
        return {}
    daten = json.loads(EVIDENZ.read_text(encoding="utf-8"))
    index: dict[tuple, deque] = defaultdict(deque)
    for z in daten.get("fp", []):
        key = (z["record_id"], z["feld"], z["arm"],
               str(z["vorhersagwert"]), z["fp_typ"])
        index[key].append(z["klasse"])
    return index


def main() -> int:
    geprueft = selbsttest()
    alle = {}
    for zeile in REC699.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            r = json.loads(zeile)
            alle[r["record_id"]] = r
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    dev_ids = [str(x.get("record_id")) for x in runs]
    records = [alle[k] for k in dev_ids if k in alle]
    preds = {}
    for zeile in V2.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            r = json.loads(zeile)
            preds[r["record_id"]] = r

    from metriken_20261121 import bewerte  # noqa: E402
    bilanz = bewerte(records, preds, modus="feld_arm",
                     umfang="end_to_end", toleranz=TOLERANZ)
    fp_paare, tp_paare = _fp_tp_mengen(records, preds)
    assert (bilanz["tp"], bilanz["fp"], bilanz["fn"]) == ERWARTET, bilanz
    assert len(fp_paare) == bilanz["fp"], (len(fp_paare), bilanz["fp"])
    assert len(tp_paare) == bilanz["tp"], (len(tp_paare), bilanz["tp"])

    evidenz = _evidenz_klassen()
    cache: dict = {}
    fp_zeilen, tp_zeilen = [], []

    def gold_von(record: dict) -> list[tuple[tuple[str, ...], float]]:
        return [(schluessel(g, "feld_arm"), zahl(g["value"]))
                for g in ((record.get("gold") or {}).get("cells")) or []
                if zahl(g.get("value")) is not None]

    for (r, c, goldwert, typ) in fp_paare:
        tab, txt, je_tabelle, hat_tabelle = _dokument_index(r, cache)
        key = schluessel(c, "feld_arm")
        d = attributiere(zahl(c.get("value")), goldwert, key, gold_von(r),
                         tab, txt, hat_tabelle, typ, je_tabelle)
        ek = (r["record_id"], str(c.get("field", "")), arm_von(c),
              str(c.get("value")), typ)
        if evidenz.get(ek):
            d["evidenz_exp5"] = evidenz[ek].popleft()
        fp_zeilen.append({
            "record_id": r["record_id"], "feld": str(c.get("field", "")),
            "arm": arm_von(c), "vorhersagwert": c.get("value"),
            "goldwert": goldwert, "fp_typ": typ,
            "dokument": (r.get("document") or {}).get("id", ""),
            **d,
        })

    for (r, c, gz) in tp_paare:
        tab, txt, je_tabelle, hat_tabelle = _dokument_index(r, cache)
        key = schluessel(c, "feld_arm")
        soll = zahl(gz.get("value"))
        vor = zahl(c.get("value"))
        d = attributiere(vor, soll, key, gold_von(r), tab, txt,
                         hat_tabelle, "tp", je_tabelle)
        tp_zeilen.append({
            "record_id": r["record_id"], "feld": str(c.get("field", "")),
            "arm": arm_von(c), "wert": vor,
            "vor_im_dokument": d["vor_im_dokument"],
            "vor_in_tabelle": d["vor_in_tabelle"],
            "anderer_key": d["anderer_key"], "trivial": d["trivial"],
        })

    def verteilung(zeilen: list[dict]) -> dict:
        return {k: v for k, v in sorted(
            Counter(z["klasse"] for z in zeilen).items())}

    def nach(zeilen: list[dict], merkmal: str) -> dict:
        raus = {}
        for wert in sorted({str(z[merkmal]) for z in zeilen}):
            raus[wert] = {k: v for k, v in sorted(Counter(
                z["klasse"] for z in zeilen if str(z[merkmal]) == wert).items())}
        return raus

    # Adressierung: Armvertauschungen und vollstaendige Tauschpaare
    arm_tausch = [z for z in fp_zeilen if z.get("armvertauschung")]
    nach_record: dict[str, list[dict]] = defaultdict(list)
    for z in arm_tausch:
        nach_record[z["record_id"]].append(z)
    tausch_paare = []
    for rid, zeilen in nach_record.items():
        for i in range(len(zeilen)):
            for j in range(i + 1, len(zeilen)):
                a, b = zeilen[i], zeilen[j]
                if (_basis(a["feld"]) == _basis(b["feld"])
                        and a["arm"] != b["arm"]
                        and a["goldwert"] is not None
                        and b["goldwert"] is not None
                        and abs(a["vorhersagwert"] - b["goldwert"]) <= TOLERANZ
                        and abs(b["vorhersagwert"] - a["goldwert"]) <= TOLERANZ):
                    tausch_paare.append({"record_id": rid, "feld": a["feld"],
                                         "a": a["arm"], "b": b["arm"]})
    # Nachanalyse der same-table-Attribution: gleiche Spalte (Zeitpunkt) oder
    # andere Spalte (Arm/Statistik)? Nur die so klassifizierten Zeilen.
    detail = Counter()
    for z in fp_zeilen:
        if z["klasse"] != "interpretationsfehler" or z["grund"] != "beide_in_derselben_tabelle":
            continue
        r = alle[z["record_id"]]
        vor, soll = zahl(z["vorhersagwert"]), zahl(z["goldwert"])
        if vor is None or soll is None:
            detail["unklar"] += 1
            continue
        hv, hg = _positionen(r, vor, soll)
        tabellen = {t for t, _, _ in hv} & {t for t, _, _ in hg}
        spalte_gleich = any(sv == sg and zv != zg
                            for t in tabellen
                            for tv, zv, sv in hv if tv == t
                            for tg, zg, sg in hg if tg == t)
        spalte_anders = any(sv != sg
                            for t in tabellen
                            for tv, _, sv in hv if tv == t
                            for tg, _, sg in hg if tg == t)
        if spalte_gleich:
            z["grund"] = "gleiche_spalte_andere_zeile"
            detail["gleiche_spalte_andere_zeile"] += 1
        elif spalte_anders:
            z["grund"] = "andere_spalte_arm_oder_statistik"
            detail["andere_spalte_arm_oder_statistik"] += 1
        else:
            z["grund"] = "gleiche_zelle_mehrfachtreffer"
            detail["gleiche_zelle_mehrfachtreffer"] += 1

    tp_trivial = sum(1 for z in tp_zeilen if z["trivial"])
    tp_soll_dok = sum(1 for z in tp_zeilen if z["vor_im_dokument"])
    tp_tab = sum(1 for z in tp_zeilen if z["vor_in_tabelle"])
    tp_koll = sum(1 for z in tp_zeilen if z["anderer_key"])
    fp_soll_dok = sum(1 for z in fp_zeilen if z["soll_im_dokument"])
    fp_soll_tab = sum(1 for z in fp_zeilen if z["soll_in_tabelle"])
    fp_vor_dok = sum(1 for z in fp_zeilen if z["vor_im_dokument"])
    fp_vor_tab = sum(1 for z in fp_zeilen if z["vor_in_tabelle"])

    def quote(a: int, b: int) -> float:
        return round(a / b, 4) if b else 0.0

    korrigierbar = {
        "zuordnungsfehler": "ja, durch Adressierung (Arm/Outcome) - Wert stammt aus Gold",
        "interpretationsfehler": "prinzipiell, aber ohne unabhaengiges Target nicht automatisch entscheidbar",
        "extraktionsfehler": "nur durch bessere Extraktion; Wert fehlt im Dokument",
        "gold_matching_artefakt": "nein - Bewertungs-/Goldfrage, nicht V2-Fehler",
        "nicht_entscheidbar": "nein - beide Werte im Dokument, kein Adressbezug; nur mit Target/Annotation aufloesbar",
        "nicht_korrigierbar": "nein - Quelle fehlt oder ist nicht maschinenlesbar",
        "mehrdeutig": "nein - Trivialwert, Kollision nicht aufloesbar",
    }
    beispiele = {}
    for klasse in KLASSEN:
        kandidaten = [z for z in fp_zeilen if z["klasse"] == klasse
                      and not z["trivial"]]
        beispiele[klasse] = [
            {k: z[k] for k in ("record_id", "feld", "arm", "vorhersagwert",
                               "goldwert", "grund", "anderer_key", "skala",
                               "evidenz_exp5") if k in z}
            for z in (kandidaten or [z for z in fp_zeilen
                                     if z["klasse"] == klasse])[:3]
        ]

    ergebnis = {
        "zweck": "V2-Fehlerattribution auf Dev379 (Experiment 6)",
        "hinweis": ("Attribution nutzt nur exakte Wertvergleiche gegen Gold und "
                    "Dokument; keine Zeitpunkt-, Arm- oder Synonymregel. Ein "
                    "Dokumentfund belegt die Zahl, nicht ihre semantische "
                    "Richtigkeit. Klassen sind Kandidaten, keine Urteile; "
                    "mehrdeutige Faelle bleiben mehrdeutig."),
        "selbsttest_faelle": geprueft,
        "dev379_records": len(records),
        "v2_bilanz": {"tp": bilanz["tp"], "fp": bilanz["fp"], "fn": bilanz["fn"]},
        "bilanz_konsistent": True,
        "fp_nach_typ": dict(sorted(Counter(z["fp_typ"] for z in fp_zeilen).items())),
        "verteilung_fp": verteilung(fp_zeilen),
        "verteilung_nach_fp_typ": nach(fp_zeilen, "fp_typ"),
        "verteilung_nach_feld": nach(fp_zeilen, "feld"),
        "kreuz_evidenz_attribution": sorted(
            f"{e} -> {a}: {n}" for (e, a), n in Counter(
                (z["evidenz_exp5"], z["klasse"]) for z in fp_zeilen
                if z.get("evidenz_exp5")).items()),
        "korrigierbarkeit": korrigierbar,
        "interpretations_detail": dict(sorted(detail.items())),
        "adressierung": {
            "armvertauschung_zellen": len(arm_tausch),
            "vollstaendige_tauschpaare": len(tausch_paare),
            "tauschpaare": tausch_paare[:20],
        },
        "signale_fp": {
            "vorhersage_im_dokument": fp_vor_dok,
            "vorhersage_in_tabelle": fp_vor_tab,
            "goldwert_im_dokument": fp_soll_dok,
            "goldwert_in_tabelle": fp_soll_tab,
            "quote_goldwert_im_dokument": quote(fp_soll_dok, len(fp_zeilen)),
        },
        "signale_tp_kontrolle": {
            "tp_gesamt": len(tp_zeilen),
            "wert_im_dokument": tp_soll_dok,
            "wert_in_tabelle": tp_tab,
            "wert_an_anderer_goldadresse": tp_koll,
            "trivialwert": tp_trivial,
            "quote_im_dokument": quote(tp_soll_dok, len(tp_zeilen)),
            "quote_in_tabelle": quote(tp_tab, len(tp_zeilen)),
            "quote_kollision": quote(tp_koll, len(tp_zeilen)),
        },
        "konzentration": {
            "records_mit_fp": len({z["record_id"] for z in fp_zeilen}),
            "top_records": Counter(z["record_id"] for z in fp_zeilen).most_common(10),
        },
        "beispiele": beispiele,
        "fp": fp_zeilen,
        "tp_kontrolle": tp_zeilen,
    }
    pfad = OUT / "v22p_19_fehlerattribution.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("fp", "tp_kontrolle", "beispiele")},
                     ensure_ascii=False, indent=1))
    print("beispiele:", json.dumps(beispiele, ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
