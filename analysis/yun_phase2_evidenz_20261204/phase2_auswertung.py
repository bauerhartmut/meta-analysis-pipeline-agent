#!/usr/bin/env python
"""Prueft die Phase-2-Klassifikation und erzeugt den Bericht.

Die Falltabelle wird aus phase2_klassifikation.json erzeugt, damit Bericht
und Klassifikation nicht auseinanderlaufen. Die Prosa zaehlt die Codes aus
derselben Datei; die Stichprobe wird gegen die Klassifikation geprueft.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
KLASS = HERE / "phase2_klassifikation.json"
STICHPROBE = HERE / "stichprobe.csv"
EVIDENZ = HERE / "evidenz.jsonl"
BERICHT = HERE / "phase2_bericht.md"

ERLAUBT = {
    "nie_genannt": {"A1", "A2", "A3", "A4"},
    "falsch": {"B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8"},
    "korrekt": {"C1", "C2", "C3", "C4"},
}

# Die Begruendungen in der JSON sind ASCII geschrieben; fuer den Bericht
# werden sie in deutsche Schreibweise und deutsche Dezimaltrennung ueberfuehrt.
ERSATZ = {
    "Stichprobengroesse": "Stichprobengröße",
    "Gruppengroesse": "Gruppengröße",
    "Fliesstext": "Fließtext",
    "Veraenderung": "Veränderung",
    "Aenderungs": "Änderungs",
    "Aenderung": "Änderung",
    "uebernahm": "übernahm",
    " ueber ": " über ",
    "naechste": "nächste",
    "zusaetzlich": "zusätzlich",
    "enthaelt": "enthält",
    "Groesse": "Größe",
}


def lade_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def pruefe(faelle: list[dict], stichprobe: list[dict], evidenz: dict) -> None:
    assert len(faelle) == 50, f"50 Faelle erwartet, {len(faelle)} gefunden"
    assert len(stichprobe) == 50, f"50 Stichprobenzellen erwartet, {len(stichprobe)} gefunden"
    gesehen = set()
    for fall in faelle:
        key = (fall["record_id"], fall["field"])
        assert key not in gesehen, f"Doppelter Fall {key}"
        gesehen.add(key)
        assert key in evidenz, f"Fall {key} fehlt in evidenz.jsonl"
        assert fall["gruppe"] == evidenz[key]["gruppe"], f"Gruppe falsch fuer {key}"
        assert fall["code"] in ERLAUBT[fall["gruppe"]], f"Code {fall['code']} passt nicht zu {fall['gruppe']}"
        assert fall["gold"] == evidenz[key]["gold"], f"Goldwert abweichend fuer {key}"
        assert fall["modell"] == evidenz[key]["modell"], f"Modellwert abweichend fuer {key}"
    soll = {(z["record_id"], z["field"]) for z in stichprobe}
    assert gesehen == soll, f"Stichprobe und Klassifikation weichen ab: {gesehen ^ soll}"
    assert len({fall["record_id"] for fall in faelle}) == 50, "Records nicht eindeutig"
    gruppen = Counter(fall["gruppe"] for fall in faelle)
    assert gruppen == {"nie_genannt": 20, "falsch": 20, "korrekt": 10}, gruppen


def deutsch(text: str) -> str:
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return re.sub(r"(?<=\d)\.(?=\d)", ",", text)


def zelle(wert):
    if wert is None:
        return "—"
    text = f"{wert:.6f}".rstrip("0").rstrip(".")
    if "." in text:
        ganz, dez = text.split(".")
        return f"{int(ganz):,}".replace(",", ".") + "," + dez
    return f"{int(text):,}".replace(",", ".")


def tabelle(zeilen: list[dict], mit_modell: bool) -> str:
    kopf = ["Record", "Feld", "Gold"] + (["Modell"] if mit_modell else []) + ["Code", "Beleg", "Begründung"]
    aus = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    for z in sorted(zeilen, key=lambda x: (x["code"], x["record_id"])):
        spalten = [z["record_id"], z["field"], zelle(z["gold"])]
        if mit_modell:
            spalten.append(zelle(z["modell"]))
        spalten += [z["code"], z["beleg"], deutsch(z["begruendung"]).replace("|", "/")]
        aus.append("| " + " | ".join(spalten) + " |")
    return "\n".join(aus)


def zaehle(faelle: list[dict], gruppe: str) -> Counter:
    return Counter(f["code"] for f in faelle if f["gruppe"] == gruppe)


def code_zeile(counter: Counter) -> str:
    return ", ".join(f"{code} {counter[code]}" for code in sorted(counter))


def anhang(faelle: list[dict], evidenz: dict) -> str:
    zeilen = [
        "## Anhang: Belegstellen je Fall",
        "",
        "Datei ist der Dateiname unter "
        "`public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/`; Zeile "
        "und Ausschnitt beziehen sich auf diese Datei. Bei A3 gibt es keine "
        "Goldfundstelle; bei B6 zeigt die Zeile die Stelle, an der der Goldwert "
        "nur als Zitat, Dosis oder Zeitangabe erscheint, bei 158 und 361 gar keine.",
        "",
        "| Record | Feld | Gruppe | Code | Datei | Zeile | Ausschnitt |",
        "|---|---|---|---|---|---|---|",
    ]
    for fall in sorted(faelle, key=lambda x: (x["gruppe"], x["code"], x["record_id"])):
        eintrag = evidenz[(fall["record_id"], fall["field"])]
        treffer = eintrag["gold_treffer"]
        datei = Path(eintrag["dokument"]).name
        zahlen = [int(z) for z in re.findall(r"Z(\d+)", fall.get("beleg", ""))]
        kandidaten = [t for t in treffer if t["zeile_nr"] in zahlen]
        wunsch_tabelle = fall["code"] not in ("A1", "C1")
        ziel = next((t for t in kandidaten if t["tabelle"] == wunsch_tabelle), None)
        if ziel is None and kandidaten:
            ziel = kandidaten[0]
        ort = ziel or (treffer[0] if treffer else None)
        if ort:
            zeile = str(ort["zeile_nr"])
            ausschnitt = ort.get("ausschnitt") or ort["zeile"]
            titel = (ort.get("tabellen_titel") or "")[:60]
            if titel:
                ausschnitt = titel + " […] " + ausschnitt
            ausschnitt = ausschnitt[:240]
        else:
            zeile, ausschnitt = "—", "keine Goldfundstelle"
        zeilen.append(
            f"| {fall['record_id']} | {fall['field']} | {fall['gruppe']} | "
            f"{fall['code']} | {datei} | {zeile} | "
            f"{ausschnitt.replace('|', '/')} |"
        )
    return "\n".join(zeilen)


def main() -> int:
    faelle = json.loads(KLASS.read_text(encoding="utf-8"))
    with STICHPROBE.open(encoding="utf-8", newline="") as handle:
        stichprobe = list(csv.DictReader(handle, delimiter=";"))
    evidenz = {(f["record_id"], f["field"]): f for f in lade_jsonl(EVIDENZ)}
    pruefe(faelle, stichprobe, evidenz)

    a = [f for f in faelle if f["gruppe"] == "nie_genannt"]
    b = [f for f in faelle if f["gruppe"] == "falsch"]
    c = [f for f in faelle if f["gruppe"] == "korrekt"]
    ca, cb, cc = zaehle(faelle, "nie_genannt"), zaehle(faelle, "falsch"), zaehle(faelle, "korrekt")
    unbelegt = ca.get("A3", 0) + cb.get("B6", 0)
    neben = sum(1 for f in b if f.get("nebenursache"))
    code_map = {(f["record_id"], f["field"]): f["code"] for f in faelle}
    doc_counts = Counter(e["dokument"] for e in evidenz.values())
    dokumente = len(doc_counts)
    mehrfach = sum(1 for anzahl in doc_counts.values() if anzahl > 1)
    distinkt = len({(e["dokument"], e["field"], e["gold"]) for e in evidenz.values()})
    unbelegt_docs = len({
        e["dokument"] for e in evidenz.values()
        if code_map[(e["record_id"], e["field"])] in ("A3", "B6")
    })
    c1_distinkt = len({
        (e["dokument"], e["field"], e["gold"]) for e in evidenz.values()
        if e["gruppe"] == "korrekt" and code_map[(e["record_id"], e["field"])] == "C1"
    })

    bericht = f"""# Phase 2 — Evidenzdiagnose der V2-Fehler

Stichprobe 20/20/10, gezogen vor der Sichtung mit Seed `20261204` aus 50
verschiedenen Records ({dokumente} Dokumenten). Gold- und Modellwerte stammen aus der eingefrorenen
V2-Baseline; die Dokumenttexte aus `yun699_volltext_v2.jsonl`. Keine
Modellaufrufe, keine Netzverbindung, keine Änderung an Scorer oder Gold.

## Kernbefund

**{unbelegt} von 50 Zellen haben im bereitgestellten Markdown keinen
belegbaren Goldwert** ({ca.get('A3', 0)} in Gruppe A, {cb.get('B6', 0)} in
Gruppe B; {unbelegt_docs} Dokumente). Das heißt nicht, dass der Goldstandard falsch ist — es heißt, dass
der Wert im vorliegenden Text nicht steht. Bei diesen Zellen kann weder eine
Auslassung noch eine Fehlzuordnung des Modells gegen die Quelle geprüft
werden.

Die 20 falschen Werte verteilen sich auf {code_zeile(cb)}. Der einfache
Arm-Swap ist mit {cb.get('B1', 0)} von 20 Fällen eine Nebenursache, nicht das
Muster. Häufiger sind Tabellenbindung ({cb.get('B4', 0)}) und eine andere
Kennzahl als die verlangte ({cb.get('B3', 0)}); dazu kommt ein
Populationswechsel ({cb.get('B8', 0)}).

## 1. Protokoll und Auswahl

- Vorregistrierung: `vorregistrierung.md`, eingefrorene Baseline:
  `baseline_freeze.json` (SHA-256 von Predictions, Records, Scorer,
  `auswerte_yun699.py`, `phase1_zellen.csv`).
- Nachtrag 1: Gruppe A umfasst nur die 273 nie genannten Zellen in Records
  der Gruppe `vollstaendig`; die 116 Auslassungen in Ausfallrecords sind
  bereits in Phase 1 behandelt.
- Ziehung: `ziehe_stichprobe.py`, SHA-256-Rang mit Seed `20261204`, Gruppen
  A→B→C, höchstens eine Zelle pro Record. Ergebnis: `stichprobe.csv`.
- Clusterung: Die 50 Zellen stammen aus 50 Records, aber {dokumente}
  Dokumenten; {mehrfach} Dokumente liefern mehr als eine Zelle. yun2024:372
  und yun2024:374 sind dieselbe Zelle (PMC1475568,
  `intervention_group_size` 59). Die Stichprobe bleibt unverändert; für
  unabhängige Beobachtungen zählt sie {distinkt} distinkte Zellen.
- Keine Häufigkeitsschätzung für den Gesamtkorpus. Die Zahlen unten gelten
  für die 50 gezogenen Zellen.

## 2. Methode der Evidenzsuche

`extrahiere_evidenz.py` sucht für jeden Gold- und Modellwert exakte
numerische Schreibweisen im Dokumenttext: dieselbe Stellenzahl, nachgestellte
Nullen und Tausendertrenner, Punkt und Komma. Gerundete Formen werden
bewusst nicht akzeptiert (2,63 passt nicht auf ein gedrucktes 2,6).
Zahlengrenzen verhindern Treffer in `12,34` oder `-0,3`. Je Fundstelle werden
Zeile, Abschnitt, Tabelle/Fließtext, Tabellenkopf und ±90 Zeichen Kontext
erfasst (`evidenz.jsonl`, `evidenz.md`, `evidenz_kompakt.md`).

Die Suche ist rein numerisch. Sie belegt, dass eine Zahl im Text steht, nicht
dass sie die verlangte Kennzahl ist. Die Zuordnung zur Ursache erfolgt
deshalb manuell anhand des unmittelbaren Kontexts; bei fehlendem Label wird
keine Ursache vergeben.

## 3. Gruppe A — nie genannt ({len(a)} Zellen)

{code_zeile(ca)}

- **A3 ({ca.get('A3', 0)}):** Der Goldwert kommt im Markdown in keiner
  exakten Form vor. Beispiele: 6.953 Ereignisse (yun2024:85), 131
  (yun2024:87), 1.279 (yun2024:477), 1.116 (yun2024:476), 8.362
  (yun2024:619).
- **A2 ({ca.get('A2', 0)}):** Der Wert steht in einer Tabelle, die das Modell
  nicht als Quelle nutzt. Beispiel yun2024:233: `Cardiorespiratory endurance |
  36.39±3.20 (37.99±2.24)`, Kontrollgruppe vor der Intervention. A2 ist ein
  Ortscode: Bei yun2024:446 ist 0,30 ein Mittelwert der Veränderung, kein Ausgangsniveau.
- **A1 ({ca.get('A1', 0)}):** Der Wert steht im Fließtext, der eine
  abgeflachte Tabelle enthält (yun2024:336, yun2024:331), oder er steht dort
  mit anderer Bedeutung (yun2024:334: 0,40 als Gruppenmittel der Änderung statt SD).
- **A4 ({ca.get('A4', 0)}):** Die Zahl kommt an mehreren Stellen mit
  unterschiedlicher Bedeutung vor, ohne eindeutige Stelle: 20 als
  Stichprobengröße und Stundenangabe (yun2024:459, yun2024:460), 8 als
  Literaturverweis und Tubusdurchmesser (yun2024:223), 19 als Zitat und
  Prozentwert (yun2024:380).

Für Gruppe A heißt das: Bei {ca.get('A3', 0)} der 20 Zellen fehlt die Evidenz
ganz. {ca.get('A2', 0)} stehen in einer Markdown-Tabelle, {ca.get('A1', 0)} im
Fließtext (zwei davon in abgeflachter Tabelle), {ca.get('A4', 0)} an mehreren
Stellen ohne eindeutige Zuordnung. Die 273 nie genannten Zellen sind damit
mindestens teilweise ein Korpusproblem, kein Extraktionsproblem.

{tabelle(a, False)}

## 4. Gruppe B — falsch ({len(b)} Zellen)

{code_zeile(cb)}

- **B1 — falscher Arm ({cb.get('B1', 0)}):** yun2024:115 und yun2024:113
  verwechseln die Basisgruppe (n=456) mit der Plus-Gruppe (n=459);
  yun2024:657 nimmt 7,40 (Buprenorphin) statt 7,28 (Bupivacain).
- **B2 — falscher Zeitpunkt ({cb.get('B2', 0)}):** yun2024:669 nimmt die
  Änderungs-SD 36,9 statt der Baseline-SD 55,9 derselben Pioglitazon-Gruppe.
- **B3 — anderes Outcome / andere Kennzahl ({cb.get('B3', 0)}):** Der
  Modellwert ist eine andere Größe, nicht nur ein anderer Arm. Beispiele:
  SD des Composite-z-Scores statt SD der spatial span (yun2024:240),
  Gesamtcholesterin-SD statt BMI-SD (yun2024:667), PONV-Anteil über 24 h
  statt totaler PONV-Zahl (yun2024:128).
- **B4 — falsche Tabellenzeile oder -spalte ({cb.get('B4', 0)}):** Der
  Modellwert steht in derselben Tabelle, aber in der Nachbarzeile oder
  -spalte: 6,29 statt 5,71 (yun2024:355), 0,3 statt 0,4 (yun2024:215),
  12,8 statt 9,8 (yun2024:291), 7 statt 23 (yun2024:505).
- **B5 — falsche Einheit ({cb.get('B5', 0)}):** yun2024:246: 0,74 g/l und
  74 mg/dl sind derselbe Wert; das Modell übernahm die mg/dl-Zahl.
- **B6 — Goldwert im Text nicht belegt ({cb.get('B6', 0)}):** Der Modellwert
  ist belegt, der Goldwert nicht. Von {cb.get('B6', 0)} Fällen erscheint der
  Goldwert bei {cb.get('B6', 0) - 2} nur als Literaturzitat (20, 14, 13), als
  Dosis (90 mg) oder als Zeitangabe (8 weeks); bei zwei (158, 361) gar nicht.
  Das Modell nimmt stattdessen einen anderen belegten Wert. Diese Fälle sind
  keine belegten Fehlzuordnungen; sie sind ohne Quelle nicht auflösbar.
- **B8 — falsche Population ({cb.get('B8', 0)}):** yun2024:196: Gold 1,08 aus
  Tabelle 3 (MMSE-J 20–23, Woche 28), Modell 1,39 aus Tabelle 2 (alle
  Patienten, Woche 24).

{neben} Fälle haben Nebenursachen (196: B2/B4, 291: B1/B2, 215: B1/B3, 505:
B8); gezählt wird der Primärcode.

Der B2-Fall wird erst über die Zeilenbeschriftung der Tabelle sichtbar: V2
trägt keine Zeitpunktannotation. Die frühere v7-Zeitpunktdiagnose (248 von
281 falschen Zellen mit Zeitpunkt) lässt sich deshalb nicht direkt auf V2
übertragen.

{tabelle(b, True)}

## 5. Gruppe C — korrekt ({len(c)} Zellen)

{code_zeile(cc)}

{cc.get('C1', 0)} von 10 Zellen stehen wörtlich im Fließtext ({c1_distinkt}
distinkte; yun2024:372 und yun2024:374 sind dieselbe Zelle), eine in einer
Tabelle, eine ist nur als Prozentwert auffindbar. Die Kontrollgruppe zeigt:
Einfache Gruppengrößen und SD-Angaben aus dem Fließtext funktionieren
zuverlässig. Der Bruch entsteht dort, wo Arm, Tabellenposition und Kennzahl
zusammentreffen.

{tabelle(c, False)}

## 6. Was das für die Architektur bedeutet

1. **Vor dem Evidence-Mapping die Ziele prüfen.** {unbelegt} von 50 Zellen
   haben keinen belegbaren Goldwert im Text. Ein Prototyp, der gegen diese
   Zellen optimiert, lernt gegen ein Ziel, das die Quelle nicht hergibt.
   Zuerst muss geklärt werden, ob die Werte in der PDF, in Supplementen oder
   in einer anderen Korpusversion stehen.
2. **Tabellenbindung ist der größte technische Hebel.** {cb.get('B4', 0)} von
   20 falschen Werten stammen aus der Nachbarzeile oder -spalte. Ein
   Evidence-Mapping, das Zeilenlabel, Armspalte und Kopfhierarchie bindet,
   adressiert diese Fälle direkt — nicht ein weiterer Prompt.
3. **Arm und Gruppengröße getrennt auflösen.** Die {cb.get('B1', 0)} B1-Fälle sind
   Gruppenverwechslungen; zwei davon sind Zahlengrößen (456/459), einer ein
   Mittelwert (7,28/7,40). Ein Gruppengrößen-Resolver mit expliziten Armnamen
   ist billiger und präziser als ein Arm-Swap-Postprozessor.
4. **Einheiten normalisieren.** {cb.get('B5', 0)} klarer Fall (g/l gegen mg/dl) reicht als
   Beleg, dass die Extraktion die Einheit mitführen muss. Das ist eine
   kleine, deterministische Regel.
5. **Keine Recovery auf den 357 falschen Zellen, bevor die B6-Fälle geprüft
   sind.** Sonst wird ein Teil der Fehler „repariert", der nie einer war.

## 7. Grenzen

- 50 Zellen aus 50 Records, aber {dokumente} Dokumenten und {distinkt}
  distinkten Zellen; keine Prävalenzschätzung. Die Verteilung ist explorativ.
- Die Stichprobe ist auf Zellebene gezogen, nicht auf Studienebene.
  {mehrfach} Dokumente liefern mehr als eine Zelle; die 50 Fälle sind keine
  50 unabhängigen Studien.
- Die Evidenzsuche ist numerisch, nicht semantisch. Sie findet Zahlen, keine
  Aussagen. Die Sichtung stützte sich auf die ersten zwei bis drei
  Fundstellen je Wert; die Volldatei enthält alle Treffer. Weitere
  Fundstellen können die Einordnung ändern.
- Markdown-Tabellen sind teilweise abgeflacht; Supplemente sind nicht im
  Korpus. A3 und B6 bedeuten „im bereitgestellten Text nicht belegt", nicht
  „Goldstandard falsch".
- Ein Bearbeiter, keine Doppelkodierung. Die Konfidenz je Fall steht in
  `phase2_klassifikation.json`; niedrige Konfidenz betrifft die B6-Fälle und
  yun2024:380.
- Die Stichprobe enthält nur Zellen aus vollständigen Antworten. Für
  Ausfallrecords gilt weiter Phase 1.

## 8. Empfehlung für den nächsten Schritt

**Korpus- und Gold-Audit der {unbelegt} nicht belegten Zellen, ohne
Modellaufrufe.** Prüfen, ob die Werte in der PDF, in Supplementen oder in
einer vollständigeren Korpusversion stehen. Erst danach die
V23-Recovery-Analyse und der Evidence-Mapping-Prototyp, sonst wird die
Architektur gegen einen teilweise nicht belegbaren Goldstandard gebaut.

Die eingefrorene V2-Baseline bleibt unverändert. Kein Scorer-Eingriff, keine
Gold-Anpassung.

{anhang(faelle, evidenz)}
"""
    BERICHT.write_text(bericht, encoding="utf-8")
    print(f"Bericht geschrieben: {BERICHT.name}")
    print(f"A: {dict(ca)}")
    print(f"B: {dict(cb)}")
    print(f"C: {dict(cc)}")
    print(f"unbelegt (A3+B6): {unbelegt}/50")
    return 0


if __name__ == "__main__":
    sys.exit(main())
