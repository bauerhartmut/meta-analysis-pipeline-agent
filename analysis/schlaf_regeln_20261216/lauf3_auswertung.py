"""Auswertung Lauf 20261216_142219 nach lauf3_plan.md (offline, kein Modell, kein Netz).

    python analysis/schlaf_regeln_20261216/lauf3_auswertung.py KOPIE_ORDNER LOGDATEI

KOPIE_ORDNER: Kopie des Laufs (lauf.db per backup, fulltext/, berichte/).
LOGDATEI: Konsolenlog des Startskripts (Zeilen "PMC...: n Zeilen").
Ausgabe: lauf3_auswertung.json neben diesem Skript.

Die Handbefunde (Population, Mass, n-Herkunft) stehen unten als Daten mit
Volltextbeleg; sie wurden vor der Sensitivitaetsrechnung festgehalten.
"""
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HIER))
from research_agent.meta import orchestrator as O  # noqa: E402
import lesefenster_messung as M  # noqa: E402

# --- Handbefunde je Studie (Volltext der Laufkopie) ------------------------
BEFUNDE = {
    "PMC13362819": {"population": "Studierende (gesund, Universitaet)",
                    "mass": "Korrelation von Veraenderungen (PSQI, Delta-PSS), "
                            "einarmige Prae-Post-Studie"},
    "PMC10594478": {"population": "Studierende (Pflege, Valencia)",
                    "mass": "AIS x PSS (r = 0,441); dieselbe Tabelle 3 nennt "
                            "PSQI x PSS r = 0,531"},
    "PMC12554725": {"population": "Studierende (Bachelor bis Promotion)",
                    "mass": "AIS x PSS-14 (Spearman)"},
    "PMC13017797": {"population": "Studierende (Medizin)",
                    "mass": "Stress mit eigener Skala (SF-36/CCSMHS-basiert), "
                            "nicht PSS; r = 0,372 aus Tabelle 2, Zitat ohne Zahl"},
    "PMC13825543": {"population": "gemischt: 6 Gruppen zu je 50, davon 3 "
                                  "Gruppen Aerzte (Residents, Interns), 3 Gruppen "
                                  "Studierende",
                    "mass": "PSQI x PSS-14 (Spearman), Gesamtstichprobe n = 300"},
    "PMC13163972": {"population": "Studentinnen (Medizin, Pflege), nur Frauen",
                    "mass": "PSQI x PSS-10 (Spearman rho)"},
    "PMC13468451": {"population": "Studierende (Griechenland)",
                    "mass": "Spearman rho; n = 1297 laut Methoden, Tabelle 1 "
                            "nennt n = 1279"},
    "PMC11853987": {"population": "Studierende (College)",
                    "mass": "Pearson; n = 955 gueltige Frageboegen, Korrelation "
                            "auf Gesamtstichprobe"},
    "PMC12900322": {"population": "Studierende (College)",
                    "mass": "n = 2317 laut Volltext (N = 2317)"},
}
STUDIERENDE_SONST = ("PMC13870342 PMC10454638 PMC13462080 PMC12235964 "
                     "PMC12652963 PMC12603120 PMC10830648 PMC10342613 "
                     "PMC11385478 PMC13577347 PMC13861263").split()

SETS = {
    "haupt": {"ohne": [], "ersetze": {}},
    "S1_mass": {"ohne": ["PMC13362819", "PMC10594478", "PMC12554725"], "ersetze": {}},
    "S1b_psqi_statt_ais": {"ohne": ["PMC13362819", "PMC12554725"],
                           "ersetze": {"PMC10594478": 0.531}},
    "S1c_mass_ohne_eigene_stressskala": {
        "ohne": ["PMC13362819", "PMC10594478", "PMC12554725", "PMC13017797"],
        "ersetze": {}},
    "S2_n_abstract": {"ohne": ["PMC13468451", "PMC11853987", "PMC12900322"],
                      "ersetze": {}},
    "S3_population": {"ohne": ["PMC13825543"], "ersetze": {}},
    "S4_alle_einschraenkungen": {
        "ohne": ["PMC13362819", "PMC10594478", "PMC12554725", "PMC13017797",
                 "PMC13468451", "PMC11853987", "PMC12900322", "PMC13825543"],
        "ersetze": {}},
}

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


def _zeilen(kopie: Path) -> list:
    return json.loads((kopie / "berichte/review.json").read_text(encoding="utf-8"))["zeilen"]


def _erste(paare):
    gesehen, aus = set(), []
    for p, n in paare:
        if p not in gesehen:
            gesehen.add(p)
            aus.append((p, n))
    return aus


def trichter(kopie: Path, log: str) -> dict:
    gate = (kopie / "berichte/03_gatekeeper.md").read_text(encoding="utf-8")
    zeilen_gate = [z for z in gate.splitlines() if z.startswith("| PMC")]
    # Das Startskript gibt am Ende die letzten 25 Logzeilen erneut aus:
    # je PMCID zaehlt nur die erste Meldung.
    gelesen = _erste(re.findall(r"(PMC\d+): (\d+) Zeilen", log))
    treffer = re.search(r"Query eng \((\d+) Treffer\)", log)
    volltexte = re.search(r"Volltexte: ([^\n]+)", log)
    quarant = re.search(r"(\d+) Zeilen tragen eine Zahl",
                        (kopie / "berichte/04_extraktion.md").read_text(encoding="utf-8"))
    review = _zeilen(kopie)
    return {
        "treffer": int(treffer.group(1)) if treffer else None,
        "volltexte": volltexte.group(1).strip() if volltexte else None,
        "gatekeeper_geprueft": len(zeilen_gate),
        "gatekeeper_eingeschlossen": sum("eingeschlossen" in z for z in zeilen_gate),
        "gelesen": len(gelesen),
        "mit_zeilen": sum(int(n) > 0 for _, n in gelesen),
        "zeilen_extrahiert": sum(int(n) for _, n in gelesen),
        "quarantaene": int(quarant.group(1)) if quarant else None,
        "review": len(review),
        "freigegeben": sum(r.get("entscheidung") == "human_approved" for r in review),
    }, [p for p, _ in gelesen]


def lesefenster(kopie: Path, gelesen: list) -> dict:
    """Zielstellen der Messung (Phrasen) im Lesefenster des Laufs (V2 an, K2 an)."""
    begriffe = json.loads((kopie / "berichte/begriffe.json").read_text(encoding="utf-8"))
    alt = (O.LESEFENSTER_V2_AKTIV, O.KONSTRUKT_PHRASEN_AKTIV)
    O.LESEFENSTER_V2_AKTIV = O.KONSTRUKT_PHRASEN_AKTIV = True
    mit_ziel, abgedeckt, fehlend = 0, 0, []
    try:
        for pmcid in gelesen:
            pfad = kopie / "fulltext" / ("%s.txt" % pmcid)
            if not pfad.exists():
                continue
            text = O._normalisiere(pfad.read_text(encoding="utf-8"))
            ab = O._abschnitte(text)
            sperre = [(int(x["start"]), int(x["end"])) for x in ab if x.get("is_references")]
            ziel = M.zielstellen(text, sperre)
            lese, _ = O._lesetext(text, ab, begriffe)
            if not ziel:
                continue
            mit_ziel += 1
            if any(text[s:e].strip() and text[s:e].strip() in lese for s, e, _ in ziel):
                abgedeckt += 1
            else:
                fehlend.append(pmcid)
    finally:
        O.LESEFENSTER_V2_AKTIV, O.KONSTRUKT_PHRASEN_AKTIV = alt
    return {"gelesen": len(gelesen), "mit_zielstelle": mit_ziel,
            "zielstelle_im_fenster": abgedeckt, "fehlend": fehlend,
            "begriffe_phrasen": {k: begriffe.get(k) for k in
                                 ("intervention_phrasen", "outcome_phrasen")}}


def sensitivitaet(zeilen: list) -> dict:
    rscript = O.RSCRIPT
    zeilen_csv = ["set,pmcid,yi,vi"]
    for name, regel in SETS.items():
        for r in zeilen:
            if r["pmcid"] in regel["ohne"]:
                continue
            wert = regel["ersetze"].get(r["pmcid"], float(r["effect"]))
            zeilen_csv.append("%s,%s,%.12f,%.12f" % (name, r["pmcid"],
                                                    math.atanh(wert), 1 / (int(r["n"]) - 3)))
    with tempfile.TemporaryDirectory() as tmp:
        csv = Path(tmp) / "s.csv"
        csv.write_text("\n".join(zeilen_csv), encoding="utf-8")
        skript = Path(tmp) / "s.R"
        skript.write_text(R_SKRIPT, encoding="utf-8")
        aus = subprocess.run([rscript, str(skript), str(csv)], capture_output=True,
                             text=True, env=O._r_umgebung(), timeout=300)
    if aus.returncode != 0:
        raise RuntimeError(aus.stderr[-2000:])
    roh = json.loads(aus.stdout)
    t = math.tanh
    return {s: {"k": v["k"], "r": round(t(v["z"]), 4),
                "ki": [round(t(v["z_lo"]), 4), round(t(v["z_hi"]), 4)],
                "pi": [round(t(v["pi_lo"]), 4), round(t(v["pi_hi"]), 4)],
                "tau2": round(v["tau2"], 5), "I2_Q": round(v["I2_Q"], 1),
                "I2_metafor": round(v["I2_metafor"], 1), "Q": round(v["Q"], 2),
                "ohne": SETS[s]["ohne"], "ersetze": SETS[s]["ersetze"]}
            for s, v in roh.items()}


def main(kopie: str, logdatei: str) -> None:
    ordner = Path(kopie)
    log = Path(logdatei).read_text(encoding="utf-8", errors="ignore")
    t, gelesen = trichter(ordner, log)
    zeilen = _zeilen(ordner)
    tabelle = [{"pmcid": r["pmcid"], "r": r["effect"], "n": r["n"],
                "n_quelle": r.get("n_quelle") or "zeile",
                "spearman": bool(re.search(r"spearman|rho|ρ", " ".join(
                    str(r.get(f) or "") for f in ("comparison", "outcome", "quote")), re.I)),
                **(BEFUNDE.get(r["pmcid"]) or {"population": "Studierende",
                                                "mass": "PSQI/Schlafqualitaet x PSS"})}
               for r in zeilen]
    unbekannt = [r["pmcid"] for r in zeilen
                 if r["pmcid"] not in BEFUNDE and r["pmcid"] not in STUDIERENDE_SONST]
    erg = {"trichter": t, "lesefenster": lesefenster(ordner, gelesen),
           "zeilen": tabelle, "ohne_handbefund": unbekannt,
           "sensitivitaet": sensitivitaet(zeilen)}
    (HIER / "lauf3_auswertung.json").write_text(
        json.dumps(erg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: erg[k] for k in ("trichter", "ohne_handbefund")}, ensure_ascii=False))
    print(json.dumps({k: v for k, v in erg["lesefenster"].items() if k != "begriffe_phrasen"},
                     ensure_ascii=False))
    for s, v in erg["sensitivitaet"].items():
        print(s, v["k"], v["r"], v["ki"], v["pi"], "I2_Q", v["I2_Q"], "I2_mf", v["I2_metafor"])


if __name__ == "__main__":
    main(*sys.argv[1:3])
