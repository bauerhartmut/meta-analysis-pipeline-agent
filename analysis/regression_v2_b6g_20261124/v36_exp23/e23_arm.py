"""E23 WP2b: Armmodell — offline, additiv, mit Evidenzstelle je Zuordnung.

Vier Ebenen, wie im Auftrag verlangt:

  1. Design-Absatz   Saetze mit Allokationsverben (randomized, allocated, ...)
  2. Armidentitaet   voller Name, Komponenten ("A or B" -> A und B), Kontrollwoerter
  3. Tabellenstruktur  Spaltenkopf und Zeilenschild als Label
  4. Evidenzverknuepfung  jede Zuordnung traegt den Satz bzw. Kopf, der sie traegt

Kein Modellaufruf, keine Aenderung an Gold, Scorer oder Pipeline. Die
Zuordnung ist eine **zusaetzliche** Aussage: der Audit bleibt, wie er ist.

Dokumentbasierte Trennung, bevor eine Regel formuliert wurde:
  sha256(doc_id) mod 100 < 50  -> dev
  < 75                          -> val
  sonst                         -> test

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e23_arm.py
    PYTHONIOENCODING=utf-8 python .../e23_arm.py --pruefen
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
V35 = BASIS / "v35_exp22"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(V35))
sys.path.insert(0, str(HIER))

import e22_bench as e22  # noqa: E402
import e23_audit as e23  # noqa: E402

AUDIT = HIER / "e23_audit.jsonl"
AUSGABE = HIER / "e23_arm.jsonl"
BERICHT = HIER / "e23_arm.json"

CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
DESIGN_RE = re.compile(
    r"\b(randomi[sz]ed|allocated|assigned|divided\s+into|were\s+randomly|"
    r"stratified|groups?\s+were)\b", re.I)
SPLIT_GENERISCH = re.compile(r"\b(or|and|with|without|versus|vs|plus|group|arm|"
                             r"treatment|therapy|patients?|participants?)\b", re.I)
TOTAL_RE = re.compile(r"\b(total|overall|all\s+patients|whole|combined|entire)\b", re.I)


def split_von(doc_id: str) -> str:
    n = int(e22.sha_text(doc_id)[:8], 16) % 100
    return "dev" if n < 50 else "val" if n < 75 else "test"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def komponenten(name: str) -> List[str]:
    """Armnamen in ihre belegbaren Teile zerlegen: 'A or B' -> ['a','b']."""
    roh = re.split(r"\s+or\s+|\s*/\s*|\s+and\s*|;|,", norm(name))
    aus = []
    for teil in roh:
        teil = re.sub(r"\([^)]*\)", " ", teil).strip(" .-")
        if len(teil) < 4 or SPLIT_GENERISCH.fullmatch(teil):
            continue
        aus.append(teil)
    gesamt = norm(re.sub(r"\([^)]*\)", " ", name)).strip()
    if len(gesamt) >= 6:
        aus.append(gesamt)
    return sorted(set(aus))


class ArmModell:
    """Zuordnung Label -> Arm mit Beleg, nur aus Design-Saetzen und Koepfen."""

    def __init__(self, dok: "e23.Dokument", record: Dict[str, Any]) -> None:
        self.dok = dok
        self.record = record
        ctx = record.get("context") or {}
        self.namen = {a: str(ctx.get(a) or "").strip() for a in ("intervention", "comparator")}
        self.teile = {a: komponenten(n) for a, n in self.namen.items()}
        gemeinsam = set(self.teile["intervention"]) & set(self.teile["comparator"])
        for a in self.teile:
            self.teile[a] = [t for t in self.teile[a] if t not in gemeinsam]
        self.design: List[Tuple[str, set]] = []
        for _offset, satz in dok.saetze:
            if not DESIGN_RE.search(satz):
                continue
            arme = self._arme_im_satz(satz)
            if len(arme) == 1:
                self.design.append((satz, arme))

    def _arme_im_satz(self, satz: str) -> set:
        text = norm(satz)
        aus = set()
        for arm, teile in self.teile.items():
            if any(t and t in text for t in teile):
                aus.add(arm)
        if e22.KONTROLLWORTE.search(satz):
            aus.add("comparator")
        return aus

    def _kopf_arm(self, kopf: str) -> Tuple[str, str]:
        """Arm aus einem **Spaltenkopf**: Tokenteilmenge des Armteils."""
        text = norm(kopf)
        if not text or TOTAL_RE.search(text):
            return "", ""
        woerter = set(re.findall(r"[a-z0-9]+", text))
        treffer = set()
        for arm, teile in self.teile.items():
            for teil in teile:
                teil_woerter = set(re.findall(r"[a-z0-9]+", teil)) - {"the", "group", "arm"}
                if teil_woerter and teil_woerter <= woerter:
                    treffer.add(arm)
                    break
        if len(treffer) == 1:
            return next(iter(treffer)), f"Spaltenkopf nennt Arm: {kopf[:80]}"
        if not treffer and e22.ROLLENKOPF["comparator"].match(kopf or ""):
            return "comparator", f"Spaltenkopf ist Kontrollrolle: {kopf[:80]}"
        return "", ""

    def _satz_arm(self, satz: str) -> Tuple[str, str]:
        """Arm aus einem Satz, nur ueber Armteile im selben Satz."""
        text = norm(satz)
        woerter = set(re.findall(r"[a-z0-9]+", text))
        treffer = set()
        for arm, teile in self.teile.items():
            for teil in teile:
                teil_woerter = set(re.findall(r"[a-z0-9]+", teil))
                if teil_woerter and teil_woerter <= woerter:
                    treffer.add(arm)
                    break
        if len(treffer) == 1 and e22.KONTROLLWORTE.search(satz or "") and "comparator" in treffer:
            return "comparator", satz[:240]
        if len(treffer) == 1:
            return next(iter(treffer)), satz[:240]
        return "", ""

    def _design_arm(self, label: str) -> Tuple[str, str]:
        """Label aus der Tabelle in einem Design-Satz, der genau einen Arm nennt."""
        text = norm(label)
        if not text or len(text) < 5 or TOTAL_RE.search(text):
            return "", ""
        woerter = set(re.findall(r"[a-z0-9]+", text))
        for satz, arme in self.design:
            satz_woerter = set(re.findall(r"[a-z0-9]+", norm(satz)))
            if len(woerter & satz_woerter) >= max(2, len(woerter) - 1) and text in norm(satz):
                return next(iter(arme)), satz[:240]
        return "", ""

    def binde(self, ort: Dict[str, Any], tabelle: Any) -> Dict[str, Any]:
        kopf, reihe = ort.get("kopf") or "", ort.get("reihe") or ""
        if ort.get("art") == "satz":
            # Bewusst keine Bindung: ein Satz, der genau einen Arm nennt, sagt
            # nicht, dass der Wert zu diesem Arm gehoert (er kann eine Summe
            # oder den Gegenarm betreffen). Genau daran scheiterte die erste
            # Fassung mit 4 Prozent Precision auf der Validierungsmenge.
            return {"arm": "", "regel": "satz_verworfen", "beleg": ""}
        arm, beleg = self._kopf_arm(kopf)
        if arm:
            return {"arm": arm, "regel": "kopf", "beleg": beleg}
        # Zeilenschild allein bindet nicht (es ist eine Charakteristik, kein Arm).
        arm, beleg = self._design_arm(reihe)
        if arm:
            return {"arm": arm, "regel": "design", "beleg": beleg}
        if tabelle is not None:
            spalten = sorted({c.col for row in tabelle.rows for c in row
                              if c.col and e22.number_value(c.text) is not None})
            if len(spalten) == 2 and ort.get("spalte") in spalten:
                andere = next(s for s in spalten if s != ort["spalte"])
                kopf_andere = tabelle.header[andere] if andere < len(tabelle.header) else ""
                a1, _ = self._kopf_arm(kopf_andere)
                a2, _ = self._kopf_arm(kopf)
                if a1 and a2 and a1 != a2:
                    return {"arm": a2, "regel": "ausschluss",
                            "beleg": f"Gegenkopf nennt {a1}: {kopf_andere[:80]}"}
        return {"arm": "", "regel": "", "beleg": ""}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    args = ap.parse_args()

    zeilen = [json.loads(z) for z in AUDIT.read_text(encoding="utf-8").splitlines() if z.strip()]
    if args.pruefen:
        daten = [json.loads(z) for z in AUSGABE.read_text(encoding="utf-8").splitlines() if z.strip()]
        fille = {z["split"] for z in daten}
        bericht = {"pruefungen": {
            "drei_mengen": fille == {"dev", "val", "test"},
            "jede_bindung_mit_beleg": all(z["beleg"] for z in daten if z["gebundener_arm"]),
            "keine_bindung_ohne_arm": all(z["gebundener_arm"] for z in daten if z["beleg"]),
            "keine_cjk": not CJK.search(AUSGABE.read_text(encoding="utf-8")),
            "audit_unveraendert": e22.sha256_datei(AUDIT) ==
            json.loads(BERICHT.read_text(encoding="utf-8"))["audit_sha256"],
        }}
        bericht["bestanden"] = all(bericht["pruefungen"].values())
        (HIER / "e23_arm_pruefung.json").write_text(
            json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(bericht, ensure_ascii=False, indent=1))
        return 0

    records = e22.lade_records()
    nach_record: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for z in zeilen:
        nach_record[z["record_id"]].append(z)
    frozen = e22.lade_frozen()
    aus: List[Dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        dok = e23.Dokument(record)
        modell = ArmModell(dok, record)
        tables = {t.table_id: t for t in dok.parsed.tables}
        for fall in nach_record.get(rid, []):
            ort = fall.get("ort") or {}
            bindung = {"arm": "", "regel": "", "beleg": ""}
            if fall["klasse"] == "C_arm_fehlt" and ort:
                bindung = modell.binde(ort, tables.get(ort.get("tabelle")))
            if not bindung["arm"]:
                continue
            wert = frozen.get(rid, {}).get(fall["field"])
            aus.append({
                "split": split_von(dok.doc_id),
                "record_id": rid, "dokument_id": dok.doc_id,
                "field": fall["field"], "kind": fall["kind"], "gold": fall["gold"],
                "ziel_arm": fall["arm"], "gebundener_arm": bindung["arm"],
                "richtig": bindung["arm"] == fall["arm"],
                "regel": bindung["regel"], "beleg": bindung["beleg"],
                "wert_typ_ok": bool(ort.get("art") in ("zelle", "kopf")),
                "zeit_art": fall["zeit_art"],
                "vom_stand_korrekt": bool(wert is not None and abs(wert - fall["gold"]) <= 1e-6),
            })
    with AUSGABE.open("w", encoding="utf-8") as fh:
        for zeile in aus:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")

    c_je_split = Counter(split_von(e22.doc_id(r)) for r in records)
    def quote(split: str) -> Dict[str, Any]:
        teil = [z for z in aus if z["split"] == split]
        gut = sum(1 for z in teil if z["richtig"])
        voll = [z for z in teil if z["richtig"] and z["wert_typ_ok"] and z["zeit_art"]]
        regeln: Dict[str, Dict[str, Any]] = {}
        for regel in sorted({z["regel"] for z in teil}):
            gruppe = [z for z in teil if z["regel"] == regel]
            regeln[regel] = {
                "gebunden": len(gruppe),
                "richtig": sum(1 for z in gruppe if z["richtig"]),
                "precision": round(sum(1 for z in gruppe if z["richtig"]) / len(gruppe), 4),
            }
        return {
            "gebunden": len(teil), "richtig": gut,
            "precision": round(gut / len(teil), 4) if teil else 0.0,
            "neue_vollketten": len(voll),
            "davon_stand_korrekt": sum(1 for z in voll if z["vom_stand_korrekt"]),
            "regeln": regeln,
        }
    ergebnis = {
        "dokumente_je_split": dict(sorted(c_je_split.items())),
        "ergebnis": {s: quote(s) for s in ("dev", "val", "test")},
        "bindungen_gesamt": len(aus),
        "audit_sha256": e22.sha256_datei(AUDIT),
        "sha256": e22.sha_json(aus),
        "hinweis": "Armzuordnung nur fuer Zellen der Klasse C (Audit: Arm fehlt). "
                   "Richtigkeit gegen Gold-Arm; Gold nur zur Bewertung gelesen.",
    }
    BERICHT.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ergebnis["ergebnis"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
