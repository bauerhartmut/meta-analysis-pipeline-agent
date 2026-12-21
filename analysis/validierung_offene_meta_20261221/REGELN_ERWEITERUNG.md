# Validierungssatz „Korrelationen aus offenen Metaanalysen“: Regeln der Erweiterung

Festgelegt am 2026-12-21, bevor in einer der neuen Arbeiten eine Zelle gesucht wurde. Der Satz besteht aus den 14 schon ausgewählten Studien zu
Einsamkeit (6 K, 8 O; unverändert übernommen) und den neuen Studien aus den Datensätzen unten.

**Es gelten die Regeln aus [AUSWAHLREGELN.md](../validierung_einsamkeit_20261221/AUSWAHLREGELN.md) mit denselben Schranken** (mindestens 8 K und 5 O im
Gesamtsatz, Gegenprobe höchstens 2 %). Die Prüfung läuft mit dem unveränderten `auswahl.py`. Der dort bemerkte Lesefehler bleibt unbehoben.

**Schon bekannt war:** Aufbau der Dateien, Namen der Spalten, Zahlenformate mit verdeckten Ziffern und wie viele Titel in PMC gefunden werden. Die Titelsuche
lief vor diesem Commit. Werte und Tabellen der neuen Arbeiten wurden nicht angesehen.

## Datensätze: feste Liste, genau ein Lauf über alle

Aufgenommen ist, was offen herunterladbar ist, einzelne Korrelationen je Arbeit enthält und sich sicher zuordnen lässt: die vier Datensätze der
Bestandsaufnahme und dazu Dateien mit einer Titelspalte, gefunden in Metaanalysen aus Europe PMC (Suche in `suche.json`). Es wird nichts nachgeschoben.
Reicht dieser Lauf nicht, wird wieder gestoppt.

| Datensatz | Metaanalyse | Variable A | Variable B | Filter |
|---|---|---|---|---|
| flow | PMC12988346 | flow | Persönlichkeitsmerkmal der Datei | nur Gesamtwert Flow |
| metakognition | PMC12266414 | positive bzw. negative metacognitive beliefs | health anxiety | nur, wenn die Datei einen einzigen Wert nennt |
| rueckenmark | PMC13316355 | pain | depression | |
| arbeit | PMC10824263 | loneliness | Korrelat der Datei | |
| lesen | PMC9971160 | mind wandering | reading comprehension | |
| fuehrung | PMC11488715 | leadership | adaptive performance | nur Pearson-Zeilen |
| kreativ | PMC8162535 | intelligence | creative achievement | nur Gesamtwert der Intelligenz |
| aufschieben | PMC12999920 | bedtime procrastination | depression, anxiety, stress | nur Felder mit genau einer Zahl |

Die Suchwörter für Beschriftungen und Teilmaße stehen wörtlich in `auswahl_erweitert.py` (`SAETZE`) und werden mit dieser Datei zusammen festgelegt.

## Was sich gegenüber der Einsamkeit unterscheidet

- **Zuordnung:** gleicher normalisierter Titel, wo die Datei Titel enthält. Sonst Erstautor und Jahr über die Literaturliste der Metaanalyse.
- **Kennung:** Datensatz plus Position der Zeile in der Datei, weil eigene Kennungen fehlen. Die Datei ist über ihre Prüfsumme festgelegt.
- **Abgleich mit einer zweiten Datei:** entfällt, es gibt jeweils nur eine.
- **Excel-Zahlen:** Excel speichert 0.36 teils als 0.35999999999999999. Verwendet wird der angezeigte Wert (15 Stellen).
- **Teilmaße:** eigene Wortliste je Thema. Die Liste der Einsamkeit würde etwa „emotional“ überall ausschließen.
- **Mehrere Fragen je Arbeit:** Kommt eine Arbeit mehrfach vor, zählt K vor O, dann die kleinste SHA-256 der Kennung.

Ohne erklärte Lizenz bleiben alle Datendateien und Volltexte lokal; im Repo stehen Prüfsummen und Fundstellen, keine Werte.

## Änderungen nach dem Festlegen

Keine.
