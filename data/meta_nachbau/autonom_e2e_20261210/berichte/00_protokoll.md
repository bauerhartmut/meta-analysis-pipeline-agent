# Protokoll (vor der ersten Zahl)

## Frage (PICO)

**Forschungsfrage.** Prophylaktisches Ondansetron gegen Placebo zur Prevention von postoperativer Uebelkeit und Erbrechen (PONV) bei Erwachsenen nach Operationen

| Element | Festlegung |
|---|---|
| Population | Erwachsene nach Operationen (adults undergoing surgery) |
| Intervention | Ondansetron |
| Comparison | Placebo (placebo) |
| Outcome | Inzidenz von PONV (postoperative nausea and vomiting) |

## Einschlusskriterien

- randomisierte kontrollierte Studie (einzeln oder geclustert) mit Parallelgruppen,
- Vergleich der Intervention gegen die genannte Kontrolle,
- beide Armzahlen und beide Ereigniszahlen des Outcomes im Volltext gedruckt,
- Volltext frei zugaenglich (Europe PMC, Open Access).

## Ausschlusskriterien

- keine Randomisierung oder Crossover ohne auswertbare erste Periode,
- kein freier Volltext,
- Outcome nicht als Ereignis pro Arm gedruckt (nur Mittelwerte, nur Prozentangaben ohne Nenner, nur Grafiken),
- Intervention nur als Kointervention ohne eigenen Arm.

## Primaeres Outcome

Dichotomer Endpunkt pro Arm: Inzidenz von PONV (postoperative nausea and vomiting). Gepoolt wird der standardisierte Mittelwertsunterschied (Hedges' g) der 2x2-Konversion aus `meta/convert.py`; als zweite, deskriptive Skala wird ln(OR) mit derselben 2x2-Tafel berichtet.

## Suchstring (vor dem Screening festgelegt)

```
OPEN_ACCESS:Y AND HAS_FT:Y AND PUB_TYPE:"Randomized Controlled Trial" AND TITLE_ABS:(adult* OR patient*) AND TITLE_ABS:(surgery OR surgical OR postoperative OR "post-operative") AND TITLE_ABS:ondansetron AND TITLE_ABS:placebo AND TITLE_ABS:("postoperative nausea and vomiting" OR PONV OR "nausea and vomiting")
```

## Geplante Zaehlungen

Gefunden (Europe PMC), gescreent (Titel/Abstract), ausgeschlossen mit Grund, im Volltext geprueft, eingeschlossen, davon poolbar, gepoolt. Random-Effects-Modell mit REML-Schaetzer, Hartung-Knapp-Sidak-Intervall, I^2, tau^2, Q, Egger-Test und Leave-one-out.
