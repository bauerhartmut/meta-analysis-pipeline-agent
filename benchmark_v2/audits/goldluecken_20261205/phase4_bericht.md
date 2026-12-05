# Audit Phase 4 — Validierung absichern

Stand: `7419221`. Grenzen eingehalten: keine Gold-, Prompt-, Scorer- oder
Test-Split-Aenderung, keine Modellaufrufe, keine neue Benchmarkmessung,
bestehende Berichte erhalten.

## 1. Coverage

Strukturgroessen aus Gold und Auditliste, keine Neumessung
(`kennzahlen_coverage.md`):

| Groesse | Wert |
| --- | ---: |
| Goldzeilen gesamt | 209 |
| Konfliktzeilen (38 Audit + 2 `audit_exposed`) | 40 |
| bewertbar | 169 |
| **Coverage** | **0.809** |

Antwortabdeckung aus dem vorhandenen `metrics.json`, unveraendert:

| Groesse | Wert |
| --- | ---: |
| Zeilen mit Vorhersage | 95 |
| `row_coverage` | 0.455 |
| verwertbare Antworten | 95 |
| ohne Aufruf | 56 |
| Gateway-Fehler | 34 |

Damit ist die Grenze der frueher berichteten 0.942 benannt: sie gilt hoechstens
auf 169 von 209 Zeilen und zusaetzlich nur auf den beantworteten. Eine
Genauigkeit ohne diese beiden Nenner ist keine Aussage ueber den Benchmark.

`Selective Accuracy` ist definiert (Genauigkeit auf den bewertbaren Zeilen) und
wird bei der Auswertung aus derselben Matrix gezogen wie die bisherige Kennzahl.
Hier steht sie bewusst nicht: der Lauf ist nicht abgeschlossen, eine
Teilauswertung waere eine neue Messung.

## 2. Abstention-Qualitaet

Vorbereitet, aber **noch nicht messbar**: die Kennzahlen brauchen die
ausgefuellten Boegen. Definitionen (`metriken_3_ebenen.md`, `26_abstention.py`):

| Kennzahl | Definition |
| --- | --- |
| Accuracy bei entscheidbaren Faellen | korrekt / beantwortet, nur `eindeutig` |
| Abstention Rate | nicht beantwortet / alle Faelle |
| korrekte Abstention | nicht beantwortet bei `widerspruch` oder `unzureichend` |
| falsche Abstention | nicht beantwortet, obwohl `eindeutig` |
| nicht erkannter Konflikt | beantwortet trotz `widerspruch` |

Die Evidenzsituation ist als Spalte `evidenz_situation` in beiden Boegen
angelegt (`eindeutig`, `widerspruch`, `unzureichend`).

**Bekannte Einschraenkung:** in den 38 Auditfaellen sind 28 `eindeutig` und 10
`widerspruch`; die Klasse `unzureichend` ist dort mit **0** besetzt. Ob die 20
Kontrollfaelle sie fuellen, ist unbekannt und darf vor der Zweitpruefung nicht
geprueft werden. Bleibt sie leer, ist Evidence Reliability nur gegen den
Konfliktfall getestet — das wird im Bericht dann so stehen und nicht durch
konstruierte Faelle ergaenzt.

Negativkontrollen sind damit eingebaut: durchgaengige Abstention kostet
Genauigkeit bei `eindeutig`, nie abstehnen kostet bei `widerspruch`.

## 3. Stichprobenintegritaet

`25_stichproben_integritaet.py`, fuenf Pruefungen gegen die committete Datei:

| Pruefung | Ergebnis | Beleg |
| --- | --- | --- |
| Reproduzierbarkeit (Seed 20261205) | PASS | Rahmen 115, gezogen 20, Ueberschneidung 20/20 |
| Kein Test-Split | PASS | 0 Testfaelle |
| Keine Ueberschneidung mit den 40 | PASS | 0 Treffer |
| Goldwerte verborgen | PASS | keine Wertspalte, 0 gefundene Zahlen |
| Unveraendert seit Commit | PASS | `7419221`, Arbeitsbaum sauber |

Die letzte Pruefung hat beim ersten Lauf **FAIL** gemeldet, weil die CSV durch
eine neue Spalte vom Commit abwich — die Pruefung erkennt also Aenderungen an
der Stichprobe, statt sie zu bescheinigen.

## 4. Aussagekraft der 20 Kontrollfaelle

Explorative Validierung, keine Schaetzung einer allgemeinen Fehlerquote.
Exakte 95-%-Intervalle (Clopper-Pearson) fuer n = 20:

| beobachtet | 95-%-KI |
| ---: | --- |
| 0/20 | 0.0 % – 16.8 % |
| 1/20 | 0.1 % – 24.9 % |
| 2/20 | 1.2 % – 31.7 % |
| 4/20 | 5.7 % – 43.7 % |
| 10/20 | 27.2 % – 72.8 % |

Selbst 0 von 20 schliesst eine Fehlerquote von 17 % nicht aus. Die 20
Kontrollfaelle beantworten daher die Frage «findet das Verfahren ueberhaupt
unbekannte Goldprobleme», nicht «wie hoch ist die Quote».

## 5. Verbleibende Einschraenkungen

1. **Zweitpruefung fehlt** — der einzige echte Blocker. Ohne sie ist jede
   Kategorie eine Einzellesung.
2. **20 Kontrollfaelle unklassifiziert** — by design, bis der Bogen vorliegt.
3. **`unzureichend` moeglicherweise leer** — dann ist eine der drei
   Evidenzsituationen nicht getestet.
4. **Kappa** beschreibt Uebereinstimmung im Audit-Sample, nicht die
   Zuverlaessigkeit des Systems.
5. **Keine Aussage ueber den Test-Split** — unangetastet, zwei Zeilen als
   `audit_exposed` markiert.

## 6. Freigabe

Schema 2.2.0 bleibt Vorschlag. Migration erst nach abgeschlossener
Zweitpruefung und ausdruecklicher Freigabe; die zehn NCT01648582-Zeilen bleiben
`unresolved`.
