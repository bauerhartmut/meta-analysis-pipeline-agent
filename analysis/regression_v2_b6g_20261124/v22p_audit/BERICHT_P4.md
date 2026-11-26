# Bericht P4 — Registerkontext-Audit

Datum: 26.11.2026 · Auftrag: P4a–P4d · Status: **abgeschlossen, read-only**

Kurzfassung: Die Registerkontexte sind nicht falsch, aber **systematisch anders
strukturiert als die Tabellen**. In 188 geprüften Records ist genau einer
konsistent, zwei weichen nur im Namen ab, 48 sind strukturell verschieden und 137
nicht entscheidbar. Formale Armvertauschungen gibt es keine; in 59 Records ist der
„Comparator" aber gar kein Kontrollarm, sondern eine zweite aktive Bedingung.

## 1. Auditmenge (P4a)

| Größe | Wert |
| --- | --- |
| Records geprüft | **188** |
| davon in der P2-Menge | 148 |
| Dokumente | 29 (28 aus P2 + PMC5976949) |
| Records mit Tabellenkandidaten | 152 |
| Records ohne Tabellenkandidaten | 36 |

Die 36 Records ohne Kandidaten liegen in Dokumenten, deren Tabellen nur als
Abbildung vorliegen — dort ist nichts zu vergleichen, das ist der
`insufficient_evidence`-Fall in Reinform.

Jeder Record hat ein Inventar aus Registerangaben und, getrennt davon, je Tabelle
die Armkandidaten, Outcomekandidaten und Zeitpunkte mit Fundstelle
(`v22p_04_inventar.json`). Das Register führt **keinen Zeitpunkt** (Yun-Schema);
Zeitpunkte stehen ausschließlich in der Tabelle.

## 2. Klassifikation (P4b/P4c)

Genau ein Status je Record. Regel: der **Arm entscheidet**; Strukturunterschied
und Konflikt können aus der Outcome-Dimension eskalieren, „nicht entscheidbar"
nicht — ein Record ohne belegten Arm ist nicht konsistent, nur weil das Outcome
passt.

| Status | Records | Anteil |
| --- | --- | --- |
| `consistent` | 1 | 0,5 % |
| `naming_difference` | 2 | 1,1 % |
| `structural_difference` | 48 | 25,5 % |
| `conflicting` | 0 | 0,0 % |
| `insufficient_evidence` | 137 | 72,9 % |

Getrennt nach Dimension:

| Dimension | consistent | naming | structural | insufficient |
| --- | --- | --- | --- | --- |
| Arm | 1 | 2 | 48 | 137 |
| Outcome | 23 | 37 | 0 | 128 |

Der Unterschied ist der Kern des Befunds: **Outcomes lassen sich in 60 von 188
Fällen belegen (32 %), Arme nur in 51 (27 %) — und davon sind 48 strukturell
anders, nicht nur anders benannt.**

## 3. Einzelfälle

### PMC4319071 (6 Records)

Tabelle 1 nennt drei Arme: `Control n=434`, `Basic n=459`, `Plus n=456`. Das
Register nennt zwei: „Individual cognition and self-regulation processes
intervention" und „Intervention + targeting environmental-level factors" (bei
113/115 gegeneinander als Comparator). Es gibt also **drei Tabellenarme gegen
zwei Registerarme**, und die Zuordnung Basic/Plus ist nur über den Studientext
belegbar, nicht über die Namen.

- 110, 111, 112, 114 → `structural_difference`: ein Registerarm ohne Tabellenanker.
- 113, 115 → `insufficient_evidence`: der Comparator ist kein Kontrollarm,
  sondern die andere aktive Bedingung; `Control` aus der Tabelle wird im Register
  nicht genannt.
- Folge für P2/P3: Alle sechs Records gehören zu den 20 SE-Ankern. Vier davon
  liegen in `structural_difference`, zwei in `insufficient_evidence`.

### PMC5976949 (4 Records, Prioritätsfall außerhalb der P2-Menge)

Die Tabellen führen **keine Armspalten**, sondern p-Wert-Vergleiche:
`p control-GDM1`, `p control-GDM2`, `p GDM1-GDM2`. Die Arme (Kontrolle, GDM1,
GDM2) stehen im Register und im Fließtext, nicht im Kopf.

- 363, 364, 366 → `insufficient_evidence` (kein Armkandidat mit starkem Signal).
- 365 → `structural_difference`, mit einem **falschen Treffer**: „GDM1 …" wurde
  über `teilmenge` auf `p control-GDM1` gebunden. Das ist eine Vergleichsspalte,
  kein Arm — daraus folgt Empfehlung 3.

### PMC5459456 (12 Records)

Tabelle: `ACCF group`, `ACVC group`, `ACVC-HA group`. Register: ACVC-HA plus
`control`. Beide Registerarme erhalten einen Anker, aber die Tabelle führt einen
**dritten Arm derselben Kopfstufe**, den das Register nicht nennt → 12 ×
`structural_difference` mit Begründung „Tabelle fuehrt 1 weiteren Arm derselben
Kopfstufe: ['ACCF group']".

## 4. Auswertung (P4d)

**Anteile:** siehe Tabelle in Abschnitt 2.

**Vertauschte oder falsch zugeordnete Arme:** 0 formale Fälle — keine
Rollenvertauschung (Intervention als Kontrolle gelistet und umgekehrt), keine
Verschmelzung (beide Registerarme auf denselben Tabellenarm), keine identischen
Registerarme. Aber: in **59 von 188 Records (31,4 %)** nennt der Comparator keine
Kontrollrolle, sondern eine aktive Bedingung („other educations", „Usual PE and
sport programmes", „GDM2 …", „Individual cognition …"). Das ist keine
Fehlzuordnung, sondern eine andere Studienanlage — erklärt aber, warum die
Tabelle mit ihrem `Control`-Arm nicht passt.

**Wirkung auf P2:** Von den 29 gebundenen Zahl-hypothesen liegen **11 in
`structural_difference`-Records und 18 in `insufficient_evidence`-Records, keine
einzige in einem konsistenten Record.**

**Wirkung auf P3:** 181 Namensbindungen, 46 davon in der Auditmenge; **21 (46 %)**
liegen in Dokumenten mit Strukturunterschied. Die Namensauflösung trifft also
überwiegend auf Register, deren Armzahl nicht zur Tabelle passt.

**Die 20 SE-Anker:** 9 in `structural_difference`, 2 in `insufficient_evidence`,
0 in `consistent`/`naming_difference`.

## 5. Antwort auf die Leitfrage

Der Registerkontext ist **nicht die Reparatur, die P2/P3 braucht**. Er ist
inhaltlich korrekt — er beschreibt die Studie oft genauer als die Tabelle —, aber
er beschreibt sie **anders**: mit beschreibenden Namen statt Codenamen, mit drei
Armen statt zwei, und in einem Drittel der Fälle mit einem aktiven Vergleich
statt einer Kontrolle. Eine automatische Korrektur der Registerdaten wäre falsch
und ist durch den Auftrag ausgeschlossen.

## 6. Empfehlung: welche Änderungen an P2/P3 tatsächlich nötig sind

Keine Implementierung in P4; das Folgende ist die begründete Liste.

1. **Nicht nötig: weitere Namensarbeit.** P3 deckt ab, was sprachlich geht; die
   48 strukturellen Fälle sind keine Sprachfrage. Keine neuen Synonymlisten.
2. **Nötig (klein): Vergleichsspalten ausschließen.** In P3 muss ein Kandidat aus
   dem Kopf verworfen werden, wenn er ein p-Wert-Muster trägt (`p …`, `p =`,
   `p-value`, `95 % CI`). Beleg: PMC5976949, falscher Teilmenge-Treffer auf
   `p control-GDM1`. Aufwand: eine Regel plus zwei Tests.
3. **Nötig (mittel): Zeilenidentität in der P2-Signatur.** Die Signatur braucht
   Label-Kern oder Gruppenzeile, sonst kollidieren zwei Zeilen derselben Tabelle
   — das ist der Grund, warum P3 mit mehr Aliasen 26 statt 29 Bindungen erreicht.
4. **Nötig (mittel): Armzahl als Strukturmerkmal.** P2/P3 sollten je Dokument die
   Zahl der Tabellenarme (Kopfstufe) mit der Zahl der Registerarme vergleichen und
   bei Abweichung `structural_difference` melden, statt eine Bindung zu versuchen.
   Beleg: PMC4319071 (3 gegen 2), PMC5459456 (3 gegen 2). Das ist bereits im
   Auditmodul implementiert und könnte unverändert übernommen werden.
5. **Nicht nötig: Änderung an V2.0, Scorer, Formeln oder Gold.** Der Audit ändert
   keine Zahl, er erklärt nur, wo die Bindungen herkommen.

**Reihenfolge mit Begründung:** zuerst (2) und (4), weil beide klein sind und
sofort falsche bzw. aussichtslose Bindungen verhindern; dann (3), weil es die
Kollisionen adressiert, die P3 messbar gemacht hat. (1) und (5) bleiben gestrichen.

## 7. Grenzen

Read-only: keine Registerdaten korrigiert, keine Bindung neu erzeugt, P2/P3
unverändert und reproduzierbar. Kein Netz, keine Modellaufrufe, keine
Goldänderung. Die Klassifikation stützt sich auf Namenssignale und
Tabellenstruktur; wo beides schweigt, steht `insufficient_evidence` und nicht
eine Vermutung.
