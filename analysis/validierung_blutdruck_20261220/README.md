# Validierungssatz Blutdruck

20 frei verfügbare Originalstudien zu körperlicher Aktivität und Blutdruck bei Erwachsenen, um Version 2 später auf einem fremden Thema zu
prüfen. **Kein Goldstandard:** Alle Referenzwerte sind ungeprüfte Vorschläge einer KI. Es gab noch keinen Modellaufruf.

## Für die prüfende Person

1. Nur diese README und `pruefbogen_mensch.csv` öffnen. **Jede andere Datei in diesem Ordner kann verraten, ob oder welcher Wert gedruckt ist.**
   In Excel die Spalten als Text behandeln und als „CSV UTF-8“ speichern, sonst verschwinden Nullen und Minuszeichen.
2. Je Zeile den Artikel über den Link öffnen. Gesucht ist die einfache Korrelation zwischen den beiden genannten Größen.
3. `einschluss_erfuellt`: ja, nein oder unklar. Nötig sind Teilnehmende ab 18 Jahren, Aktivität und Blutdruck je Person gemessen.
   `korrelation`: Zahl genau wie gedruckt, mit Vorzeichen. `korrelation_status`: gefunden, nicht berichtet oder unklar.
   Regressionsgewichte, partielle Korrelationen und Korrelationen von Veränderungen gelten nicht. Ist eine Angabe mehrdeutig, bitte
   „unklar“ eintragen und den Grund nennen.
4. `fundstelle`: Tabelle mit Zeile und Spalte oder der Abschnitt. Ist ein Messzeitpunkt gefragt, gilt nur dieser.
5. `fallzahl`: Personen hinter genau dieser Korrelation; sonst die endgültige Stichprobe. Nichts berechnen.
6. `korrelationsart`, `bedeutung_hoher_werte`, `umpolung`: nur was im Artikel steht, sonst „nicht berichtet“. Zweifel nach `unsicher_weil`.

Leere Pflichtfelder lehnt das Auswertungsskript ab. Wenn der Bogen fertig ist, nennt `python auswerten.py bogen` alle Lücken auf einmal. Steht ein Wert im
Artikel mehrfach, listet es die Stellen auf; die richtigen bitte als Koordinate in `korrelation_fundstelle` ergänzen. Zeilen mit „gilt NICHT an“ bitte einzeln bestätigen:
Eine vergessene richtige Stelle würde später als Fehler des Modells zählen.

Reihenfolge: Bogen ausfüllen, per Commit sichern, erst dann mit den KI-Vorschlägen vergleichen. Danach meldet `einfrieren.py` den Bogen und das Siegel als
verändert. Das ist erwartet.

Ob ein Wert überhaupt gedruckt ist, steht absichtlich nicht im Bogen.

## Dateien

| Datei | Inhalt |
|---|---|
| `AUSWAHLREGELN.md` | Regeln vor der Auswahl, dazu Auslegungen und Abweichungen |
| `suche.json`, `studienliste.csv` | alle 493 Treffer; Ein- und Ausschluss mit Grund, DOI und Lizenz |
| `manifest.json` | Quelle, Datum und Prüfsumme jedes Volltexts; die Texte liegen lokal in `volltexte/` |
| `fragen.csv` | die 20 Fragen, wie sie das Modell bekommt |
| `pruefbogen_mensch.csv` | leerer Bogen für die menschliche Prüfung |
| `referenzwerte_ki_vorschlag.csv`, `fundstellen_ki_vorschlag.csv` | KI-Vorschläge mit Fundstellen und verwechselbaren Werten |
| `BENCHMARK_PLAN.md`, `anweisung_neutral.md` | vorab festgelegter Plan und Vergleichsanweisung |
| `AUSWERTUNG.md`, `auswerten.py`, `test_auswerten.py` | Auswertung mit Festlegungen und Tests an erfundenen Daten |
| `version2_eingefroren.json`, `pruefsummen.json` | eingefrorener Stand; `python einfrieren.py` prüft beides |

Koordinaten wie `T2 R9 C6` zählen Kopfzeilen mit und stammen aus dem XML-Leser. `P15` ist der fünfzehnte Absatz dort.
