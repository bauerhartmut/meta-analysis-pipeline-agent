# Bericht P3 — gold-unabhängige Namensauflösung

Datum: 26.11.2026 · Auftrag: P3a–P3d · Status: **abgeschlossen; Namensebene
funktioniert, Zellabdeckung unverändert**

Kurzfassung: Die Namensauflösung findet 9.082 Kandidaten, löst 181 von 927
Registerbezeichnungen eindeutig auf (55 von 353 Armen, 126 von 574 Outcomes) und
dokumentiert 50 Konflikte. Auf der Zellebene von P2 bringt sie **keinen** Gewinn:
29 gebundene Zahl-hypothesen vorher, 26 nachher. Der Grund ist messbar und nicht
die Namensauflösung — siehe Abschnitt 5.

## 1. P3a Kandidatenerkennung

Aus 120 Dokumenten, 141 Tabellen mit Kandidaten:

| Quelle | Kandidaten |
| --- | --- |
| Zeilenlabel | 4.219 |
| Gruppenzeile | 2.231 |
| Spaltenkopf | 1.225 |
| Caption/Abschnitt | 489 |
| Fußnote | 25 |
| Register (Kontext) | 893 |
| **Summe** | **9.082** |

Jeder Kandidat trägt Quelle, Dokument, Tabellen-ID, Zeile/Spalte und eine
lesbare Fundstelle (`PMC4319071/table2 Z7 S6`). Ø 28,8 Kandidaten je Tabelle.

Zwei Filterregeln waren nötig und sind getestet: Kennzahlzeilen (`Mean (SD)`)
und Zeilenlabels mit Kennzahlklammer (`Age (years), mean (SD)`) sind keine Namen;
Rollenwörter (`Control`, `Intervention`) sind dagegen ausdrücklich Namen und
werden nicht gefiltert — der häufigste Arm heißt „Control".

## 2. P3b Signale

Getrennt implementiert, jedes mit eigenem Wert und eigener Begründung:

| Signal | stark | Wirkung |
| --- | --- | --- |
| `normalisiert` | ja | identische Normalform (Kleinschreibung, Generika, Plural, Schreibvariante) |
| `synonym` | ja | reine Rollenbezeichnung, z. B. „usual care" ↔ „control" |
| `abkuerzung` | ja | Akronym, z. B. „RTE" ↔ „ready-to-eat cereal" |
| `querverweis` | ja | ein Name enthält den anderen vollständig (≥ 3 Token) |
| `teilmenge` | ja | alle Token des kürzeren Namens im längeren |
| `token` | nein | Jaccard-Überlappung |
| `sprachvariante` | nein | gleiches führendes Stammwort |
| `position` | nein | erster/letzter Arm |
| `gruppengroesse` | nein | gleiche Fallzahl |
| `zahlenkonflikt` | Sperre | Tabelle nennt eine Zahl, die im Register fehlt |

Position und Gruppengröße können einen Status weder erzeugen noch tragen: ohne
starkes Signal bleibt es bei `ambiguous` mit dem Vermerk „Aehnlichkeit allein
bindet nicht". Das ist per Test abgesichert.

Neu gegenüber dem Auftragstext ergab sich der **Zahlenkonflikt**: „etoricoxib
90 mg" darf nicht auf „Etoricoxib 90 mg (120 mg loading dose)" zeigen, obwohl
alle Wörter passen. Der Tabellenname darf präziser sein, aber keine fremde Zahl
nennen — sonst `invalid`.

## 3. P3c Ergebnisse der Auflösung

927 Registerbezeichnungen (353 Arme, 574 Outcomes) gegen 9.082 Kandidaten:

| Status | Anzahl | Anteil |
| --- | --- | --- |
| `bound` | 181 | 19,5 % |
| `ambiguous` | 430 | 46,4 % |
| `unbound` | 266 | 28,7 % |
| `invalid` | 50 | 5,4 % |

Die 50 Konflikte: **35 Verschmelzungen** (ein Tabellenname trägt zwei
Registerarme, z. B. „Naproxen 1000 mg" für 500-mg- und 1000-mg-Arm, „Education
>12 years" für beide Bildungsarme) und **15 Aufspaltungen** (ein Registerarm
zeigt auf zwei Tabellennamen). Beide Arten sind mit Fundstelle und Begründung
im JSON dokumentiert.

Beispiele gelungener Auflösung: `Placebo` → `Placebo` (normalisiert + Synonym),
`Intensive lifestyle intervention (ILI) group` → `ILI` (Akronym), `Continuous
surveillance, unit B` → `Control group: Continuous surveillance, unit B`
(Querverweis), `etoricoxib 90 mg once daily` → `Etoricoxib 90 mg` (Teilmenge).

## 4. P3d Kennzahlen (goldfrei)

| Kennzahl | Wert |
| --- | --- |
| Arm Anchor Coverage | **15,58 %** (55 von 353) |
| Outcome Anchor Coverage | **21,95 %** (126 von 574) |
| Name Resolution Precision | 1,00 — siehe Einschränkung |
| False Merge Rate | **6,95 %** (vor Konfliktbehandlung) |
| Ambiguity Rate | **65,05 %** der gewerteten Fälle |

**Einschränkung zur Precision:** Ohne Gold misst sie nur „Bindung trägt ein
starkes Signal und ist konfliktfrei" — das ist per Konstruktion nahe 1 und
**keine** Genauigkeit. Die einzige echte Präzisionsmessung bleibt der Ankerlauf
(Abschnitt 5): 2 von 4 gebundenen Ankern sind arm- und kennzahlkorrekt.

## 5. Abdeckungsänderung gegenüber P2

Gleiche P2-Regeln, einmal mit rohen Registernamen, einmal mit den aufgelösten
Tabellennamen als Alias (nur `bound` wird als Alias verwendet):

| | P2 | P3 |
| --- | --- | --- |
| `bound` | 29 | **26** |
| `ambiguous` | 511 | 721 |
| `unbound` | 56.710 | 56.503 |
| Abdeckung | 0,05 % | 0,05 % |

**Kein Gewinn, eher eine Verschiebung von „gebunden" nach „mehrdeutig".** Die
Ursache ist strukturell und wichtig für die Planung: Ein zusätzlicher Alias
erhöht die Zahl der Kandidaten, die dieselbe Signatur (Dokument, Tabelle, Arm,
Outcome, Zeitpunkt, Kennzahl) erfüllen. Die Entdopplung aus P2 markiert diese
Zellen dann korrekt als konkurrierend. Mehr Namen erzeugen also mehr Konkurrenz,
nicht mehr Eindeutigkeit.

Der Ankerlauf bestätigt das: 20 von 20 SE-Werten sind Kandidaten, **4 gebunden,
2 arm- und kennzahlkorrekt** — identisch zu P2. Bei PMC4319071 bleibt der
Interventionsarm unauflösbar: Register „Individual cognition and self-regulation
processes intervention", Tabelle „Plus"/„Basic". Dafür gibt es kein sprachliches
Signal, nur eine externe Armdefinition.

## 6. Die sechs Abschlussfragen

1. **Neue Armkandidaten:** 9.082 insgesamt, davon 8.189 aus Tabellen (vorher
   nicht erhoben) und 893 aus dem Register.
2. **Registerarme mit Tabellenanker:** 55 von 353 (15,58 %).
3. **Outcomes eindeutig zugeordnet:** 126 von 574 (21,95 %).
4. **Konflikte:** 50 widersprüchliche Fälle (35 Verschmelzungen, 15
   Aufspaltungen), zusätzlich 430 mehrdeutige Auflösungen.
5. **Abdeckung gegenüber P2:** unverändert bei 0,05 % auf Zellebene (29 → 26);
   auf Namensebene neu messbar: 15,6 % Arme, 22,0 % Outcomes.
6. **Noch unabhängig zu validieren:** alle 181 Bindungen, besonders die 405
   Teilmenge-Signale (schwächstes starkes Signal); die 141 Tabellen mit
   Kandidaten; und die Registerkontexte selbst — bei PMC4319071 und PMC5976949
   passen Registertext und Tabelle inhaltlich nicht zusammen, was eher ein
   Extraktionsfehler im Kontext als ein Auflösungsproblem ist.

## 7. Grenzen

Keine Goldwerte in `zuordnung/` (per Test geprüft), kein Netz, keine
Modellaufrufe, keine neuen Formeln, keine Änderung an V2.0 oder am Scorer. Das
Scoring liest Gold ausschließlich in `v22p_03_scoring.py`. Die 20 SE-Anker
bleiben Regressionstest, die 15 XML-Treffer getrennte Prüfmenge (0 von 15
gebunden, unverändert).

## 8. Empfehlung für den nächsten Schritt

**P4: Zeilenidentität statt weiterer Namensarbeit — und dafür die Register-
kontexte prüfen.**

Begründung: P3 hat den Namensengpass so weit gelöst, wie es ohne externes Wissen
geht (16 % Armanker bei völlig unterschiedlichen Bezeichnungen). Der verbleibende
Blocker ist die Zeilenidentität: 721 mehrdeutige Zellen entstehen, weil mehrere
Zellen dieselbe Signatur erfüllen. Zwei konkrete Hebel, beide goldfrei:

1. **Registerkontext-Audit** (hoher Hebel, geringe Kosten): Bei PMC4319071 ist
   der Comparator eines Records die Interventionsgruppe eines anderen — das
   deutet auf fehlerhafte Kontextextraktion. Ein Audit der 148 Kontexte gegen
   die Tabellen würde die Bezugsgröße selbst reparieren, bevor weitere Regeln
   darauf aufbauen.
2. **Zeilenidentität schärfen** (mittlerer Hebel): Die Signatur braucht ein
   Zeilenmerkmal (Label-Kern oder Gruppenzeile), damit zwei Zeilen derselben
   Tabelle nicht mehr kollidieren. Das ist eine P2-Erweiterung, keine neue
   Formel.

Nicht empfehlenswert: weitere Synonymlisten. Sie erhöhen nach Abschnitt 5 die
Konkurrenz und damit die Mehrdeutigkeit, ohne die Bindung zu verbessern.
