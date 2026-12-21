# Ergebnis: Version 2 gegen neutrale Anweisung auf 21 fremden Studien

Lauf am 2026-12-21, vom Nutzer freigegeben, nach `../validierung_offene_meta_20261221/BENCHMARK_PLAN.md` und `LAUF.md` (Stand `23fe74e`). 42 Aufrufe, alle beantwortet,
keine Wiederholung, nichts abgeschnitten, 574.518 Eingabe- und 35.400 Ausgabe-Token. Modell: gwdg/qwen3.5-397b-a17b.

**Urteil nach den vorab festgelegten Kriterien: bestanden, alle vier Punkte.** Version 2 bleibt trotzdem aus.

| | Version 2 | neutral |
|---|---|---|
| richtige Fälle (21) | **17** (81 %, 58 bis 95 %) | 9 (43 %, 22 bis 66 %) |
| richtig enthalten, wenn nichts gedruckt ist (10) | **10** | 4 |
| richtig bei gedrucktem Wert (11) | 7 (64 %, 31 bis 89 %) | 5 |
| davon nur der Wert, ohne Blick auf die Fundstelle | 7 | 7 |
| unnötig enthalten (11) | 1 | 1 |
| falsche Angaben (21) | 3 | 11 |
| davon von der Codeprüfung bestätigt | 0 | 0 |

In 8 Fällen war nur Version 2 richtig, in keinem nur neutral (exakter McNemar-Test p = 0,008). Zählt ein richtiger Wert mit anderer Fundstelle als richtig, steht es
17 zu 11 (p = 0,031), das Urteil bleibt gleich. Ebenso ohne die vier strittigen Studien: 13 zu 7 von 17.

## Was das heißt

- **Der Gewinn liegt bei der Enthaltung.** 6 der 8 zusätzlichen richtigen Fälle sind Studien ohne gedruckten Wert, 2 sind genauere Fundstellen.
- **Beim Finden des Werts ist Version 2 nicht besser:** beide 7 von 11.
- **Vorzeichen:** Bei allen 7 richtigen Beträgen stimmte es, in beiden Armen. Von den drei Studien mit umgekehrtem Vorzeichen in der Datei traf das Modell nur eine im
  Betrag; dort war es richtig. Zum Umgang mit solchen Fällen sagt der Lauf also wenig.
- **Codeprüfung:** Kein falscher Wert wurde bestätigt, 2 der 3 falschen wurden als widersprüchlich erkannt, der dritte blieb offen. Bestätigt wurden aber auch
  nur 2 der 7 richtigen Werte.
- **Vorhergesagter Konflikt:** trat nicht ein. PMC9906901 (Unterskala) und PMC9252439 (Extraversion) sind mit Version 2 richtig.

## Die vier Fehler der Version 2

Nach dem Lauf am Original nachgesehen: Die Referenz stimmt in allen vier. Alle betreffen Korrelationsmatrizen, bei allen vier lag auch neutral daneben.

| Studie | Fehler |
|---|---|
| PMC8008141 | richtige Zeile der Einsamkeit, aber Spalte einer anderen Variable (obere/untere Hälfte verwechselt); Codeprüfung: widersprüchlich |
| PMC8961269 | nennt eine leere Zelle als Fundstelle und liefert den letzten Wert einer Nachbarzeile; Codeprüfung: widersprüchlich |
| PMC9243527 | Spalte 1 ist eine andere Variable; Codeprüfung: nicht prüfbar |
| PMC7455172 | nennt im Grund die richtige Zelle und behauptet trotzdem, der Wert fehle |

## Grenzen

Wenige, eher leichte Fälle, 16 von 21 zu Einsamkeit. Auch bei diesen Tabellen waren 4 von 11 Werten nicht richtig. Für schwierigere Tabellen ist eher weniger zu erwarten.
Wird Version 2 wegen dieser Fehler geändert, ist der Satz verbraucht. Eine verbesserte Fassung braucht neue, ungesehene Studien.

`nachweis.json` enthält Klassen und Prüfsummen aller Antworten, keine Werte.
