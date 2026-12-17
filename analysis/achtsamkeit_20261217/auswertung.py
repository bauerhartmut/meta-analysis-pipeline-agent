"""Auswertung Lauf 20261217_104623 nach pruefkriterien_vorregistrierung.md.

    python analysis/achtsamkeit_20261217/auswertung.py KOPIE_ORDNER LOGDATEI

KOPIE_ORDNER: Kopie des Laufs (lauf.db per backup, fulltext/, berichte/).
LOGDATEI: Konsolenlog des Startskripts. Offline, kein Modell, kein Netz.
Ausgabe: auswertung.json neben diesem Skript.

Die Handbefunde (BEFUNDE) wurden am Volltext der Laufkopie festgehalten,
bevor die explorativen Sensitivitaetsrechnungen liefen.
"""
import json
import math
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis/schlaf_regeln_20261216"))
from research_agent.database import Database  # noqa: E402
from research_agent.meta import orchestrator as O  # noqa: E402
import lesefenster_messung as M  # noqa: E402

# --- Handbefunde je gepoolter Studie (Volltext der Laufkopie) --------------
BEFUNDE = {
    "PMC10111382": {"population": "Studierende (Pflege, Brasilien)",
                    "mass": "dispositionelle Achtsamkeit x PSS, Pearson, Tabelle "
                            "mit KI; Spalte korrekt", "art": "Querschnitt"},
    "PMC8516329": {"population": "Studierende (College)",
                   "mass": "FFMQ-Facette Describing x PSS; Tabelle druckt keine "
                           "FFMQ-Gesamtskala, aber CAMS-R x PSS = -0,686 (nicht "
                           "extrahiert); Facetten AWA -0,367, NJ -0,483, NR -0,182",
                   "art": "Querschnitt"},
    "PMC13825528": {"population": "NICHT Studierende: 3638 Schuelerinnen und "
                                  "Schueler (Mittel- und Oberstufe, China)",
                    "mass": "Achtsamkeit x PSS (Cohen), Pearson", "art": "Querschnitt"},
    "PMC10987724": {"population": "Studierende",
                    "mass": "FFMQ-Gesamt x CPSS-Gesamt (Spalte 1-3), -0,83 in der "
                            "richtigen Spalte", "art": "Querschnitt"},
    "PMC8656828": {"population": "Studierende",
                   "mass": "MAAS x PSS; n = 235 aus der MAAS-PSS-Regression "
                           "(R2 = 0,32), Online-Umfrage N = 257", "art": "Querschnitt"},
    "PMC13645706": {"population": "Studierende",
                    "mass": "Achtsamkeit x PSS-Dimension Helplessness (Spearman); "
                            "keine PSS-Gesamtskala, Dimension Self-Efficacy -0,70",
                    "art": "Querschnitt"},
    "PMC9774252": {"population": "Studierende (763, China)",
                   "mass": "Trait Mindfulness x PSS-10; n aus Abstract und Methoden "
                           "(763)", "art": "Querschnitt"},
    "PMC13506468": {"population": "Studierende",
                    "mass": "Nonreactive mindfulness (Facette) x Perceived stress; "
                            "manifeste Korrelation -0,39 gewaehlt, latente -0,44 "
                            "verworfen", "art": "Querschnitt"},
    "PMC13856045": {"population": "Studierende (1169, China)",
                    "mass": "Achtsamkeit x DASS-21-Stress-Subskala, NICHT PSS",
                    "art": "Querschnitt"},
}
NICHT_STUDIERENDE = ["PMC13825528"]
SETS = {  # explorativ, nicht vorregistriert
    "haupt": [],
    "E1_ohne_nicht_studierende": ["PMC13825528"],
    "E2_ohne_nicht_pss": ["PMC13856045"],
    "E3_ohne_facetten_oder_dimensionen": ["PMC8516329", "PMC13645706", "PMC13506468"],
    "E4_alle": ["PMC13825528", "PMC13856045", "PMC8516329", "PMC13645706",
                "PMC13506468"],
}
VERBOTEN = re.compile(r"2x2|randomisiert|Ereignis|Armzahl|ln\(OR\)|Hedges", re.I)

R_SKRIPT = r"""
suppressPackageStartupMessages(library(metafor))
library(jsonlite)
d <- read.csv(commandArgs(TRUE)[1])
out <- list()
for (s in unique(d$set)) {
  x <- d[d$set == s, ]
  m <- rma(yi = x$yi, vi = x$vi, method = "REML", test = "knha")
  p <- predict(m)
  w <- 1 / x$vi; mu <- sum(w * x$yi) / sum(w)
  Q <- sum(w * (x$yi - mu)^2); k <- nrow(x)
  out[[s]] <- list(k = k, z = as.numeric(m$beta), z_lo = m$ci.lb, z_hi = m$ci.ub,
                   pi_lo = p$pi.lb, pi_hi = p$pi.ub, tau2 = m$tau2,
                   I2_metafor = m$I2, I2_Q = max(0, (Q - (k - 1)) / Q) * 100, Q = Q)
}
cat(toJSON(out, auto_unbox = TRUE, digits = 12))
"""


def _lies(kopie, name):
    return json.loads((kopie / "berichte" / name).read_text(encoding="utf-8"))


def trichter(kopie: Path, log: str, ergebnis: dict) -> dict:
    gelesen, gesehen = [], set()
    for p, n in re.findall(r"(PMC\d+): (\d+) Zeilen", log):
        if p not in gesehen:  # das Startskript wiederholt die letzten Logzeilen
            gesehen.add(p)
            gelesen.append((p, int(n)))
    review = _lies(kopie, "review.json")
    return {
        "treffer_q1": ergebnis.get("treffer_q1"), "treffer_q2": ergebnis.get("treffer_q2"),
        "nach_deduplizierung": ergebnis.get("nach_deduplizierung"),
        "volltext_geprueft": ergebnis.get("volltext_geprueft"),
        "geeignet": ergebnis.get("geeignet"), "eingeschlossen": ergebnis.get("eingeschlossen"),
        "volltexte_log": (re.search(r"Volltexte: ([^\n]+)", log) or [None, None])[1],
        "trefferpruefung_503": "HTTPError 503" in log,
        "rate_limit_429_versuche": len(re.findall(r"error 429", log)),
        "rate_limit_429_episoden": len(re.findall(r"error 429 \(attempt 1/", log)),
        "gelesen": len(gelesen), "mit_zeilen": sum(n > 0 for _, n in gelesen),
        "zeilen_extrahiert": sum(n for _, n in gelesen),
        "review": len(review["zeilen"]),
        "freigegeben": sum(r.get("entscheidung") == "human_approved" for r in review["zeilen"]),
        "gepoolt": ergebnis.get("gepoolt"),
    }, [p for p, _ in gelesen]


def k1_k2(analyse: dict, abgleich: dict, bericht: str) -> dict:
    pool, pr = analyse["pool_reml"], analyse["pool_r"]
    t = math.tanh
    abw = max(abs(pr["r"] - t(pool["pooled"])), abs(pr["hksj_low"] - t(pool["hksj_low"])),
              abs(pr["hksj_high"] - t(pool["hksj_high"])))
    pi_r = [round(t(pool["pi_low"]), 3), round(t(pool["pi_high"]), 3)]
    positive = [u["source_id"] for u in analyse["usable"] if float(u["effect"]) > 0]
    return {
        "K1": {"r": pr["r"], "z": pool["pooled"], "r_negativ": pr["r"] < 0 and pool["pooled"] < 0,
               "positive_zeilen": positive,
               "erfuellt": pr["r"] < 0 and pool["pooled"] < 0 and not positive},
        "K2": {"max_abweichung_tanh": abw, "pi_r": pi_r,
               "pi_im_bericht_r_skala": "Prädiktionsintervall, zurück nach r" in bericht,
               "metafor_max_abweichung": abgleich.get("max_abweichung"),
               "erfuellt": abw <= 1e-9 and "Prädiktionsintervall, zurück nach r" in bericht
               and (abgleich.get("max_abweichung") or 1) <= 1e-5},
    }


def k3(db_pfad: Path, analyse: dict) -> dict:
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("select * from study_effects")]
    con.close()
    verw = {x["id"]: x["grund"] for x in analyse["verworfen_ziel"]}
    marker = [r for r in rows if O._VERAENDERUNG.search(O._variablentext(r))]
    i1 = [x for x in analyse["verworfen_ziel"] if "Regel I1" in str(x.get("grund"))]
    pool_ids = {u["row_id"] for u in analyse["usable"]}
    return {
        "zeilen_mit_veraenderungsmarker": len(marker),
        "davon_effekttyp": sorted({str(r.get("effect_type")) for r in marker}),
        "davon_im_pool": [r["id"] for r in marker if r["id"] in pool_ids],
        "davon_verworfen_durch": sorted({verw.get(r["id"], "nicht im Zieltor")[:60]
                                         for r in marker}),
        "durch_I1_verworfen": len(i1),
        "I1_faelschlich_verworfen": 0 if not i1 else None,
        "veraenderung_erst_in_review": 0,
        "gepoolte_zeilen_art": {p: b["art"] for p, b in BEFUNDE.items()},
        "post_interventions_korrelationen": [],
        "erfuellt": not any(r["id"] in pool_ids for r in marker)
        and all(b["art"] == "Querschnitt" for b in BEFUNDE.values()),
        "hinweis": "I1 wurde nicht ausgeloest: alle Veraenderungszeilen waren "
                   "keine Korrelationen (smd, g, d, z) und fielen frueher heraus.",
    }


def k4(db_pfad: Path, analyse: dict, begriffe: dict) -> dict:
    kern = O._kerninstrumente(begriffe)
    con = sqlite3.connect("file:%s?mode=ro" % db_pfad.as_posix(), uri=True)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("select * from study_effects")]
    con.close()
    verw = {x["id"] for x in analyse["verworfen_ziel"]}
    je = {}
    verletzt = []
    for u in analyse["usable"]:
        kand = [r for r in rows if r["source_id"] == u["source_id"] and r["id"] not in verw
                and not (r.get("rejection_reason") or "")]
        werte = [O._instrumentwert(r, kern) for r in kand]
        gew = O._instrumentwert(u, kern)
        gleich = sorted({(round(float(r["effect"]), 3)) for r, w in zip(kand, werte)
                         if w == gew and r.get("effect") is not None})
        je[u["source_id"]] = {"gewaehlt": u["row_id"], "r": u["effect"],
                              "instrumentwert": gew, "max_kandidat": max(werte or [gew]),
                              "kandidaten": len(kand),
                              "verschiedene_r_bei_gleichstand": gleich}
        if werte and gew < max(werte):
            verletzt.append(u["source_id"])
    return {"kern": [m.pattern for m in kern], "je_studie": je,
            "verletzt": verletzt, "erfuellt": not verletzt,
            "gleichstand_mit_verschiedenen_r": [s for s, v in je.items()
                                                 if len(v["verschiedene_r_bei_gleichstand"]) > 1]}


def k5_k7(bericht: str, analyse: dict) -> dict:
    probe = re.search(r"Rechenprobe des Flusses: [^\n]+", bericht)
    lit = bericht.find("## 6.")
    rumpf = bericht[:lit] if lit > 0 else bericht
    verboten = sorted(set(m.group(0) for m in VERBOTEN.finditer(rumpf)))
    pool_ids = {u["row_id"] for u in analyse["usable"]}
    blocker = analyse["validierung"]["blockers"]
    return {
        "K5": {"rechenprobe": probe.group(0) if probe else None,
               "erfuellt": bool(probe and "gehen auf" in probe.group(0)
                                and "nicht auf" not in probe.group(0))},
        "K6": {"status": analyse["validierung"]["status"], "blocker": len(blocker),
               "blocker_ausserhalb_pool": [b for b in blocker
                                           if not set(b.get("ids") or []) <= pool_ids],
               "erfuellt": not [b for b in blocker
                                if not set(b.get("ids") or []) <= pool_ids]},
        "K7": {"verbotene_begriffe_ausser_literatur": verboten,
               "i2_beide_definitionen": "Q-basiert" in bericht and "τ²-basiert" in bericht,
               "erfuellt": not verboten and "Q-basiert" in bericht and "τ²-basiert" in bericht},
    }


def lesefenster(kopie: Path, gelesen: list) -> dict:
    """Zielstellen (Achtsamkeit x Stress mit r) im V2-Lesefenster."""
    begriffe = _lies(kopie, "begriffe.json")
    db = Database(str(kopie / "lauf.db"))
    con = sqlite3.connect("file:%s?mode=ro" % (kopie / "lauf.db").as_posix(), uri=True)
    M.S = re.compile(r"mindful|\bMAAS\b|\bFFMQ\b", re.I)
    alt = (O.LESEFENSTER_V2_AKTIV, O.KONSTRUKT_PHRASEN_AKTIV)
    O.LESEFENSTER_V2_AKTIV = O.KONSTRUKT_PHRASEN_AKTIV = True
    mit_ziel, drin, fehlend = 0, 0, []
    try:
        for pmcid in gelesen:
            text = ""
            for (tid,) in con.execute("select id from source_texts where source_id=?",
                                      ("pmc:" + pmcid,)):
                text = db.read_source_text(tid) or ""
                if text:
                    break
            if not text:
                continue
            text = O._normalisiere(text)
            ab = O._abschnitte(text)
            sperre = [(int(x["start"]), int(x["end"])) for x in ab if x.get("is_references")]
            ziel = M.zielstellen(text, sperre)
            lese, _ = O._lesetext(text, ab, begriffe)
            if not ziel:
                continue
            mit_ziel += 1
            if any(text[s:e].strip() and text[s:e].strip() in lese for s, e, _ in ziel):
                drin += 1
            else:
                fehlend.append(pmcid)
    finally:
        O.LESEFENSTER_V2_AKTIV, O.KONSTRUKT_PHRASEN_AKTIV = alt
        con.close()
    return {"gelesen": len(gelesen), "mit_zielstelle": mit_ziel,
            "zielstelle_im_fenster": drin, "fehlend": fehlend}


def sensitivitaet(zeilen: list) -> dict:
    csv = ["set,pmcid,yi,vi"]
    for name, ohne in SETS.items():
        for r in zeilen:
            if r["pmcid"] not in ohne:
                csv.append("%s,%s,%.12f,%.12f" % (name, r["pmcid"], math.atanh(float(r["effect"])),
                                                  1 / (int(r["n"]) - 3)))
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "s.csv").write_text("\n".join(csv), encoding="utf-8")
        (Path(tmp) / "s.R").write_text(R_SKRIPT, encoding="utf-8")
        aus = subprocess.run([O.RSCRIPT, str(Path(tmp) / "s.R"), str(Path(tmp) / "s.csv")],
                             capture_output=True, text=True, env=O._r_umgebung(), timeout=300)
    if aus.returncode != 0:
        raise RuntimeError(aus.stderr[-2000:])
    t = math.tanh
    return {s: {"k": v["k"], "r": round(t(v["z"]), 4),
                "ki": [round(t(v["z_lo"]), 4), round(t(v["z_hi"]), 4)],
                "pi": [round(t(v["pi_lo"]), 4), round(t(v["pi_hi"]), 4)],
                "tau2": round(v["tau2"], 5), "I2_Q": round(v["I2_Q"], 1),
                "I2_metafor": round(v["I2_metafor"], 1), "ohne": SETS[s]}
            for s, v in json.loads(aus.stdout).items()}


def main(kopie: str, logdatei: str) -> None:
    ordner = Path(kopie)
    log = Path(logdatei).read_text(encoding="utf-8", errors="ignore")
    analyse = _lies(ordner, "analyse.json")
    ergebnis = _lies(ordner, "lauf_ergebnis.json")
    abgleich = _lies(ordner, "metafor_abgleich.json")
    begriffe = _lies(ordner, "begriffe.json")
    bericht = (ordner / "berichte/metaanalyse_volltext.md").read_text(encoding="utf-8")
    trich, gelesen = trichter(ordner, log, ergebnis)
    zeilen = _lies(ordner, "review.json")["zeilen"]
    aus = {"trichter": trich}
    aus.update(k1_k2(analyse, abgleich, bericht))
    aus["K3"] = k3(ordner / "lauf.db", analyse)
    aus["K4"] = k4(ordner / "lauf.db", analyse, begriffe)
    aus.update(k5_k7(bericht, analyse))
    muss = ["K1", "K2", "K3", "K4", "K5", "K6"]
    k = analyse["pool_reml"]["k"]
    aus["ergebnis"] = ("nicht pruefbar (k < 2)" if k < 2 else
                       "bestanden" if all(aus[m]["erfuellt"] for m in muss) else
                       "durchgefallen: " + ", ".join(m for m in muss if not aus[m]["erfuellt"]))
    aus["beschreibend"] = {
        "k": k, "r": analyse["pool_r"]["r"],
        "ki_hksj_r": [analyse["pool_r"]["hksj_low"], analyse["pool_r"]["hksj_high"]],
        "pi_r": aus["K2"]["pi_r"], "I2_Q": analyse["pool_reml"]["i2"],
        "I2_metafor": abgleich["r"].get("I2_metafor"), "tau2": analyse["pool_reml"]["tau2_reml"],
        "egger": analyse.get("egger"),
        "zeilen": [{"pmcid": r["pmcid"], "r": r["effect"], "n": r["n"],
                    "n_quelle": r.get("n_quelle") or "zeile"} for r in zeilen],
        "nicht_studierende": NICHT_STUDIERENDE,
        "lesefenster": lesefenster(ordner, gelesen),
    }
    aus["befunde"] = BEFUNDE
    aus["explorativ_sensitivitaet"] = sensitivitaet(zeilen)
    (HIER / "auswertung.json").write_text(json.dumps(aus, indent=1, ensure_ascii=False),
                                          encoding="utf-8")
    print(json.dumps({k: (v.get("erfuellt") if isinstance(v, dict) and "erfuellt" in v else None)
                      for k, v in aus.items() if k.startswith("K")}, indent=1))
    print(aus["ergebnis"])
    print(json.dumps(aus["K4"]["gleichstand_mit_verschiedenen_r"]))
    print(json.dumps(aus["K5"], ensure_ascii=False), json.dumps(aus["K7"], ensure_ascii=False))
    print(json.dumps(aus["beschreibend"]["lesefenster"]))
    for s, v in aus["explorativ_sensitivitaet"].items():
        print(s, v["k"], v["r"], v["ki"], v["pi"], "I2_Q", v["I2_Q"], "I2_mf", v["I2_metafor"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
