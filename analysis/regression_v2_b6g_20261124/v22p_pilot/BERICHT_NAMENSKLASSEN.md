# Namensklassen der Armbezeichnungen und Fallzahlen-Abgleich

Reine Diagnose: kein Modellaufruf, keine Synonyme, keine Zuordnung.
Basis: `v22p_11_armdiagnose.json`.

## 1. Fallzahlen-Abgleich (die 19 und die 16)

Die Zählung im vorigen Bericht war nicht falsch, aber unvollständig abgebildet:
vier Fälle sind **Orientierung korrekt, Arm aber nicht wörtlich** und tauchten
weder unter „Orientierung korrekt" noch unter „Orientierung unbekannt" auf.

| | Arm wörtlich | Arm nicht wörtlich | Summe |
| --- | --- | --- | --- |
| Orientierung korrekt | 3 | **4** | 7 |
| Orientierung falsch | 0 | 0 | 0 |
| Orientierung unbekannt | 1 | 12 | 13 |
| **Summe** | **4** | **16** | **20** |

Damit: 3 fehlerfreie + 4 reine Namensfälle + 1 unbekannt-mit-Namen +
12 beide = 20. Und 3 + 13 = 16 Orientierungsfälle plus die 4 korrekt-erkannten
Namensfälle = 20. Die Lücke war das Feld „korrekt erkannt, aber ohne Namen".

## 2. Namensklassen

| Klasse | Anzahl | Definition |
| --- | --- | --- |
| **generisch** | **8** | Control, Placebo, Usual care, No supplement … |
| **arm_spezifisch** | **4** | Vitamin D supplementation, Basic, Plus, Arm A … |
| **komponente** | **8** | Interventionsbestandteile („Individual cognition and self-regulation processes", „Intervention + targeting environmental-level factors") |
| mehrdeutig | 0 | kein Muster greift eindeutig |
| **Summe** | **20** | |

Anteil generisch: 40 %. Die Klassifikation ist selbst regelbasiert und damit
fehleranfällig; die Regeln stehen im Skript, jeder Fall ist unten mit Original-
und Tabellenbezeichnung dokumentiert.

## 3. Einzelfälle

| Record | Arm | Record-Bezeichnung | Tabellenarme | Klasse |
| --- | --- | --- | --- | --- |
| yun2024:110 | comparator | Control | Z7: Control, Z11: Control | generisch |
| yun2024:110 | intervention | Individual cognition and self-regulation processes intervention | Z3: Basic, Z4: Plus … | komponente |
| yun2024:111 | comparator | Control | Z7: Control, Z11: Control | generisch |
| yun2024:111 | intervention | Intervention + targeting environmental-level factors | Z3: Basic, Z4: Plus | komponente |
| yun2024:112 | comparator | Control | Z7: Control, Z11: Control | generisch |
| yun2024:112 | intervention | Intervention + targeting environmental-level factors | Z3: Basic, Z4: Plus | komponente |
| yun2024:113 | comparator | Individual cognition and self-regulation … | Z3: Basic, Z4: Plus | komponente |
| yun2024:113 | intervention | Intervention + targeting environmental-level factors | Z3: Basic, Z4: Plus | komponente |
| yun2024:114 | intervention | Intervention + targeting environmental-level factors | Z3: Basic, Z4: Plus | komponente |
| yun2024:115 | comparator | Individual cognition and self-regulation … | S1: Placebo (40), S4: Vitamin D (40) | komponente |
| yun2024:115 | intervention | Intervention + targeting environmental-level factors | S1: Placebo (40), S4: Vitamin D (40) | komponente |
| yun2024:202 | comparator | Control | S1: Placebo (40), S4: Vitamin D (40) | generisch |
| yun2024:202 | intervention | Vitamin D supplementation | S4: Vitamin D (40) | arm_spezifisch |
| yun2024:203 | comparator | Control | S1: Placebo (40) | generisch |
| yun2024:203 | intervention | Vitamin D supplementation | S4: Vitamin D (40) | arm_spezifisch |
| yun2024:205 | comparator | Control | S1: Placebo (40) | generisch |
| yun2024:205 | intervention | Vitamin D supplementation | S4: Vitamin D (40) | arm_spezifisch |
| yun2024:206 | comparator | Control | S1: Placebo (40) | generisch |
| yun2024:207 | comparator | Control | S1: Placebo (40) | generisch |
| yun2024:207 | intervention | Vitamin D supplementation | S4: Vitamin D (40) | arm_spezifisch |

## 4. Was die Klassen bedeuten

**generisch (8):** Diese Fälle sind die einzigen, bei denen ein
deterministisches Rollen-Mapping grundsätzlich greifen kann — „Control" ↔
„Placebo" ist eine Rollenbezeichnung, kein Studienwissen.

**arm_spezifisch (4):** „Vitamin D supplementation" ↔ „Vitamin D (40)" ist ein
Namensvergleich mit einer Dosisangabe im Tabellenkopf; das ist ohne
Synonymliste über Token-Überdeckung lösbar (Ähnlichkeit 0,33) — aber nur, wenn
man die Dosisklammer als Störung behandelt.

**komponente (8):** „Individual cognition and self-regulation processes" ↔
„Basic"/„Plus" ist **keine** Namensvariante. Hier benennt der Record eine
Interventionskomponente, die Tabelle einen Studienarm. Ohne externe Referenz
(Studienprotokoll, Armdefinition der Publikation) ist das nicht entscheidbar.

## 5. Entscheidung nach dem Muster

**Gemischtes Ergebnis → nur die eindeutig generischen Fälle automatisieren.**
40 % der Fälle (8 von 20) sind generisch, 20 % arm-spezifisch mit klarem
Namensbezug, 40 % Komponenten ohne deterministischen Weg.

Damit gilt: Ebene 4 ist **teilweise** deterministisch schließbar, und zwar für
die Kontroll-/Vergleichsarme. Der Interventionsanteil der Multilevel-Studie
bleibt ohne externe Evidenz nicht zuordenbar — und das ist kein Mangel des
Verfahrens, sondern eine Eigenschaft der Daten.

## Grenzen

1. Die Klassen sind regelbasiert; „mehrdeutig" wurde keinmal vergeben, was eher
   für großzügige Regeln als für eindeutige Daten spricht. Die Regeln liegen
   offen im Skript.
2. Zwei Dokumente, 20 Anker. Die 40 % sind keine Populationsschätzung.
3. Die Tabellenarme in der Tabelle oben sind gekürzt (max. 4 je Fall); die
   vollständige Liste steht im JSON.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_pilot/v22p_12_namensklassen.py
```

Artefakt: `v22p_12_namensklassen.json`.
