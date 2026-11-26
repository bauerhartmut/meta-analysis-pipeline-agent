# V2-Fehlerattribution auf Dev379 (Experiment 6)

Read-only bis auf das JSON-Artefakt; keine Modellaufrufe, keine Annotationen,
keine Aenderung an Gold, Scorer, Schema, Predictions oder Regeln. Keine neuen
Synonyme, kein Mapping. Bewertung mit `metriken_20261121.bewerte` (Import),
modus feld_arm, end_to_end, TOLERANZ 1e-6. Selbsttest mit 9 Faellen.
Bilanz exakt reproduziert: **TP 1086, FP 261, FN 385**.

## Frage

Welche der 261 FP entstehen durch systematische, korrigierbare Fehler von V2 -
und welche sind Folgen der Gold-Annotation oder des Matchings? Die fuenf
angefragten Kategorien: Extraktionsfehler, Zuordnungsfehler,
Interpretationsfehler, Gold-/Matching-Artefakt, nicht korrigierbar.

## Methode und bewusste Abgrenzung

Die Attribution nutzt ausschliesslich exakte Wertvergleiche:

1. Steht der vorhergesagte Wert im Dokument (Tabellenzelle oder Markdown)?
2. Steht der Goldwert derselben Adresse im Dokument?
3. Steht der vorhergesagte Wert an einer anderen Goldadresse desselben
   Records?
4. Stehen beide Werte in derselben Tabelle - und dort in derselben Spalte
   (andere Zeile) oder in verschiedenen Spalten?
5. Unterscheiden sich beide nur um einen Skalenfaktor (100, 0,01, 1000, ...)?

Es gibt **keine** Zeitpunkt-, Arm-, Outcome- oder Synonymregel. Die
Zellposition (Tabelle, Zeile, Spalte) ist nur fuer die Nachanalyse der
same-table-Faelle erhoben worden. Damit ist die Attribution unabhaengig von
der in Experiment 5 widerlegten Evidenzklassifikation.

**Signalgüte zuerst.** Die TP-Kontrolle zeigt, warum blosse Existenz im
Dokument nichts taugt: 1054 von 1086 TP-Werten (97,1 %) stehen im Dokument,
853 (78,5 %) sogar in einer Tabelle. Ein Dokument enthaelt hunderte Zahlen
(Alter, p-Werte, Stichprobengroessen). Deshalb stuetzen sich die Klassen auf
Adressnaehe (gleiche Tabelle, gleiche Spalte, Goldadresse), nicht auf
"irgendwo vorhanden". Der Anteil der Vorhersagewerte im Dokument ist bei FP
mit 256/261 (98,1 %) praktisch identisch zu TP - das Signal trennt nicht.

## Ergebnis: 261 FP

| Klasse | FP | Anteil | Bedeutung |
| --- | --- | --- | --- |
| `interpretationsfehler` | 90 | 34,5 % | beide Werte im Dokument; falsche Auswahl |
| `gold_matching_artefakt` | 99 | 37,9 % | Gold-Key fehlt oder Goldwert nicht in der Quelle |
| `nicht_entscheidbar` | 55 | 21,1 % | beide Werte irgendwo, kein gemeinsamer Tabellenbezug |
| `zuordnungsfehler` | 12 | 4,6 % | Wert ist ein Goldwert, aber an anderer Adresse |
| `nicht_korrigierbar` | 5 | 1,9 % | weder Vorhersage- noch Goldwert im Dokument |
| `extraktionsfehler` | **0** | 0 % | Vorhersagewert fehlt im Dokument, Goldwert vorhanden |

Aufschluesselung der 90 `interpretationsfehler`:

| Grund | FP | Lesart |
| --- | --- | --- |
| `gleiche_spalte_andere_zeile` | 55 | Zeilenauswahl bei gleicher Messung (Zeitpunkt/Population/Subgruppe) |
| `andere_spalte_arm_oder_statistik` | 27 | Spaltenauswahl (Arm, Statistik, Gruppe) |
| `rundungsnah` (< 1 % Abweichung) | 8 | Praezisions-/Rundungsdifferenz |

Nach FP-Typ:

| FP-Typ | n | Attribution |
| --- | --- | --- |
| `fp_wert` | 181 | 87 Interpretation (54 Zeile, 25 Spalte, 8 Rundung), 55 nicht entscheidbar, 23 Goldwert nicht im Dokument, 11 Zuordnung, 5 nicht korrigierbar |
| `fp_fremdschluessel` | 76 | 76 × `gold_matching_artefakt` (Gold-Key existiert nicht) |
| `fp_dublette` | 4 | 3 Interpretation, 1 Zuordnung |

## Die fünf Kategorien, beantwortet

**1. Extraktionsfehler: 0 nachweisbar.** 256 von 261 Vorhersagewerten
(98,1 %) stehen im Dokument, 167 (64,0 %) in Tabellen. V2 erfindet in diesen
FP keine Zahlen. Der Fehler liegt fast immer in der Auswahl einer vorhandenen
Zahl, nicht in ihrer Erzeugung. (Die 5 Ausnahmen haben auch keinen Goldwert
im Dokument und sind deshalb `nicht_korrigierbar`, nicht als
Extraktionsfehler belegbar.)

**2. Zuordnungsfehler: 12 Zellen (4,6 %), kein systemisches Problem.**
11 `fp_wert` + 1 `fp_dublette`, alle als Armvertauschung (gleiche Feldbasis,
anderer Arm). Nur zwei vollstaendige Tauschpaare - yun2024:113 und
yun2024:115, jeweils `group_size` 459/456 gegeneinander. Das sind netto
+4 TP. Die uebrigen 8 sind einseitige Vertauschungen, bei denen das
Gegenstueck bereits TP ist; ein Tausch waere dort netto null.

Die TP-Kontrolle entwertet das Signal zusaetzlich: 198 von 1086 TP-Werten
(18,2 %) stehen ebenfalls an einer anderen Goldadresse - meist Trivialwerte
(0, 1, 100). Adresskollision allein ist kein FP-Merkmal; nur die
nicht-trivialen Armvertauschungen zaehlen, und davon gibt es 12.

**3. Interpretationsfehler: 90 (34,5 %) - der groesste zuordenbare Block.**
Davon 55 Zellen in **derselben Spalte, aber einer anderen Zeile**. Belegt an
yun2024:110: Vorhersage 2,42 steht in Zeile 8, Gold 2,50 in Zeile 12/13 -
jeweils Spalte 6 der Tabelle mit Caption "Estimated marginal means at
baseline and 1- and 4-month follow-ups". Das ist eine Zeilenauswahl in einer
Tabelle mit mehreren Messzeitpunkten. Die Deutung "falscher Zeitpunkt" ist
plausibel, aber **nicht bewiesen**: 0 der 55 hat ein unabhaengiges Target aus
dem Outcome-Titel (Titel wie "High-energy snack intake" nennen keinen
Zeitpunkt). Es kann auch eine Populationszeile (ITT vs. Per-Protocol) oder
eine Subgruppe sein. 27 weitere Zellen stehen in einer anderen Spalte
(Arm/Statistik/Gruppe). 8 weichen um weniger als 1 % vom Goldwert ab
(456 vs. 459 = 0,65 %) - das ist eher Rundung/Praezision als ein
Verstaendnisfehler. Der Fall 2,42 vs. 2,50 (3,2 %) zaehlt dagegen zur
Zeilenauswahl.

**4. Gold-/Matching-Artefakt: 99 (37,9 %).** Zwei verschiedene Ursachen:
- **76 Fremdschluessel**: Der Gold-Key existiert nicht. Diese Zellen sind
  strukturell nicht bewertbar; 45 davon stehen in Tabellen, 56 haben
  Tabellenkontext. Ob es Ueberextraktion oder unvollstaendiges Gold ist,
  laesst sich mit den vorhandenen Daten nicht entscheiden.
- **23 `fp_wert`**: Der Record hat **keine maschinenlesbare Tabelle**
  (alle 23 sind `not_comparable`), der Vorhersagewert steht im Fliesstext,
  der Goldwert nirgends. Das ist eine Frage der Quellenabdeckung (Tabelle als
  Bild, anderer Publikationsteil) - **kein Beleg dafuer, dass das Gold falsch
  ist**.

**5. Nicht korrigierbar: 5 + 55.** Fuenf Zellen haben weder Vorhersage- noch
Goldwert im Dokument (z. B. yun2024:151, defektes Outcome). Weitere 55 sind
`nicht_entscheidbar`: beide Werte stehen irgendwo im Dokument, aber ohne
gemeinsame Tabelle und ohne Adressbezug. Mehrdeutige Faelle bleiben
mehrdeutig.

## Konzentration

114 Records tragen mindestens eine FP. Die 55 Zeilenfaelle kommen aus nur
31 Records und **14 Dokumenten** - also wenige Studien mit vielen Zellen.
Spitzenreiter: yun2024:643, 685, 686 mit je 6 FP. Die Fehler sind damit
teilweise studienspezifisch, nicht zellunabhaengig zufaellig.

## Was waere korrigierbar (Obergrenzen, keine erreichten Werte)

Hypothetisch, wenn eine Klasse vollstaendig behoben wuerde (TP +n, FP -n,
FN -n):

| Szenario | Zellen | P | R | F1 |
| --- | --- | --- | --- | --- |
| V2-Stand | - | 0,8062 | 0,7383 | **0,7708** |
| alle Zeilenfaelle (gleiche Spalte) | 55 | 0,8471 | 0,7757 | 0,8098 |
| alle Interpretationsfehler | 90 | 0,8731 | 0,7995 | 0,8346 |
| alle zuordenbaren Klassen | 102 | 0,8820 | 0,8076 | 0,8432 |

Das sind **Obergrenzen, keine Prognosen**. Experiment 5 hat gezeigt, dass kein
Post-hoc-Regelwerk diese Zellen identifiziert: dieselben Evidenzklassen
treffen 410 bzw. 41 korrekte TP. Die Tabelle sagt nur, wie viel auf dem Spiel
steht, nicht dass der Harness es heben kann.

## Grenzen

1. Dokumentexistenz ist ein schwaches Signal (97 % Basisrate bei TP); alle
   Klassen mit "beide belegt" sind deshalb vorsichtig formuliert.
2. "Gleiche Spalte, andere Zeile" belegt die Zeilenauswahl, nicht den Grund.
   Zeitpunkt, Population, Subgruppe und Statistik sind ohne Target nicht
   trennbar.
3. Der Dokumentindex umfasst XML-Tabellenzellen und Markdown; Werte in
   Abbildungen oder Scans fehlen und erscheinen als "nicht im Dokument".
4. Die 23 "Goldwert nicht im Dokument" sind alle Records ohne Tabelle; das
   ist ein Abdeckungs-, kein Gold-Fehlerbefund.
5. Die Tauschpaar-Logik ist konservativ: nur beidseitig vollstaendige Paare
   zaehlen als netto korrigierbar.
6. Keine Aussage ueber den Test-Split; alles auf Dev379.

## Empfehlung

Der groesste zuordenbare Block ist die Zeilenauswahl in Tabellen mit mehreren
Messzeitpunkten (55 Zellen aus 14 Dokumenten). Bevor irgendetwas an V2
geaendert wird, sollte Experiment 7 genau diese Machbarkeit pruefen: Kann ein
Mensch aus Outcome-Titel plus Tabellenkopf/Caption den Gold-Zeitpunkt
reproduzierbar bestimmen - ohne den Goldwert zu sehen, mit zwei unabhaengigen
Lesern? Falls ja, ist eine gezielte V2-Aenderung nur fuer Records mit
explizitem Zeitpunkt im Tabellenkopf sinnvoll (Dev-Vergleich, dann
unangetasteter Testbestand). Falls nein, ist die Zeitpunktrichtung endgueltig
zu schliessen und V2 als Leistungsstand festzuhalten.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_19_fehlerattribution.py
```

Artefakt: `v22p_19_fehlerattribution.json` (FP-Zeilen mit Signalen,
TP-Kontrolle, Beispiele), SHA-256
`50ea5e810c0f3d276321b09ce69cc098f4ac7fc69d06407ca04dc97f69033f4f`.
