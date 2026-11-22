# PMC3648394: die 12 verbleibenden Armplatz-Verwerfungen (6/5/2/0)

Offline, ohne Netzlauf, auf den gespeicherten Holdout-Antworten. Rohdaten:
`analyse.json` (alle Gruppengroessen-Kandidaten von `yun2024:550` mit Beleg,
Zeilenschild und Befund).

## Was die Tabelle ist

`PMC3648394_table_01` ist eine **zusammengefasste Baseline-Tabelle**. Der
Parser legt die mehrzeiligen Kopfzeilen in je einen Kopfstring pro Spalte:

```
Characteristic / Age (y) / Women:Men / Body weight (kg) / ...
Total cohort (n = 37) / 38 ± 12 / 30:7 / 68.6 ± 11.8 / ...
Yoga group (n = 18) / 37 ± 12 / 14:4 / 68.1 ± 10.7 / ...
Control group (n = 19) / 39 ± 13 / 16:3 / 69.1 ± 13.0 / ...
```

Die Koerperzeilen sind Berufsgruppen der Studienteilnehmer:

| Zeilenschild | Total | Yoga | Control |
|---|---:|---:|---:|
| Administrative staff | 13 | 7 | **6** |
| Technical support | 10 | 4 | 6 |
| Post-graduate student | 8 | 3 | **5** |
| Academic staff | 5 | 3 | **2** |
| Research staff | 1 | 1 | **0** |

`table_candidates` liest `n = 19` aus dem Kopf und haelt **jede** Zahl dieser
Spalte fuer eine Gruppengroesse. So entstehen die Kandidaten 6, 5, 2 und 0
(und auf der Interventionsseite 7, 4, 3, 1). Es sind
Berufsgruppen-Haeufigkeiten, keine Armgroessen.

## Warum die Armplatzpruefung sie verwirft

- Der Vergleichsarm ("Control") ist ueber die Prosa-Bindung `control = 19`
  gebunden. 6, 2 und 0 passen nicht → `widerspruch`.
- 5 trifft zufaellig die Prosa-Bindung `hypertension = 5` (Komorbiditaeten-
  Liste) → `dritter_arm`.
- Die Interventionsseite bleibt `stumm`, weil "10-week yoga program" nicht
  eindeutig auf ein Schild aufloest (zwei Yoga-Bindungen, Gleichstand). Ihre
  Kandidaten 7/4/3/1 werden von der Baselinepruefung abgefangen.

Alle 12 Verwerfungen sind also **sachlich richtig**: die Zahlen sind keine
Gruppengroessen, und die echte Vergleichsgroesse 19 steht im Kopf.

## Was sie messen – und was nicht

| Pfad | Holdout TP | FP |
|---|---:|---:|
| nur Endpunktpruefung | 197 | 107 |
| Endpunkt + Armplatz | 197 | 107 |

Die Armplatzpruefung aendert auf dem Holdout **keinen einzigen** TP/FP. Grund:
Ohne einen gueltigen 19er-Kandidaten bleibt das Feld `comparator_group_size`
mehrdeutig und wird nie `FOUND` – die vier Stoerzahlen sind damit auch ohne
Armpruefung keine FP. Die 12 Verwerfungen sind korrekt, aber sie schuetzen
keine Precision; der eigentliche Fehler sitzt eine Stufe frueher.

## Wo der Fehler sitzt

`classify_column_kind(header, row_label)` entscheidet anhand des Kopfes
("n = 19") fuer `group_size`, obwohl die Zeile eine Baseline-Eigenschaft ist
("• Administrative staff"). Ein Gruppen-Zaehler steht aber nur in einer
N-Zeile ("N", "Patients") oder in der ersten Zahl der Spalte – nicht in jeder
Berufszeile derselben zusammengefassten Tabelle.

**Nicht umgesetzt** (waere eine Verhaltensaenderung der Tabellenheuristik):
`group_size` nur zulassen, wenn das Zeilenschild eine N-Zeile ist bzw. die
Zelle die Groesse selbst traegt. Wirkung waere hier nur eine ehrlichere
Kandidatenliste (12 Kandidaten weniger), keine Metrikaenderung – genau weil
das Feld ohnehin mehrdeutig bleibt. Fuer die naechste Runde ist das der
sauberere Hebel als eine weitere Verschaerfung der Armplatzpruefung.
