# E23 WP1b — Unabhängige Validierung des Audits

Datum: 2026-11-27 · offline, kein Modellaufruf · E22, Gold und Scorer unverändert
· Skript `e23_validierung.py`

## 1. Auftrag

Die 436 Vollketten und 539 Armprobleme aus WP1 dürfen nicht als Wahrheit gelten.
Geprüft wird mit einem **strengeren, mechanisch anderen** Verfahren:

| Glied | Audit (WP1) | Validierung (WP1b) |
| --- | --- | --- |
| Wert | Zahl irgendwo, auch in Zitaten und Kennungen | Zahl als eigenständiges Token, Klammerzitate maskiert |
| Arm | Alias, Akronym, Nächster-Satz-Definition, Ausschluss | voller Armname oder Tokenteilmenge des Armteils, je Kandidat einzeln |
| Zeitpunkt | Token, Dokumentregel, Allokation | dito, aber nur am zitierten Ort |

Stichprobe deterministisch über `sha256("E23-V|record|field")`: 30 aus den
Vollketten, 30 aus den Armproblemen, **alle 56** Vollketten mit nicht typkorrekter
Wertposition. Insgesamt 116 Zellen, jede mit Fundstelle.

## 2. Erster Befund: das Audit zählte Zitationsnummern und Kennungen

Die Stichprobe traf Zellen, deren „Wert" eine Literaturangabe (`[4, 5, 11, 12]`) oder
eine Probandenkennung (`HC19`) war. Das Audit akzeptierte sie, weil seine
Zahlenerkennung keine Tokengrenzen verlangte. Korrigiert in `e23_audit.py`
(Zahl nur als eigenständiges Token, Klammerzitate maskiert), **vor** jeder weiteren
Auswertung:

| Kennzahl | WP1 | WP1 korrigiert |
| --- | --- | --- |
| Vollkette | 448 (30,5 %) | **436 (29,6 %)** |
| Wert fehlt im Dokument | 141 | **158** |
| Arm nicht belegbar | 538 | **539** |
| Zeitpunkt nicht bestimmbar | 344 | **338** |

Die 74 E22-Fälle bleiben vollständig enthalten. Alle Zahlen in diesem Bericht und in
WP2b beziehen sich auf den korrigierten Stand.

## 3. Validierung der Vollketten

| Urteil | Zellen | Anteil der 30 |
| --- | --- | --- |
| bestätigt (Wert, voller Armname, Zeitpunkt) | 17 | 56,7 % |
| Arm nur über Alias/Akronym belegt | 11 | 36,7 % |
| Wert an der Stelle widerlegt | 1 | 3,3 % |
| Zeitpunkt offen | 1 | 3,3 % |

95-%-Konfidenz für „streng bestätigt": 39,2 %–72,6 %.

Die 11 Alias-Fälle sind nicht falsch, aber schwächer als der Audit suggeriert: Ein
Leser bindet die Spalte über ein Akronym (`ILI`, `MTL`), nicht über den vollen
Armnamen. Wer nur volle Namen akzeptiert, kommt auf 57 %; wer Akronyme zulässt, auf
93,3 % (28 von 30).

## 4. Validierung der Armprobleme

| Urteil | Zellen | Anteil der 30 |
| --- | --- | --- |
| C bestätigt (auch unabhängig kein Arm belegbar) | 26 | 86,7 % |
| mehrdeutig (Design-Satz nennt beide Arme) | 2 | 6,7 % |
| widerlegt (Arm doch belegbar) | 2 | 6,7 % |

95-%-Konfidenz für „C bestätigt": 70,3 %–94,7 %.

Beispiel für „widerlegt": `Group II (n = 22, placebo laser group) received placebo
laser therapy.` — der Arm steht im selben Satz wie der Wert; das Audit fand ihn nicht.
Solche Fälle sind selten (2/30), zeigen aber, dass 539 eine Obergrenze der
Armprobleme ist, keine exakte Zahl.

## 5. Validierung der 56 typkritischen Zellen

| Urteil | Zellen | Anteil |
| --- | --- | --- |
| bestätigt | 37 | 66,1 % |
| Arm nur über Alias | 9 | 16,1 % |
| **kein Armbeleg, auch nicht per Alias** | **8** | **14,3 %** |
| mehrdeutig | 1 | 1,8 % |
| Zeitpunkt offen | 1 | 1,8 % |

Alle 8 ohne jeden Armbeleg stammen aus **einer** Regel: dem Ausschluss über die zweite
Wertspalte. Beispiel `yun2024:337`: Kopf `Placebo | Lixisenatide`, Zielarm
`Lixisenatide with normal renal function`. Die Spalte „Lixisenatide" ist eine
Untergruppe, der Gegenkopf „Placebo" sagt nichts über den Zielarm — die Zuordnung ist
trotzdem als Vollkette gezählt.

**Konsequenz:** Die Ausschluss-Regel ist nicht belastbar. Belastbare Vollketten:
436 − 8 = **428**. Alle 8 Ausnahmen sind in `e23_audit.jsonl` an
`arm_art = "ausschluss"` erkennbar.

## 6. Geschätzte Zuverlässigkeit des Audits

| Maß | Stichprobe | Schätzung für 436 |
| --- | --- | --- |
| streng bestätigt | 54/86 | 57,9 % (≈253 Zellen) |
| mit Alias/Akronym bestätigt | 74/86 | 91,9 % (≈400 Zellen) |
| ohne jeden Armbeleg | 8/86 | 9,3 % (≈41 Zellen) |

Die Schätzung gewichtet die 56 typkritischen Zellen mit ihrer echten Häufigkeit und
die übrigen 380 über die 30er-Stichprobe. Sie ist eine Schätzung, keine Zählung.

Damit gilt: **die Größenordnung 30 % trägt**, die genaue Zahl 436 ist auf ±5 %
unsicher, und rund 41 Vollketten beruhen auf einem Armbeleg, den ein strenger Leser
nicht nachvollziehen kann.

## 7. Grenzen

* Keine zweite Person. „Unabhängig" heißt hier: anderer Codepfad, strengere Regel,
  keine geteilte Heuristik — nicht Vier-Augen-Prinzip.
* Dieselben Dokumente, dieselben Goldzellen; ein Fehler im Gold wird von beiden
  Verfahren gleich gesehen.
* 30 Zellen je Gruppe sind klein; die Konfidenzintervalle sind entsprechend breit
  und im Bericht angegeben.
* Der Gegencheck bestätigt oder bestreitet die *Belegbarkeit*, nicht die Richtigkeit
  des Goldwerts.

## 8. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_validierung.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_validierung.py --pruefen
```

`e23_validierung_pruefung.json`: 5 von 5 bestanden (Stichprobe vollständig, alle 56
typkritischen enthalten, jedes Urteil gesetzt, keine CJK, Audit-Hash unverändert).

| Datei | SHA256 |
| --- | --- |
| `e23_validierung.py` | siehe `e23_validierung_pruefung.json` (`bestanden: true`) |
| `e23_validierung.jsonl` | 116 Zeilen, eine je geprüfter Zelle, mit Fundstelle |
| `e23_audit.jsonl` (korrigiert) | `90140fab55a907952a4d519b6bb6b1a83337b1b538a32eb0e6af1ddc39ddb487` |
