#!/usr/bin/env python3
"""Phase 10: Auswertung - strikt (praeregistriert) und aequivalent.

Die strikte Zahl folgt der Praeregistrierung woertlich. Sie ist bei Stufe A
fast ueberall 0, weil das Modell die Labelspalte als Spalte 0 mitzaehlt und
die Caption als oberste Pfadebene mitschreibt. Beides ist Konvention, kein
Lesefehler.

Die zweite Zahl ist deshalb eine **aequivalente** Auswertung mit drei
offengelegten Regeln:

1. Spaltenindex: `c-1`, weil die Labelspalte mitgezaehlt wurde.
2. Header: die Soll-Komponenten muessen in Reihenfolge als Teilketten im
   Ist-Pfad vorkommen. Das deckt Caption-Ebene und zusammengezogene
   Kopfstrings ab, ohne die Reihenfolge zu ignorieren.
3. Stufe B: verglichen wird der `canonical_arm` je Bedingung, nicht der
   Labeltext (das Modell schreibt "LLM Persuasion" statt "Claude").

Beide Zahlen werden berichtet. Die zweite ersetzt die erste nicht.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase10_armbenchmark"

# Soll-Bedingung -> Synonyme (Teilkette, Kleinschreibung), in Prioritaetsfolge
SYNONYME = {
    ("S001", "Claude"): ["llm", "claude"],
    ("S001", "Human"): ["human"],
    ("S002", "Chatbot"): ["ai chatbot"],
    ("S002", "Human"): ["human persuasion", "human"],
    ("S002", "Placebo"): ["placebo"],
    ("S004", "AI"): ["chatgpt", " ai "],
    ("S004", "Human"): ["human"],
}


def norm(text) -> str:
    s = str(text).replace("\u2212", "-").replace("\u03b7", "eta").replace("\u00b2", "2")
    s = s.replace("*", "")
    return re.sub(r"\s+", " ", s).strip().casefold()


def pfad_aequivalent(soll: list[str], ist: list[str]) -> bool:
    """Soll-Komponenten in Reihenfolge als Teilketten im Ist-Pfad.

    Mehrere Soll-Teile duerfen in EINEM Ist-Element stecken (S002: das Modell
    zieht "Chatbot vs. Human" und "Coefficient" zu einem String zusammen).
    """
    ist_str = " | ".join(norm(p) for p in ist)
    position = 0
    for teil in soll:
        idx = ist_str.find(norm(teil), position)
        if idx < 0:
            return False
        position = idx + len(norm(teil))
    return True


def hat_labelspalte(header: dict[int, list[str]],
                    zellen: dict[tuple[str, int], str]) -> bool:
    """Strukturelle Erkennung, ob c=0 die Zeilenlabel-Spalte ist.

    Zwei unabhaengige Belege: eine Zelle (r, 0), deren Wert dem Zeilenlabel
    entspricht, oder ein Kopf aus der Labelwortliste. S004 hat keinen der
    beiden - dort beginnt c=0 bereits bei der ersten Datenspalte.
    """
    if any(c == 0 and v == r for (r, c), v in zellen.items()):
        return True
    return any(h in {"category", "condition", "outcome", "outcome_var"}
               for h in (header.get(0) or []))


def jsonl(pfad: Path) -> list[dict]:
    zeilen = []
    for z in pfad.read_text(encoding="utf-8").splitlines():
        z = z.strip()
        if z.startswith("{"):
            try:
                zeilen.append(json.loads(z))
            except Exception:
                pass
    return zeilen


def stufe_a(fall: dict, zeilen: list[dict], mapping: dict[str, str]) -> dict:
    header, zellen = {}, {}
    for z in zeilen:
        if z.get("kind") == "header" and "c" in z:
            header[int(z["c"])] = [norm(p) for p in (z.get("path") or [])]
        elif z.get("kind") == "cell" and "c" in z and "r" in z:
            zellen[(norm(z["r"]), int(z["c"]))] = norm(z.get("v"))
    versatz = hat_labelspalte(header, zellen)
    header_off = ({c - 1: p for c, p in header.items() if c >= 1}
                  if versatz else dict(header))
    zellen_off = ({(r, c - 1): v for (r, c), v in zellen.items() if c >= 1}
                  if versatz else dict(zellen))

    spalten = {s["c"]: s for s in fall["spalten"]}
    strikt_header = sum(1 for c, s in spalten.items()
                        if header.get(c) == [norm(p) for p in s["path"]]
                        and header.get(c) != [])
    aequiv_header = sum(1 for c, s in spalten.items()
                        if c in header_off
                        and pfad_aequivalent(s["path"], header_off[c]))

    soll_zellen = {(norm(zi["r"]), c): norm(v)
                   for zi in fall["zeilen"] for c, v in enumerate(zi["v"])}
    strikt_zellen = sum(1 for k in soll_zellen if zellen.get(k) == soll_zellen[k])
    aequiv_zellen = sum(1 for k in soll_zellen if zellen_off.get(k) == soll_zellen[k])

    arm_ok = umkehr = abst_ok = abst_soll = 0
    details = []
    for c, s in spalten.items():
        pfad = header_off.get(c) or []
        ist_arm = next((mapping[p] for p in pfad if p in mapping), None)
        if s["arm"] is None:
            abst_soll += 1
            abst_ok += ist_arm is None
        elif ist_arm == s["arm"]:
            arm_ok += 1
        elif {ist_arm, s["arm"]} == {"intervention", "comparator"}:
            umkehr += 1
        details.append({"c": c, "soll": s["arm"], "ist": ist_arm, "pfad": pfad})
    arm_soll = sum(1 for s in spalten.values() if s["arm"] is not None)
    return {
        "labelspalte_erkannt": versatz,
        "header_strikt": f"{strikt_header}/{len(spalten)}",
        "header_aequivalent": f"{aequiv_header}/{len(spalten)}",
        "zellen_strikt": f"{strikt_zellen}/{len(soll_zellen)}",
        "zellen_aequivalent": f"{aequiv_zellen}/{len(soll_zellen)}",
        "arm_richtig": f"{arm_ok}/{arm_soll}",
        "umkehr": umkehr,
        "abstention": f"{abst_ok}/{abst_soll}",
        "details": details,
    }


def stufe_b(studie: dict, zeilen: list[dict]) -> dict:
    ergebnis = []
    for soll in studie["arme"]:
        key = (studie["studie"], soll["label"])
        syn = SYNONYME.get(key, [norm(soll["label"])])
        treffer = None
        for s in syn:
            treffer = next((z for z in zeilen if s in norm(z.get("label"))), None)
            if treffer:
                break
        ist = norm(treffer.get("canonical_arm")) if treffer else None
        ergebnis.append({"bedingung": soll["label"], "soll": soll["arm"],
                         "ist": ist, "label_ist": treffer.get("label") if treffer else None,
                         "richtig": ist == soll["arm"]})
    richtig = sum(1 for e in ergebnis if e["richtig"])
    return {"richtig": f"{richtig}/{len(ergebnis)}", "details": ergebnis}


def main() -> int:
    plan = json.loads((ZIEL / "soll.json").read_text(encoding="utf-8"))
    ergebnis = {"stufe_b": [], "stufe_a": []}

    mapping: dict[str, str] = {}
    for studie in plan["stufe_b"]:
        pfad = ZIEL / f"B_{studie['studie']}.txt"
        if not pfad.exists():
            continue
        b = stufe_b(studie, jsonl(pfad))
        ergebnis["stufe_b"].append({"studie": studie["studie"], **b})
        for d in b["details"]:
            if d["label_ist"]:
                mapping[norm(d["label_ist"])] = d["ist"]
        print(f"Stufe B {studie['studie']}: {b['richtig']}")
        for d in b["details"]:
            marke = "ok" if d["richtig"] else "FEHLER"
            print(f"   {d['bedingung']:<10} soll {d['soll']:<12} ist {d['ist']:<12} "
                  f"[{d['label_ist']}] {marke}")

    for fall in plan["stufe_a"]:
        pfad = ZIEL / f"A_{fall['id']}.txt"
        if not pfad.exists():
            continue
        a = stufe_a(fall, jsonl(pfad), mapping)
        ergebnis["stufe_a"].append({"id": fall["id"], **a})
        print(f"Stufe A {fall['id']}: Header strikt {a['header_strikt']} / "
              f"aequivalent {a['header_aequivalent']} | Zellen {a['zellen_strikt']} / "
              f"{a['zellen_aequivalent']} | Arm {a['arm_richtig']} "
              f"(Umkehr {a['umkehr']}) | Abstention {a['abstention']}")

    (ZIEL / "auswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
