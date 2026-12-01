#!/usr/bin/env python3
"""Phase 24A: Regressionstests fuer den Layout-Parser.

Die Tests pruefen die Architektur an den Original-PDFs und an synthetischen
Zeilen. Der synthetische Teil ersetzt die Evaluation an den PDFs nicht; beide
werden getrennt berichtet. Keine Modellaufrufe, kein Netzzugriff.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import phase24a_parser as p  # noqa: E402
from pypdf import PdfReader  # noqa: E402

ZIEL = ROOT / "data/meta_nachbau/phase24a_rekonstruktion"
REK = ZIEL / "rekonstruktion.json"
MET = ZIEL / "metriken.json"


def lade() -> dict:
    if not REK.exists():
        p.main()
    return json.loads(REK.read_text(encoding="utf-8"))


def tab(d: dict, kennung: str) -> dict | None:
    for t in d["tabellen"]:
        if p.re.sub(r"/TS(\d+)$", r"/S\1", t["id"]) == kennung:
            return t
    return None


def fall(name: str, ok: bool, detail) -> dict:
    return {"fall": name, "bestanden": bool(ok), "detail": detail}


def zeile(d: dict, tid: str, study, label: str) -> dict | None:
    t = tab(d, tid)
    if not t:
        return None
    for z in t["zeilen"]:
        if z["study"] == study and p.norm(z["label"]) == p.norm(label):
            return z
    return None


def page_line(pdf: str, seite: int, y: float) -> dict | None:
    r = PdfReader(str(p.PDFS[pdf]))
    for z in p._zeilen(p._seiten_runs(r.pages[seite - 1])):
        if abs(z["y"] - y) < 1.5:
            return z
    return None


def main() -> int:
    d = lade()
    faelle: list[dict] = []

    # A1: Tabelleninventar
    soll = {"S001/T1": 7, "S001/T2": 9, "S001/T3": 17, "S001/S1": 38,
            "S001/S2": 43, "S004/T1": 5, "S004/T2": 7, "S004/T3": 11}
    ist = {p.re.sub(r"/TS(\d+)$", r"/S\1", t["id"]): t["seite"] for t in d["tabellen"]}
    faelle.append(fall("A1 Tabelleninventar", ist == soll,
                       {"ist": ist, "soll": soll}))

    # A2: Studienblöcke und Zeilenzahl S004/T2
    t2 = tab(d, "S004/T2")
    pro_studie = {s: sum(1 for z in t2["zeilen"] if z["study"] == s)
                  for s in ("1", "2", "3")}
    faelle.append(fall("A2 Studienblöcke S004/T2",
                       t2["studien"] == ["1", "2", "3"]
                       and pro_studie == {"1": 5, "2": 9, "3": 8},
                       {"studien": t2["studien"], "zeilen": pro_studie}))

    # A3: Zielzeile S001/T1 Overall
    z = zeile(d, "S001/T1", None, "Overall")
    ms = {c["arm"]: (c["M"], c["SD"]) for c in z["zellen"] if c["typ"] == "m_sd"}
    faelle.append(fall("A3 S001 Overall",
                       ms == {"Claude": (67.52, 20.21), "Human": (59.91, 19.44)},
                       ms))

    # A4: Zielzeile S004/T2 Study 2 Policy Support, Faktor Message Source
    z = zeile(d, "S004/T2", "2", "Policy Support")
    ms = {(c["faktor"], c["arm"]): (c["M"], c["SD"])
          for c in z["zellen"] if c["typ"] == "m_sd"}
    faelle.append(fall(
        "A4 Policy Support, Faktor Message Source",
        ms.get(("Message Source", "Human")) == (4.21, 0.51)
        and ms.get(("Message Source", "AI")) == (4.17, 0.62),
        {f"{k[0]}/{k[1]}": v for k, v in ms.items()}))

    # A5: Arm allein ist mehrdeutig; der Faktor trennt die Zellen.
    human = [c for c in z["zellen"] if c["typ"] == "m_sd" and c["arm"] == "Human"]
    faelle.append(fall(
        "A5 Faktor trennt gleiche Armnamen",
        len(human) == 2 and {(c["M"], c["SD"]) for c in human}
        == {(4.21, 0.51), (4.22, 0.53)},
        [(c["faktor"], c["M"], c["SD"]) for c in human]))

    # A6: n-Spalte S001/T2
    t = tab(d, "S001/T2")
    ns = [(n["zeile"], n["wert"]) for n in d["n_zeilen"] if n["tabelle"] == "S001/T2"]
    faelle.append(fall(
        "A6 n-Spalte S001/T2",
        [v for _, v in ns] == [180, 354, 353, 354, 353],
        ns))

    # A7: n-Identität: Tabelle 1 hat keine n-Spalte, Tabelle 2 ist einander
    # Outcome; S1 zählt Meldungen.
    t1 = tab(d, "S001/T1")
    ts1 = tab(d, "S001/S1")
    faelle.append(fall(
        "A7 n nur aus derselben Tabelle",
        not any(s["typ"] == "n" for s in t1["spalten"])
        and all(n["tabelle"] != "S001/T1" for n in d["n_zeilen"])
        and sorted(n["wert"] for n in d["n_zeilen"]
                   if n["tabelle"].endswith("TS1")) == [351, 353, 374]
        and "Repetitious" in ts1["caption"],
        {"t1_n_spalten": [s["typ"] for s in t1["spalten"]],
         "ts1_caption": ts1["caption"]}))

    # A8: T2 und T3 tragen dieselben M/SD; das wird ausgewiesen.
    def sig(t):
        return [tuple((c["arm"], c["M"], c["SD"]) for c in z["zellen"]
                      if c["typ"] == "m_sd") for z in t["zeilen"]]
    a, b = sig(tab(d, "S004/T2")), sig(tab(d, "S004/T3"))
    faelle.append(fall(
        "A8 doppelte M/SD über T2/T3",
        a == b and sum(len(x) for x in a) == 88,
        {"zeilen": len(a), "msd_zellen": sum(len(x) for x in a)}))

    # A9: Idempotenz: zweimaliges Lesen derselben Zeile ändert nichts.
    z = page_line("S004", 7, 447.36)
    vorher = [r["text"] for r in z["runs"]]
    erst = p._label_runs(z)
    zweit = p._label_runs(z)
    faelle.append(fall(
        "A9 Idempotenz der Zeilenlektüre",
        [r["text"] for r in erst[0] + erst[1]] == [r["text"] for r in zweit[0] + zweit[1]]
        and [r["text"] for r in z["runs"]] == vorher,
        {"label": [r["text"] for r in erst[0]], "zahlen": len(erst[1])}))

    # A10: Sterne sind kein Zellende.
    faelle.append(fall(
        "A10 Signifikanzsterne",
        p.kern("15.57***") == "15.57"
        and p.ist_zahlrun({"text": "15.57***"})
        and p.kern("4.79*") == "4.79",
        {"kern": p.kern("15.57***")}))

    # A11: Zellhälften werden zusammengeführt.
    z = page_line("S004", 7, 447.36)
    _, zahlen = p._label_runs(z)
    faelle.append(fall(
        "A11 M/SD-Zellhälften",
        any(x["text"] == "2.44 (0.82)" for x in zahlen) and len(zahlen) == 10,
        [x["text"] for x in zahlen]))

    # A12: Ganzzeilenrun wird rechtsbasiert zerlegt.
    rest, zellen = p._zellen_von_rechts("Word Count 69.87 51.07 14.18")
    faelle.append(fall(
        "A12 Ganzzeilenrun",
        rest == "Word Count" and zellen == ["69.87", "51.07", "14.18"],
        {"rest": rest, "zellen": zellen}))

    # A13: Eine Zeile aus Gedankenstrichen ist keine Datenzeile.
    z = page_line("S004", 7, 307.92)
    faelle.append(fall(
        "A13 Gedankenstrich ist kein Datenanfang",
        p._label_runs(z)[1] == [],
        [r["text"] for r in z["runs"]]))

    # A14: Jede Zelle hat eine Textlayerstelle.
    alle = [c for t in d["tabellen"] for z in t["zeilen"] for c in z["zellen"]]
    def belegt(c):
        return (c.get("seite") is not None and c.get("y") is not None
                and bool(c.get("rohtext"))
                and (c.get("x") is not None
                     or (c.get("run_x") is not None and c.get("offset") is not None)))
    faelle.append(fall(
        "A14 Provenienz je Zelle",
        all(belegt(c) for c in alle),
        {"zellen": len(alle),
         "ohne_x": sum(1 for c in alle if c.get("x") is None)}))

    # A15: T3 ist eine Mittelwertstabelle ohne SD -> keine Paare.
    t3 = tab(d, "S001/T3")
    faelle.append(fall(
        "A15 korrekte Enthaltung S001/T3",
        t3["status"] == "ohne_m_sd"
        and not any(s["typ"] == "m_sd" for s in t3["spalten"])
        and len(t3["zeilen"]) == 13
        and all(not any(c["typ"] == "m_sd" for c in z["zellen"]) for z in t3["zeilen"]),
        {"status": t3["status"], "zeilen": len(t3["zeilen"])}))

    # A16: Fließtext "Table 2 shows..." ist keine Unterschrift.
    zeilen = [{"text": "Table 2 shows the results of the ANOVA models.",
               "y": 1, "runs": [], "x0": 0},
              {"text": "Table 2", "y": 2, "runs": [], "x0": 0}]
    faelle.append(fall(
        "A16 Unterschriftenerkennung",
        p._caption(zeilen, 0, 7, "S004") is None
        and p._caption(zeilen, 1, 7, "S004")["kennung"] == "2",
        {"text": p._caption(zeilen, 0, 7, "S004")}))

    # A17: Metriken
    met = json.loads(MET.read_text(encoding="utf-8")) if MET.exists() else {}
    werte = {k: v["wert"] for k, v in met.get("metriken", {}).items()}
    m6 = met.get("metriken", {}).get("M6_provenienz", {})
    faelle.append(fall(
        "A17 M1-M7 (M6 praeregistriert streng)",
        len(werte) == 7
        and all(v == 1.0 for k, v in werte.items() if k != "M6_provenienz")
        and abs(werte.get("M6_provenienz", 0) - 0.7557) < 1e-3
        and m6.get("M6b_beleg") == 1.0,
        {"werte": werte, "M6b_beleg": m6.get("M6b_beleg")}))

    # A18: Keine Goldwerte im Parser
    src = (ROOT / "scripts/phase24a_parser.py").read_text(encoding="utf-8")
    faelle.append(fall(
        "A18 kein Gold-n und kein Zielwert im Parser",
        "354" not in src and "174" not in src and "4.17" not in src
        and "4.21" not in src,
        {"laenge": len(src)}))

    # A19: Unveränderlichkeit von Phase 23/24 und Gold
    pfade = ["data/meta_nachbau/phase23_vergleich",
             "data/meta_nachbau/phase24_rekonstruktion",
             "data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv",
             "data/meta_nachbau/phase21_gold_v4"]
    status = subprocess.run(["git", "status", "--porcelain", "--", *pfade],
                            cwd=ROOT, capture_output=True, text=True)
    faelle.append(fall(
        "A19 Phase 23/24 und Gold unverändert",
        status.returncode == 0 and not status.stdout.strip(),
        {"git_status": status.stdout.strip()[:300]}))

    # A21: Fortsetzung auf der Folgeseite wird ausgewiesen, nicht gekuerzt.
    t1 = tab(d, "S004/T1")
    faelle.append(fall(
        "A21 seitenuebergreifende Tabelle",
        t1["status"] == "seitenuebergreifend"
        and t1.get("fortsetzung", {}).get("seite") == 6
        and t1["fortsetzung"].get("zeilen", 0) > 0,
        {"status": t1["status"], "fortsetzung": t1.get("fortsetzung")}))

    # A20: Determinismus
    h1 = hashlib.sha256(REK.read_bytes()).hexdigest()
    p.main()
    h2 = hashlib.sha256(REK.read_bytes()).hexdigest()
    faelle.append(fall("A20 Determinismus", h1 == h2, {"hash": h1[:16]}))

    bestanden = sum(1 for f in faelle if f["bestanden"])
    out = {"phase": "24A", "faelle": len(faelle), "bestanden": bestanden,
           "fehlgeschlagen": len(faelle) - bestanden, "ergebnisse": faelle}
    (ZIEL / "tests.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    for f in faelle:
        print(f"{'bestanden' if f['bestanden'] else 'FEHLER':<10} {f['fall']}")
    print(f"\n{bestanden}/{len(faelle)} bestanden")
    return 0 if bestanden == len(faelle) else 1


if __name__ == "__main__":
    raise SystemExit(main())
