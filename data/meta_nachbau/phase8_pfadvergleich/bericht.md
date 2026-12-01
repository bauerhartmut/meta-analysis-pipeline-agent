# Phase 8: Offener LLM-/Vision-Pfad gegen den starren Textpfad

## Fragestellung

Die Hypothese lautete: Der stark deterministische, schema-gebundene Pfad
drückt die Extraktionsleistung. Eine offenere Technik (freier Prompt, Bild-
lesung) müsse bessere Ergebnisse liefern. Geprüft wurde das an zwei belegten
Fehlerfällen, nicht an einem Wunschszenario.

## Testaufbau

Derselbe Endpunkt wie im Harness (`hessian.ai/qwen3-vl-30b-a3b-instruct-awq`),
`temperature: 0.0`, aber ein **offener** Prompt: Tabellenstruktur mit
Bildunterschrift, Spaltenköpfen, zusammengefassten Kopfzeilen und Zeilen —
kein festes Feldschema. Die Sollwerte standen **nicht** im Prompt.

Der Gegenspieler ist der bestehende Pfad, dokumentiert in
`phase3_msd_messung.json` und `pipeline_extraktion_phase5.json`.

| Fall | Seite | Aufgabe | Was der bestehende Pfad liefert |
|---|---|---|---|
| A: S001 Tabelle 1 | 7 | Ärme trotz belegter Zellen zuordnen | 20/20 Zellen belegt, **0** Armzuordnungen (`mit_arm: 0`) |
| B: S002 Tabelle A.11 | 28 | Vorzeichen der gepoolten Effekte | liest **+0,001 / +0,059**, gedruckt ist **−0,001 / −0,059** |

## Ergebnis

### Fall A (S001, umbrochener Spaltenkopf „Claude M" / „(SD)")

Die offene Lesung hat die Struktur, an der der deterministische Parser
scheitert, **korrekt rekonstruiert**:

```
columns: ["Condition", "Claude M (SD)", "Human M (SD)",
          "Difference (95% CI)", "t (df)", "p"]
Overall: 67.52 (20.21) | 59.91 (19.44) | +7.61 [4.66, 10.56] | 5.06 (695)
```

Damit ist die Zuordnung LLM-Arm ↔ Human-Arm richtig, die der Parser nicht
hinbekommt. Aber:

* **eine Zahl falsch**: gedruckt `35.36 (27.79)`, gelesen `35.36 (27.93)` —
  also 5 von 6 Armzahlen korrekt.
* **die Ausgabe ist nicht parsebar**: Es fehlt die schließende Klammer der
  `tables`-Liste (`...}]}}`). `json.loads` scheitert an Zeichen 606.
* die Wiederholung mit identischem Prompt ist **zeichengleich** (607 Bytes,
  derselbe Fehler) — der Fehler ist reproduzierbar, nicht Rauschen.

### Fall B (S002, drei Tabellen auf einer Seite)

Die Werte wurden inhaltlich richtig gelesen (`−0.001`, `−0.059`), aber die
Ausgabe ist **entartet**:

* Die Tabelle A.11 wird **achtmal** wiederholt, bis das Token-Limit (1600)
  greift und die Antwort mitten im Objekt abbricht.
* Zellinhalte schlucken die Zeilenlabels (`["Binary DVs", "-0.001", ...]`),
  `caption` erscheint doppelt im selben Objekt.
* Ergebnis: 4083 Zeichen, nicht parsebar.

Der starre Prompt des Harness (`_EXTRACT_PROMPT`) verhindert genau diese
Entartung — er ist die Antwort auf einen beobachteten Defekt, nicht Willkür.

## Befund

Die Hypothese ist in dieser einfachen Form **widerlegt**, in einer präziseren
Form bestätigt.

1. **Offenheit hilft bei Layout.** Wo die Schwierigkeit in der
   Tabellenstruktur liegt (umbrochene, zusammengefasste Köpfe), liest das
   offene Bild den Zusammenhang richtig, den der deterministische Parser
   verliert. Das ist ein echter, belegter Vorteil.
2. **Offenheit allein liefert keine verwertbare Ausgabe.** Beide Antworten
   sind unparsebar; eine ist entartet. Ohne Schema- und Strukturprüfung ist
   das Ergebnis für die Pipeline wertlos — schlimmer als eine leere Zeile,
   weil es plausible Zahlen mit falschem Wert (27,93) enthält.
3. **Der Engpass ist nicht „zu viel Determinismus", sondern die falsche
   Arbeitsteilung.** Der Textpfad liest S002 mit falschem Vorzeichen, obwohl
   `-0.001` im Textlayer steht — ein Prompt-/Orientierungsproblem, kein
   Visionproblem. Bei S001 findet der Parser alle Zellen und scheitert nur an
   der Kopfzeile — ein Layoutproblem, das Vision löst.

Die produktive Richtung ist deshalb **hybrid**: offene Lesung für die
Struktur, danach dieselbe deterministische Prüfung wie heute (Schema,
Doppellesung, Zellabgleich gegen den Textlayer, Dubletten- und
Wiederholungserkennung). Nicht „deterministisch gegen offen", sondern offene
Lesung **innerhalb** der Prüfschranken.

## Grenzen

* Zwei Fälle, drei Aufrufe. Das ist eine Probe, keine Messung mit
  Stichprobenumfang; Aussagen über Fehlerraten sind damit nicht möglich.
* `temperature: 0.0` machte Fall A zeichengleich reproduzierbar — ob das für
  andere Seiten gilt, ist ungeprüft.
* Fall B zeigt zusätzlich eine Modellgrenze (Wiederholungsschleife), nicht nur
  eine Promptfrage.
* Die Seiten wurden mit 150 dpi gerendert; ob höhere Auflösung den Zahlendreher
  (27,79 → 27,93) behebt, wurde nicht geprüft.
* Kein Produktionscode geändert. Der starre Prompt in
  `research_agent/research/vision_table.py` verlangt `label, effect, se,
  ci_low, ci_high` und **keine Arme/Fallzahlen** — er könnte Fall A
  grundsätzlich nicht lösen. Das ist ein Befund, kein Umbau.

## Kosten

| Aufruf | Prompt-Tokens | Completion-Tokens | Gesamt |
|---|---:|---:|---:|
| A (S001) | 2256 | 293 | 2549 |
| A Wiederholung | 2256 | 293 | 2549 |
| B (S002) | 2256 | 1600 (Limit) | 3856 |
| **Summe** | | | **8954** |

Reproduzierbar mit `python scripts/phase8_vision_probe.py`
(rendert und fragt) bzw. `--trocken` (nur rendern, kein Aufruf).
