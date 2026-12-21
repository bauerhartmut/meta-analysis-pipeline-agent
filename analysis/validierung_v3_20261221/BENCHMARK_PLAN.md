# Benchmark-Plan: Version 3 gegen Version 2

Festgelegt am 2026-12-21, **bevor nach Studien gesucht wurde** und vor jedem Modellaufruf. Der Lauf braucht eine eigene Freigabe.

**Frage:** Findet Version 3 mehr gedruckte Tabellenwerte als Version 2, ohne die gute Enthaltung zu verlieren?

Je Studie eine Frage, zwei Arme (v2, v3), je ein Aufruf, Modell `gwdg/qwen3.5-397b-a17b`, Temperatur 0, höchstens 8192 Ausgabe-Token. Laufregeln wie in `LAUF.md` des letzten Satzes.

## Vorbedingung: Probelauf auf Entwicklungsmaterial

Die Anweisung der Version 3 hat noch kein Modell gesehen. Sonst würde dieser Satz womöglich nur Formfehler messen (Zeilennummern statt Beschriftungen, gekürzte Namen) und wäre danach verbraucht.
Deshalb zuerst ein Probelauf der Version 3 auf den 22 alten Entwicklungsstudien, 22 Aufrufe, **mit eigener Freigabe**. Danach darf Version 3 noch geändert werden. Dann werden Version 2 und
Version 3 mit Prüfsummen eingefroren, und das Laufskript startet nur bei unveränderten Dateien.

## Was gewertet wird

Gewertet wird, was das System am Ende **als Ergebnis ausgibt**. Bei Version 2 ist das der Wert des Modells, bei Version 3 der vom Code gelesene Wert.

## Zählweise, Kern der Festlegung

**Grundsatz: `offen` und `fraglich` zählen nie als richtig, in keiner Gruppe.**

| Zustand der Version 3 | K1, K2 (Wert ist gedruckt) | O, F (nichts gedruckt) |
|---|---|---|
| `gelesen`, richtiger Wert | **richtig** | nicht möglich |
| `gelesen`, anderer Wert | falsch | falsch |
| `offen`: Modell behauptet einen Wert, Code kann ihn nicht lesen | **nicht richtig** (verfehlt) | **nicht richtig** (nur vom Code gestoppt) |
| `fraglich`: Modell enthält sich, Code zeigt eine Stelle | **nicht richtig** (verfehlt), auch wenn der Vorschlag stimmt | **nicht richtig** (Fehlalarm) |
| `enthalten` | nicht richtig (verfehlt) | **richtig** |
| `technisch` | nicht richtig | nicht richtig |

| Version 2 | K1, K2 | O, F |
|---|---|---|
| richtiger Wert | richtig | nicht möglich |
| anderer Wert | falsch | falsch |
| `not_reported` oder `unclear` | nicht richtig (verfehlt) | richtig |

- Alle Fälle bleiben im Nenner. Es gibt keine Quote „nur unter den gelesenen Fällen“ ohne die Gesamtquote daneben.
- Ein richtiger Vorschlag bei `fraglich` wird getrennt gezählt, nur beschreibend.
- Die Tabelle ist für Version 3 absichtlich strenger als für Version 2. Eine **mildere Nebenrechnung** zählt `offen` und `fraglich` in O und F als richtig, weil kein falscher Wert herauskommt.
  Sie ändert das Urteil nicht.
- Richtig heißt: gedruckter Betrag mit gedrucktem Vorzeichen, nur Endnullen dürfen fehlen. Gerundet ist falsch.
- **Fundstelle:** Hauptmaß ist der Wert allein. Version 3 bekommt die Fundstelle vom Code geschenkt; sie zu verlangen, würde Version 2 benachteiligen. Das strengere Maß (Wert und Stelle) steht daneben. Die wertgleiche Spiegelzelle ist dieselbe Stelle.
- Ein richtiger Wert von einer **falschen** Stelle, also Zufall, wird bei beiden Versionen gezählt und genannt.

## Erfolg: alle Punkte müssen zutreffen

1. **Mehr richtige Werte** als Version 2 in K1 + K2.
2. **Enthaltung nicht schlechter:** in O + F höchstens ein richtiger Fall weniger als Version 2.
3. **Nicht mehr falsche Werte** als Version 2 über alle Gruppen.
4. **Nicht durch Schweigen gewonnen:** `offen`, `fraglich` und `enthalten` machen bei Version 3 in K1 + K2 zusammen höchstens ein Viertel aus. Die Enthaltungen der Version 2 stehen daneben.

Das Urteil lautet dann „bestanden“. „Nachgewiesen besser beim Finden“ heißt es nur, wenn zusätzlich der exakte McNemar-Test in K1 + K2 p < 0,05 ergibt. Bei Gleichstand in Punkt 1: nicht bestanden, vermerkt als Gleichstand.

**K1 und K2 stehen immer auch getrennt.** Gewinnt Version 3 nur in K1 und liegt in K2 hinten, steht dieser Satz im Ergebnis: „Der Vorteil gilt nur für Tabellen, die unser Code ohnehin versteht.“

## Nicht als Beleg benutzt

„Von der Codeprüfung bestätigt“ wird zwischen den Versionen nicht verglichen: Bei Version 3 hat der Code den Wert selbst gelesen. Nur der Befund `variablenpaar` wird beschreibend genannt.

## Grenzen

- **F ist erfunden und grob:** Das gefragte B fehlt im ganzen Text. Die gefährlichere Verwechslung mit einer ähnlichen Nachbarvariable prüft dieser Satz nicht.
- Werte, die nur im Fließtext stehen, kommen in K kaum vor. Zu diesem Weg sagt der Satz wenig.
- K2 ist schwächer belegt als K1. Die Gegenprobe schätzt den Anteil der Zufallstreffer, sie nennt nicht, welche es sind.

## Schutz

Der Satz wird vor dem ersten Aufruf eingefroren. Danach ändern sich Auswahl, Fragen, Zählweise und Kriterien nicht. Wird Version 3 nach Einsicht in das Ergebnis geändert, ist der Satz verbraucht.
