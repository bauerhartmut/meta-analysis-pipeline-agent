# Ergebnis Abnahme Regel G (Gleichstand)

Grundlage ist die Vorregistrierung `vorregistrierung.md` (`5bb12df`).
Gerechnet hat `abnahme.py`, die Daten stehen in `abnahme.json`. Die Prüfung
lief offline auf DB-Kopien per Backup, zusammen mit den Volltexten.

## Entscheidung

**Durchgefallen: M2 und M3 sind verfehlt.** Regel G bleibt aus
(`GLEICHSTAND_AKTIV = False`). Eine überarbeitete Regel braucht eine neue
Vorregistrierung.

| Kriterium | Ergebnis |
|---|---|
| M1 Entwurfsfälle | erfüllt |
| M2 keine Verschlechterung | **verfehlt** (IQ: 2 Review-Studien schlechter umgewählt) |
| M3 Klassifikationsgüte | **verfehlt** (`SAS-SV` und `AC-MT` fälschlich als Teilskala) |
| M5 Tests | erfüllt: 2253 bestanden, 2 übersprungen. Der Schalter ist aus, der RCT-Pfad ist unberührt. |

## Kontrollbedingung (`basis_reproduziert`)

| Datensatz | Ergebnis |
|---|---|
| A1 | reproduziert |
| S3 | 3 Abweichungen, alle vor Regel G |
| S1, S2 | nicht anwendbar |
| IQ | 1 Abweichung, vor Regel G |

Erklärung der Abweichungen:

- **S3:** PMC13362819 und PMC10594478 sind Wirkungen von Regel I, die in
  `instrument_ergebnis.md` belegt sind. S3 lief vor Regel I. PMC11853987
  wählt mit Regel I eine andere Zeile.
- Nachgeprüft: Mit Regel I aus und Regel G aus reproduziert das Zieltor
  alle 20 Review-Zeilen von S3. Alle drei Abweichungen gehen also auf
  Regel I zurück, keine auf die Quelltextnäherung.
- **IQ:** PMC13230833 ist der Entwurfsfall von Regel A, die nach diesem
  Lauf eingeschaltet wurde.
- Der Vergleich „G aus“ gegen „G an“ läuft für alle Datensätze unter
  denselben Bedingungen. Die Abweichungen betreffen die Basis, nicht die
  Wirkung von Regel G.
- **Nachtrag zum Verfahren:** Im ersten Durchlauf fehlten die Volltexte in
  der Kopie. A1 und S3 konnten deshalb nicht reproduziert werden. Behoben
  durch Kopieren von `fulltext/`; gewertet ist nur der zweite Durchlauf.

## M1 Entwurfsfälle: erfüllt

- **PMC13856045:** −0,381 gewählt, manifest.
- **PMC10987724:** −0,83 gewählt.
- **PMC8516329, PMC13645706, PMC13506468:** Werte unverändert, Feld
  `gleichstand` gesetzt. Gemeldete Alternativen:
  - PMC8516329: −0,367, −0,483, −0,182
  - PMC13645706: −0,70
  - PMC13506468: −0,44
- Zusätzlich wird PMC9257563 aus A1 als Gleichstand gemeldet. Die Studie
  ist nicht in der Review; sie hat vier FFMQ-Facetten.

## M2: verfehlt

In A1, S3, S1 und S2 hat Regel G keine Zeile umgewählt. In IQ wechseln zwei
Studien der Review die Zeile, und beide Wechsel sind schlechter (am Volltext
geprüft):

| Studie | vorher (freigegeben) | nachher | Ursache |
|---|---|---|---|
| PMC12470879 | IQ × Notendurchschnitt, r = 0,31 | IQ-Noten-Diskrepanz × Lebenszufriedenheit, r = 0,10 | `Total sample` gilt als Gesamtskala. „Total“ beschreibt dort die Stichprobe, nicht die Skala. Laut Volltext ist Intelligenz nicht mit Lebenszufriedenheit verbunden; die neue Zeile gehört nicht zur Frage. |
| PMC7589140 | IQ × AC-MT schriftliches Rechnen, r = 0,22 | IQ × Lesegeschwindigkeit Nichtwörter, r = −0,30 | Der Suffix `AC-MT` gilt als Teilskala. AC-MT ist der Testname („Cornoldi Calculation Ability (AC-MT)“). Die Lese-Untertests tragen kein Merkmal und gelten deshalb als neutral (1). Die neue Zeile ist eine Geschwindigkeitsmessung mit umgekehrtem Vorzeichen. |

Verlorene Studien: keine.

## M3: verfehlt

Geprüft wurden alle r-Zeilen mit einem Merkmal in den Review-Studien. Die
vollständige Liste steht in `abnahme.json` unter `klassifikation_m3`.

**Falsch als Teilskala** (Muss verletzt):
- **S3, PMC12900322:** `SAS-SV` ist die Smartphone Addiction Scale –
  Short Version, eine vollständige Kurzskala. `SV` stand nicht auf der
  Ausnahmeliste, anders als `SF`.
- **IQ, PMC7589140:** `AC-MT` ist Teil des Testnamens. Die Zeilen sind dort
  zwar Untertests, erkannt wurde das aber aus dem falschen Grund. Gleich
  benannte Untertests anderer Batterien ohne Kürzel-Suffix bleiben neutral.

**Falsch als Gesamtskala** (kein Muss, gezählt):
- **IQ, PMC12470879:** 4 Zeilen mit `total sample`.

**Richtig erkannt**, unter anderem:
- FFMQ-Facetten (`FFMQ-DES`), PSS-Dimensionen (`PS_SE`, `PS_H`)
- Facetten und Dimensionen in PMC10987724
- `latent variables` (PMC13856045), `CFA` (PMC13506468)
- `PSQI total score`, `Global PSQI score`

Keine manifeste Zeile wurde als latent markiert.

## M4 Beschreibung

| Datensatz | r-Zeilen | Skalenwert 0 / 1 / 2 | latent | Gleichstände |
|---|---|---|---|---|
| A1 | 178 | 54 / 91 / 33 | 2 | 4 |
| S3 | 219 | 2 / 191 / 26 | 0 | 0 |
| S1 | 0 | – | – | 0 |
| S2 | 18 | 0 / 15 / 3 | 0 | 0 |
| IQ | 119 | 5 / 103 / 11 | 0 | 3 |

**Gleichstand mit Studie, die Regel G umgewählt hat:** In IQ melden auch
die beiden umgewählten Studien einen Gleichstand.
- PMC7589140: Alternativen +0,28 Leseverständnis
- PMC12470879: Alternative −0,02

Daneben meldet PMC5175510 einen Gleichstand mit der Alternative 0,186.

## Was daraus folgt

1. **Das Kürzel-Suffix ist als Teilskalen-Merkmal untauglich.** Es trifft
   Testnamen (`AC-MT`) und Kurzformen (`SAS-SV`). Eine Ausnahmeliste wächst
   mit jedem neuen Instrument. Das ist Überanpassung, keine Regel.
2. **Gesamt-Wörter brauchen einen Bezug zur Skala.** „total“ ohne „score“
   oder „scale“ trifft die Stichprobe.
3. **Asymmetrie:** Eine Präferenz für Zeilen *ohne* Teilskalenmerkmal
   belohnt Untertests, die schlicht nicht als solche benannt sind
   (Lese-Untertests in PMC7589140).
4. **G3 kann keine Fehlentscheidung erzeugen, weil er nur meldet.** Er
   traf alle drei Entwurfsfälle. PMC9257563 (vier FFMQ-Facetten) ist
   plausibel; PMC5175510 ist nicht am Volltext geprüft. Nicht gemessen ist,
   welche Fälle G3 ohne G1 und G2 meldet: Der Gleichstandsschlüssel enthält
   deren Merkmale.

## Vorschlag für eine neue Vorregistrierung (noch nicht registriert)

- **G3 allein** als eigene Regel: nur der Vermerk, keine Umwahl. Das ist
  die risikoärmste Variante. Sie erfordert die Anzeige in der Review, also
  einen eigenen Schritt.
- **G2** (manifest vor latent) hat keinen Fehler gezeigt, aber nur einen
  Treffer mit Wirkung (PMC13856045). Dort war die Wahl ohnehin richtig. Für
  eine Abnahme ist das zu dünn.
- **G1** nur mit engen Merkmalen: Wörter (`subscale`, `facet`, `dimension`,
  `component`) und `total score` oder `total scale`, ohne Kürzel-Suffix.
  Das braucht einen anderen Prüfdatensatz, weil A1, S3 und IQ jetzt
  gesehen sind.
