# Abweichung 04 von der Präregistrierung

**Zeitpunkt:** vor dem ersten Modellaufruf. Es gab keinen Aufruf.
**Betroffen:** B1-Prompt, gemeinsame Promptfunktion, Ablage und Preflight.
**Neue Hashes:** `scripts/phase23_prompts.py`
`d96397f51bdc21d22a29448693a007c7f9d24c08471c307471723281765c21cc`;
`scripts/phase23_auswertung.py`
`d8d2af07ee279a921ebfef45821193c4f63467d0addeed5ba14e0d8085cd85b4`;
`scripts/phase23_lauf.py`
`6a89f178821cc3b050281bfd726a88e0d672c0fe4d330fdcf800c8f5ee3424cf`;
`scripts/phase23_plan.py`
`4254ad4ec2be59ee73cab9ea45ba297b0e2986fd8c8d3c0d3f1fef9302b61346`;
`scripts/phase22_tests.py`
`7a67aa77121eb9070829ba260e58051d07e468b192a995acf7b800ff1f571c25`.

Die Präregistrierung bleibt unverändert. Dieser Nachtrag dokumentiert eine
Korrektur, die vor dem ersten Aufruf nötig war: Plan und Runner erzeugten
nicht denselben B1-Prompt.

## 1. Der Plan protokollierte einen anderen Prompt als der Runner

Der Plan setzte die Zielgröße roh ein:

```
target outcome: compliance rate (Compliance rate)
```

Der Runner normalisierte die wortgleiche Klammer:

```
target outcome: compliance rate
```

Der im Plan gespeicherte B1-Hash `35b414bf…` gehörte damit **nicht** zu dem
Prompt, den der Runner tatsächlich gesendet hätte. Das ist genau die Art
Fehler, die einen Lauf replaybar aussehen lässt, ohne es zu sein.

Die Normalisierung ist inhaltlich richtig: `compliance rate (Compliance
rate)` ist eine doppelte Bezeichnung, keine Einheit. Bei S004 bleibt
`policy support (5-point Likert scale)` unverändert, weil die Klammer eine
Einheit nennt.

## 2. Eine Promptfunktion statt zwei

`scripts/phase23_prompts.py` enthält jetzt:

- die einzige Vorlage `PROMPT_B`,
- `zielgroesse_sauber()`,
- `prompt_b_bauen()`,
- `sha()`.

Plan und Runner importieren dieselbe Funktion. Der Plan schreibt den
instanziierten Prompt und dessen Hash; der Runner erzeugt ihn mit demselben
Aufruf. Damit kann der Hash nicht mehr auseinanderlaufen.

Neue B1-Hashes nach der Vereinheitlichung:

| Effekt | alt (Plan) | neu (Plan = Runner) |
|---|---|---|
| S001/R001 | `35b414bf…` | `c04b94a7…` |
| S004/R001 | `ba16120d…` | `ba16120d…` (unverändert) |

S004 ist unverändert, weil seine Zielgröße keine wortgleiche Klammer trägt.

## 3. Tests, Gegenbeispiele, Trockenlauf

| Prüfung | Ergebnis |
|---|---|
| Phase 22, T1–T15 | **16/16** |
| Phase 23, Gegenbeispiele | **7/7** |
| Plan, acht Aufrufe | **keine Probleme** |
| Trockenlauf | **2 × Klasse 4**, keine Freigabe |
| Rückvergleich Phase 19 | **Klasse 4 = 2**, Klasse 2 = 0, korrekte Enthaltung 0,0 |

Der Trockenlauf ist kein Ergebnis des Vergleichs. Er zeigt nur, dass die
Kette mit den gespeicherten Antworten läuft und dass die alte Extraktion an
denselben Stellen scheitert wie in Phase 22.

## 4. Was sich sonst geändert hat

- **Getrennte Ablage:** Rohantwort (`.antwort.txt`), Kandidaten
  (`.kandidaten.json`), Meta (`.meta.json`) und Entscheidung
  (`ergebnis.json`) sind getrennte Dateien. Die Kandidatendatei ist ein
  reiner Parse der Antwort und wird vor jeder Goldberührung geschrieben.
- **Blindcheck im Runner:** Jeder instanziierte Prompt wird vor dem Aufruf
  gegen die Goldtokens geprüft; bei einem Treffer bricht der Lauf ab.
- **Hash-Preflight:** `--go` prüft `eingefroren.json` und bricht bei einer
  Abweichung vor dem Netz ab.
- **Quellenbasierte Klasse 2/4:** Siehe `nachtrag_01.md`. Das ist eine
  Präzisierung der Auswertung, keine neue Validatorregel.
- **Tabellenbeleg nur aus der Auswahl:** Ein nicht ausgewählter Kandidat mit
  einer Paper-Zeile als `tabelle` darf keine fehlende Tabellenzuordnung
  verdecken. Eine Caption ohne Nummer muss mit `Table`/`Tabelle` beginnen und
  wortgleich im Quelltext stehen; ein beliebiger Satz ist keine Caption.
- **Retry:** Ein HTTP-Fehler wird einmal wiederholt; global höchstens zehn
  Versuche. Das ist die Obergrenze aus der Präregistrierung §8.
- **Zeitpunkt:** S004 druckt `post`; ein fehlender oder unbestimmter
  Zeitpunkt ist dort Klasse 3. S001 ist quellenstill und bleibt die
  dokumentierte Ausnahme.
- **Caption-Form:** `Table 2 shows...` trägt die richtige Nummer, ist aber
  keine gedruckte Caption und ergibt Klasse 3.
- **Exakte Tabellen-ID:** `Table 2.1` ist nicht `Table 2`; die Untertabelle
  bleibt in der ID erhalten und ergibt Klasse 3.
- **Pflichtliste:** Der Runner verlangt eine feste Liste; eine Teilmenge der
  Hashliste besteht den Preflight nicht. Ein defektes `eingefroren.json`
  ergibt einen Befund statt eines Absturzes.

## 5. Warum das keine nachträgliche Ergebnisanpassung ist

Es gibt kein `ergebnis.json` und keinen Modellaufruf. Die Änderung behebt
einen Widerspruch zwischen zwei vor dem Lauf geschriebenen Artefakten. Sie
macht den Vergleich strenger, nicht günstiger: Der Plan kann nicht mehr einen
Prompt hashweise behaupten, den der Runner nicht sendet.
