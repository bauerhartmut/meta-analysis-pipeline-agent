# Volltextverfügbarkeit der 120 Yun-Artikel

Stand: 21.11.2026 · Lauf: `pruefe_volltext_verfuegbarkeit_20261121.py --ja` (120 Anfragen, ~45 s) · Rohdaten: `volltext_verfuegbarkeit_20261121.json` · Endpunkt: NCBI E-utilities `efetch.fcgi?db=pmc`

## Ergebnis

| Befund | Artikel |
|---|---:|
| **Volltext** (Antwort enthält `<body>`) | **119** |
| nur Abstract | 1 |
| nicht abrufbar | 0 |

114 der 119 Volltexte enthalten `<table-wrap>`-Elemente, also die Tabellen, in denen die gesuchten Werte typischerweise stehen. Gesamtumfang aller Antworten: 10,6 MB XML, Median 83.736 Bytes je Artikel.

Der eine Ausreißer ist `PMC5079604` (Diabetes Care): Die Antwort enthält nur das Abstract (10.905 Bytes), Lizenz `sonstige` mit Verweis auf `diabetesjournals.org/content/license`.

## Lizenzlage

| Gruppe | Lizenzen | Artikel | Wiederverwendung |
|---|---|---:|---|
| Frei, auch kommerziell | CC BY 4.0 (45), CC BY 2.0 (17), CC BY 3.0 (8), CC BY 2.5 (2), CC BY-ND 4.0 (1) | **73** | Text Mining und Weitergabe erlaubt; ND verbietet veränderte Fassungen |
| Nur nicht-kommerziell | CC BY-NC 3.0 (10), CC BY-NC-SA 3.0 (10), CC BY-NC 4.0 (8), CC BY-NC-ND 4.0 (7), CC BY-NC-ND 3.0 (6), CC BY-NC 2.0 (1), CC BY-NC-SA 2.5 (1) | **43** | Analyse im Projekt ja; Weitergabe der Texte im Repo nein |
| Unklar | `sonstige` (2), `nicht_angegeben` (2) | **4** | Einzelfallprüfung nötig |

Alle 119 Volltexte liegen in einer der drei Gruppen. Keine Lizenz erlaubt mehr als CC BY; NC-Anteil ist mit 43 von 120 (36 %) relevant für die Frage, ob Texte im Repo abgelegt werden dürfen.

Die vier Sonderfälle:

| PMC | Befund | Lizenz | Anmerkung |
|---|---|---|---|
| `PMC5079604` | nur Abstract | sonstige | Diabetes Care, Verlagslizenz |
| `PMC2836833` | Volltext | sonstige | Nature, Verlagslizenz |
| `PMC115849` | Volltext | nicht angegeben | kein `<license>`-Element im XML |
| `PMC57750` | Volltext | nicht angegeben | kein `<license>`-Element im XML |

## Was das für die 164 nicht gefundenen Goldwerte bedeutet

Die 164 FN der Klasse „Information im Dokument nicht vorhanden" verteilen sich auf **33 Artikel**. Davon liegen **162 in Artikeln, die jetzt als Volltext abrufbar sind**, und nur 2 in dem einen Abstract-only-Artikel.

Damit ist die Recall-Obergrenze von 0,9409 **nicht** durch die Beschaffbarkeit gedeckt: Der Text ist für 162 der 164 Werte erreichbar. Ob die Werte dort tatsächlich gedruckt stehen, ist eine andere Frage — die Stichprobe bleibt nötig, aber sie hat jetzt eine Grundlage.

## Grenzen

- Geprüft ist die Abrufbarkeit über `efetch`, nicht die Lesbarkeit jeder Tabelle. 114 Artikel liefern `<table-wrap>`; ob die konkrete Zelltabelle darin steht, sagt der Test nicht.
- `efetch` liefert JATS-XML. Artikel, die nur als PDF vorliegen, sind hier nicht erfasst — bei 119/120 Volltext ist das kein praktisches Problem.
- Die Lizenzangabe stammt aus dem `<license>`-Element des XML. Fehlt es (2 Fälle), heißt das nicht „gemeinfrei", sondern „nicht deklariert".
- Es wurden **keine Artikeltexte gespeichert**. Der Lauf hat nur Status, Größe, Tabellenanzahl und Lizenzangabe festgehalten.

## Empfehlung

Vor einem Massendownload die Stichprobe der 164 Goldwerte gegen die 33 betroffenen Volltexte fahren (offline nach einem gezielten Abruf dieser 33 Artikel, kein Modellaufruf). Fällt die Decke, ist der Volltextkorpus der einzige Weg zu F1 > 0,94 und die Priorität vor jeder weiteren Promptarbeit.
