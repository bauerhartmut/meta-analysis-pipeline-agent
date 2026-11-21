# Volltextlauf v2: Fehler des Vorlaufs und Aufbau des neuen Laufs

Stand 21.11.2026. Der erste Volltextlauf (`glm_volltext699_20261121`) wurde bei
335 von 699 Records abgebrochen. Der neue Lauf (`glm_volltext699_v2_20261121`)
läuft seit demselben Tag. Parameter: `volltext_lauf_v2_20261121.json`.

## 1. Fehler des abgebrochenen Laufs

Der Vorlauf war kein Test von Volltext, sondern ein Test eines Volltexts ohne
Tabellen. Sechs Punkte, jeder gemessen:

**1.1 Konverter verlor alle Tabellen (Hauptfehler).**
Im JATS-XML der Yun-Artikel hängen Tabellen nicht im `<body>`, sondern in
`<floats-group>` (Artikel-Ebene) oder `<back>/<sec>`. Der Konverter lief nur
durch den `<body>` und gab bei **68 von 114** Dokumenten mit Tabellen **keine
einzige Tabellenzeile** aus. Betroffen war genau der Teil, in dem Mittelwerte,
Standardabweichungen und Ereigniszahlen stehen.

Messung an den 108 Goldzellen, die die Baseline richtig hatte und der Vorlauf
nicht (`tabellen_verlust_20261121.json`):

| Quelle | Goldwert gefunden |
|---|---:|
| v1-Markdown (Vorlauf) | 27 / 108 |
| v2-Markdown (korrigiert) | 98 / 108 |
| rohes XML | 98 / 108 |
| Baseline-Dokument | 97 / 108 |

**71 der 108 Verluste** stehen in XML, Baseline-Dokument und v2, aber nicht in
v1 — reiner Korpusverlust. Nur **26** standen im Prompt und wurden nicht
ausgegeben (Modellverhalten), **10** stehen in keiner Quelle.

**1.2 Falsche Schlussfolgerung aus dem defekten Korpus.**
Die Aussage „130 der 164 nicht gedruckten Goldwerte stehen auch im Volltext
nicht" wurde gegen diesen Korpus gemessen und ist damit hinfällig. Gegen XML
und v2 liegt die Abdeckung der verlorenen Zellen bei 98 von 108.

**1.3 Prompt-Grenze zu klein.**
Der Harness schnitt den Text fest bei 45.000 Zeichen ab; es gab kein Flag.
Zehn Dokumente sind länger (maximal 68.372 Zeichen), und 10 der 98 in v2
gefundenen Goldwerte lagen hinter dieser Grenze.

**1.4 Tokenbudget zu klein.**
Bei 24.000 Tokens endeten 17 Records mit `length_ohne_ergebnis`. Auf den 14
davon mit Baseline-Antwort kostete das 35 TP. Der Vorlauf brauchte für
Volltext mehr Reasoning als die Abstract-Baseline bei 8.000 Tokens.

**1.5 Zeitpunktfeld fiel aus.**
Anteil der Vorhersagezellen mit gefülltem `timepoint`: 70,5 % in der Baseline,
0 % im Vorlauf. Nicht bewertungsrelevant (der Schlüssel ist Feld und Arm). Der
Basis-Prompt fordert dieses Feld auch gar nicht an — er verlangt inhaltlich den
Post-Test-Zeitpunkt, enthält aber kein `timepoint`-Feld im Schema; die Baseline
hat es freiwillig gefüllt. Eine spätere Zeitpunktbindung braucht deshalb eine
der Varianten mit Zeitpunktabfrage, nicht diesen Prompt.

**1.6 Falscher Startkontext (beim ersten Start von v2).**
`research_agent/config.py` lädt `.env` relativ zum Arbeitsverzeichnis. Ein
Start aus `public_benchmark/extended_benchmark` bricht mit „kein API-Schluessel
in der Konfiguration" ab; der Start muss aus der Repo-Wurzel erfolgen. Der
Fehlstart hat keine Zeile geschrieben.

## 2. Was der Vorlauf trotzdem geliefert hat

Auf den 192 Records, die beide Läufe beantworten, ergab sich end_to_end
F1 0,6786 gegen 0,7021 der Baseline auf derselben Teilmenge. Diese Zahl ist
eine **Untergrenze**, kein Urteil über Volltext: sie ist mit dem tabellenlosen
Korpus erzielt.

Der einzige positive Befund bleibt: auf 31 Records, bei denen die Baseline gar
nichts lieferte, holte der Vorlauf 61 TP. Auch dieser Wert ist mit dem
defekten Korpus erzielt und damit zu niedrig.

Abgebrochener Stand: 335 Records, davon 310 ok, 24 `length_ohne_ergebnis`,
1 `json_kaputt`, 944 Zellen. Die Predictions bleiben als `glm_volltext699_20261121`
erhalten.

## 3. Der neue Lauf

| Punkt | Vorlauf | v2 |
|---|---|---|
| Lauf-ID | `glm_volltext699_20261121` | `glm_volltext699_v2_20261121` |
| Korpus | `markdown/` (nur `body`) | `markdown_v2/` (mit `floats-group` und `back`) |
| Records | `yun699_volltext.jsonl` | `yun699_volltext_v2.jsonl` |
| Prompt-Grenze | 45.000 Zeichen (fest) | 70.000 Zeichen (`--prompt-limit`) |
| Tokenbudget | 24.000 | 32.000 |
| Prompt | `v2_timepoint_cb` | `v2_timepoint_cb` (unverändert) |
| Modell | GLM-5.3 | GLM-5.3 (unverändert) |
| Workers | 3 | 3 |
| Records | 699 | 699 |

Korpus v2: 120 Dokumente, 3.450.675 Zeichen, Median 28.761 (v1: 27.634),
Maximum 68.372. Bei 70.000 Zeichen Grenze bleibt kein Dokument gekappt.

Neu im Harness: `--prompt-limit` (Standard weiterhin 45.000, damit alte Läufe
reproduzierbar bleiben). Der Wert wird nur an `build_prompt` durchgereicht;
Prompt-Text, Schema und Bewertung sind unverändert.

Gold, Bewertungslogik und Matchingregeln sind unangetastet. Es gibt keine
stille Änderung an TP/FP/FN.

## 4. Beleg, dass die Korrektur greift

`yun2024:21` (PMC2972614) war der Musterfall: Gold 3,76 / 1,45 / 4,63 / 2,10 aus
einer `floats-group`-Tabelle, im Vorlauf fehlten alle vier.

- Vorlauf: nur `intervention_group_size` 30 und `comparator_group_size` 22.
- v2: `intervention_group_size` 30, `intervention_mean` 3,76,
  `intervention_standard_deviation` 1,45, `comparator_group_size` 22,
  `comparator_mean` 4,63, `comparator_standard_deviation` 2,10.

`yun2024:24` ebenso: 168 / 22,65 / 174,31 / 14,98 statt nur der Gruppengrößen.

## 5. Was der Lauf beantworten soll

1. F1 auf allen 699 Records mit `bewerte` (end_to_end und conditional), gegen
   0,7389 der Baseline über 699.
2. Vergleich auf den 20 Referenz- und 103 P5-Records, damit die Zahlen mit den
   bisherigen Dokumenten vergleichbar bleiben.
3. Zerlegung wie in `zwischenstand_20261121.py`: Records mit Antwort in beiden
   Läufen, neue Ausfälle, Baseline-Ausfälle.
4. Zellprofil: Zellen je Record, Zeitpunktanteil, Tokens je Record.

## 6. Grenzen und Risiken

- **Drei Änderungen gleichzeitig** (Korpus, Prompt-Grenze, Budget). Ein
  Gesamtunterschied ist keiner Einzelursache zuzuordnen. Die Zerlegung über die
  verlorenen Zellen ersetzt die fehlende Isolation.
- **Kosten:** 70.000 Zeichen Prompt sind deutlich mehr Eingabe-Tokens als
  45.000. Der Lauf ist teurer als der Vorlauf, auch wenn das Guthaben nach
  Auskunft des Nutzers nichts kostet.
- **Tabellen als Pipe-Zeilen** ohne Spaltenkopf-Metadaten: die Bindung von
  Zeile zu Arm bleibt Aufgabe des Modells. Falsch gebundene Werte können
  zunehmen, auch wenn die Abdeckung steigt.
- **10 Dokumente** waren schon vorher über der alten Grenze; sie sind jetzt
  vollständig im Prompt, aber ein sehr langer Prompt kann die Extraktion auch
  verschlechtern. Das ist eine offene Hypothese, keine Annahme.
- Der Lauf ist noch nicht fertig; alle Zahlen aus v2 sind vorläufig.

## 7. Stand bei Erstellung dieses Dokuments

28 von 699 Records, alle `ok`, rund 6,5 Records pro Minute. Geschätzte Laufzeit
etwa 100 Minuten. Log: `runs/glm_volltext699_v2_20261121.log`, Ausgabe:
`runs/glm_volltext699_v2_20261121/predictions.jsonl`.

## 8. Nächster Schritt

Lauf durchlaufen lassen, danach einmal `bewerte` über alle 699 (end_to_end und
conditional) und den Vergleich auf den 20 Referenz- und 103 P5-Records. Erst
diese Zahl entscheidet, ob Volltext die Baseline schlägt. Falls der Gewinn
ausbleibt, liegen die Kandidaten schon fest: Bindung von Tabellenzeile zu Arm
und Zeitpunkt, nicht weiterer Text.
