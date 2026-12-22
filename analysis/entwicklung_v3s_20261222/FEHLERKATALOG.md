# Fehlerkatalog: woraus der Skill gebaut ist

Stand 2026-12-22, nur lesend erstellt, ohne Modellaufruf. Quellen: Satz vom 2026-12-21 ([ergebnis.json](../validierung_offene_meta_20261221/ergebnis.json)),
Skill-Benchmark ([ERGEBNIS.md](../skill_benchmark_20261220/ERGEBNIS.md)) und Probelauf der Version 3 ([ERGEBNIS.md](../probelauf_v3_20261222/ERGEBNIS.md)).
Diese Studien sind damit **Entwicklungsmaterial**. Belegen kann der Skill nur ein ungesehener Satz.

## Satz vom 2026-12-21: dieselben vier Fehler bei Version 2 und ohne Regeln

Version 2 und die Anweisung ohne Regeln scheitern an denselben 4 von 11 Studien mit gedrucktem Wert. Die Regeln der Version 2 haben die Enthaltung verbessert, nicht das Finden.

| Studie | Art der Tabelle | was das Modell tat | Fehlerklasse | Version 3 mit richtigen Beschriftungen |
|---|---|---|---|---|
| PMC8008141 | nummerierte Matrix, Spalten nur „1“ bis „5“ | Zeile der gefragten Variable mit der Spalte einer dritten Variable | Zählfehler in nummerierter Matrix | Code liest den richtigen Wert |
| PMC8961269 | nummerierte Matrix, obere Hälfte gefüllt | Zelle der leeren Hälfte, Wert dort nicht gedruckt | Zählfehler, Hälfte verwechselt | Code liest den richtigen Wert |
| PMC9243527 | nummerierte Matrix | Spalte der Nachbarvariable statt der gefragten | falsche Partnervariable (Name der Frage weicht vom Druck ab) | Code liest den richtigen Wert |
| PMC7455172 | nummerierte Matrix | Zelle in der Begründung genannt, aber enthalten | gefragter Name genauer als der gedruckte, deshalb unnötig enthalten | Code liest den richtigen Wert mit „Loneliness (UCLA)“ und „Self-rated healthd“; ohne den Fußnotenbuchstaben „d“ bleibt es `offen` |

„Version 3 mit richtigen Beschriftungen“ heißt: Die Beschriftungen wurden hier von Hand eingesetzt, um die Obergrenze des Codes zu prüfen. Kein Modell war beteiligt.
**Berichtigung (2026-12-22, vor jedem Modellaufruf):** Daraus folgte hier zunächst, Version 3 löse Zählfehler durch ihren Aufbau. Das stimmt nur, wenn das Modell die richtigen
Beschriftungen nennt. Mit den damals wirklich genannten Beschriftungen liest Version 3 bei PMC8008141 und PMC9243527 den **falschen Wert als `gelesen`**, siehe
[nachspielen.py](nachspielen.py). Deshalb kam die Prüfung der Zuordnung dazu.

 Der Code verlangt den Fußnotenbuchstaben mit; Skill und Rückfrage sagen das, der Code bleibt unverändert. Was bleibt, ist das **Zuordnen der Variablen** zu ihrem gedruckten Namen.

## Entwicklungsstudien Smartphone und Schlaf

| Studie | Fehler | Fehlerklasse |
|---|---|---|
| PMC10914330, PMC12622686 | Tabelle genannt, die beide Variablen nur mit anderen korreliert; der Wert steht im Text | falsche Fundstelle, Text nicht gelesen |
| PMC11431134 | überflüssige weitere Beschriftung | Formfehler (Code zeigt seither einen Kandidaten) |
| PMC13570035 | Wortlaut der Überschrift als Beschriftung | Formfehler (Code behandelt das seither) |
| PMC8817630 | Teilwert statt Enthaltung (in einer älteren Fassung) | Teilskala |
| PMC11884112 | Regressionswert (Anweisung ohne Regeln) | falsches Maß |
| PMC12920586 | fremde Spalte als gefragte Variable | Nachbarvariable |

## Was daraus gebaut wurde

- **Arbeitsablauf** ([finden.md](../../research_agent/meta/extraktion_skills/v3s/finden.md)): erst Namen und Messung jeder Variable klären, dann alle Kandidaten in Tabellen und Text
  sammeln, jeden prüfen, dann wählen oder enthalten. Allgemeine Fehlerklassen, erfundene Beispiele, keine Studie, kein Wert.
- **Eine Rückfrage** ([lader.py](../../research_agent/meta/extraktion_skills/v3s/lader.py)): Kann der Code nicht ablesen (`offen`), bekommt das Modell den Grund des Codes
  zurück, einmal. Kein Wert, keine Zeile, keine Spalte. Ohne Rückfrage bleiben Fälle, in denen das Modell die Stelle getroffen hat (leere oder unlesbare Zelle,
  verschiedene Hälften): Dort würde eine Rückfrage nur zum Raten drängen.
- **Prüfung der Zuordnung** ([zuordnung.py](../../research_agent/meta/extraktion_skills/v3s/zuordnung.py)): Druckt dieselbe Tabelle eine Beschriftung, die mehr Wörter der gefragten
  Variable trägt als die gewählte, wird nicht gelesen, sondern nachgefragt. Der Code wählt nie selbst um. Ohne gemeinsames Wort und ohne bessere Wahl bleibt der Wert, vermerkt als „unbelegt“.
- **Gekürzte Beschriftungen** werden ergänzt, wenn nur ein in der Fußnote erklärter Buchstabe oder ein Klammerzusatz fehlt und genau eine gedruckte Beschriftung passt.
- **Rückfrage auch bei `fraglich`:** Enthält sich das Modell, obwohl der Code passende Beschriftungen sieht, nennt die Rückfrage diese Beschriftungen, nie den Wert.
- Version 3 selbst ist unverändert. Version 3 mit Skill benutzt ihren Code zum Ablesen.

## Nachgespielt mit gespeicherten Antworten, ohne Modellaufruf

| Antworten | Version 3: richtig / falsch | mit Zuordnungsprüfung: richtig / falsch |
|---|---|---|
| Probelauf Version 3, 22 Studien | 17 / 0 | 17 / 0 |
| Version 2, 21 Studien | 18 / 2 | 18 / 0 |
| ohne Regeln, 21 Studien | 12 / 2 | 12 / 0 |

Alle vier falschen Antworten (zwei Studien, je zwei Anweisungen) werden zu `offen`, kein richtiger Wert geht verloren. Bei Beschriftungen, die auf übliche Art gekürzt sind,
liest der Code 155 von 529 Zellen, vorher 0, davon 0 falsch. **Kein Beleg:** Die Prüfung wurde an genau diesen Studien entwickelt.
