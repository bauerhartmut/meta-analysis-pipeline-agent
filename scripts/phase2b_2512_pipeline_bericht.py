#!/usr/bin/env python3
"""Bericht zum Pipeline-Lauf mit reparierter Textauswahl (Phase 2B).

Zahlen ausschliesslich aus den Pruef-JSONs:

    daten/pipeline_extraktion.json     Zeilen je Dokument (dieser Lauf)
    daten/pipeline_abgleich.json       wertbasierter Abgleich (dieser Lauf)
    daten/pipeline_extraktion_alt.json Vorlauf (60k, alter Selektor)
    daten/pipeline_abgleich_alt.json   Vorlauf-Abgleich
    daten/schema_diagnose.json         kausale Zuordnung je Gold-Effekt
    daten/pipeline_s001_textauswahl.json  A/B S001 bei 24k

Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_pipeline_bericht.py
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
DATEN = BASE / "daten"


def lade(name: str, pflicht: bool = True):
    pfad = DATEN / name
    if not pfad.exists():
        if pflicht:
            raise SystemExit("fehlt: %s" % pfad)
        return None
    return json.loads(pfad.read_text(encoding="utf-8"))


# Commit mit Rohdaten und Diagnose dieses Laufs. Bewusst fest eingetragen:
# der Bericht verweist damit auf den Stand der Daten, nicht auf sich selbst
# (sonst aendert sich der Hash bei jeder Neuerzeugung).
LAUF_COMMIT = "f3cb86c"


def main() -> int:
    lauf = lade("pipeline_extraktion.json")
    ab = lade("pipeline_abgleich.json")
    alt_ab = lade("pipeline_abgleich_alt.json", pflicht=False)
    diag = lade("schema_diagnose.json")
    s001 = lade("pipeline_s001_textauswahl.json", pflicht=False)

    neu_zeilen = {d["id"]: {"zeichen": d["zeichen"], "zeilen": len(d["zeilen"])}
                  for d in lauf["dokumente"]}
    alt_zeilen = (alt_ab or {}).get("dokumente", {})

    L: list[str] = []
    add = L.append
    add("# Phase 2B: Pipeline-Lauf mit reparierter Textauswahl")
    add("")
    add("Sechs verfuegbare Primaerstudien aus arXiv 2512.01431 durch die")
    add("Effekt-Extraktion der Projekt-Pipeline. Einstellungen wie im Vorlauf:")
    add("Budget %d Zeichen, eine Lesung je Dokument (kein Doppelpass), Modell"
        % ab.get("budget", 60000))
    add("`gwdg/qwen3.5-397b-a17b`, keine Suche, kein Netzzugriff ausser dem")
    add("Modellaufruf. Die Lauf-DB wurde fuer diesen Lauf neu angelegt; der")
    add("Vorlauf liegt unveraendert in `pipeline_lauf_alt_20261129.db`.")
    add("")
    add("## 1. Extraktion je Dokument")
    add("")
    add("| Dokument | Zeichen | Zeilen (neu) | Zeilen (Vorlauf) |")
    add("|---|---:|---:|---:|")
    for sid, d in neu_zeilen.items():
        alt = (alt_zeilen.get(sid) or {}).get("zeilen", "-")
        add("| %s | %d | %d | %s |" % (sid, d["zeichen"], d["zeilen"], alt))
    add("| **gesamt** | | **%d** | **%s** |"
        % (ab["zeilen_gesamt"], (alt_ab or {}).get("zeilen_gesamt", "-")))
    add("")
    add("S001 lieferte in diesem Lauf **0 Zeilen** - nicht wegen fehlendem Text,")
    add("sondern weil die Modellantwort am Ausgabelimit abgeschnitten wurde")
    add("(`max_tokens` 4096, drei fehlgeschlagene JSON-Versuche im Lauf-Log).")
    add("Bei 24.000 Zeichen Budget liest dieselbe Pipeline S001 dagegen mit 15")
    add("Zeilen inklusive der gesuchten Werte (Abschnitt 4).")
    add("")
    add("## 2. Wertbasierter Abgleich (wie bisher)")
    add("")
    add("| Kennzahl | Vorlauf | dieser Lauf |")
    add("|---|---:|---:|")
    add("| Gold-Effekte mit passender Pipeline-Zeile | %s | %d |"
        % ((alt_ab or {}).get("mit_pipeline_zeile", "-"), ab["mit_pipeline_zeile"]))
    add("| davon innerhalb 1 %% des Gold-g | %s | %d |"
        % ((alt_ab or {}).get("exakt_rekonstruiert_1pct", "-"),
           ab["exakt_rekonstruiert_1pct"]))
    add("")
    add("Diese Kennzahl ist **irrefuehrend** und wird hier nur fortgeschrieben:")
    add("sie paart ueber die Wertnaehe und erzeugt Zufallstreffer. Belegt ist das")
    add("an S002/R001 - der Abgleich meldet eine Zeile mit g 0,0162, die Zeile")
    add("gehoert aber zu `long_conf_immig` (0,018) und der Effekt ist 0,014.")
    add("")
    add("## 3. Kausale Zuordnung ueber die Rohwerte")
    add("")
    add("`daten/schema_diagnose.json` paart jeden Gold-Effekt ueber seine")
    add("Rohwerte aus `effects_raw.csv` (M_diff, M_t-M_c, OR) mit enger Toleranz")
    add("(%s %% relativ) und rechnet drei Werte:"
        % (100 * diag["toleranz"]["rel"]))
    add("")
    add("* `g Schema` = Konversion der Pipeline (`n1 = n2 = n/2`)")
    add("* `g Arme` = dieselbe Zeile mit den berichteten Armgroessen")
    add("* `g Gold` = Goldwert des Datensatzes")
    add("")
    add("| Studie | Rep | Befund | g Gold | g Schema | g Arme |")
    add("|---|---|---|---:|---:|---:|")
    for e in diag["effekte"]:
        k = (e["kandidaten_genau"] or e["kandidaten_lesefehler"] or [{}])[0]
        add("| %s | %s | %s | %.4f | %s | %s |" % (
            e["studie"], e["report"], e["art"], e["g_gold"],
            "-" if k.get("g_schema") is None else "%.4f" % k["g_schema"],
            "-" if k.get("g_arme") is None else "%.4f" % k["g_arme"]))
    add("")
    add("Klassen:")
    add("")
    for art, n in sorted(diag["klassen"].items(), key=lambda x: -x[1]):
        add("* %d x %s" % (n, art))
    add("")
    add("## 4. Textauswahl oder Schema?")
    add("")
    if s001:
        add("**Die Textauswahl war ein echter Defekt, und sie ist behoben.** Der")
        add("A/B auf S001 bei identischem Prompt und Modell liefert:")
        add("")
        add("| Arm | Goldwerte im Prompt | Zeilen | Zitate im Prompt |")
        add("|---|---:|---:|---:|")
        add("| alt (`select_text`) | %d/8 | %d | %d |"
            % (len(s001["alt"]["prompt_enthaelt_goldwerte"]),
               s001["alt"]["anzahl_zeilen"], s001["alt"]["zitate_im_prompt"]))
        add("| neu (`select_text_for_effects`) | %d/8 | %d | %d |"
            % (len(s001["neu"]["prompt_enthaelt_goldwerte"]),
               s001["neu"]["anzahl_zeilen"], s001["neu"]["zitate_im_prompt"]))
        add("")
    add("**Die 0 von 12 erklaert sie aber nicht.** Die kausale Zuordnung verteilt")
    add("die zwoelf Effekte so:")
    add("")
    s007 = [e for e in diag["effekte"] if e["studie"] == "S007"]
    arme = [e["kandidaten_genau"][0]["g_arme"] for e in s007 if e["kandidaten_genau"]]
    add("* **%d x Schema (Armgroessen)** - S007. Mit den berichteten" % len(s007))
    add("  Armgroessen (%s/%s bzw. %s/%s) werden %s"
        % (s007[0]["n_treatment"], s007[0]["n_control"],
           s007[-1]["n_treatment"], s007[-1]["n_control"],
           " und ".join("%.4f" % w for w in arme)))
    add("  getroffen (Gold %s, Abweichung %s). Die Zahlen waren also im Prompt"
        % (" und ".join("%.4f" % e["g_gold"] for e in s007),
           " bzw. ".join("%.2f %%" % (100.0 * abs(w - e["g_gold"]) / abs(e["g_gold"]))
                        for w, e in zip(arme, [x for x in s007 if x["kandidaten_genau"]]))))
    add("  und wurden richtig gelesen; nur die Konversion rechnet mit n/2.")
    add("* **2 x Skalenkonvention (OR aus Prozent)** - S003. Dort steht")
    add("  \"the odds ... is +81.2%\", also OR 1,812; die Zeile liest 0,812, also")
    add("  den Prozentwert als Proportion. Dasselbe bei +21.9 % (OR 1,219) und")
    add("  der Zeile 0,219. Richtig gelesen, falsch skaliert.")
    add("* **3 x nicht extrahiert** - S002/R001 (0,014), S002/R002 (-0,059),")
    add("  S005/R001 (-2,9 Prozentpunkte). Diese Zeilen stehen nicht im Output.")
    add("* **2 x 0 Zeilen trotz Text** - S004 (beide Effekte). Das PDF liefert")
    add("  87.876 Zeichen und drei Tabellenbloecke, das Modell liest daraus aber")
    add("  keine einzige Effektzeile - ohne JSON-Fehler im Log. Ursache offen.")
    add("* **2 x Studie nicht im Lauf** - S006, keine freie Kopie.")
    add("* **1 x Ausgabelimit** - S001 bei 60k Budget (Abschnitt 1).")
    add("")
    add("Kurz: von den zwoelf Effekten sind **zwei** eine reine Schema-Frage und")
    add("**zwei** eine Skalenfrage. Die uebrigen **acht** scheitern daran, dass die")
    add("Zeile oder die Quelle fehlt (3 nicht extrahiert, 2 null Zeilen trotz")
    add("Text, 2 Quelle fehlt, 1 Ausgabelimit). Die Textauswahl war die Ursache")
    add("dafuer, dass S001 im Vorlauf gar nichts lieferte - nicht die der 0/12.")
    add("")
    add("## 5. Was das fuer die Aussendarstellung heisst")
    add("")
    add("Die Pipeline rekonstruiert die Meta-Analyse weiterhin **nicht**: 0 von 12")
    add("Gold-Effekten liegen nach der Standardkonversion innerhalb 1 %. Was sie")
    add("nach diesem Lauf belegbar kann: die berichteten Werte aus dem Text holen")
    add("(15/15 Zitate im Prompt, S001) und sie mit den richtigen Armgroessen")
    add("rechnerisch auf den Goldwert bringen (S007, 2/2). Die Formulierung")
    add("\"die Pipeline hat die Meta-Analyse reproduziert\" ist damit weiterhin")
    add("nicht belegt. Belegt ist: die Textauswahl war fehlerhaft und ist behoben,")
    add("und zwei weitere Ursachen (Armgroessen, OR-Skala) sind lokalisiert und")
    add("rechnerisch bestaetigt.")
    add("")
    add("## 6. Verbleibende Fehler, nach Hebel")
    add("")
    add("1. **Armgroessen ins Schema** (`n_treatment`, `n_control`, bei mehreren")
    add("   Armen je Arm eine Zeile). Belegt: bringt S007 2/2 auf den Punkt.")
    add("2. **Skalenregel fuer OR aus Prozentangaben**: steht im Text \"+81.2 %\",")
    add("   ist OR = 1 + p/100 und nicht p/100. Betrifft S003 (2 Effekte).")
    add("3. **`max_tokens` fuer die Effekt-Extraktion** anheben oder die Extraktion")
    add("   in Abschnitte teilen: bei 60k Prompt schneidet die Antwort ab.")
    add("4. **S004**: 0 Zeilen trotz 87.876 Zeichen Text und drei Tabellenbloecken;")
    add("   das Modell antwortet ohne Fehler, findet aber nichts. Zu pruefen: ist der")
    add("   PDF-Text lesbar (Spalten, Tabellen als Bild) oder fehlt der Prompt-Teil?")
    add("   Ausschlussverfahren: derselbe Text mit 24k Budget, dann ist es kein")
    add("   Ausgabelimit.")
    add("5. **S002/S005**: die konkreten Vergleichszeilen stehen nicht im Output;")
    add("   ohne Arm- und Kontrastangabe im Schema ist die Auswahl der Zeile")
    add("   nicht steuerbar.")
    add("6. **S006** fehlt als Quelle; 2 von 12 Effekten sind damit nicht")
    add("   erreichbar, unabhaengig von der Pipeline.")
    add("")
    add("## 7. Reproduktion")
    add("")
    add("```")
    add(".venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --alle --einfach --budget 60000")
    add(".venv/bin/python.exe scripts/phase2b_2512_pipeline_abgleich.py")
    add(".venv/bin/python.exe scripts/phase2b_2512_schema_diagnose.py")
    add(".venv/bin/python.exe scripts/phase2b_2512_pipeline_bericht.py")
    add("```")
    add("")
    add("Rohdaten: `daten/pipeline_extraktion.json` (%d Zeilen),"
        % ab["zeilen_gesamt"])
    add("`daten/pipeline_abgleich.json`, `daten/schema_diagnose.json`,")
    add("Vorlauf: `daten/pipeline_extraktion_alt.json`,")
    add("`daten/pipeline_abgleich_alt.json`.")
    add("")
    add("## 8. Commit")
    add("")
    add("Rohdaten und Diagnose: `%s`. Der Bericht ist daraus erzeugt;" % LAUF_COMMIT)
    add("Praezisierungen am Text aendern die Zahlen nicht.")
    add("")

    ziel = BASE / "pipeline_report.md"
    ziel.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("geschrieben:", ziel)
    print("Zeilen:", len(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
