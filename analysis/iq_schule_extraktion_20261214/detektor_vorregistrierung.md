# Vorregistrierung: Korrelationsdetektor, zweite Fassung (14.12.2026)

Festgelegt, **bevor** die Prüfstichprobe annotiert wird und bevor es den
neuen Detektor gibt.

## Anlass

Bei der Relevanzauswahl (Nachtrag 3 in BERICHT.md) fand der Detektor
`reading.gedruckte_korrelationen` bei 7 von 16 themennahen Studien keine
Korrelation. Diese 7 Studien liegen im Entwicklungsset. Sie dürfen den
Entwurf anleiten, zählen aber **nicht** zur Abnahme.

## Korpora

- **Entwicklungsset:** die 64 PMC-Volltexte des Laufs 20261214_151250. Sie
  dürfen gelesen werden, die 7 Fehlschläge eingeschlossen.
- **Prüfset:** PMC-Volltexte aus den anderen Läufen des Projekts, die nicht
  im Entwicklungsset liegen (53 Texte). Daraus ist mit `random.Random(20261214)`
  eine Stichprobe von 20 Texten gezogen (`detektor_stichprobe.json`). Die
  Stichprobe wird nur zum Annotieren geöffnet und nie beim Entwurf benutzt.

## Annotation (Wahrheit), vor dem Entwurf

- **Y:** Der Text druckt mindestens einen bivariaten Korrelationskoeffizienten
  (Pearson r, Spearman ρ/rs) als Zahl, im Fließtext oder in einer Tabelle.
  Korrelationsmatrizen zählen dazu.
- **N:** Der Text druckt keinen solchen Koeffizienten. Nicht zählen
  Regressionsgewichte, R², ICC, Cronbach α, Faktorladungen und Reliabilitäten.
- **U:** Die Entscheidung ist unsicher. Solche Texte fallen aus den
  Kennzahlen heraus und werden gezählt.
- **Vorgehen:** Ich suche nach `correlat`, `Pearson`, `Spearman`, `r =`,
  `r(`, `ρ` und nach Tabellenzeilen mit Dezimalwerten unter 1, und ich lese
  den Kontext. Als Beleg werden Zeilennummer und Ausschnitt festgehalten
  (`detektor_annotation.json`).
- **Bekannte Schwäche:** Auch die Annotation sucht über Schlüsselwörter. Eine
  Matrix, in deren Umfeld kein solches Wort steht, kann sie übersehen.

## Kennzahlen und Abnahme

Gemessen wird je Text, ob der Detektor mindestens einen Treffer liefert. So
entscheidet ihn der Gatekeeper. Der Detektor läuft auf dem ganzen Text, mit
derselben Normalisierung wie im Gatekeeper.

- Alter Detektor: Stand von Commit a9c0e87 bzw. vor dieser Änderung.
- Neuer Detektor: die zweite Fassung.
- Berichtet werden TP, FN, FP und TN auf Y/N, Recall und die Zahl der FP.

Abnahme:

1. Recall(neu) ≥ Recall(alt) + 0,20, oder Recall(neu) = 1,0.
2. FP(neu) ≤ FP(alt) + 1.

Deskriptiv, ohne Abnahmewert: wie viele der 7 Entwicklungs-Fehlschläge der
neue Detektor findet, und die Relevanz-Rangliste von Nachtrag 3 mit dem
neuen Detektor (In-Sample).
