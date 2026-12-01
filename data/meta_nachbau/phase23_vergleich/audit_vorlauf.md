# Audit vor dem ersten Modellaufruf — Phase 23

**Status: bestanden** (26/26 Prüfungen bestanden)

Kein Modellaufruf. Die Prüfung ist lesend; sie belegt die Vergleichbarkeit, nicht die Wirksamkeit.

| # | Frage | Status | Befund |
|---|---|---|---|
| 1a | Sind die vier vertragsfaehigen Effekte unabhaengig bewertbar? | bestanden | Jeder Effekt hat einen eigenen Vertrag und eine eigene Goldzeile und ist separat bewertbar; S001/S004 im Vision-Lauf, S007 nicht. Die vier Effekte sind aber keine vier unabhaengigen Studien: drei Studien, S007 zweimal. Der Lauf umfasst n=2 aus zwei Studien. |
| 1b | Ist S007 ein gleichwertiger vierter Effekt? | bestanden | Nein. S007 hat kein PDF, und SE_diff ist aus dem 95%-CI abgeleitet; der Validator akzeptiert nur `berichtet`. S007 ist kein einfacher vierter Effekt, sondern eine andere Extraktionsaufgabe. |
| 1c | Traegt die Quelle die zwei Lauf-Effekte? | bestanden | S001/R001 und S004/R001 haben alle Pflichtfelder in der Goldzeile; beide PDFs sind vorhanden. |
| 2a | Sind die Goldreferenzen fuer A und B identisch? | bestanden | Der Runner liest je Effekt genau eine Goldzeile (`gold = ALLE_GOLD[ident]`) und uebergibt dieselbe Zeile an beide bewerte-Aufrufe. |
| 2b | Beeinflusst Gold die Konstruktion? | bestanden | Eine manipulierte Goldzeile aendert nur die Bewertung, nicht Auswahl, Freigabe, Codes, Effekt oder Kandidaten. |
| 3a | Erzeugen Plan und Runner denselben B1-Prompt? | bestanden | Beide importieren `prompt_b_bauen` aus `phase23_prompts`; der Plan protokolliert den instanziierten Prompt samt Hash. |
| 3b | Ist Bedingung A der unveraenderte Phase-19-Prompt? | bestanden | Die A1-Hashes stimmen mit den in Phase 19 gespeicherten Prompt-Hashes ueberein. |
| 3c | Sind Modell, Temperatur und Promptfunktion identisch? | bestanden | Beide Bedingungen nutzen dasselbe Modell, dieselbe Temperatur, dieselbe maximale Tokenzahl, dieselbe Seitenrenderung und dieselbe Promptfunktion. Der Unterschied ist der Promptinhalt: A1 identifiziert die Struktur, B1 listet Kandidaten zum Vertrag. B hat damit zwei Kandidatenquellen (B1+B2); das ist die Intervention, kein Messfehler, muss aber im Bericht stehen. |
| 4a | Werden Antworten, Kandidaten und Entscheidungen getrennt abgelegt? | bestanden | Der Runner schreibt pro Aufruf Prompt, Rohantwort, Kandidaten und Meta getrennt; die Entscheidung steht in `ergebnis.json`. `bewerte` schreibt nichts und veraendert keine Kandidaten. |
| 4b | Existiert noch kein Laufergebnis? | bestanden | Vor dem ersten Aufruf darf keine Ergebnisdatei existieren; sonst waere der Bericht nach dem Lauf geschrieben. |
| 5a | Veraendert die Auswertung die Kandidaten? | bestanden | Zweimaliges Parsen derselben Rohantwort liefert denselben Pool; `bewerte` veraendert ihn auch mit manipuliertem Gold nicht. |
| 5b | Steht der Blindcheck vor jedem Modellaufruf? | bestanden | Vor jedem der vier moeglichen Aufrufe (A1, A2, B1, B2) wird der instanziierte Prompt gegen die Goldtokens geprueft; bei einem Treffer bricht der Runner ab. |
| 5c | Enthaelt der B1-Prompt Goldwerte? | bestanden | Der instanziierte B1-Prompt fuer S001 enthaelt keinen Goldwert. |
| 5d | Wird ein HTTP-Fehler begrenzt wiederholt? | bestanden | Ein Fehler wird einmal wiederholt; die globale Obergrenze von zehn Versuchen wird eingehalten. |
| 6a | Ist die Vergleichseinheit vor dem Lauf festgelegt? | bestanden | Nachtrag 01 legt die Prioritaet (falsche Freigabe vor Abdeckung), die quellenbasierte Klasse 2/4 und die aktuelle Hashliste fest. |
| 6b | Ist der Bericht auf den Vorlauf-Audit umgestellt? | bestanden | Der Bericht verweist auf Nachtrag 01 und den Audit, weist Klasse 4 mit zwei Effekten und die korrekte Enthaltung mit 0,0 aus. |
| 6c | Sind die alten fuenf Klassen korrigiert? | bestanden | Klasse 2 ist leer; S001/R001 und S004/R001 sind Klasse 4, weil ihre Quelle die Pflichtfelder traegt. Die korrekte Enthaltung ist 0,0, nicht 1,0. |
| 6d | Bestaetigt der Trockenlauf die neue Klassifikation? | bestanden | Beide Phase-19-Antworten sind Klasse 4: Die Quelle traegt den Effekt, die Antwort nicht. |
| 7 | Sind die fuenf Klassen korrekt operationalisiert? | bestanden | Klasse 1 prueft die ausgewaehlten Werte; ein falscher ausgewaehlter Wert ergibt Klasse 3. Ohne Antwort und mit belegbarer Quelle ergibt Klasse 4, ohne Belegbarkeit Klasse 2. Eine Freigabe ohne Tabellenpruefung ergibt Klasse 3, nicht Klasse 1. |
| 7b | Kann ein Pool-Satz eine fehlende Tabelle verdecken? | bestanden | Ein beliebiger Paper-Satz ist keine Tabellen-Caption. Sechs korrekte Werte ohne Tabelle plus ein nicht ausgewaehlter Distraktor mit Paper-Satz ergeben Klasse 3, nicht Klasse 1. |
| 7c | Erzwingt Klasse 1 den gedruckten Zeitpunkt? | bestanden | S004 druckt `post`; ein fehlender oder unbestimmter Zeitpunkt ist dort Klasse 3. S001 ist quellenstill und bleibt die dokumentierte Ausnahme. |
| 7d | Ist eine Satz-Tabelle mit Nummer eine Caption? | bestanden | `Table 2 shows...` traegt die richtige Nummer, ist aber keine gedruckte Caption. Die Auswahlpruefung verlangt Caption-Form. |
| 7e | Wird `Table 2.1` als `Table 2` akzeptiert? | bestanden | Die Untertabelle bleibt in der ID erhalten; `Table 2.1` ist nicht `Table 2`. `Table shows...` ist ohne Nummer/Punkt keine Caption. |
| 8 | Sind die eingefrorenen Hashes aktuell und dokumentiert? | bestanden | Die Praeregistrierung nennt fuer phase22_kern und phase22_tests aeltere Hashes. Beide sind durch Abweichung 03 bzw. Nachtrag 01 dokumentiert; alle anderen Hashes stimmen. |
| 8b | Prueft der Runner eine vollstaendige Hashliste? | bestanden | Die Hashliste umfasst Code, Schema, PDFs und Textlayer; eine Teilmenge ohne phase22_kern wird abgelehnt. |
| 8c | Bricht der Preflight bei kaputtem JSON sauber ab? | bestanden | Ein defektes `eingefroren.json` ergibt einen Befund statt eines Absturzes. |

Die Rohdaten stehen in `audit_vorlauf.json`; die Hashliste für den Runner-Preflight in `eingefroren.json`.
