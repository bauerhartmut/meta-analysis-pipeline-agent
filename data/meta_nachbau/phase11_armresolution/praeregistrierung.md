# Phase 11: Arm Resolution — Präregistrierung

## Status

Kriterien und Rollen stehen fest, **bevor** der Resolver läuft. Phase 11
enthält **keinen Modellaufruf**: Register, Header-Vererbung und Auflösung sind
deterministisch und gegen bereits vorliegende Belege prüfbar.

## Die drei getrennten Probleme

| Problem | Befund Phase 10 | Lösung hier |
|---|---|---|
| Header-Hierarchie | S002 1/3 | Vererbung des Oberschlüssels über den Spann |
| Arm-Semantik | Placebo als Comparator | eigene Rolle `placebo`, kein Comparator |
| Alias-Verbindung | 1/4 | studienweites Register mit belegten Aliassen |

## Rollen (sechs, nicht zwei)

| Rolle | Bedeutung |
|---|---|
| `intervention` | untersuchte Intervention |
| `active_comparator` | aktive Vergleichsintervention |
| `placebo` | Placebo-/Scheinbedingung |
| `control` | sonstige Kontrollbedingung |
| `none` | kein Studienarm (z. B. Solo-Bedingung) |
| `unresolved` | nicht eindeutig bestimmbar |

**Keine globalen Regeln.** `AI = intervention` gilt nicht. Dieselbe
Bezeichnung kann in zwei Studien verschiedene Rollen haben; das Register ist
studienspezifisch. Ein Alias wird nur aufgenommen, wenn eine **belegte**
Beziehung existiert (Paper-Zitat + Tabellenkopf), nicht per Vermutung.

## Header-Vererbung (deterministisch)

Regel: Hat eine Spalte einen mehrteiligen Pfad, ist der letzte Teil der
Subschlüssel und alles davor der Oberschlüssel. Hat eine Spalte nur einen
Teil, erbt sie den Oberschlüssel der **vorherigen** Spalte; ihr eigener Teil
ist der Subschlüssel. Eine neue mehrteilige Spalte beendet den Spann.

Das ist ein struktureller Parser, keine erneute freie Interpretation.

## Erfolgskriterien (fest)

| # | Test | Kriterium |
|---|---|---|
| 1 | S001 Alias | `Claude` → `intervention` (über Alias `LLM Persuasion`/`Claude`) |
| 2 | S002 Alias | `Chatbot` ↔ `AI chatbot` im Register; Kontrastspalte bleibt `unresolved` |
| 3 | S002 Placebo | `Placebo` bekommt `placebo`, **nicht** `intervention`/`active_comparator` |
| 4 | S002 Header | 3/3 korrekte Pfade nach Vererbung |
| 5 | S004 Alias | `AI` → `intervention` (über `ChatGPT`) |
| 6 | Unbekannter Alias | `Solo Quiz`-Spalte ohne Registereintrag → `unresolved`, keine Zuordnung |
| 7 | Studienabhängigkeit | konstruierter Fall S999: `AI` → `active_comparator`, in S004 aber `intervention` |

Kriterium 7 ist ein **synthetischer** Test (klar markiert, erfundene
Studie S999), weil kein echtes Paper mit derselben Bezeichnung in
verschiedenen Rollen vorliegt.

## Bewertungsregeln

* Ein Treffer zählt nur bei exakter Alias-Gleichheit (normalisiert),
  nicht bei Teilketten. `chatbot` trifft nicht auf `chatbot vs. human`.
* `unresolved` ist ein gültiges, erwünschtes Ergebnis — es ist kein Fehler.
* Die 1/4 aus Phase 10 darf **nicht** durch permissiveres Matching verbessert
  werden. Jede Zuordnung braucht einen Registereintrag mit Beleg.

## Abschlussprüfung gegen den Goldstandard

Der Goldstandard bleibt unverändert. Am Ende wird die Effektzeile aus den
aufgelösten Armwerten gerechnet und gegen den Goldwert gestellt — nur zum
Vergleich, ohne Anpassung.
