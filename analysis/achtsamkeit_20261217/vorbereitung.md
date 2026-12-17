# Unabhängiger Test: Achtsamkeit und Stress (Vorbereitung, 17.12.2026)

Zweck: die aktiven Regeln (A, K2, V2, I) und den neuen Berichtspfad an einer
ungesehenen Frage mit erwartet **negativer** Korrelation prüfen. Es läuft
noch **kein Netzlauf**. Ein Lauf startet erst nach ausdrücklicher Freigabe.

## Projekt

- Slug: `achtsamkeit-und-stress` (Projektdaten untracked unter `data/projekte/`)
- Frage: „Wie stark hängt dispositionelle Achtsamkeit mit wahrgenommenem
  Stress bei Studierenden zusammen?“
- PICO:
  - Population: Studierende (university students, undergraduates)
  - Exposition: dispositionelle Achtsamkeit (MAAS, FFMQ, mindfulness)
  - Outcome: wahrgenommener Stress (PSS, perceived stress)
- Design: `beobachtung`, kein RCT-Filter; Modus `hybrid`; `max_studien` 50;
  Populationsblock in der Query an
- Begriffe:
  - Exposition: mindfulness, dispositional mindfulness, trait mindfulness,
    MAAS, FFMQ
  - Outcome: perceived stress, stress level, psychological stress, PSS
  - Population: students, undergraduates

Queries:

```
eng:  TITLE_ABS:"mindfulness" AND (TITLE_ABS:"perceived stress" OR (TITLE_ABS:perceived AND TITLE_ABS:stress)) AND (TITLE_ABS:"students" OR TITLE_ABS:"undergraduates") AND OPEN_ACCESS:Y AND HAS_FT:Y
weit: (TITLE_ABS:"mindfulness" OR TITLE_ABS:"dispositional mindfulness" OR TITLE_ABS:"trait mindfulness" OR TITLE_ABS:"MAAS" OR TITLE_ABS:"FFMQ") AND (TITLE_ABS:"perceived stress" OR (TITLE_ABS:perceived AND TITLE_ABS:stress) OR TITLE_ABS:"stress level" OR TITLE_ABS:"psychological stress" OR TITLE_ABS:"PSS") AND (TITLE_ABS:"students" OR TITLE_ABS:"undergraduates") AND OPEN_ACCESS:Y AND HAS_FT:Y
```

## Trefferzahlen (nur Zählabfragen an Europe PMC, 17.12.2026)

| Abfrage | Treffer |
|---|---|
| eng | 197 |
| weit (Synonymabfrage) | 215 |
| eng mit Interventionswort (intervention, program, randomized, training) | 143 |

**Einordnung:**
- Die enge Abfrage liegt weit über `MINDEST_TREFFER` = 3, der Lauf bleibt
  also bei „eng“. Die Synonymabfrage läuft wie in Lauf 3 als zweite Abfrage
  mit.
- Mit der Exportgrenze von 100 je Abfrage werden höchstens etwa 100 + 100
  Datensätze exportiert.
- Etwa 73 % der engen Treffer nennen ein Interventionswort. Der Korpus wird
  also von Achtsamkeitstrainings dominiert. Das ist gewollt für den Test von
  Regel I (Δ-Werte, Prä-Post-Korrelationen). Es birgt aber das Risiko, dass
  wenige Querschnittsstudien mit r(MAAS/FFMQ, PSS) übrig bleiben. Die
  Relevanzregel im Gatekeeper sortiert Studien mit Korrelationszeilen nach
  vorn (K-Punkte).

## Codestand und Schalter

- HEAD `45a3b8a` (sprint48)
- an: `VARIABLENPAAR_AKTIV` (A), `KONSTRUKT_PHRASEN_AKTIV` (K2),
  `LESEFENSTER_V2_AKTIV` (V2), `INSTRUMENTWAHL_AKTIV` (I)
- aus: `FACHNOTEN_AKTIV` (B), `TEILGRUPPEN_N_AKTIV` (C), `PAARWAHL_D1_AKTIV`,
  `TABELLEN_N_AKTIV`
- Bericht: Korrelationstexte, PRISMA mit Rechenprobe, PI auf der r-Skala,
  beide I²-Definitionen, Gate an den Designpfad gekoppelt

## Offen vor einem Lauf

Prüfkriterien des Tests vorregistrieren, bevor ein Wert gelesen wird:
- Vorzeichen negativ
- Fisher-z-Rücktransformation
- I1 verwirft Δ-Zeilen
- I2: MAAS/FFMQ × PSS vor anderen Skalen
- Rechenprobe geht auf
- Gate ohne Blocker aus verworfenen Zeilen

## Start

Lauf `20261217_104623` wurde am 17.12.2026 um 10:46 gestartet, nach der
Vorregistrierung (`9e2cf9b`), mit Modell `gwdg/qwen3.5-397b-a17b` im Modus
hybrid. `research_agent/` war ohne lokale Änderungen.
