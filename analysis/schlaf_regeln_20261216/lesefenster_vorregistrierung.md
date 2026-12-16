# Vorregistrierung: Messung des Lesefensters (offline, ohne Modell)

Stand: 16.12.2026. Geschrieben, bevor eine Fenstervariante gemessen wurde.

**Bekannt war vorher nur eine grobe Zählung** von „r =“ im ganzen Text und
im heutigen Fenster, für die 20 gelesenen Studien von Lauf `20261216_120450`.
Bei 8 der 14 leeren Studien lagen höchstens 1 r im Fenster.

## Frage

Liegen die Ziel-Korrelationen außerhalb des Lesefensters?

- Wenn ja: Liegt das daran, dass das Fenster bei 22.000 Zeichen
  **abgeschnitten** wird, oder steht die Korrelation **gar nicht im
  Ergebnisfenster**?
- Welche Fenstervariante deckt am meisten ab, bei wie viel Rauschen?

## Menge

Alle Studien, die der Gatekeeper von Lauf `20261216_120450` als
„eingeschlossen“ oder „Korrelationen gedruckt“ führt. Laut
`03_gatekeeper.md` sind das 61. Volltexte stammen aus der Kopie des Laufs.
Es wird nichts gezogen und nichts ausgewählt.

## Zielstelle (Heuristik, als solche ausgewiesen)

Die Konstrukte sind hier **Phrasen**, nicht die Einzelwörter aus
`begriffe.json`:

- **S** (Schlaf) = `sleep quality|PSQI|Pittsburgh`
- **P** (Stress) = `perceived stress|PSS`

Als Zielstelle gilt einer dieser beiden Fälle:

- **Zielsatz:** Ein Satz mit einem Wert `r|ρ|rho = v`, der S und P nennt.
- **Zieltabellenzeile:** Eine Tabellenzeile (mit `|`), die S oder P als
  Label trägt und mindestens 2 Dezimalzahlen enthält. Das jeweils andere
  Konstrukt muss in derselben Tabelle stehen, gemessen als ±4.000 Zeichen.

Die Heuristik misst nur, ob eine Stelle vorhanden ist. Sie prüft keine
Zuordnung. Eine Studie „hat ein Ziel“, wenn außerhalb des
Literaturverzeichnisses mindestens eine Zielstelle steht.

## Varianten

- **V0:** heutiges Fenster (`_lesetext`, Ergebnisfenster, 22.000 Zeichen).
- **V1:** Ergebnisfenster ungekürzt bis 32.000 Zeichen, darüber auf 32.000
  gekürzt.
- **V2:** dreistufig.
  - Stufe 1: Das Ergebnisfenster ist ≤ 32.000 Zeichen lang und enthält eine
    Zielstelle. Dann wird es komplett gelesen.
  - Stufe 2: Sonst werden Absätze und Tabellen aus dem **ganzen Text ohne
    Literaturverzeichnis** zusammengestellt, die einen Korrelationsmarker
    (`r =`, `ρ`, `rho`, `correlat`) **und** S oder P tragen. Sie bleiben in
    Textreihenfolge und werden bis 32.000 Zeichen gefüllt.
  - Stufe 3: Passt der Rest nicht in ein Fenster, wird er gezählt („bräuchte
    einen zweiten Abschnitt“).

## Messgrößen je Variante

1. **Abdeckung:** Studien mit Ziel, deren Fenster mindestens eine Zielstelle
   enthält.
2. **Rauschen:** r-Werte im Fenster, die in Einleitung oder Diskussion
   stehen. Das sind oft zitierte Fremdwerte.
3. Fensterlänge, Mittelwert und Maximum.
4. Studien, die einen zweiten Abschnitt bräuchten.

Zusätzlich wird für V0 jede Studie mit Ziel, aber ohne Zielstelle im
Fenster, einer Ursache zugeordnet:

- **abgeschnitten:** Die Zielstelle liegt im Ergebnisfenster, aber hinter
  22.000 Zeichen.
- **außerhalb:** Die Zielstelle liegt nicht im Ergebnisfenster.

## Entscheidungsregel

- Gewählt wird die Variante mit der höchsten Abdeckung.
- Liegen zwei Varianten höchstens 2 Studien auseinander, entscheidet das
  geringere Rauschen.
- Die gewählte Variante wird hinter einem Schalter eingebaut, der aus
  bleibt.

Ob sie **mehr richtige Zeilen** bringt, zeigt nur ein Lauf mit Modell. Die
Messung belegt allein die Abdeckung, nicht den Ertrag.
