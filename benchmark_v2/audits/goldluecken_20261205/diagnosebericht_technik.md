# Technischer Diagnosebericht (Bestandsaufnahme, read-only)

Stand: 2026-12-05, Repository `D:/daswu/AIResearch`. Keine Modellaufrufe, keine
Aenderungen an Prompt, Gold, Scorer oder Benchmark. Alle Angaben mit Belegstelle;
was nicht belegbar ist, steht unter „Nicht belegbar“.

---

## A. Architektur

Zwei getrennte Schichten, die man nicht verwechseln darf:

**A1. Produkt-Agent `research_agent/`** (Kernbausteine, gitignored, lokal gepflegt)

| Baustein | Zeilen | Aufgabe | Art |
| --- | ---: | --- | --- |
| `orchestrator.py` | 4940 | Work-Item-Pipeline, Effekt-Extraktion, Resume | LLM + Steuerung |
| `research/jats_tables.py` | — | JATS/PMC-Tabellen **strukturiert** lesen (Label, Caption, Header, Zellen) | deterministisch (Docstring: „rein deterministisch“) |
| `research/table_extractor.py` | 657 | Tabellenbloecke und Effektzellen im gespeicherten Text finden, Spans als Literal | deterministisch |
| `research/extractor.py` | 944 | Effekt-Extraktion aus Text | LLM |
| `research/fulltext.py`, `coverage/manager.py` | — | Volltext holen, XML zu Fliesstext | deterministisch |
| `meta/` (`arm_change`, `arm_level`, `baseline_columns`, `design_gates`, `extraction`, `pooling`, `risk_of_bias`) | — | Statistik- und Design-Pruefungen | ueberwiegend deterministisch |
| `harness_v4/` (`candidates`, `document`, `evidence`, `resolution`) | — | Kandidaten erzeugen, aufloesen, Evidenz halten | Mischform |
| `agents/` (`debate`, `devils_advocate`, `evidence_scorer`) | — | Gegenpruefung, Evidenzbewertung | LLM |
| `llm/engine.py`, `token_zaehler.py` | — | Modellaufrufe, Tokenzaehlung | Infrastruktur |

**A2. Benchmark-Runner `public_benchmark/extended_benchmark/run_extended_extraction.py`**
(1303 Zeilen) — der Pfad, der den kanonischen Snapshot erzeugt hat:

```
records.jsonl (209 Zeilen)
  -> Textrender je Studie (runs/<id>/texts/PMC*.txt)
     Tabellen liegen als flaches Pipe-Text vor: "[Table 2] ... / Label | 2 (0.3%) | 6 (0.8%)"
  -> Prompt bauen (Zeichenlimit, Standard 45000; Lauf: 60000)
  -> HTTP an TUDaGPT (temperature 0.0, max_tokens 24000)
  -> JSON parsen -> Zellen (field, arm, value, timepoint)
  -> predictions.jsonl
```

**Entscheidend:** im Benchmark-Pfad gibt es **keine** Tabellenstruktur. Der
strukturierte JATS-Parser existiert im Produkt-Agenten, wird hier aber nicht
benutzt. Genau das ist die Ursache der 57 Verortungsfehler.

**Aenderungen seit `2ab930e`:** keine. `git log 2ab930e..HEAD -- public_benchmark/ research_agent/`
ist leer. Seit dem Lauf-Commit `d492833` gibt es genau einen Runner-Commit:
`4e0a6d3` (Metadaten je Antwort fuer die Fehlertrennung, also `http_status` und
`fehlerklasse` in `predictions.jsonl`). Der Lauf selbst ist unveraendert.

---

## B. Technische Ausfaelle

| Problem | Anzahl | Ursache, belegt |
| --- | ---: | --- |
| nicht gestartet | 56 | Stundenkontingent erschoepft: `status.md` nennt `user hourly request limit reached (3000 of 3000)`; `lauf.log`: „209 Records, 90 offene Auftraege“, danach nur 429/503 |
| Gateway | 34 | 30 x HTTP 0 (Client-Timeout), 3 x 429, 1 x 503 — gezaehlt in `record_buchhaltung.json` |
| JSON nicht parsebar | 15 | 14 x `kein_json` bei HTTP 200 mit `finish_reason = length` und **leerem** `content`; 1 x `json_fehler` mit 1353 Zeichen, mitten im String abgebrochen |
| Abstention | 9 | `fehlerklasse = keine_verwertbaren_zellen`, HTTP 200 |

- **Wiederholungen:** implementiert, `call()` mit `attempts=4`, Backoff
  `20*attempt + random(0,5)` s, wiederholt bei 429/500/502/503/504
  (`run_extended_extraction.py:511-556`). Es gibt zusaetzlich `retry_manager`
  mit `RetryPolicy` und einen `--cache-buster`.
- **Timeouts:** `_call_once(..., timeout=300.0)` (Zeile 585), also 300 s pro
  Versuch; HTTP 0 heisst: kein Antwortkoerper innerhalb dieser Zeit.
- **Parallelitaet:** Threads, `--workers` Standard 3 (Zeile 760), Lauf zuerst 3,
  spaeter 2 Threads. Bei geteiltem Kontingent erzeugt hoehere Parallelitaet
  mehr 429, nicht mehr Durchsatz.
- **Kontingent:** 3000 Anfragen/Stunde, Fenster springt zur vollen Stunde,
  Schluessel geteilt (`status.md`). Eigene Last am 2026-12-05: 192 erfolgreiche
  Aufrufe (19h 124, 20h 65, 21h 3) plus 140 protokollierte Ablehnungen.

---

## C. Extraktionsqualitaet

**Aktiver Prompt: `v6_target_fallback`** (`run_extended_extraction.py:66-73`).

Systemanweisung im Wortlaut (Zeile 117-121):

> „You extract numerical results from randomised controlled trial publications.
> You answer with a single JSON object and nothing else. You never invent values:
> if a value is not reported, you omit the cell.“

Schema je Zelle: `{"field", "arm", "value", "timepoint"}`. Zusaetzlich
`chosen_timepoint` und `discarded_timepoints`. Der Zielzeitpunkt ist bindend,
mit Rueckfall auf den naechsten berichteten Zeitpunkt.

**Vorhanden, aber nicht aktiv:**

| Version | Inhalt | Status |
| --- | --- | --- |
| `v7_zellzeitpunkt` | ein Zeitpunkt je Antwort, Header mit Einheit, JSON zuerst | implementiert, nicht im Lauf |
| `v8_quellenzeile` | v7 **plus erzwungene Quellenangabe** `source.row_label` vor den Zellen | implementiert, nicht im Lauf |
| `_prompt_repair` | Reparaturpfad fuer kaputtes JSON | implementiert, im Lauf nur als Fehlerklasse sichtbar |

`v8` ist damit bereits der erste Schritt zum Evidence Alignment — er verlangt
das Zeilenlabel, das im Dossier der 9 Faelle fehlt. Er wurde nie gemessen.

**Tabellen:** flacher Text, `|`-getrennt, mit `[Table N]`-Markern. Keine
Header-/Spaltenstruktur, keine Zellkoordinaten.

**Zweite Verifikationsstufe:** im Benchmark-Pfad **keine**. Der Produkt-Agent hat
`agents/evidence_scorer` und `harness_v4/resolution`, der Runner nicht.

**Mehrere Kandidaten:** nicht implementiert. Ein Aufruf, eine Zellliste.

**Feldbehandlung:** alle acht Felder in einem Aufruf, gleiches Schema. Die
einzige feldspezifische Regel betrifft `group_size` (`--group-size-zeile`, im
Lauf „aus“). `mean` und `standard_deviation` haben keine eigene Logik — sie
werden wie Ereignisse behandelt, obwohl sie aus einer anderen Spalte stammen.

Bekannte Fehlerlage (aus `fehlerdiagnose.md`, Commit `4e7b660`): 85 FP, davon
57 mit Zahl im Text, 17 Vorzeichen, 11 falsche Zeile, 0 nicht im Text; 469 FN,
davon 446 ohne verwertbare Antwort.

### Ein Fall ist offline reparierbar (gemessen, nicht angewendet)

Der einzige `json_fehler`-Record (`bmv2:819faceceddbbd4a`) enthaelt 1353 Zeichen
Antwort, abgebrochen mitten im String. Vor dem Abbruch stehen **6 vollstaendige
Zellen**, und alle 6 stimmen exakt mit dem Gold ueberein:

| Feld | vorhergesagt | Gold |
| --- | ---: | ---: |
| `intervention_group_size` | 258 | 258 |
| `intervention_mean` | 11.00 | 11 |
| `intervention_standard_deviation` | 34.134 | 34.134 |
| `comparator_group_size` | 253 | 253 |
| `comparator_mean` | -2.74 | -2.74 |
| `comparator_standard_deviation` | 21.818 | 21.818 |

Diese 6 Zellen zaehlen heute als FN, weil die ganze Antwort verworfen wird. Ein
toleranter Parser, der vollstaendige Zellobjekte vor der Abbruchstelle liest,
gewann sie ohne Modellaufruf: TP 341 → 347, FN 469 → 463, Precision 0,8005 →
0,8032. Die uebrigen 14 Fehlzeilen haben leeren `content` — dort ist nichts zu
reparieren, das ist harte Truncation.

Nicht angewendet: das waere eine Scorer-Aenderung und braucht eine eigene
Entscheidung plus neuen Snapshot.

---

## D. Ressourcen

Modelle im Runner (`MODELS`, Zeile 46-49):

| Kuerzel | Modell-ID | max_tokens |
| --- | --- | ---: |
| `qwen30` | `gwdg/qwen3-30b-a3b-instruct-2507` | 8000 |
| `glm` | `gwdg/glm-5.3` | 24000 |
| `qwen` | `gwdg/qwen3.5-397b-a17b` | 16000 |
| `deepseek` | `gwdg/deepseek-v4.1-flash-1017` | 8000 |

Tokenverbrauch je Aufruf (aus `data/tudagpt_tokens.jsonl`): 7488 Prompt-Tokens,
10843–18627 Completion-Tokens. Die Completion-Zahlen liegen nah am Limit 24000 —
das erklaert die 15 `kein_json`-Faelle.

**Nicht belegbar:** Kontextfenster der Modelle (nirgends im Repo dokumentiert),
Preis pro Aufruf (das Token-Log fuehrt Tokens, keine Kosten), lokaler
Modellbetrieb (RTX 3060 12 GB ist im Repo nirgends verdrahtet).

---

## E. Entwicklungsbedingungen (Ist-Zustand, nicht Wunsch)

- Prompt aendern: derzeit **gesperrt** (Freeze seit `bc4e305`, Vorgabe des Nutzers).
- Neue Verarbeitungsschritte: als Offline-Prototyp erlaubt, produktiv nur mit
  Freigabe; Diagnose und Aktivierung strikt getrennt (AGENTS.md).
- Neue Modelle: nur mit ausdruecklicher Freigabe; max. 2–3 Netzlaeufe je
  Untersuchungsfrage, kein Lauf ohne Freigabe (AGENTS.md).
- Test-Split: unangetastet, zwei Zeilen nur als `audit_exposed`.
- Benchmarkintegritaet: Gold aendert sich nur ueber eine neue Version mit eigenem
  Hash, nie im kanonischen Snapshot.

---

## Was als Naechstes am meisten Hebel hat (belegt, nicht geschaetzt)

1. **`v8_quellenzeile` messen.** Er verlangt `row_label` je Zelle; das ist die
   Information, die bei 57 Verortungsfehlern fehlt. Existiert, ist nie gelaufen.
2. **Output-Budget.** 15 `kein_json` bei 18.6k Completion gegen 24k Limit: mehr
   `max_tokens` oder ein Prompt, der kuerzer antwortet (v7 „JSON zuerst“), ist
   ein reines Konfigurationsthema.
3. **56 nicht gestartete Records.** Nicht Modell, sondern Kontingent: 3000/h
   geteilt. Ein Wiederaufnahme-Lauf ueber die 90 offenen Auftraege braucht
   entweder ein eigenes Kontingent oder ein Zeitfenster ausserhalb der Last.

Alle drei sind ohne Goldaenderung und ohne Eingriff in den Test-Split pruefbar;
1 und 2 brauchen je einen freigegebenen Lauf gegen den kanonischen Snapshot.

---

## Nicht belegbar (bewusst offen gelassen)

- Kontextfenster, Tokenpreise, Kontingent-Obergrenze des Schluessels.
- Ob die 15 `kein_json` durch Reasoning-Tokens oder durch Schema-Abbruch
  entstehen — dafuer muesste man die Rohantworten ansehen; sie sind als
  Fehlzeilen ohne `content` gespeichert.
- Ob `v8` die Verortung verbessert: unbekannt, nie gemessen.
