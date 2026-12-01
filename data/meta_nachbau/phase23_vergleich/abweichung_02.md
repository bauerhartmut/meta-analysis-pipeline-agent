# Abweichung 02 von der Präregistrierung

**Zeitpunkt:** vor dem ersten Modellaufruf. Es gab keinen Aufruf.
**Betroffen:** Auswertungsregeln; neu `scripts/phase23_lauf.py`.
**Neuer Hash `scripts/phase22_kern.py`:**
`81586089c463584c4b63a1033c6c9712afdc0f0a5e286f899069db42c1c7925f`

Die Präregistrierung bleibt unverändert. Diese Datei ergänzt drei Punkte, die
sie offen ließ, und zwar bevor ein Wert gelesen wird.

## 1. Es gab keinen Runner

Der Bericht sagte „bereit". Das war falsch: Der Plan konnte die acht Prompts
beschreiben, aber niemand konnte sie erzeugen — A2 und B2 entstehen erst aus
der Antwort von A1 bzw. B1.

`scripts/phase23_lauf.py` schließt die Lücke:

- `--trocken` fährt die ganze Kette ohne Netz (Prompt → Antwort → Kandidaten
  → Resolver → Validator → Konstruktion) mit den gespeicherten
  Phase-19-Antworten. Ergebnis: beide Effekte abgelehnt, Ursachen benannt.
- `--go` ruft das Modell auf — **nur** wenn zusätzlich
  `PHASE23_FREIGABE=1` gesetzt ist. Ohne beides kein Netzzugriff.
- Rohantworten landen unter `rohdaten/`, das Ergebnis in `ergebnis.json`.

Der Trockenlauf ist kein Ergebnis des Vergleichs. Er zeigt nur, dass die Kette
läuft und dass die alte Extraktion an denselben Stellen scheitert wie in
Phase 22.

## 2. `zeitpunkt: "unbestimmt"` war eine Falle

Der Vertragsprompt bietet ausdrücklich `<pre|post|unbestimmt>` an. Der
Validator wertete `unbestimmt` als Widerspruch (`V5`) — ein Modell, das
ehrlich „nicht angegeben" sagt, wäre durchgefallen, während Schweigen
belohnt worden wäre.

Neu: Nur ein **bestimmter**, abweichender Zeitpunkt widerspricht. Fehlend,
`unbestimmt`, `unklar` und `nicht_verfuegbar` sind keine Aussage gegen den
Vertrag, sondern eine Lücke. S001, Table 1 druckt keinen Zeitpunkt — dort
wäre die alte Regel zum Verhängnis geworden.

## 3. Tabelle ohne Nummer

Die Primärmetrik verlangt „Tabelle entspricht dem Vertrag". S004s Caption
trägt die Nummer `Table 2` in der Zeile darüber; ein Modell kann sie
weglassen, und dann war bisher `tabelle_pruefbar: false` bei gleichzeitiger
Freigabe — eine Lücke in der Bewertung.

Regel jetzt: Nennt der Kandidat keine Nummer, gilt die Tabelle als belegt,
wenn seine Caption **wortgleich im Quelltext des Papers** steht (erste 40
Zeichen, whitespace-normalisiert). Dann ist es eine echte gedruckte Caption
dieses Papers, nur ohne Nummer. Steht sie nicht dort, bleibt die
Tabellenprüfung offen und der Effekt zählt in Klasse 5, nicht als korrekt.

Geprüft: S004 mit Nummer → belegt, ohne Nummer → belegt, erfundene Caption →
nicht belegt. Die Regel belohnt keine Halluzination.

## 4. Klassenzuordnung ohne `kand[0]`

`phase23_auswertung.py` bewertete den ersten Kandidaten des Pools. Bei
mehreren Kandidaten konnte das eine korrekte Antwort als Fehler zählen. Jetzt
werden nur Kandidaten der Vertragszeile bewertet, und ein Feld gilt als
korrekt, wenn **ein** Wert dieses Feldes stimmt.

## Wirkung

| Prüfung | Stand |
|---|---|
| Phase 22, T1–T14 | 15/15 |
| Phase 23, Gegenbeispiele | 7/7 |
| Trockenlauf | läuft, Exit 0 |
| `phase22_lauf.py` | neu erzeugt, `pruefungen.json` aktualisiert |

Die Schlussfolgerungen aus Phase 22 ändern sich nicht; die Datei
`pruefungen.json` ist jetzt wieder das, was der committete Code erzeugt.
