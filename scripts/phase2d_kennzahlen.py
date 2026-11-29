#!/usr/bin/env python3
"""Phase 2D, Schritt 5: drei getrennte Kennzahlen statt einer Zahl.

    Extraktionsrate  - wurde eine Zeile mit dem passenden Rohwert gefunden?
    Rekonstruktionsrate - liess sich daraus ein Effekt rechnen?
    Reproduktionsrate R - stimmt der gerechnete Effekt mit dem Goldwert
                          innerhalb der Toleranz?

R bezieht sich nur auf die reproduzierbaren Gold-Effekte. Goldfehler und
fehlende Quellen stehen separat und zaehlen nicht in den Nenner.

Aufruf:
    .venv/bin/python.exe scripts/phase2d_kennzahlen.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
ZIEL = DATEN / "phase2d_kennzahlen.json"
BERICHT = BASE / "phase2d_kennzahlen.md"

# Goldwert belegt falsch: der Datensatz fuehrt g = 0,0055 (Einheitenfehler),
# die Arbeit selbst 0,3834. Nicht reproduzierbar, also nicht im Nenner.
GOLDFEHLER = {("S001", "R001")}
# Der korrigierte Wert steht in reproduction_report.md (Datensatz-Einheiten-
# fehler: g = 0,0055 statt 0,3834). Hier nur zum Vergleich, nie als Gold.
KORRIGIERT = {("S001", "R001"): 0.3834}
OHNE_QUELLE = "Studie nicht im Lauf"


def prozent(zaehler: int, nenner: int) -> str:
    return "%d / %d = %.0f %%" % (zaehler, nenner,
                                  100.0 * zaehler / nenner) if nenner else "0 / 0"


def main() -> int:
    diag = json.loads((DATEN / "schema_diagnose.json").read_text(encoding="utf-8"))
    extraktion = json.loads((DATEN / "pipeline_extraktion.json").read_text(encoding="utf-8"))

    effekte = diag["effekte"]
    zeilen = [z for d in extraktion.get("dokumente", [])
              for z in (d.get("zeilen") or [])]

    goldfehler = [e for e in effekte if (e["studie"], e["report"]) in GOLDFEHLER]
    ohne_quelle = [e for e in effekte if e["art"].startswith(OHNE_QUELLE)]
    reproduzierbar = [e for e in effekte
                      if e not in goldfehler and e not in ohne_quelle]

    extrahiert = [e for e in reproduzierbar if e.get("extrahiert")]
    rekonstruiert = [e for e in extrahiert if e.get("rekonstruiert")]
    getroffen = [e for e in rekonstruiert if e.get("stimmt")]

    n = len(reproduzierbar)
    kennzahlen = {
        "gold_effekte": len(effekte),
        "goldfehler": [{"studie": e["studie"], "report": e["report"],
                        "g_gold": e["g_gold"]} for e in goldfehler],
        "ohne_quelle": [{"studie": e["studie"], "report": e["report"]}
                        for e in ohne_quelle],
        "reproduzierbare": n,
        "extrahiert": len(extrahiert),
        "rekonstruiert": len(rekonstruiert),
        "getroffen": len(getroffen),
        "extraktionsrate": round(len(extrahiert) / n, 4) if n else None,
        "rekonstruktionsrate": round(len(rekonstruiert) / n, 4) if n else None,
        "rekonstruktionsrate_unter_extrahierten":
            round(len(rekonstruiert) / len(extrahiert), 4) if extrahiert else None,
        "reproduktionsrate_R": round(len(getroffen) / n, 4) if n else None,
        "zeilen": {
            "gesamt": len(zeilen),
            "mit_armgroessen": sum(1 for z in zeilen
                                   if z.get("n_treatment") and z.get("n_control")),
            "mit_roheinheit": sum(1 for z in zeilen if str(z.get("raw_unit") or "")),
            "mit_zitat": sum(1 for z in zeilen if z.get("quote")),
        },
        "je_effekt": [{
            "studie": e["studie"], "report": e["report"], "g_gold": e["g_gold"],
            "g_rekonstruiert": e.get("g_rekonstruiert"),
            "extrahiert": e.get("extrahiert"), "rekonstruiert": e.get("rekonstruiert"),
            "stimmt": e.get("stimmt"), "art": e["art"],
        } for e in effekte],
    }
    ZIEL.write_text(json.dumps(kennzahlen, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    z = kennzahlen["zeilen"]
    md = []
    a = md.append
    a("# Phase 2D: drei getrennte Kennzahlen\n")
    a("Basis: der Lauf mit Armgraessen- und Rohwert-Schema (`pipeline_extraktion.json`,")
    a("`schema_diagnose.json`). Zahlen kommen aus den Artefakten, nicht aus")
    a("einer Zuordnungstabelle.\n")
    a("## Nenner\n")
    a("| Gruppe | Anzahl | Effekte |")
    a("|---|---:|---|")
    a("| Gold-Effekte gesamt | %d | - |" % len(effekte))
    a("| davon Goldfehler (Datensatz) | %d | %s |" % (
        len(goldfehler), ", ".join("%s/%s (g = %.4f)" % (e["studie"], e["report"],
                                                        e["g_gold"])
                                  for e in goldfehler) or "-"))
    a("| davon ohne Quelle | %d | %s |" % (
        len(ohne_quelle), ", ".join("%s/%s" % (e["studie"], e["report"])
                                    for e in ohne_quelle) or "-"))
    a("| **reproduzierbar (Nenner R)** | **%d** | - |" % n)
    a("")
    a("## Kennzahlen\n")
    a("| Kennzahl | Wert |")
    a("|---|---|")
    a("| Extraktionsrate (Zeile mit passendem Rohwert gefunden) | %s |"
      % prozent(len(extrahiert), n))
    a("| Rekonstruktionsrate (Effekt daraus gerechnet) | %s |"
      % prozent(len(rekonstruiert), n))
    a("| davon unter den extrahierten | %s |"
      % prozent(len(rekonstruiert), len(extrahiert)))
    a("| **Reproduktionsrate R** (Treffer in Toleranz) | **%s** |"
      % prozent(len(getroffen), n))
    a("")
    a("## Zeilenebene (was der Lauf tatsaechlich lieferte)\n")
    a("| Kennzahl | Wert |")
    a("|---|---:|")
    a("| Zeilen insgesamt | %d |" % z["gesamt"])
    a("| mit Armgraessen (`n_treatment` und `n_control`) | %d |" % z["mit_armgroessen"])
    a("| mit Roheinheit (`raw_unit`) | %d |" % z["mit_roheinheit"])
    a("| mit Zitat | %d |" % z["mit_zitat"])
    a("")
    a("Das Artefakt traegt den Zitattext, nicht das Ergebnis der")
    a("Zitatpruefung - 'mit Zitat' heisst also nicht 'verifiziert'.")
    a("")
    a("## Je Gold-Effekt\n")
    a("| Studie | Rep | g Gold | g gerechnet | extrahiert | gerechnet | Treffer | Befund |")
    a("|---|---|---:|---:|:--:|:--:|:--:|---|")
    for e in kennzahlen["je_effekt"]:
        g = e["g_rekonstruiert"]
        a("| %s | %s | %.4f | %s | %s | %s | %s | %s |" % (
            e["studie"], e["report"], e["g_gold"],
            "-" if g is None else "%.4f" % g,
            "ja" if e["extrahiert"] else "nein",
            "ja" if e["rekonstruiert"] else "nein",
            "ja" if e["stimmt"] else "nein",
            e["art"][:44]))
    a("")
    a("## Goldfehler: was daraus folgt\n")
    for e in goldfehler:
        g = next((k["g_rekonstruiert"] for k in kennzahlen["je_effekt"]
                  if (k["studie"], k["report"]) == (e["studie"], e["report"])), None)
        korr = KORRIGIERT.get((e["studie"], e["report"]))
        if g is None or korr is None:
            a("- %s/%s: kein rekonstruierter Wert, kein Vergleich"
              % (e["studie"], e["report"]))
            continue
        rel = abs(g - korr) / abs(korr)
        a("- %s/%s: g gerechnet %.4f, Goldwert im Datensatz %.4f (falsch)."
          % (e["studie"], e["report"], g, e["g_gold"]))
        a("  Gegen den in der Arbeit berichteten Wert %.4f betraegt die"
          % korr)
        a("  Abweichung %.1f %% - %s der 1-%%-Toleranz."
          % (100.0 * rel, "innerhalb" if rel <= 0.01 else "ausserhalb"))
    a("")
    a("## Grenze der Kennzahlen\n")
    a("Extraktion heisst hier: eine Zeile traegt den Rohwert des Effekts")
    a("(mit dokumentierten Lesarten und 0,5 % Lesetoleranz). Die Zuordnung")
    a("ist damit noch **wertbasiert** - Phase 2D, Schritt 3 (eindeutige")
    a("Zuordnung ueber Studien-ID, Outcome, Messzeitpunkt, Arme und")
    a("Effektmass) ist nicht gebaut. Ein Zufallstreffer wie S002/R001 waere")
    a("in dieser Kennzahl als Extraktion gezaehlt.\n")
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("reproduzierbar: %d von %d (Goldfehler %d, ohne Quelle %d)"
          % (n, len(effekte), len(goldfehler), len(ohne_quelle)))
    print("extrahiert %s | rekonstruiert %s | R %s"
          % (prozent(len(extrahiert), n), prozent(len(rekonstruiert), n),
             prozent(len(getroffen), n)))
    print("Zeilen: %d gesamt, %d mit Armen, %d mit Roheinheit, %d mit Zitat"
          % (z["gesamt"], z["mit_armgroessen"], z["mit_roheinheit"],
             z["mit_zitat"]))
    print("geschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
