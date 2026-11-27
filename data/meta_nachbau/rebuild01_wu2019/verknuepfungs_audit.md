# META-REBUILD-01 — Verknüpfungs-Audit (Schritt A)

**Fall:** Wu et al., *Effects of sodium-glucose cotransporter 2 inhibitors in
addition to insulin therapy on cardiovascular risk factors in type 2 diabetes
patients: A meta-analysis of randomized controlled trials*, Journal of Diabetes
Investigation, DOI `10.1111/jdi.12876`, PMID `29923322`, PMC `PMC6400156`,
Lizenz laut Europe PMC `cc by-nc`.
**Stand:** 2026-11-27. **Modus:** offline, read-only, kein Modellaufruf.
**Grundlage:** `quellen/PMC6400156.xml` (HTTP 200, 96.183 Bytes,
sha256 `50bfafc2…1e6ec2`) — der in Schritt A abgerufene Volltext.

## 1. Wie die Kürzel aufgelöst wurden

Die Studienübersicht des Artikels (Tabelle 1, „Study characteristics") nennt
die zehn Studien nicht mit Kennungen, sondern mit **Initialen plus
hochgestellter Referenznummer**: `JPW 2009` gefolgt von einer hochgestellten
`14`, `JPW 2014` gefolgt von `15`, und so weiter. Die Nummer verweist auf den
Eintrag im Literaturverzeichnis. Damit ist die Zuordnung nicht aus dem
Gedächtnis ergänzt, sondern aus dem Artikel selbst ableitbar.

Das Kürzel selbst ist die umgekehrte Initialenfolge des Erstautors
(`Wilding JP` → `JPW`, `Rosenstock J` → `JR`, `Neal B` → `BN`,
`Inagaki N` → `NI`, `Ishihara H` → `HI`, `Araki E` → `EA`,
`Suzuki K` → `KS`, `Terauchi Y` → `YT`).

`scripts/pruefe_wu2019_verknuepfung.py` prüft jede dieser Zuordnungen
maschinell gegen das XML: Referenznummer vorhanden, DOI/PMID/PMCID
zeichengenau identisch mit den `ext-link`-Angaben genau dieser Referenz, und
die Marke `JPW 200914` in Tabelle 1 vorhanden. Ergebnis: **10/10 bestanden,
keine Abweichung**. Die Tabelle liegt als `study_linkage_schrittA.csv`.

**NCT-IDs:** Der Artikel nennt an keiner Stelle eine NCT-Nummer
(0 Treffer für `NCT[0-9]+` im Volltext). Die Spalte bleibt leer; hier wurde
nichts recherchiert, was nicht im Artikel steht.

## 2. Die zehn Studien

| Kürzel | Ref. | Publikation | DOI | PMID | PMCID | Dauer | Arme laut Tab. 1 |
|---|---:|---|---|---|---|---:|---|
| JPW 2009 | 14 | Wilding JP et al. Diabetes Care 2009;32:1656–1662 | 10.2337/dc09-0517 | 19528367 | PMC2732143 | 12 Wo. | Dapagliflozin 10/20 mg + Insulin + OAD |
| JPW 2014 | 15 | Wilding JP et al. Diabetes Obes Metab 2014;16:124–136 | 10.1111/dom.12187 | 23911013 | — | 104 Wo. | Dapagliflozin 2,5 / 5–10 / 10 mg + Insulin ± OAD |
| JR 2014 | 17 | Rosenstock J et al. Diabetes Care 2014;37:1815–1823 | 10.2337/dc13-3055 | 24929430 | — | 52 Wo. | Empagliflozin 10/25 mg + Insulin (MDI) ± Metformin |
| JR 2015 | 16 | Rosenstock J et al. Diabetes Obes Metab 2015;17:936–948 | 10.1111/dom.12503 | 26040302 | PMC5034797 | 78 Wo. | Empagliflozin 10/25 mg + Basalinsulin ± OAD |
| BN 2015 | 19 | Neal B et al. Diabetes Care 2015;38:403–411 | 10.2337/dc14-1237 | 25468945 | — | 52 Wo. | Canagliflozin 100/300 mg + Insulin |
| NI 2016 | 18 | Inagaki N et al. Cardiovasc Diabetol 2016;15:89 | 10.1186/s12933-016-0407-4 | 27316668 | PMC4912792 | 16 Wo. | laut Tab. 1: „Canagliflozin 100 mg" |
| HI 2016 | 20 | Ishihara H et al. Diabetes Obes Metab 2016;18:1207–1226 | 10.1111/dom.12745 | 27436788 | PMC5484364 | 16 Wo. | Ipragliflozin 50 mg + Insulin ± DPP-4 |
| EA 2016 | 21 | Araki E et al. Diabetes Obes Metab 2017;19:562–570 | 10.1111/dom.12853 | 27987240 | — | 16 Wo. | Dapagliflozin 5 mg + Insulin ± OAD |
| KS 2016 | 22 | Suzuki K et al. J Clin Med Res 2016;8:805–814 | 10.14740/jocmr2741w | 27738482 | PMC5047019 | 24 Wo. | Tofogliflozin 20 mg ± Glargin, zwei Interventionszeilen |
| YT 2017 | 23 | Terauchi Y et al. Diabetes Obes Metab 2017;19:1397–1407 | 10.1111/dom.12957 | 28371205 | PMC5637911 | 16 Wo. | Tofogliflozin 20 mg + Insulin ± OAD |

Alle zehn Publikationen zwischen 2009 und 2017 — das deckt sich mit der
Angabe des Artikels, die zehn verbliebenen Studien seien „published between
2009 and 2017". Sechs von zehn haben eine PMCID, vier nicht (JPW 2014,
JR 2014, BN 2015, EA 2016).

## 3. Der Verdacht: JPW und JR je zweimal

Geprüft wurde nicht, ob die Kürzel gleich sind, sondern ob die **Kohorten**
gleich sind. Dafür liefert Tabelle 1 selbst die Prüfmerkmale: Interventionsarme,
Dauer, Baseline.

**JPW 2009 vs. JPW 2014 — getrennte Trias.**

| Merkmal | JPW 2009 | JPW 2014 |
|---|---|---|
| Dauer | 12 Wochen | 104 Wochen |
| Dosisarme | 10 mg, 20 mg | 2,5 mg; 5/10 mg; 10 mg |
| Diabetesdauer | 12,28 (SD 6,27) Jahre | 13,59 (SD 7,27) Jahre |
| Alter | 56,70 (SD 8,90) | 59,31 (SD 8,21) |
| BMI | 35,51 (SD 4,27) | 33,12 (SD 5,32) |

Zwei Publikationen mit unterschiedlicher Laufzeit, unterschiedlichen
Dosisarmen und unterschiedlicher Baseline. Eine 2-Jahres-Fortschreibung
derselben 12-Wochen-Studie wäre mit diesen Zahlen nicht vereinbar.
Risiko: **niedrig**. Vollständig ausschließen lässt es sich erst mit beiden
Volltexten (Fallzahlfluss im CONSORT-Diagramm).

**JR 2014 vs. JR 2015 — getrennte Trias.**

| Merkmal | JR 2014 | JR 2015 |
|---|---|---|
| Insulinschema | mehrfach tägliche Injektionen (MDI) | Basalinsulin |
| Dauer | 52 Wochen | 78 Wochen |
| Diabetesdauer | > 8,78 Jahre | > 4,72 Jahre |
| BMI | 34,8 (SD 4,10) | 32,2 (SD 5,90) |

Die beiden Rosenstock-Studien prüfen Empagliflozin gegen zwei verschiedene
Insulinregime. Unterschiedliche Population, unterschiedliche Laufzeit.
Risiko: **niedrig**.

**Ergebnis für die Ausgangsfrage:** Die doppelten Kürzel JPW und JR sind
**keine** Doppelzählung. Es sind vier verschiedene Trias.

## 4. Der Fund, den der Auftrag nicht erwartet hatte: NI 2016 und HI 2016

Der Verdacht auf eine doppelte Kohorte besteht — nur nicht bei JPW/JR, sondern
bei den beiden japanischen Ipragliflozin-Studien:

- Beide Referenzen tragen **denselben Trial-Namen: IOLITE**.
- Beide Titel sind nahezu wortgleich: „Efficacy and safety of ipragliflozin as
  add-on therapy to insulin in Japanese patients with type 2 diabetes mellitus
  (IOLITE): a multi-centre, randomized, placebo-controlled, double-blind study".
- Beide haben laut Tabelle 1 **16 Wochen** Laufzeit.
- Beide untersuchen dieselbe Population (japanische Patienten mit
  Insulintherapie).

Zusätzlich steht in Tabelle 1 für NI 2016 als Intervention
**„Canagliflozin + insulin, 100 mg"** — die zugehörige Referenz 18 ist aber
eine **Ipragliflozin**-Arbeit. Entweder ist diese Tabellenzelle falsch
(vermutlich aus der Neal-Zeile kopiert), oder die hochgestellte Nummer zeigt
auf die falsche Referenz. Die übrigen neun Zeilen sind in sich stimmig
(Substanz der Referenz = Substanz der Tabellenzelle), was für einen
Übertragungsfehler in genau dieser Zelle spricht.

**Konsequenz:** Wenn NI 2016 und HI 2016 dieselbe Kohorte beschreiben, enthält
die Meta-Analyse **neun unabhängige Kohorten, nicht zehn**, und die publizierten
Effekte sind mit doppelt gezählten Teilnehmern gepoolt. Das ist keine
Nebenbemerkung: Es betrifft die Unabhängigkeit der Beobachtungen und damit die
Breite der Konfidenzintervalle. Ohne die beiden Primärvolltexte ist die Frage
**nicht entscheidbar** — beide sind über PMC zugänglich (PMC4912792,
PMC5484364), also in einem Schritt B mit zwei Anfragen auflösbar.

Status in `studien_v2.json`: `identifiziert_kohorte_ungeklaert`,
`doppelzaehlung_risiko = hoch`.

## 5. Zweiter Mechanismus: geteilte Kontrollarme

Unabhängig von der Kohortenfrage führt Tabelle 1 mehrere Dosisarme gegen
**eine** Kontrollzeile:

| Studie | Interventionszeilen | Kontrollzeile |
|---|---:|---|
| JPW 2009 | 2 (10, 20 mg) | 1 |
| JPW 2014 | 3 (2,5; 5/10; 10 mg) | 1 |
| JR 2014 | 2 (10, 25 mg) | 1 |
| JR 2015 | 2 (10, 25 mg) | 1 |
| BN 2015 | 2 (100, 300 mg) | 1 |
| KS 2016 | 2 (Tofogliflozin ± Glargin) | 1 |

Wird je Dosisarm ein eigener Effekt gebildet und in den Pool gegeben, geht
dieselbe Kontrollgruppe mehrfach ein — das Intervall wird künstlich schmal.
Bei KS 2016 ist es studienintern besonders leicht zu übersehen: zwei
Interventionszeilen, zwei Zeilen lang dieselbe Kontrolle.

Ob die Autoren die Arme zusammengefasst, einen Arm gewählt oder die Kontrolle
geteilt haben, ist im Text **nicht angegeben**. Das ist ein Methodikfeld für
`meta_analysis_methodology.md`, kein Ergebnis dieses Audits.

## 6. Was dieses Audit belegt und was nicht

**Belegt (aus dem abgerufenen Artikel, maschinell geprüft):**

- 10/10 Kürzel sind eindeutig einer Publikation zugeordnet, mit DOI und PMID;
  6/10 zusätzlich mit PMCID.
- JPW und JR sind vier verschiedene Trias, keine Mehrfachpublikation.
- NI 2016 und HI 2016 tragen dasselbe Trial-Akronym und dieselbe Laufzeit;
  Tabelle 1 widerspricht bei NI 2016 der zitierten Substanz.
- Der Artikel nennt keine NCT-Nummern.

**Nicht belegt (braucht die Primärvolltexte):**

- Ob NI 2016 und HI 2016 tatsächlich dieselben Teilnehmer beschreiben.
- Ob die Tabellenzelle von NI 2016 ein Fehler ist.
- Wie Dosis- und Kontrollarme gepoolt wurden.
- Welches k der Artikel je Endpunkt berichtet: Der Abstract nennt nur das
  Gesamt-k = 10; die Studienzahl je Endpunkt steht ausschließlich in den
  Forest-Plots (Abbildungen 1–8), die im XML nicht als Zahlen vorliegen.
- Ob die sechs PMC-Volltexte tatsächlich im OA-Subset abrufbar sind. Eine
  PMCID ist kein Zugriffsbeleg — im 93-DOI-Prototyp hatten 22 von 93 DOIs
  eine PMCID, aber keine abrufbare OA-XML.

## 7. Folge für das Gate

Gate G0 verlangt **verifizierten Volltextzugriff für 10/10**. Der Stand ist:

| Prüfschritt | Stand |
|---|---|
| Studienidentität | **10/10** (vorher 0/10) |
| DOI vorhanden | 10/10 |
| PMID vorhanden | 10/10 |
| PMCID vorhanden | 6/10 |
| Volltextzugriff verifiziert | **0/10** (Schritt B nicht freigegeben) |
| Kohortenunabhängigkeit geklärt | **8/10**; NI/HI offen |

G0 ist damit **weiterhin nicht bestanden**, aber die Begründung hat gewechselt:
Es fehlt nicht mehr die Identität, sondern nur noch der Zugriff — plus eine
offene Kohortenfrage, die zwei der zehn betrifft.
