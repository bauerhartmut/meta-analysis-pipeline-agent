# Vorregistrierung der Prüfkriterien: Achtsamkeit und Stress (17.12.2026)

Festgelegt **vor dem ersten Netzlauf** für `achtsamkeit-und-stress`. Noch
ist kein Wert, keine Studie und keine Zeile dieses Projekts gelesen. Gezählt
wurden nur Treffer, siehe `vorbereitung.md`.

Die Kriterien werden nach Abschluss der Review ausgewertet, ohne erneuten
Lauf. Die Regeln und Schalter bleiben bis zur Auswertung unverändert.

## Gegenstand

Getestet werden:
- die aktiven Regeln A, K2, V2 und I
- der Berichtspfad: Korrelationstexte, PRISMA mit Rechenprobe,
  Prädiktionsintervall auf der r-Skala, beide I²-Definitionen, Gate am
  Designpfad

Die Frage ist ungesehen, die erwartete Korrelation negativ.

## Vorab festgehaltene Eigenschaften der Regel I (Stand HEAD 56e0da8)

Diese Eigenschaften sind vor dem Lauf geprüft und werden nicht verändert:

- **I1 verwirft** Variablentexte mit „change in“, „change score“,
  „difference score“, „pre-post“, „from baseline“ und Δ.
- **I1 lässt stehen:** „at baseline“, „pre-intervention“, „pre-test“, „T1“
  und „post-intervention“. Baseline- und Prä-Korrelationen bleiben also wie
  gewollt erhalten.
- **Bekannte Lücke:** Umschreibungen wie „mindfulness improvement and stress
  reduction“ erkennt I1 nicht. Solche Zeilen fängt nur die Review. Sie
  werden in K3 gezählt, die Regel wird dafür nicht nachgeschärft.
- **Kerninstrumente** aus den K2-Phrasen: MAAS oder FFMQ (Exposition) sowie
  PSS (Outcome).

## Kriterien

### K1 Vorzeichen (Muss)

- Der gepoolte Wert ist negativ: r < 0 und Fisher-z < 0.
- Prüfmarke: Jede gepoolte oder zur Review vorgelegte Zeile mit r > 0 wird
  in der Review auf mögliche Umkodierung geprüft:
  - invertierte Skala, etwa ein Stress- oder Achtsamkeitsmaß, bei dem ein
    hoher Wert das Gegenteil bedeutet
  - Subskala mit inhaltlich positivem Zusammenhang, etwa FFMQ „Observing“
  - Lesefehler
- Ergebnis je Zeile: Befund mit Zitat. K1 gilt nur als erfüllt, wenn jede
  positive Zeile so erklärt ist. Ein Vorzeichen wird nicht eigenmächtig
  umgedreht; eine Umkodierung nur mit Beleg im Text.

### K2 Rücktransformation (Muss)

- Die r-Werte sind tanh der z-Werte, Abweichung höchstens 1e-9: gepoolter
  Wert, HKSJ-KI und Prädiktionsintervall.
- Im Bericht steht das Prädiktionsintervall auf der r-Skala.
- Die R-`metafor`-Gegenrechnung weicht höchstens 1e-5 ab.

### K3 Veränderungswerte und Interventionseffekte (Muss)

- In den Pool gelangt keine Zeile, die eine Korrelation von
  Veränderungswerten (Δ, Prä–Post) oder einen Interventionseffekt (Gruppen-
  oder Zeitvergleich) abbildet. Geprüft wird jede gepoolte Zeile von Hand
  am Zitat.
- Zulässig sind Querschnittskorrelationen und Baseline- oder
  Prä-Korrelationen zwischen Achtsamkeit und Stress, auch aus
  Interventionsstudien.
- Post-Interventions-Korrelationen werden getrennt ausgewiesen. Sie gelten
  weder als Erfolg noch als Fehler.
- Berichtet werden:
  - Anzahl der Zeilen, die I1 verworfen hat
  - davon fälschlich verworfene Baseline- oder Querschnittskorrelationen
    (Soll: 0)
  - Veränderungszeilen, die I1 durchgelassen hat und erst die Review
    gefangen hat (bekannte Lücke, siehe oben)

### K4 Instrumentwahl (Muss)

- Hat eine Studie mehrere Zieltor-Kandidaten, gilt: Gibt es eine Zeile mit
  MAAS oder FFMQ und PSS, wird keine Zeile mit geringerem Instrumentwert
  gewählt.
- Unter gleich gut passenden Instrumenten gewinnt die Korrelation nullter
  Ordnung vor der partiellen (I3).
- Geprüft wird je gepoolter Studie gegen alle Zieltor-Kandidaten dieser
  Studie, offline auf einer Kopie der Lauf-DB.

### K5 PRISMA-Rechenprobe (Muss)

- Im Bericht steht „alle N unabhängig prüfbaren Übergänge gehen auf“.
- Jede Lücke wird mit ihrer Ursache diagnostiziert.

### K6 Release-Gate (Muss)

- Kein Blocker stammt von einer Zeile außerhalb des Pools.
- Jeder Blocker einer gepoolten Zeile wird einzeln geklärt.

### K7 Berichtssprache (Soll)

- Der Bericht enthält außerhalb der Literaturtitel keine RCT- oder
  2×2-Sätze: „2x2“, „randomisiert“, „Ereignis“, „Armzahl“, „ln(OR)“,
  „Hedges“.
- I² steht mit beiden Definitionen beschriftet.

## Beschreibend (ohne Schwelle)

- Trichter wie in Lauf 3: Treffer, Volltexte, Gatekeeper, gelesen, mit
  Zeilen, Zieltor, Review, gepoolt
- k, r, KI, Prädiktionsintervall, I² (beide), τ², Egger
- Lesefenster: Anteil der Zielstellen im V2-Fenster
- Zeilen mit Nicht-Studierenden-Population getrennt gezählt (wie im
  Nachtrag zu Lauf 3)

## Ergebnisregel

- **Bestanden:** Alle Muss-Kriterien (K1 bis K6) sind erfüllt.
- **Nicht prüfbar:** k < 2. Dann gelten K1 und K2 als „nicht prüfbar“ und
  nicht als bestanden. K3 bis K6 werden trotzdem ausgewertet.
- **Durchgefallen:** Ein Muss-Kriterium ist verfehlt. Die Ursache wird
  diagnostiziert und nicht nachträglich weginterpretiert.
- Eine Regeländerung aus diesem Lauf braucht eine neue Vorregistrierung und
  einen anderen Prüfdatensatz.

## Lauf

- Erster Netzlauf dieser Frage, höchstens 2 bis 3 laut AGENTS.md
- Modell `gwdg/qwen3.5-397b-a17b`, nur im Speicher des Startskripts gesetzt
- Modus hybrid: Die Review-Entscheidungen trifft der Nutzer.
- Projektdaten bleiben untracked.
