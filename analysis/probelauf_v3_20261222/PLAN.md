# Probelauf der Version 3 auf den 22 Entwicklungsstudien

Festgelegt am 2026-12-22, **vor dem ersten Modellaufruf**. Freigegeben vom Nutzer: 22 Aufrufe. Vorbedingung aus
[BENCHMARK_PLAN.md](../validierung_v3_20261221/BENCHMARK_PLAN.md).

## Zweck und Grenze

Der Lauf zeigt, ob die Anweisung der Version 3 mit einem echten Modell funktioniert: Trifft es die gedruckten Beschriftungen, und wie oft liest der Code danach sauber ab?
Er beweist nicht, dass Version 3 besser ist. Die 22 Studien sind Entwicklungsmaterial, und die Vergleichswerte in
[gold.py](../skill_benchmark_20261220/gold.py) hat eine KI gelesen, kein Mensch geprüft.

Die 30 ungesehenen Studien aus `validierung_v3_20261221` werden nicht berührt. Version 2 und 3 bleiben im Programm ausgeschaltet; `aktiv=True` steht nur in diesem Skript.

## Aufruf

Je Studie ein Aufruf: Anweisung der Version 3 ([anweisung.md](../../research_agent/meta/extraktion_skills/v3/anweisung.md)), Frage aus `gold.py` (`a`, `b`) und Volltext mit Koordinaten.
Modell `gwdg/qwen3.5-397b-a17b`, Temperatur 0, 8192 Ausgabe-Token, JSON-Format, ohne Nachdenken. Senden, Sichern und Wiederholen wie in
[LAUF.md](../validierung_offene_meta_20261221/LAUF.md): Antworten einzeln und unverändert in `antworten/`, die ganze Antwort des Anbieters in `lauf/roh/`, höchstens 2 Versuche.
Die Prüfsummen aller 22 Anfragen stehen vorher in `prompts.json`.

## Was gezählt wird

Jede Studie bekommt genau einen Zustand der Version 3: `gelesen`, `offen`, `fraglich`, `enthalten`, `technisch`. Alle 22 bleiben im Nenner.

| Zustand | 18 Studien mit gedrucktem Wert | 4 Studien ohne passenden Wert |
|---|---|---|
| `gelesen`, gleicher Wert wie `gold.py` | richtig | nicht möglich |
| `gelesen`, anderer Wert | falsch | falsch |
| `offen` | nicht richtig | nicht richtig |
| `fraglich` | nicht richtig; ob der Vorschlag stimmt, wird getrennt genannt | nicht richtig (Fehlalarm) |
| `enthalten` | nicht richtig | richtig |
| `technisch` | nicht richtig | nicht richtig |

`PMC12835080` (drei Wellen) zählt wie in `gold.py`: Eine begründete Enthaltung („unclear“) gilt dort als richtig.

**Getrennt ausgewiesen, nur beschreibend:**

1. **Beschriftung gedruckt:** Wie oft nennt das Modell eine Tabelle mit Beschriftungen, die der Code in dieser Tabelle wiederfindet? Gezählt über die Antworten mit Tabellenfundstelle.
2. **Code liest sauber ab:** Wie oft wird aus einer solchen Antwort `gelesen`? Und wie oft ist der gelesene Wert der aus `gold.py`?
3. **Gründe für `offen` und `fraglich`**, wie der Code sie nennt, je Studie.
4. Fundstelle im Text statt in einer Tabelle, Fallzahl und Abbrüche (abgeschnittene Antworten, technische Fehler).
5. Zum Vergleich der Arm `skill` aus dem Skill-Benchmark vom 2026-12-20 auf denselben 22 Studien (21 von 22 richtig). Er hatte eine andere Anweisung und eine mildere Zählweise;
   der Vergleich ist kein Test.

## Danach

Version 3 darf nach diesem Lauf noch geändert werden; das ist sein Zweck. Jede Änderung wird mit Anlass begründet. Die 22 Studien gelten danach als gesehen für Version 3 und
taugen nicht mehr als Beleg für sie. Kein weiterer Aufruf ohne neue Freigabe.
