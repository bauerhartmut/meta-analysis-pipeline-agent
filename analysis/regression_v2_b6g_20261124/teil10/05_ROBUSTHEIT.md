# Teil 10 – 05 Robustheitsanalyse (Dev379, kein Generalisierungsnachweis)

## Kategorien (1471 Goldzellen)

- A 141 (V2-TP 138, B6-TP 138), B 1051 (V2-TP 891), C 5 (B6-TP 3), D 73 (V2-TP 57, B6-TP 6), E 201.
- Quelle: `02_KATEGORIEN.csv`.

## Je Feld

- group_size n 728, V2-TP 565, B6-TP 132. Traegt fast alle B6-Treffer, aber auch fast alle B6-FP-Risiken (Teil 3/8 bestaetigt).
- events n 142, V2-TP 94, B6-TP 2.
- mean n 327, V2-TP 229, B6-TP 7.
- standard_deviation n 274, V2-TP 198, B6-TP 6.
- C-Gewinne: 3x group_size, 0x events/mean/SD-korrekt. D-Gewinne: 6x group_size.
- Kein Feld zeigt einen breiten B6-Vorteil bei mean/SD/events. Selektiver Hybrid auf mean/SD/events haette auf Dev379 null Oracle-Gewinn ausserhalb group_size.

## Je Arm

- intervention n 735, V2-TP 549, B6-TP 65.
- comparator n 736, V2-TP 537, B6-TP 82.
- Keine Arm-Dominanz, die eine Regel rechtfertigt.

## Je Record

- Records gesamt 379.
- Mit mindestens 1 B6-Mehrtreffer (C, B6-richtig): 3 Records (`yun2024:487`, `yun2024:489`, `yun2024:638`).
- Mit mindestens 1 A1-Risiko (C, B6-falsch): 2 Records (`yun2024:345`, `yun2024:83`).
- Mit mindestens 1 B1-Risiko (D, V2-richtig/B6-falsch): 35 Records.
- Oracle-Gesamtgewinn 9 TP konzentriert auf 6 Records: 487, 489, 638, 346, 347, 99. Das sind 1,6 % der Records.
- Umgekehrt wuerde B1-Vorrang 35 Records (9,2 %) verschlechtern.

## Konzentration

- Nutzen extrem konzentriert, Schaden breit gestreut. Keine stabile Basis fuer eine deterministische Regel.
- E-Klasse 201 Zellen (beide liefern nichts) bleibt durch B6 unberuehrt.

## Konfidenzintervalle

- Nicht berechnet. Begruendung: bei 9 Oracle-TP waere ein Zell-Bootstrap irrefuehrend (Dokumentabhaengigkeit), Record-Bootstrap wuerde die Konzentration nur bestaetigen. Als nicht geprueft dokumentiert.
