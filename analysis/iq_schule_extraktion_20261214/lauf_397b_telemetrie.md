# Telemetrie Lauf 20261215_103159 (397B, hybrid) – 15.12.2026

Grundlage: das Lauf-Log (Scratchpad) und eine Kopie von `lauf.db`. Gelesen
wurde nur; das Ergebnis ist noch nicht gepoolt und noch nicht reviewt.

## Ablauf

- **Modell:** `gwdg/qwen3.5-397b-a17b`, nur für diesen Prozess gesetzt. Die
  Studio-Einstellungen blieben unverändert.
- **Zeit:** Start 10:31:59, Review ab 11:12:01. Die Extraktionszeilen im Log
  erscheinen von 11:06 bis 11:12.
- **Suche:** wie beim 27B-Lauf 541 Treffer. Ausgewählt wurden 20 Studien,
  davon nur **5 dieselben** wie im 27B-Lauf. Die Ursache der anderen Auswahl
  ist noch offen.
- **API-Fehler:**
  - 14 Aufrufe sind endgültig gescheitert: 7× HTTP 429 (Grenze von
    10 Anfragen pro Minute für gwdg) und 7× HTTP 502.
  - `chat_json` gibt dabei `None` zurück. Der Extraktor verbucht das als
    `json_parse_failed`, und der Lauf wiederholt. Betroffen sind PMC9794199
    und PMC13570906 mit je 4 Aufrufen.

## Extraktion

| Ergebnis | Studien |
|---|---|
| mit Zeilen | 4 (PMC5175510 36, PMC9465416 12, PMC9036222 11, PMC12825954 11) |
| 0 Zeilen | 16 |

- **Alle 16 leeren Studien enthalten laut `gedruckte_korrelationen`
  Korrelationen**, zwischen 1 und 34 pro Studie.
- 14 dieser 16 Studien wurden **ohne Fehler** gelesen. Das Modell hat dort
  eine leere Liste geliefert, die Nullen sind also echte Modellausgaben.
- Zum Vergleich auf denselben Studien: PMC12293728 lieferte mit 27B 18 Zeilen
  (0 r), mit 397B 0 Zeilen.
- Die Review enthält **1 Zeile**: PMC9465416, r = 0,18, n = 212 (abstract).
  Für die Prüfung an neuen Daten reicht das nicht.

## Offene Fragen (offline klärbar)

1. Warum liefert 397B leere Listen? Die Rohantworten speichert der Lauf
   nicht.
2. Warum ist PMC9036222 nicht in der Review? Und mit welchem n hat 397B
   die Zeile gelesen?
3. Warum weicht die Auswahl der 20 Studien vom 27B-Lauf ab?
