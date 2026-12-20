# Skills v1: Korrelationstabelle, Fallzahl, Skalen

Stand 2026-12-20. Gebaut und getestet, **ausgeschaltet und nirgends angeschlossen**.
Kein Modell wurde aufgerufen, kein Netz benutzt, keine Meta-Analyse gestartet.

## Ergebnis in Kürze

- Drei Skills, Lader, Codeprüfung und Archiv sind fertig, mit 53 eigenen Tests.
- In einer Trockenprobe mit 279 absichtlich falschen Behauptungen hat die jeweils zuständige Prüfung
  keine bestätigt: 266 wurden als widersprüchlich gemeldet, 13 blieben „nicht automatisiert prüfbar“.
- Die Prüfung ist streng: Von den 40 bekannten Angaben wird **keine vollständig** bestätigt.
  Nur den Korrelationsteil bestätigt sie bei 16 von 40. Viel Handarbeit spart sie so noch nicht.
- Ob die Skills ein Modell besser machen, ist **nicht gemessen**. Dafür braucht es Modellaufrufe.

## Geänderte Dateien

Nur neue Dateien, keine bestehende geändert:

| Datei | Zweck |
|---|---|
| `research_agent/meta/extraktion_skills/skills/*.md` | die drei Anleitungen für das Modell |
| `…/dokument.py` | liest das XML und vergibt feste Koordinaten (P1, T1, R1, C1) |
| `…/lader.py` | wählt Skills aus und baut den Prompt |
| `…/pruefung.py` | prüft Behauptungen gegen das XML |
| `…/archiv.py` | legt Original, Prompt, Antwort und Prüfung getrennt ab |
| `research_agent/tests/test_extraktion_skills.py` | Tests |
| `analysis/extraktion_skills_20261220/` | Nachweise, Trockenprobe, dieser Bericht |

## Architektur

1. `dokument.py` zerlegt den Artikel. Verschachtelte Köpfe und verbundene Zellen werden aufgelöst.
2. `lader.py` gibt dem Modell nur die passenden Skills und das Dokument mit Koordinaten.
3. Das Modell nennt einen Wert **und** seine Fundstelle.
4. `pruefung.py` liest diese Stelle selbst. Jede Prüfung endet mit „bestätigt“, „widersprüchlich“
   oder „nicht automatisiert prüfbar“, mit Grund und dem vom Code gelesenen Inhalt.
5. `archiv.py` speichert alles in getrennten Dateien mit Prüfsummen und überschreibt nie.

Gesamturteil: Ein Widerspruch schlägt alles. „Bestätigt“ gibt es nur, wenn jede Prüfung bestätigt ist.
Das Feld `freigabe` steht immer auf „offen“.

**Unabhängigkeit:** Die gesuchten Variablen kommen aus dem Auftrag, nicht aus der Antwort. Sonst könnte
das Modell sie passend zur falschen Zelle umbenennen. Passen mehrere Zeilen oder Spalten, wählt der Code
keine aus, sondern meldet Mehrdeutigkeit.

## Was geprüft wird

- **Korrelation:** Zelle vorhanden, Wert und Vorzeichen exakt, Zeilen- und Spaltenname, Variablenpaar,
  Messzeitpunkt, Pearson oder Spearman.
- **Fallzahl:** verteilt, ausgefüllt, ausgewertet und „für dieses Ergebnis“ getrennt. Steht an der Tabelle
  keine Fallzahl, bleibt das offen; die ausgewertete Stichprobe wird nicht stillschweigend eingesetzt.
- **Skalen:** Instrument, Teilskala, Richtung aus dem Wortlaut, Umpolung durch die Autoren, verwendete
  Richtung. Das Vorzeichen der Korrelation spielt nie eine Rolle. Ein Grenzwert allein belegt keine Richtung.
- **Mittelwerte:** unmögliche Mittelwerte und Streuungen, Gesamtmittel außerhalb der Gruppen, verschiedene
  Werte für dieselbe Gruppe in zwei Tabellen. Ein Widerspruch ist das nur bei gleicher gedruckter Fallzahl;
  sonst könnte eine andere Stichprobe dahinterstehen, und es bleibt offen.

## Aktivierung

Standard ist aus. Dann gibt der Lader genau das Objekt zurück, das er bekommen hat. Einschalten geht nur
im Code mit `Einstellung(aktiv=True)`. Es gibt keinen Schalter in der Oberfläche oder in einer Umgebungsvariable.
Kein anderes Programmteil benutzt das Paket; ein Test stellt das sicher.

Eingeschaltet wählt der Lader nach Aufgabentyp und danach, ob Auslösewörter im Artikel vorkommen. Es entsteht
ein eigener Prompt; der alte wird weder ergänzt noch geändert.

## Testergebnisse

- Eigene Tests: 53 bestanden. Abgedeckt sind alle sieben verlangten Fälle: verschachtelte Köpfe, vertauschte
  Zeilen und Spalten, mehrere Stichprobengrößen, widersprüchliche Mittelwerte, umgepolte Skalen, fehlende
  Angaben, unklare Fundstellen.
- Gesamte Testsuite: 2504 bestanden, 2 übersprungen (vorher 2451 und 2; die Differenz sind die 53 neuen Tests).

### Trockenprobe (`probe.py`, `probe_zahlen.json`)

Das ist der **Entwicklungssatz**. Die 40 vorhandenen Angaben aus der Prüfliste (22 vorgemerkt, 18 ungeklärt) wurden in Behauptungen übersetzt.
Es sind KI-Lesungen, keine menschlich bestätigten Werte.

| Teil | bestätigt | widersprüchlich | nicht prüfbar |
|---|---|---|---|
| Korrelation | 16 | 2 | 22 |
| Fallzahl | 5 | 2 | 33 |
| Skalen | 7 | 1 | 32 |
| alles zusammen | 0 | 7 | 33 |

„Alles zusammen“ enthält zusätzlich die Mittelwertprüfung. Bei sieben Arbeiten meldet der Code mindestens einen
Widerspruch. Das sind Codemeldungen, keine Urteile über die Arbeiten. Die Tabellen der ersten beiden Zeilen wurden
zusätzlich von der KI nachgelesen: Die Zahlen stehen so da, ein Mensch hat sie nicht geprüft.

| Arbeit | Meldung |
|---|---|
| PMC12937498 | Gesamtmittel 2,81 liegt außerhalb der Gruppen (2,94 und 2,90) |
| PMC12450477 | Tabellen 1 und 3 nennen verschiedene Mittelwerte bei gleichen Fallzahlen (391, 187, 204) |
| PMC11687160 | Autoren haben die Schlafskala umgedreht; die Probebehauptung meldete keine Umpolung |
| PMC10840536 | „Pearson“ steht nicht wörtlich im Text, dort steht „Person product difference“ |
| PMC7794119 | „Spearman“ steht nicht im Text, die Angabe stützte sich nur auf „rho“ |
| PMC10294134, PMC12513410 | die Fallzahl wurde aus Teilzahlen berechnet und steht so nicht im Zitat |

Falsche Behauptungen, aus denselben 40 erzeugt:

| Fälschung | Anzahl | widersprüchlich | nicht prüfbar | bestätigt |
|---|---|---|---|---|
| Vorzeichen gedreht | 40 | 40 | 0 | 0 |
| Ziffer geändert | 40 | 40 | 0 | 0 |
| Zeile und Spalte vertauscht | 23 | 23 | 0 | 0 |
| Wert der Nachbarzeile, alter Name | 29 | 29 | 0 | 0 |
| andere Korrelationsart (Kendall) | 32 | 32 | 0 | 0 |
| andere Fallzahl | 39 | 39 | 0 | 0 |
| Skalenrichtung gedreht | 36 | 28 | 8 | 0 |
| Umpolung ohne Beleg | 40 | 35 | 5 | 0 |

## Bekannte Grenzen

1. **Kein unabhängiger Test.** Die Regeln entstanden an denselben 40 Arbeiten und wurden nach ersten
   Probeläufen nachgebessert. Die Fälschungen sind einfach; echte Modellfehler können anders aussehen.
2. **Streng statt bequem.** 31 von 40 Angaben scheitern schon daran, dass der Code keine eindeutige Fallzahl
   an der Tabelle bestätigen kann. Ein Teil der offenen Punkte liegt auch an den übersetzten Probebehauptungen
   (zum Beispiel kurze Zitate ohne Instrumentnamen).
3. **„Bestätigt“ heißt: passt zum Dokument.** Druckfehler im Artikel, eine ungeeignete Stichprobe oder doppelt
   veröffentlichte Daten erkennt diese Prüfung nicht.
4. **Nur XML.** Für PDF gibt es keine Zellkoordinaten. Tabellen, die nur als Bild vorliegen, fehlen ganz.
5. **Nur englische Formulierungen.** Ungewohnter Wortlaut endet als „nicht prüfbar“.
6. **Themenwechsel:** Die Wortlisten für die Skalenrichtung stammen aus Sucht und Schlaf. Für andere Themen
   müssen sie wahrscheinlich erweitert werden.
7. **Interventionsstudien:** Die Skills für Fallzahl und Skalen sind wählbar, die Codeprüfung ist aber auf
   Korrelationen zugeschnitten.
8. **Lange Artikel:** Der neue Prompt enthält den ganzen Text. Ob das für das Modell zu lang ist, ist offen.

## Nachweis: bestehende Daten unverändert

- `zustand.py`: 835 Dateien vor dem Bau erfasst, danach „verändert: keine“. Enthalten sind Programmcode
  (auch die geschützten Dateien), Gold-Daten, Schemas, Scorer, Originallauf, Kopie v2, Prüfliste und die
  Unterlagen der menschlichen Prüfung.
- `prompt_vorher.json`: Alle 12 bisherigen Prompt-Varianten haben mit ausgeschaltetem Lader dieselbe
  Prüfsumme wie vorher. Das läuft als Test mit.

## Nachrechnen

```powershell
python -m pytest -q research_agent/tests/test_extraktion_skills.py
python analysis/extraktion_skills_20261220/probe.py -v
python analysis/extraktion_skills_20261220/zustand.py
```
