#!/usr/bin/env python3
"""PAGR-02, Aufgabe 2: Bewertung der 23 CT.gov/PMC-Verknuepfungen.

Die Bewertung ist von Hand gesetzt und an ein woertliches Belegzitat gebunden.
Das Skript prueft jedes Zitat gegen den lokalen Volltext und bricht bei einem
nicht auffindbaren Zitat ab - eine Klasse ohne Beleg ist keine Bewertung.

Klassen:

* ``A_identisch``  - eigene NCT im Volltext, Ergebnispublikation, Arme passen
* ``B_inhaltlich`` - NCT nicht gedruckt, Identitaet ueber Titel/Arme/Population
* ``C_eingeschraenkt`` - Aggregat-, Plattform- oder Fremdregistrierungs-
  publikation: Daten enthalten, aber nicht der Studienbericht
* ``D_sachfremd``  - Volltext gehoert zu einem anderen Artikel
* ``E_ohne_ergebnisse`` - Protokoll-/Designarbeit ohne Ergebniswerte

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python verknuepfung_bewertung.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
DOCS = BENCH / "documents"
ROH = HERE / "verknuepfung_roh.csv"
GOLD = BENCH / "pagr01" / "pagr_gold.csv"
AUS_CSV = HERE / "verknuepfung.csv"
AUS_JSON = HERE / "verknuepfung.json"
AUS_MD = HERE / "verknuepfung.md"

# nct -> (klasse, publikationsart, belegzitat, begruendung)
BEWERTUNG: dict[str, tuple[str, str, str, str]] = {
    "NCT00139997": (
        "A_identisch", "RCT-Bericht",
        "A controlled trial of the Litebook light-emitting diode (LED) light therapy device for treatment of Seasonal Affective Disorder",
        "Eigene NCT im Text; Titel nennt LED-Lichttherapie gegen Placebo-Geraet; Ergebnistabellen und ITT-LOCF-Satz vorhanden. Arme stimmen mit dem Register ueberein.",
    ),
    "NCT00982228": (
        "C_eingeschraenkt", "Meta-Analyse",
        "Pooled patient-level data for self-reported hypoglycaemia from all seven",
        "Das verknuepfte Dokument ist eine vorgeplante Meta-Analyse ueber sieben Phase-3-Studien, nicht der Studienbericht. Trial 3583 (472/157) ist als Zeile enthalten, die HbA1c-Zielwerte der Studie stehen dort nicht. Die zwei Goldzellen sind aus der Trial-Tabelle der Meta-Analyse gelesen.",
    ),
    "NCT01532986": (
        "E_ohne_ergebnisse", "Studienprotokoll",
        "a randomized controlled trial protocol of Care Coordination for Health Promotion",
        "Reine Protokollpublikation (CHAPS). Sie enthaelt Design und Rekrutierungsstand, aber keine Ergebniswerte; alle sechs Zellen sind zu Recht U3.",
    ),
    "NCT01617434": (
        "A_identisch", "RCT-Bericht",
        "Efficacy and safety of liraglutide versus placebo added to basal insulin analogues",
        "Eigene NCT im Text; Titel, Arme und 26-Wochen-Zeitpunkt stimmen mit dem Register ueberein. Ergebnissatz nennt beide Armmittelwerte.",
    ),
    "NCT01816061": (
        "E_ohne_ergebnisse", "Design-/Rekrutierungsbericht",
        "Results At this writing, COMPASS goal has begun testing",
        "Der Results-Abschnitt berichtet nur den Rekrutierungsstand (20 % des Ziels), keine Ergebnisdaten. Die Arbeit ist eine Design-/Durchfuehrungsbeschreibung, keine Ergebnispublikation.",
    ),
    "NCT02145949": (
        "A_identisch", "RCT-Bericht",
        "Essential Amino Acid Supplementation Mitigates Muscle Atrophy After Total Knee Arthroplasty",
        "Eigene NCT im Text; doppelblinde RCT mit EAA gegen Placebo; Tabelle 3 nennt Analysepopulation und 6-Wochen-Werte je Arm.",
    ),
    "NCT02207946": (
        "A_identisch", "RCT-Bericht",
        "Tolerability and Efficacy of Customized IncobotulinumtoxinA Injections for Essential Tremor",
        "Eigene NCT mehrfach im Text; randomisierte, doppelblinde, placebokontrollierte Studie zur Tremoramplitude.",
    ),
    "NCT02384993": (
        "A_identisch", "RCT-Bericht",
        "Brain Glucose Metabolism, Cognition, and Cardiorespiratory Fitness Following Exercise Training",
        "Eigene NCT im Text; Bewegungsintervention gegen uebliche Aktivitaet, Ergebnisse zu Glukosemetabolismus und Kognition.",
    ),
    "NCT02963935": (
        "A_identisch", "RCT-Bericht",
        "Liraglutide 3.0 mg and Intensive Behavioral Therapy (IBT) for Obesity in Primary Care",
        "Eigene NCT im Text; SCALE-IBT-Studienbericht, Tabelle 1 nennt 142/140 Teilnehmer je Arm.",
    ),
    "NCT03028896": (
        "A_identisch", "RCT-Bericht",
        "Comparison of standard versus 90° rotation technique for LMA Flexible",
        "Eigene NCT im Text; randomisierte Studie mitStandard- und Rotationstechnik, Tabelle 2 nennt n und Erfolgszahlen je Arm.",
    ),
    "NCT03047629": (
        "B_inhaltlich", "RCT-Bericht",
        "Targeting neurons in the gastrointestinal tract to treat Parkinson's disease",
        "Keine NCT im Volltext. Identitaet ueber Titel (ENT-01, Parkinson-Konstipation), Studiendesign (Phase 2, zwei Stufen) und Interventionsarme; Register- und Paperpopulation (44 Teilnehmer) passen. Ohne gedruckte NCT bleibt die Zuordnung inhaltlich, nicht identifizierend.",
    ),
    "NCT03161314": (
        "D_sachfremd", "Praevalenzstudie",
        "Prevalence and correlates of foot pain in a population-based study",
        "Der Volltext ist eine Praevalenzstudie zu Fusschmerzen (North West Adelaide Health Study), nicht die registerte Interventionsstudie zu Plantarheelpain mit Kraeftigungs- und Dehnungsarm. Die Kette NCT -> PMID -> PMCID ist hier falsch.",
    ),
    "NCT03569202": (
        "A_identisch", "RCT-Bericht",
        "multifunctional microemulsion eye drops for moderate or severe dry eye",
        "Eigene NCT im Text; randomisierte, vierfach maskierte, aktiv kontrollierte Studie; Tabelle 3 nennt ITT-Groessen und OSDI-Aenderungen je Arm.",
    ),
    "NCT03646487": (
        "A_identisch", "RCT-Bericht",
        "Feasibility Study of Lactobacillus Plantarum 299v Probiotic Supplementation",
        "Eigene NCT im Text; Pilot-RCT mit Probiotic- und Placeboarm; Tabelle 3 nennt Analysepopulation (11/8) und Adhaerenzwerte.",
    ),
    "NCT03689374": (
        "A_identisch", "RCT-Bericht",
        "NCT03689374",
        "Eigene NCT im Text; Semaglutid gegen Insulin aspart bei Typ-2-Diabetes, Ergebnissatz zur HbA1c-Aenderung bis EOT.",
    ),
    "NCT03887936": (
        "E_ohne_ergebnisse", "Studienprotokoll",
        "Testosterone therapy and bone quality in men with diabetes and hypogonadism: Study design and protocol",
        "Der Titel nennt ausdruecklich 'Study design and protocol'; die Arbeit beschreibt Design und Methoden ohne Ergebniswerte. Alle sechs Zellen sind zu Recht U3.",
    ),
    "NCT04179149": (
        "B_inhaltlich", "RCT-Bericht",
        "Feasibility and acceptability of an adapted environmental enrichment intervention for endometriosis",
        "Keine NCT im Volltext. Identitaet ueber Titel (Environmental Enrichment bei Endometriose), Pilot-RCT-Design und Armvergleich (64 vs 39 randomisiert); inhaltlich passend, ohne gedruckte NCT.",
    ),
    "NCT04817176": (
        "B_inhaltlich", "RCT-Bericht",
        "Improving Adherence to a Mediterranean Ketogenic Nutrition Program for High-Risk Older Adults",
        "Keine NCT im Volltext. Identitaet ueber Programmvergleich MKNA gegen MKNE, N = 58 und 6-Wochen-Befragung; inhaltlich passend, ohne gedruckte NCT.",
    ),
    "NCT05367674": (
        "C_eingeschraenkt", "Nebenpublikation (Methodenarbeit)",
        "registered on ClinicalTrials.gov (identifier: NCT05367674 )",
        "Der Volltext ist eine metaproteomische Methodenarbeit zu Stuhlproben und nennt NCT05367674 selbst als Registrierung der Studie. Die Studienzugehoerigkeit ist damit belegt, aber die Arbeit berichtet keine Ergebniswerte des Register-Outcomes (Garten-Intervention). Fuer die Extraktion unbrauchbar, fuer die Dokumentidentifikation ein C-Fall - kein falscher PMID.",
    ),
    "NCT05708976": (
        "A_identisch", "RCT-Bericht",
        "A Randomized Trial Testing a Novel Mind and Body Intervention for Depression",
        "Eigene NCT in der Registrierungsangabe des Artikels; zusaetzlich ist NCT05041361 als Registrierung vor Rekrutierungsbeginn genannt. Zwei Registrierungen derselben Studie, kein Fremdtrial.",
    ),
    "NCT05780424": (
        "C_eingeschraenkt", "Plattformstudie",
        "Efficacy and safety of two neutralising monoclonal antibody therapies, sotrovimab and BRII-196 plus BRII-198",
        "Der Volltext ist die TICO-Plattformpublikation (Registrierung NCT04501978) mit den BRII-196/BRII-198-Armen als Teilstudie. Die vier Goldzellen stehen in der BRII-Spalte, die eigene NCT ist nicht gedruckt.",
    ),
    "NCT05965713": (
        "A_identisch", "RCT-Bericht",
        "At-Home BCI Rehabilitation Therapy for Chronic Upper Extremity Deficit After Stroke",
        "Eigene NCT im Text; randomisierte BCI- gegen HEP-Rehabilitation. Zwei weitere NCTs im Text betreffen Vorstudien/Geraetezulassung, nicht diese Studie.",
    ),
    "NCT06606587": (
        "C_eingeschraenkt", "RCT-Bericht (andere Registrierung)",
        "Comparative evaluation of pain perception with a new needle-free system and dental needle method",
        "Inhaltlich passende Kinderstudie zur nadelfreien Injektion, aber der Artikel nennt als Registrierung NCT04653974 (retrospektiv) und NCT04682080, nicht NCT06606587. Die CT.gov-RESULT-Referenz zeigt auf einen Artikel mit abweichender Registrierung; Identifier-Konflikt, keine Goldzelle betroffen.",
    ),
}

HERKUNFT = {
    "NCT05708976": "zwei Registrierungen derselben Studie im Text",
    "NCT05965713": "zwei Fremd-NCTs fuer Vorstudien",
    "NCT05780424": "Plattform-NCT statt Substudien-NCT",
    "NCT06606587": "Artikel nennt zwei andere Registrierungen",
}


def normal(s: str) -> str:
    for z, e in (("\u2212", "-"), ("\u2010", "-"), ("\u2011", "-"), ("\u2013", "-"), ("\u00a0", " ")):
        s = s.replace(z, e)
    s = re.sub(r"\s*\|\s*", "|", s)
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    roh = {r["nct"]: r for r in csv.DictReader(ROH.open(encoding="utf-8"))}
    gold = list(csv.DictReader(GOLD.open(encoding="utf-8")))
    zellen = Counter(r["study_id"] for r in gold)

    fehlend = sorted(set(roh) - set(BEWERTUNG))
    ueberzaehlig = sorted(set(BEWERTUNG) - set(roh))
    if fehlend or ueberzaehlig:
        print(f"ABBRUCH: ohne Bewertung {fehlend}; ohne Poolbezug {ueberzaehlig}")
        return 1

    zeilen = []
    for nct, rohzeile in roh.items():
        klasse, art, beleg, begruendung = BEWERTUNG[nct]
        doc = (DOCS / f"{rohzeile['pmcid']}.md").read_text(encoding="utf-8")
        if normal(beleg) not in normal(doc):
            print(f"ABBRUCH: Beleg nicht im Volltext fuer {nct}: {beleg[:60]}")
            return 1
        if klasse == "A_identisch" and rohzeile["nct_im_text"] != "ja":
            print(f"ABBRUCH: A verlangt eigene NCT im Text ({nct})")
            return 1
        zeilen.append({
            "nct": nct,
            "pmid": rohzeile["pmid"],
            "pmcid": rohzeile["pmcid"],
            "klasse": klasse,
            "publikationsart": art,
            "nct_im_text": rohzeile["nct_im_text"],
            "fremde_ncts": rohzeile["fremde_ncts"],
            "herkunft_hinweis": HERKUNFT.get(nct, ""),
            "goldzellen": zellen.get(nct, 0),
            "ctgov_titel": rohzeile["ctgov_titel"],
            "beleg": beleg,
            "begruendung": begruendung,
        })

    zeilen.sort(key=lambda z: (z["klasse"], z["nct"]))
    with AUS_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(zeilen)

    klassen = Counter(z["klasse"] for z in zeilen)
    gold_je_klasse = Counter()
    for z in zeilen:
        if z["goldzellen"]:
            gold_je_klasse[z["klasse"]] += z["goldzellen"]
    studien_je_klasse = Counter(z["klasse"] for z in zeilen)

    summary = {
        "verknuepfungen": len(zeilen),
        "klassen": dict(sorted(klassen.items())),
        "studien_mit_gold_je_klasse": dict(sorted(studien_je_klasse.items())),
        "goldzellen_je_klasse": dict(sorted(gold_je_klasse.items())),
        "defekte": [z["nct"] for z in zeilen if z["klasse"] in {"D_sachfremd", "E_ohne_ergebnisse"}],
        "eingeschraenkt": [z["nct"] for z in zeilen if z["klasse"] == "C_eingeschraenkt"],
        "ohne_eigene_nct": [z["nct"] for z in zeilen if z["nct_im_text"] == "nein"],
        "klassen_definition": {
            "A_identisch": "eigene NCT im Volltext, Ergebnispublikation",
            "B_inhaltlich": "NCT nicht gedruckt, Identitaet ueber Titel/Arme/Population",
            "C_eingeschraenkt": "Aggregat-/Plattform-/Fremdregistrierungspublikation",
            "D_sachfremd": "Volltext gehoert zu einem anderen Artikel",
            "E_ohne_ergebnisse": "Protokoll-/Designarbeit ohne Ergebniswerte",
        },
    }
    AUS_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    namen = {
        "A_identisch": "A - identisch verifiziert",
        "B_inhaltlich": "B - inhaltlich verifiziert (NCT nicht gedruckt)",
        "C_eingeschraenkt": "C - eingeschraenkt (Aggregat/Plattform/andere Registrierung)",
        "D_sachfremd": "D - sachfremder Volltext",
        "E_ohne_ergebnisse": "E - Protokoll/Design ohne Ergebnisse",
    }
    zeilen_md = [
        "# PAGR-02: Qualitaet der CT.gov/PMC-Verknuepfungen",
        "",
        f"Geprueft: {len(zeilen)} Verknuepfungen (alle Studien des Validierungsbenchmarks).",
        "Jede Klasse ist an ein woertliches Zitat aus dem lokalen Volltext gebunden;",
        "das Skript bricht ab, wenn ein Zitat nicht im Volltext steht.",
        "",
        "| NCT | PMCID | Klasse | Publikationsart | NCT im Text | Goldzellen |",
        "|---|---|---|---|---|---|",
    ]
    for z in zeilen:
        zeilen_md.append(
            f"| {z['nct']} | {z['pmcid']} | {namen[z['klasse']]} | {z['publikationsart']} | {z['nct_im_text']} | {z['goldzellen']} |"
        )
    zeilen_md += ["", "## Verteilung", ""]
    for k in ("A_identisch", "B_inhaltlich", "C_eingeschraenkt", "D_sachfremd", "E_ohne_ergebnisse"):
        zeilen_md.append(f"* {namen[k]}: {klassen.get(k, 0)} Studien")
    zeilen_md += [
        "",
        f"Goldzellen nach Verknuepfungsqualitaet: {dict(sorted(gold_je_klasse.items()))}",
        "",
        "## Die fuenf bereits auffaelligen Faelle",
        "",
        "| NCT | Befund |",
        "|---|---|",
        "| NCT03161314 | sachfremd: Praevalenzstudie Fusschmerzen statt Interventionsstudie |",
        "| NCT05367674 | Nebenpublikation derselben Studie (Stuhlproben-Methodik), keine Ergebniswerte |",
        "| NCT01532986 | Protokollpublikation (CHAPS), keine Ergebniswerte |",
        "| NCT01816061 | Design-/Rekrutierungsbericht (20 % rekrutiert), keine Ergebniswerte |",
        "| NCT03887936 | Protokollpublikation (Testosteron/Knochen), keine Ergebniswerte |",
        "",
        "Nachpruefung: NCT05367674 ist **kein** sachfremder PMID. Der Artikel nennt die",
        "NCT selbst als Registrierung, ist aber eine Nebenpublikation zur Stuhlproben-",
        "Methodik ohne Ergebniswerte des Register-Outcomes -> Klasse C, nicht D.",
        "",
        "## Zusaetzliche Befunde dieser Pruefung",
        "",
        "* **NCT00982228** ist mit einer Meta-Analyse ueber sieben Phase-3-Studien verknuepft,",
        "  nicht mit dem Studienbericht. Die zwei Goldzellen (472/157) stehen in der",
        "  Trial-Tabelle der Meta-Analyse. Inhaltlich richtig gelesen, aber die Publikation",
        "  ist keine Studienpublikation.",
        "* **NCT05780424** ist eine Plattformpublikation (TICO, NCT04501978). Die vier",
        "  Goldzellen stehen in der BRII-Spalte; die eigene NCT ist nicht gedruckt.",
        "* **NCT06606587** verweist auf einen Artikel, der NCT04653974 und NCT04682080 als",
        "  Registrierungen nennt. Inhaltlich passend, Identifier-Konflikt; keine Goldzelle.",
        "* **NCT05708976** nennt zwei Registrierungen derselben Studie (NCT05041361 und",
        "  NCT05708976). Kein Defekt, aber ein Hinweis fuer die Dokumentidentifikation.",
        "",
        "## Konsequenz fuer den Benchmark",
        "",
        f"Von {len(zeilen)} Verknuepfungen sind {klassen.get('D_sachfremd', 0) + klassen.get('E_ohne_ergebnisse', 0)} unbrauchbar",
        f"und {klassen.get('C_eingeschraenkt', 0)} nur eingeschraenkt verwendbar.",
        f"Sauber verknuepft sind {klassen.get('A_identisch', 0) + klassen.get('B_inhaltlich', 0)} Studien.",
        f"Von den {sum(gold_je_klasse.values())} Goldzellen stammen {gold_je_klasse.get('C_eingeschraenkt', 0)} aus eingeschraenkt",
        f"verknuepften Publikationen und {gold_je_klasse.get('A_identisch', 0) + gold_je_klasse.get('B_inhaltlich', 0)} aus sauber verknuepften.",
        "Die Extraktionsfaehigkeit darf nicht mit der Dokumentidentifikation vermischt werden;",
        "fuer Benchmark A sind die C-Faelle zu markieren oder auszuschliessen.",
        "",
    ]
    AUS_MD.write_text("\n".join(zeilen_md), encoding="utf-8")

    print(json.dumps(summary["klassen"], ensure_ascii=False))
    print(f"Goldzellen je Klasse: {dict(sorted(gold_je_klasse.items()))}")
    print(f"geschrieben: {AUS_CSV.name}, {AUS_JSON.name}, {AUS_MD.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
