# Plan: Benchmark mit und ohne Skills

Festgelegt am 2026-12-20, **vor dem ersten Modellaufruf**.

**Frage:** Liest das Modell Korrelationen mit den Skills richtiger als ohne?

**Studien:** 22 Arbeiten aus den heruntergeladenen Volltexten. Keine gehört zu den 40, an denen die Skills
entwickelt wurden. 18 drucken einen passenden Wert, 4 nicht; dort ist die Enthaltung richtig. Aufgenommen sind
Arbeiten mit gedruckter Korrelation zwischen Handynutzung und Schlaf, die sich eindeutig lesen lässt, dazu vier
Arbeiten ohne passenden Wert als Falle. Die Auswahl hat die KI getroffen, bevor sie Modellantworten kannte.

**Drei Anweisungen, je ein Aufruf pro Studie (66 Aufrufe):**

| Name | Was das Modell bekommt |
|---|---|
| heute | der unveränderte Prompt des Programms, mit seiner Grenze von 24000 Zeichen |
| neutral | ganzer Text und dasselbe Ausgabeformat wie die Skills, aber keine Regeln |
| skill | ganzer Text, Ausgabeformat und die drei Skills |

„skill gegen heute“ zeigt den Nutzen gegenüber dem jetzigen Stand. „skill gegen neutral“ zeigt, ob die Regeln
selbst helfen oder nur der längere Text und das klare Format.

**Modell:** gwdg/qwen3.5-397b-a17b, Temperatur 0, höchstens 8192 Ausgabe-Token. Technisch fehlgeschlagene Aufrufe
werden einmal nachgeholt, fertige Antworten nie wiederholt.

**Hauptmaß:** Anteil richtiger Fälle. Richtig heißt: exakt der gedruckte Wert mit Vorzeichen, oder Enthaltung bei den
vier Arbeiten ohne Wert. Getrennt gezählt werden „falsch“ (ein falscher Wert) und „offen“.
„heute“ wird wohlwollend gewertet: Ein richtiger Wert unter mehreren Zeilen genügt.

**Nebenmaße:** Fallzahl, Korrelationsart, Richtung der Schlafskala, und ob die Codeprüfung falsche Werte bestätigt.

**Als Erfolg gilt**, wenn „skill“ mehr richtige **und** nicht mehr falsche Fälle hat als die Vergleichsanweisung.
Bei 22 Fällen sind nur große Unterschiede statistisch belastbar; der exakte McNemar-Test wird mitgeteilt.

**Grenzen:** Die Vergleichswerte hat eine KI gelesen, kein Mensch bestätigt. Das Thema ist dasselbe wie bei der
Entwicklung. Die Skills werden nach dem Lauf nicht angepasst und erneut an denselben Studien gemessen.
