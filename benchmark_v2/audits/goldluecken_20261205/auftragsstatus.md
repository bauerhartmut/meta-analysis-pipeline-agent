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
| endgueltig verloren | 20 |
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

## Was implementiert ist

| Baustein | Aufgabe |
| --- | --- |
| `Klasse` | `ok`, `voruebergehend`, `dauerhaft`, `leer` |
| `klassifiziere` | HTTP-Status, `finish_reason` und Fehlertext zu einer Klasse; `length` wird als `leer` erkannt |
| `Politik` | `max_versuche` (6), `leer_max_versuche` (2), `basis_s`, `cap_s` |
| `wartezeit` | Backoff mit Full Jitter; ein laengeres `Retry-After` gewinnt |
| `Drossel` | 429/503 halbiert die Parallelitaet (Minimum 1), Erfolgsserie hebt sie schrittweise |
| `Auftrag` | Zustand `offen` / `ok` / `voruebergehend_fehlgeschlagen` / `endgueltig_fehlgeschlagen` |
| `bearbeite` | ein Auftrag bis zum endgueltigen Zustand; Ausnahmen werden zur Klasse, nicht zum Absturz |
| `verarbeite` | faehrt alle Auftraege ab, liefert `Bericht` mit Exit-Code |
| `Protokoll` | je Aufruf: Klasse, Grund, `finish_reason`, `completion_tokens`, `reasoning_tokens`, `reasoning_effort`, Latenz, `retry_after`, Parallelitaet |
| `lade_zustand` | erledigt ist nur eine Antwort **mit Inhalt**; fruehere Fehlschlaege werden wieder geoeffnet |
| `klassifiziere_journal` | Replay eines Laufs ohne Netz, fuer die Diagnose oben |

Exit-Codes des Laufs: **0** alle beantwortet, **5** mindestens ein Auftrag
aufgegeben, **6** nicht alle terminal (regulaer nicht erreichbar). Der alte
Abbruch nach 15 Fehlschlaegen in Folge ist entfallen; ein Lauf endet erst, wenn
jeder Auftrag endgueltig ist.

## Was der Lauf jetzt anders macht

- Ein fehlgeschlagener Auftrag wird **nicht** als Antwortzeile geschrieben,
  sondern bleibt offen und wird beim naechsten Start wieder aufgenommen.
- `leer` bricht nach zwei Versuchen ab statt nach vier — ein `leer`-Auftrag
  kann nicht mehr vier Anfragen verbrauchen, ohne etwas zu liefern.
- `--leer-retry-effort low` ist optional und standardmaessig aus: der
  Reasoning-Aufwand einer Wiederholung zu senken ist der naechstliegende
  Hebel, wuerde aber die Vergleichbarkeit der Arme beruehren, wenn er nur
  einen Arm trifft. Deshalb Flag statt Vorgabe.
- Jeder Aufruf landet in `aufrufe.jsonl`; der Grund eines Ausfalls ist damit
  nachlesbar, ohne den Antworttext zu oeffnen.

## Pruefung

| Pruefung | Ergebnis |
| --- | --- |
| `pytest benchmark_v2/tests -q` | 15 passed (10 neue Tests) |
| `py_compile` auf Modul, Runner, Tests | ok |
| `41_v8_lauf.py --pruefen` (ohne Netz) | 95 Records, 190 Auftraege, Praefix 95/95, Quellenblock 95/95, Hashes verschieden 95/95, Zusatz 740 Zeichen |
| Git-Diff an `prompt_hashes.jsonl` / `run_config.json` nach `--pruefen` | leer — der Refactor hat die Prompt-Erzeugung nicht veraendert |

Die zehn neuen Tests decken ab: Klassifikation aller Fehlertypen, Backoff im
Rahmen und `Retry-After`-Vorrang, Wiederholung bis Erfolg, kein Wiederholen bei
401, eigenes Limit fuer leere Antworten, Ausnahme als Klasse, Drossel-Halbierung
und Erholung, Wiedereroeffnung eines klebenden Fehlschlags, Protokollfelder,
Journal-Replay.

## Grenzen

- **Nicht mit Netz geprueft.** Der neue Runner hat noch keinen echten Aufruf
  gemacht; belegt sind Klassifikation, Zustandsfuehrung und der Replay.
- **Ursache des leeren 200 ungeklaert.** Plausibel sind ein zu grosser Kontext,
  ein Reasoning-Budget, das die Antwort auffrisst (`finish_reason=length`), oder
  eine serverseitige Deduplizierung identischer Payloads. Das alte Journal
  speichert `finish_reason` nicht; die naechste Messung entscheidet es.
- **Ein Retry mit anderem Payload ist eine Veraenderung der Bedingung.** Fuer
  einen Vergleichslauf muss dokumentiert sein, welcher Arm wie oft mit
  welchem Aufwand wiederholt wurde — sonst ist der Unterschied nicht mehr
  zurechenbar.
