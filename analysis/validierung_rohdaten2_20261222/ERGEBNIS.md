# Ergebnis: Version 3 mit Skill auf dem zweiten ungesehenen Satz

Lauf am 2026-12-22, einmal, nach [PLAN.md](PLAN.md). Satz und Anfragen vorher eingefroren (`59d4b59`, `4956c9c`), Code eingefroren (`d973047`). Modell `gwdg/qwen3.5-397b-a17b` über Tudagpt2. 135 von 135 Fragen beantwortet, 19 Rückfragen. Zwei Anfragen lehnte der Server zunächst ab (Status 429); sie wurden erneut gesendet.

## Kurz

**Das Fehlerziel ist knapp verfehlt.** 1 von 86 ausgegebenen Werten ist falsch (1,2 %). Belegbar ist damit nur: höchstens 5,4 % (einseitige 95-%-Grenze), Ziel war höchstens 5 %. Mit einem Fehler wären 93 ausgegebene Werte nötig gewesen.
**Rund ein Viertel der gedruckten Werte fehlt:** gefunden 85 von 110.

## Hauptfragen

| | Alle | PLOS ONE | andere Zeitschriften |
|---|---|---|---|
| ausgegeben | 86 | 74 | 12 |
| davon falsch | 1 | 0 | 1 |
| obere 95-%-Grenze der Fehlerrate | **5,4 %** | 4,0 % | 33,9 % |
| gefunden, Wert gedruckt | **85 von 110** (77 %; 68 bis 85 %) | 74 von 95 | 11 von 15 |
| richtig enthalten, Alter nie berichtet (O) | 9 von 9 | 8 von 8 | 1 von 1 |
| richtig enthalten, Maß kommt nicht vor (F) | 15 von 16 | keine | 15 von 16 |

Gesamtwerte 62 von 77, Teilmaße 23 von 33. Die Spalten je Zeitschrift sind nur beschreibend; die 4,0 % bei PLOS ONE sind **kein** erreichtes Ziel. Alle 16 F-Fragen stammen aus anderen Zeitschriften. Der Unterschied zeigt deshalb die Art der Frage, nicht den Verlag:

| | Fragen | ausgegeben | falsch |
|---|---|---|---|
| Wert ist gedruckt (K1) | 110 | 85 | 0 |
| Wert fehlt (O und F) | 25 | 1 | 1 |

Die Fehlerrate insgesamt hängt also auch vom Verhältnis 110 zu 25 ab.

## Der falsche Wert

PMC4860298, Frage: Persistenz und Religiosität. Religiosität kommt in der Arbeit nicht vor. Das Modell nahm stattdessen „Total NSS“ (neurologische Auffälligkeiten) und nannte diese Zelle, −0,95. Frage und Referenz sind in Ordnung, der Fehler zählt.

Der Code vermerkte dazu `zuordnung: unbelegt` (kein gemeinsames Wort zwischen Frage und Beschriftung), gibt den Wert aber trotzdem aus. Denselben Vermerk tragen 11 richtige Werte. Einfaches Sperren hätte den Fehler verhindert und 11 richtige Werte gekostet.

## Die 25 fehlenden Werte

| Ursache | Fälle |
|---|---|
| **Modell nennt die richtige Zelle, Code liest sie nicht** | **21** |
| – Zeile und Spalte nicht zusammengebracht, meist nummerierte Spalten | 16 |
| – Zelleninhalt nicht eindeutig (2) oder zu viele Nachkommastellen (1) | 3 |
| – Fehlalarm: andere Beschriftung passe besser | 2 |
| Antwort an der Grenze von 8.192 Token abgeschnitten (`technisch`) | 2 |
| Modell enthält sich zu Unrecht | 2 |

Keine der 19 Rückfragen hat ein Ergebnis verbessert; eine Antwort darauf war abgeschnitten, dort zählt die erste.

## Nebenfrage: Hilft die Codeänderung?

Ja. Auf denselben ersten Antworten sind mit dem neuen Code 109 statt 103 von 135 Fragen richtig: 6 nur neu richtig, 0 nur alt richtig (McNemar p = 0,031). Der falsche Wert steht in beiden Fassungen.

## Grenzen

- **86 % der Fälle mit Wert stammen aus PLOS ONE** (95 von 110), angestrebt waren höchstens 60 %. Andere Zeitschriften gaben trotz dritter Suche nur 15 her. Über andere Verlage sagt der Satz wenig.
- **Die Kontrollfragen sind überwiegend leicht.** Viele F-Paare liegen fachlich weit auseinander (Biomasse und Perfektionismus). Der Fehler entstand bei einem fachlich nahen Paar. 15 von 16 sagt deshalb wenig über realistische Lücken; die schwerere Gruppe O hat nur 9 Fälle.
- Nur Korrelationstabellen, die mein Leser versteht und deren Rohdaten beiliegen. Keine Werte nur im Fließtext.
- Die Fragen hat eine KI formuliert, ohne Blick auf die Werte. Die Referenzwerte sind aus Rohdaten nachgerechnet und gedruckt gefunden, aber von keinem Menschen geprüft.
- Kein Vergleich mit Menschen, also keine Aussage über „menschliches Niveau“.
- Der Vorrat ist verbraucht: Alle 27.740 Arbeiten der Suchen sind durchgesehen, übrig sind 18 brauchbare Fälle, die v3s noch nicht gesehen hat.
- Der Satz ist verbraucht. Jede Änderung aufgrund dieser Fälle braucht einen neuen Satz. Version 3 und v3s bleiben im Programm ausgeschaltet.
