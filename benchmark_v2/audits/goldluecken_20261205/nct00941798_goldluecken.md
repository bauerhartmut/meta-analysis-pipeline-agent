# NCT00941798: zwei potenzielle Goldluecken (offen, nicht bereinigt)

Status: **offen**. Die beiden Zellen bleiben als FP gezaehlt. Es wird nichts
entfernt, nichts ergaenzt, kein Gold geaendert.

## Befund

Zwei Vorhersagen des Records `bmv2:10531c24f730f552`
(Outcome: Time to First Serious Asthma Exacerbation, Zeitpunkt: Up to 21 months)
treffen keine Goldzelle:

| Feld | Arm | vorhergesagt |
| --- | --- | ---: |
| `intervention_events` | intervention | 2 |
| `comparator_events` | comparator | 6 |

Das Gold dieses Records enthaelt nur die Fallzahlen (749 / 759), **kein**
`events`-Feld.

## Druckbeleg

Die Zahlen stehen in Tabelle 2, also in der Tabelle, die das Gold-Outcome
benennt:

```
[Table 2] Time to first serious exacerbation — summary statistical and Cox regression analysis
QMF149(n=749) | MF(n=759)
Patients with serious asthma exacerbation | 2 (0.3%) | 6 (0.8%)
```

## Warum das eine Goldfrage ist

Dieselben Zahlen sind im Gold eines **anderen** Records derselben Studie
enthalten: `bmv2:45f838d6ea5821ab`, Outcome
„Cumulative Incidence of the First Serious Asthma Exacerbation Resulting in
Hospitalization, Intubation or Death“, Zeitpunkt „up to 21 months“, dort
`intervention_events` = 2 und `comparator_events` = 6.

Zwei Lesarten sind moeglich und keine ist mechanisch entscheidbar:

1. **Goldluecke:** der Record „Time to first“ muesste die Ereigniszahlen aus
   Tabelle 2 tragen; sie fehlen. Dann sind die zwei FP eigentlich Treffer.
2. **Doppelzaehlung vermieden:** die Ereignisse gehoeren nur zum Inzidenz-Record;
   der „Time to first“-Record ist bewusst ohne Ereignisse definiert. Dann sind
   die zwei FP korrekt.

## Konsequenz, falls Lesart 1 gilt

Nur zur Orientierung, **nicht angewendet**: Goldzellen 810 → 812, TP 341 → 343,
FP 85 → 83, Precision 0,8005 → 0,8051. Das waere eine neue Goldversion mit
eigenem Hash, kein Nachtrag im kanonischen Snapshot.

## Warum das nicht im 38er-Paket beantwortet wird

`adjudikation_38/paket.md` enthaelt nur den Record `bmv2:10531c24f730f552`, und
dort ist als Beleg die Zeile „Follow-up time, median months“ zitiert — also
gerade nicht die Ereigniszeile. Der Vergleichs-Record `bmv2:45f838d6ea5821ab`
fehlt im Paket ganz. Die Frage waere damit nicht beurteilbar; sie braucht eine
eigene Vorlage.

## Bogen (separat, zwei Fragen)

| Frage | Antwort |
| --- | --- |
| Soll der Record „Time to first“ die Ereignisse 2 / 6 aus Tabelle 2 tragen? | ja / nein |
| Falls ja: gehoeren sie zusaetzlich zum Inzidenz-Record, oder nur dorthin? | beide / nur Inzidenz |
| Begruendung und Publikationsstelle | |
| Kennung der pruefenden Person | |

Diese zwei Fragen stehen **ausserhalb** der 38er-Nummerierung, damit deren
Zaehlung unveraendert bleibt. Bis zur Antwort bleibt es bei 85 FP mit dem
Hinweis, dass zwei davon offene Goldfragen sind.
