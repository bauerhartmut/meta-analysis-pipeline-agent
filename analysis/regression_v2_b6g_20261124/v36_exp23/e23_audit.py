"""Experiment 23, Arbeitspaket 1: Benchmark-Audit mit verteilter Belegkette.

E22 verlangte eine gemeinsame Evidenzstelle fuer Wert, Arm, Messgroesse und
Zeitpunkt. Das ist zu eng: In echten Berichten steht der Wert in Tabelle 2,
die Armdefinition im Methodenteil und der Zeitpunkt in der Spaltenueberschrift
oder im Fliesstext. E23 prueft deshalb je Goldzelle eine **Kette** aus drei
Gliedern und erlaubt, dass sie an verschiedenen Stellen liegen:

    Wert       typkorrekte Zahlzelle, sonst Zahl irgendwo in einer Tabelle,
               sonst Zahl in einem Satz
    Arm        Armname am Wert (Kopf/Zeile), sonst Definition eines Labels im
               Dokument, sonst Ausschluss bei genau zwei Wertspalten
    Zeitpunkt  Token am Wert und dokumentweit letzter, sonst Tabelle mit dem
               dokumentweit letzten Zeitpunkt, sonst Allokation (n), sonst
               "im Dokument nicht benannt"

Ergebnisklassen je Zelle:

    A  Vollkette, Arm am Wert
    B  Vollkette, Arm ueber eine Definition an anderer Stelle
    C  Wert belegt, Arm nicht belegbar
    D  Wert im Dokument nicht auffindbar (harte Gold-/Korpusluecke)
    E  Wert und Arm belegt, Zeitpunkt nicht bestimmbar

Kein Modellaufruf, kein Netz, keine Aenderung an E22 oder der Pipeline.
Die Ausgabe ist ein Audit, kein neuer Benchmark: E22 bleibt unveraendert.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e23_audit.py
    PYTHONIOENCODING=utf-8 python .../e23_audit.py --pruefen
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

HIER = Path(__file__).resolve().parent
BASIS = HIER.parent
REPO = BASIS.parents[1]
V35 = BASIS / "v35_exp22"

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(V35))

import e22_bench as e22  # noqa: E402
from research_agent.harness_v3.schema import number_value  # noqa: E402

AUDIT = HIER / "e23_audit.jsonl"
SUMMARY = HIER / "e23_audit.json"
E22_BREIT = V35 / "e22_diagnostic_breit.jsonl"
E22_KERN = V35 / "e22_diagnostic.jsonl"

CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

# Zahl nur als eigenstaendiges Token: "HC19" ist eine Probandenkennung,
# "[4, 5, 11]" eine Zitationsnummer, "P<0.01" ein p-Wert. Ohne diese Grenze
# akzeptierte der Audit Zufallstreffer als Goldwert.
ZAHL_STRENG = re.compile(r"(?<![A-Za-z0-9.,])-?\d+(?:[.,]\d+)?(?![A-Za-z0-9])")
ZITAT_KLAMMER = re.compile(r"\[[^\]]{0,80}\]")


def strenge_zahlen(text: str) -> List[float]:
    """Zahlen als eigenstaendige Tokens, ohne Klammerzitate."""
    roh = ZITAT_KLAMMER.sub(lambda m: " " * len(m.group(0)), text or "")
    aus: List[float] = []
    for treffer in ZAHL_STRENG.finditer(roh):
        wert = number_value(treffer.group(0))
        if wert is not None:
            aus.append(wert)
    return aus


def zellwert_streng(text: str, art: str, gold: float) -> Optional[int]:
    """Wie e22.zellwert_treffer, aber auf strengen Tokens."""
    zahlen = strenge_zahlen(text)
    if not zahlen:
        return None
    if art == "mean":
        stellen = [0]
    elif art == "sd":
        stellen = [1] if len(zahlen) > 1 else []
    elif art == "events":
        stellen = [0]
    else:
        stellen = [0] if len(zahlen) == 1 and re.fullmatch(r"\s*-?\d+\s*", text or "") else []
    for stelle in stellen:
        if stelle < len(zahlen) and abs(zahlen[stelle] - gold) <= e22.TOLERANZ:
            return stelle
    return None


def sha(obj: Any) -> str:
    roh = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def saetze(text: str) -> List[Tuple[int, str]]:
    """Saetze ohne Tabellenzeilen, mit Offset."""
    aus: List[Tuple[int, str]] = []
    offset = 0
    for zeile in text.splitlines(keepends=True):
        if "|" not in zeile:
            start = 0
            for teil in re.split(r"(?<=[.!?])\s+", zeile):
                if teil.strip():
                    aus.append((offset + start, teil.strip()))
                start += len(teil) + 1
        offset += len(zeile)
    return aus


_DOK_CACHE: Dict[str, Dict[str, Any]] = {}


class Dokument:
    """Geparster Text plus Satzliste und Labeldefinitionen.

    Text, Parse und Satzliste haengen nur am Dokument und werden geteilt.
    Armnamen und Labeldefinitionen haengen am Record: mehrere Records nutzen
    dasselbe Dokument mit unterschiedlichen Armen, deshalb wird der
    Alias-Cache je Record neu aufgebaut und nie dokumenweit wiederverwendet.
    """

    def __init__(self, record: Dict[str, Any]) -> None:
        self.record = record
        self.doc_id = e22.doc_id(record)
        if self.doc_id not in _DOK_CACHE:
            text = e22.dokument_text(record)
            parsed = e22.parse_document(text, self.doc_id, parser_source="markdown")
            _DOK_CACHE[self.doc_id] = {
                "text": text, "parsed": parsed,
                "zeit": e22.tabellen_index(parsed), "saetze": saetze(text),
            }
        self.text = _DOK_CACHE[self.doc_id]["text"]
        self.parsed = _DOK_CACHE[self.doc_id]["parsed"]
        self.zeit = _DOK_CACHE[self.doc_id]["zeit"]
        self.saetze = _DOK_CACHE[self.doc_id]["saetze"]
        self.aliase = e22.arm_alias(record)
        self._definitionen: Dict[str, List[Dict[str, Any]]] = {}

    def dokument_max(self) -> Optional[float]:
        for info in self.zeit.values():
            if info.get("doc_max_tage") is not None:
                return info["doc_max_tage"]
        return None

    def hat_zeitpunkt(self) -> bool:
        return any(info.get("tokens") for info in self.zeit.values())

    def definition(self, label: str) -> List[Dict[str, Any]]:
        """Saetze, die genau einem Arm zugeordnet werden koennen und das Label nennen."""
        key = (label or "").strip().lower()
        if not key or len(key) > 60:
            return []
        if key in self._definitionen:
            return self._definitionen[key]
        treffer: List[Dict[str, Any]] = []
        muster = re.compile(r"\b" + re.escape(key) + r"\b", re.I)
        for offset, satz in self.saetze:
            if not muster.search(satz):
                continue
            arme = e22.genannte_arme(satz, self.aliase)
            if len(arme) == 1:
                treffer.append({"arm": next(iter(arme)), "satz": satz[:300], "offset": offset})
        self._definitionen[key] = treffer
        return treffer


def wert_orte(dok: Dokument, fall: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Alle Stellen, an denen der Goldwert als Zahl vorkommt."""
    art = e22.kind_von(fall["field"])
    gold = fall["gold"]
    orte: List[Dict[str, Any]] = []
    for tabelle in dok.parsed.tables:
        for zi, zeile in enumerate(tabelle.rows):
            label = next((c.text for c in zeile if c.text), "")
            for si, zelle in enumerate(zeile):
                if si == 0 or not zelle.text:
                    continue
                stelle = zellwert_streng(zelle.text, art, gold)
                header = tabelle.header[si] if si < len(tabelle.header) else ""
                if stelle is not None:
                    orte.append({
                        "art": "zelle", "tabelle": tabelle.table_id, "zeile": zi,
                        "spalte": si, "kopf": header, "reihe": label,
                        "zelltext": zelle.text, "offset": zelle.start, "stelle": stelle,
                    })
                elif any(abs(z - gold) <= e22.TOLERANZ for z in strenge_zahlen(zelle.text)):
                    orte.append({
                        "art": "zelle_falsche_position", "tabelle": tabelle.table_id,
                        "zeile": zi, "spalte": si, "kopf": header, "reihe": label,
                        "zelltext": zelle.text, "offset": zelle.start, "stelle": None,
                    })
        if art == "group_size":
            for si, header in enumerate(tabelle.header):
                treffer = re.search(r"\bn\s*=\s*(\d+)", header or "", re.I)
                if treffer and abs(float(treffer.group(1)) - gold) <= e22.TOLERANZ:
                    label = ""
                    for zeile in tabelle.rows:
                        if si < len(zeile) and number_value(zeile[si].text) is not None:
                            label = next((c.text for c in zeile if c.text), "")
                            break
                    orte.append({
                        "art": "kopf", "tabelle": tabelle.table_id, "zeile": -1,
                        "spalte": si, "kopf": header, "reihe": label,
                        "zelltext": header, "offset": -1, "stelle": "kopf",
                    })
    for offset, satz in dok.saetze:
        if not any(abs(z - gold) <= e22.TOLERANZ for z in strenge_zahlen(satz)):
            continue
        orte.append({"art": "satz", "satz": satz, "offset": offset,
                     "tabelle": "", "kopf": "", "reihe": satz[:200], "spalte": -1})
    return orte


def arm_kette(dok: Dokument, ort: Dict[str, Any], ziel: str) -> Dict[str, Any]:
    """Arm am Wert, ueber eine Definition oder durch Ausschluss."""
    if ort["art"] == "satz":
        arme = e22.genannte_arme(ort["satz"], dok.aliase)
        if arme == {ziel}:
            return {"art": "am_wert", "beleg": ort["satz"][:160]}
        return {"art": "", "beleg": ""}

    tabelle = next((t for t in dok.parsed.tables if t.table_id == ort["tabelle"]), None)
    if tabelle is None:
        return {"art": "", "beleg": ""}
    header = ort["kopf"]
    label = ort["reihe"]
    # Kopfbelege (n = ...) tragen den Arm im Kopf selbst; ein Zeilenschild
    # kann beide Arme nennen und wuerde den Beleg sonst wieder verwischen.
    text = header if ort["art"] == "kopf" else header + " " + label
    arme = e22.genannte_arme(text, dok.aliase, kopf=header)
    if arme == {ziel}:
        return {"art": "am_wert", "beleg": (header + " / " + label)[:160]}

    # Definition: kurze Labels aus Kopf und Zeile im Dokument nachschlagen.
    kandidaten: List[str] = []
    for teil in (header or "").split(" / "):
        if teil:
            kandidaten.append(teil)
    if label and len(label) <= 60 and not re.fullmatch(r"[\d.,\s()%–-]+", label):
        kandidaten.append(label)
    for kandidat in kandidaten:
        for defi in dok.definition(kandidat):
            if defi["arm"] == ziel:
                return {"art": "definition", "beleg": defi["satz"][:200],
                        "label": kandidat}

    # Ausschluss: genau zwei Wertspalten, die andere traegt den Gegenarm.
    spalten = sorted({c.col for row in tabelle.rows for c in row
                      if c.col and number_value(c.text) is not None})
    if len(spalten) == 2 and ort["spalte"] in spalten:
        andere = next(s for s in spalten if s != ort["spalte"])
        header_andere = tabelle.header[andere] if andere < len(tabelle.header) else ""
        arme_andere = e22.genannte_arme(header_andere, dok.aliase, kopf=header_andere)
        if len(arme_andere) == 1:
            gegen = next(iter(arme_andere))
            if gegen != ziel:
                return {"art": "ausschluss", "beleg": header_andere[:160]}
    return {"art": "", "beleg": ""}


def zeit_kette(dok: Dokument, ort: Dict[str, Any], art: str) -> Dict[str, Any]:
    """Zeitpunkt am Wert, ueber die Dokumentregel oder als Allokation."""
    if art == "group_size":
        return {"art": "allokation", "beleg": "Gruppengroesse gilt zur Allokation"}
    if ort["art"] == "satz":
        tok = e22.zeit_token(ort["satz"])
        if tok and (dok.dokument_max() is None
                    or e22.zeit_tage(tok) == dok.dokument_max()):
            return {"art": "am_wert", "beleg": tok}
        return {"art": "", "beleg": ""}

    info = dok.zeit.get(ort["tabelle"]) or {}
    tabelle = next((t for t in dok.parsed.tables if t.table_id == ort["tabelle"]), None)
    tok = (e22.zeit_token(ort["kopf"])
           or e22.zeit_token(tabelle.caption if tabelle else ""))
    if tok and (info.get("doc_max_tage") is None
                or e22.zeit_tage(tok) == info.get("doc_max_tage")):
        return {"art": "am_wert", "beleg": tok}
    if info.get("tokens") and info.get("max_tage") == info.get("doc_max_tage"):
        return {"art": "dokumentregel",
                "beleg": "Tabelle traegt den letzten Zeitpunkt: "
                         + ", ".join(info["tokens"])[:120]}
    return {"art": "", "beleg": ""}


def auditiere(record: Dict[str, Any], dok: Dokument) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for fall in e22.gold_zellen(record):
        orte = wert_orte(dok, fall)
        typ_orte = [o for o in orte if o["art"] in ("zelle", "kopf")]
        kette: Dict[str, Any] = {"arm": {"art": "", "beleg": ""},
                                 "zeit": {"art": "", "beleg": ""}, "ort": None}
        for ort in typ_orte + [o for o in orte if o not in typ_orte]:
            arm = arm_kette(dok, ort, fall["arm"])
            if arm["art"]:
                kette["arm"] = arm
                kette["ort"] = ort
                kette["zeit"] = zeit_kette(dok, ort, e22.kind_von(fall["field"]))
                break
        if kette["ort"] is None and orte:
            kette["ort"] = typ_orte[0] if typ_orte else orte[0]
            kette["zeit"] = zeit_kette(dok, kette["ort"], e22.kind_von(fall["field"]))

        if not orte:
            klasse = "D_wert_fehlt"
        elif not kette["arm"]["art"]:
            klasse = "C_arm_fehlt"
        elif not kette["zeit"]["art"]:
            klasse = ("E_zeitpunkt_fehlt" if dok.hat_zeitpunkt()
                      else "E_zeitpunkt_nicht_im_dokument")
        elif kette["arm"]["art"] == "am_wert":
            klasse = "A_vollkette_am_wert"
        else:
            klasse = "B_vollkette_verteilt"

        out.append({
            "record_id": str(record["record_id"]),
            "dokument_id": dok.doc_id,
            "field": fall["field"],
            "arm": fall["arm"],
            "kind": e22.kind_von(fall["field"]),
            "gold": fall["gold"],
            "raw": fall["raw"],
            "klasse": klasse,
            "wert_arten": sorted({o["art"] for o in orte}),
            "arm_art": kette["arm"]["art"],
            "arm_beleg": kette["arm"]["beleg"][:300],
            "zeit_art": kette["zeit"]["art"],
            "zeit_beleg": kette["zeit"]["beleg"],
            "ort": kette["ort"],
            "wert_typ_ok": bool(kette["ort"] and kette["ort"]["art"] in ("zelle", "kopf")),
            "hat_zeitpunkt_im_dokument": dok.hat_zeitpunkt(),
            "issues": str((record.get("issues") or [""])[0] if record.get("issues") else "")[:160],
        })
    return out


def pruefe() -> Dict[str, Any]:
    bericht: Dict[str, Any] = {"pruefungen": {}}
    zeilen = [json.loads(z) for z in AUDIT.read_text(encoding="utf-8").splitlines() if z.strip()]
    bericht["pruefungen"]["zellen_1471"] = len(zeilen) == 1471
    bericht["pruefungen"]["jede_zelle_eine_klasse"] = all(z["klasse"] for z in zeilen)
    bericht["pruefungen"]["keine_cjk"] = not CJK.search(AUDIT.read_text(encoding="utf-8"))
    e22_breit = {(json.loads(z)["record_id"], json.loads(z)["field"])
                 for z in E22_BREIT.read_text(encoding="utf-8").splitlines() if z.strip()}
    voll = {(z["record_id"], z["field"]) for z in zeilen
            if z["klasse"] in ("A_vollkette_am_wert", "B_vollkette_verteilt")}
    bericht["pruefungen"]["e22_ist_teilmenge"] = e22_breit <= voll
    bericht["pruefungen"]["keine_klasse_ohne_beleg"] = all(
        z["klasse"] != "A_vollkette_am_wert" or z["arm_beleg"] for z in zeilen)
    bericht["hashes"] = {
        name: e22.sha256_datei(HIER / name)
        for name in ("e23_audit.py", "e23_audit.jsonl", "e23_audit.json")
        if (HIER / name).exists()
    }
    bericht["bestanden"] = all(bericht["pruefungen"].values())
    (HIER / "e23_pruefung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(bericht, ensure_ascii=False, indent=1))
    return bericht


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    args = ap.parse_args()
    if args.pruefen:
        pruefe()
        return 0

    records = e22.lade_records()
    zeilen: List[Dict[str, Any]] = []
    for record in records:
        # Je Record ein Dokument-Objekt: der Parse kommt aus dem Cache, die
        # Armnamen nicht (mehrere Records teilen Dokumente mit anderen Armen).
        zeilen.extend(auditiere(record, Dokument(record)))
    zeilen.sort(key=lambda z: (z["record_id"], z["field"]))
    with AUDIT.open("w", encoding="utf-8") as fh:
        for zeile in zeilen:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")

    klassen = Counter(z["klasse"] for z in zeilen)
    voll = [z for z in zeilen if z["klasse"].startswith(("A_", "B_"))]
    e22_breit = {(json.loads(z)["record_id"], json.loads(z)["field"])
                 for z in E22_BREIT.read_text(encoding="utf-8").splitlines() if z.strip()}
    e22_kern = {(json.loads(z)["record_id"], json.loads(z)["field"])
                for z in E22_KERN.read_text(encoding="utf-8").splitlines() if z.strip()}
    voll_ids = {(z["record_id"], z["field"]) for z in voll}
    zusammenfassung = {
        "zellen": len(zeilen),
        "klassen": dict(sorted(klassen.items())),
        "vollkette": len(voll),
        "vollkette_anteil": round(len(voll) / len(zeilen), 4),
        "davon_arm_am_wert": klassen["A_vollkette_am_wert"],
        "davon_arm_verteilt": klassen["B_vollkette_verteilt"],
        "vollkette_nach_kind": dict(sorted(Counter(z["kind"] for z in voll).items())),
        "zellen_nach_kind": dict(sorted(Counter(z["kind"] for z in zeilen).items())),
        "vollkette_nach_arm": dict(sorted(Counter(z["arm"] for z in voll).items())),
        "vollkette_arm_arten": dict(sorted(Counter(z["arm_art"] for z in voll).items())),
        "vollkette_zeit_arten": dict(sorted(Counter(z["zeit_art"] for z in voll).items())),
        "vollkette_typ_ok": sum(1 for z in voll if z["wert_typ_ok"]),
        "arm_fehlt_nach_kind": dict(sorted(Counter(
            z["kind"] for z in zeilen if z["klasse"] == "C_arm_fehlt").items())),
        "zeit_fehlt_nach_kind": dict(sorted(Counter(
            z["kind"] for z in zeilen if z["klasse"].startswith("E_")).items())),
        "arm_arten": dict(sorted(Counter(z["arm_art"] for z in zeilen).items())),
        "zeit_arten": dict(sorted(Counter(z["zeit_art"] for z in zeilen).items())),
        "dokumente_ohne_zeitpunkt": len({z["dokument_id"] for z in zeilen
                                         if not z["hat_zeitpunkt_im_dokument"]}),
        "e22_breit": len(e22_breit),
        "e22_breit_in_vollkette": len(e22_breit & voll_ids),
        "e22_kern": len(e22_kern),
        "neu_durch_verteilte_kette": len(voll_ids - e22_breit),
        "wert_fehlt": klassen["D_wert_fehlt"],
        "wert_fehlt_nach_kind": dict(sorted(Counter(
            z["kind"] for z in zeilen if z["klasse"] == "D_wert_fehlt").items())),
        "wert_nur_falsche_position": sum(
            1 for z in zeilen if z["klasse"] == "C_arm_fehlt"
            and z["wert_arten"] and set(z["wert_arten"]) == {"zelle_falsche_position"}),
        "sha256": sha(zeilen),
        "datei": str(AUDIT),
    }
    SUMMARY.write_text(json.dumps(zusammenfassung, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    print(json.dumps({k: zusammenfassung[k] for k in
                      ("zellen", "klassen", "vollkette", "vollkette_anteil",
                       "davon_arm_verteilt", "neu_durch_verteilte_kette",
                       "wert_fehlt", "arm_arten", "zeit_arten")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
