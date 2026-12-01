#!/usr/bin/env python3
"""Phase 24A: Regressionstests fuer den Layout-Parser.

Die Tests pruefen die Architektur an den Original-PDFs und an synthetischen
Zeilen. Der synthetische Teil ersetzt die Evaluation an den PDFs nicht; beide
werden getrennt berichtet. Keine Modellaufrufe, kein Netzzugriff.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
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

    # A1: Tabelleninventar (Identitaet und Datenzeilen getrennt)
    soll = {"S001/T1": 7, "S001/T2": 9, "S001/T3": 17, "S001/S1": 38,
            "S001/S2": 43, "S004/T1": 5, "S004/T2": 7, "S004/T3": 11}
    ist = {p.re.sub(r"/TS(\d+)$", r"/S\1", t["id"]): t["seite"] for t in d["tabellen"]}
    mit = sorted(i for i in ist if tab(d, i)["zahlen"]["zeilen"] > 0)
    ohne = sorted(i for i in ist if tab(d, i)["zahlen"]["zeilen"] == 0)
    faelle.append(fall(
        "A1 Tabelleninventar",
        ist == soll and len(mit) == 7 and ohne == ["S001/S2"],
        {"ist": ist, "mit_datenzeilen": len(mit),
         "ohne_datenzeilen": ohne}))

    # A2: Studienblöcke und Zeilenzahl S004/T2
    t2 = tab(d, "S004/T2")
    pro_studie = {s: sum(1 for z in t2["zeilen"] if z["study"] == s)
                  for s in ("1", "2", "3")}
    faelle.append(fall(
        "A2 Studienblöcke S004/T2",
        t2["studien"] == ["1", "2", "3"]
        and pro_studie == {"1": 5, "2": 9, "3": 8}
        and len(t2["zeilen"]) == 22,
        {"studien": t2["studien"], "zeilen": pro_studie}))

    # A3: Zielzeile S001/T1 Overall
    z = zeile(d, "S001/T1", None, "Overall")
    ms = {c["arm"]: (c["M"], c["SD"]) for c in z["zellen"] if c["typ"] == "m_sd"}
    faelle.append(fall(
        "A3 S001 Overall",
        ms == {"Claude": (67.52, 20.21), "Human": (59.91, 19.44)}, ms))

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
        len(human) == 2
        and {c["faktor"] for c in human} == {"Message Source", "Message Label"}
        and {(c["faktor"], c["M"], c["SD"]) for c in human}
        == {("Message Source", 4.21, 0.51), ("Message Label", 4.22, 0.53)},
        [(c["faktor"], c["M"], c["SD"]) for c in human]))

    # A6: n-Spalte S001/T2
    ns = [(n["zeile"], n["wert"]) for n in d["n_zeilen"] if n["tabelle"] == "S001/T2"]
    faelle.append(fall(
        "A6 n-Spalte S001/T2",
        [v for _, v in ns] == [180, 354, 353, 354, 353], ns))

    # A7: n-Identität: Tabelle 1 hat keine n-Spalte, Tabelle 2 ist ein anderes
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
        [r["text"] for r in erst[0] + erst[1]]
        == [r["text"] for r in zweit[0] + zweit[1]]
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
        p._label_runs(z)[1] == [], [r["text"] for r in z["runs"]]))

    # A14: Jede Zelle hat eine Textlayerstelle.
    alle = [c for t in d["tabellen"] for z in t["zeilen"] for c in z["zellen"]]

    def belegt(c):
        return (c.get("seite") is not None and c.get("y") is not None
                and bool(c.get("rohtext"))
                and (c.get("x") is not None
                     or (c.get("run_x") is not None
                         and c.get("offset") is not None)))
    faelle.append(fall(
        "A14 Provenienz je Zelle", all(belegt(c) for c in alle),
        {"zellen": len(alle),
         "ohne_x": sum(1 for c in alle if c.get("x") is None)}))

    # A15: T3 ist eine Mittelwertstabelle ohne SD -> keine Paare.
    t3 = tab(d, "S001/T3")
    faelle.append(fall(
        "A15 korrekte Enthaltung S001/T3",
        t3["status"] == "ohne_m_sd"
        and not any(s["typ"] == "m_sd" for s in t3["spalten"])
        and len(t3["zeilen"]) == 13
        and all(z["status"] == "ohne_m_sd" for z in t3["zeilen"]),
        {"status": t3["status"], "zeilen": len(t3["zeilen"]),
         "zeilenstatus": sorted({z["status"] for z in t3["zeilen"]})}))

    # A16: Fließtext "Table 2 shows..." ist keine Unterschrift.
    zeilen = [{"text": "Table 2 shows the results of the ANOVA models.",
               "y": 1, "runs": [], "x0": 0},
              {"text": "Table 2", "y": 2, "runs": [], "x0": 0}]
    faelle.append(fall(
        "A16 Unterschriftenerkennung",
        p._caption(zeilen, 0, 7, "S004") is None
        and p._caption(zeilen, 1, 7, "S004")["kennung"] == "2",
        {"text": p._caption(zeilen, 0, 7, "S004")}))

    # A17: Metriken (Evaluator neu ausführen, nicht alte Datei lesen)
    import phase24a_auswertung as a
    with contextlib.redirect_stdout(io.StringIO()):
        p.main()
        a.main()
    met = json.loads(MET.read_text(encoding="utf-8"))
    werte = {k: v["wert"] for k, v in met["metriken"].items()}
    m6 = met["metriken"]["M6_provenienz"]
    erwartet = {"M1_tabellen_recall": 1.0, "M2_zeilen_recall": 0.8667,
                "M3_spaltenzuordnung": 0.9846, "M4_msd_paarung": 0.9798,
                "M5_armzuordnung": 0.9796, "M5b_faktorzuordnung": 0.9773,
                "M6_provenienz": 0.7557, "M7_enthaltungen": 1.0}
    sens = met.get("sensitivity_14pt", {})
    faelle.append(fall(
        "A17 M1-M7 (6 pt primaer, 14 pt Sensitivitaet)",
        len(werte) == 8
        and all(abs(werte.get(k, -1) - v) < 1e-3 for k, v in erwartet.items())
        and m6["M6b_beleg"] == 1.0
        and bool(sens.get("metriken"))
        and all(v["wert"] == 1.0 for v in sens["metriken"].values())
        and met["abnahme"]["2_kein_wert_ohne_beleg_m6"]["erfuellt"] is False,
        {"werte": werte, "M6b_beleg": m6["M6b_beleg"],
         "sensitivitaet": {k: v["wert"] for k, v in sens.get("metriken", {}).items()}}))

    # A18: Keine Goldwerte im Parser
    src = (ROOT / "scripts/phase24a_parser.py").read_text(encoding="utf-8")
    faelle.append(fall(
        "A18 kein Gold-n und kein Zielwert im Parser",
        "354" not in src and "174" not in src and "4.17" not in src
        and "4.21" not in src, {"laenge": len(src)}))

    # A19: Unveränderlichkeit von Phase 23/24 und Gold (committet + Worktree)
    pfade = ["data/meta_nachbau/phase23_vergleich",
             "data/meta_nachbau/phase24_rekonstruktion",
             "data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv",
             "data/meta_nachbau/phase21_gold_v4"]
    diff = subprocess.run(["git", "diff", "--quiet", "6bd0201", "--", *pfade],
                          cwd=ROOT, capture_output=True, text=True)
    faelle.append(fall(
        "A19 Phase 23/24 und Gold unverändert",
        diff.returncode == 0,
        {"git_diff_exit": diff.returncode, "stderr": diff.stderr[:200]}))

    # A20: Determinismus
    h1 = hashlib.sha256(REK.read_bytes()).hexdigest()
    with contextlib.redirect_stdout(io.StringIO()):
        p.main()
    h2 = hashlib.sha256(REK.read_bytes()).hexdigest()
    faelle.append(fall("A20 Determinismus", h1 == h2, {"hash": h1[:16]}))

    # A21: Fortsetzung auf der Folgeseite wird ausgewiesen, nicht gekuerzt.
    t1 = tab(d, "S004/T1")
    faelle.append(fall(
        "A21 seitenuebergreifende Tabelle",
        t1["status"] == "seitenuebergreifend"
        and t1.get("fortsetzung", {}).get("seite") == 6
                and t1["fortsetzung"].get("zeilen") == 11
        and len(t1["fortsetzung"].get("rohzeilen", [])) == 11,
        {"status": t1["status"], "fortsetzung": t1.get("fortsetzung")}))

    # A22: Mehrdeutigkeit ist ein Zustand (synthetisch).
    rows = [
        {"study": "1", "label": "A", "fehler": [], "status": "ok",
         "zellen": [{"typ": "m_sd", "M": 1.0, "SD": 0.2, "arm": "Human"}]},
        {"study": "1", "label": "B", "fehler": [], "status": "ok",
         "zellen": [{"typ": "m_sd", "M": 1.0, "SD": 0.2, "arm": "Human"}]},
    ]
    p._mehrdeutigkeiten(rows)
    rows2 = [
        {"study": "1", "label": "Same", "fehler": [], "status": "ok",
         "zellen": [{"typ": "m_sd", "M": 2.0, "SD": 0.3, "arm": "AI"}]},
        {"study": "1", "label": "Same", "fehler": [], "status": "ok",
         "zellen": [{"typ": "m_sd", "M": 3.0, "SD": 0.4, "arm": "AI"}]},
    ]
    p._mehrdeutigkeiten(rows2)
    faelle.append(fall(
        "A22 Mehrdeutigkeit markiert, nicht gewählt",
        all(r["status"] == "mehrdeutig_zelle" for r in rows)
        and all(r["zellen"][0].get("duplikat") is True for r in rows)
        and all(r["status"] == "mehrdeutig_zeile" for r in rows2),
        {"zellen": [(r["label"], r["status"]) for r in rows],
         "zeilen": [(r["label"], r["status"]) for r in rows2]}))

    # A23: Gruppenköpfe S004/T1 sind eigene Zeilen, keine Labelpräfixe.
    t1_labels = {z["label"]: z["status"] for z in t1["zeilen"]}
    faelle.append(fall(
        "A23 Gruppenköpfe S004/T1",
        all(t1_labels.get(g) == "gruppe" for g in ("Gender", "Race", "Education"))
        and t1_labels.get("Female") == "ohne_m_sd"
        and not any("Gender Female" in k for k in t1_labels),
        {"labels": list(t1_labels)}))

    # A24: n(%)-Zeilen sind ohne_m_sd, nicht unvollstaendig.
    faelle.append(fall(
        "A24 n(%)-Zeilen S004/T1",
        t1["zahlen"]["zeilen_unvollstaendig"] == 0
        and t1["zahlen"]["zeilen_ohne_m_sd"] == 12
        and t1["zahlen"]["zeilen_gruppe"] == 3
        and t1["zahlen"]["zeilen_ok"] == 0
        and t1["zahlen"]["zeilen_spalte_unklar"] == 1,
        t1["zahlen"]))

    # A25: M7 ist eine gemessene Konfusionsmatrix.
    m7 = met["metriken"]["M7_enthaltungen"]
    faelle.append(fall(
        "A25 M7 Konfusionsmatrix",
        m7["wert"] == 1.0 and m7["soll"] == 28
        and m7["datenzeilen"] == {"wert": 1.0, "treffer": 25, "soll": 25}
        and m7["verwirrung"] == {"richtig": 25, "falsches_paar": 0,
                                 "zeile_fehlt": 0}
        and m7["falsche_enthaltung"] == []
        and m7["gruppen"] == {"richtig": 3, "soll": 3, "fehler": {}},
        {"verwirrung": m7["verwirrung"], "gruppen": m7["gruppen"],
         "datenzeilen": m7["datenzeilen"]}))

    # A26: Spaltentoleranz 14 pt, keine verschobene Zelle bleibt unentdeckt.
    devs = []
    for t in d["tabellen"]:
        xs = {s["index"]: s["x"] for s in t["spalten"]}
        for z in t["zeilen"]:
            for c in z["zellen"]:
                if c["x"] is not None and c["spalte"] in xs:
                    devs.append(abs(c["x"] - xs[c["spalte"]]))
    spalt = [z for t in d["tabellen"] for z in t["zeilen"]
             if z["status"] == "spalte_unklar"]
    sens = d.get("sensitivity_14pt", {})
    faelle.append(fall(
        "A26 Spaltentoleranz 6 pt primaer, 14 pt Sensitivitaet",
        d["toleranzen"]["spalten_tol"] == 6.0
        and len(spalt) == 7
        and max(devs, default=0) <= 7.5
        and sens.get("toleranz") == 14.0
        and len(sens.get("zeilen", [])) == 7
        and all(z["status_14pt"] != "spalte_unklar"
                for z in sens.get("zeilen", [])),
        {"max_abw": round(max(devs, default=0), 2), "zellen": len(devs),
         "spalte_unklar": [f"{t['id']}:{z['label']}" for t in d["tabellen"]
                           for z in t["zeilen"]
                           if z["status"] == "spalte_unklar"]}))

    # A27: Label + Zellen ergeben die Zahlenzeile exakt.
    rows_all = [z for t in d["tabellen"] for z in t["zeilen"]
                if z["status"] != "gruppe"]
    def text_ok(z):
        teile = ([z["label_inline"]] if z["label_inline"] else []) \
            + [c["rohtext"] for c in z["zellen"]]
        return p.norm(" ".join(teile)) == p.norm(z["rohzeile"])
    faelle.append(fall(
        "A27 Textintegrität je Zeile",
        all(text_ok(z) for z in rows_all) and len(rows_all) == 81,
        {"zeilen": len(rows_all),
         "ok": sum(1 for z in rows_all if text_ok(z))}))

    # A28: Unabhängige pdftotext-Gegenrechnung
    pdfj = ZIEL / "pdftotext_pruefung.json"
    if not pdfj.exists():
        subprocess.run([sys.executable, str(ROOT / "scripts/phase24a_pdftotext_pruefung.py")],
                       cwd=ROOT, capture_output=True)
    pt = json.loads(pdfj.read_text(encoding="utf-8")) if pdfj.exists() else {}
    faelle.append(fall(
        "A28 pdftotext-Gegenrechnung",
        pt.get("gesamt", {}).get("treffer") == 299
        and pt.get("gesamt", {}).get("soll") == 299,
        pt.get("gesamt", {})))

    # A29: Faktorzuordnung ist gemessen (Zusatzmetrik).
    m5b = met["metriken"]["M5b_faktorzuordnung"]
    faelle.append(fall(
        "A29 Faktorzuordnung S004/T2",
        abs(m5b["wert"] - 0.9773) < 1e-3 and m5b["soll"] == 88, m5b))

    # A30: Unbenannte Zahlenblöcke werden erkannt, nicht verworfen.
    def syn(y, text):
        runs = []
        x = 100
        for t in text.split():
            runs.append({"text": t, "x": x, "y": y, "w": 12, "size": 10})
            x += 40
        return {"text": text, "y": y, "runs": runs, "x0": 100}
    seite_syn = {1: [syn(100, "A 1.0 2.0 3.0"), syn(90, "B 4.0 5.0 6.0")]}
    scan = p._ohne_caption_scan({"SYN": seite_syn}, {}, set())
    leer = p._ohne_caption_scan({"SYN": seite_syn}, {("SYN", 1): {0, 1}}, set())
    faelle.append(fall(
        "A30 ohne_caption erkannt",
        len(scan) == 1 and scan[0]["status"] == "ohne_caption"
        and scan[0]["zeilen"] == 2 and leer == [],
        {"scan": scan, "belegt": leer}))

    # A31: Control- und Treatment-Rolle sind getrennt.
    zc = zeile(d, "S001/T2", None, "Control (Solo)")
    zt = zeile(d, "S001/T2", None, "Claude Truthful")
    faelle.append(fall(
        "A31 Control- und Treatment-Rolle",
        {c["rolle"] for c in zc["zellen"]} == {"control"}
        and {c["rolle"] for c in zt["zellen"]} == {"treatment"},
        {"control": sorted({c["rolle"] for c in zc["zellen"]}),
         "treatment": sorted({c["rolle"] for c in zt["zellen"]})}))

    # A32: Ein-Spalten-Shift wird an der zugewiesenen Spalte erkannt.
    spalten_syn = [
        {"index": 0, "x": 100.0, "text": "A M (SD)", "arm": "Human",
         "faktor": None, "typ": "m_sd"},
        {"index": 1, "x": 142.84, "text": "B M (SD)", "arm": "AI",
         "faktor": None, "typ": "m_sd"},
    ]
    zeile_syn = {"label": "Row", "zahlen": [
        {"text": "1.0 (0.2)", "x": 142.84, "y": 10,
         "run_x": 142.84, "offset": 0},
        {"text": "\u2014", "x": None, "y": 10, "run_x": 300.0, "offset": 0},
    ]}
    _, fehler_syn = p._zellen(zeile_syn, spalten_syn, 1)
    faelle.append(fall(
        "A32 Ein-Spalten-Shift erkannt",
        any(f.startswith("spalte_unklar") for f in fehler_syn), fehler_syn))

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
