#!/usr/bin/env python3
"""Phase E4: Arm-Level-Validierung gegen die visuell gelesene Tabelle.

Read-only: keine Parser-, Gold- oder Scoring-Aenderung. Verglichen wird die
Content-Stream-Extraktion (Phase E3) mit den Originalwerten aus
``daten/phase4_originalwerte.json``, die am gerenderten Tabellenbild abgelesen
wurden.

Kennzahlen:

- Faktor-Precision: gedruckter Faktorkopf richtig?
- Outcome-Precision: gedrucktes Zeilenlabel richtig (normalisiert)?
- Arm-Precision: Study + Faktor + Stufe + Outcome richtig, Zelle eindeutig?
- Zahlen-Precision: M und SD exakt wie gedruckt?

Zusaetzlich: Verwechslungen (Wert existiert an einem anderen Arm derselben
Zeile) und Fehler nach Layouttyp.

Aufruf:
    .venv/bin/python.exe scripts/phase4_validierung.py
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.pdf_content import msd_zellen_contentstream  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
STICHPROBE = BASE / "daten" / "phase4_stichprobe.json"
ORIGINAL = BASE / "daten" / "phase4_originalwerte.json"
ZIEL = BASE / "daten" / "phase4_validierung.json"
BERICHT = BASE / "phase4_validierung_report.md"
TABELLE = "Table 2"


def norm(text: str) -> str:
    """Vergleichsform: Kleinschreibung, Bindestriche als Trenner."""
    roh = re.sub(r"[-\u2013\u2014]", " ", text or "")
    return re.sub(r"\s+", " ", roh).strip().lower()


def zahlen_gleich(a: str, b: str) -> bool:
    if a is None or b is None:
        return False
    if str(a).strip() == str(b).strip():
        return True
    try:
        return abs(float(str(a).replace(",", ".")) - float(str(b).replace(",", "."))) < 1e-9
    except ValueError:
        return False


def wilson(k: int, n: int, z: float = 1.959964) -> tuple:
    """Wilson-Intervall (95 %) ohne scipy."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    nenner = 1 + z * z / n
    mitte = (p + z * z / (2 * n)) / nenner
    rand = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / nenner
    return (max(0.0, mitte - rand), min(1.0, mitte + rand))


def main() -> int:
    pdf = STUDIEN / "S004.pdf"
    txt = pdf.with_suffix(".txt")
    text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
            if txt.exists() else "")
    stichprobe = json.loads(STICHPROBE.read_text(encoding="utf-8"))
    original = json.loads(ORIGINAL.read_text(encoding="utf-8"))

    zellen = [z for z in msd_zellen_contentstream(str(pdf), text)
              if z.tabelle == TABELLE]
    index = {}
    for zelle in zellen:
        index.setdefault((zelle.study, norm(zelle.zeile), zelle.faktor,
                          zelle.level), []).append(zelle)

    zeilen_werte = {}
    for zelle in zellen:
        zeilen_werte.setdefault((zelle.study, norm(zelle.zeile)), []).append(zelle)

    layout_je_id = {e["id"]: e["layout"] for e in stichprobe["arme"]}
    studie_je_id = {e["id"]: e["study"] for e in stichprobe["arme"]}

    geprueft = []
    for eintrag in original["arme"]:
        kandidaten = index.get((eintrag["study"], norm(eintrag["zeile"]),
                                eintrag["faktor"], eintrag["level"]), [])
        zelle = kandidaten[0] if len(kandidaten) == 1 else None
        treffer = {
            "id": eintrag["id"],
            "layout": layout_je_id.get(eintrag["id"], ""),
            "study_original": eintrag["study"],
            "zeile_original": eintrag["zeile"],
            "faktor_original": eintrag["faktor"],
            "level_original": eintrag["level"],
            "mittelwert_original": eintrag["mittelwert"],
            "streuung_original": eintrag["streuung"],
            "gefunden": len(kandidaten),
        }
        if zelle is None:
            treffer.update({"extraktion": None,
                            "study_ok": False, "faktor_ok": False,
                            "level_ok": False, "outcome_ok": False,
                            "arm_ok": False, "zahlen_ok": False,
                            "verwechslung": False, "befund": "keine eindeutige Zelle"})
            geprueft.append(treffer)
            continue

        study_ok = zelle.study == eintrag["study"]
        faktor_ok = zelle.faktor == eintrag["faktor"]
        level_ok = zelle.level == eintrag["level"]
        outcome_ok = norm(zelle.zeile) == norm(eintrag["zeile"])
        arm_ok = bool(zelle.arm) and study_ok and faktor_ok and level_ok and outcome_ok
        zahlen_ok = (zahlen_gleich(zelle.mittelwert, eintrag["mittelwert"])
                     and zahlen_gleich(zelle.streuung, eintrag["streuung"]))
        verwechslung = False
        if not zahlen_ok:
            # Steht der gelesene Wert an einem anderen Arm derselben Zeile?
            for andere in zeilen_werte.get((eintrag["study"], norm(eintrag["zeile"])), []):
                if (zahlen_gleich(andere.mittelwert, eintrag["mittelwert"])
                        and zahlen_gleich(andere.streuung, eintrag["streuung"])
                        and andere is not zelle):
                    verwechslung = True
                    break
        treffer.update({
            "extraktion": {"study": zelle.study, "zeile": zelle.zeile,
                           "faktor": zelle.faktor, "level": zelle.level,
                           "arm": zelle.arm, "mittelwert": zelle.mittelwert,
                           "streuung": zelle.streuung,
                           "slot_x": zelle.slot_x, "paar_x": zelle.paar_x,
                           "residuum": zelle.label_residuum},
            "study_ok": study_ok, "faktor_ok": faktor_ok, "level_ok": level_ok,
            "outcome_ok": outcome_ok, "arm_ok": arm_ok, "zahlen_ok": zahlen_ok,
            "verwechslung": verwechslung,
            "befund": "stimmt" if (arm_ok and zahlen_ok) else "abweichung",
        })
        geprueft.append(treffer)

    n = len(geprueft)

    def quote(feld):
        return sum(1 for e in geprueft if e[feld])

    kennzahlen = {
        "n": n,
        "faktor_precision": quote("faktor_ok") / n if n else 0.0,
        "outcome_precision": quote("outcome_ok") / n if n else 0.0,
        "arm_precision": quote("arm_ok") / n if n else 0.0,
        "zahlen_precision": quote("zahlen_ok") / n if n else 0.0,
        "vollstaendig": sum(1 for e in geprueft if e["arm_ok"] and e["zahlen_ok"]),
        "verwechslungen": sum(1 for e in geprueft if e["verwechslung"]),
        "abstentionen": sum(1 for e in geprueft if not e["arm_ok"]),
        "nicht_gefunden": sum(1 for e in geprueft if not e["gefunden"]),
    }
    for feld in ("faktor_precision", "outcome_precision", "arm_precision",
                 "zahlen_precision"):
        kennzahlen[feld + "_ci95"] = list(wilson(round(kennzahlen[feld] * n), n))

    je_layout = {}
    for layout in sorted({e["layout"] for e in geprueft}):
        teil = [e for e in geprueft if e["layout"] == layout]
        je_layout[layout] = {
            "n": len(teil),
            "vollstaendig": sum(1 for e in teil if e["arm_ok"] and e["zahlen_ok"]),
            "abweichungen": sum(1 for e in teil
                                if not (e["arm_ok"] and e["zahlen_ok"])),
        }

    ergebnis = {
        "pdf": pdf.name,
        "tabelle": TABELLE,
        "quelle_original": original["quelle"],
        "kennzahlen": kennzahlen,
        "je_layout": je_layout,
        "je_study": {s: sum(1 for e in geprueft if e["study_original"] == s)
                     for s in sorted({e["study_original"] for e in geprueft})},
        "ziele": [e for e in stichprobe["arme"]],
        "geprueft": geprueft,
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    md = ["# Phase E4: Arm-Level-Validierung (visuelle Referenz)", "",
          "Read-only: keine Parser-, Gold- oder Scoring-Aenderung. Referenz sind",
          "die am gerenderten Tabellenbild abgelesenen Originalwerte",
          "(`daten/phase4_originalwerte.json`), nicht die Extraktion.", "",
          "## 1. Kennzahlen", "",
          "| Kennzahl | Wert | 95 %-Intervall (Wilson) |", "|---|---:|---|"]
    for feld, name in (("faktor_precision", "Faktor-Precision"),
                       ("outcome_precision", "Outcome-Precision"),
                       ("arm_precision", "Arm-Precision"),
                       ("zahlen_precision", "Zahlen-Precision")):
        unten, oben = kennzahlen[feld + "_ci95"]
        md.append("| %s | %d / %d (%.1f %%) | %.1f-%.1f %% |" % (
            name, round(kennzahlen[feld] * n), n, 100 * kennzahlen[feld],
            100 * unten, 100 * oben))
    md += ["",
           "Vollstaendig richtig (Arm und Zahlen): **%d / %d**." % (
               kennzahlen["vollstaendig"], n),
           "Verwechslungen (Wert an einem anderen Arm derselben Zeile): %d." %
           kennzahlen["verwechslungen"],
           "Nicht gefundene Zellen: %d." % kennzahlen["nicht_gefunden"], "",
           "## 2. Nach Layouttyp", "",
           "| Layout | Arme | vollstaendig richtig | Abweichungen |",
           "|---|---:|---:|---:|"]
    for layout, werte in je_layout.items():
        md.append("| %s | %d | %d | %d |" % (
            layout, werte["n"], werte["vollstaendig"], werte["abweichungen"]))

    md += ["", "## 3. Einzelpruefung", "",
           "| ID | Study | Zeile (gedruckt) | Faktor / Stufe | Original M (SD) | Extraktion M (SD) | Study | Faktor | Stufe | Outcome | Arm | Zahlen |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in geprueft:
        extra = e["extraktion"]
        md.append("| %s | %s | %s | %s / %s | %s (%s) | %s | %s | %s | %s | %s | %s | %s |" % (
            e["id"], e["study_original"], e["zeile_original"].replace("|", "/"),
            e["faktor_original"], e["level_original"],
            e["mittelwert_original"], e["streuung_original"],
            ("%s (%s)" % (extra["mittelwert"], extra["streuung"])) if extra else "-",
            "ja" if e["study_ok"] else "NEIN",
            "ja" if e["faktor_ok"] else "NEIN",
            "ja" if e["level_ok"] else "NEIN",
            "ja" if e["outcome_ok"] else "NEIN",
            "ja" if e["arm_ok"] else "NEIN",
            "ja" if e["zahlen_ok"] else "NEIN"))

    abweichungen = [e for e in geprueft if not (e["arm_ok"] and e["zahlen_ok"])]
    md += ["", "## 4. Abweichungen", ""]
    if not abweichungen:
        md.append("Keine. Alle 20 gepruefte Arme stimmen in Study, Faktor, Stufe,")
        md.append("Outcome, Arm und beiden Zahlen mit dem Bild ueberein.")
    else:
        for e in abweichungen:
            md.append("- **%s** (%s / %s): Original %s (%s), Extraktion %s, Befund: %s" % (
                e["id"], e["zeile_original"], "%s/%s" % (e["faktor_original"],
                                                        e["level_original"]),
                e["mittelwert_original"], e["streuung_original"],
                ("%s (%s)" % (e["extraktion"]["mittelwert"],
                              e["extraktion"]["streuung"]))
                if e["extraktion"] else "-", e["befund"]))

    md += ["", "## 5. Abstinierte Faelle (ausserhalb der Stichprobe)", ""]
    for fall in original["abstinierte_faelle"]:
        md.append("- **%s / %s**: %s" % (fall["tabelle"], fall["zeile"],
                                         fall["befund"]))
    md += ["", "## 6. Grenzen", "",
           "- 20 von 88 Armen (23 %). Die Stichprobe ist geschichtet, aber klein;",
           "  das Wilson-Intervall ist bei 20/20 rund 83-100 %.",
           "- Referenz ist eine visuelle Lesung durch den Agenten, keine zweite",
           "  Person. Ein unabhaengiger Zweitleser waere die naechste Stufe.",
           "- Geprueft wurde Table 2; Table 3 ist eine wertegleiche Dublette und",
           "  zaehlt nicht als unabhaengige Beobachtung.",
           "- Die Behandlung/Kontrolle-Semantik (AI = Behandlung) stammt aus der",
           "  Goldtabelle, nicht aus dem Bild; geprueft ist die Spaltenidentitaet."]
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("n=%d vollstaendig=%d faktor=%d outcome=%d arm=%d zahlen=%d verwechslungen=%d"
          % (n, kennzahlen["vollstaendig"], quote("faktor_ok"),
             quote("outcome_ok"), quote("arm_ok"), quote("zahlen_ok"),
             kennzahlen["verwechslungen"]))
    print("je layout:", je_layout)
    print("geschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
