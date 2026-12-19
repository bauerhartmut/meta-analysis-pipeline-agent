"""CLI der Meta-Pipeline: ``python -m research_agent.meta run …``.

Ein Aufruf startet die vollstaendige Metaanalyse (Suche, Screening,
Volltextpruefung, Doppellektuere, Pooling, R-Abgleich, Manuskript). Die
Themenwoerter kommen aus den PICO-Optionen; dieses Modul kennt kein Thema.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys


def _pico(args) -> dict:
    return {"population": args.population or "",
            "intervention": args.intervention or "",
            "comparison": args.vergleich or "",
            "outcome": args.outcome or ""}


def _run(args) -> int:
    from .orchestrator import run_autonomous_meta_analysis

    ergebnis = asyncio.run(run_autonomous_meta_analysis(
        args.frage, _pico(args), args.verzeichnis,
        max_studien=args.max_studien, mit_modell=not args.ohne_modell,
        mit_r=not args.ohne_r, modus=args.mode, review_port=args.port))
    print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    if ergebnis.get("status") == "aborted":
        return 4
    return 0 if (ergebnis.get("blocker") or 0) == 0 else 3


def _review(args) -> int:
    from .orchestrator import pruefe_metaanalyse

    ergebnis = asyncio.run(pruefe_metaanalyse(
        args.manuskript, args.volltexte, args.verzeichnis,
        mit_modell=not args.ohne_modell, mit_r=not args.ohne_r,
        max_studien=args.max_studien))
    print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    return 0 if (ergebnis.get("major") or 0) == 0 else 3


def _studio(args) -> int:
    from .studio_ui import starte

    starte(port=args.port, basis=args.basis or None, waechter=True)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m research_agent.meta",
        description="Autonome Metaanalyse: Suche bis Manuskript in einem Lauf.")
    unter = parser.add_subparsers(dest="befehl")
    run = unter.add_parser("run", help="vollstaendige Metaanalyse starten")
    run.add_argument("--frage", required=True,
                     help="Forschungsfrage in einem Satz")
    run.add_argument("--population", default="", help="PICO: Population")
    run.add_argument("--intervention", default="", help="PICO: Intervention")
    run.add_argument("--vergleich", default="", help="PICO: Comparison")
    run.add_argument("--outcome", default="", help="PICO: Outcome (dichotom)")
    run.add_argument("--verzeichnis", required=True,
                     help="isoliertes Lauf-Verzeichnis")
    run.add_argument("--max-studien", type=int, default=8,
                     help="hoechstens so viele Studien lesen")
    run.add_argument("--ohne-modell", action="store_true",
                     help="kein Modellaufruf (nur deterministische Schritte)")
    run.add_argument("--ohne-r", action="store_true",
                     help="keine Gegenrechnung in R metafor")
    run.add_argument("--mode", choices=("autonom", "hybrid"),
                     default="autonom", dest="mode",
                     help="autonom: bis zum Manuskript; hybrid: Pause nach "
                          "Extraktion und Pruefung, dann Pooling")
    run.add_argument("--port", type=int, default=8765,
                     help="Port der lokalen Pruef-Oberflaeche (nur hybrid)")
    audit = unter.add_parser(
        "review", help="Manuskript gegen die Volltexte der Primaerstudien "
                       "pruefen (Metaanalyse-Auditor)")
    audit.add_argument("--manuskript", required=True,
                       help="zu pruefendes Manuskript (md, txt oder pdf)")
    audit.add_argument("--volltexte", required=True,
                       help="Verzeichnis mit den Volltexten (PMCID.txt)")
    audit.add_argument("--verzeichnis", required=True,
                       help="Verzeichnis fuer Bericht und Lauf-DB")
    audit.add_argument("--max-studien", type=int, default=None,
                       help="hoechstens so viele Studien pruefen")
    audit.add_argument("--ohne-modell", action="store_true",
                       help="Behauptungen aus der Markdown-Tabelle lesen")
    audit.add_argument("--ohne-r", action="store_true",
                       help="keine Gegenrechnung in R metafor")
    studio = unter.add_parser(
        "studio", help="Meta-Analysis Studio: Projekte, Pipeline, API-Konfiguration")
    studio.add_argument("--port", type=int, default=8765,
                        help="Port der Oberflaeche (Bindung nur 127.0.0.1)")
    studio.add_argument("--basis", default="",
                        help="Basisordner der Projekte (Standard data/projekte)")
    args = parser.parse_args(argv)
    if args.befehl == "run":
        return _run(args)
    if args.befehl == "review":
        return _review(args)
    if args.befehl == "studio":
        return _studio(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
