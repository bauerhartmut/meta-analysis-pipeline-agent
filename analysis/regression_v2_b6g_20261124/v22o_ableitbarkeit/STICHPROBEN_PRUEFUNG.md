# Stichprobenprüfung v22o_e (nachgeholt am 26.11.2026)

Geprüft wurde `v22o_e_stichprobe.json`: Seed 20261126, 15 Zellen je Klasse
(bei kleineren Klassen alle). Zusätzlich wurde für **alle 196 Zellen** geprüft,
ob der Goldwert irgendwo im Dokumenttext steht (tolerantes Zahlmuster, ohne
Bindung an Arm/Outcome).

## Ergebnis der Vollzählung

| Klasse | Zellen | Goldzahl irgendwo im Text | Anteil |
|---|---:|---:|---:|
| nur_abbildung | 54 | 1 | 2 % |
| keine_spur | 46 | 0 | 0 % |
| vorhanden_im_text | 46 | 46 | 100 % |
| derived | 20 | 0 | 0 % |
| supplement | 17 | 0 | 0 % |
| sd_woertlich_gerundet | 7 | 5 | 71 % |
| andere_formatierung | 6 | 4 | 67 % |

Damit ist belegt: **die Einordnungen aus Teil c sind dokumentweite Spuren, keine
Zellbelege.** Wer "nur_abbildung" oder "supplement" liest, liest eine Vermutung
darüber, warum die Zahl fehlt - nicht den Nachweis, dass sie nur dort steht.

## Was in der Stichprobe hält

- `derived` (15 von 20 gezeigt): alle SD-Zellen, alle innerhalb der Rundung,
  z. B. 2,71 aus 0,13 x sqrt(434), 83,71 aus 3,92 x sqrt(456). Der Kontext des
  Goldwerts ist leer - erwartungsgemaess, denn der Goldwert steht nicht
  woertlich im Text; die Ableitung ist der Beleg.
- `sd_woertlich_gerundet`: 5 von 7 wertgleich (177, 176, 175, 180, 179). Die
  zwei Ausreisser sind sichtbar falsch gebunden (siehe unten).
- `andere_formatierung`: 4 von 6 mit Zahlentreffer, plausibel als
  Formatierungsfall.

## Was nicht hält (konkrete Fälle)

| Record | Feld | Gold | Befund |
|---|---|---|---|
| yun2024:446 | comparator SD | 3,54 | Zelle "1.2" als SD gebunden, Gold 3,54 - falscher Arm/Outcome |
| yun2024:452 | comparator SD | 3,54 | derselbe Fehlgriff (Zelle "1.2") |
| yun2024:216 | intervention group_size | 8 | Textstelle "arthroplasty seems to be as safe as accf" enthaelt keine 8 in der Naehe - Zahlentreffer ohne Bindung |
| yun2024:273 / 268 / 269 | group_size 30/60 | - | Anästhesie-Text, Zahl weit weg von der Armnennung |
| yun2024:175 / 179 / 180 | mean/SD | - | als "nur_abbildung" gefuehrt, obwohl der Kontext eine Tabelle mit "change (SD)" und "95% CI" zeigt |
| yun2024:134 / 135 / 159 / 163 | SD | - | als "supplement" gefuehrt, obwohl im Text keine Zahl steht; der Supplement-Hinweis steht irgendwo im Dokument |

Die letzten beiden Zeilen sind der wichtigste Befund: **mehrere Zellen sind
gleichzeitig "in einer Tabelle" und "als Abbildung markiert"**, weil die
Klassifikation am Dokument haengt, nicht an der Zelle.

## Konsequenzen

1. Teil c bleibt im Bericht als Spur, wird aber ab jetzt mit dem Zusatz
   "dokumentweit, nicht zellgebunden" gefuehrt (in `BERICHT.md` ergaenzt).
2. `vorhanden_im_text` (46) ist zu 100 % ein Zahlentreffer - und, wie die
   Stichprobe zeigt, in mehreren Faellen falsch gebunden. Die Zahl taugt als
   Hinweis auf ein Bindungsproblem, nicht als Evidenz. Das deckt sich mit der
   Einschaetzung, dass 46 blosse Zahlentreffer kein Extraktionsgewinn sind.
3. Fuer Auftrag P folgt daraus die Kernregel: eine Zelle gilt erst als Evidenz,
   wenn **Zeile, Spalte/Kopf, Arm und Outcome** derselben Tabellenstruktur
   belegt sind. Dokumentweite Naehe reicht nicht.

## Grenzen dieser Prüfung

- Geprüft wurden die Stichprobe und eine Vollzählung der Zahlentreffer; **keine
  manuelle Durchsicht aller 196 Zellen**.
- Die Zahlensuche ist bewusst dumm (kein Arm-, kein Outcomebezug) - sie sagt
  nur, ob die Zahl irgendwo steht.
- Kein PDF-Abgleich, keine Abbildungspruefung (die Bilder liegen nicht vor).
