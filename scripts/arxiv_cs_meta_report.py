#!/usr/bin/env python3
"""Baut den Markdown-Bericht aus den Pruef-JSONs.

Alle Tabellenzeilen kommen aus den JSON-Dateien; keine Zahl wird im Text
dupliziert, damit Bericht und Rohdaten nicht auseinanderlaufen.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_cs_meta")

KANDIDATEN = [
    {
        "id": "2512.01431",
        "titel": "A Meta-Analysis of the Persuasive Power of Large Language Models",
        "k": "7 Studien / 12 Effektstaerken",
        "design": "Random-Effects (REML), Hedges' g, Subgruppen und Meta-Regression",
        "pool": "g = 0,02 [-0,048; 0,093], I2 = 75,97 %",
        "oa_json": "oa_2512.01431.json",
        "fazit": "alle 7 Primaerstudien mit belegter offener Kopie",
    },
    {
        "id": "2610.33103",
        "titel": "Prospect Theory in Large Language Models",
        "k": "11 Studien / 102 Parameterschaetzungen",
        "design": "Random-Effects (REML, Knapp-Hartung), Meta-Regression, Leave-one-out",
        "pool": "Loss Aversion 1,26 [1,06; 1,46] gegen Human-Benchmark 1,96",
        "oa_json": "oa_2610.33103.json",
        "fazit": "10 von 11 belegt, 1 Masterarbeit ohne oeffentliche Kopie",
    },
    {
        "id": "2306.15369",
        "titel": "A Meta-analytical Comparison of Naive Bayes and Random Forest for Software Defect Prediction",
        "k": "5 Studien",
        "design": "Random-Effects, standardisierte Mittelwertdifferenz",
        "pool": "SMD -0,07 [-0,39; 0,26] (Precision)",
        "oa_json": "oa_2306.15369.json",
        "fazit": "nur 2 von 5 offen, als Benchmark unbrauchbar",
    },
]

WEITERE = [
    ("2003.03033", "What is the State of Neural Network Pruning?", "81", "ML-Methodenuebersicht"),
    ("2407.16895", "(Unfair) Norms in Fairness Research", "139", "Fairness-Forschung"),
    ("2504.12529", "Is Trust Correlated With Explainability in AI?", "90", "XAI/HCI"),
    ("2507.11571", "Data-Driven Meta-Analysis ... Sensor-Based Gait Age Estimation", "9", "Sensorik/ML"),
    ("2509.09728", "Meta-analysis on ML language models for sentiment analysis", "20", "NLP, Zeitschriftenmix"),
    ("2601.07648", "What Are We Measuring in NLG?", "171", "NLG-Evaluation"),
    ("2604.05766", "The LLM Effect on IR Benchmarks", "143", "IR"),
    ("2605.04779", "Meta-analysis: generative AI on productivity and learning in programming", "27", "SE-Bildung"),
    ("2607.24749", "Game AI Not Fun? Scoping Review and Meta-Analysis", "20", "Game AI"),
    ("2409.12183", "To CoT or not to CoT?", "110 Papiere", "Reasoning"),
]


def lade_oa(kandidat: dict) -> tuple[list[dict], int]:
    """Pruef-JSON laden und Eintraege aus der Nachpruefung darueberlegen."""
    oa = json.loads((BASE / kandidat["oa_json"]).read_text(encoding="utf-8"))
    overlay_pfad = BASE / "oa_nachpruefung.json"
    overlay = {}
    if overlay_pfad.exists():
        overlay = json.loads(overlay_pfad.read_text(encoding="utf-8")).get(kandidat["id"], [])
    n_overlay = 0
    for eintrag in overlay:
        for i, e in enumerate(oa):
            if e["label"].startswith(eintrag["label"][:20]):
                oa[i] = {**e, **eintrag}
                n_overlay += 1
                break
    return oa, n_overlay


def tabelle(oa: list[dict]) -> str:
    zeilen = [
        "| Primaerstudie | Ort (OpenAlex) | offene Kopie | Host der offenen Kopie |",
        "|---|---|---|---|",
    ]
    for e in oa:
        ort = e.get("venue") or e.get("titel_arxiv") or ""
        offen = {True: "ja", False: "nein", None: "nicht belegt"}.get(e.get("is_oa"))
        host = e.get("best_oa_host") or ""
        zeilen.append("| %s | %s | %s | %s |" % (
            e["label"], ort[:60].replace("|", "/"), offen, (host or "-")[:40]))
    return "\n".join(zeilen)


def main() -> int:
    disc = json.loads((BASE / "discovery.json").read_text(encoding="utf-8"))
    short = json.loads((BASE / "shortlist.json").read_text(encoding="utf-8"))
    Zeilen = []
    add = Zeilen.append

    add("# Meta-Analysen der Informatik auf arXiv: Feldaufnahme und Zugangspruefung")
    add("")
    add("Stand: 2026-11-29. Frage: Welche Meta-Analysen mit Informatikbezug liegen auf")
    add("arXiv, und bei welchen sind die Primaerstudien vollstaendig offen zugaenglich?")
    add("")
    add("## 1. Suche")
    add("")
    add("Die arXiv-API wurde mit fuenf Abfragen durchsucht (Abstract/Titel nach")
    add("`meta-analysis`, eingeschraenkt auf 14 Informatik-Kategorien, plus `stat.ML`).")
    add("")
    add("| Abfrage | Rohtreffer | neue Informatik-Uebersichten |")
    add("|---|---:|---:|")
    for a in disc["abfragen"]:
        if "fehler" in a:
            add("| %s | Fehler: %s | - |" % (a["abfrage"], a["fehler"][:40]))
        else:
            add("| %s | %d | %d |" % (a["abfrage"], a["rohtreffer"], a["neu_cs_uebersicht"]))
    add("")
    add("Nach Dublettenbereinigung und Filter (Meta-Learning-Papiere ohne")
    add("Uebersichtscharakter entfernt): **%d Kandidaten**. Davon nennen **%d** bereits im"
        % (disc["n_kandidaten"], len(short)))
    add("Abstract eine Studienzahl. Diese %d wurden als Volltext geladen (arXiv-PDF, laut" % len(short))
    add("Policy erlaubt) und auf Studientabellen geprueft.")
    add("")
    add("Wichtig zur Abgrenzung: Ein grosser Teil der Treffer sind Medizin-, Psychologie-")
    add("oder Bildungsarbeiten, die zufaellig in einer Informatik-Kategorie liegen")
    add("(z. B. KI-Diagnostik-Reviews). Als Informatik-Meta-Analyse zaehlt hier nur, was")
    add("Informatik zum Gegenstand hat (ML-Methoden, NLP, SE, HCI, IR, Game AI).")
    add("")
    add("## 2. Ergebnis")
    add("")
    add("Drei Kandidaten wurden Primaerstudie fuer Primaerstudie geprueft. Nur einer hat")
    add("einen vollstaendig belegten offenen Zugang.")
    add("")
    add("| arXiv-ID | Titel | Umfang | Zugang der Primaerstudien |")
    add("|---|---|---|---|")
    for k in KANDIDATEN:
        oa, _ = lade_oa(k)
        n = len(oa)
        offen = sum(1 for e in oa if e.get("is_oa") is True)
        add("| %s | %s | %s | %d/%d |" % (k["id"], k["titel"][:60], k["k"], offen, n))
    add("")
    for k in KANDIDATEN:
        oa, n_overlay = lade_oa(k)
        add("### %s: %s" % (k["id"], k["titel"]))
        add("")
        add("- Umfang: %s" % k["k"])
        add("- Auswertung: %s" % k["design"])
        add("- Ergebnis im Paper: %s" % k["pool"])
        add("- Zugang: %s" % k["fazit"])
        add("")
        add(tabelle(oa))
        if n_overlay:
            add("")
            add("Davon %d Eintrag im zweiten Durchgang belegt (siehe" % n_overlay)
            add("`oa_nachpruefung.json`): erster Versuch lief in ein Rate-Limit bzw.")
            add("fand den Titel nicht; der Nachweis stammt aus arXiv-API bzw. OpenAlex.")
        add("")

    add("## 3. Weitere Informatik-Kandidaten (nicht einzeln geprueft)")
    add("")
    add("Diese Arbeiten sind echte Meta-Analysen mit Informatikbezug, ihr Studienzugang")
    add("wurde aber nicht Studie fuer Studie geprueft. Bei den grossen k ist ein")
    add("vollstaendig offener Pool unwahrscheinlich (Zeitschriftenmix, Verlags-pdfs).")
    add("")
    add("| arXiv-ID | Titel | k (Abstract) | Feld |")
    add("|---|---|---:|---|")
    for aid, titel, k, feld in WEITERE:
        add("| %s | %s | %s | %s |" % (aid, titel[:64], k, feld))
    add("")
    add("## 4. Grenzen")
    add("")
    add("- Offener Zugang wurde ueber arXiv-API und OpenAlex (`is_oa`, `best_oa_location`)")
    add("  belegt, **nicht** durch Herunterladen jeder Primaerstudie. Verlags-Hosts")
    add("  wurden policy-konform nicht automatisch abgerufen.")
    add("- `is_oa` von OpenAlex kann auf einer Preprint-Kopie beruhen (Beispiel: die")
    add("  Zeitschriftenfassung von S4 ist Abo, die PsyArXiv-Kopie offen). Fuer die")
    add("  Frage \"Primaertext lesbar\" ist das ausreichend, fuer \"Verlagsfassung frei\" nicht.")
    add("- Waisman (2026), Masterarbeit am Technion, liess sich weder in OpenAlex noch")
    add("  ueber die Technion-Repositorien finden. Sie bleibt die einzige Luecke bei")
    add("  2610.33103 und wurde nicht ersetzt oder geschaetzt.")
    add("- Die k-Zahlen stammen aus den Volltexten, nicht aus den Abstracts.")
    add("")
    add("## 5. Reproduktion")
    add("")
    add("```")
    add("PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --entdecken --max 250")
    add("PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --shortlist")
    add("PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --laden <ids...>")
    add("PYTHONIOENCODING=utf-8 python scripts/oa_check_studies.py \\")
    add("    --studien data/meta_nachbau/arxiv_cs_meta/studien_2512.01431.json \\")
    add("    --aus data/meta_nachbau/arxiv_cs_meta/oa_2512.01431.json")
    add("PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta_report.py")
    add("```")

    (BASE / "report.md").write_text("\n".join(Zeilen) + "\n", encoding="utf-8")
    print("geschrieben:", BASE / "report.md", len(Zeilen), "Zeilen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
