# Vorregistrierung: Yun-662 auf den lokalen Volltexten

Stand: 2026-12-07, vor dem Netzlauf. Diese Datei legt Menge, Routing,
Ausschlussregel, Eingabe und Vergleichsbasis fest. Kein Modellaufruf war an
ihrer Entstehung beteiligt.

## Korpus und Abweichungen zur Annahme

Die 120 Volltexte liegen in `public_benchmark/raw_data/yun_volltexte_20261121/`
(120 XML, 120 Markdown v1, 120 Markdown v2). Drei Zahlen der Vorlage sind
korrigiert:

| Annahme | Befund | Beleg |
| --- | --- | --- |
| 682 `<table-wrap>` | **388** Elemente; 682 = 388 `<table-wrap>` + 292 `<table-wrap-foot>` + 2 `<table-wrap-group>` (Substring-Zähler) | `72_yun_volltexte_inventur.py`, `lxml`-Zählung |
| 660 JATS + 2 Markdown | **654 JATS + 8 Markdown**; `PMC5079604` trägt acht Records (`yun2024:167`–`174`) | `73_yun662_volltext_set.py` |
| 95,1 % Gold im 14k-Input | **88,1 %** (2.431/2.759); im vollen Material 92,6 % (2.555/2.759). Die 95,1 % werden nicht erreicht: 124 Zellen stehen im Material, fallen aber aus dem 14k-Input; 204 stehen in keinem Material. | `73`, Abschnitt Abdeckung |

Von den 388 `<table-wrap>` enthalten **329** eine parsebare `<table>`; **59**
sind nur Bild oder leer (115 mit `graphic`). Die 120 XML haben 119 `<body>`;
`PMC5079604.xml` hat keinen, deshalb laufen seine acht Records über die
20k-Markdown-Quelle.

## Ausschlussregel (deterministisch, ohne Modell)

- `ohne_gold`: keine Goldzelle (31 Records).
- `ohne_text`: Dokument fehlt oder ist leer (0).
- `ohne_beleg`: **keine** Goldzelle in exakter Form im gerouteten Material
  (Markdown v2 plus die Texte aller geparsten JATS-Tabellen; für
  `PMC5079604` die 20k-Quelle). Das sind **6**: `yun2024:8`, `9`, `362`,
  `514`, `515`, `624`.

**699 − 31 − 6 = 662 bewertbare Records**, 2.759 Goldzellen. Keine
Zellausschlüsse.

## Eingabe und Routing

- 654 Records: `jats_eingabe.baue_eingabe` mit den Tabellen aus
  `jats_tabellen.tabellen_aus_xml`; Text aus Markdown v2.
- 8 Records: `baue_eingabe` mit leerer Tabellenliste, Text aus
  `yun_llm_meta_analysis/.../PMC5079604.md`.
- Budget 14.000 Zeichen, interner Puffer 256 (Blocktitel und Tabellenköpfe).
- Ziel-Felder aus dem Gold, Belegpflicht `52_ab_lauf.BELEG`,
  `source_table_id` ist eine Tabellen-ID oder `"text"`.

**Abdeckung im fertigen Input:** 2.431 von 2.759 Goldzellen (88,1 %), davon
1.768 in den ausgewählten Tabellen. Im vollen Material: 2.555 (92,6 %).
**Deckel:** Mehr als 92,6 % sind mit diesem Material nicht möglich; 204 der
2.759 Goldzellen stehen in keinem XML/Markdown, und 59 `<table-wrap>` sind nur
Bild oder leer (115 mit `graphic`). Die 95,1 % wären erst mit PDF/OCR oder
einem Gold-Audit erreichbar, nicht durch eine andere 14k-Auswahl.

Dieselbe Rechnung mit der alten Abstract-Eingabe auf denselben 662 Records:
**2.338 (84,7 %)**. Der Volltext-Input gewinnt **93 Zellen**, das Material
**217 Zellen**. Die 645er-Basis (2.484/2.719, 91,4 %) ist eine andere Menge
und steht nur als historischer Bezug daneben.

## Trockenlauf

`74_yun662_lauf.py` baut alle 662 Prompts ohne Netz: Zielfelder 662/662,
Felder wie Manifest 662/662, Belegblock 662/662 (die Belegpflicht je Zelle prueft `73` am Material), Tabellenquelle **534/534** (nur die 534 Records mit
ausgewählten Tabellen), Eingabe/Tabellen wie Manifest 662/662, Budget 662/662, Promptlimit 662/662; Eingabe 3.666–13.854, Prompt
5.259–15.735 (Median 15.410). Es gibt in `74` keinen HTTP-Aufruf.

## V2-Vergleichsbasis

`75_yun662_v2_baseline.py` bewertet die eingefrorenen V2-Antworten
(`glm_volltext699_v2_20261121`) auf genau diesen 662 Records mit demselben
Scorer und dem Volltext-Material:

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 662er-Set | 662 | 2.023 | 360 | 736 | 0,8489 | 0,7332 | 0,7869 |
| 657er-Set (alt) | 657 | 2.017 | 360 | 732 | 0,8485 | 0,7337 | 0,7870 |

Modell-Recall 0,7980 (2.023/2.535), 18 technische Ausfälle. Die 5 wieder
aufgenommenen Records liefern 6 TP und 4 FN; die F1 bleibt praktisch gleich.

## Nachtrag: zellschonende Variante

Die Variante und ihre Vorregistrierung stehen in
`yun662_variante_vorregistrierung.md`; das Basis-Set bleibt unveraendert.

## Was ausdrücklich nicht passiert

- Kein Netzlauf in diesem Schritt; `74` enthält keinen HTTP-Aufruf.
- Keine Änderung an Gold, Scorer, Split oder der eingefrorenen
  `jats_eingabe`-Auswahl. Eine bessere Input-Auswahl wäre eine neue,
  separat vorzuregistrierende Variante.
- Keine Hochrechnung der 662 auf die 699.
- Kein Vergleich der 0,7869 mit dem 88er-Lauf (0,9548): anderer Korpus und
  anderer Prompt.
