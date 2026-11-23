# Phase 2 — Multi-Channel-Retrieval (v4)

Stand: 23.11.2026 · Auftrag §4.2 und §11 Phase 2 · Abnahme: kanalweise
Retrievalmetriken, Recall-Audit, reproduzierbare Artefakte.

Gemessen auf dem **Dev-Split** (379 Records, 67 Dokumente, 1 471 numerische
Goldzellen). Kein Modellaufruf, kein Netzzugriff; Holdout und Validation
wurden nicht berührt. Laufzeit: **12,8 s** für alle 379 Records.

## 1. Was gebaut wurde

| Baustein | Datei | Aufgabe |
|---|---|---|
| Query Expansion | `retrieval/expansion.py` | Schreibweisen, Abkürzungen, Plural, typische Ergebnisformulierungen; Lexikon `v4-lexicon/1` |
| Kanäle | `retrieval/index.py` | A Zellen, B Zeilen, C Prosa, D Abstract, E Supplemente |
| Metriken und Audit | `retrieval/metrics.py` | Wert-Recall, Kontext-Recall, Verfügbarkeit je Kanal, Fehlliste |
| CLI | `harness_v4/cli.py retrieve` | Lauf plus `retrieval.json`/`retrieval.md` |
| Tests | `tests/test_harness_v4_retrieval.py` | 9 Tests (Expansion, Kanäle, Vereinigung, Nicht-Verfügbarkeit, Satzkontext, Recall) |

Zwei Eigenschaften sind bewusst:

1. **Kein semantisches Urteil.** Ein `ChannelHit` trägt Quelle, Kanal, Score,
   Gründe und Kontext — keinen Arm, kein Feld, keinen Status. Diese
   Entscheidung fällt in Phase 4/5.
2. **Prosa ist wirklich Prosa.** Die v3-Abschnitte umfassen ganze
   Zeilenbereiche und enthalten damit den Tabellenblock. Für die Kanäle C/D
   werden Tabellen vor der Suche durch Leerzeichen ersetzt (Offsets bleiben
   gültig), sonst wäre „Prosa-Recall“ nur ein zweiter Tabellenkanal.

## 2. Messdefinitionen

- **Wert-Recall:** Anteil der Goldzellen, bei denen ein zurückgelieferter
  Treffer den Goldwert als Zahl enthält. Obergrenze der Verfügbarkeit, kein
  Beleg.
- **Kontext-Recall:** zusätzlich muss der Kontext die Größenart oder den Arm
  nennen — bei Tabellen über Kopfpfad/Zeilenschild, bei Prosa **nur im Satz,
  der die Zahl enthält** (nicht im ganzen Abschnitt). Absichtlich streng.
- **Verfügbarkeit:** der Wert steht überhaupt in einer Einheit des Kanals,
  unabhängig von Rang und Trefferbudget. Differenz zu „zurückgeliefert“ ist
  der Rangfolge-Verlust.

## 3. Ergebnis (Dev 379)

| Umfang | im Kanal verfügbar | zurückgeliefert | Wert-Recall | Kontext-Treffer | Kontext-Recall |
|---|---:|---:|---:|---:|---:|
| **alle Kanäle (Union)** | 1 341 / 1 471 | **1 282** | **0,8715** | **739** | **0,5024** |
| A Tabellenzellen | 667 | 352 | 0,2393 | 190 | 0,1292 |
| B Tabellenzeilen | 667 | 555 | 0,3773 | 326 | 0,2216 |
| C Prosa | 995 | 993 | 0,6751 | 476 | 0,3236 |
| D Abstract | 96 | 96 | 0,0653 | 9 | 0,0061 |
| E Supplemente | — | — | nicht verfügbar | — | — |

Treffer gesamt: 4 730. Kanal E ist für diesen Korpus `not_available`
(keine Supplemente als Dokumente), nicht leer gemessen.

## 4. Recall-Audit: wo die 189 fehlenden Werte liegen

Von 1 471 Goldzellen werden 1 282 zurückgeliefert (87,2 %). Die Lücke zerfällt
in zwei verschiedene Ursachen:

| Ursache | Zellen | Anteil |
|---|---:|---:|
| Wert steht in **keiner** Einheit als Zahl (Union-Verfügbarkeit 1 341) | 130 | 8,8 % |
| Wert verfügbar, aber nicht unter den Top-30 des Kanals | 59 | 4,0 % |

Der Rangfolge-Verlust sitzt fast vollständig im **Tabellenkanal**:

| Kanal | verfügbar | zurück | Lücke |
|---|---:|---:|---:|
| A Zellen | 667 | 352 | **315** |
| B Zeilen | 667 | 555 | 112 |
| C Prosa | 995 | 993 | **2** |
| D Abstract | 96 | 96 | 0 |

Das ist der zentrale Befund der Phase: **Die Prosa ist kein
Retrieval-Problem** (Lücke 2), sondern eine Frage der Kandidatengenerierung.
Der Tabellenkanal findet dagegen nur gut die Hälfte der Werte, die in Zellen
stehen, weil Zellen aus einer Zahl bestehen und die Rangfolge über
Token-Überlappung dann fast nur vom Kopf abhängt. Ein Top-k über Zellen ist für
diese Aufgabe die falsche Form — Phase 3 braucht eine **strukturierte
Enumeration** je Zeile/Spalte, kein Ranking.

## 5. Was der Audit für Phase 3/4 bedeutet

| Befund | Konsequenz |
|---|---|
| 995 Goldwerte stehen in Prosa, 993 werden zurückgeliefert | Prosa-Generator (Pfad 2) kann fast alle erreichen; er fehlt bisher vollständig |
| Tabellenkanal verliert 315 verfügbare Zellen an die Rangfolge | endpunktorientierter Pfad (Pfad 3) muss Zellen strukturell aufzählen |
| 130 Werte stehen nirgends als Zahl | Normalisierung/Semantik: Null-Ereignisse („none“), Unicode-Minus, Zahlen in Abbildungen; kein Retrieval-Problem |
| Kontext-Recall nur 0,50 | Arm-/Endpunkt-/Zeitpunktbindung ist die Aufgabe von Phase 4, nicht von Phase 2 |
| Abstract liefert 96 Werte (6,5 %) | eigener Kanal bleibt sinnvoll, aber kein Ersatz für Volltext |

## 6. Grenzen

- **Lexikalisch, ohne Embeddings.** Seltene Synonyme und Umschreibungen
  werden nicht gefunden; das Lexikon ist klein und versioniert.
- **Top-30 je Kanal.** Die Zahl begrenzt Recall bewusst; sie ist im Artefakt
  dokumentiert und änderbar.
- **Abschnitte sind Absätze, keine Sätze.** Nur die Kontextprüfung schneidet
  Sätze; die Suche arbeitet auf Abschnitten.
- **Abstract nur bei eigener Überschrift.** 96 Goldwerte liegen dort; fehlt
  die Überschrift, bleibt der Kanal leer statt geraten.
- **Supplemente fehlen im Korpus.** Kanal E ist nicht messbar.
- **Nur Dev.** Holdout und Validation bleiben unangetastet; die Zahlen sind
  Entwicklungsdiagnose, keine unabhängige Leistung.

## 7. Abnahmekriterien Phase 2

| Kriterium | Beleg | Status |
|---|---|---|
| Kanalweise Retrievalmetriken | §3, `retrieval.json` → `metrics.per_channel` | erfüllt |
| Recall-Audit | §4, `available_hits`, `ranking_gap`, `audit_misses` | erfüllt |
| Reproduzierbare Artefakte | CLI-Befehl, `retrieval.json`/`.md`, 12,8 s | erfüllt |
| Kein Gold im Produktivpfad | Retrieval-Module importieren keine Auswertung; Gold nur in `metrics.py` | erfüllt |
| Tests | 151 grün (9 neu) | erfüllt |

## 8. Empfehlung

Phase 3 (recall-first Kandidatengenerierung) beginnen, mit zwei Pfaden zuerst:

1. **Prosa-Extraktion** — 995 der 1 471 Goldwerte stehen im Text, 993 sind
   bereits als Fundstelle erreichbar. Das ist der größte ungenutzte Hebel.
2. **Endpunktorientierte Tabellen-Enumeration** — nicht Top-k, sondern je
   Zeile/Spalte alle Zellen mit Kopfpfad; das adressiert die 315 verlorenen
   Zellen des Tabellenkanals.

Der Abstract-Kanal bleibt als Zusatz; Supplemente erst mit einem Korpus, der
sie enthält.
