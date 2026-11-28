# Phase 0 — Zugangs- und Reproduzierbarkeitsprüfung META-REBUILD-02

Kandidat: Octary T, Gautama MSN, Duong H. *Effectiveness of Vitamin D Supplements
in Reducing the Risk of Falls among Older Adults: A Meta-Analysis of Randomized
Controlled Trials.* Ann Geriatr Med Res 2023;27(3):192–203.
DOI `10.4235/agmr.23.0047` · PMID `37654099` · PMCID `PMC10556715` · Lizenz CC BY-NC 4.0.

Stand: 2026-11-28. Alle Zahlen sind aus den hier genannten Dateien nachgerechnet;
Schätzungen sind als solche gekennzeichnet.

## 1. Befund: Publikation gefunden, frei zugänglich

| Quelle | Weg | Ergebnis |
|---|---|---|
| Verlags-PDF | `https://www.e-agmr.org/upload/pdf/agmr-23-0047.pdf` | 20 Seiten, 678.095 Bytes, SHA-256 `c5a6646f…4df4e` — **verifiziert** |
| Europe PMC | `…/rest/PMC10556715/fullTextXML` | 106.503 Bytes, JATS `article`, SHA-256 `68e4ca38…1ca7c` — **verifiziert** |
| PMC-PDF-Pfad | `pmc.ncbi.nlm.nih.gov/articles/PMC10556715/pdf/…` | liefert eine 1.817-Byte-HTML-Bot-Seite — **kein Zugangsweg** |
| Verlag ohne `www` | `https://e-agmr.org/…` | TLS-Fehler `SEC_E_WRONG_PRINCIPAL` — **kein Zugangsweg** |

Damit sind zwei unabhängige, belastbare Zugangswege belegt (Verlags-PDF für die
Abbildungen, Europe PMC für maschinenlesbaren Text). Die Kopien liegen lokal unter
`quellen/` und `volltexte/` (beide Ordner sind gitignoriert; Hashes in
`quellen/SHA256SUMS`).

Wichtig für spätere Ablesungen: Die Forest-Plots sind im Verlags-PDF **Vektortext**
und lassen sich mit `pdftotext` vollständig und spaltenweise lesen. Die Zahlen der
Abbildung sind damit nicht auf Sehen angewiesen.

## 2. Der Fraktur-Pool (Fig. 3): k = 8, exakt nachgerechnet

Gedruckte Gesamtzeile: OR 1,12 [0,97; 1,29], τ² = 0,01, χ² = 9,19 (df = 7),
I² = 24 %, Z = 1,59 (p = 0,11), Ereignisse 791/713 bei n = 9.955/9.991.

Nachgerechnet mit DerSimonian–Laird und Wald-KI (1,96) aus den acht Zeilen:

| Größe | gedruckt | nachgerechnet | Abweichung |
|---|---|---|---|
| OR | 1,12 | 1,1202 | 0,0002 |
| 95 %-KI | [0,97; 1,29] | [0,9741; 1,2881] | ≤ 0,004 |
| χ² (Q) | 9,19 | 9,1891 | 0,001 |
| df | 7 | 7 | 0 |
| τ² | 0,01 | 0,0089 | 0,001 |
| I² | 24 % | 23,8 % | 0,2 pp |
| Z | 1,59 | 1,5923 | 0,002 |
| Ereignisse / n | 791/713, 9.955/9.991 | identisch | 0 |

Beide Subgruppen stimmen ebenfalls: Vitamin D2 (k = 3) 1,0891 [0,817; 1,452]
gegen gedruckt 1,09 [0,82; 1,45] (χ² 5,013, τ² 0,0379, I² 60,1 %, Z 0,582);
Vitamin D3 (k = 5) 1,1334 [0,956; 1,343] gegen 1,13 [0,96; 1,34] (χ² 4,155,
τ² 0,0019, I² 3,7 %, Z 1,443). Die Subgruppen addieren sich exakt auf die
Gesamtzeile (6.802 + 3.153 = 9.955; 419 + 372 = 791).

**Damit ist die Ablesung von Fig. 3 gesichert** — nach derselben Regel wie im
Wu-2019-Audit: Teilnehmersummen und χ²/τ²/I²/Z müssen exakt aufgehen.

## 3. Die acht Primärstudien

| # | Studie (Fig.-Label) | Ref. | DOI | PMID | Ereignisse/n (D vs. P) | gedruckte OR | Volltext frei |
|---|---|---|---|---|---|---|---|
| 1 | Flicker 2005 | 31 | 10.1111/j.1532-5415.2005.00468.x | 16274368 | 25/313 vs 35/312 | 0,69 [0,40; 1,18] | nein |
| 2 | Law 2006 | 39 | 10.1093/ageing/afj080 | 16641143 | 88/1762 vs 71/1955 | 1,39 [1,01; 1,92] | nein |
| 3 | Smith 2007 | 32 | 10.1093/rheumatology/kem240 | 17998225 | 306/4727 vs 279/4713 | 1,10 [0,93; 1,30] | nein |
| 4 | Grant 2005 | 28 | 10.1016/S0140-6736(05)63013-9 | 15885294 | 212/1343 vs 196/1332 | 1,09 [0,88; 1,34] | nein |
| 5 | Pfeifer 2009 | 36 | 10.1007/s00198-008-0662-7 | 18629569 | 7/122 vs 12/120 | 0,55 [0,21; 1,44] | nein |
| 6 | Sanders 2010 | 41 | 10.1001/jama.2010.594 | 20460620 | 137/1131 vs 109/1125 | 1,28 [0,98; 1,68] | nein |
| 7 | Glendenning 2012 | 40 | 10.1002/jbmr.524 | 21956713 | 10/353 vs 10/333 | 0,94 [0,39; 2,29] | nein |
| 8 | Hin 2017 (BEST-D) | 38 | 10.1007/s00198-016-3833-y | 27986983 | 6/204 vs 1/101 | 3,03 [0,36; 25,52] | **ja** (`PMC5306173`) |

Alle acht wurden über Europe PMC mit **Titel + Publikationsjahr + Erstautor**
aufgelöst und in jedem Fall als „autor+jahr" bestätigt (`studien.json`,
`abgleich.json`). Zwei Fehltreffer der reinen Titelsuche wurden dabei verworfen:
ein Leserbrief von 2007 (Law-Titel) und das Korrigendum von 2025 (Hin-Titel).

### Gegenprobe an einer Primärpublikation

BEST-D (Hin 2017, `PMC5306173`) berichtet in Tabelle 3: „Any fracture 6 (3 %) vs
1 (1 %), p = 0,31" — genau die 6/204 gegen 1/101 aus Fig. 3. Die Meta-Analyse
fasst dabei die beiden Dosisarme (2.000 und 4.000 IU) zu **einer** Vitamin-D-Gruppe
zusammen; 204 = 102 + 102. Für den Nachbau heißt das: Armsummierung ist erlaubt,
aber sie ist eine Entscheidung, die dokumentiert werden muss.

## 4. Auffälligkeiten, die den Benchmark betreffen

1. **Fig. 5 („Fraktur nach Dosis") ist inkonsistent.** Der Fließtext beschreibt
   sechs Studien mit 10.201 Teilnehmern (OR 1,10 [0,90; 1,35]) und zwei Studien
   mit 9.745 Teilnehmern (OR 1,11 [0,94; 1,31]). Die abgebildete Tabelle zeigt
   dagegen 9 + 5 Zeilen, und ihre Ereigniszahlen sind die **Sturz**-Zahlen aus
   Fig. 2/4 (Law 770, Sanders 837, Grant 219). Fig. 5 ist damit unbrauchbar.
   **Der Fraktur-Pool Fig. 3 ist davon nicht betroffen** — seine Zeilen und
   Summen sind in sich konsistent und reproduzieren sich exakt.
2. **RECORD (Grant 2005) ist armweise erfasst:** 1.343/1.332 sind zwei Arme des
   2×2-Trials mit 5.292 Teilnehmern (Tabelle 2 nennt die Trial-Größe). Wer die
   Studie mit 5.292 ansetzt, erhält andere Gewichte — dieselbe Fehlerklasse wie
   die Kontrollverdopplung im Wu-2019-Fall.
3. **Label-Fehler in der Abbildung:** „Paul Glendenning 2012" ist RevMans
   Vorname-statt-Nachname-Artefakt (Autor: Paul Glendenning). Ein Extraktions-
   agent, der Labels wörtlich nimmt, wird diese Studie nicht auflösen.
4. **Zwei Dosisarme zu einem Arm zusammengefasst** (Hin 2017, siehe oben);
   bei Sanders 2010 und Law 2006 sind die Nenner dagegen glatte Trial-Größen.

## 5. Einstufung

| Frage | Antwort |
|---|---|
| Meta-Analyse selbst frei zugänglich? | **ja**, zwei Wege verifiziert |
| Fraktur-Pool vollständig und exakt reproduzierbar? | **ja**, k = 8, alle RevMan-Größen bis auf Rundung |
| Alle acht Primärstudien identifiziert? | **ja**, 8/8 mit DOI/PMID |
| Alle acht Primärvolltexte frei beschaffbar? | **nein**, 1/8 (nur Hin 2017); 7/8 Paywall |
| Phase-0-Gate G0 (8/8 Volltexte) bestanden? | **nein** |

**Urteil: für den Zugangsbenchmark geeignet, für den Extraktionsbenchmark noch
nicht freigegeben.** Der Fall erfüllt genau das Profil, für das er vorgeschlagen
wurde: binärer Endpunkt, kleines k, exakt nachrechenbare Originalanalyse,
eindeutig identifizierte Studien — und eine Datenbasis, deren Beschaffbarkeit
sich in einem Tag klären lässt, statt nach Tagen zu scheitern. Zusätzlich enthält
er mit Fig. 5 einen echten, belegbaren Fehler der Originalarbeit, der später als
Positivkontrolle für Fehlererkennung dienen kann.

## 6. Reproduktion

```
python scripts/octary2023_phase0.py           # Abgleich Fig. 3, offline
python scripts/octary2023_phase0.py --netz    # + Auflösung der acht Studien
```

Artefakte: `fig3_zeilen.csv` (acht Zeilen mit gedruckten und nachgerechneten
Werten), `abgleich.json` (Protokoll inkl. Abweichungen), `studien.json`
(Kennungen der acht Studien), `quellen/` und `volltexte/` (gitignoriert).

Grenzen: Die Richtigkeit der Originalzahlen ist nur für eine der acht Studien
(BEST-D) gegen die Primärpublikation geprüft. Für die übrigen sieben belegt der
Abgleich nur, dass die Ablesung der Abbildung korrekt ist — nicht, dass die
Autoren die Primärdaten richtig übertragen haben.
