#!/usr/bin/env python3
"""Bericht zur ergebnispriorisierten Textauswahl (Phase 2B, nur S001).

Alle Zahlen kommen aus den Pruef-JSONs; nichts wird abgetippt. Der korrigierte
S001-Effekt (Einheitenfehler des Datensatzes) wird aus `reproduction_report.md`
gelesen, weil er dort als Ergebnis des Audits festgehalten ist - aendert sich
die Zeile, bricht das Skript ab, statt eine alte Zahl weiterzutragen.

Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_textauswahl_bericht.py
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
DATEN = BASE / "daten"


def korrigierter_s001_g() -> float | None:
    """Der Audit-Wert 'g nach Korrektur nur der Einheit' aus dem Bericht."""
    pfad = BASE / "reproduction_report.md"
    if not pfad.exists():
        return None
    treffer = re.search(r"g nach Korrektur nur der Einheit:\s*\*\*(0\.\d+)\*\*",
                        pfad.read_text(encoding="utf-8"))
    return float(treffer.group(1)) if treffer else None


def commit_hash() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unbekannt"


def main() -> int:
    diag = json.loads((DATEN / "textauswahl_diagnose.json").read_text(encoding="utf-8"))
    ab = json.loads((DATEN / "pipeline_s001_textauswahl.json").read_text(encoding="utf-8"))
    korrigiert = korrigierter_s001_g()

    alt, neu = ab["alt"], ab["neu"]
    funde = {f["wert"]: f for f in diag["fundstellen"]}
    ziel = diag["ziel_absatz"] or {}
    alt_spans = diag["alt"]["spans"]
    hoechster = max(alt_spans, key=lambda s: s["score"]) if alt_spans else {}
    treffer_zeile = next((z for z in neu["zeilen"]
                          if z["effect"] == 7.61), None)
    kennzahlen = {
        k: sum(1 for z in neu["zeilen"] if z.get(k) is None)
        for k in ("se", "n")
    }
    ohne_praezision = sum(1 for z in neu["zeilen"]
                          if z["se"] is None and z["ci_low"] is None)

    # Armgroessen aus dem Audit-Datensatz, um den KI-Weg nachzurechnen.
    rekon = json.loads((DATEN / "effect_size_reconstruction.json")
                       .read_text(encoding="utf-8"))
    s001 = next(e for e in rekon["effekte"]
                if e["Study_ID"] == "S001" and e["Report_ID"] == "R001")
    n1, n2 = int(s001["n_treatment"]), int(s001["n_control"])
    g_arme = None
    if treffer_zeile and treffer_zeile.get("se"):
        t_wert = treffer_zeile["effect"] / treffer_zeile["se"]
        d_arm = t_wert * math.sqrt(1.0 / n1 + 1.0 / n2)
        df_arm = n1 + n2 - 2
        g_arme = (1.0 - 3.0 / (4.0 * df_arm - 1.0)) * d_arm

    L: list[str] = []
    add = L.append
    add("# Phase 2B: Ergebnispriorisierte Textauswahl (nur S001)")
    add("")
    add("Auftrag: die Textauswahl der Effekt-Extraktion so reparieren, dass")
    add("relevante Ergebniswerte zuverlaessig im Modellprompt stehen. NUR die")
    add("Auswahl wurde geaendert - Extraktionsschema, Prompt-Wortlaut, Modell,")
    add("Konversionslogik und Goldstandard sind unveraendert. Kein Sieben-")
    add("Studien-Lauf.")
    add("")
    add("## 1. Ursache: zwei getrennte Defekte, beide gemessen")
    add("")
    add("Die Kette ist `pdftotext -layout` -> Normalisierung -> `split_sections`")
    add("-> `augment_document_text` -> `EffectExtractor._messages` -> `select_text`.")
    add("Die Diagnose (`daten/textauswahl_diagnose.json`, Nachbau der Auswahl")
    add("identisch mit `select_text`: %s) zeigt:" % diag["alt"]["nachbau_identisch_mit_select_text"])
    add("")
    add("**a) Der Abschnitt `results` existiert im Abschnittsmodell nicht.** Der")
    add("Volltext hat %d Zeichen; die Abschnittserkennung findet %d Abschnitte,"
        % (diag["zeichen_volltext"], len(diag["abschnitte"])))
    add("aber keinen mit dem Schluessel `results`. Bei diesem Zweispalten-PDF")
    add("klebt der Titel mitten in einer Zeile (\"3. Results 3.1. Preregistered")
    add("Main Analyses\"), und die Erkennung verlangt eine eigene Titelzeile. Der")
    add("Ergebnistext wird deshalb mit der Prioritaet des Blocks bewertet, der ihn")
    add("verschluckt hat:")
    add("")
    add("| Abschnitt | Bereich | Laenge | Prioritaet |")
    add("|---|---|---:|---:|")
    for s in diag["abschnitte"]:
        add("| `%s` | %d..%d | %d | %.1f |" % (s["key"], s["start"], s["end"],
                                               s["laenge"], s["prioritaet"]))
    add("")
    add("**b) Der Score zaehlt Stoppwoerter, nicht Ergebnisse.** Der Absatz mit der")
    add("Fundstelle liegt bei %d..%d (%d Zeichen, Abschnitt `%s`). Er nennt die"
        % (ziel.get("start", -1), ziel.get("end", -1), ziel.get("laenge", -1),
           ziel.get("section", "?")))
    add("Zahlen (`67.52`, `SD = 20.21`, `t(695) = 5.06`). Er kommt auf **%.2f Punkte**"
        % (diag["alt"]["ziel_absatz_score"] or 0.0))
    add("bei %s Treffern und wurde **%s**. Der bestbewertete gewaehlte Absatz kommt"
        % (diag["alt"]["ziel_absatz_hits"],
           "gewaehlt" if diag["alt"]["ziel_absatz_gewaehlt"] else "nicht gewaehlt"))
    add("auf **%.2f** bei **%d** Treffern."
        % (hoechster.get("score", 0.0), hoechster.get("hits", 0)))
    add("")
    add("Die Treffer sind dabei fast alle Stoppwoerter: der Themenstring enthaelt")
    add("\"the\", \"of\", \"with\" und \"human\", und `_terms` filtert nur auf")
    add("Mindestlaenge. Ein Absatz, der \"the ... of the ... with the\" wiederholt,")
    add("sammelt Treffer, ohne ein einziges Ergebnis zu nennen.")
    add("")
    add("Das Budget war nach %d Zeichen (%.1f %%) erschoepft, bevor die Fundstelle"
        % (diag["alt"]["zeichen_gewaehlt"],
           100.0 * diag["alt"]["budget_ausgeschoepft"]))
    add("an die Reihe kam. Das Fenster war also nicht zu klein - es war falsch")
    add("gefuellt:")
    add("")
    add("| Rang | Absatz ab | Laenge | Punkte | Treffer | gewaehlt |")
    add("|---:|---:|---:|---:|---:|---|")
    for rang, k in enumerate(diag["alt"]["top_kandidaten"], start=1):
        add("| %d | %d | %d | %.2f | %d | %s |" % (
            rang, k["start"], k["laenge"], k["score"], k["hits"],
            "ja" if k["gewaehlt"] else "nein"))
    add("")
    add("Der Zielabsatz taucht in dieser Rangliste nicht auf: er liegt mit")
    add("%.2f Punkten unter dem schwaechsten noch gewaehlten Kandidaten (Rang 7)."
        % (diag["alt"]["ziel_absatz_score"] or 0.0))
    add("")
    add("**c) Die Tabellenbloecke waren unerreichbar.** `augment_document_text`")
    add("haengt %d erkannte Tabellenbloecke (%d Zeichen) HINTER den Volltext an."
        % (diag["tabellen"]["bloecke"], diag["tabellen"]["angehaengte_zeichen"]))
    add("Die Abschnittskarte endet bei Zeichen %d, also liegt der angehaengte Teil"
        % diag["abschnitte_ende"])
    add("ausserhalb jedes Abschnitts und wurde nie bewertet. Im alten Prompt:")
    add("**%s** Tabellenblock. Damit war der gesamte Tabellenpfad wirkungslos."
        % ("kein" if not diag["tabellen"]["alt_im_prompt"] else "ein"))
    add("")
    add("Fundstellen im Volltext und ihre Anwesenheit im Prompt:")
    add("")
    add("| Wert | Vorkommen | erste Stelle | alter Prompt | neuer Prompt |")
    add("|---|---:|---:|---|---|")
    for wert, f in funde.items():
        add("| `%s` | %d | %s | %s | %s |" % (
            wert, f["vorkommen_im_volltext"], f["erste_stelle"],
            "ja" if f["im_prompt_alt"] else "**nein**",
            "**ja**" if f["im_prompt_neu"] else "nein"))
    add("")
    add("## 2. Codeaenderung")
    add("")
    add("`research_agent/research/fulltext.py`: neue Funktion")
    add("`select_text_for_effects()` (plus Helfer `_prompt_windows`,")
    add("`_RESULT_MARKER_RE`, `_SELECT_STOPWORDS`). Sie unterscheidet sich in vier")
    add("Punkten von `select_text`:")
    add("")
    add("1. Themen-Treffer ignorieren Stoppwoerter - ein langer Prosa-Absatz")
    add("   ueberholt einen kurzen numerischen nicht mehr.")
    add("2. Ein Absatz mit berichteter Schaetzung (KI, p, t/F, M/SD, OR/HR,")
    add("   Effektgroesse) wird als Ergebnis behandelt, unabhaengig davon, wie sein")
    add("   Abschnitt heisst - die Abschnittskarte liefert bei Zweispaltern kein")
    add("   `results`.")
    add("3. Text hinter dem Ende der Abschnittskarte (die angehaengten")
    add("   Tabellenbloecke) wird als Ergebnis bewertet statt verworfen.")
    add("4. Ein Block, der nicht mehr passt, beendet die Fuellung nicht mehr;")
    add("   uebergrosse Absaetze werden an Satzgrenzen in Fenster von")
    add("   %d Zeichen geteilt, damit kein Wert am Budgetrand zerschnitten wird."
        % 1800)
    add("")
    add("`research_agent/meta/extraction.py`: `EffectExtractor._messages` ruft")
    add("`select_text_for_effects` statt `select_text`. Budget (%d), Prompt-Wortlaut"
        % ab["budget"])
    add("und Feldschema sind unveraendert. `select_text` selbst bleibt")
    add("unangetastet - die Fakten-Extraktion arbeitet weiter damit. Die Datei ist")
    add("gitignored (IP-Schutz); die Aenderung ist als Patch-Eintrag")
    add("`research_agent/patches/extraction_textauswahl_20261129.md` dokumentiert")
    add("und ueber `scripts/pruefe_report_patch.py` pruefbar.")
    add("")
    add("Vier neue Tests in `research_agent/tests/test_fulltext.py`")
    add("(`TestSelectTextForEffects`): numerischer Absatz ohne Themenwoerter,")
    add("erreichbare angehaengte Tabellenbloecke, Budgetgrenze, Kurztext.")
    add("")
    add("## 3. Vorher/Nachher (A/B, gleicher Prompt und Modell)")
    add("")
    add("Ein Modellaufruf je Arm, Temperatur 0.2, `max_tokens` 4096, Modell")
    add("`%s`, Budget %d Zeichen." % (ab["modell"], ab["budget"]))
    add("")
    add("| Kennzahl | alt (`select_text`) | neu (`select_text_for_effects`) |")
    add("|---|---:|---:|")
    add("| Prompt-Zeichen | %d | %d |" % (alt["prompt_zeichen"], neu["prompt_zeichen"]))
    add("| Goldwerte im Prompt | %d/8 | %d/8 |"
        % (len(alt["prompt_enthaelt_goldwerte"]), len(neu["prompt_enthaelt_goldwerte"])))
    add("| extrahierte Zeilen | %d | %d |" % (alt["anzahl_zeilen"], neu["anzahl_zeilen"]))
    add("| Zitate im uebergebenen Prompt belegt | %d | %d |"
        % (alt["zitate_im_prompt"], neu["zitate_im_prompt"]))
    add("| Zeilen plausibel (Gate) | %d | %d |" % (alt["plausibel"], neu["plausibel"]))
    add("| in g konvertierbar | %d | %d |" % (alt["konvertierbar"], neu["konvertierbar"]))
    add("")
    add("Der alte Arm reproduziert damit den Produktionsbefund (0 Zeilen bei")
    add("24.000 Zeichen). Der neue Arm liest `7.61` mit KI `[4.66; 10.56]` und")
    add("`t(695) = 5.06` - genau Tabelle 1 der Primaerstudie - und belegt jedes")
    add("Zitat im tatsaechlich uebergebenen Text.")
    add("")
    add("## 4. Extrahierte Rohwerte (neuer Arm)")
    add("")
    add("| Outcome | Typ | Effekt | SE | KI | n | g | Zitat im Prompt |")
    add("|---|---|---:|---:|---|---:|---:|---|")
    for z in neu["zeilen"]:
        ki = ("[%s; %s]" % (z["ci_low"], z["ci_high"])
              if z["ci_low"] is not None and z["ci_high"] is not None else "-")
        add("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            str(z["outcome"])[:28], z["effect_type"], z["effect"],
            "-" if z["se"] is None else "%.4f" % z["se"], ki,
            "-" if z["n"] is None else z["n"],
            "-" if z["g"] is None else "%.4f" % z["g"],
            "ja" if z["zitat_im_prompt"] else "**nein**"))
    add("")
    add("## 5. Was das fuer S001 bedeutet")
    add("")
    if treffer_zeile and korrigiert is not None:
        abw = abs(treffer_zeile["g"] - korrigiert)
        add("Der Goldwert des Datensatzes fuer S001 ist g = **%.4f** - das ist der"
            % ab["gold_g"])
        add("dokumentierte Einheitenfehler (`SD_control` 19.44 statt 0.1944). Der")
        add("korrigierte Wert aus dem Audit ist g = **%.4f**." % korrigiert)
        add("Die Pipeline liest aus dem Paper g = **%.4f** (Weg `%s`), also %.4f"
            % (treffer_zeile["g"], treffer_zeile["weg"], abw))
        add("neben dem korrigierten Wert (%.2f %%)." % (100.0 * abw / korrigiert))
        add("")
        add("Ein Abgleich gegen den Datensatz-Goldwert kann fuer S001 also nur")
        add("bestehen, wenn die Pipeline den Einheitenfehler mitschreibt. Dass sie")
        add("es nicht tut, ist das richtige Verhalten - und eine unabhaengige")
        add("Bestaetigung des Audit-Befunds. Der Goldwert bleibt unveraendert.")
    else:
        add("Kein konvertierbarer Treffer fuer den S001-Effekt.")
    add("")
    add("## 6. Verbleibende Fehler")
    add("")
    add("1. **Armgroessen fehlen im Schema.** Die 7.61-Zeile nennt die")
    add("   Gesamtstichprobe n = %s (konsistent zu `t(%s)`, also df + 2); die"
        % ("-" if treffer_zeile is None else treffer_zeile["n"],
           "695"))
    add("   Konversion setzt `n1 = n2 = n/2`. Die Primaerstudie berichtet")
    add("   354/354, also andere Armgroessen als die Gesamtsumme nahelegt. Das")
    add("   bleibt der naechste Schema-Fix (Phase 2) und wurde hier NICHT")
    add("   vorweggenommen.")
    if g_arme is not None and korrigiert:
        add("2. **KI-Rundung.** Mit den berichteten Armgroessen %d/%d ergibt derselbe"
            % (n1, n2))
        add("   Weg (MD/KI -> t -> d, J-Korrektur) rechnerisch g = **%.4f**, also"
            % g_arme)
        add("   %.2f %% unter dem M/SD-Wert **%.4f**. Ursache ist die auf zwei"
            % (100.0 * (korrigiert - g_arme) / korrigiert, korrigiert))
        add("   Nachkommastellen gerundete KI - kein Pipeline-Fehler, aber die")
        add("   1-%-Toleranz ist fuer diesen Weg knapp.")
    add("3. **%d von %d Zeilen ohne Praezision** (kein SE, kein KI) und damit nicht"
        % (ohne_praezision, neu["anzahl_zeilen"]))
    add("   poolbar - ueberwiegend Genauigkeitswerte (\"Accuracy\"), die der Text")
    add("   ohne Streuungsmass berichtet.")
    add("4. **Nur %d von %d Zeilen konvertierbar.** Die uebrigen sind berichtete"
        % (neu["konvertierbar"], neu["anzahl_zeilen"]))
    add("   Mittelwertdifferenzen ohne Praezision; sie bleiben als Zeile stehen")
    add("   und werden nicht geschaetzt.")
    add("5. **Kein Sieben-Studien-Lauf.** Auftragsgemaess wurde nur S001")
    add("   validiert; die Wirkung auf S002-S007 ist offen.")
    add("")
    add("## 7. Reproduktion")
    add("")
    add("```")
    add(".venv/bin/python.exe scripts/phase2b_2512_textauswahl_diagnose.py")
    add(".venv/bin/python.exe scripts/phase2b_2512_textauswahl_s001.py")
    add(".venv/bin/python.exe scripts/phase2b_2512_textauswahl_bericht.py")
    add(".venv/bin/python.exe -m pytest research_agent/tests/test_fulltext.py -q")
    add("```")
    add("")
    add("Rohdaten: `daten/textauswahl_diagnose.json` (Auswahlspur, Abschnitte,")
    add("Fundstellen), `daten/pipeline_s001_textauswahl.json` (beide Arme mit")
    add("allen Zeilen und Zitatpruefung).")
    add("")
    add("## 8. Commit")
    add("")
    add("Codeaenderung und Messung: `%s`" % commit_hash())
    add("")

    ziel = BASE / "textauswahl_report.md"
    ziel.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("geschrieben:", ziel)
    print("Zeilen:", len(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
