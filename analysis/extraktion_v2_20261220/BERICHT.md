# Extraktionssystem Version 2 – Abschlussbericht (20.12.2026)

**Stand:** gebaut, deaktiviert, nirgends angeschlossen. Kein Modellaufruf, keine Meta-Analyse. Wie gut das Modell mit der neuen
Anweisung antwortet, ist **nicht gemessen**. Belegt ist nur das Verhalten der Codeprüfung.

Code: `research_agent/meta/extraktion_skills/v2/` · Tests: `research_agent/tests/test_extraktion_v2.py`

## 1. Änderungen gegenüber Version 1

| Thema | Version 1 | Version 2 |
|---|---|---|
| Anweisung | Rahmen und drei Skills, 7.297 Zeichen | eine Anweisung, 3.925 Zeichen |
| Studientext | vollständig, mit Koordinaten | unverändert vollständig, mit Koordinaten |
| Fallzahl, Skalen | durfte leer bleiben (`null`, `[]`) | Pflichtaufgaben: gefunden, nicht berichtet oder unklar; bei Skalen auch nicht anwendbar |
| Ausgelassene Angabe | fiel nicht eigens auf | steht in `fehlend`, nie bestätigt |
| Begründete Enthaltung | vermischt mit „offen“ | steht getrennt in `enthaltungen`, gilt als vollständige Antwort, nie als bestätigt |
| Fallzahl | Wert je Rolle | ein Wert mit Grundlage: dieses Ergebnis oder Gesamtstichprobe; andere Zahlen getrennt |
| Skalen | gedruckte und verwendete Richtung vom Modell | Modell nennt ursprüngliche Richtung und Umpolung getrennt; die Richtung im Ergebnis leitet der Code ab, nur wenn beides bestätigt ist |
| Mehrere Messungen | Modell wählt oder meldet unklar | ohne Vorgabe gilt die erste Messung (deine Methodenentscheidung); eine spätere wird nie bestätigt |
| Zitat | anderes Anführungszeichen = Widerspruch | Satzzeichenvarianten, Leerzeichen und Auslassungspunkte am Rand sind egal |
| Zitat und Inhalt | ein Befund | zwei Befunde (`ebene`: zitat oder inhalt) |
| Nicht gefundenes Zitat | Widerspruch | offen, sichtbar in `zitatfehler`; belegt nichts |
| Korrelationswert, Zelle, Vorzeichen | streng | gleich streng |

## 2. Umgesetzte Erkenntnisse aus dem Benchmark

- **Schweigen des Modells** (Fallzahl und Skalen fehlten bei drei auswertbaren Antworten): jetzt Pflichtaufgaben. Meldet das Modell „nicht berichtet“,
  obwohl an der Tabelle eine Fallzahl oder im Text eine eindeutige Richtung steht, ist das ein Widerspruch.
- **Komponente statt Gesamtwert** (PMC8817630) und **Regressionsgewicht** (PMC11884112): beides ausdrücklich ausgeschlossen.
- **Neun Werte in einem Feld** (PMC12835080): mehrere Werte werden nie ausgewählt, der Fall bleibt offen.
- **Fehlalarme**: Anführungszeichen, Auslassungspunkte, leere erste Tabellenspalte und nummerierte Köpfe ohne passende Zeile behoben.
- **Fußnotenziffer am Namen**: wird nur ignoriert, wenn alle Zeilen der Tabelle dieselbe tragen.

## 3. Bewusst entfernte Regeln

- Beispiellisten, Rollenaufschlüsselung der Fallzahl, Wertebereich der Skala, verwendete Richtung als Modellangabe, Wiederholung der Variablennamen.
- Doppelte Regeln zu Zitaten und Enthaltung: stehen jetzt einmal am Anfang.

Version 1 bleibt unverändert im Repo; ein Test vergleicht ihre acht Dateien mit den Prüfsummen aus Commit `3e85611`.

## 4. Testergebnisse

- Neue Tests: 59 bestanden, darunter alle acht verlangten Fälle.
- Gesamte Testsuite: 2563 bestanden, 2 übersprungen (vorher 2504 und 2).
- 835 Projektdateien (Originaldaten, Läufe): verändert keine. Golddaten, Scorer und bestehende Schemas nicht angefasst.

Trockenprobe mit den gespeicherten Benchmark-Antworten (in das neue Format übertragen, nichts ergänzt), Korrelationsteil:

| Antworten | Prüfung | richtig: bestätigt | richtig: offen | richtig: Widerspruch | falsch: bestätigt | falsch: offen |
|---|---|---|---|---|---|---|
| Skill | v1 | 5 | 9 | 7 | 0 | 1 |
| Skill | v2 | 7 | 13 | 1 | 0 | 1 |
| neutral | v1 | 5 | 7 | 9 | 0 | 1 |
| neutral | v2 | 7 | 12 | 2 | 0 | 1 |

Die verbliebenen Widersprüche sind sachlich richtig: Bei PMC12866066 zeigt das Modell auf die leere Spiegelzelle, bei PMC13658166
nennt es eine Korrelationsart, die im Dokument nicht steht.

Absichtlich gefälschte Angaben auf Basis der Skill-Antworten: **keine wurde bestätigt.**

| Fälschung | Widerspruch | offen |
|---|---|---|
| Vorzeichen, Ziffer, Korrelationsart (je 18) | 54 | 0 |
| Nachbarzeile, Nachbarspalte (je 15) | 30 | 0 |
| andere Fallzahl | 10 | 5 |
| Richtung gedreht | 20 | 9 |
| Umpolung ohne Beleg | 28 | 2 |

Gegenprobe zum Schweigen: Würde das Modell bei allen 22 Studien fälschlich „Fallzahl nicht berichtet“ melden, meldet die Prüfung
8-mal einen Widerspruch und 14-mal „der Text nennt aber Personenzahlen“. Unbemerkt bleibt kein Fall (`probe_schweigen.json`).

## 5. Bekannte Grenzen

1. **Die neue Anweisung ist ungetestet.** Eine kürzere Anweisung kann besser oder schlechter sein.
2. **Die 22 Benchmark-Studien sind jetzt Entwicklungssatz.** Die Fehlalarme wurden an ihnen behoben; die Zahlen oben sind deshalb
   günstig verzerrt und kein Nachweis für neue Studien.
3. **Viel bleibt offen.** 14 von 21 richtigen Korrelationen der Skill-Antworten bestätigt der Code nicht: unbekannte Abkürzungen, mehrere Werte im Satz,
   mehrere Korrelationsarten. Fallzahl und Skalen sind häufiger offen als bestätigt.
4. **Falsche Werte werden nicht sicher erkannt.** Die zwei bekannten falschen Werte blieben offen, aber nicht als Widerspruch.
5. **Pflicht kann zum Raten verleiten.** Deshalb ist die Enthaltung gleichwertig erlaubt; ob das Modell sie nutzt, muss der nächste Benchmark zeigen.
6. **Richtungssätze erkennt der Code nur in üblichen englischen Formen.** Auch „keine Umpolung im Text“ heißt nur: keine beschriebene.
7. **Zitate mit Auslassung in der Mitte** gelten weiter als nicht wörtlich.
8. Bestätigt heißt: maschinell am Dokument nachvollzogen. Es ist keine menschliche Freigabe; `freigabe` bleibt immer „offen“.

## 6. Vor dem nächsten Benchmark nötig

Validierungssatz aus einem anderen Thema und ein von Menschen unabhängig geprüfter Referenzsatz. Beides fehlt noch. Auswahl, Modell und
Auswertung werden vor dem ersten Aufruf festgeschrieben.
