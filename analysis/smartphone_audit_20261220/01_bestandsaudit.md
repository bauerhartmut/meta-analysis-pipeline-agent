# Bestandsaudit: Lauf 20261219_231601

Stand 2026-12-20. Geprüft wurden die 30 gelesenen Studien an den lokalen
Volltexten, nach [00_protokoll.md](00_protokoll.md). Einzelheiten je Studie:
[02_studien.csv](02_studien.csv), erzeugt und gegen die Volltexte geprüft durch
[pruefe_studien.py](pruefe_studien.py). Prüfer ist eine KI; eine menschliche
Zweitprüfung steht aus.

## Ergebnis

**Das bisherige r = 0,364 (k = 12) ist nicht veröffentlichungsreif.** Im Pool
stehen eine zurückgezogene Studie und eine falsche Fallzahl, und mindestens
zwei geeignete Studien fehlen. Ein neuer Gesamteffekt wird hier bewusst nicht
genannt, weil 36 Studien noch ungelesen sind.

| Urteil | im Pool (12) | nicht im Pool (18) |
|---|---|---|
| belegt, Pearson | S02, S04, S06, S11 (n falsch), S19, S22, S25, S29 | S13 |
| belegt, Spearman (getrennt) | S05, S15 | S30 |
| unsicher | S23 | S14, S27 |
| Ausschluss | S03 | 14 übrige |

## Befunde

| Nr. | Fundstelle | Problem | Folge | Korrektur | Automatisch zulässig | Mensch nötig |
|---|---|---|---|---|---|---|
| B1 | S03, PMC13018123 | Studie ist zurückgezogen (08.09.2026). Das System erkennt das nicht, obwohl es im Titel steht. | Darf nicht in den Pool | Ausschluss | Erkennung ja | Bestätigung |
| B2 | S11, PMC12003382 | n = 719 angesprochen, ausgewertet 527 | Gewicht zu hoch | n = 527 | nein | ja |
| B3 | S13, PMC12450477 | Geeignete Studie (r = 0,248, n = 391) verworfen, weil „PSQI score“ nicht als Schlafqualität erkannt wurde | Auswahlfehler | Zieltor kennt PSQI | ja, nach Freigabe der Regel | ja |
| B4 | S27, PMC10624267 | Studie (r = 0,355, n = 5075) verworfen, weil das Titel-Tor „smartphone use“ nicht erkannte | Auswahlfehler | Titel-Tor prüfen; Korrelationsart klären | teilweise | ja |
| B5 | S30, PMC8611562 | Tabelle mit rho = 0,388 (n = 500) nicht ausgelesen | Auswahlfehler | nachlesen | nein | ja |
| B6 | S14, PMC12513410 | Arbeit nennt r = 0,126 und r = 0,023 für dasselbe Paar | nicht verwertbar | Autoren fragen | nein | ja |
| B7 | S23, PMC11280214 | Zelle stimmt, Korrelationsart nicht genannt | nicht in die Pearson-Analyse | Autoren fragen | nein | ja |
| B8 | S05, S15 | Spearman mit Pearson gemischt | Primäranalyse unsauber | getrennt auswerten | ja, nach Freigabe | ja |
| B9 | S25, PMC10294134 | Bericht nennt als Outcome „Depression“. Der Wert gehört zum PSQI. | Wert richtig, Beschriftung falsch | Beschriftung | nein | ja |
| B10 | Tabelle 1 des Berichts | Belegzitate werden abgeschnitten, bei S02, S03 und S04 genau vor dem Wert | Leser kann nicht prüfen | ganzes Zitat, dazu Zeile und Spalte | ja | nein |
| B11 | PRISMA-Tabelle | 30 „eingeschlossen“, darunter 10 mit Schülern oder Jugendlichen und 2 ohne reine Studierendenstichprobe (S07, S26) | Einschlusszahl falsch | Population beim Screening prüfen | Vorschlag ja | ja |
| B12 | PRISMA-Tabelle | 113 Treffer nicht exportiert, 36 geeignete nicht gelesen | Auswahlfehler | Grenzen aufheben | ja, neuer Lauf | Freigabe |
| B13 | Suche | nur Europe PMC, nur frei verfügbare Volltexte | Auswahlfehler | weitere Datenbanken | teilweise | ja, Zugänge |
| B14 | Validierung | 41 Warnungen „Dokumenttext fehlt im Store“, 1 Warnung zur fehlenden Qualitätsbewertung | 41 betreffen nicht gepoolte Zeilen; ihre Zitate sind ungeprüft | Volltexte auch dort hinterlegen | ja | nein |
| B15 | Bericht | keine Qualitätsbewertung, kein GRADE, keine Grafiken | Manuskript unvollständig | ergänzen | Entwurf ja | ja |
| B16 | S11, PMC12003382 | Gedruckte Mittelwerte liegen außerhalb der Skalen: Sucht 5,77 (SAS-SV: 10 bis 60), Schlaf 25,40 (PSQI: 0 bis 21). Vermutlich vertauscht. | r = 0,40 bleibt gleich, aber ein Berichtsfehler der Primärstudie | in der Qualitätsbewertung vermerken | Skalenprüfung ja | ja |

## Rückzüge und Korrekturen

- Von 109 Volltexten ist nach lokalem Stand nur S03 selbst zurückgezogen. Grund laut Verlag:
  fehlende Nutzungserlaubnis für den Schlaffragebogen. Ein Datenfehler wird
  nicht genannt; ausgeschlossen wird sie trotzdem.
- PMC13221434 und PMC12832399 tragen dieselbe XML-Markierung, aber nur, weil
  sie eine zurückgezogene Arbeit **zitieren**. Eine automatische Erkennung muss
  das trennen, sonst wirft sie gültige Studien hinaus.
- Die Korrektur zu S15 betrifft nur die Schreibweise eines Autorennamens. Die
  Korrektur zu PMC13635312 (nicht gelesen im Lauf) ist noch offen.

## Überschneidende Kohorten

Unter den 16 Studierendenstichproben mit Korrelation nennen keine zwei dieselbe
Hochschule, soweit der Ort angegeben ist. S23 und S27 stammen beide aus dem
September 2022 und haben Autoren mit Bezug zur Universität Nantong, erhoben
wurde aber an verschiedenen Hochschulen. S06 und S25 nennen ihre Hochschule nur
umschrieben oder indirekt, S02, S14 und S29 nennen nur Stadt oder Region.

## Grenzen dieses Audits

- Geprüft wurden Volltextauszüge, nicht die PDF-Seiten. Seitenzahlen fehlen.
- `nicht erhoben` in der CSV heißt: in diesem Schritt nicht festgestellt.
- Die Qualitätsbewertung je Studie (JBI) ist nicht Teil dieses Schritts.
