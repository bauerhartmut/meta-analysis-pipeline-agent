#!/usr/bin/env python3
"""Offline-Verifikation der zwei Korrekturen auf dem Lauf 2026-12-08.

Kein Modellaufruf, kein Netz. Drei Schritte auf der isolierten Lauf-DB:

1. **Span-Fix**: die deterministischen Regressionszeilen von S002 werden aus
   dem gespeicherten Volltext neu gelesen (derselbe Leser, neue Span-Regel)
   und ersetzen die alten Zeilen. Danach zeigt `validation.run_validation`,
   ob die `quote_mismatch`-Blocker verschwinden.
2. **Skalenkonvertierung**: die sechs woertlich richtig gelesenen Rohwerte
   werden ueber `meta/convert.py` nach Hedges' g gebracht. Die Fallzahl je
   Arm fehlt in diesen DB-Zeilen (das Modell hat sie nicht gelesen), sie
   stammt hier aus der Autorentabelle und ist als solche ausgewiesen - der
   Schritt prueft die Formel, nicht die Extraktion.
3. **Vergleich** gegen die publizierten Einzelwerte (`effects_raw.csv` /
   `effect_size_reconstruction.json`) und Pool der sechs konvertierten
   Effekte.

Aufruf:
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/repro_e2e_2512_verifikation.py
"""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.database import Database                      # noqa: E402
from research_agent.meta import convert, validation, pooling       # noqa: E402
from research_agent.meta.deterministic import regression_zeilen    # noqa: E402

FALL = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
LAUF = FALL / "repro_e2e_20261208"
DB_PFAD = LAUF / "lauf.db"
BERICHTE = LAUF / "berichte"
S002 = "arxiv:2505.00036"

# Gedruckter Standardfehler dort, wo der Harness ihn aus dem Intervall
# abgeleitet hat (S007: CI [-1.6, 2.12] -> 0.948997 statt gedruckt 0.95).
GEDRUCKTES_SE = {"S007/R001": 0.95, "S007/R002": 0.62}

# Effekt -> (source_id, effect_type, gedruckter Wert, n1, n2, publiziertes g)
# Die Fallzahl stammt aus der Autorentabelle (effects_raw.csv), weil der
# Harness sie in diesen Zeilen nicht gelesen hat.
FAELLE = [
    ("S002/R001", S002, "beta", 0.014, 2600, 1300, 0.017609809163891731),
    ("S002/R002", S002, "beta", -0.059, 2235, 2276, -0.070266977877188011),
    ("S003/R001", "pmc:PMC12367540", "or", 1.812, 150, 150, 0.32690159203102542),
    ("S003/R002", "pmc:PMC12367540", "or", 1.219, 150, 150, 0.10890511714304750),
    ("S007/R001", "pmc:PMC12215518", "mean_diff", 0.26, 300, 300, 0.022318182339680710),
    ("S007/R002", "pmc:PMC12215518", "mean_diff", -0.52, 504, 504, -0.052794343141542209),
]


def _blocker_regeln(ergebnis: dict) -> list:
    return [b.get("rule") for b in ergebnis.get("blockers") or []]


def zustand_vorher(db: Database) -> dict:
    """Validierung auf einer Kopie mit der ALTEN Span-Regel.

    Der Fix ist bereits eingespielt. Statt den Vorher-Zustand zu behaupten,
    wird er hergestellt: Kopie der Lauf-DB, in der die Spans der
    deterministischen S002-Zeilen wieder auf den Zeilenanfang zeigen (genau
    die alte Konvention), dann dieselbe Pruefschicht. Die Zahlen stammen
    damit aus einem echten Validierungslauf.
    """
    quelle = db.get_source_text_for_source(S002)
    text = db.read_source_text(quelle["id"]) if quelle else ""
    rows = [r for r in db.get_study_effects(source_id=S002)
            if (r.get("extraction_kind") or "") == "deterministic"]
    # Die Kopie muss neben der Lauf-DB liegen: `read_source_text` loest den
    # Volltext unter `<db-verzeichnis>/fulltext/` auf. Backup-API statt
    # Dateikopie, damit ein offenes WAL mitkommt.
    kopie = DB_PFAD.with_name("_vorher_kopie.db")
    quelle_conn = sqlite3.connect(str(DB_PFAD))
    ziel_conn = sqlite3.connect(str(kopie))
    try:
        quelle_conn.backup(ziel_conn)
    finally:
        ziel_conn.close()
        quelle_conn.close()
    try:
        alt_db = Database(str(kopie))
        verschoben = 0
        for row in rows:
            zitat = str(row.get("quote") or "")
            start = int(row.get("quote_start") or -1)
            if start < 0 or not text:
                continue
            anfang = text.rfind("\n", 0, start) + 1
            if text[anfang:anfang + len(zitat)] == zitat:
                continue          # Span war schon korrekt
            # alte Regel: der Span begann auf dem ungestrippten Zeilenanfang
            with alt_db._conn() as conn:
                conn.execute(
                    "UPDATE study_effects SET quote_start = ?, quote_end = ? "
                    "WHERE id = ?",
                    (anfang, anfang + len(zitat), row["id"]))
            verschoben += 1
        ergebnis = validation.run_validation(alt_db)
    finally:
        for suffix in ("", "-wal", "-shm"):
            Path(str(kopie) + suffix).unlink(missing_ok=True)
    return {"verschoben": verschoben, "validierung": ergebnis}


def span_fix(db: Database) -> dict:
    """Deterministische S002-Zeilen neu lesen und die alten ersetzen."""
    quelle = db.get_source_text_for_source(S002)
    if not quelle:
        return {"fehler": "kein Volltext fuer S002 in der Lauf-DB"}
    text = db.read_source_text(quelle["id"])

    alt = [r for r in db.get_study_effects(source_id=S002)
           if (r.get("extraction_kind") or "") == "deterministic"]
    neu = regression_zeilen(text, S002, quelle["id"])
    for row in alt:
        db._delete("study_effects", row["id"])
    db.save_study_effects([r.to_dict() for r in neu])
    abweichend = [r.outcome for r in neu
                  if text[r.quote_start:r.quote_end] != r.quote]
    return {
        "ersetzt": len(alt), "neu_gelesen": len(neu),
        "span_nicht_reproduzierbar": abweichend,
        "beispiele": [{"outcome": r.outcome, "start": r.quote_start,
                       "ende": r.quote_end, "zitat": r.quote}
                      for r in neu],
    }


def konvertiere(db: Database) -> dict:
    """Die sechs Rohwerte nach g rechnen und gegen die Autoren stellen."""
    rows = db.get_study_effects()
    ergebnis = []
    for name, source_id, art, wert, n1, n2, referenz in FAELLE:
        kandidaten = [r for r in rows
                      if r.get("source_id") == source_id
                      and (r.get("effect_type") or "") == art
                      and r.get("effect") is not None
                      and abs(float(r["effect"]) - wert) < 1e-9
                      and not int(r.get("disputed") or 0)
                      and not str(r.get("rejection_reason") or "")]
        if not kandidaten:
            ergebnis.append({"effekt": name, "status": "keine Zeile in der DB"})
            continue
        row = kandidaten[0]
        se = row.get("se")
        low, high = row.get("ci_low"), row.get("ci_high")
        if art in ("beta", "mean_diff"):
            conv = convert.g_from_difference(row["effect"], se, n1, n2, label=art)
        else:
            conv = convert.g_from_or(row["effect"], low, high,
                                     se_log_or=se, ci_level=row.get("ci_level") or 0.95,
                                     n1=n1, n2=n2)
        # Trennrechnung: dieselbe Formel mit dem GEDRUCKTEN Standardfehler.
        # Sie trennt einen Formelfehler von einer abweichenden Eingabe.
        se_gedruckt = GEDRUCKTES_SE.get(name)
        g_gedruckt = abw_gedruckt = None
        if se_gedruckt is not None:
            zweite = (convert.g_from_difference(row["effect"], se_gedruckt, n1, n2,
                                                label=art)
                      if art in ("beta", "mean_diff")
                      else conv)
            g_gedruckt = zweite.g
            if g_gedruckt is not None:
                abw_gedruckt = abs(g_gedruckt - referenz)

        # Herkunft der Praezision (Teil A): die Zahl in der DB ist aus dem
        # Intervall gerechnet, die Autorentabelle druckt sie. Ohne diese
        # Auskunft ist der Unterschied von 2e-4 nicht zuzuordnen.
        herkunft_db = str(row.get("se_source") or "")
        herkunft_soll = "reported" if se_gedruckt is not None else ""

        # Derselbe Weg durch die Pipeline: Zeile mit Fallzahl anreichern.
        angereichert = dict(row, n_treatment=n1, n_control=n2)
        est, _, scale, reason = pooling.standardize(angereichert)
        ergebnis.append({
            "effekt": name, "zeile_id": row["id"], "art": art,
            "rohwert": row["effect"], "se": se, "ci": [low, high],
            "n1": n1, "n2": n2,
            "g": conv.g, "se_g": conv.se, "regel": conv.method,
            "hinweis": conv.note,
            "g_pipeline": est, "skala_pipeline": scale,
            "g_publiziert": referenz,
            "abweichung": (abs(conv.g - referenz) if conv.g is not None else None),
            "se_gedruckt": se_gedruckt, "g_mit_gedrucktem_se": g_gedruckt,
            "abweichung_gedruckt": abw_gedruckt,
            "se_source_db": herkunft_db, "se_source_soll": herkunft_soll,
        })
    return {"effekte": ergebnis}


def pool_der_sechs(ergebnis: dict) -> dict:
    zeilen = [{"label": e["effekt"], "est": e["g"], "se": e["se_g"]}
              for e in ergebnis["effekte"] if e.get("g") is not None]
    if len(zeilen) < 2:
        return {"hinweis": "weniger als zwei konvertierte Effekte"}
    reml = pooling.pool(zeilen, "reml")
    hksj = pooling.pool(zeilen, "hksj")
    return {
        "k": len(zeilen),
        "reml": {k: reml.get(k) for k in ("pooled", "ci_low", "ci_high",
                                          "tau2_reml", "i2", "q")},
        "hksj": {k: hksj.get(k) for k in ("pooled", "ci_low", "ci_high")},
        "zeilen": zeilen,
    }


def skalen(db: Database) -> dict:
    """Wie viele Zeilen stehen jetzt auf welcher Skala?"""
    zaehler: dict = {}
    for row in db.get_study_effects():
        _, _, scale, reason = pooling.standardize(row)
        name = scale or ("verworfen: " + str(reason)[:44])
        zaehler[name] = zaehler.get(name, 0) + 1
    return zaehler


def bericht(daten: dict) -> None:
    fix = daten["span_fix"]
    val = daten["validierung"]
    konv = daten["konvertierung"]["effekte"]
    pool = daten["pool"]
    abw = [e["abweichung"] for e in konv if e.get("abweichung") is not None]
    z = [
        "# Verifikation der beiden Korrekturen (offline, 0 Tokens)",
        "",
        f"Lauf-DB: `{DB_PFAD.relative_to(ROOT).as_posix()}`. Erzeugt von "
        "`scripts/repro_e2e_2512_verifikation.py`.",
        "",
        "## 1. Span-Fix in `meta/deterministic.py`",
        "",
        f"- alte deterministische S002-Zeilen ersetzt: **{fix.get('ersetzt')}**",
        f"- neu gelesen: **{fix.get('neu_gelesen')}**",
        f"- Zeilen, deren Span das Zitat nicht deckt: "
        f"**{len(fix.get('span_nicht_reproduzierbar') or [])}**",
        "",
        "| Outcome | quote_start | quote_end | Zitat |",
        "|---|---|---|---|",
    ]
    for b in fix.get("beispiele") or []:
        z.append("| {} | {} | {} | `{}` |".format(
            b["outcome"], b["start"], b["ende"], b["zitat"]))
    z += [
        "",
        "## 2. Validierung vorher/nachher",
        "",
        "| Kennzahl | vorher | nachher |",
        "|---|---|---|",
        f"| Status | `{daten['status_vorher']}` | `{val['status']}` |",
        f"| Blocker | {daten['bloecke_vorher']} | **{len(val['blockers'])}** |",
        f"| davon `quote_mismatch` | {daten['mismatch_vorher']} | "
        f"**{_blocker_regeln(val).count('quote_mismatch')}** |",
        f"| Zeilen ohne reproduzierbaren Beleg | "
        f"{daten['unbelegt_vorher']} | "
        f"{val['checks']['effect_quotes']['unsupported']} |",
        "",
    ]
    for b in val["blockers"]:
        z.append(f"- Blocker `{b.get('rule')}`: {b.get('detail')}")
    for w in val["warnings"]:
        z.append(f"- Warnung `{w.get('rule')}`: {w.get('detail')}")
    z += [
        "",
        "## 3. Skalenkonvertierung: die sechs woertlich gelesenen Rohwerte",
        "",
        "| Effekt | Rohwert | n1/n2 | g (convert) | g (publiziert) | \\|diff\\| | Skala im Pool |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in konv:
        if e.get("g") is None:
            z.append(f"| {e['effekt']} | {e.get('status', '-')} | - | - | - | - | - |")
            continue
        z.append("| {} | {} | {}/{} | {:.9f} | {:.9f} | {:.2e} | `{}` |".format(
            e["effekt"], e["rohwert"], e["n1"], e["n2"], e["g"],
            e["g_publiziert"], e["abweichung"], e["skala_pipeline"]))
    z += [
        "",
        f"Groesste Abweichung mit den Eingaben der Lauf-DB: **{max(abw):.3e}** "
        f"ueber {len(abw)} von 6 Effekten. Ziel < 1e-6 ist damit fuer "
        f"{sum(1 for a in abw if a < 1e-6)} von {len(abw)} erreicht.",
        "",
        "### Formel oder Eingabe? Die Trennrechnung",
        "",
        "| Effekt | SE in der Lauf-DB | Herkunft in der DB | Herkunft der Autorenzahl | SE gedruckt | g mit DB-SE | g mit gedrucktem SE | \\|diff\\| gedruckt |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in konv:
        if e.get("se_gedruckt") is None:
            continue
        z.append("| {} | {:.6f} | `{}` | `{}` | {} | {:.9f} | {:.9f} | {:.2e} |".format(
            e["effekt"], e["se"], e.get("se_source_db") or "(leer)",
            e.get("se_source_soll") or "", e["se_gedruckt"], e["g"],
            e["g_mit_gedrucktem_se"], e["abweichung_gedruckt"]))
    z += [
        "",
        "`se_source` ist leer (das heisst: keine Aussage), weil die Lauf-DB "
        "vor der "
        "Migration geschrieben wurde; die Spalte ist additiv und alte Zeilen "
        "behalten ihren Wert. Neu gelesene Zeilen tragen sie: `reported`, "
        "wenn der Standardfehler im Text steht, `derived_from_ci`, wenn er aus "
        "den Grenzen kommt. `pooling._convert_to_g` gibt dann dem gedruckten "
        "SE den Vorrang (Patch `pooling_se_source_vorrang_20261208.md`).",
        "",
        "Der Unterschied ist **kein Formelfehler, sondern die Herkunft der "
        "Praezision**: der Extraktor hat den Standardfehler aus dem "
        "berichteten Intervall abgeleitet (`(2.12 + 1.6)/3.92 = 0.948997`), die "
        "Autorentabelle druckt `0.95`. Mit dem gedruckten SE trifft dieselbe "
        "Formel den publizierten Wert auf 1e-9 - belegt in "
        "`research_agent/tests/test_meta_convert.py`.",
        "",
        "Die Fallzahl je Arm stammt aus der Autorentabelle. Der Harness hat sie "
        "in diesen Zeilen **nicht** gelesen; die Konvertierung prueft damit die "
        "Formel, nicht die Extraktion. Ohne diese n bleibt die Zeile auf ihrer "
        "Rohskala - `standardize` konvertiert nur, was belegbar ist.",
        "",
        "## 4. Pool der sechs konvertierten Effekte",
        "",
    ]
    if "k" in pool:
        z += [
            "| Modell | k | g | 95 %-KI | tau^2 | I^2 |",
            "|---|---|---|---|---|---|",
            f"| REML | {pool['k']} | {pool['reml']['pooled']:.4f} | "
            f"[{pool['reml']['ci_low']:.4f}; {pool['reml']['ci_high']:.4f}] | "
            f"{pool['reml']['tau2_reml']:.4f} | {pool['reml']['i2']:.2f} % |",
            f"| HKSJ | {pool['k']} | {pool['hksj']['pooled']:.4f} | "
            f"[{pool['hksj']['ci_low']:.4f}; {pool['hksj']['ci_high']:.4f}] | "
            f"- | - |",
            "",
            f"Das ist eine Sensitivitaetsrechnung ueber {pool['k']} der 12 "
            "Effekte (S002/R001 wurde nie als `b = 0.014` gelesen), **nicht** "
            "der publizierte Pool - dort stehen k = 12 und g = 0.0226.",
            "",
        ]
    else:
        z += ["_Kein Pool: " + str(pool.get("hinweis")) + "_", ""]
    z += [
        "## 5. Skalenverteilung der Lauf-DB nach der Aenderung",
        "",
        "| Skala | Zeilen |",
        "|---|---|",
    ]
    for name, anzahl in sorted(daten["skalen"].items(), key=lambda kv: -kv[1]):
        z.append(f"| `{name}` | {anzahl} |")
    z += [
        "",
        "`hedges_g` bleibt hier bei den Zeilen stehen, die die Zutaten selbst "
        "tragen. Dass es nach der Aenderung nicht mehr sind, ist der Befund: "
        "die Luecke war die fehlende Fallzahl je Arm, nicht die Formel.",
        "",
    ]
    BERICHTE.mkdir(parents=True, exist_ok=True)
    (BERICHTE / "04_verifikation.md").write_text("\n".join(z), encoding="utf-8")
    (BERICHTE / "verifikation.json").write_text(
        json.dumps(daten, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    print("geschrieben:", BERICHTE / "04_verifikation.md")


def main() -> int:
    db = Database(str(DB_PFAD))
    vorher = zustand_vorher(db)["validierung"]

    fix = span_fix(db)
    nachher = validation.run_validation(db)
    konv = konvertiere(db)
    daten = {
        "span_fix": fix,
        "status_vorher": vorher["status"],
        "bloecke_vorher": len(vorher["blockers"]),
        "mismatch_vorher": _blocker_regeln(vorher).count("quote_mismatch"),
        "unbelegt_vorher": vorher["checks"]["effect_quotes"]["unsupported"],
        "validierung": nachher,
        "konvertierung": konv,
        "pool": pool_der_sechs(konv),
        "skalen": skalen(db),
    }
    bericht(daten)
    abw = [e["abweichung"] for e in konv["effekte"] if e.get("abweichung") is not None]
    print("Status:", vorher["status"], "->", nachher["status"])
    print("quote_mismatch:", daten["mismatch_vorher"], "->",
          _blocker_regeln(nachher).count("quote_mismatch"))
    print("konvertiert:", len(abw), "| max |diff|:", max(abw) if abw else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
