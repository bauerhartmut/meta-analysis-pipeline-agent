# Ergebnis Abnahme Regel V (nur Gleichstandsvermerk)

Grundlage ist die Vorregistrierung `vorregistrierung_vermerk.md`
(`bac35e0`). Gerechnet hat `abnahme_vermerk.py`, die Daten stehen in
`abnahme_vermerk.json`. Die Prüfung lief offline auf DB-Kopien per Backup,
zusammen mit den Volltexten. Der Code steht in `5aa306c` und dem
Folgecommit zu Regel V, Schalter `GLEICHSTAND_VERMERK_AKTIV = False`.

## Entscheidung

**M1, M2 und M4 sind erfüllt, M3 (Soll) ist erfüllt.** Nach der
vorregistrierten Entscheidung darf der Schalter nach deiner Freigabe mit
eigenem Commit eingeschaltet werden. Das ist ein Vorschlag, eingeschaltet
ist nichts.

| Kriterium | Ergebnis |
|---|---|
| M1 Auswahl unverändert | erfüllt: A1, S3, S2, IQ haben gleiche ids, gleiche Zeilen bis auf das Feld, keine verlorene Studie |
| M2 Entwurfsfälle | erfüllt: alle vier vermerkt |
| M3 Güte der Vermerke | erfüllt: 8 von 8 vermerkten Studien haben mindestens eine berechtigte Alternative; auf Alternativenebene 13 von 22 (59 %) |
| M4 Tests und RCT | erfüllt: 2256 bestanden, 2 übersprungen; RCT-Zieltor mit Regel V an gleich aus (siehe Einschränkung) |

## M1: Auswahl unverändert

| Datensatz | Studien im Zieltor | gleiche ids | Zeilen gleich bis auf Feld | verloren |
|---|---|---|---|---|
| A1 | 10 | ja | ja | 0 |
| S3 | 20 | ja | ja | 0 |
| S2 | 3 | ja | ja | 0 |
| IQ | 6 | ja | ja | 0 |

Eine Kontrolle gegen die Review-Zeilen der Läufe gehört nicht zu Regel V
und wurde nicht wiederholt. Sie steht in `ergebnis.md`.

## M2: Entwurfsfälle

| Studie | gewählt | vermerkte Alternativen (r, latent) |
|---|---|---|
| PMC8516329 | −0,321 | −0,367, −0,483, −0,182 (alle nicht latent) |
| PMC13645706 | −0,54 | −0,70 (nicht latent) |
| PMC13506468 | −0,39 | −0,44 (**nicht** als latent erkannt) |
| PMC13856045 | −0,381 | −0,411 (latent) |

Das Feld `latent` ist bei PMC13506468 falsch negativ. Der Volltext nennt −0,44
als CFA-Korrelation, im Variablentext steht davon nichts. Das ist die schon
bekannte Grenze (siehe Vorregistrierung von Regel G); das Feld ist rein
informativ.

## M3: Güte der Vermerke

Gezählt sind alle 8 Vermerke aus A1 und IQ. S3 und S2 haben keinen. Die
Einordnung habe ich allein vorgenommen, am Volltext, ohne zweite Person.
„Unklar“ zählt als Rauschen. Die Klassen sind: **b** berechtigt, **R**
Rauschen.

| Studie | Datensatz | Alternativen | Einordnung |
|---|---|---|---|
| PMC8516329 | A1 | 3 | 3 b: andere FFMQ-Facetten × PSS, Tabelle am Volltext geprüft |
| PMC9257563 | A1 | 4 | 4 b: andere FFMQ-Facetten × PSS, Tabelle am Volltext geprüft (OBS −0,029 gewählt) |
| PMC13645706 | A1 | 1 | 1 b: andere PSS-Dimension (Self-Efficacy) |
| PMC13506468 | A1 | 1 | 1 b: −0,44 ist die CFA-Korrelation desselben Paares |
| PMC13856045 | A1 | 1 | 1 b: latentes Modell desselben Paares |
| PMC12470879 | IQ | 9 | 1 b (IQ × Notendurchschnitt, Stichprobe ohne Migrationshintergrund), 8 R (IQ-Noten-Diskrepanz × Lebenszufriedenheit gehört nicht zur Frage) |
| PMC7589140 | IQ | 2 | 1 b (Leseverständnis), 1 R (Lesegeschwindigkeit Nichtwörter, unklar) |
| PMC5175510 | IQ | 1 | 1 b (Arithmetik statt Arabisch, anderes Schulfach) |

- **Studienebene:** 8 von 8 Vermerken haben mindestens eine berechtigte
  Alternative.
- **Alternativenebene:** 13 von 22 sind berechtigt (59 %). Das Rauschen
  liegt fast vollständig bei PMC12470879 (8 von 9).
- Die Vorregistrierung ordnet „Vermerke“ zu, ohne zwischen Studien- und
  Alternativenebene zu unterscheiden. Beide Lesarten erfüllen das Soll.
- **Anteil an den Studien im Zieltor:** A1 5 von 10 (50 %), IQ 3 von 6
  (50 %), S3 0 von 20, S2 0 von 3. Bei A1 und IQ ist jede zweite Studie
  vermerkt. Das ist knapp an dem Punkt, an dem ein Vermerk für die Review
  nichts mehr aussagt. Nach der Vorregistrierung ist das ein Anlass zu
  überarbeiten, kein Ausschluss. Bei A1 sind die Vermerke aber fast alle
  berechtigt.
- **Nicht lösbar durch Regel V:** PMC12470879 bleibt bei der
  Migrationshintergrund-Teilstichprobe (r = 0,31). Die Gesamtstichprobe
  würde eine Regel für Teilgruppen brauchen, nicht für Gleichstände.

## Beobachtung am Rand: möglicherweise gleiche Stichprobe

PMC9257563 (Replikationsstudie) und PMC8516329 haben dieselbe Zahl n = 524
und dieselben FFMQ-Facetten × PSS-Werte (−0,321, −0,483, −0,182, −0,367). Das
spricht dafür, dass beide Arbeiten dieselben Daten nutzen. PMC9257563 stand
nicht in der Review von Lauf 1, also fließt nichts doppelt in den Pool.
Sollte eine künftige Auswahl beide enthalten, wäre das ein Doppelzählungs-Fall.
Ich habe das nicht weiter untersucht.

## M4: Tests und RCT

- Volle Testsuite: 2256 bestanden, 2 übersprungen.
- RCT-Zieltor auf DB-Kopien von zwei Läufen mit Regel V an und aus
  verglichen: dexmedetomidin 4 Studien, ondansetron 0 Studien, jeweils
  identisch.
- **Einschränkung:** Für diese Läufe lag keine `begriffe.json` vor. Ich habe
  das PICO aus `lauf.json` als Begriffe genommen. Beim Ondansetron-Lauf
  bleibt dadurch das Zieltor leer, der Vergleich dort zeigt also nichts.
  Gestützt wird die RCT-Unberührtheit vor allem durch den Code: der Vermerk
  läuft nur im Beobachtungspfad (`beobachtend`). Byteidentische
  Manuskripte habe ich nicht neu gerendert, weil Regel V den
  Manuskript-Text nicht berührt.

## Was offen bleibt

1. **Die Anzeige in der Review** gibt es nicht. Das Feld liegt an der
   Zielzeile, aber niemand sieht es. Ohne Anzeige hat Regel V nur in
   `abnahme_vermerk.json` Wirkung.
2. **Die hohe Vermerkquote** (50 % bei A1 und IQ) sollte im ersten
   neuen Projekt beobachtet werden, wie vorregistriert.
3. **Einordnung ohne zweite Person.** Die Einordnung ist meine, nicht
   unabhängig.
