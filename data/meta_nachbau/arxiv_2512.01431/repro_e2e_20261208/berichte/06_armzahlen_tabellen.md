# Stehen die Armzahlen in den Tabellen?

Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Jede
Zeile ist woertlich aus `extracted_tables` oder dem gespeicherten
Volltext uebernommen.

## 1. Strukturierte Tabellen (`extracted_tables`)

| Quelle | Bloecke | Methoden | Zeilen mit >=2 Zahlen |
|---|---|---|---|
| arxiv:2505.00036 | 6 | text-heuristic/1 | 7 |
| pmc:PMC12215518 | 0 | - | 0 |
| pmc:PMC12367540 | 0 | - | 0 |

## 2. Tabellen im Volltext

| Quelle | Tabellen | mit Zahlenzeile | Spalten |
|---|---|---|---|
| arxiv:2505.00036 | 13 | 3 | 4, 4, 6 |
| pmc:PMC12215518 | 0 | 0 | - |
| pmc:PMC12367540 | 0 | 0 | - |

### arxiv:2505.00036

* `Table A.2:`
  * Kopfzeile: `pre_gun_rights             AIchat_AIassistant           AIchat_teacher       human`
  * N-Zeile: `N                                              0.50                    0.51      0.51                0.50  0.86`
  * Armzahlen-Zeile: `1272.00                1250.00    1305.00             1323.00   -`
    * Werte: [1272, 1250, 1305, 1323]
  * Zeilenschild verschoben: ja
* `Table A.3:`
  * Kopfzeile: `AIchat_AIassistant        AIchat_teacher       human    placebo   P-value`
  * N-Zeile: `N                                              0.51                 0.54     0.53      0.52  0.71`
  * Armzahlen-Zeile: `836.00               837.00   839.00    900.00   -`
    * Werte: [836, 837, 839, 900]
  * Zeilenschild verschoben: ja
* `Table A.8:`
  * Kopfzeile: `Variable                Chat   Human     Human      Human          Placebo  Chat            Chat    P-`
  * N-Zeile: `N                      0.73         0.71      0.73      0.71   756.00       0.68     0.71  0.11`
  * Armzahlen-Zeile: `747.00       775.00    753.00    748.00              731.00   757.00   -`
    * Werte: [747, 775, 753, 748, 731, 757]
  * Zeilenschild verschoben: ja

### pmc:PMC12215518: keine Tabelle mit Armzahlen


### pmc:PMC12367540: keine Tabelle mit Armzahlen


## 3. Die fuenf Referenzpaare

| Effekt | n1/n2 (Rekonstruktion) | als Fallzahl im Text |
|---|---|---|
| S002/R001 | 2600/1300 | **keine Schreibweise** |
| S002/R002 | 2235/2276 | **keine Schreibweise** |
| S003/R001 | 150/150 | **keine Schreibweise** |
| S007/R001 | 300/300 | 300, 300 |
| S007/R002 | 504/504 | **keine Schreibweise** |

## 4. Entwurf: Herkunft der Armzahl als eigenes Feld

Befund: arxiv:2505.00036 (4 Spalten); ohne gedruckte Armzahl: pmc:PMC12215518, pmc:PMC12367540

Die Fallzahl je Arm bekommt dieselbe Behandlung wie `se_source`: die
Herkunft steht im Datensatz, nicht im Kopf des Lesers.

| `n_source` | Bedingung | Pooling |
|---|---|---|
| `reported` | Armzahl im Fliesstext, Zitat aus `fulltext[start:end]` | Hauptlauf |
| `table_reported` | Armzahl in einer Tabellenzeile, Kopfzeile als Zitat | Hauptlauf |
| `derived_equal_split` | nur Gesamt-N und Gruppenzahl k gedruckt, Arme als N/k angenommen | **nur Sensitivitaet** |
| `''` | nichts gedruckt | Zeile bleibt auf der Rohskala |

Regeln, die dazu gehoeren:

1. `n_source` wird beim Lesen gesetzt, nie nachtraeglich ueberschrieben.
2. `derived_equal_split` verlangt drei belegte Groessen: gedrucktes N,
   gedrucktes k und eine Zeile, die nicht widerspricht. Fehlt eine,
   bleibt die Zeile ohne Armzahl.
3. `set_study_sample` wirft `ValueError`, wenn `derived_equal_split`
   ohne `n_total` oder `k` kommt - wie heute schon bei Armzahlen ohne
   Zitat.
4. Das Pooling nimmt die abgeleiteten Arme nur, wenn der Lauf
   `sensitivitaet=True` traegt, und schreibt die Herkunft in den
   Effektzeilen-Datensatz. Kein stiller Hauptlauf.
5. Tests: Roundtrip `n_source` durch `meta_studies`; Ableitung
   `N=5198, k=4 -> 1299.5` (kein stilles Runden auf 1300); Ablehnung
   ohne k; Gate verweigert `derived_equal_split` im Hauptlauf;
   `table_reported` nur mit Kopfzeile als Zitat.
