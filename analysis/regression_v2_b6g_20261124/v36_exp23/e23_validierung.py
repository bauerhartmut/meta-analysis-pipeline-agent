"""E23 WP1-Validierung: Wie zuverlaessig ist das Audit?

Der Audit (e23_audit.py) belegt die Kette mit Aliassen, Naehefenstern und
Labeldefinitionen. Diese Pruefung ist absichtlich **strenger und mechanisch
anders**:

  * Wert: die Zahl muss an der zitierten Stelle woertlich als Token stehen
    (numerischer Vergleich, Position im Text).
  * Arm: der **volle Armname** des Records muss im Kopf/Zeile bzw. im
    zitierten Definitionssatz stehen. Alias-Token zaehlen nicht. Nur beim
    Comparator ist ein Kontrollwort zulaessig (Control, Placebo, usual care).
  * Zeitpunkt: explizites Token an der Stelle, dokumentweit letzter, oder
    Allokation bei Gruppengroessen.

Damit misst die Pruefung, ob ein Mensch ohne die Audit-Heuristik dieselbe
Zuordnung nachvollziehen kann — nicht, ob der Audit intern konsistent ist.

Stichprobe: deterministisch ueber sha256, je 30 aus Vollkette und Armproblem,
zusaetzlich **alle** Vollketten mit nicht typkorrekter Wertposition.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../e23_validierung.py
    PYTHONIOENCODING=utf-8 python .../e23_validierung.py --pruefen
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
STICHPROBE = HIER / "e23_validierung.jsonl"
BERICHT = HIER / "e23_validierung.json"
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
STICH = 30


def wilson(treffer: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = treffer / n
    nenner = 1 + z * z / n
    mitte = (p + z * z / (2 * n)) / nenner
    rand = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / nenner
    return (round(max(0.0, mitte - rand), 4), round(min(1.0, mitte + rand), 4))


def stichprobe(zeilen: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    voll = [z for z in zeilen if z["klasse"].startswith(("A_", "B_"))]
    arm = [z for z in zeilen if z["klasse"] == "C_arm_fehlt"]
    typkritisch = [z for z in voll if (z.get("ort") or {}).get("art") == "zelle_falsche_position"]
    aus: List[Dict[str, Any]] = []
    for name, gruppe, n in (("vollkette", voll, STICH), ("armproblem", arm, STICH)):
        sortiert = sorted(gruppe, key=lambda z: e22.sha_text(f"E23-V|{z['record_id']}|{z['field']}"))
        for z in sortiert[:n]:
            aus.append({**z, "gruppe": name})
    for z in typkritisch:
        aus.append({**z, "gruppe": "typkritisch"})
    return aus


def zitat(dok: "e23.Dokument", ort: Dict[str, Any]) -> Dict[str, Any]:
    text = dok.text
    if ort.get("art") == "satz":
        satz = ort.get("satz") or ""
        pos = text.find(satz[:60]) if satz else -1
        return {"art": "satz", "stelle": satz[:700],
                "umfeld": text[max(0, pos - 120):pos + 400] if pos >= 0 else satz[:400]}
    tabelle = next((t for t in dok.parsed.tables if t.table_id == ort.get("tabelle")), None)
    if tabelle is None:
        return {"art": "tabelle", "stelle": "", "umfeld": ""}
    kopf = " | ".join(tabelle.header)
    zeile = ""
    if 0 <= ort.get("zeile", -1) < len(tabelle.rows):
        zeile = " | ".join(c.text for c in tabelle.rows[ort["zeile"]])
    return {
        "art": "tabelle", "tabelle": tabelle.table_id,
        "caption": (tabelle.caption or "")[:200], "kopf": kopf[:400], "zeile": zeile[:400],
        "zelle": (ort.get("zelltext") or "")[:120],
        "stelle": f"{kopf} || {zeile}",
        "umfeld": text[max(0, (ort.get("offset") or 0) - 120):(ort.get("offset") or 0) + 300]
        if (ort.get("offset") or -1) >= 0 else "",
    }


DESIGN_RE = re.compile(
    r"\b(randomi[sz]ed|allocated|assigned|divided\s+into|were\s+randomly|grouped)\b", re.I)


def arm_streng(text: str, ziel: str, name: str) -> bool:
    """Voller Armname (oder Kontrollwort beim Comparator), kein Alias-Token."""
    lowered = re.sub(r"\s+", " ", (text or "").lower())
    if name and name.lower() in lowered:
        return True
    return ziel == "comparator" and bool(e22.KONTROLLWORTE.search(text or ""))


def arm_unabhaengig(dok: "e23.Dokument", ort: Dict[str, Any], ziel: str,
                    record: Dict[str, Any], arm_beleg: str) -> Dict[str, Any]:
    """Findet ein unabhaengiger Leser den Arm? Volle Namen, je Satz getrennt.

    Jeder Kandidat (Wertstelle, Audit-Beleg, Design-Satz mit dem Label) wird
    **einzeln** ausgewertet. Ein Design-Satz, der beide Arme nennt, macht nur
    sich selbst mehrdeutig, nicht alle anderen Stellen. Fuer C-Zellen ist das
    die eigentliche Frage: ist der Arm wirklich nicht belegbar oder nur von
    der Audit-Heuristik nicht gefunden?
    """
    context = record.get("context") or {}
    namen = {a: str(context.get(a) or "").strip() for a in ("intervention", "comparator")}
    label = " ".join(x for x in (ort.get("kopf"), ort.get("reihe")) if x).strip()
    kurz = (ort.get("reihe") or ort.get("kopf") or "").strip().lower()[:40]
    kandidaten: List[str] = [label, arm_beleg or ""]
    for _offset, satz in dok.saetze:
        if not DESIGN_RE.search(satz):
            continue
        if kurz and kurz in satz.lower():
            kandidaten.append(satz)
        elif not kurz and re.search(r"\b\d+\b", satz):
            kandidaten.append(satz)
    einzeln = [set(a for a in namen if arm_streng(text, a, namen[a])) for text in kandidaten if text]
    if any(g == {ziel} for g in einzeln):
        return {"art": "unabhaengig_belegt", "arme": [ziel]}
    if any(g > {ziel} for g in einzeln):
        return {"art": "mehrdeutig", "arme": sorted(set().union(*einzeln))}
    return {"art": "", "arme": []}


def arm_alias_treffer(dok: "e23.Dokument", ort: Dict[str, Any], ziel: str,
                      arm_beleg: str) -> bool:
    """Reicht ein Alias/Akronym an Wertstelle oder im Audit-Beleg?"""
    label = " ".join(x for x in (ort.get("kopf"), ort.get("reihe"), ort.get("satz")) if x)
    return ziel in e22.genannte_arme(label + " " + (arm_beleg or ""), dok.aliase,
                                     kopf=ort.get("kopf") or "")


def strenger_check(record: Dict[str, Any], zeile: Dict[str, Any], dok: "e23.Dokument") -> Dict[str, Any]:
    """Unabhaengiger Gegencheck mit dem vollen Armnamen statt Aliasen."""
    ort = zeile.get("ort") or {}
    field, gold, ziel = zeile["field"], zeile["gold"], zeile["arm"]
    art = e22.kind_von(field)
    zitat_daten = zitat(dok, ort)
    probleme: List[str] = []

    stelle = zitat_daten.get("stelle") or ""
    umfeld = zitat_daten.get("umfeld") or ""
    # Wert: Zahl an der zitierten Stelle; das Umfeld zaehlt nur bei Satzzitaten.
    wert_ok = bool(e22.zahlen_funde(stelle + "\n", gold, nur_tabellen=False))
    if not wert_ok and zitat_daten.get("art") == "satz":
        wert_ok = bool(e22.zahlen_funde(umfeld + "\n", gold, nur_tabellen=False))
    if not wert_ok:
        probleme.append("wert_nicht_an_der_stelle")

    arm = arm_unabhaengig(dok, ort, ziel, record, zeile.get("arm_beleg") or "")
    if zeile["klasse"].startswith(("A_", "B_")):
        if arm["art"] == "":
            probleme.append("arm_gar_nicht_belegt" if not arm_alias_treffer(
                dok, ort, ziel, zeile.get("arm_beleg") or "") else "arm_nur_alias")

    zeit_ok = False
    if art == "group_size":
        zeit_ok = True
    else:
        tok = e22.zeit_token(stelle) or e22.zeit_token(umfeld)
        if tok:
            doc_max = dok.dokument_max()
            zeit_ok = doc_max is None or e22.zeit_tage(tok) == doc_max
    if not zeit_ok:
        probleme.append("zeitpunkt_nicht_belegt")

    if zeile["klasse"] == "C_arm_fehlt":
        # Umkehrung: C ist bestaetigt, wenn auch der unabhaengige Weg nichts findet.
        if arm["art"] == "unabhaengig_belegt":
            urteil = "C_widerlegt_arm_doch_belegbar"
        elif arm["art"] == "mehrdeutig":
            urteil = "C_mehrdeutig"
        else:
            urteil = "C_bestaetigt"
    elif not probleme:
        urteil = "bestaetigt"
    elif probleme == ["arm_nur_alias"]:
        urteil = "arm_schwach"
    elif probleme == ["arm_gar_nicht_belegt"]:
        urteil = "arm_unbelegt"
    elif probleme == ["zeitpunkt_nicht_belegt"]:
        urteil = "zeitpunkt_offen"
    elif "wert_nicht_an_der_stelle" in probleme:
        urteil = "wert_widerlegt"
    else:
        urteil = "mehrdeutig"
    return {"urteil": urteil, "probleme": probleme, "zitat": zitat_daten,
            "arm_unabhaengig": arm["art"], "zeitpunkt_vorhanden": bool(dok.hat_zeitpunkt())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pruefen", action="store_true")
    args = ap.parse_args()
    zeilen = [json.loads(z) for z in AUDIT.read_text(encoding="utf-8").splitlines() if z.strip()]
    if args.pruefen:
        daten = [json.loads(z) for z in STICHPROBE.read_text(encoding="utf-8").splitlines() if z.strip()]
        bericht = {
            "pruefungen": {
                "stichprobe_vollstaendig": len(daten) >= 2 * STICH,
                "alle_typkritischen": sum(1 for z in daten if z["gruppe"] == "typkritisch") == 56,
                "jedes_urteil": all(z.get("urteil") for z in daten),
                "keine_cjk": not CJK.search(STICHPROBE.read_text(encoding="utf-8")),
                "audit_unveraendert": e22.sha256_datei(AUDIT) ==
                json.loads(BERICHT.read_text(encoding="utf-8"))["audit_sha256"],
            }
        }
        bericht["bestanden"] = all(bericht["pruefungen"].values())
        (HIER / "e23_validierung_pruefung.json").write_text(
            json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(bericht, ensure_ascii=False, indent=1))
        return 0

    records = {str(r["record_id"]): r for r in e22.lade_records()}
    aus: List[Dict[str, Any]] = []
    for fall in stichprobe(zeilen):
        record = records[fall["record_id"]]
        dok = e23.Dokument(record)
        check = strenger_check(record, fall, dok)
        aus.append({
            "gruppe": fall["gruppe"],
            "record_id": fall["record_id"],
            "dokument_id": fall["dokument_id"],
            "field": fall["field"],
            "arm": fall["arm"],
            "kind": fall["kind"],
            "gold": fall["gold"],
            "audit_klasse": fall["klasse"],
            "audit_arm_art": fall["arm_art"],
            "audit_zeit_art": fall["zeit_art"],
            "urteil": check["urteil"],
            "probleme": check["probleme"],
            "arm_unabhaengig": check["arm_unabhaengig"],
            "arm_beleg": fall.get("arm_beleg") or "",
            "wert_typ_ok": fall.get("wert_typ_ok"),
            "zitat": check["zitat"],
        })
    with STICHPROBE.open("w", encoding="utf-8") as fh:
        for zeile in aus:
            fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")

    def quote(gruppe: str) -> Dict[str, Any]:
        teil = [z for z in aus if z["gruppe"] == gruppe]
        zaehl = Counter(z["urteil"] for z in teil)
        gut = "C_bestaetigt" if gruppe == "armproblem" else "bestaetigt"
        return {
            "faelle": len(teil),
            "bestaetigt": zaehl.get(gut, 0),
            "urteile": dict(sorted(zaehl.items())),
            "quote": round(zaehl.get(gut, 0) / len(teil), 4) if teil else 0.0,
            "konfidenz_95": list(wilson(zaehl.get(gut, 0), len(teil))),
        }

    ergebnis = {
        "stichprobe": STICH,
        "gruppen": {g: quote(g) for g in ("vollkette", "armproblem", "typkritisch")},
        "urteile_gesamt": dict(sorted(Counter(z["urteil"] for z in aus).items())),
        "probleme_gesamt": dict(sorted(Counter(
            p for z in aus for p in z["probleme"]).items())),
        "audit_sha256": e22.sha256_datei(AUDIT),
        "sha256": e22.sha_json(aus),
        "datei": str(STICHPROBE),
        "hinweis": "Strenger Gegencheck: voller Armname statt Alias, Zahl an der "
                   "zitierten Stelle, Zeitpunkt dokumentweit letzter oder Allokation.",
    }
    BERICHT.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ergebnis["gruppen"], ensure_ascii=False, indent=1))
    print(json.dumps(ergebnis["urteile_gesamt"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
