# Fehlerursachen im Detail — Vorzeichen und Zeilen

Schritt 49, ohne Netz und ohne Modellaufrufe. Quellen: `vorzeichen_faelle.json`
(Schritt 45) und die Klassifikation aus Schritt 40 auf dem Lauf 41.

## A. Vorzeichenfehler

| Kennzahl | Wert |
| --- | ---: |
| Zellen (15 je Arm) | 30 |
| Betrag mit Unicode-Minus (U+2212/U+2013) davor | 28 |
| Betrag ohne jede Minus-Fundstelle | 2 |
| Betrag in Klammer-Notation, z. B. `(−2.4)` | 0 |
| Zellen ohne Goldzelle im selben Feld und Arm | 30 |

Befund: die Quelle schreibt das Minus als U+2212, der Zahlindex in Schritt 40
kennt nur den ASCII-Bindestrich. Mit einem Index, der U+2212/U+2013 liest,
wechseln **alle 15 Zellen je Arm** zu `wert_im_text` (Schritt 45); F1 bleibt
unberuehrt, weil nur die Fehlerklasse betroffen ist. Die Kategorie
„Vorzeichenfehler" misst damit den Textindex, nicht das Modell. Alle Zellen
treffen zudem ein Feld, fuer das das Gold dieses Records keine Zelle fuehrt.

## B. Zeilenfehler

| Kennzahl | Wert |
| --- | ---: |
| Zellen (beide Arme: 10 v7, 8 v8) | 18 |
| gelieferter Wert ist der Goldwert eines **anderen Records** desselben Studiums | 18 |
| davon mit **gleichem Ziel-Zeitpunkt** (falsche Zeile derselben Armtabelle) | 18 |
| davon mit anderem Zeitpunkt | 0 |
| gelieferter Wert steht in einer `<table-wrap>`-Zelle | 14 |
| Goldwert dieses Records steht in einer Tabellenzelle | 14 |
| betroffene Tabelle hat mehrzeilige Kopfzeilen | 10 |
| fundstelle Zelle hat rowspan/colspan > 1 | 0 |
| Zeilenlabel steht im Fliesstext nah am Wert | 14 |
| Zeilenlabel fehlt im Fliesstext nah am Wert | 0 |

Studien: `NCT00811395` 14, `NCT00941798` 4

Befund: in 18 von 18 Zellen ist der gelieferte Wert der
Goldwert eines anderen Records desselben Studiums **mit demselben Ziel-Zeitpunkt**.
Es ist also eine **falsche Zeile innerhalb derselben Armtabelle** (Demografie-,
Subgruppen- oder UE-Zeile statt Outcome-Zeile), kein Zeitpunktproblem und kein
Tabellenkollaps: keine der Fundstellenzellen braucht rowspan/colspan, und wo ein
Zeilenlabel existiert, steht es im Fliesstext in der Naehe des Werts. Die
Information war da; die Zeilenauswahl war falsch.

### Je Zelle

| Record | Feld | Arm | Vorhersage | Ziel-Zeitpunkt | Wert gehoert zu | Zeitpunkt gleich | Spaltenpfad | Zeilenlabel | Label im Text nah |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| `bmv2:83e6365d06a5575e` | intervention_group_size | v7 | 41 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a3d715016e28119d` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Caucasian, n (%) | ja |
| `bmv2:83e6365d06a5575e` | intervention_events | v7 | 2 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Secondary progressive | ja |
| `bmv2:f236cfd3081df6a7` | intervention_group_size | v7 | 41 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a3d715016e28119d` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Caucasian, n (%) | ja |
| `bmv2:f236cfd3081df6a7` | intervention_events | v7 | 5 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake) | ja | Placebo + GA > Initial 24-week study (n  | Secondary progressive | ja |
| `bmv2:f236cfd3081df6a7` | intervention_group_size | v8 | 41 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a3d715016e28119d` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Caucasian, n (%) | ja |
| `bmv2:f236cfd3081df6a7` | intervention_events | v8 | 5 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake) | ja | Placebo + GA > Initial 24-week study (n  | Secondary progressive | ja |
| `bmv2:e37c812f841e8089` | intervention_group_size | v7 | 42 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:05803bb175f87c26` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake); `bmv2:9a3778d42cbd14ff` (baseline (before randomizati); `bmv2:e5d52a4763ee1702` (from first study drug intake); `bmv2:cae1c1dcaa21b1f9` (from first study drug intake) | ja | - | - | - |
| `bmv2:e37c812f841e8089` | intervention_group_size | v8 | 42 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:05803bb175f87c26` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake); `bmv2:9a3778d42cbd14ff` (baseline (before randomizati); `bmv2:e5d52a4763ee1702` (from first study drug intake); `bmv2:cae1c1dcaa21b1f9` (from first study drug intake) | ja | - | - | - |
| `bmv2:7904803d6f0bff0a` | intervention_group_size | v7 | 41 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a3d715016e28119d` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Caucasian, n (%) | ja |
| `bmv2:7904803d6f0bff0a` | intervention_events | v7 | 7 | from first study drug intake | `bmv2:a3d715016e28119d` (from first study drug intake) | ja | All > Initial 24-week study (n = 123) | Secondary progressive | ja |
| `bmv2:7904803d6f0bff0a` | intervention_group_size | v8 | 41 | from first study drug intake | `bmv2:b225655b663094b6` (from first study drug intake); `bmv2:64331571c636daab` (from first study drug intake); `bmv2:a3d715016e28119d` (from first study drug intake) | ja | Teriflunomide 7 mg + GA > Initial 24-wee | Caucasian, n (%) | ja |
| `bmv2:7904803d6f0bff0a` | intervention_events | v8 | 7 | from first study drug intake | `bmv2:a3d715016e28119d` (from first study drug intake) | ja | All > Initial 24-week study (n = 123) | Secondary progressive | ja |
| `bmv2:e7112d51af549414` | intervention_group_size | v7 | 42 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:05803bb175f87c26` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake); `bmv2:9a3778d42cbd14ff` (baseline (before randomizati); `bmv2:e5d52a4763ee1702` (from first study drug intake); `bmv2:cae1c1dcaa21b1f9` (from first study drug intake) | ja | - | - | - |
| `bmv2:e7112d51af549414` | intervention_group_size | v8 | 42 | from first study drug intake | `bmv2:78332d3e06f61c24` (from first study drug intake); `bmv2:05803bb175f87c26` (from first study drug intake); `bmv2:a5f9277c237161a8` (from first study drug intake); `bmv2:af343be1284ddecb` (from first study drug intake); `bmv2:9a3778d42cbd14ff` (baseline (before randomizati); `bmv2:e5d52a4763ee1702` (from first study drug intake); `bmv2:cae1c1dcaa21b1f9` (from first study drug intake) | ja | - | - | - |
| `bmv2:10531c24f730f552` | intervention_events | v7 | 2 | Up to 21 months | `bmv2:45f838d6ea5821ab` (up to 21 months) | ja | - | BMI (kg/m2) | ja |
| `bmv2:10531c24f730f552` | comparator_events | v7 | 6 | Up to 21 months | `bmv2:45f838d6ea5821ab` (up to 21 months) | ja | MF(n=759) | Patients with serious asthma | ja |
| `bmv2:10531c24f730f552` | intervention_events | v8 | 2 | Up to 21 months | `bmv2:45f838d6ea5821ab` (up to 21 months) | ja | - | BMI (kg/m2) | ja |
| `bmv2:10531c24f730f552` | comparator_events | v8 | 6 | Up to 21 months | `bmv2:45f838d6ea5821ab` (up to 21 months) | ja | MF(n=759) | Patients with serious asthma | ja |

## Grenzen

- `falsche_zeile` heisst: der Wert ist der Goldwert desselben Feldes in
  einem **anderen Record desselben Studiums** (Schritt 40). Welche Zeile der
  Agent tatsaechlich gelesen hat, ist damit nicht bewiesen; die Spalte
  `Zeilenlabel` nennt die Zeile, in der der gelieferte Wert gedruckt steht.
- Die 18 Zellen sind 10 aus dem v7- und 8 aus dem v8-Arm; im paarweisen Kern
  (79 Records) sind es 8 je Arm.
- Die Tabellenpfade stammen aus dem Renderer (Schritt 46/`jats_tabellen`).
  Fehlt ein Wert in der Tabelle, kann er in einer Supplement- oder
  Abbildungstabelle stehen; das ist nicht geprueft.
- 7 Studien haben kein XML im Cache; dort bleibt die Tabellenfrage offen.

