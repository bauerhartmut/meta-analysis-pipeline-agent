# Drei Leistungswerte — kanonischer Snapshot

Snapshot `2026-12-05_2134`, 209 Records, 810 Goldzellen.

| Wert | Definition | Ergebnis |
| --- | --- | ---: |
| Model Quality | Treffer / ausgegebene Zellen | 0.8005 (341 / 426) |
| Model Quality (Records) | verwertbare / verarbeitete Records | 0.7983 (95 / 119) |
| System Reliability | Records mit technischer Antwort / Records | 0.5694 (119 / 209) |
| End-to-End Performance | Records mit verwertbarem Ergebnis / Records | 0.4545 (95 / 209) |

## Zerlegung

`0.5694 * 0.7983 = 0.4545` — identisch mit End-to-End (PASS).

Beide Hebel multiplizieren sich: ein Record ohne Antwort kann nicht verwertbar
werden, und ein verarbeiteter Record mit falscher Extraktion zaehlt nicht als
Erfolg. Deshalb ist eine Verbesserung der Reliability bei gleicher Model Quality
genauso wirksam wie eine Verbesserung der Model Quality bei gleicher Reliability.

## Wo die 114 ohne verwertbares Ergebnis herkommen

| Ursache | Records | Anteil an 209 |
| --- | ---: | ---: |
| keine Antwort: nicht gestartet | 56 | 0.268 |
| keine Antwort: Gateway (0 / 429 / 503) | 34 | 0.163 |
| Antwort, aber nicht parsebar | 15 | 0.072 |
| ausdrueckliche Abstention | 9 | 0.043 |
| **Summe** | **114** | 0.545 |

## Je Split

| Split | Records | Model Quality (Zellen) | System Reliability | End-to-End |
| --- | ---: | ---: | ---: | ---: |
| train | 90 | 0.5904 | 0.567 | 0.356 |
| dev | 63 | 1.0000 | 0.365 | 0.349 |
| test | 56 | 0.8988 | 0.804 | 0.732 |

Die Split-Werte sind wegen der ungleichen Ausfaelle nicht repraesentativ;
`dev` hat die niedrigste Reliability und ist am staerksten betroffen.

## Szenario: nur die Reliability verbessern

Bedingte Erfolgsquote konstant bei 0.7983 (95 / 119):

| System Reliability | End-to-End | Differenz zu jetzt |
| ---: | ---: | ---: |
| 0.60 | 0.4790 | +0.0244 |
| 0.70 | 0.5588 | +0.1043 |
| 0.80 | 0.6387 | +0.1841 |
| 0.90 | 0.7185 | +0.2639 |
| 0.95 | 0.7584 | +0.3039 |
| 1.00 | 0.7983 | +0.3438 |

Szenario, keine Prognose: es unterstellt, dass die zusaetzlich verarbeiteten
Records dieselbe bedingte Erfolgsquote erreichen. Genau das ist offen — die 56
nicht gestarteten Records sind ungemessen, nicht leicht.

## Grenzen

Model Quality ist eine Trefferquote gegen das vorhandene Gold. Ob ein Treffer
auch semantisch richtig ist (richtiger Arm, Zeitpunkt, Statistiktyp), sagt sie
nicht — dafuer braucht es die Klassifikation nach `fehlerursachen_protokoll.md`.

