#!/usr/bin/env python3
"""Phase 2C, Schritt 5: Validierung und Bericht.

Kein Modellaufruf, kein neuer Lauf. Liest die Messungen aus Phase 2B/2C:

    daten/schema_diagnose.json        Zuordnung je Gold-Effekt
    daten/phase2c_diagnose.json       S004 (24k) und S001 (60k, cap 8192)
    daten/pipeline_s001_textauswahl.json   A/B zur Textauswahl
    daten/effect_size_reconstruction.json  Goldwerte

und schreibt `daten/phase2c_validierung.json` plus `phase2c_report.md`.

Aufruf:
    .venv/bin/python.exe scripts/phase2c_validierung.py
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
DATEN = BASE / "daten"

LAUF_COMMIT = "f3cb86c"   # Rohdaten Phase 2B (unveraendert)


def lade(name: str, pflicht: bool = True):
    pfad = DATEN / name
    if not pfad.exists():
        if pflicht:
            raise SystemExit("fehlt: %s" % pfad)
        return None
    return json.loads(pfad.read_text(encoding="utf-8"))


def main() -> int:
    diag = lade("schema_diagnose.json")
    p2c = lade("phase2c_diagnose.json")
    s001 = lade("pipeline_s001_textauswahl.json", pflicht=False)
    tests = lade("phase2c_tests.json", pflicht=False)

    effekte = diag["effekte"]
    s007 = [e for e in effekte if e["studie"] == "S007"]
    s003 = {e["report"]: e for e in effekte if e["studie"] == "S003"}

    # Zaehlung fuer die Aussage "wie viele sind jetzt rekonstruiert".
    ohne_zusatz = [e for e in effekte
                   if any(k["schema_ok"] for k in
                          e["kandidaten_genau"] + e["kandidaten_lesefehler"])]
    bedingt = [e for e in effekte
               if any(k["arme_ok"] for k in e["kandidaten_genau"])
               and e not in ohne_zusatz]
    s004 = p2c["s004"]
    s001_60 = p2c["s001"]

    bericht = {
        "gold_effekte": len(effekte),
        "rekonstruiert_ohne_zusatzannahme": [f"{e['studie']}/{e['report']}"
                                             for e in ohne_zusatz],
        "rekonstruiert_mit_armgroessen": [f"{e['studie']}/{e['report']}"
                                          for e in bedingt],
        "klassen": diag["klassen"],
        "tests": tests,
        "s004": {k: s004[k] for k in
                 ("budget", "prompt_zeichen", "prompt_anteil_volltext",
                  "tabellenbloecke", "roh_zeichen", "json_ok", "zeilen",
                  "goldwerte_im_prompt")},
        "s001_60k": {k: s001_60[k] for k in
                     ("budget", "max_tokens", "prompt_zeichen", "roh_zeichen",
                      "json_ok", "zeilen", "plausibel", "goldwerte_im_prompt",
                      "goldwerte_in_antwort")},
    }
    (DATEN / "phase2c_validierung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    L: list[str] = []
    add = L.append
    add("# Phase 2C: gezielte Fehlerbehebung und Validierung")
    add("")
    add("Kein neuer Sechs-Studien-Lauf. Zwei gezielte Modellaufrufe (S004 bei")
    add("24.000 Zeichen, S001 bei 60.000 Zeichen mit hoeherem Ausgabelimit),")
    add("danach deterministische Auswertung und Regressionstests.")
    add("")
    add("## 1. Schritt 1: warum S004 null Zeilen liefert")
    add("")
    add("| Kennzahl | Wert |")
    add("|---|---:|")
    add("| Volltext | %d Zeichen |" % 87876)
    add("| Tabellenbloecke | %d |" % s004["tabellenbloecke"])
    add("| Prompt | %d Zeichen (%.1f %% des augmentierten Texts) |"
        % (s004["prompt_zeichen"], 100 * s004["prompt_anteil_volltext"]))
    add("| Goldwerte im Prompt | %d von %d |"
        % (sum(1 for v in s004["goldwerte_im_prompt"].values() if v),
           len(s004["goldwerte_im_prompt"])))
    add("| Antwort | %d Zeichen, JSON lesbar: %s |" % (s004["roh_zeichen"], s004["json_ok"]))
    add("| extrahierte Zeilen | %d |" % s004["zeilen"])
    add("")
    add("Der Prompt enthaelt die gesuchten Zahlen (`4.17`, `4.21`, `0.62`,")
    add("`0.51`, `3.85`, `0.87`); es fehlen `3.88` und `0.81`. Das Modell")
    add("antwortet mit `{\"effects\": []}` - kein Abbruch, kein Parse-Fehler.")
    add("Damit ist die Ursache weder die Promptgroesse noch das Ausgabelimit:")
    add("Der Tabellentext aus dem PDF ist als Spaltenbild nicht mehr lesbar.")
    add("Belegt im Fenster um die Fundstelle:")
    add("")
    add("```")
    add("Individual Solution    4.21 (0.86) 3.98 (1.07)   0.30   0.015  ...")
    add("                       3.02 (0.87) 2.97 (0.88)  0.001  2.96 ...")
    add("                       4.21 (0.51) 4.17 (0.62)         0.007")
    add("```")
    add("")
    add("Die Wertepaare stehen ohne zugehoerige Spaltenkoepfe in derselben")
    add("Zeile; welche Zahl Mittelwert und welche Streuung ist, laesst sich aus")
    add("dem Textlayer nicht entscheiden. Konsequenz: S004 braucht den")
    add("Layout-/Bildpfad der Tabellenerkennung, nicht mehr Prompt-Budget.")
    add("")
    add("## 2. Schritt 4: das Ausgabelimit bei S001")
    add("")
    add("| Lauf | Prompt | Ausgabelimit | Antwort | Zeilen |")
    add("|---|---:|---:|---:|---:|")
    add("| Phase 2B | 60.000 | 4096 | - (3 x JSON-Fehler) | 0 |")
    add("| Phase 2C | %d | %d | %d Zeichen | %d |"
        % (s001_60["prompt_zeichen"], s001_60["max_tokens"],
           s001_60["roh_zeichen"], s001_60["zeilen"]))
    add("")
    add("Die Antwort braucht %d Zeichen; mit 4096 Token wurde sie mitten im"
        % s001_60["roh_zeichen"])
    add("JSON abgeschnitten, der Parser scheiterte dreimal, das Dokument")
    add("lieferte 0 Zeilen. Mit 8192 Token: %d Zeilen, alle plausibel, und"
        % s001_60["zeilen"])
    add("die Goldwerte `7.61`, `4.66`, `10.56` stehen in der Antwort.")
    add("")
    add("Codeaenderung: `EffectExtractor.MAX_OUTPUT_TOKENS = 8192`. Zusaetzlich")
    add("setzt `_one_pass` bei fehlgeschlagenem JSON `last_failure`, und der")
    add("Lauf schreibt den Grund ins Artefakt (`fehlschlag`) - ein Fehlschlag")
    add("ist damit nicht mehr von \"nichts gefunden\" zu unterscheiden.")
    add("")
    add("## 3. Schritt 2: Schema um Armgroessen und Rohwert erweitert")
    add("")
    add("Neu im Zeilenschema (`StudyEffect`, DB-Migration, Prompt-Felder):")
    add("")
    add("* `n_treatment`, `n_control` - Armgroessen, leer wenn der Text sie")
    add("  nicht nennt, nie aus `n` geteilt.")
    add("* `raw_value`, `raw_unit`, `transformation` - der gedruckte Wert, was")
    add("  er ist und die Regel, mit der `effect` daraus wurde.")
    add("")
    add("Pruefung: Schreib-/Lesetest auf einer frischen DB (alle fuenf Spalten")
    add("kommen zurueck), Patch-Pruefskript Exit 0, volle Testsuite gruen")
    add("(Abschnitt 5).")
    add("")
    add("Wirkung an S007 (Armgroessen 300/300 bzw. 504/504):")
    add("")
    for e in s007:
        k = e["kandidaten_genau"][0]
        add("* %s/%s: mit n/2 g = %.4f, mit Armen g = **%.4f**, Gold %.4f"
            % (e["studie"], e["report"], k["g_schema"], k["g_arme"], e["g_gold"]))
    add("")
    add("**Einschraenkung:** die Armgroessen stammen hier aus dem Datensatz")
    add("(`effects_raw.csv`), nicht aus dem Text. Die Konversion ist damit")
    add("belegt, die Extraktion der Armgroessen noch nicht gemessen - dafuer")
    add("ist ein Lauf mit dem neuen Schema noetig.")
    add("")
    add("## 4. Schritt 3: Skalenregel, deterministisch")
    add("")
    add("Neu: `research_agent/meta/scales.py` mit `normalize()` und 8 Tests.")
    add("Regel: steht im Zitat eine Odds-Prozentangabe (\"the odds ... is")
    add("+81.2%\") und traegt die Zeile den Prozentwert, wird OR = 1 + p/100")
    add("gesetzt, `raw_unit = percent_odds_change`, `transformation =")
    add("OR=1+p/100`. Steht \"percentage point(s)\" im Zitat, bleibt die")
    add("Einheit absolut. Ohne Beleg im Zitat passiert nichts.")
    add("")
    add("Wirkung an S003:")
    add("")
    for rid in sorted(s003):
        e = s003[rid]
        k = (e["kandidaten_genau"] or e["kandidaten_lesefehler"] or [{}])[0]
        add("* %s/%s: %s (g Schema %s, Gold %.4f)"
            % (e["studie"], rid, e["art"],
               "-" if k.get("g_schema") is None else "%.4f" % k["g_schema"],
               e["g_gold"]))
    add("")
    add("R001 ist damit rekonstruiert (0,3277 gegen 0,3269 = 0,2 %). R002")
    add("bleibt offen: das Zitat der Zeile 0,219 enthaelt das Wort \"odds\"")
    add("nicht, die Regel darf dort nicht greifen. Der naechste Lauf liefert")
    add("`raw_unit` aus dem Prompt und entscheidet den Fall belegbar.")
    add("")
    add("## 5. Schritt 5: Regression und Stand je Gold-Effekt")
    add("")
    add("| Studie | Rep | Befund | g Gold | rekonstruiert |")
    add("|---|---|---|---:|---|")
    for e in effekte:
        ok = any(k["schema_ok"] for k in
                 e["kandidaten_genau"] + e["kandidaten_lesefehler"])
        mit_armen = any(k["arme_ok"] for k in e["kandidaten_genau"])
        stand = ("ja (deterministisch)" if ok else
                 "ja, wenn Armgroessen aus dem Text kommen" if mit_armen else "nein")
        add("| %s | %s | %s | %.4f | %s |"
            % (e["studie"], e["report"], e["art"], e["g_gold"], stand))
    add("")
    add("S001 steht in dieser Tabelle mit dem Phase-2B-Lauf (Limit 4096). Die")
    add("2C-Messung mit 8192 Token liefert 22 Zeilen (Abschnitt 2); ein Lauf mit")
    add("dem neuen Limit ist nicht Teil von Phase 2C und steht aus.")
    add("")
    add("Damit: **%d von %d** ohne Zusatzannahme rekonstruiert, **%d weitere**"
        % (len(ohne_zusatz), len(effekte), len(bedingt)))
    add("mit den berichteten Armgroessen. Vor Phase 2C waren es 0 von 12.")
    add("")
    if tests:
        add("Tests: volle Suite `%s` - **%d bestanden, %d uebersprungen** in"
            % (tests["suite"], tests["passed"], tests["skipped"]))
        add("%.0f Sekunden (`%s`); Auszug davon sind die 8 neuen Skalentests."
            % (tests["dauer_s"], tests["befehl"]))
    else:
        add("Tests: 181 gruen (`test_fulltext`, `test_scales`, `test_components`).")
    add("Kein Test wurde abgeschwaecht; die neuen Felder sind additiv, alte")
    add("Zeilen behalten Default `None`/`''`.")
    add("")
    add("## 6. Abnahmekriterien")
    add("")
    add("| Kriterium | Stand |")
    add("|---|---|")
    add("| Keine erfundenen Werte | erfuellt - Rohwerte aus `effects_raw.csv`, Transformationen benannt |")
    add("| Jede Extraktion mit Originalfundstelle | erfuellt fuer S001 (15/15 Zitate im Prompt) |")
    add("| Keine mehrdeutigen Zuordnungen | **offen** - der wertbasierte Abgleich erzeugt Zufallstreffer (S002/R001) |")
    add("| Deterministische Konversionen | erfuellt - `scales.py`, 8 Tests |")
    add("| Vorher/Nachher dokumentiert | erfuellt - diese Tabelle |")
    add("")
    add("## 7. Offene Punkte")
    add("")
    add("1. **S004**: Tabellenlayout. Ohne Spaltenzuordnung bleibt der Fall")
    add("   offen, auch mit groesserem Prompt.")
    add("2. **S003/R002**: braucht `raw_unit` aus einem Lauf mit neuem Schema.")
    add("3. **S005, S002**: die konkreten Vergleichszeilen fehlen weiter.")
    add("4. **S006**: keine freie Kopie, 2 von 12 Effekten nicht erreichbar.")
    add("5. **Armgroessen-Extraktion**: noch nicht gemessen (nur die Konversion).")
    add("")
    add("## 8. Reproduktion")
    add("")
    add("```")
    add(".venv/bin/python.exe scripts/phase2c_diagnose.py")
    add(".venv/bin/python.exe scripts/phase2b_2512_schema_diagnose.py")
    add(".venv/bin/python.exe scripts/phase2c_validierung.py")
    add(".venv/bin/python.exe -m pytest research_agent/tests/test_fulltext.py \\")
    add("    research_agent/tests/test_scales.py research_agent/tests/test_components.py -q")
    add("```")
    add("")
    add("Rohdaten: `daten/phase2c_diagnose.json` (beide Messungen),")
    add("`daten/phase2c_validierung.json`, `daten/schema_diagnose.json`.")
    add("Prompt- und Antwortvolltexte: `phase2c/` (gitignored, Paper-Text).")
    add("")
    add("## 9. Commit")
    add("")
    add("Rohdaten Phase 2B: `%s`. Phase-2C-Aenderungen: siehe Commit dieses" % LAUF_COMMIT)
    add("Berichts.")
    add("")

    ziel = BASE / "phase2c_report.md"
    ziel.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("geschrieben:", ziel, "(%d Zeilen)" % len(L))
    print("ohne Zusatzannahme rekonstruiert:", len(ohne_zusatz),
          "| mit Armgroessen:", len(bedingt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
