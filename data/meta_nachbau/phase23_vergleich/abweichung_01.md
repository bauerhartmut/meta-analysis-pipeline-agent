# Abweichung 01 von der Präregistrierung

**Zeitpunkt:** vor dem ersten Modellaufruf. Es gab keinen Aufruf.
**Betroffen:** `scripts/phase22_kern.py` (eingefroren mit
`1f76c2f9bcad95908fb39006ef8339e4df4bbde5482bd3c3a85ce8dd2d6f5c7a`).

Die Präregistrierung selbst bleibt unverändert. Diese Datei dokumentiert, was
sich geändert hat, warum, und was das für den Vergleich bedeutet.

## Anlass

Die Auswahlstufe `auswaehlen()` filterte Kandidaten nur nach **Spalte**, nie
nach **Zeile**. Das fällt bei Ein-Zeilen-Testdaten nicht auf, wohl aber auf
echten Tabellen:

- S001, Table 1: drei Zeilen (`Overall`, `Truthful`, `Deceptive`) in denselben
  Armspalten.
- S004, Table 2: rund zehn Zeilen in denselben Spalten.

Der Vertragsprompt (Bedingung B) fordert ausdrücklich **alle** Kandidatenzellen
(„List every candidate cell"). Auf einer realen Tabelle liefert das Modell
also mehrere vollständige Sätze pro Spalte. Ohne Zeilenfilter hätte die
Auswahl für jedes Pflichtfeld mehrere Kandidaten gefunden, `V14_mehrdeutig`
gemeldet und **jeden** Effekt abgelehnt — unabhängig von der
Extraktionsqualität.

Der Vergleich hätte damit die Unfähigkeit des Validators gemessen, nicht die
Wirkung des Vertrags. Das Ergebnis wäre ein falsches „der Vertrag hilft
nicht" gewesen, bezahlt mit Guthaben.

## Änderung

`auswaehlen()` nutzt jetzt `zeilenlabel_soll`, aber **nur zur Auflösung von
Mehrdeutigkeit**:

1. Genau ein Kandidat in der passenden Spalte → wird gewählt (unverändert).
2. Mehrere Kandidaten → die Vertragszeile entscheidet. Genau ein
   Zeilentreffer → gewählt.
3. Mehrere Zeilentreffer → `V14_mehrdeutig` (Enthaltung).
4. Kein Zeilentreffer → `V4_endpunkt_widerspruch` (Enthaltung).

Der Unterschied zu einem pauschalen Zeilenfilter: Ein einzelner Kandidat aus
der falschen Zeile wird weiterhin gewählt und dann als `V4` beanstandet. So
bleibt die Diagnose „falscher Endpunkt" erhalten, statt in „Feld fehlt"
unterzugehen.

## Wirkung auf die Tests

| Test | vorher | jetzt |
|---|---|---|
| Phase 22, T1–T14 | 15/15 | 15/15 (unverändert) |
| B5a zwei kohärente Sätze | Enthaltung (`V14`) | **Freigabe** — die Zeile entscheidet |
| B5c zwei Sätze ohne Zeilenlabel | – | Enthaltung (`V4`) |
| Phase 23, Gegenbeispiele | 6/6 | **7/7** |

B5a war vorher als „bestanden" gewertet, obwohl die Evidenz für eine
Entscheidung vorlag. Das war die schwächere Anforderung; jetzt entscheidet
der Validator, wenn er kann, und enthält sich nur, wenn er nicht kann.

## Neuer Stand der eingefrorenen Datei

| Datei | alt | neu |
|---|---|---|
| `scripts/phase22_kern.py` | `1f76c2f9…` | `588d810e3ee3060833e2362ba1b8238f7adc943e00b15b0e4081098f6a0d9889` |

Alle anderen eingefrorenen Hashes sind unverändert. Die sechs
Gegenbeispiele und die 15 Phase-22-Tests laufen gegen den neuen Stand.

## Zweite kleine Korrektur (gleiche Abweichung)

Der Blindcheck prüfte nur Dezimalzahlen. `n = 354` wäre als ganze Zahl nie
ein Token geworden und ein Vertrag mit eingetragenem `n` hätte den Check als
„sauber" bestanden. Jetzt werden ganze Zahlen und Dezimalzahlen mit
mindestens drei Stellen geprüft — gemeinsam in `scripts/phase23_blind.py`,
statt zweimal inline. Ergebnis bleibt: keine Goldwerte in den Verträgen.
