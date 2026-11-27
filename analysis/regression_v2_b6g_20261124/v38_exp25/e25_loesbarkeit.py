"""E25: Loesbarkeit des Benchmarks und theoretische F1-Obergrenzen.

Klassifiziert jede der 1471 Goldzellen als A bis G und berechnet daraus drei
Obergrenzen. Kein Modellaufruf, keine Aenderung an Gold, Scorer, Predictions
oder Harness.

Abgrenzung zur bestehenden Diagnose (wichtig):
  * Die Evidenzsuche hier ist **permissiver** als in E23/E24: eigene
    Zahlenerkennung, zusaetzlich die XML-Fassung jedes Dokuments, Tabellen
    werden aus XML-Zeilen gelesen, nicht nur aus Markdown.
  * Es wird nichts aus e23_audit.jsonl oder e24_zellen.jsonl uebernommen;
    beide dienen nur dem Abgleich am Ende.

Kategorien:
  A  Wert + Arm + Zeitpunkt an einer Stelle eindeutig
  B  Wert belegt, Arm ueber eine andere Stelle (Labeldefinition) belegt
  C  Wert nicht woertlich, aber rechnerisch rekonstruierbar (nachgewiesen)
  D  Wert vorhanden, Arm/Outcome/Zeitpunkt mehrdeutig
  E  Wert in keiner Quelle berichtet
  F  Goldannotation vermutlich fehlerhaft (Widerspruch im Gold)
  G  mit den vorhandenen Quellen nicht abschliessend entscheidbar

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e25_loesbarkeit.py
    PYTHONIOENCODING=utf-8 python .../e25_loesbarkeit.py --pruefen
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
V35 = BASIS / "v35_exp22"
V36 = BASIS / "v36_exp23"
V37 = BASIS / "v37_exp24"
XML_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(V35))
sys.path.insert(0, str(V36))

import e22_bench as e22  # noqa: E402
from research_agent.harness_v3.evaluation import arm_of, zahl  # noqa: E402

ZELLEN = HIER / "e25_zellen.jsonl"
BEFUNDE = HIER / "e25_befunde.json"
TOL = 1e-6
KAT = "ABCDEFG"

# Eigene, permissive Zahl: auch 1.234,5 und 2 5 nicht, aber 2.5 wie 2,5.
ZAHL = re.compile(r"(?<![\w.,])-?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?(?![\w])")
TAG = re.compile(r"<[^>]+>")
ZEIT = re.compile(
    r"\b(?:baseline|pre[- ]?treatment|post[- ]?treatment|end\s+of\s+treatment|"
    r"follow[- ]?up|(?:week|weeks|wk|day|days|month|months|mo|year|years|yr|hour|hours)"
    r"\s*[-–#]?\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*[- ]?(?:week|weeks|month|months|year|years|day|days)s?)\b",
    re.I)
TOTAL = re.compile(r"\b(total|overall|all\s+patients|whole|combined|entire)\b", re.I)
GENERISCH = {"the", "group", "groups", "arm", "arms", "patients", "participants",
             "with", "without", "versus", "vs", "and", "or", "of", "in", "for", "a", "an"}


def zahlen(text: str) -> List[float]:
    aus = []
    for treffer in ZAHL.finditer(text or ""):
        roh = treffer.group(0).replace(".", "").replace(",", ".") if re.search(r"\d[.,]\d{3}\b", treffer.group(0)) else treffer.group(0).replace(",", ".")
        try:
            aus.append(float(roh))
        except ValueError:
            continue
    return aus


def enthaelt(text: str, wert: float) -> bool:
    return any(abs(z - wert) <= TOL for z in zahlen(text))


def phrasen(name: str) -> List[List[str]]:
    """Armname in belegbare Phrasen zerlegen: 'A with B' -> ['A', 'B']."""
    aus: List[List[str]] = []
    for teil in re.split(r"\s+or\s+|\s*/\s*|\s+with\s+|\s+and\s*|;|,", (name or "").lower()):
        woerter = [w for w in re.findall(r"[a-z0-9]+", teil) if len(w) > 2 and w not in GENERISCH]
        if woerter:
            aus.append(woerter)
    # Akronyme sind fuer einen Leser ein gueltiger Armbeleg ("ILI", "MTL").
    for akronym in re.findall(r"\b[A-Z]{2,6}\b", name or ""):
        aus.append([akronym.lower()])
    return aus


def arm_phrasen(record: Dict[str, Any]) -> Dict[str, List[List[str]]]:
    """Phrasen je Arm, ohne die, die beide Arme teilen."""
    ctx = record.get("context") or {}
    roh = {a: phrasen(str(ctx.get(a) or "")) for a in ("intervention", "comparator")}
    gemeinsam = {tuple(p) for p in roh["intervention"]} & {tuple(p) for p in roh["comparator"]}
    return {a: [p for p in ps if tuple(p) not in gemeinsam] for a, ps in roh.items()}


ROLLE = {
    "intervention": re.compile(r"^\s*(?:the\s+)?(?:intervention|treatment|experimental|study|active)\b", re.I),
    "comparator": re.compile(r"^\s*(?:the\s+)?(?:control|placebo|comparison|usual\s+care|standard\s+care|no\s+treatment)\b", re.I),
}
LABEL_GENERISCH = {"characteristic", "characteristics", "variable", "variables", "parameter",
                   "measure", "measures", "outcome", "outcomes", "item", "items", "n"}


def nennt_arm(text: str, phrasen_liste: List[List[str]], arm: str = "") -> bool:
    woerter = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    if any(set(p) <= woerter for p in phrasen_liste):
        return True
    return bool(arm) and bool(ROLLE.get(arm) and ROLLE[arm].match(text or ""))


def saetze(text: str) -> List[str]:
    aus = []
    for zeile in (text or "").splitlines():
        if "|" in zeile:
            continue
        for teil in re.split(r"(?<=[.!?])\s+", zeile):
            if teil.strip():
                aus.append(teil.strip())
    return aus


class Quelle:
    """Ein Dokument in zwei Fassungen: Markdown (Tabellen) und XML (Rohtext)."""

    def __init__(self, doc_id: str, markdown: str) -> None:
        self.doc_id = doc_id
        self.markdown = markdown
        pfad = XML_DIR / f"{doc_id}.xml"
        self.xml_roh = pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""
        self.xml_text = TAG.sub(" ", self.xml_roh)
        self.xml_text = re.sub(r"\s+", " ", self.xml_text)
        self.xml_tabellen: List[Dict[str, Any]] = []
        for block in re.findall(r"<table-wrap.*?</table-wrap>", self.xml_roh, re.S):
            zeilen: List[List[str]] = []
            kopf: List[str] = []
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", block, re.S):
                zellen = [(tag, re.sub(r"\s+", " ", TAG.sub(" ", inhalt)).strip())
                          for tag, inhalt in re.findall(r"<(th|td)[^>]*>(.*?)</\1>", tr, re.S)]
                if not zellen:
                    continue
                if not kopf and all(tag == "th" for tag, _ in zellen):
                    kopf = [t for _, t in zellen]
                else:
                    zeilen.append([t for _, t in zellen])
            if zeilen:
                self.xml_tabellen.append({"kopf": kopf, "zeilen": zeilen})
        self.xml_zeilen: List[List[str]] = [z for t in self.xml_tabellen for z in t["zeilen"]]
        self.md_tabellen: List[Tuple[List[str], List[List[str]]]] = []
        kopf: List[str] = []
        zeilen: List[List[str]] = []
        for zeile in (markdown or "").splitlines():
            if "|" in zeile and zeile.strip().startswith("|"):
                teile = [t.strip() for t in zeile.strip().strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", t) for t in teile if t):
                    continue
                if not kopf:
                    kopf = teile
                else:
                    zeilen.append(teile)
            else:
                if kopf and zeilen:
                    self.md_tabellen.append((kopf, zeilen))
                kopf, zeilen = [], []
        if kopf and zeilen:
            self.md_tabellen.append((kopf, zeilen))

    def treffer(self) -> List[Dict[str, Any]]:
        return []  # Platzhalter, wird je Zelle berechnet


def funde(quelle: Quelle, wert: float) -> List[Dict[str, Any]]:
    """Alle Fundstellen des Werts, mit Kontext und Quellenangabe."""
    aus: List[Dict[str, Any]] = []
    for kopf, zeilen in quelle.md_tabellen:
        for zeile in zeilen:
            if not any(enthaelt(z, wert) for z in zeile[1:]):
                continue
            for si, zelle in enumerate(zeile):
                if si == 0 or not enthaelt(zelle, wert):
                    continue
                aus.append({"quelle": "markdown_tabelle", "kopf": kopf[si] if si < len(kopf) else "",
                            "reihe": zeile[0], "zelle": zelle, "spalte": si,
                            "kopfzeile": " | ".join(kopf)})
    for tabelle in quelle.xml_tabellen:
        for zeile in tabelle["zeilen"]:
            if not any(enthaelt(z, wert) for z in zeile[1:]):
                continue
            for si, zelle in enumerate(zeile):
                if si == 0 or not enthaelt(zelle, wert):
                    continue
                kopf = tabelle["kopf"][si] if si < len(tabelle["kopf"]) else ""
                aus.append({"quelle": "xml_tabelle", "kopf": kopf, "reihe": zeile[0],
                            "zelle": zelle, "spalte": si, "kopfzeile": " | ".join(tabelle["kopf"])})
    if aus:
        # Fundstellen mit Kopf und Zeile zuerst: sie tragen die Zuordnung.
        aus.sort(key=lambda o: -((1 if o.get("kopf") else 0) + (1 if o.get("reihe") else 0)))
    if not aus:
        for satz in saetze(quelle.xml_text):
            if enthaelt(satz, wert):
                aus.append({"quelle": "xml_text", "satz": satz[:300]})
                break
        if not aus:
            for satz in saetze(quelle.markdown):
                if enthaelt(satz, wert):
                    aus.append({"quelle": "markdown_text", "satz": satz[:300]})
                    break
    return aus


def rekonstruktion(quelle: Quelle, wert: float, record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Nachgewiesene zulaessige Berechnung: Prozent, SE, KI, Restgroesse."""
    gold = [c for c in (record.get("gold") or {}).get("cells") or [] if zahl(c.get("value")) is not None]
    n_werte = [zahl(c["value"]) for c in gold if str(c.get("field", "")).endswith("group_size")]
    texte = [quelle.xml_text, quelle.markdown]
    for n in n_werte:
        if not n or n <= 0:
            continue
        for prozent in re.findall(r"(\d+(?:[.,]\d+)?)\s*%", " ".join(texte)):
            p = float(prozent.replace(",", "."))
            if abs(round(p / 100 * n) - wert) <= 1 and wert > 5:
                return {"art": "prozent_zu_anzahl", "formel": f"rund({p}% von {n:g}) = {wert:g}"}
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:±|\+/-)\s*(\d+(?:[.,]\d+)?)", " ".join(texte)):
        mittel = float(m.group(1).replace(",", "."))
        streuung = float(m.group(2).replace(",", "."))
        if abs(mittel - wert) <= TOL or abs(streuung - wert) <= TOL:
            continue
    for m in re.finditer(r"(?:SE|SEM)\s*=?\s*(\d+(?:[.,]\d+)?)", " ".join(texte), re.I):
        se = float(m.group(1).replace(",", "."))
        for n in n_werte:
            if n and abs(se * (n ** 0.5) - wert) <= 0.05 * max(wert, 1):
                return {"art": "se_zu_sd", "formel": f"{se:g} * sqrt({n:g}) = {wert:g}"}
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:-|to|bis)\s*(\d+(?:[.,]\d+)?)", " ".join(texte)):
        unten = float(m.group(1).replace(",", "."))
        oben = float(m.group(2).replace(",", "."))
        for n in n_werte:
            if n and n > 1 and abs((oben - unten) * (n ** 0.5) / 3.92 - wert) <= 0.1 * max(wert, 1):
                return {"art": "ki_zu_sd", "formel": f"({oben:g}-{unten:g})*sqrt({n:g})/3.92 = {wert:g}"}
    return None


def gold_widerspruch(record: Dict[str, Any], feld: str, arm: str, wert: float) -> Optional[str]:
    """Nur pruefbare innere Widersprueche; F ist damit eine Untergrenze."""
    zellen = [c for c in (record.get("gold") or {}).get("cells") or []
              if zahl(c.get("value")) is not None]
    nach = {(str(c.get("field") or ""), arm_of(c)): zahl(c.get("value")) for c in zellen}
    n = nach.get((f"{arm}_group_size", arm))
    if str(feld).endswith("_events") and n is not None and wert > n:
        return f"Ereignisse {wert:g} groesser als Gruppengroesse {n:g}"
    if str(feld).endswith("_standard_deviation") and wert <= 0:
        return f"Streuung {wert:g} nicht positiv"
    if str(feld).endswith("_mean") and n is not None and n <= 0:
        return "Gruppengroesse nicht positiv"
    doppelt = [(str(c.get("field") or ""), arm_of(c), zahl(c.get("value")))
               for c in zellen if str(c.get("field") or "") == feld and arm_of(c) == arm]
    if len({round(v, 6) for _f, _a, v in doppelt}) > 1:
        return "dieselbe Goldzelle mehrfach mit verschiedenen Werten"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    args = ap.parse_args()
    if args.pruefen:
        daten = [json.loads(z) for z in ZELLEN.read_text(encoding="utf-8").splitlines() if z.strip()]
        b = json.loads(BEFUNDE.read_text(encoding="utf-8"))
        pruef = {
            "alle_zellen": len(daten) == 1471,
            "jede_kategorie": all(z.get("kategorie") in KAT for z in daten),
            "jede_begruendung": all(z.get("begruendung") for z in daten),
            "summen_stimmen": dict(Counter(z["kategorie"] for z in daten)) == b["wp1"]["kategorien"],
            "keine_cjk": not re.search(r"[\u3400-\u4dbf\u4e00-\u9fff]", ZELLEN.read_text(encoding="utf-8")),
        }
        out = {"pruefungen": pruef, "bestanden": all(pruef.values())}
        (HIER / "e25_pruefung.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0

    records = e22.lade_records()
    quellen: Dict[str, Quelle] = {}
    for record in records:
        doc = e22.doc_id(record)
        if doc not in quellen:
            quellen[doc] = Quelle(doc, e22.dokument_text(record))

    aus: List[Dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        doc = e22.doc_id(record)
        quelle = quellen[doc]
        armphr = arm_phrasen(record)
        for zelle in (record.get("gold") or {}).get("cells") or []:
            wert = zahl(zelle.get("value"))
            if wert is None:
                continue
            feld = str(zelle.get("field") or "")
            arm = arm_of(zelle)
            gegen = "comparator" if arm == "intervention" else "intervention"
            art = e22.kind_von(feld)
            widerspruch = gold_widerspruch(record, feld, arm, wert)
            orte = funde(quelle, wert)
            begruendung = ""
            beleg: Dict[str, Any] = {}
            if widerspruch:
                kategorie = "F"
                begruendung = widerspruch
            elif not orte:
                rekon = rekonstruktion(quelle, wert, record)
                if rekon:
                    kategorie, begruendung = "C", f"rekonstruiert: {rekon['formel']}"
                    beleg = rekon
                else:
                    kategorie = "E"
                    begruendung = "Wert in Markdown und XML nicht gefunden, keine zulaessige Rechnung"
            else:
                beleg = orte[0]
                texte = []
                for o in orte:
                    if o["quelle"].endswith("tabelle"):
                        # Nur der eigene Spaltenkopf zaehlt: die volle Kopfzeile
                        # nennt immer beide Arme und machte jede Zelle mehrdeutig.
                        kopf = o.get("kopf") or ""
                        texte.append(kopf + " " + o.get("reihe", "") + " " + o.get("zelle", ""))
                    else:
                        texte.append(o.get("satz", ""))
                ziele = [t for t in texte if nennt_arm(t, armphr[arm], arm)]
                andere = [t for t in texte if nennt_arm(t, armphr[gegen], gegen) and t not in ziele]
                beide = [t for t in texte
                         if nennt_arm(t, armphr[arm], arm) and nennt_arm(t, armphr[gegen], gegen)]
                if TOTAL.search(" ".join(texte)):
                    kategorie, begruendung = "D", "Fundstelle ist eine Total-/Gesamtangabe"
                elif beide:
                    kategorie, begruendung = "D", "Fundstelle nennt beide Arme"
                elif ziele:
                    zeit = ZEIT.search(ziele[0])
                    if art == "group_size" or zeit:
                        kategorie, begruendung = "A", "Arm und Zeitpunkt an der Fundstelle"
                    else:
                        kategorie, begruendung = "D", "Arm an der Stelle, kein Zeitpunkt am Wert"
                else:
                    labels = set()
                    for o in orte:
                        for k in (o.get("kopf"), o.get("reihe")):
                            lab = re.sub(r"\([^)]*\)|\[[^\]]*\]|\d+|%|\bgroup\b|\barm\b", " ", k or "")
                            lab = re.sub(r"\s+", " ", lab).strip(" .,;:-")
                            if len(lab) > 3 and lab.lower() not in LABEL_GENERISCH:
                                labels.add(lab)
                    # Nur echte Definitionen: Label und Arm muessen nah beieinander stehen
                    # ("Basic group", "the intervention (Basic)"), nicht nur im selben Satz.
                    def definiert(s: str, lab: str) -> bool:
                        muster = [r"\b" + re.escape(lab.lower()) + r"\W{0,24}(?:group|arm|intervention|condition|control|placebo|version)",
                                  r"(?:group|arm|intervention|condition|control|placebo|version)\W{0,24}\b" + re.escape(lab.lower())]
                        return any(re.search(m, s.lower()) for m in muster)
                    ZUORDNUNG = re.compile(r"\b(randomi[sz]ed|allocated|assigned|divided|received|were\s+given)\b", re.I)
                    verteilt = [s for s in saetze(quelle.xml_text) + saetze(quelle.markdown)
                                if ZUORDNUNG.search(s)
                                and nennt_arm(s, armphr[arm], arm)
                                and any(definiert(s, lab) for lab in labels)]
                    if verteilt:
                        kategorie = "B"
                        begruendung = ("Arm ueber Labeldefinition an anderer Stelle ("
                                       + ", ".join(sorted(labels)[:3]) + "): " + verteilt[0][:140])
                    elif andere:
                        kategorie, begruendung = "D", "Fundstelle nennt nur den Gegenarm"
                    else:
                        kategorie = "G"
                        begruendung = "Wert belegt, Arm an der Stelle nicht benannt"
            aus.append({
                "record_id": rid, "dokument_id": doc, "field": feld, "arm": arm,
                "kind": art, "gold": wert, "kategorie": kategorie,
                "begruendung": begruendung, "quelle": beleg.get("quelle", ""),
                "fundstelle": {k: beleg.get(k) for k in ("kopf", "reihe", "zelle", "satz", "formel") if beleg.get(k)},
                "xml_vorhanden": bool(quelle.xml_roh),
            })

    with ZELLEN.open("w", encoding="utf-8") as fh:
        for z in aus:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")

    kategorien = dict(sorted(Counter(z["kategorie"] for z in aus).items()))
    n = len(aus)
    erreicht = {
        "streng_A": sum(1 for z in aus if z["kategorie"] == "A"),
        "realistisch_AB": sum(1 for z in aus if z["kategorie"] in ("A", "B")),
        "erweitert_ABC": sum(1 for z in aus if z["kategorie"] in ("A", "B", "C")),
    }

    def grenze(erreichbar: int, fp: int = 0) -> Dict[str, Any]:
        tp = erreichbar
        r = tp / n
        p = tp / (tp + fp) if tp + fp else 0.0
        return {"erreichbar": erreichbar, "nicht_erreichbar": n - erreichbar,
                "max_recall": round(r, 4), "max_precision": round(p, 4),
                "max_f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}

    e24 = {}
    for z in map(json.loads, (V37 / "e24_zellen.jsonl").read_text(encoding="utf-8").splitlines()):
        if z["status"] in ("tp", "fn"):
            e24[(z["record_id"], z["field"], z["arm"], round(z["gold"], 6))] = z
    for z in aus:
        treffer = e24.get((z["record_id"], z["field"], z["arm"], round(z["gold"], 6)))
        z["e24_status"] = (treffer or {}).get("status", "")
        z["e24_ursache"] = ",".join((treffer or {}).get("ursachen") or [])

    e23 = {}
    for z in map(json.loads, (V36 / "e23_audit.jsonl").read_text(encoding="utf-8").splitlines()):
        e23[(z["record_id"], z["field"], z["arm"])] = z["klasse"]

    kreuz = Counter((z["e24_status"], z["kategorie"]) for z in aus)
    fn_kreuz = Counter(z["kategorie"] for z in aus if z["e24_status"] == "fn")
    tp_kreuz = Counter(z["kategorie"] for z in aus if z["e24_status"] == "tp")

    befund = {
        "wp1": {
            "kategorien": kategorien,
            "anteile": {k: round(v / n, 4) for k, v in kategorien.items()},
            "zellen": n,
            "xml_abdeckung": sum(1 for z in aus if z["xml_vorhanden"]) / n,
            "quellen": dict(sorted(Counter(z["quelle"] for z in aus).items())),
            "kategorie_je_feld": {
                f: dict(sorted(Counter(z["kategorie"] for z in aus if z["kind"] == f).items()))
                for f in ("mean", "sd", "group_size", "events")},
            "kategorie_je_arm": {
                a: dict(sorted(Counter(z["kategorie"] for z in aus if z["arm"] == a).items()))
                for a in ("intervention", "comparator")},
        },
        "wp3": {
            "streng": {**grenze(erreicht["streng_A"]), "mit_fp_sockel_262": grenze(erreicht["streng_A"], 262)},
            "realistisch": {**grenze(erreicht["realistisch_AB"]), "mit_fp_sockel_262": grenze(erreicht["realistisch_AB"], 262)},
            "erweitert": {**grenze(erreicht["erweitert_ABC"]), "mit_fp_sockel_262": grenze(erreicht["erweitert_ABC"], 262)},
            "hinweis": "Obergrenze mit Precision 1 setzt voraus, dass keine nicht erreichbare Zelle "
                       "vorhergesagt wird; der FP-Sockel ist die Variante mit den heutigen 262 Fehlgriffen.",
        },
        "wp4": {
            "fn_nach_kategorie": dict(sorted(fn_kreuz.items())),
            "tp_nach_kategorie": dict(sorted(tp_kreuz.items())),
            "kreuz": {f"{s}|{k}": v for (s, k), v in sorted(kreuz.items())},
        },
        "abgleich": {
            "e24_fn_nicht_im_dokument": sum(1 for z in aus if z["e24_status"] == "fn"
                                           and "gold_nicht_im_dokument" in z["e24_ursache"]),
            "davon_E_oder_G": sum(1 for z in aus if z["e24_status"] == "fn"
                                 and "gold_nicht_im_dokument" in z["e24_ursache"]
                                 and z["kategorie"] in ("E", "G")),
            "e23_D": sum(1 for z in aus if e23.get((z["record_id"], z["field"], z["arm"])) == "D_wert_fehlt"),
            "e23_D_davon_E_G": sum(1 for z in aus if e23.get((z["record_id"], z["field"], z["arm"])) == "D_wert_fehlt"
                                   and z["kategorie"] in ("E", "G")),
            "e23_D_mit_A_B_C": sum(1 for z in aus if e23.get((z["record_id"], z["field"], z["arm"])) == "D_wert_fehlt"
                                   and z["kategorie"] in ("A", "B", "C")),
            "kat_je_e23": {k: dict(sorted(Counter(z["kategorie"] for z in aus
                                                  if e23.get((z["record_id"], z["field"], z["arm"])) == k).items()))
                           for k in ("A_vollkette_am_wert", "B_vollkette_verteilt", "C_arm_fehlt",
                                     "D_wert_fehlt", "E_zeitpunkt_fehlt", "E_zeitpunkt_nicht_im_dokument")},
        },
        "sha256": e22.sha_json(aus),
    }
    BEFUNDE.write_text(json.dumps(befund, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(befund["wp1"]["kategorien"], ensure_ascii=False))
    print(json.dumps(befund["wp3"], ensure_ascii=False, indent=1))
    print(json.dumps(befund["wp4"], ensure_ascii=False))
    print(json.dumps(befund["abgleich"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
