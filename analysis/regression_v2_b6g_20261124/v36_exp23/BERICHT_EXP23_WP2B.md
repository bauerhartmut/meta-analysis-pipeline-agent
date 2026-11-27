# E23 WP2b — Armmodell: Design, Offline-Prototyp, Ergebnis

Datum: 2026-11-27 · offline, kein Modellaufruf · Gold, Scorer und Pipeline unverändert
· Skript `e23_arm.py` · Grundlage: korrigierter Audit (436 Vollketten, 539 Armprobleme)

## 1. Architektur des Modells

Vier Ebenen, jede Zuordnung trägt ihre Fundstelle:

| Ebene | Umsetzung im Prototyp | Evidenz |
| --- | --- | --- |
| 1 Design-Absatz | Sätze mit `randomized / allocated / assigned / divided into / groups were` | Satztext |
| 2 Armidentität | voller Name, Zerlegung in Komponenten (`A or B`, `A / B`, `A and B`), gemeinsame Komponenten entfernt, Kontrollwörter | Namensteil |
| 3 Tabellenstruktur | **nur Spaltenköpfe** binden; Zeilenschilder sind Charakteristika, keine Arme; `total/overall` ausgeschlossen | Kopftext |
| 4 Evidenzverknüpfung | jede Bindung speichert Regel, Kopf/Satz und Arm; keine Bindung ohne Beleg | `beleg`-Feld je Zelle |

Bewusste Enthaltung: keine Bindung, wenn zwei Arme passen, wenn nur ein Zeilenschild
passt, oder wenn der Wert in einem Satz steht, der einen Arm nennt (siehe 4.).

## 2. Trennung vor der Regelarbeit

Split über `sha256(doc_id) mod 100`, festgelegt vor der ersten Regel:

| Menge | Records | Dokumente |
| --- | --- | --- |
| dev | 153 | 50 % |
| val | 134 | 25 % |
| test | 92 | 25 % |

Kein Dokument liegt in zwei Mengen; alle Records eines Dokuments bleiben zusammen.

## 3. Ergebnis

| Menge | Bindungen | richtig | Precision | neue Vollketten |
| --- | --- | --- | --- | --- |
| dev | 22 | 20 | **90,9 %** | 2 |
| val | 6 | 3 | 50,0 % | 3 |
| test | 4 | 0 | 0,0 % | 0 |
| **val + test (gehalten)** | **10** | **3** | **30,0 %** | 3 |

Alle 5 neuen Vollketten (Wert typkorrekt, Arm gebunden, Zeitpunkt belegt) werden vom
eingefrorenen Stand auch richtig extrahiert — der Gewinn liegt in der **Belegbarkeit**,
nicht in neuen Treffern.

Von 539 Armproblemen sind damit **32 gebunden** und **5 zusätzlich voll belegbar**.
Das ist der entscheidende negative Befund: Der deterministische Weg erschließt nicht
538 Zellen, sondern fünf.

## 4. Verworfene Regeln und warum

| Regel | Ergebnis | Grund |
| --- | --- | --- |
| Arm aus dem Wert-Satz | val-Precision 6,8 % | Ein Satz, der genau einen Arm nennt, sagt nicht, dass der Wert zu ihm gehört (Summen, Gegenarm) |
| Design-Satz über Zeilenschild | 0 Bindungen | Zeilenschilder der Tabellen sind Charakteristika, keine Gruppennamen |
| Ausschluss über die zweite Spalte | 0 Bindungen (streng) | In der strengen Fassung müssen beide Köpfe Arme nennen; im Audit war genau diese Regel die Quelle der 8 unbelegten Vollketten |

## 5. Fehleranalyse der gehaltenen Fälle

Die 7 Fehlgriffe auf val/test haben eine gemeinsame Ursache: **Kopf-Spalten-Fehler**.

Beispiel `yun2024:512` (val): Zielarm `intervention`, gebunden wurde `comparator`, Beleg
`Spaltenkopf nennt Arm: Placebo (N = 121)`. Der Kopf, den der Parser der Zielspalte
zuordnet, gehört zur Placebo-Spalte. Die Zelle steht in der richtigen Zeile, aber unter
dem falschen Kopf — ein Alignment-Fehler der Tabellenstruktur, kein Armfehler.

Vier weitere Fälle (`yun2024:487–490`) sind identisch: Zielspalte `intervention`,
Kopf `Placebo`. Ein Modell über Armnamen kann das nicht reparieren; erst muss die
Spaltenzuordnung stimmen.

Zweite Fehlerklasse: gemischte Kopfzeilen (`Placebo / (N = 357)`), bei denen ein
Zellwert als Kopf geparst wurde.

## 6. Was das für die Architekturfrage bedeutet

Der Befund stützt die vorgeschlagene Richtung, aber mit anderer Reihenfolge als
erwartet:

1. **Nicht die Arm-Semantik ist der Engpass, sondern die Tabellenstruktur.** Solange
   Kopf und Spalte nicht verlässlich gepaart sind, wird jede Armzuordnung — regelbasiert
   oder per Modell — auf dem falschen Kopf operieren. Das ist deterministisch prüfbar
   und braucht kein Modell.
2. **Regelbasierte Armzuordnung rechtfertigt keinen Ausbau.** 90,9 % auf dev, 30 % auf
   gehaltenen Daten, +5 Vollketten: Die Regel lernt die Entwicklungsmenge, nicht das
   Problem.
3. **Für die 539 Armprobleme bleibt semantisches Verständnis nötig** — aber es sollte
   erst nach (1) gemessen werden, sonst schreibt man dem Modell Fehler zu, die der
   Parser macht.

## 7. Grenzen

* 10 gehaltene Bindungen sind zu wenig für eine belastbare Precision-Schätzung; das
  Intervall ist breit (eine Bindung mehr oder weniger verschiebt sie um 10 Punkte).
* Der Split ist dokumentbasiert, aber die Dokumente stammen aus einem Korpus mit
  wiederkehrenden Tabellenformaten; ein Testdokument mit gleichem Layout ist keine
  echte Generalisierung.
* Der Gold-Arm ist selbst nicht immer eindeutig (Beispiel `yun2024:337`: Gold
  `intervention` für eine Untergruppe „normale Nierenfunktion", während beide
  Spaltenköpfe „Lixisenatid" heißen).
* Nur Klasse C wurde bearbeitet; Zellen mit falscher Wertposition (56) und
  Zeitpunktlücken (338) blieben unberührt.

## 8. Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_arm.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v36_exp23/e23_arm.py --pruefen
```

`e23_arm_pruefung.json`: 5 von 5 bestanden (drei Mengen, jede Bindung mit Beleg, keine
Bindung ohne Arm, keine CJK, Audit-Hash unverändert).

| Datei | Inhalt |
| --- | --- |
| `e23_arm.jsonl` | 32 Bindungen, je Zelle Split, Regel, Beleg, Gold-Arm, Richtigkeit |
| `e23_arm.json` | Zusammenfassung je Menge und Regel |
