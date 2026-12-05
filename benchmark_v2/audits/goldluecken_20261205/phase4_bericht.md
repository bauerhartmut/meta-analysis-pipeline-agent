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

### Record- und Zellabdeckung

| Begriff | Definition | Wert |
| --- | --- | ---: |
| Record Coverage | Zeilen mit Vorhersage / Goldzeilen | 95/209 = 0.455 |
| Cell Prediction Coverage | vorhergesagte Zellen / Goldzellen | 426/810 = 0.526 |
| Cell Match Coverage | Treffer / Goldzellen | 341/810 = 0.447 |

Die drei Zahlen sind nicht austauschbar: 45,5 % der Zeilen haben eine Vorhersage,
52,6 % der Goldzellen werden vorhergesagt, 44,7 % treffen.

### Abdeckung je Feld

Ein aggregierter Wert verdeckt, wo das System scheitert:

| Feld | Gold | Vorhersage | TP | FP | FN | Feldabdeckung | Recall | Precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `group_size` (beide Arme) | 418 | 190 | 176 | 14 | 242 | 0.455 | 0.411–0.431 | 0.905–0.947 |
| `events` (beide Arme) | 252 | 124 | 119 | 5 | 133 | 0.492 | 0.460–0.484 | 0.935–0.984 |
| `mean` (beide Arme) | 86 | 64 | 24 | 40 | 62 | 0.744 | 0.279 | 0.375 |
| `standard_deviation` (beide Arme) | 54 | 48 | 22 | 26 | 32 | 0.889 | 0.407 | 0.458 |

Die Zaehler stehen exakt und nachgerechnet in `kennzahlen_verbindlich.md`;
TP ist `matched`, nicht `covered`. Bei `mean` sind 40 der 64 Vorhersagen falsch,
bei `standard_deviation` 26 von 48.

Das Muster ist gegenlaeufig: bei `mean` und `standard_deviation` existiert fast
immer eine Vorhersage, aber nur jede vierte bis jede zweite trifft — dort ist
nicht die Abdeckung das Problem, sondern die gewaehlte Zahl oder Spalte. Bei
`events` und `group_size` ist es umgekehrt: knapp die Haelfte wird
vorhergesagt, aber was kommt, trifft fast immer.

`Selective Accuracy` ist definiert (Genauigkeit auf den bewertbaren Zeilen) und
wird bei der Auswertung aus derselben Matrix gezogen wie die bisherige Kennzahl.
Hier steht sie bewusst nicht: der Lauf ist nicht abgeschlossen, eine
Teilauswertung waere eine neue Messung.

### Korrektur zur 0,942

Die Zahl ist **kein** Accuracy-Wert auf 169 Zeilen. Sie stammt aus einer
Teilauswertung auf Zellebene ueber die beantworteten Zeilen ohne die 40
Konfliktzeilen (85 Zeilen, 376 Goldzellen), dort sind Zell-Precision,
Zell-Recall und Zell-F1 je 0.942 (`bericht.md`). Zwei Einschraenkungen:

1. Die zugehoerigen TP, FP und FN sind nicht gespeichert und aus gerundeten
   Werten nicht rekonstruierbar (0.942 · 376 ist keine ganze Zahl). Deshalb wird
   die Zahl nicht als Accuracy ausgegeben.
2. Ihr Nenner ist die Teilmenge der 85 beantworteten Zeilen — nicht die 169
   bewertbaren und nicht die 209 Goldzeilen.

Bei der Auswertung werden TP, FP, FN, Coverage (0.809) und Antwortabdeckung im
selben Bericht mitgeliefert.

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

## 6. Code-Freeze

Die Extraktionspipeline ist ab `bc4e305` eingefroren: keine Aenderungen an
Prompt, Scorer, Gold oder Test-Split, kein weiterer Modellaufruf. Erlaubt sind
nur Auswertungs- und Dokumentationsskripte, die keine neuen Zahlen erzeugen.
Der naechste Schritt ist menschliche Validierung, nicht Code.

## 7. Freigabe

Schema 2.2.0 bleibt Vorschlag. Migration erst nach abgeschlossener
Zweitpruefung und ausdruecklicher Freigabe; die zehn NCT01648582-Zeilen bleiben
`unresolved`.
