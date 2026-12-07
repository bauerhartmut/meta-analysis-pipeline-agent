# Auftrags-Zustandsmaschine und Aufrufprotokoll

Stand 2026-12-06. Modul `benchmark_v2/scripts/auftragsstatus.py`, verdrahtet in
`benchmark_v2/scripts/41_v8_lauf.py`. Kein Netzlauf, keine Modellaufrufe.

## Anlass — zwei Defekte, beide belegt

1. **Fehlschlag klebte.** Der alte Runner schrieb auch eine leere Antwort in
   `antworten.jsonl` und uebersprang beim naechsten Start jede vorhandene
   Zeile. Ein einmal verlorener Auftrag kam nie wieder dran — im 190er-Lauf
   betraf das 20 Auftraege.
2. **Lauf meldete Erfolg trotz Ausfall.** `41_v8_lauf.py` endete mit
   `ENDE: ok 170, Fehlschlaege 20` und Exit 0. Ein Aufrufer konnte den
   Unterschied zwischen vollstaendig und unvollstaendig nicht sehen.

Dazu kam eine Wiederholungsregel ohne Fehlerklasse: vier identische Versuche,
kein Jitter, kein `Retry-After`, kein Bezug auf `finish_reason`.

## Gemessener Replay der 20 Ausfaelle

`python benchmark_v2/scripts/auftragsstatus.py --journal
benchmark_v2/experiments/v8/run_190/journal.jsonl`

| Beobachtung | Wert |
| --- | ---: |
| Auftraege im Journal | 190 |
| ok | 170 |
| endgueltig verloren (im Journal; spaeter nachgeholt) | 20 |
| davon letzter Versuch HTTP 200 ohne Inhalt | **20 von 20** |
| Auftraege ohne jeden Timeout | 17 |
| Auftraege mit einem / zwei Timeouts | 2 / 1 |
| Auftraege mit 4 x HTTP 200 ohne Inhalt | 17 |
| Laufzeit des letzten Versuchs | 0,11-0,16 s (alle 20 unter 1 s) |

**Der Befund ist schaerfer als „Timeout".** Die letzten Versuche kamen nicht
nach 300 s, sondern nach rund einer Zehntelsekunde mit leerem Inhalt zurueck;
bei 17 der 20 Auftraege war jeder einzelne der vier Versuche so. Eine Antwort
in 0,11 s auf einen Prompt mit rund 60 000 Zeichen ist keine abgebrochene
Inferenz, sondern eine Ablehnung oder ein Cache-Treffer der Gegenseite.

Konsequenz: **identische Wiederholung ist hier wirkungslos.** Vier Versuche
kosteten vier Anfragen und lieferten viermal dasselbe Nichts. Genau deshalb
bekommt diese Klasse ein eigenes Limit, und genau deshalb muss ein Wiederholungsversuch
etwas anderes senden als der vorige.

**Was der Replay ausschliesst.** In 0,11-0,16 s kann das Modell nicht gerechnet
haben, also wurde auch kein Reasoning-Budget verbraucht. Die Hypothese
„Reasoning-Tokens fressen `max_tokens`" (Befund 6 der Uebersicht) ist fuer diese
20 Faelle widerlegt; `--leer-retry-effort low` behebt sie nicht und ist fuer den
naechsten Probelauf nur **eine** von vier Varianten. Offen bleiben:

| Hypothese | Was sie erklaeren wuerde | Wodurch sie sich entscheidet |
| --- | --- | --- |
| Gateway-Cache | viermal dasselbe Nichts in unter 0,2 s | identischer Request mit `user`-Nonce liefert Inhalt |
| Eingabegrenze oder Filter | Ablehnung, die als leeres 200 zurueckkommt | Promptlaenge trennt betroffene von durchgelaufenen Paaren |
| anderes Antwortfeld | Inhalt steckt in `reasoning_content` oder `tool_calls` | Rohkoerper und Feldnamen der Nachricht |
| Transportproblem | Gateway bricht den Nicht-Streaming-Pfad ab | `stream: true` liefert Inhalt, die anderen Varianten nicht |

Das alte Journal hat nur `content` gespeichert, nicht den Rohkoerper; mit
`content` allein ist keine dieser vier zu entscheiden. Deshalb sichert der
Probelauf (Schritt 44) den vollstaendigen Antwortkoerper und alle Header.

## Was implementiert ist

| Baustein | Aufgabe |
| --- | --- |
| `Klasse` | `ok`, `voruebergehend`, `dauerhaft`, `leer` |
| `klassifiziere` | HTTP-Status, `finish_reason` und Fehlertext zu einer Klasse; `length` wird als `leer` erkannt |
| `Politik` | `max_versuche` (6), `leer_max_versuche` (2), `basis_s`, `cap_s` |
| `wartezeit` | Backoff mit Full Jitter; ein laengeres `Retry-After` gewinnt |
| `Drossel` | 429/503 halbiert die Parallelitaet (Minimum 1), Erfolgsserie hebt sie schrittweise |
| `Auftrag` | Zustand `offen` / `ok` / `inhalt_unlesbar` / `voruebergehend_fehlgeschlagen` / `endgueltig_fehlgeschlagen` |
| `bearbeite` | ein Auftrag bis zum endgueltigen Zustand; Ausnahmen werden zur Klasse, nicht zum Absturz |
| `verarbeite` | faehrt alle Auftraege ab, liefert `Bericht` mit Exit-Code |
| `pruefe_inhalt` | von aussen hereingereichtes Praedikat: sagt, ob der Inhalt einer 200-Antwort lesbar ist; Nein -> `inhalt_unlesbar` |
| `Protokoll` | je Aufruf: Klasse, Zustand, Grund, `finish_reason`, `completion_tokens`, `reasoning_tokens`, `reasoning_effort`, Latenz, `retry_after`, Parallelitaet |
| `lade_zustand` | erledigt ist nur eine Antwort mit **lesbarem** Inhalt; unlesbarer Inhalt wird `inhalt_unlesbar`, fruehere Fehlschlaege werden wieder geoeffnet |
| `klassifiziere_journal` | Replay eines Laufs ohne Netz, fuer die Diagnose oben |

Exit-Codes des Laufs: **0** alle lesbar beantwortet, **5** mindestens ein
Auftrag aufgegeben, **6** nicht alle terminal (regulaer nicht erreichbar),
**7** Inhalt vorhanden, aber nicht lesbar. Der alte Abbruch nach 15
Fehlschlaegen in Folge ist entfallen; ein Lauf endet erst, wenn jeder Auftrag
endgueltig ist.

## Unlesbarer Inhalt ist kein Erfolg

`41_v8_lauf.py` reicht `inhalt_lesbar` als `pruefe_inhalt` durch: lesbar ist
eine Antwort nur, wenn sie ein JSON-Objekt mit Zellenliste ist (`parse_cells`,
kein `json_fehler` und kein `keine_zellen`). Eine leere Zellenliste bleibt
lesbar — Felder duerfen ausgelassen werden, das ist ein Ergebnis. Prosa,
abgebrochenes JSON oder ein fehlendes `cells`-Feld bekommen den eigenen
Zustand `inhalt_unlesbar`: der Auftrag ist terminal, wird **nicht** mit
derselben Anfrage wiederholt und zaehlt **nicht** als erledigt. Ohne diesen
Zustand klebte dasselbe Problem eine Ebene hoeher — der alte Runner hielt jede
Zeile mit nichtleerem `content` fuer Erfolg, genau wie er jede leere Zeile fuer
Erfolg hielt.

## Was der Lauf jetzt anders macht

- Ein fehlgeschlagener Auftrag wird **nicht** als Antwortzeile geschrieben,
  sondern bleibt offen und wird beim naechsten Start wieder aufgenommen.
- `leer` bricht nach zwei Versuchen ab statt nach vier — ein `leer`-Auftrag
  kann nicht mehr vier Anfragen verbrauchen, ohne etwas zu liefern.
- `--leer-retry-effort low` ist optional und standardmaessig aus. Nach dem
  Replay ist es nicht mehr der naechstliegende Hebel — bei 0,11-0,16 s war kein
  Reasoning im Spiel —, sondern eine von vier Varianten im Probelauf. Das Flag
  bleibt, weil ein gesenkter Aufwand die Vergleichbarkeit der Arme beruehrt,
  wenn er nur einen Arm trifft.
- Jeder Aufruf landet in `aufrufe.jsonl`; der Grund eines Ausfalls ist damit
  nachlesbar, ohne den Antworttext zu oeffnen.

## Probelauf zu den leeren Antworten (Schritt 44, noch nicht gelaufen)

`benchmark_v2/scripts/44_leerantwort_probe.py` — jeder Aufruf genau einmal,
kein Retry, kein Schreiben in `run_190/antworten.jsonl`. Standard umfasst
8 betroffene plus 4 durchgelaufene Paare, je vier Varianten: **48 Aufrufe**.

1. **Rohsicherung.** Je Aufruf vollstaendiger Antwortkoerper (bis 20 000
   Zeichen), alle Header, Request-ID, Cache-relevante Header und die Feldnamen
   der Nachricht nach `experiments/v8/probe_leer/roh/`; dazu die Payload-Felder
   ohne Prompttext. Damit ist die Feldhypothese ohne Modellaufruf entscheidbar.
2. **Kontrollgruppe.** 8 betroffene Paare plus 4, die im Lauf Inhalt lieferten;
   beide Gruppen sind ueber die Arme ausgeglichen (4 + 4 und 2 + 2), sonst waere
   der Vergleich mit dem 740-Zeichen-Unterschied zwischen den Armen
   konfundiert. Die Promptlaenge beider Gruppen steht im Plan.
3. **Varianten**, je eine Aenderung gegenueber dem Lauf: `basis` (identisch),
   `user` (plus `user`-Nonce), `stream` (plus `stream: true`, der Lauf war ohne
   Streaming), `low` (plus `reasoning_effort: low`).

Entscheidungsregel, **vor** dem Lauf festgelegt und als Code in `deute`:

| Befund | Deutung | Folge |
| --- | --- | --- |
| `basis` liefert Inhalt | nicht reproduzierbar | kein Eingriff; die 20 Faelle waren ein Zeitfenster |
| `user` liefert Inhalt | Gateway-Cache | `user`-Nonce je Aufruf in **beide** Arme; Arme bleiben vergleichbar |
| nur `stream` liefert Inhalt | Transport des Gateways | Streaming als Transport, Prompt unveraendert |
| nur `low` liefert Inhalt | Reasoning-Budget | Aufwand je Arm ausweisen; Armvergleichbarkeit gefaehrdet |
| alle vier leer | Eingabegrenze oder Filter | Promptlaenge Betroffene gegen Kontrolle; bei Grenze kuerzen, bei Filter Gateway oder Modell wechseln |
| ein Kontrollpaar leer | Muster nicht recordgebunden | Ursache liegt im Zeitpunkt oder im Gateway-Zustand |

Trockenlauf (`--trocken`, ohne Netz) am 2026-12-06: 20 betroffene Paare,
170 mit Inhalt, Auswahl 8 + 4 (4 v7 / 4 v8 betroffen, 2 v7 / 2 v8 Kontrolle),
48 Aufrufe. Die Promptlaengen ueberlappen: betroffene Paare 25 376 bis 38 743
Zeichen (v7 25 376-30 886, v8 26 116-38 743), Kontrollpaare 31 471 bis 38 770.
Zwei betroffene Paare liegen **unter** jedem Kontrollpaar, die uebrigen
innerhalb der Kontrollspanne. Die Laenge allein trennt die Gruppen also nicht —
das schwaecht die Hypothese „Eingabegrenze" schon vor dem ersten Aufruf.

## Pruefung

| Pruefung | Ergebnis |
| --- | --- |
| `pytest benchmark_v2/tests -q` | 23 passed (10 + 2 neue in `test_auftragsstatus.py`, 6 in `test_leerantwort_probe.py`) |
| `py_compile` auf Modul, Runner, Probelauf, Tests | ok |
| `41_v8_lauf.py --pruefen` (ohne Netz) | 95 Records, 190 Auftraege, Praefix 95/95, Quellenblock 95/95, Hashes verschieden 95/95, Zusatz 740 Zeichen |
| Git-Diff an `prompt_hashes.jsonl` / `run_config.json` nach `--pruefen` | leer — der Refactor hat die Prompt-Erzeugung nicht veraendert |
| `44_leerantwort_probe.py --trocken` | 12 Paare, 48 Aufrufe, keine Anfrage gesendet |

Die neuen Tests decken ab: Klassifikation aller Fehlertypen, Backoff im
Rahmen und `Retry-After`-Vorrang, Wiederholung bis Erfolg, kein Wiederholen bei
401, eigenes Limit fuer leere Antworten, Ausnahme als Klasse, Drossel-Halbierung
und Erholung, Wiedereroeffnung eines klebenden Fehlschlags, Protokollfelder,
Journal-Replay, `inhalt_unlesbar` als terminaler Zustand mit Exit 7, unlesbarer
Inhalt gilt beim Start nicht als erledigt, und die Entscheidungsregel des
Probelaufs samt deterministischer Auswahl.

## Grenzen

- **Nicht mit Netz geprueft.** Der neue Runner hat noch keinen echten Aufruf
  gemacht; belegt sind Klassifikation, Zustandsfuehrung und der Replay.
- **Ursache des leeren 200 ungeklaert.** Die Zeitmessung schliesst das
  Reasoning-Budget aus (0,11-0,16 s), nicht aber Cache, Filter, Antwortfeld
  oder Transport. Der Probelauf entscheidet es; er ist noch nicht gelaufen,
  weil er Netzkontingent braucht.
- **`inhalt_unlesbar` ist terminal.** Ein solcher Auftrag wird nicht erneut
  versucht. Ob ein zweiter Versuch mit anderem Formatzwang helfen wuerde, ist
  ungemessen; solange ist „nicht als erledigt zaehlen" die ehrliche Buchung.
- **Ein Retry mit anderem Payload ist eine Veraenderung der Bedingung.** Fuer
  einen Vergleichslauf muss dokumentiert sein, welcher Arm wie oft mit
  welchem Aufwand wiederholt wurde — sonst ist der Unterschied nicht mehr
  zurechenbar.
