# Abstinenz-Diagnose UI-Demo (Dexmedetomidin vs Placebo, POD)

Stand 2026-12-11, read-only gegen `review.json` und den Volltext-Cache
(`lauf.db`). 40 Abstinenzen, davon 5 mit inzwischen angelegter Zeile; hier
die 35 Studien ohne Zeile. Einordnung nach Tabellenueberschriften und
Tabellenzeilen des Volltexts; die Volltexte beginnen mit den Tabellen, Titel
und Abstract fehlen im Cache.

Der gespeicherte Grund ist fuer 33 der 35 derselbe ("keine Tabellenzeile mit
zwei Ereigniszellen und aufloesbaren Armnamen"). Er unterscheidet nicht
zwischen "keine Primaerstudie" und "Zahlen da, aber nicht gelesen".

## A. Keine Primaerstudie - Abstinenz richtig (22)

| Art | Anzahl | Studien |
|---|---|---|
| Review / Metaanalyse / Leitlinie | 15 | PMC13747511, PMC13506365, PMC12895303, PMC13338558, PMC13299697, PMC13264202, PMC12149363, PMC12803695, PMC13539719, PMC12729251, PMC12539297, PMC13777149, PMC13319371, PMC12366164, PMC13066290 |
| Studienprotokoll (noch keine Ergebnisse) | 5 | PMC13311750, PMC13085266, PMC11552596, PMC13349078, PMC13110604 |
| Beobachtungsstudie (POD gegen kein POD) | 1 | PMC12571290 |
| Nur Abstract im Cache (1.761 Zeichen) | 1 | PMC12169004 |

## B. Primaerstudie, andere Fragestellung - Abstinenz richtig (3, 1 unklar)

| Studie | Vergleich laut Text |
|---|---|
| PMC13543350 | Suvorexant gegen Placebo |
| PMC11846162 | Anti-inflammatorisches Buendel gegen Kontrolle |
| PMC12495960 | Esketamin+Dexmedetomidin gegen Kontrolle (Kombination) |
| PMC13585183 | "Experimental Group" gegen Kontrolle, 16/158 vs 12/158 - Intervention im Cache nicht benannt (unklar) |

## C. Passende Studie, Zahlen gedruckt, von der Lesung verpasst (5, 1 unklar)

| Studie | gedruckt | warum verpasst |
|---|---|---|
| PMC12691621 | Dexmedetomidine (n=174) 32 (18.4) vs Placebo (n=174) 57 (32.8) | Outcome-Muster aus der PICO ("Postoperative", "surgery") trifft 23 Zeilen; die richtige Zeile hat ein Zeitfenster ("within 5 day"), die PICO keins - sie faellt raus, 22 andere bleiben -> "nicht eindeutig" |
| PMC12922267 | Group D 9 (9.78) vs Group C 19 (20.88), n=92/91 | Legende in Klammerform ("placebo (Group C)") nicht aufgeloest |
| PMC13723177 | DEX 5 (14.3) vs Control 13 (37.1), placebo-kontrolliert | Ergebnistabelle ohne n im Kopf; n steht nur in Table 1 |
| PMC10902989 | Total 40 / Dex 20 / Placebo 20 (12.5/12.6/12.4 %) | Total-Spalte: drei Zahlen statt zwei |
| PMC11080087 | Dex 3 (8.3%) / Propofol 8 (22.2%) / Placebo 2 (5.6%) | dreiarmig; Dex gegen Placebo waere lesbar |
| PMC13033707 | C 26 / W 13 / WD 7 | dreiarmig, Armbedeutung W/WD im Cache nicht belegt (unklar) |

## D. Zahlen nur im Fliesstext oder nicht auffindbar (3)

PMC12636140 (vier Gruppen C, D1-D3, POD-Zahlen nur im Text), PMC13374933
(Group A/B, Intervention nicht belegt), PMC13160344 (keine POD-Zahlen
gefunden).

## Folgerung

22 + 3 Abstinenzen sind richtig. Mindestens 5 sind verpasste Studien mit
gedruckten, passenden Zahlen - das sind mehr als die zwei korrekt
gepoolten Zeilen. Die Abstinenz ist hier ueberwiegend kein Lesefehler,
sondern ein Screening-Thema (Reviews und Protokolle haetten nicht in den
Volltext-Schritt kommen muessen) plus vier konkrete Lesegrenzen:
Zeitfenster-Filter, Klammer-Legende, n nur in Table 1, Total-/Mehrarm-Spalten.
