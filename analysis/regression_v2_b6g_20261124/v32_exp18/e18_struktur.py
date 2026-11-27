"""Experiment 18: Structural Candidate Recovery (offline, goldfrei).

Ziel: Den Kandidatenrecall auf den 169 eingefrorenen FN aus Experiment 17
erhoehen, ohne Goldwissen in der Generierung und ohne Modellaufruf.

Vier getrennte Teilversuche, jeder mit eigener Messung und eigenem Hash:

  A  Armfrei: typisierte Zahlen relevanter XML-Tabellenzeilen, Arm nur als
     Attribut (ziel/anderer/unklar), keine fruehe Arm-Ausschlussregel.
     Typ kommt aus Spaltenkopf ODER Zeilenbeschriftung; Change-Spalten
     werden angeboten und markiert.
  B  SD/SE/CI: nur Standardabweichungsfelder; Typ aus Kopf ODER Zeile,
     +/- und Klammernotation getrennt; Klammer allein ist kein SD-Beleg.
  C  Koepfe: hierarchische XML-Pfade (colspan/rowspan) gegen die
     Markdown-Pfade; Qualitaet je Spalte.
  D  Zeilenachse: Arm aus der Zeilenbeschriftung; zusaetzliche
     Armaufloesung gegenueber der Spaltenachse.

Drei Obergrenzen getrennt:
  1  Information Recall: Goldwert irgendwo im Tabellenmaterial (E17: 103/169).
  2  Candidate Recall: Goldwert im Angebot des Generators.
  3  Decision Accuracy: Goldwert mit richtiger Arm-/Typzuordnung im Angebot.

Gold wird ausschliesslich nach der Generierung zur Messung gelesen.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e18_struktur.py
    PYTHONIOENCODING=utf-8 python .../e18_struktur.py --teil B
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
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
V29 = BASIS / "v29_fn_recovery"
V31 = BASIS / "v31_exp17"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25, V29, V31):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import v29_recovery as v29  # noqa: E402

BEWERTUNG = V31 / "kandidaten_e17_bewertung.jsonl"
ZAHL = re.compile(r"[-−]?\d+(?:[.,]\d+)?")


# ------------------------------------------------------------------ Helfer
def zahlen(text: str) -> List[float]:
    aus = []
    for roh in ZAHL.findall(text or ""):
        try:
            aus.append(float(roh.replace("−", "-").replace(",", ".")))
        except ValueError:
            continue
    return aus


def feld_typ(field: str) -> str:
    if field.endswith("_mean"):
        return "mean"
    if field.endswith("_standard_deviation"):
        return "sd"
    if field.endswith("_group_size"):
        return "n"
    return "events"


def typen_aus(text: str) -> set:
    return {name for name, muster in v25.GROESSE_MUSTER.items() if muster.search(text or "")}


def werte_fuer(text: str, typ: str) -> List[float]:
    z = zahlen(text)
    if not z:
        return []
    if typ == "mean":
        return z[:1]
    if typ in ("sd", "se", "ci", "percent"):
        return z[1:2] if len(z) > 1 else []
    return [float(x) for x in z if float(x).is_integer()]


def zeilen_label(tabelle: v25.XmlTabelle, zeile: int, spalte: int) -> str:
    if zeile >= len(tabelle.koerper):
        return ""
    teile = []
    for text in tabelle.koerper[zeile][:spalte]:
        if text and not re.fullmatch(r"[-−]?\d+(?:[.,]\d+)?", text.strip()):
            if text not in teile:
                teile.append(text)
    return " / ".join(teile)[:200]


def ganz_zeile(tabelle: v25.XmlTabelle, zeile: int) -> str:
    return " / ".join(z for z in tabelle.koerper[zeile]
                      if z and not re.fullmatch(r"[-−]?\d+(?:[.,]\d+)?", z.strip()))[:200]


def sha_liste(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def datierung(pfad: str, reihe: str, mehrere: bool,
              letzter: Optional[int]) -> Tuple[bool, Optional[int]]:
    zeit = v29.zeitpunkt_tage(pfad)
    if zeit is None:
        zeit = v29.zeitpunkt_tage(reihe)
    return ((not mehrere) or (zeit is not None and zeit == letzter)), zeit


# --------------------------------------------------------------- Generator
def kandidaten(record: Dict[str, Any], field: str, tabellen: List[v25.XmlTabelle],
               lexikon: q.ArmLexikon, *, armfrei: bool) -> List[Dict[str, Any]]:
    typ = feld_typ(field)
    arm = field.split("_")[0]
    anderer = "comparator" if arm == "intervention" else "intervention"
    terms = q.outcome_terms(record)
    aus: List[Dict[str, Any]] = []

    for tabelle in tabellen:
        if not tabelle.kopf or not tabelle.koerper:
            continue
        breite = max(len(z) for z in tabelle.koerper)
        pfade = [tabelle.kopfpfad(s) for s in range(breite)]
        bekannt = [z for z in
                   ([v29.zeitpunkt_tage(p) for p in pfade]
                    + [v29.zeitpunkt_tage(z[0]) for z in tabelle.koerper if z])
                   if z is not None]
        letzter = max(bekannt) if bekannt else None
        mehrere = len(set(bekannt)) > 1

        for zi, zeile in enumerate(tabelle.koerper):
            reihe = zeilen_label(tabelle, zi, breite)
            for si in range(min(breite, len(zeile))):
                pfad = pfade[si] if si < len(pfade) else ""
                zelltext = zeile[si]
                if not zahlen(zelltext):
                    continue
                typen_kopf = typen_aus(pfad)
                typen_zeile = typen_aus(reihe)
                typen = typen_kopf | typen_zeile
                # Typ nicht erkannt: nichts anbieten. Nur eine Change-Spalte
                # ohne Messgroesse wird angeboten, weil genau dort die
                # Niveau/Change-Verwechslung entsteht.
                if typ not in typen and not (typen and typen <= {"change"}):
                    continue
                ueber = q.zeilen_ueberlappung(
                    record, terms, " / ".join((pfad, tabelle.caption, reihe, tabelle.label)))
                if ueber == 0:
                    continue
                arme_kopf = lexikon.arms_of(pfad)
                arme_zeile = lexikon.arms_of(reihe) | lexikon.arms_of(ganz_zeile(tabelle, zi))
                if arm in arme_kopf:
                    rolle, quelle = "ziel", "kopf"
                elif arm in arme_zeile:
                    rolle, quelle = "ziel", "zeile"
                elif anderer in arme_kopf:
                    rolle, quelle = "anderer", "kopf"
                elif anderer in arme_zeile:
                    rolle, quelle = "anderer", "zeile"
                else:
                    rolle, quelle = "unklar", "keine"
                if not armfrei and rolle != "ziel":
                    continue
                zeit_ok, zeit = datierung(pfad, reihe, mehrere, letzter)
                if typ in typen_kopf:
                    typ_quelle = "kopf"
                elif typ in typen_zeile:
                    typ_quelle = "zeile"
                else:
                    typ_quelle = "change"
                for wert in werte_fuer(zelltext, typ):
                    aus.append({
                        "tabelle": f"{tabelle.label} {tabelle.caption}".strip()[:120],
                        "zeile": zi, "spalte": si,
                        "kopf": pfad[:140], "reihe": reihe[:140],
                        "zelltext": zelltext[:80],
                        "wert": round(float(wert), 6),
                        "typ": typ, "typ_quelle": typ_quelle,
                        "arm": rolle, "arm_quelle": quelle,
                        "change": "change" in typen,
                        "ueberlappung": ueber,
                        "zeitpunkt": zeit, "zeit_ok": zeit_ok,
                        "mehrere_zeitpunkte": mehrere,
                    })
    return aus


def sd_kandidaten(record: Dict[str, Any], field: str, tabellen: List[v25.XmlTabelle],
                  lexikon: q.ArmLexikon) -> List[Dict[str, Any]]:
    """SD nur mit strukturellem Beleg; Klammer allein zaehlt nicht."""
    aus: List[Dict[str, Any]] = []
    arm = field.split("_")[0]
    anderer = "comparator" if arm == "intervention" else "intervention"
    terms = q.outcome_terms(record)
    for tab in tabellen:
        if not tab.kopf or not tab.koerper:
            continue
        breite = max(len(z) for z in tab.koerper)
        pfade = [tab.kopfpfad(s) for s in range(breite)]
        bekannt = [z for z in
                   ([v29.zeitpunkt_tage(p) for p in pfade]
                    + [v29.zeitpunkt_tage(z[0]) for z in tab.koerper if z])
                   if z is not None]
        letzter = max(bekannt) if bekannt else None
        mehrere = len(set(bekannt)) > 1
        for zi, zeile in enumerate(tab.koerper):
            reihe = zeilen_label(tab, zi, breite)
            for si in range(min(breite, len(zeile))):
                pfad = pfade[si] if si < len(pfade) else ""
                text = zeile[si]
                z = zahlen(text)
                if len(z) < 2:
                    continue
                ueber = q.zeilen_ueberlappung(
                    record, terms, " / ".join((pfad, tab.caption, reihe, tab.label)))
                if ueber == 0:
                    continue
                kontext = f"{pfad} {reihe} {tab.caption}"
                if re.search(r"\b(se|s\.e\.|standard error|95\s*%?\s*ci|confidence interval)\b",
                             kontext, re.I):
                    continue
                if re.search(r"\bs\.?d\.?\b|standard deviation", kontext, re.I):
                    beleg = "kopf_oder_zeile"
                elif "±" in text:
                    beleg = "plusminus"
                else:
                    # Klammer ohne SD-Merkmal ist kein Beleg.
                    continue
                arme = lexikon.arms_of(pfad) | lexikon.arms_of(reihe)
                if arm in arme:
                    rolle, quelle = "ziel", "kopf" if arm in lexikon.arms_of(pfad) else "zeile"
                elif anderer in arme:
                    rolle, quelle = "anderer", "kopf"
                else:
                    rolle, quelle = "unklar", "keine"
                aus.append({
                    "tabelle": f"{tab.label} {tab.caption}".strip()[:120],
                    "zeile": zi, "spalte": si,
                    "kopf": pfad[:140], "reihe": reihe[:140], "zelltext": text[:80],
                    "wert": round(float(z[1]), 6), "typ": "sd",
                    "typ_quelle": beleg, "arm": rolle, "arm_quelle": quelle,
                    "ueberlappung": ueber,
                    "zeit_ok": datierung(pfad, reihe, mehrere, letzter)[0],
                })
    return aus


# ------------------------------------------------------------------ Messung
def messe(zeilen: List[Dict[str, Any]],
          kandidaten_map: Dict[Tuple[str, str], List[Dict[str, Any]]]) -> Dict[str, Any]:
    zaehler: Counter = Counter()
    je_feld: Dict[str, Counter] = defaultdict(Counter)
    je_dok: Dict[str, Counter] = defaultdict(Counter)
    lasten: List[int] = []
    werte_gesamt = 0
    for z in zeilen:
        kand = kandidaten_map.get((z["record_id"], z["field"]), [])
        lasten.append(len(kand))
        werte_gesamt += len(kand)
        soll = z["gold"]
        fam = z["field"].split("_", 1)[1]
        if soll is None:
            continue
        treffer = [k for k in kand if abs(k["wert"] - soll) <= m.TOLERANZ]
        if not treffer:
            zaehler["kein_treffer"] += 1
            je_feld[fam]["kein_treffer"] += 1
            je_dok[z["dokument_id"]]["kein_treffer"] += 1
            continue
        zaehler["treffer"] += 1
        je_feld[fam]["treffer"] += 1
        je_dok[z["dokument_id"]]["treffer"] += 1
        if any(k["typ_quelle"] != "change" for k in treffer):
            zaehler["typ_belegt"] += 1
        if any(k["arm"] == "ziel" for k in treffer):
            zaehler["arm_belegt"] += 1
        if any(k.get("zeit_ok") for k in treffer):
            zaehler["zeit_belegt"] += 1
        if len({round(k["wert"], 6) for k in treffer}) > 1:
            zaehler["mehrdeutige_treffer"] += 1
    return {
        "zellen": len(zeilen),
        "treffer": zaehler["treffer"],
        "candidate_recall": round(zaehler["treffer"] / len(zeilen), 4) if zeilen else 0,
        "typ_belegt": zaehler["typ_belegt"],
        "arm_belegt": zaehler["arm_belegt"],
        "zeit_belegt": zaehler["zeit_belegt"],
        "mehrdeutige_treffer": zaehler["mehrdeutige_treffer"],
        "kandidaten_median": sorted(lasten)[len(lasten) // 2] if lasten else 0,
        "kandidaten_max": max(lasten) if lasten else 0,
        "kandidaten_summe": sum(lasten),
        "wert_precision": round(zaehler["treffer"] / werte_gesamt, 5) if werte_gesamt else 0,
        "feld": {k: dict(v) for k, v in sorted(je_feld.items())},
        "dokument": {k: dict(v) for k, v in sorted(je_dok.items())},
    }


def lade() -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    zeilen = [json.loads(z) for z in BEWERTUNG.read_text(encoding="utf-8").splitlines() if z.strip()]
    records = {str(r["record_id"]): r for r in t.lade_records()}
    return zeilen, records


class Umgebung:
    """XML-Tabellen je Dokument, Armlexikon je (Dokument, Record)."""

    def __init__(self, records: Dict[str, Dict[str, Any]]) -> None:
        self.records = records
        self.docs = t.dokumente_laden(list(records.values()))
        self.tabellen: Dict[str, List[v25.XmlTabelle]] = {}
        self.lexika: Dict[Tuple[str, str], q.ArmLexikon] = {}
        self.by_doc: Dict[str, str] = {}
        for rid, rec in records.items():
            doc = str((rec.get("document") or {}).get("id") or "")
            self.by_doc.setdefault(doc, rid)

    def hole(self, doc: str, rid: str) -> Tuple[List[v25.XmlTabelle], q.ArmLexikon]:
        if doc not in self.tabellen:
            self.tabellen[doc] = v25.xml_laden(doc)[0]
        key = (doc, rid)
        if key not in self.lexika:
            self.lexika[key] = q.ArmLexikon(self.records[rid], self.docs[doc])
        return self.tabellen[doc], self.lexika[key]

    def doc_lexikon(self, doc: str) -> q.ArmLexikon:
        rid = self.by_doc.get(doc)
        if rid is None:
            raise KeyError(doc)
        return self.hole(doc, rid)[1]


# ------------------------------------------------------------------ Teile
def teil_a(zeilen, records) -> Dict[str, Any]:
    print("== E18-A: armfreier Generator ==")
    umg = Umgebung(records)
    karte: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    aus: List[Dict[str, Any]] = []
    for z in zeilen:
        tab, lex = umg.hole(z["dokument_id"], z["record_id"])
        kand = kandidaten(records[z["record_id"]], z["field"], tab, lex, armfrei=True)
        kand.sort(key=lambda k: (-k["ueberlappung"], k["tabelle"], k["zeile"], k["spalte"]))
        karte[(z["record_id"], z["field"])] = kand
        aus.append({"record_id": z["record_id"], "dokument_id": z["dokument_id"],
                    "field": z["field"], "v2_wert": z["v2_wert"],
                    "werte": sorted({k["wert"] for k in kand}),
                    "kandidaten": kand[:300]})
    mess = messe(zeilen, karte)
    mess["sha256"] = sha_liste(aus)
    with (HIER / "e18_a_kandidaten.jsonl").open("w", encoding="utf-8") as fh:
        for a in aus:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    (HIER / "e18_a.json").write_text(json.dumps(mess, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  Treffer {mess['treffer']}/169, Kandidaten median {mess['kandidaten_median']}, "
          f"max {mess['kandidaten_max']}")
    return mess


def teil_b(zeilen, records) -> Dict[str, Any]:
    print("== E18-B: SD-Generator ==")
    umg = Umgebung(records)
    sd = [z for z in zeilen if z["field"].endswith("_standard_deviation")]
    karte: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    aus = []
    for z in sd:
        tab, lex = umg.hole(z["dokument_id"], z["record_id"])
        kand = sd_kandidaten(records[z["record_id"]], z["field"], tab, lex)
        karte[(z["record_id"], z["field"])] = kand
        aus.append({"record_id": z["record_id"], "field": z["field"],
                    "werte": sorted({k["wert"] for k in kand}), "kandidaten": kand[:300]})
    mess = messe(sd, karte)
    mess["sha256"] = sha_liste(aus)
    (HIER / "e18_b.json").write_text(json.dumps(mess, ensure_ascii=False, indent=1), encoding="utf-8")
    with (HIER / "e18_b_kandidaten.jsonl").open("w", encoding="utf-8") as fh:
        for a in aus:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    print(f"  SD-Treffer {mess['treffer']}/{len(sd)}, Kandidaten max {mess['kandidaten_max']}")
    return mess


def teil_c(zeilen, records) -> Dict[str, Any]:
    print("== E18-C: hierarchische Koepfe ==")
    umg = Umgebung(records)
    zaehler: Counter = Counter()
    je_tabelle = []
    for doc in sorted({z["dokument_id"] for z in zeilen}):
        xml_tab = umg.tabellen.get(doc) or umg.hole(doc, umg.by_doc[doc])[0]
        md_tab = list(getattr(umg.docs.get(doc), "tables", []))
        lex = umg.doc_lexikon(doc)
        zaehler["dokumente"] += 1
        zaehler["xml_tabellen"] += len(xml_tab)
        zaehler["md_tabellen"] += len(md_tab)
        for i, tab in enumerate(xml_tab):
            if not tab.kopf:
                zaehler["ohne_kopf"] += 1
                continue
            breite = max((len(z) for z in tab.koerper), default=0)
            pfade = [tab.kopfpfad(s) for s in range(breite)]
            zaehler["spalten"] += len(pfade)
            zaehler["spalten_mit_pfad"] += sum(1 for p in pfade if p)
            zaehler["spalten_mit_arm"] += sum(1 for p in pfade if lex.arms_of(p))
            zaehler["spalten_mit_typ"] += sum(1 for p in pfade if typen_aus(p))
            md_pfade = q.pfade_fuer_tabelle(md_tab[i]) if i < len(md_tab) else []
            if md_pfade and len(md_pfade) == len(pfade):
                gleich = sum(1 for a, b in zip(pfade, [" / ".join(x) for x in md_pfade]) if a == b)
                zaehler["vergleichbare_tabellen"] += 1
                zaehler["gleiche_spalten"] += gleich
                if gleich < len(pfade):
                    zaehler["tabellen_mit_abweichung"] += 1
            elif md_pfade:
                zaehler["laengen_abweichung"] += 1
            je_tabelle.append({"doc": doc, "tabelle": tab.label, "spalten": len(pfade),
                               "mit_pfad": sum(1 for p in pfade if p),
                               "mit_typ": sum(1 for p in pfade if typen_aus(p)),
                               "md_spalten": len(md_pfade)})
    ergebnis = {"zaehler": dict(zaehler), "tabellen": je_tabelle[:400]}
    ergebnis["sha256"] = sha_liste(je_tabelle)
    (HIER / "e18_c_kopf.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    print(f"  {zaehler['spalten_mit_pfad']}/{zaehler['spalten']} Spalten mit Pfad, "
          f"{zaehler['spalten_mit_typ']} mit Typ, {zaehler['spalten_mit_arm']} mit Arm")
    return ergebnis


def teil_d(zeilen, records) -> Dict[str, Any]:
    print("== E18-D: Zeilenachse ==")
    umg = Umgebung(records)
    zaehler: Counter = Counter()
    for z in zeilen:
        tab, lex = umg.hole(z["dokument_id"], z["record_id"])
        kand = kandidaten(records[z["record_id"]], z["field"], tab, lex, armfrei=True)
        if not kand:
            continue
        zaehler["zellen_mit_kandidat"] += 1
        if any(k["arm_quelle"] == "zeile" for k in kand):
            zaehler["arm_aus_zeile"] += 1
        if any(k["arm_quelle"] == "kopf" for k in kand):
            zaehler["arm_aus_kopf"] += 1
        if not any(k["arm"] != "unklar" for k in kand):
            zaehler["arm_offen"] += 1
        soll = z["gold"]
        if soll is None:
            continue
        treffer = [k for k in kand if abs(k["wert"] - soll) <= m.TOLERANZ]
        if treffer:
            zaehler["treffer"] += 1
            if any(k["arm"] == "ziel" for k in treffer):
                zaehler["treffer_arm_ziel"] += 1
            if any(k["arm_quelle"] == "zeile" for k in treffer):
                zaehler["treffer_arm_zeile"] += 1
    ergebnis = dict(zaehler)
    ergebnis["sha256"] = sha_liste(zaehler)
    (HIER / "e18_d_zeile.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    print(f"  Arm aus Zeile bei {zaehler['arm_aus_zeile']} Zellen, "
          f"Treffer {zaehler['treffer']}")
    return ergebnis


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--teil", choices=("A", "B", "C", "D", "alle"), default="alle")
    args = ap.parse_args()
    zeilen, records = lade()
    aus: Dict[str, Any] = {}
    if args.teil in ("A", "alle"):
        aus["A"] = teil_a(zeilen, records)
    if args.teil in ("B", "alle"):
        aus["B"] = teil_b(zeilen, records)
    if args.teil in ("C", "alle"):
        aus["C"] = teil_c(zeilen, records)
    if args.teil in ("D", "alle"):
        aus["D"] = teil_d(zeilen, records)
    if args.teil == "alle":
        (HIER / "e18_messung.json").write_text(
            json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
