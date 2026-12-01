#!/usr/bin/env python3
"""Phase 24: Regressionstests fuer die atomare Tabellenrekonstruktion.

Geprueft wird nicht, ob ein Modell besser liest, sondern ob die Architektur
Zeile, Arm und n auseinanderhalten kann. S001 und S004 sind die bekannten
Fehlerfaelle aus Phase 23.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase24_kern import (PHASE23, TABELLEN, lade_n_quellen,  # noqa: E402
                          ordne_kandidaten, rekonstruiere, zellen)


def k(feld, wert, spalte, zeile="Policy Support", herkunft="berichtet"):
    return {"id": f"T#{feld}", "effekt": "T", "feld": feld, "wert": wert,
            "einheit": "1-5", "tabelle": "Table 2", "zeile": zeile,
            "spalte": spalte, "zeitpunkt": "post", "herkunft": herkunft}


def fall(name, ok, detail):
    return {"fall": name, "bestanden": bool(ok), "detail": detail}


def main() -> int:
    d = json.loads(PHASE23.read_text(encoding="utf-8"))
    faelle = []

    # T1: Jede Zeile ist eine atomare Zelle; M und SD kommen nur zusammen.
    faelle.append(fall(
        "T1 atomare Zellen",
        len(zellen("S001/R001")) == 6 and len(zellen("S004/R001")) == 18
        and all({"zeile", "arm", "M", "SD", "beleg"} <= set(z)
                for z in zellen("S004/R001")),
        {"S001": len(zellen("S001/R001")), "S004": len(zellen("S004/R001"))}))

    # T2: Die S004-B-Kandidaten werden nicht ueber ihre Labels, sondern ueber
    # das M/SD-Paar zugeordnet.
    b = d["effekte"]["S004/R001"]["B"]["kandidaten"]
    zu = ordne_kandidaten("S004/R001", b)
    status = {p["rolle"]: p["status"] for p in zu["paare"]}
    faelle.append(fall(
                "T2 S004/B Rollen- und Zielarmkonflikt",
        status == {"treatment": "ok", "control": "zeile_und_arm_konflikt"}
        and len(zu["n"]) == 2 and all(n["status"] == "n_verworfen" for n in zu["n"]),
        {"paare": status, "n": [n["status"] for n in zu["n"]]}))

    r = rekonstruiere("S004/R001", b)
    faelle.append(fall(
        "T3 S004/B wird abgelehnt",
        r["entscheidung"] == "abgelehnt"
        and "treatment: falscher Arm" in r["gruende"]
        and "control: zeile_und_arm_konflikt" in r["gruende"]
        and any(g.startswith("n:") for g in r["gruende"]),
        {"gruende": r["gruende"]}))

    # T4: S001 liest die Mittelwerte/SDs richtig, hat aber kein Tabellen-n.
    a = d["effekte"]["S001/R001"]["A"]["kandidaten"]
    zu_a = ordne_kandidaten("S001/R001", a)
    ra = rekonstruiere("S001/R001", a)
    faelle.append(fall(
        "T4 S001 Zeile ok, n offen",
        all(p["status"] == "ok" for p in zu_a["paare"])
        and len(zu_a["n"]) == 2
        and ra["entscheidung"] == "abgelehnt"
        and ra["zeilen_status"] == "ok" and ra["spalten_status"] == "ok"
        and ra["n_status"] == "widerspruch",
        {"paare": [p["status"] for p in zu_a["paare"]],
         "zeilen": ra["zeilen_status"], "spalten": ra["spalten_status"],
         "n": ra["n_status"]}))

    # T5: Ein synthetisch vollstaendiges S004-Paar besteht Zeile und Arm,
    # scheitert aber weiter am nicht belegten n. Kein Gold-n wird eingesetzt.
    synt = [
        k("M_treatment", 4.17, "AI M (SD)"),
        k("SD_treatment", 0.62, "AI M (SD)"),
        k("M_control", 4.21, "Human M (SD)"),
        k("SD_control", 0.51, "Human M (SD)"),
    ]
    zs = ordne_kandidaten("S004/R001", synt)
    rs = rekonstruiere("S004/R001", synt)
    faelle.append(fall(
        "T5 synthetische Zielzeile, n fehlt",
        all(p["status"] == "ok" for p in zs["paare"])
        and rs["zeilen_status"] == "ok" and rs["spalten_status"] == "ok"
        and rs["entscheidung"] == "abgelehnt" and rs["effekt"] is None,
        {"paare": [p["status"] for p in zs["paare"]],
         "zeilen": rs["zeilen_status"], "spalten": rs["spalten_status"],
         "gruende": rs["gruende"]}))

    # T6: Ein extern belegtes n mit klarer Testprovenienz wird verwendet.
    n_test = {"zustand": "belegt", "wert": 100, "art": "test",
              "beleg": "synthetisch T6, kein Goldwert"}
    r9 = rekonstruiere("S004/R001", synt, n_daten=n_test)
    faelle.append(fall(
        "T6 belegtes n konstruiert den Effekt",
        r9["entscheidung"] == "freigegeben" and r9["effekt"] is not None
        and abs(r9["effekt"]["M_diff"] + 0.04) < 1e-9,
        {"entscheidung": r9["entscheidung"], "effekt": r9["effekt"]}))

    # T7: `belegt` ohne Belegstelle ist kein Nachweis.
    n_kaputt = {"zustand": "belegt", "wert": 100, "art": "", "beleg": ""}
    r10 = rekonstruiere("S004/R001", synt, n_daten=n_kaputt)
    faelle.append(fall(
        "T7 belegt ohne Belegstelle wird abgelehnt",
        r10["entscheidung"] == "abgelehnt"
        and "n: belegt ohne Belegstelle" in r10["gruende"],
        {"gruende": r10["gruende"]}))

    # T8: Zwei M-Kandidaten für denselben Arm sind mehrdeutig, nicht wählbar.
    doppelt = [
        k("M_treatment", 4.17, "AI M (SD)"),
        k("M_treatment", 3.98, "AI M (SD)"),
        k("SD_treatment", 0.62, "AI M (SD)"),
        k("M_control", 4.21, "Human M (SD)"),
        k("SD_control", 0.51, "Human M (SD)"),
    ]
    zd = ordne_kandidaten("S004/R001", doppelt)
    rd = rekonstruiere("S004/R001", doppelt)
    faelle.append(fall(
        "T8 doppeltes M wird mehrdeutig",
        any(p["status"] == "mehrdeutig" for p in zd["paare"])
        and rd["entscheidung"] == "abgelehnt"
        and any("mehrdeutig" in g for g in rd["gruende"]),
        {"paare": [p["status"] for p in zd["paare"]],
         "gruende": rd["gruende"]}))

    # T9: Die Spaltenreihenfolge ist Human, AI; das Gold bestaetigt die
    # Armwerte. Die haeufig invertierte Annahme wird ausgeschlossen.
    ps = TABELLEN["S004/R001"]["zeilen"]["Policy Support"]
    faelle.append(fall(
        "T9 Policy-Support-Arme",
        ps["Human"]["M"] == 4.21 and ps["Human"]["SD"] == 0.51
        and ps["AI"]["M"] == 4.17 and ps["AI"]["SD"] == 0.62,
        {"Human": ps["Human"], "AI": ps["AI"]}))

    # T10: 354/174 sind keine Zielwerte im Code; n hat nur eine Quelle.
    src = Path(__file__).with_name("phase24_kern.py").read_text(encoding="utf-8")
    nq = lade_n_quellen()
    faelle.append(fall(
        "T10 kein Gold-n im Code",
        "354" not in src and "174" not in src
        and all(v["zustand"] == "widerspruch" and v["wert"] is None
                for v in nq.values()),
        {"n": {i: v["zustand"] for i, v in nq.items()}}))

    # T11: Phase 23 bleibt unangetastet und wird nur gelesen.
    klassen = {i: [e[seite]["klasse"] for seite in ("A", "B")]
               for i, e in d["effekte"].items()}
    faelle.append(fall(
        "T11 Phase 23 unveraendert",
        d.get("status") == "abgeschlossen" and d.get("versuche") == 8
        and all(v == [4, 4] for v in klassen.values()),
        {"status": d.get("status"), "versuche": d.get("versuche"),
         "klassen": klassen}))

    bestanden = sum(1 for f in faelle if f["bestanden"])
    out = {"phase": 24, "faelle": len(faelle), "bestanden": bestanden,
           "fehlgeschlagen": len(faelle) - bestanden, "ergebnisse": faelle}
    ziel = Path("data/meta_nachbau/phase24_rekonstruktion")
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / "tests.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    for f in faelle:
        print(f"{'bestanden' if f['bestanden'] else 'FEHLER':<10} {f['fall']}")
    print(f"\n{bestanden}/{len(faelle)} bestanden")
    return 0 if bestanden == len(faelle) else 1


if __name__ == "__main__":
    raise SystemExit(main())
