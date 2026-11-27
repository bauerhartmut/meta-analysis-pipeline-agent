# Experiment 19 — Semantic Arm Resolution

Datum: 2026-11-27 · Strang: `v33_exp19` · Status: **GO**

## 1. Auftrag und Regeln

E19 sollte ausschließlich die semantische Armzuordnung verbessern: die 26 armfreien
Goldtreffer aus E18 strukturell zuordnen, ohne Modell, ohne neues Ranking, ohne
Änderung der Predictions oder der Baseline.

Eingehalten:

- eigener Strang `v33_exp19`, E17/E18-Artefakte unverändert,
- offline, keine Modell- oder Netzaufrufe,
- Gold und Scorer unverändert, Gold nur zur Auswertung,
- jede Zuordnung trägt einen konkreten Dokumentbeleg (Tabelle, Label, Belegtext),
- keine Prediction geändert: F1 bleibt bei **0,7894** (Filter + deterministische Coverage).

## 2. Aufbau

| Datei | Inhalt |
| --- | --- |
| `e19_arm.py` | Resolver: Labels aus XML-Kopf/Zeile, Prosa-Sätze, Armnamen, Rollen; Zellqualifikation |
| `e19_arm.json` | Summen, Evidenzarten, SHA-256 der Zellliste |
| `e19_zellen.jsonl` | je Zielzelle: Kandidatenzahl, Typstatus, Armstatus, Belegstatus, Ambiguität, Qualifikation |
| `e19_qualifiziert.jsonl` | die 33 vollständig qualifizierten Goldkandidaten mit Beleg |

Der Resolver arbeitet in vier Stufen:

1. **Rolle** — Kontrollwörter (`control`, `placebo`, `usual care`, `TAU`, `sham`, …) sind ein
   Rollenbeleg und werden nicht von einem Interventionsalias im selben Satz überstimmt.
2. **Armname** — Label steht wörtlich im Armnamen des Records (`Group I` in
   „Laser therapy (Group I)“), geprüft mit Wortgrenze.
3. **Alias** — Alias-Token des Arms (aus Kurzform, Klammerform, Akronym) im Label.
4. **Prosa** — Label und Alias im selben Satz; es zählt nur der **nächstgelegene** Alias,
   Gleichstand mehrerer Arme bleibt mehrdeutig.

Die Zellzuordnung hat eine feste Achsenreihenfolge: **Spaltenkopf vor Zeile**. Ein Label in
der Zeile kann damit nicht die Spaltenzuordnung überschreiben.

## 3. Ergebnisse

### E19-A — Gruppenlabels

| Kennzahl | Wert |
| --- | --- |
| distinkte Labels | 2.547 |
| aufgelöst | 466 (18,3 %) |
| offen | 2.080 (81,7 %) |
| mehrdeutig | 1 (0,04 %) |

Belege auf Label-Ebene: Prosa 367, Alias 70, Rolle 68, Armname 20 (Labels können mehrere
Belege tragen).

Aufgelöst wurden unter anderem `Group I`/`Group II` (Laser/Placebo, PMC2972614),
`Group B/C/D` samt `ACVC-HA`/`ACCF` (PMC5459456), `FAT` und `TAU` (PMC4215531),
`Probiotic group`/`Placebo group` (PMC5777419).

### E19-B — Prosa-Verknüpfung

Die Prosa liefert den größten Einzelbeitrag: 367 Labels wurden über einen Satzbeleg
zugeordnet, davon 16 der 33 Treffer. Beispiel PMC5459456:

> Thirty-two goats were randomly divided into four groups: a sham control group, an ACVC
> group, an ACVC-HA group, and an ACCF group.

`Group C (ACVC-HA group)` → Intervention, `Group D (ACCF group)` → Comparator, jeweils über
den nächstgelegenen Alias im Satz, nicht über bloße Wortähnlichkeit.

### E19-C — Gemeinsame Bindung

| Kennzahl | Wert |
| --- | --- |
| Zielzellen mit Gold | 169 |
| ohne Kandidat | 96 |
| ohne Zielarm | 21 |
| vollständig qualifiziert | 52 |
| qualifizierte Werte gesamt | 683 (Median 8 je Zelle, max 74) |
| **vollständig qualifizierte Goldkandidaten** | **33** |
| Candidate Precision der qualifizierten Werte | 4,8 % (33/683) |
| betroffene Records | 20 |

Vorher/Nachher gegen E18-A:

| | E18 | E19 |
| --- | --- | --- |
| Goldwerte im Angebot | 46 | 46 |
| davon vollständig qualifiziert | 17 | **33** |
| Zuwachs | — | +16 (+94 %) |

Die 33 Treffer verteilen sich auf 20 Records; der größte Block sind 4 Zellen in
PMC2972614 (`Group I`). Alle 33 Werte unterscheiden sich vom Gold des jeweils anderen Arms,
sind also nicht durch Wertgleichheit „gerettet“.

### E19-D — Ambiguität

- 1 von 2.547 Labels blieb mehrdeutig; keine Zielzelle wurde dadurch verworfen.
- 21 Zellen bleiben **unaufgelöst**, nicht mehrdeutig: `Antibiotic group` (dritter Arm,
  n=16), `Dairy Diet (n=17)`, `Progesterone n=406`. Diese Labels haben weder Armnamen-
  noch Alias- noch Satzbeleg und werden bewusst nicht geraten.
- Keine automatische Auflösung: bei Gleichstand mehrerer Arme liefert der Resolver `None`
  plus `ambiguous=True` und die Zelle wird nicht qualifiziert.

## 4. Fehlerklassen

1. **Kein Kandidat (96 Zellen)** — unverändert die Grenze des E18-Generators, nicht
   Gegenstand von E19.
2. **Kein Armbeleg (21 Zellen)** — Label bleibt offen; das ist das gewünschte Verhalten,
   solange der Beleg fehlt.
3. **Wertflut (683 Werte in 52 Zellen)** — die Armfrage ist gelöst, die Auswahlfrage nicht.
   19 der 52 qualifizierten Zellen enthalten kein Gold.
4. **Zwei Resolver-Fehler, gefunden und behoben** — beide hätten das Ergebnis verfälscht:
   - `group i` matchte als Präfix in `group ii` (derselbe Fehlertyp wie in E17 bei `Form`);
     dadurch wurde jede `Group I`-Zelle mehrdeutig. Jetzt Wortgrenzenprüfung.
   - Die Prosa-Nähe zählte alle Arme im 60-Zeichen-Umfeld; in Aufzählungen traf das
     gleichzeitig Intervention und Comparator. Jetzt zählt nur der nächstgelegene Alias.

## 5. Reproduzierbarkeit und Hashes

Zwei aufeinanderfolgende Läufe erzeugen byte-identische Ausgabedateien.

| Datei | SHA-256 |
| --- | --- |
| `e19_arm.py` | `ac82b91ea3425915b3ceec409b55ccea855e0991018f8fe1955b2fa2bb34e154` |
| `e19_arm.json` | `db8352786da967382e0d3024da50609d23fc0b9a6de274891f785eb1d4972840` |
| `e19_zellen.jsonl` | `9367768282ff3f17aac32a226bb6cce212207c483d54b638db618612d2663e56` |
| `e19_qualifiziert.jsonl` | `2ddc6ac402efaf45211db230a726eea9e6c915f951522a2468a57e98a6d59ce6` |

Unverändert gelesen: `v31_exp17/kandidaten_e17_bewertung.jsonl` (169 Zellen mit Gold),
`v31_exp17/kandidaten_e17_frozen.json` (`85d17a99…`), `v32_exp18/e18_struktur.py`.

## 6. Go/No-Go

| Kriterium | Ziel | Ergebnis |
| --- | --- | --- |
| vollständig qualifizierte Goldkandidaten | ≥ 22 | **33** ✓ |
| goldfrei generiert, mit Dokumentbeleg | ja | ja ✓ |
| keine systematische Armvertauschung | ja | 0 von 33 Treffern armvertauscht ✓ |
| Reproduzierbarkeit | vollständig | byte-identisch ✓ |
| Wunschziel | 30–43 | 33 ✓ |

**GO.** E19 erzeugt nicht mehr Kandidaten, sondern mehr belegte Zuordnungen: 16 zusätzliche
Goldwerte tragen jetzt Typ und Zielarm, ohne dass ein einziger bisheriger Treffer verloren
ging.

Wichtig für die Einordnung: 33 qualifizierte Kandidaten sind noch keine 33 richtigen
Ersetzungen. Die Arithmetik `F1(k) = (2254 + 2k) / 2871` verlangt 22 richtige Ersetzungen
für 0,8004 und 33 für 0,8081. Der Resolver hat die Kandidaten geliefert, die
Auswahlentscheidung ist offen.

## 7. Empfehlung Experiment 20

Erstmals wieder ein Modell, aber als **Auswahl- statt Extraktionsaufgabe**:

- Eingabe: nur die 52 vollständig qualifizierten Zellen, je Zelle die 683 belegten Werte
  (Median 8), Zielarm und Typ fest vorgegeben.
- Ausgabe: genau ein Wert oder **Enthaltung**; Enthaltung ist der Standard.
- Schutz: bestehende richtige Predictions werden nie ersetzt; jede Ersetzung wird mit
  Zelle, Wert, Beleg und Modellbegründung protokolliert.
- Keine Kandidaten ohne Arm, ohne Typ oder aus den 21 offenen Zellen.
- Messgröße: Zahl der korrekten Ersetzungen gegen die 22/33-Schwelle, nicht die Zahl der
  Vorschläge.

Offen für E21: die 96 Zellen ohne Kandidat und die 21 Zellen ohne Armbeleg bleiben die
nächsten strukturellen Baustellen.
