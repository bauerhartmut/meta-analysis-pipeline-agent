# Teil 2 — XML-Zuordnung: Diagnose (read-only)

Frage: lassen sich die 25 Benchmark-Studien den vorhandenen JATS-XML-Dateien
zuordnen, damit strukturierte Tabellen nutzbar werden?

## Bestand

| Ort | XML-Dateien |
| --- | ---: |
| `data/bench/` (mit Unterordnern) | 1 137 |
| `data/fulltext_inbox/` | 172 |
| `data/meta_nachbau/` | 69 |
| Summe | 1 378 |

Benennung: `PMC<id>.xml`. Interne Identifier je Datei (Beispiel
`data/bench/PMC5872230.xml`):

```
pmcid        PMC5872230
pmcid-ver    PMC5872230.1
pmcaid       5872230
pmid         29498667
doi          10.3390/healthcare6010023
```

Die Dateien tragen also PMCID, PMID und DOI — die Zuordnung wäre technisch
einfach, wenn die Studie vorhanden wäre.

## Zuordnungsquote

| Prüfung | Ergebnis |
| --- | ---: |
| 25 PMCIDs aus `records.jsonl` | 25 |
| Dateien mit passendem Dateinamen | **0** |
| Dateien mit passendem `pmcid` im Inhalt | **0** |
| Zuordnungsquote | **0 / 25** |

Stichprobe der fehlenden IDs: `PMC10097606`, `PMC10653654`, `PMC10752368`,
`PMC10827276`, `PMC11380641`, `PMC12455392`, `PMC12622771`, `PMC12676363`.

## Interpretation

Die XML-Sammlung im Repo gehört **nicht** zu den 25 Benchmark-Studien. Damit ist
Teil C (strukturierte Tabellen im Benchmark) derzeit **kein Codeproblem, sondern
ein Datenproblem**: der JATS-Volltext der Benchmark-Studien liegt hier nicht vor.
Der Benchmark arbeitet mit gerenderten `.txt`-Dateien
(`benchmark_v2/runs/<id>/texts/PMC*.txt`), deren Herkunft aus dem Lauf stammt,
nicht aus diesen XMLs.

## Was für eine Integration nötig wäre

1. **Beschaffung:** JATS-XML (oder äquivalentes strukturiertes Format) für die 25
   Studien, mit PMCID/DOI als Schlüssel.
2. **Zuordnung:** PMCID aus `records.jsonl` → XML-Pfad; ein Index, der aus
   `pmcid` in der Datei liest, nicht aus dem Dateinamen.
3. **Repräsentation:** `jats_tables.parse_jats` liefert `label`, `caption`,
   `header[]`, `rows[]` mit `row_group`, `has_se/sd/ci/n`, `stat_rich` — genau die
   Felder, die im Pipe-Text fehlen.
4. **Prompt:** Tabellen als strukturierte Blöcke (Kopfzeile einmal, je Zeile
   Label + Zellen), nicht als flache Pipe-Zeilen.
5. **Verifikation:** `row_label` muss Teilstring der Tabellenzeile sein; bei
   Mehrdeutigkeit abstinieren.

## Risiko

Ohne XML ist jede „Tabellenrekonstruktion“ aus dem Pipe-Text eine Heuristik mit
denselben Mehrdeutigkeiten, die den Leseprototyp für NCT00811395 haben scheitern
lassen. Deshalb: erst Daten beschaffen, dann bauen.

Nicht geprüft: ob der Produkt-Agent die XMLs über seine Datenbank bereits
auflösen kann (`research_agent/database.py`, Kernbaustein).
