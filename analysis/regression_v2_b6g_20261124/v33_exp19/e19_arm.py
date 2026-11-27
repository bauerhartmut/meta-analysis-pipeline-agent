"""Experiment 19: Semantic Arm Resolution (offline, goldfrei).

Loest die Armzuordnung der E18-Kandidaten ueber belegte Textstellen:
Tabellenlabel -> Satz im Dokument -> Studienarm.

Vier Arbeitspakete, getrennt gemessen:

  A  Gruppenlabels: Inventar aller Labels aus XML-Kopf und -Zeile; Aufloesung
     ueber Armenamen (Label steht woertlich im Armnamen) und Alias-Token.
  B  Prosa: Satz enthaelt Label und Arm-Alias in direkter Naehe (<= 60
     Zeichen) oder zwei Alias-Token; Assignment-Verb als Zusatzbeleg.
  C  Gemeinsame Bindung: Typ aus Kopf/Zeile plus Arm aus A/B; qualifiziert
     ist nur, was Typ und Zielarm belegt und nicht widerspruechlich ist.
  D  Ambiguitaet: je Zielzelle Kandidatenzahl, Typ-, Arm-, Belegstatus,
     Ambiguitaetsgrund und Entscheidung; keine automatische Aufloesung.

Kontrollregeln: Ein Label, das beide Arme belegt, bleibt mehrdeutig. Ein
Kontrollwort (control, placebo, usual care, TAU, sham, waitlist) loest nur
den Comparator auf, nie den Interventionsarm. Kurze Akronyme (TAU, FAT, ACT)
werden nur aus dem Armnamen des Records uebernommen, nicht geraten.

Gold wird ausschliesslich nach der Generierung zur Messung gelesen.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e19_arm.py
    PYTHONIOENCODING=utf-8 python .../e19_arm.py --nur-a
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
BENCH = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121"
V22Q = BASIS / "v22q_tabellenbewusst"
V23 = BASIS / "v23_twopass"
V25 = BASIS / "v25_source_recovery"
V29 = BASIS / "v29_fn_recovery"
V31 = BASIS / "v31_exp17"
V32 = BASIS / "v32_exp18"

for pfad in (REPO, REPO / "public_benchmark", BENCH, V22Q, V23, V25, V29, V31, V32):
    sys.path.insert(0, str(pfad))

import metriken_20261121 as m  # noqa: E402
import v22q_zeilenleser as q  # noqa: E402
import v23_two_pass as t  # noqa: E402
import v25_recovery as v25  # noqa: E402
import e18_struktur as e18  # noqa: E402

BEWERTUNG = V31 / "kandidaten_e17_bewertung.jsonl"
KONTROLLWORTE = re.compile(
    r"\b(control|controls|placebo|usual care|treatment as usual|tau|sham|"
    r"waitlist|wait-list|no treatment|standard care)\b", re.I)
ROLLEN = {
    "intervention": re.compile(r"^(intervention|treatment|experimental|study) group$", re.I),
    "comparator": re.compile(r"^(control|placebo|comparison|usual care) group$", re.I),
}
VERB = re.compile(
    r"\b(received|receive|underwent|undergo|assigned|allocated|treated|"
    r"compared|versus|vs\.?|randomi[sz]ed|divided)\b", re.I)


def normal(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower().replace("−", "-")).strip()


def token(text: str) -> Set[str]:
    low = normal(text)
    aus = set(re.findall(r"[a-z][a-z0-9\-]{2,}", low))
    for wort in list(aus):
        if "-" in wort:
            aus |= {teil for teil in wort.split("-") if len(teil) >= 3}
    return aus


def arm_alias(name: str) -> Set[str]:
    """Unterscheidende Token eines Armnamens, inklusive kurzer Akronyme."""
    aus = token(name) - q.GENERIC_ARM_WORDS
    aus |= {a.lower() for a in re.findall(r"\b[A-Z]{2,6}\b", name or "")}
    return aus - q.GENERIC_ARM_WORDS


def saetze(prosa: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", prosa or "") if s.strip()]


class Resolver:
    """Label -> Arm mit Beleg. Kein Gold, kein Modell, keine Synonymliste
    ausser der dokumentierten Kontrollrolle."""

    def __init__(self, record: Dict[str, Any], tabellen: List[v25.XmlTabelle],
                 prosa: str) -> None:
        context = record.get("context") or {}
        self.names = {arm: str(context.get(arm) or "")
                      for arm in ("intervention", "comparator")}
        self.alias = {arm: arm_alias(name) for arm, name in self.names.items()}
        shared = self.alias["intervention"] & self.alias["comparator"]
        for arm in self.alias:
            self.alias[arm] -= shared
        self.saetze = saetze(prosa)
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.labels = self._labels(tabellen)

    def _labels(self, tabellen: List[v25.XmlTabelle]) -> List[str]:
        aus: List[str] = []
        for tab in tabellen:
            if tab.kopf:
                for spalte in range(max((len(z) for z in tab.kopf), default=0)):
                    for teil in tab.kopfpfad(spalte).split(" / "):
                        if teil and self._label_like(teil) and teil not in aus:
                            aus.append(teil)
            for zeile in tab.koerper:
                for text in zeile:
                    if text and self._label_like(text) and text not in aus:
                        aus.append(text)
        return aus

    @staticmethod
    def _label_like(text: str) -> bool:
        lowered = normal(text)
        if not lowered or len(lowered) > 60:
            return False
        if "group" in lowered or "arm" in lowered:
            return True
        return bool(re.fullmatch(r"[a-z0-9\.\- ]{2,30}", lowered)) and len(lowered.split()) <= 3

    def _prosa_evidenz(self, label: str) -> Set[str]:
        """Der Arm mit dem naechsten Alias im Satz; Gleichstand bleibt offen.

        Nur der naechste Alias zaehlt, nicht jeder Alias im Umkreis: In
        Aufzaehlungen ("an ACVC group, an ACVC-HA group, and an ACCF group")
        stehen sonst mehrere Arme gleichzeitig nah am Label.
        """
        muster = re.compile(r"\b" + re.escape(normal(label)) + r"\b", re.I)
        for satz in self.saetze:
            if not muster.search(satz):
                continue
            lowered = normal(satz)
            pos_label = [mt.start() for mt in muster.finditer(lowered)]
            if not pos_label:
                continue
            abstand: Dict[str, int] = {}
            for arm, aliase in self.alias.items():
                if not aliase:
                    continue
                stellen = []
                for alias in aliase:
                    for mt in re.finditer(r"\b" + re.escape(alias) + r"\b", lowered):
                        stellen.append(mt.start())
                if stellen:
                    abstand[arm] = min(abs(p - s) for p in pos_label for s in stellen)
            if not abstand:
                continue
            best = min(abstand.values())
            if best > 80:
                continue
            nah = [arm for arm, d in abstand.items() if d == best]
            if len(nah) == 1:
                return {nah[0]}
            return set(nah)
        return set()

    def resolve(self, label: str) -> Dict[str, Any]:
        key = normal(label)
        if key in self.cache:
            return self.cache[key]
        evidenz: List[Dict[str, str]] = []
        arms: Set[str] = set()

        # Kontrollrolle zuerst: ein Kontrollwort ist ein Rollenbeleg und darf
        # nicht von einem Interventionsalias im selben Satz ueberstimmt werden.
        if KONTROLLWORTE.search(label or ""):
            self.cache[key] = {"label": label, "arm": "comparator",
                               "ambiguous": False,
                               "evidenz": [{"art": "rolle", "arm": "comparator",
                                            "beleg": label[:120]}]}
            return self.cache[key]

        # A: Label steht woertlich im Armnamen (z. B. "Group I").
        # Wortgrenze, damit "group i" nicht in "group ii" trifft.
        for arm, name in self.names.items():
            if key and re.search(r"\b" + re.escape(key) + r"\b", normal(name)):
                arms.add(arm)
                evidenz.append({"art": "armname", "arm": arm, "beleg": name[:160]})

        # A: gemeinsames unterscheidendes Token (inkl. Akronym).
        for arm, aliase in self.alias.items():
            gemeinsam = token(label) & aliase
            if gemeinsam:
                arms.add(arm)
                evidenz.append({"art": "alias", "arm": arm,
                                "beleg": ", ".join(sorted(gemeinsam))})

        # B: Prosa-Naehe.
        prosa_arms = self._prosa_evidenz(label)
        for arm in prosa_arms:
            arms.add(arm)
            evidenz.append({"art": "prosa", "arm": arm,
                            "beleg": next((s for s in self.saetze
                                           if normal(label) in normal(s)), "")[:200]})

        if not arms:
            for arm, muster in ROLLEN.items():
                if muster.search(normal(label)):
                    arms.add(arm)
                    evidenz.append({"art": "rolle", "arm": arm, "beleg": label[:120]})

        ergebnis = {
            "label": label,
            "arm": next(iter(arms)) if len(arms) == 1 else None,
            "ambiguous": len(arms) > 1,
            "evidenz": evidenz,
        }
        self.cache[key] = ergebnis
        return ergebnis


def labels_aus(kandidat: Dict[str, Any]) -> List[str]:
    aus = []
    for feld in ("kopf", "reihe"):
        for teil in str(kandidat.get(feld) or "").split(" / "):
            if teil and teil not in aus:
                aus.append(teil)
    return aus


def _achse(labels: List[str], resolver: Resolver) -> Optional[Dict[str, Any]]:
    treffer = [resolver.resolve(label) for label in labels]
    treffer = [t for t in treffer if t["arm"] or t["ambiguous"]]
    if not treffer:
        return None
    arme = {t["arm"] for t in treffer if t["arm"]}
    if len(arme) == 1 and not any(t["ambiguous"] for t in treffer):
        return {"arm": next(iter(arme)), "ambiguous": False,
                "evidenz": [e for t in treffer for e in t["evidenz"]]}
    return {"arm": None, "ambiguous": True,
            "evidenz": [e for t in treffer for e in t["evidenz"]]}


def arm_fuer(kandidat: Dict[str, Any], resolver: Resolver, feld: str) -> Dict[str, Any]:
    """Spaltenachse vor Zeilenachse; Widerspruch bleibt Widerspruch."""
    kopf = [t for t in str(kandidat.get("kopf") or "").split(" / ") if t]
    reihe = [t for t in str(kandidat.get("reihe") or "").split(" / ") if t]
    ergebnis = _achse(kopf, resolver)
    if ergebnis is None:
        ergebnis = _achse(reihe, resolver)
    if ergebnis is not None:
        return ergebnis
    # Rueckfall: die dokumentweite Armaufloesung aus E18 (Markdown-Labels).
    # Sie ist belegt, aber blind fuer XML-Kopfzeilen; deshalb nur, wenn der
    # Resolver selbst nichts findet.
    if kandidat.get("arm") in ("ziel", "anderer"):
        ziel = feld.split("_")[0]
        arm = ziel if kandidat["arm"] == "ziel" else (
            "comparator" if ziel == "intervention" else "intervention")
        return {"arm": arm, "ambiguous": False,
                "evidenz": [{"art": "lexikon", "arm": arm,
                             "beleg": (kandidat.get("kopf") or "")[:120]}]}
    return {"arm": None, "ambiguous": False, "evidenz": []}


def sha(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nur-a", action="store_true", help="nur Labelinventar")
    args = ap.parse_args()

    zeilen = [json.loads(z) for z in BEWERTUNG.read_text(encoding="utf-8").splitlines() if z.strip()]
    records = {str(r["record_id"]): r for r in t.lade_records()}
    docs = t.dokumente_laden(list(records.values()))
    tab_cache: Dict[str, List[v25.XmlTabelle]] = {}
    prosa_cache: Dict[str, str] = {}
    resolver_cache: Dict[Tuple[str, str], Resolver] = {}

    def hole(doc: str, rid: str) -> Resolver:
        if doc not in tab_cache:
            tab_cache[doc], prosa_cache[doc] = v25.xml_laden(doc)[0], v25.xml_laden(doc)[1]
        key = (doc, rid)
        if key not in resolver_cache:
            resolver_cache[key] = Resolver(records[rid], tab_cache[doc], prosa_cache[doc])
        return resolver_cache[key]

    # A: Labelinventar und Aufloesbarkeit
    inventar: Counter = Counter()
    label_beispiele: List[Dict[str, Any]] = []
    gesehen: Set[Tuple[str, str]] = set()
    for z in zeilen:
        res = hole(z["dokument_id"], z["record_id"])
        for label in res.labels:
            key = (z["record_id"], normal(label))
            if key in gesehen:
                continue
            gesehen.add(key)
            ergebnis = res.resolve(label)
            inventar["labels"] += 1
            inventar["aufgeloest" if ergebnis["arm"] else
                     "mehrdeutig" if ergebnis["ambiguous"] else "offen"] += 1
            for e in ergebnis["evidenz"]:
                inventar[f"evidenz_{e['art']}"] += 1
            if len(label_beispiele) < 60:
                label_beispiele.append({"record_id": z["record_id"], **ergebnis})
    if args.nur_a:
        print(json.dumps(dict(inventar), ensure_ascii=False))
        return 0

    # B/C/D: Kandidaten binden
    zellen_aus: List[Dict[str, Any]] = []
    qualifiziert: List[Dict[str, Any]] = []
    zaehler: Counter = Counter()
    typ_evidenz: Counter = Counter()
    for z in zeilen:
        res = hole(z["dokument_id"], z["record_id"])
        kand = e18.kandidaten(records[z["record_id"]], z["field"], tab_cache[z["dokument_id"]],
                              q.ArmLexikon(records[z["record_id"]], docs[z["dokument_id"]]),
                              armfrei=True)
        gebunden = []
        for k in kand:
            arm = arm_fuer(k, res, z["field"])
            gebunden.append({**k, "arm_neu": arm["arm"], "arm_ambig": arm["ambiguous"],
                             "arm_evidenz": arm["evidenz"][:3]})
        ziel = z["field"].split("_")[0]
        eindeutig_ziel = [b for b in gebunden
                          if b["arm_neu"] == ziel and not b["arm_ambig"]
                          and b["typ_quelle"] in ("kopf", "zeile") and not b["change"]]
        werte = sorted({b["wert"] for b in eindeutig_ziel})
        soll = z["gold"]
        treffer = [b for b in eindeutig_ziel
                   if soll is not None and abs(b["wert"] - soll) <= m.TOLERANZ]
        for b in eindeutig_ziel:
            for e in b["arm_evidenz"]:
                typ_evidenz[e["art"]] += 1
        status = ("kein_kandidat" if not kand else
                  "kein_zielarm" if not eindeutig_ziel else
                  "mehrdeutig" if any(b["arm_ambig"] for b in gebunden) and not eindeutig_ziel else
                  "qualifiziert")
        zaehler[status] += 1
        zaehler["treffer_qualifiziert" if treffer else "kein_treffer_qualifiziert"] += 1
        zelle = {
            "record_id": z["record_id"], "dokument_id": z["dokument_id"],
            "field": z["field"], "v2_wert": z["v2_wert"],
            "kandidaten": len(kand), "qualifizierte_werte": werte,
            "status": status,
            "ambiguitaet": sorted({b["arm_neu"] or "unklar" for b in gebunden}),
            "evidenz_arten": sorted({e["art"] for b in eindeutig_ziel for e in b["arm_evidenz"]}),
            "gold": soll,
            "treffer": bool(treffer),
        }
        zellen_aus.append(zelle)
        if treffer:
            b = treffer[0]
            qualifiziert.append({
                "record_id": z["record_id"], "field": z["field"], "wert": b["wert"],
                "kopf": b["kopf"], "reihe": b["reihe"], "zelltext": b["zelltext"],
                "evidenz": b["arm_evidenz"],
            })

    ergebnis = {
        "labels": dict(inventar),
        "zellen": dict(zaehler),
        "qualifizierte_goldkandidaten": len({(q["record_id"], q["field"]) for q in qualifiziert}),
        "qualifizierte_treffer": len(qualifiziert),
        "evidenz_arten_qualifiziert": dict(typ_evidenz),
        "sha256": sha(zellen_aus),
        "zellen_datei": str(HIER / "e19_zellen.jsonl"),
        "qualifiziert_datei": str(HIER / "e19_qualifiziert.jsonl"),
    }
    (HIER / "e19_arm.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    with (HIER / "e19_zellen.jsonl").open("w", encoding="utf-8") as fh:
        for z in zellen_aus:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")
    with (HIER / "e19_qualifiziert.jsonl").open("w", encoding="utf-8") as fh:
        for z in qualifiziert:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")
    print(json.dumps({k: ergebnis[k] for k in
                      ("labels", "zellen", "qualifizierte_goldkandidaten",
                       "evidenz_arten_qualifiziert")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
