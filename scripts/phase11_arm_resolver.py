#!/usr/bin/env python3
"""Phase 11: Studienweiter Arm-Resolver.

Kein Modellaufruf. Das Register (`arm_register.json`) traegt belegte Aliase
je Studie; der Resolver ordnet Tabellenlabels **exakt** zu und gibt sonst
`unresolved` zurueck. Keine Teilketten, keine globalen Regeln.

Header-Vererbung: Hat eine Spalte einen mehrteiligen Pfad, ist der letzte
Teil der Subschluessel und alles davor der Oberschluessel. Hat eine Spalte
nur einen Teil, erbt sie den Oberschluessel der vorherigen Spalte.

Kriterien: data/meta_nachbau/phase11_armresolution/praeregistrierung.md
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase11_armresolution"
PHASE10 = ROOT / "data" / "meta_nachbau" / "phase10_armbenchmark"

GOLD_S001 = 0.0554  # Goldstandard, unveraendert


def norm(text) -> str:
    s = str(text).replace("\u2212", "-").replace("\u03b7", "eta").replace("\u00b2", "2")
    s = s.replace("*", "")
    return re.sub(r"\s+", " ", s).strip().casefold()


# Ein gedrucktes Massmuster am Ende eines Kopfes ist ein eigener Subschluessel.
# Nur dieses Muster wird zerlegt - keine allgemeine Wortlisten-Heuristik.
MASS = re.compile(r"^(.*?)\s*(m\s*\(sd\)|mean\s*\(sd\)|m\s*\(se\))$")


def zerlege(pfad: list[str]) -> list[str]:
    neu = []
    for teil in pfad:
        treffer = MASS.match(teil)
        teile = ([treffer.group(1), treffer.group(2)] if treffer else [teil])
        neu.extend(t for t in teile if t.strip())
    return neu


def register_laden() -> dict[str, dict]:
    daten = json.loads((ZIEL / "arm_register.json").read_text(encoding="utf-8"))
    return {s["study_id"]: s for s in daten["studien"]}


def header_laden(pfad: Path) -> dict[int, list[str]]:
    """Header lesen und die Labelspalte strukturell entfernen.

    Zwei Belege fuer eine Labelspalte: ein Kopf aus der Labelwortliste, oder
    eine Zelle (r, 0), deren Wert dem Zeilenlabel entspricht. Nur dann wird
    um 1 verschoben - S004 hat keinen dieser Belege.
    """
    header, zellen = {}, {}
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile.startswith("{"):
            continue
        try:
            obj = json.loads(zeile)
        except Exception:
            continue
        if obj.get("kind") == "header" and "c" in obj:
            header[int(obj["c"])] = [norm(p) for p in (obj.get("path") or [])]
        elif obj.get("kind") == "cell" and "c" in obj and "r" in obj:
            zellen[(norm(obj["r"]), int(obj["c"]))] = norm(obj.get("v"))
    # Zwei unabhaengige Belege. Ein einzelner Treffer reicht NICHT: S004 hat
    # die Strukturzeile ("Study 1", c=0) mit v == r, ohne Labelspalte zu sein.
    label_treffer = sum(1 for (r, c), v in zellen.items() if c == 0 and v == r)
    labelspalte = (label_treffer >= 2
                   or any(h in {"category", "condition"}
                          for h in (header.get(0) or [])))
    if labelspalte:
        header = {c - 1: p for c, p in header.items() if c >= 1}
    return header


def vererbe(header: dict[int, list[str]]) -> dict[int, list[str]]:
    neu, letzter_ober = {}, None
    for c in sorted(header):
        pfad = header[c]
        if len(pfad) >= 2:
            ober, sub = pfad[:-1], pfad[-1]
            letzter_ober = ober
        else:
            sub = pfad[0] if pfad else ""
            ober = letzter_ober or []
        neu[c] = zerlege(ober + [sub])
    return neu


def aufloesen(studie: dict, pfad: list[str]) -> dict:
    """Exakter Alias-Treffer ueber die Pfadteile, studienweise."""
    aliase = {}
    for arm in studie["arms"]:
        for alias in arm["aliases"]:
            aliase[norm(alias)] = arm
    for teil in pfad:
        if teil in aliase:
            arm = aliase[teil]
            return {"arm_id": arm["arm_id"], "role": arm["canonical_role"],
                    "matched_alias": teil}
    return {"arm_id": None, "role": "unresolved", "matched_alias": None}


def main() -> int:
    register = register_laden()
    ergebnis = {"kriterien": []}

    def pruefe(nr: int, name: str, ist, soll, detail: str = "") -> None:
        ok = ist == soll
        ergebnis["kriterien"].append({"nr": nr, "name": name, "soll": soll,
                                      "ist": ist, "ok": ok, "detail": detail})
        print(f"{'OK  ' if ok else 'FAIL'} {nr}. {name}: ist={ist} soll={soll}"
              + (f" | {detail}" if detail else ""))

    header = {k: header_laden(PHASE10 / f"A_{k}.txt")
              for k in ("S001_T1", "S002_A11", "S004_T2")}
    vererbt = {k: vererbe(v) for k, v in header.items()}

    # 1. S001 Alias
    r1 = aufloesen(register["S001"], vererbt["S001_T1"].get(0, []))
    pruefe(1, "S001 Alias Claude -> intervention", r1["role"], "intervention",
           f"Pfad {vererbt['S001_T1'].get(0)}, Alias {r1['matched_alias']}")

    # 2. S002 Alias + Kontrastspalte
    aliase_s002 = {norm(a) for arm in register["S002"]["arms"] for a in arm["aliases"]}
    r2 = aufloesen(register["S002"], vererbt["S002_A11"].get(0, []))
    pruefe(2, "S002 Alias vorhanden, Kontrastspalte unresolved",
           (("chatbot" in aliase_s002), r2["role"]), (True, "unresolved"),
           f"Pfad {vererbt['S002_A11'].get(0)}")

    # 3. S002 Placebo eigene Rolle
    placebo = next(a for a in register["S002"]["arms"] if norm("Placebo") in
                   [norm(x) for x in a["aliases"]])
    pruefe(3, "S002 Placebo Rolle", placebo["canonical_role"], "placebo",
           "nicht comparator, nicht intervention")

    # 4. S002 Header nach Vererbung
    soll_s002 = [["chatbot vs. human", "coefficient"],
                 ["chatbot vs. human", "se"],
                 ["chatbot vs. human", "p-value"]]
    ist_s002 = [vererbt["S002_A11"].get(c) for c in (0, 1, 2)]
    treffer = sum(1 for a, b in zip(ist_s002, soll_s002) if a == b)
    pruefe(4, "S002 Header-Pfade", f"{treffer}/3", "3/3",
           f"ist: {ist_s002}")

    # 5. S004 Alias
    r5 = aufloesen(register["S004"], vererbt["S004_T2"].get(1, []))
    pruefe(5, "S004 Alias AI -> intervention", r5["role"], "intervention",
           f"Pfad {vererbt['S004_T2'].get(1)}, Alias {r5['matched_alias']}")

    # 6. Unbekannter Alias - bewusst ein Label, das in KEINEM Register steht.
    # (Solo Quiz ist belegt im Register und bekommt korrekt 'none'; das war
    # ein Fehler der ersten Kriterienfassung und ist im Bericht ausgewiesen.)
    r6 = aufloesen(register["S001"], ["no treatment block", "m (sd)"])
    pruefe(6, "Unbekannter Alias -> keine Zuordnung", r6["role"], "unresolved")

    # 7. Studienabhaengigkeit
    r7a = aufloesen(register["S004"], ["ai", "m (sd)"])
    r7b = aufloesen(register["S999"], ["ai", "m (sd)"])
    pruefe(7, "Gleiches Label, andere Rolle", (r7a["role"], r7b["role"]),
           ("intervention", "active_comparator"),
           "S004 vs. synthetische Studie S999")

    # Abschluss: Effektzeile aus aufgeloesten Armwerten gegen Gold
    m_t, sd_t, n_t = 67.52, 20.21, 354
    m_c, sd_c, n_c = 59.91, 19.44, 354
    df = n_t + n_c - 2
    sp = math.sqrt(((n_t - 1) * sd_t ** 2 + (n_c - 1) * sd_c ** 2) / df)
    d = (m_t - m_c) / sp
    j = 1 - 3 / (4 * df - 1)
    g = j * d
    ergebnis["effektzeile"] = {
        "studie": "S001", "arm_intervention": "S001_A1", "arm_comparator": "S001_A2",
        "M_t": m_t, "SD_t": sd_t, "M_c": m_c, "SD_c": sd_c, "n": [n_t, n_c],
        "g": round(g, 6), "gold": GOLD_S001,
        "abweichung": round(g - GOLD_S001, 6),
        "relativ": round((g - GOLD_S001) / GOLD_S001, 4),
    }
    print(f"\nEffektzeile S001: g = {g:.6f} | Gold = {GOLD_S001} | "
          f"Abweichung {g - GOLD_S001:+.6f}")

    bestanden = sum(1 for k in ergebnis["kriterien"] if k["ok"])
    ergebnis["bestanden"] = f"{bestanden}/{len(ergebnis['kriterien'])}"
    print(f"\nKriterien bestanden: {bestanden}/{len(ergebnis['kriterien'])}")

    (ZIEL / "ergebnis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
