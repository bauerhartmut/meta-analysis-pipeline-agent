# Teil B: Mehrfenster-Lesung und Fallzahl-Vererbung

Offline auf einer Kopie von `lauf.db`. Kein Modell, kein Netz;
jede Zahl ist aus dem gespeicherten Volltext gelesen und mit
`fulltext[start:end] == quote` geprueft.

## 1. Fenster je Quelle

| Quelle | Zeichen | Fenster | Zeichen im Fenster | abgeschnitten | Grund |
|---|---|---|---|---|---|
| arxiv:2505.00036 | 114147 | `full_text` | 24000 | ja | keine Abschnittskarte: ein Fenster ueber das ganze Dokument |
| arxiv:2505.09662 | 135120 | `full_text` | 24000 | ja | keine Abschnittskarte: ein Fenster ueber das ganze Dokument |
| osf:c3549 | 87876 | `full_text` | 24000 | ja | keine Abschnittskarte: ein Fenster ueber das ganze Dokument |
| pmc:PMC10878360 | 27597 | `context` | 10720 | nein | Ersatz: kein Methodenabschnitt, Kopfbereich gelesen |
| pmc:PMC10878360 | 27597 | `results` | 8473 | nein |  |
| pmc:PMC12215518 | 65618 | `context` | 10784 | ja | Budget 10800 von 22136 Zeichen |
| pmc:PMC12215518 | 65618 | `results` | 13056 | ja | Budget 13200 von 17852 Zeichen |
| pmc:PMC12367540 | 45089 | `context` | 6118 | nein |  |
| pmc:PMC12367540 | 45089 | `results` | 10963 | nein |  |

Die Abschnittskarten sind der Fundus: S002 hat keine
Methoden-/Ergebnis-Schluessel (Karte endet bei `references`), S003
und S007 trennen Methoden und Ergebnisse um mehr als 10.000 Zeichen.

## 2. Was der Text ueber die Stichprobe druckt

| Quelle | n_total | n_treatment | n_control | pro Bedingung | Grund der Abstinenz |
|---|---|---|---|---|---|
| arxiv:2505.00036 | - | - | - | - | mehrere Gesamtzahlen im Kontextfenster (3412, 5198) |
| arxiv:2505.09662 | - | - | - | - | nur schwache N-Angaben ohne Teilnehmerwort (5, 1242) |
| osf:c3549 | - | - | - | - | nur eine schwache N-Angabe ohne Teilnehmerwort (322) |
| pmc:PMC10878360 | 8221 | - | - | - | - |
| pmc:PMC12215518 | - | - | - | - | mehrere Gesamtzahlen im Kontextfenster (1200, 1203, 2000, 2016, 2096, 3541); mehrere Zahlen pro Bedingung (300, 500) |
| pmc:PMC12367540 | 900 | - | - | - | - |

Alle Zitate sind gegen den Text geprueft: arxiv:2505.00036 ok, arxiv:2505.09662 ok, osf:c3549 ok, pmc:PMC10878360 ok, pmc:PMC12215518 ok, pmc:PMC12367540 ok

## 3. Die Armzahlen der Rekonstruktionstabelle im Text

| Effekt | n1/n2 (Tabelle) | im Text gefunden |
|---|---|---|
| S002/R001 | 2600/1300 | **keine Schreibweise** |
| S002/R002 | 2235/2276 | **keine Schreibweise** |
| S003/R001 | 150/150 | **keine Schreibweise** |
| S007/R001 | 300/300 | 300, 300 |
| S007/R002 | 504/504 | **keine Schreibweise** |

## 4. Vererbungs-Gate (Trockenlauf)

| Quelle | Gate | Zeilen | Grund |
|---|---|---|---|
| arxiv:2505.00036 | abgestanden | 34 | keine gedruckte Armaufteilung |
| pmc:PMC12215518 | abgestanden | 60 | keine gedruckte Armaufteilung |
| pmc:PMC12367540 | abgestanden | 35 | keine gedruckte Armaufteilung |

## 5. S005: liegt der Ergebnisabschnitt im Lesebereich?

| Abschnitt | Zeichen | Abdeckung alt (24k-Auswahl) | Abdeckung neu (Ergebnisfenster) |
|---|---|---|---|
| 10720–19193 | 8473 | 93.0% | 100.0% |

## 6. Skalen nach der Vererbung

| Quelle | Zeilen mit Beleg | auf `hedges_g` | ohne g |
|---|---|---|---|
| arxiv:2505.00036 | 34 | 0 | 34 |
| arxiv:2505.09662 | 49 | 0 | 46 |
| osf:c3549 | 32 | 0 | 0 |
| pmc:PMC12215518 | 60 | 0 | 60 |
| pmc:PMC12367540 | 35 | 0 | 35 |
