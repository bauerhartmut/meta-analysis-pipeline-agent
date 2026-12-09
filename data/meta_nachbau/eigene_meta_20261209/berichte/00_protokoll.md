# Protokoll (vor der Extraktion)

## Frage (PICO)

- **Population:** Patientinnen und Patienten jeden Alters unter systemischer
  Antibiotikatherapie (ambulant oder stationaer).
- **Intervention:** orale oder enterale Probiotika (Einzel- oder
  Mehrstammspezies, inklusive Saccharomyces boulardii) zusaetzlich zur
  Antibiotikatherapie.
- **Comparison:** Placebo, keine Probiotikagabe oder uebliche Versorgung ohne
  Probiotikum.
- **Outcome:** Inzidenz einer Antibiotika-assoziierten Diarrhoe (AAD) nach der
  Definition der jeweiligen Primaerstudie, dichotom (Ereignis ja/nein).

## Einschlusskriterien

- randomisierte kontrollierte Studie (einzeln oder geclustert) mit
  Parallelgruppen,
- Vergleich Probiotikum gegen Placebo/keine Gabe,
- beide Armzahlen und beide Ereigniszahlen im Volltext gedruckt,
- Volltext frei zugaenglich (Europe PMC, Open Access).

## Ausschlusskriterien

- keine Randomisierung oder Crossover ohne auswertbare erste Periode,
- kein freier Volltext,
- Outcome nicht als Ereignis pro Arm gedruckt (nur Mittelwerte, nur
  Prozentangaben ohne Nenner, nur Grafiken),
- Probiotikum nur als Kointervention ohne eigenen Arm.

## Primaeres Outcome

Inzidenz der Antibiotika-assoziierten Diarrhoe, dichotom pro Arm. Gepoolt wird
der standardisierte Mittelwertsunterschied (Hedges' g) der 2x2-Konversion aus
`meta/convert.py`; als zweite, deskriptive Skala wird ln(OR) mit derselben
2x2-Tafel berichtet.

## Geplante Zaehlungen

Gefunden (Europe PMC), gescreent (Titel/Abstract), ausgeschlossen mit Grund,
im Volltext geprueft, eingeschlossen (k = 6..8), davon poolbar, gepoolt.
Random-Effects-Modell mit REML-Schaetzer, Hartung-Knapp-Sidak-Intervall,
I^2, tau^2, Q, Egger-Test und Leave-one-out.
