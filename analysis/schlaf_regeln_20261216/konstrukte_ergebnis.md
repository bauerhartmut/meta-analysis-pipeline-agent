# Ergebnis Regel K (Konstrukt-Phrasen)

Vorregistrierung: `konstrukte_vorregistrierung.md`.
Skript: `konstrukte_abnahme.py`. Rohdaten: `konstrukte_abnahme.json`.

## Gebildete Phrasen

- **Schlaf-Projekt**
  - Intervention: `sleep quality`, `PSQI`
  - Outcome: `perceived stress`, `PSS`, `wahrgenommener Stress`
  - Abweichung: `wahrgenommener Stress` ist ein deutscher Teil und hätte
    herausfallen sollen. Weder `sieht_deutsch_aus` noch die Deutsch-Prüfung
    des Studios erkennen ihn. Auf englische Texte wirkt die Phrase nicht.
- **IQ-Projekt**
  - Intervention: `early childhood IQ`, dazu wie bisher die
    Expositionsfamilie.
  - Outcome: `academic achievement`

## Ergebnis

| Kriterium | Ergebnis | Bewertung |
|---|---|---|
| M1 V2-Abdeckung | 42 von 47 | Muss ✓, Soll ✓ |
| M2 richtige Paare im Zieltor | 3 von 3 | Muss ✓ |
| M2 falsche Paare draußen | 2 von 2 | Muss ✓ |
| M2 weitere Änderungen | 0 neu, 0 weg | Muss ✓ |
| M3 Kollisionen Einzelwort/Phrase | 0 | beschreibend |
| M4 IQ, freigegebene Zeilen | PMC9465416 ✓, PMC7589140 ✓, **PMC9036222 ✗** | **Muss verfehlt** |
| M4 IQ, identisch | nein | Soll verfehlt |

**Ursache M4:**

- PMC9036222 hat als Outcome „Secondary academic performance“.
- Bisher hat das Einzelwort `academic` die Zeile getroffen. Die Phrase
  `academic achievement` trifft sie nicht.
- Die deutschen PICO-Teile „Schulleistung, Schulnoten“ schließt Regel K
  aus. Die Modell-Synonyme der Strategie sind laut Vorregistrierung
  ebenfalls ausgeschlossen.
- PMC13230833 fällt aus demselben Grund (r = 0,439, „academic
  performance“).

## Entscheidung

**Regel K bleibt aus** (`KONSTRUKT_PHRASEN_AKTIV = False`).

- Sie muss überarbeitet und neu vorregistriert werden.
- Das IQ-Projekt ist für die Überarbeitung kein unabhängiger Test mehr,
  weil der Fehlfall jetzt bekannt ist.

## Nebenbefund (In-Sample, nicht Teil der Entscheidung)

Mit Regel A (an) erreicht im IQ-Projekt bei PMC13230833 die Zeile
„T2 cognitive abilities vs T2 academic performance“ (r = 0,439, n = 221)
das Zieltor. Vorher stand dort die falsche Zeile zu körperlicher
Aktivität. Bei Wortkonstrukten wäre das also das richtige Paar dieser
Studie. Es wurde nicht von Hand gegen den Volltext geprüft.

---

# Ergebnis K2 (16.12.2026)

Vorregistrierung: Abschnitt K2 in `konstrukte_vorregistrierung.md`.
Rohdaten: `konstrukte_abnahme.json` (überschrieben mit dem K2-Lauf).

**Gebildete Outcome-Phrasen**

- **Schlaf:** perceived stress, PSS, (wahrgenommener Stress), stress level,
  psychological stress
- **IQ:** academic achievement, school grades, school completion, school
  achievement, academic performance, school performance, educational
  attainment, grade point average

| Kriterium | Ergebnis | Bewertung |
|---|---|---|
| M1 V2-Abdeckung | 42 von 47 | Muss ✓, Soll ✓ |
| M2 richtige Paare | 3 von 3 | Muss ✓ |
| M2 falsche Paare draußen | 2 von 2 | Muss ✓ |
| M2 neue oder entfernte Zeilen | 0 / 0 | Muss ✓, keine Handprüfung nötig |
| M3 Kollisionen | 0 | beschreibend |
| M4 IQ freigegebene Zeilen | 3 von 3 | Muss ✓ (Regressionstest, In-Sample) |
| M4 identisch | ja | Soll ✓ |
| Tests | 2214 bestanden, 2 übersprungen | Muss ✓ |

**Entscheidung:** Alle Muss-Kriterien sind erfüllt. K2 und V2 werden nach
der vorab erteilten Freigabe eingeschaltet, jeder Schalter mit eigenem
Commit.

Die unabhängige Prüfung von K2 und V2 ist der dritte Schlaf-Lauf.
