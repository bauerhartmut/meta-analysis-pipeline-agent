# Phase 18: Kontrollierter Vorher-nachher-Vergleich — Bericht

## Präregistrierung und ein Verfahrensfehler

| Fassung | SHA-256 | Commit |
|---|---|---|
| ursprünglich | `801e517b1ed6a12ad54e550404ef284e93975be6f2a40b2dde2144b871fb990c` | `a35bce5` |
| mit Nachtrag (Feldnamen-Menü) | `833dd4091dab9f283cfe4aaf2cf524185f705dbe0ee30efa5f371f1a78314f2f` | `4a52b35` |

**Der Nachtrag wurde vor dem ersten Aufruf geschrieben, aber erst mit den
Ergebnissen committet.** Die Git-Historie belegt die Reihenfolge deshalb
nicht — nur meine Angabe. Das ist ein Verfahrensfehler: Die Präregistrierung
hätte als eigener Commit vor dem Lauf stehen müssen. Inhaltlich betrifft der
Nachtrag nur das Feldnamen-Menü, keine Metrik und kein Kriterium.

## Prüfung A: keine Informationsleckage — bestanden

| Prüfung | Ergebnis |
|---|---|
| Textfenster identisch mit direkt aus der Quelldatei geschnittenem Fenster (10 Payloads) | ja |
| Goldzahl im Prompt-Gerüst | keine |
| Gerüst je Effekt identisch (nach ID-Ersetzung) | ja |
| `alt`-Prompt ohne Strukturtoken | ja |
| `neu`-Prompt nennt alle vier Strukturen | ja |
| `calculation_method`, `gold`, `hedges_g`, `cohens_d` | nicht enthalten |

Die Fensterprüfung schneidet die Quelle jetzt **selbst** (Encoding-Fallback
utf-8/cp1252/latin-1) und vergleicht nicht mehr gegen die Generatorfunktion.

## Prüfung B: Unabhängigkeit des Validators — bestanden

Der Phase-17-Validator lief mit blockiertem Zugriff auf `effects_raw.csv`,
`referenz_v3.json`, `referenz_schema_v1.json` und
`effect_size_reconstruction.json`: kein Zugriffsversuch, kein Fehler.

## Ein Datenfehler und seine Folge

S001, S002 und S004 sind **cp1252**, nicht UTF-8. Der erste Lauf las sie mit
`errors="replace"`; die S004-Payloads enthielten je zwei U+FFFD. Folge: Das
Modell lieferte für S004/R001 **acht** `F_value`-Zeilen mit je einem `df` —
scheinbare Duplikate aus zerstörtem Tabellentext.

Korrektur: Encoding-Fallback, Payloads neu erzeugt (0 Ersatzzeichen), **S004
neu gelaufen** (4 Aufrufe, gleiche Prompts, gleiche Regeln). Danach liefert
S004 nur noch 2 Feldzeilen, keine Duplikate. Die Struktur bleibt falsch `f`.

Kosten insgesamt: **14 Aufrufe, 23.864 Tokens**. Im finalen Datensatz:
10 Aufrufe, 15.494 Tokens (die vier verworfenen S004-Aufrufe: 8.370).

## Ergebnis (finaler Datensatz)

| Metrik | alt | neu |
|---|---:|---:|
| TP / FP / FN | **4 / 7 / 15** | 0 / **10** / 18 |
| Precision / Recall | 0,364 / 0,211 | 0,00 / 0,00 |
| F1 | **0,267** | nicht definiert (0 TP) |
| Pflichtfeld-Recall | **0,318** | **0,182** |
| Schema-Accuracy | – (keine Deklaration) | **0,40** |
| Status-Accuracy | 1,00 (n = 7) | 1,00 (n = 4) |
| davon degeneriert | ja (`gold_status_werte = [present]`) | ja |
| Statusverteilung | `present` 7 | `present` 4 |
| stillschweigend ausgelassen | 15 | 18 |
| **geliefert, aber unparsebar** | **12** | 0 |
| strukturfremde Zeilen (als FP) | 6 | 6 |
| doppelte Zeilen | 0 | 0 |
| Feldzeilen gesamt | 13 | 10 |
| Parse-Rate | 0,80 | 1,00 |
| Ebene B | 0 TP, 5 UNSCORABLE | 0 TP, 5 UNSCORABLE |

**Die Wertung ist einheitenbewusst.** S001 führt `M_treatment = 0,6752` als
Anteil, das Paper druckt 67,52 %. Ein roher Zahlenvergleich hätte die
korrekt gelesenen Werte als FP gezählt — das wäre der Gold-Einheitenfehler
aus Phase 12/13, nicht ein Modellfehler. Der Vergleich prüft deshalb roh,
/100 und ·100; ein Treffer in einer dieser Darstellungen ist TP. Damit hat
`alt` vier TP (67,52 / 20,21 / 59,91 / 19,44), nicht einen.

**Status-Accuracy 1,00 ist degeneriert.** Alle lauffähigen Goldfelder sind
`present`; das Modell hat ausschließlich `present` vergeben. Die Metrik ist
jetzt implementiert und berechnet, aber sie prüft nur den trivialen Fall.
der Befund ist die Statusverteilung: **kein einziges** `unverified`,
`unresolved` oder `not_applicable` — obwohl S004 die falsche Struktur wählte
und S001 einen Wert errechnete.

## Sensitivität der Zählentscheidung

Die zwölf geborgenen bzw. nicht als Zahl lesbaren Felder des alten Laufs
**werden gewertet**, wenn ihr Wert lesbar ist: Sie stehen im Output, und
Extraktionsqualität ist nicht Formatkonformität. Zwei Werte (`3,47 (0,66)`)
sind nicht lesbar und zählen weder als TP noch als FN noch als FP.

Die Gegenrechnung: Würde man formal defekten Output gar nicht werten, wäre
`alt` bei TP 1, FP 7, FN 18, Recall 0,136 — dann wäre Kriterium 1 **erfüllt**
(0,136 < 0,182). Kriterien 3 und 4 blieben verletzt. Die Zählentscheidung
ist also für genau ein Kriterium ausschlaggebend; sie ist oben offengelegt,
weil sie das Ergebnis in eine Richtung verschiebt, die dem neuen Schema
**nicht** hilft.

## Urteil: Phase 18 nicht bestanden

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | Vollständigkeit steigt | **verletzt** — 0,318 (alt) gegen 0,182 (neu), ein Rückgang |
| 2 | Statusklassifikation korrekt | **nicht messbar** (degeneriert) |
| 3 | Extraktions-F1 sinkt nicht | **verletzt** — 0,267 auf 0 |
| 4 | keine zusätzlichen falschen Werte | **verletzt** — FP 7 → 10 |
| 5 | `unverified`/`unresolved` nicht als Fehler | eingehalten (keine emittiert) |

**Drei von fünf Kriterien verletzt**, eines nicht messbar. Das Urteil ist
deutlicher als in jeder früheren Fassung dieses Berichts: Zuerst zählte ich
den degenerierten alten Lauf als Auslassung (Kriterium 1 schien „met"),
dann wertete ich einheitenblind (Kriterium 4 schien erfüllt). Beide Fehler
begünstigten das neue Schema — beide sind korrigiert.

## Was tatsächlich passiert ist

**1. Das Schema-Prompt erzeugt Konfidenz, nicht Korrektheit.** Schema-Accuracy
0,40: S001 wird `md_se` statt `mean_sd`, S004 beide Male `f` statt `mean_sd`.
Das Modell wählt die im Text prominenteste Statistik, nicht die, aus der der
Effekt gerechnet wurde.

**2. Das Modell rechnet, obwohl es verboten ist.** S001: `SE_diff = 1,504` ist
exakt 7,61 / 5,06 — aus `M_diff` und `t` zurückgerechnet.

**3. Strukturfremde Felder sind der eigentliche Schaden.** Sechs Zeilen
gehören nicht zur Goldstruktur und werden als FP gezählt: 2 bei S001
(`M_diff`, `SE_diff`), 4 bei S004 (`F_value`, `df`). Genau diese Zeilen
hätten in einer Precision ohne Strukturprüfung als „geliefert" gegolten.

**4. Die Werte stimmen nicht.** S002 liefert für beide Reports
`M_diff = 0,001`; Gold ist 0,014 bzw. −0,059. S004 liefert `3,47 (0,66)` als
String statt Zahl.

**5. Das alte Format degeneriert — liefert aber mehr.** Ohne Schema schreibt
das Modell bei S001 alle Felder in **eine** Zeile, 0 gültige. Zehn Felder
stehen dort trotzdem, darunter vier Pflichtfelder mit korrekten Werten; sie
zählen als „geliefert, aber unparsebar" (Recall 0,318). Das neue Schema
liefert saubere Zeilen, aber **weniger** davon. Das ist der Grund, warum
Kriterium 1 verletzt ist: Das Schema hat die Ausbeute nicht erhöht, sondern
die Form repariert und dabei Felder weggelassen.

## Wichtige Einschränkung

Die `alt`-Konfiguration ist **nicht der historische Agent**, sondern ein
bewusst nackter Prompt auf demselben Modell. Der Vergleich misst „nackter
Prompt gegen Schema-Prompt". Der Phase-5-Agent hatte ein anderes Ausgabeformat,
das parste.

## Grenzen

* n = 5 Effekte, ein Modell, ein Durchgang je Konfiguration.
* Textlayer statt Vision; S004s Tabelle wird im Text zerlegt.
* Status-Accuracy strukturell degeneriert.
* Referenz v3 und die Phase-16-Metriken sind unverändert.

## Konsequenz

Die Vollständigkeitslücke aus Phase 16 ist nicht durch ein Prompt-Schema zu
schließen. Das Modell liefert Statusangaben, füllt sie aber mit
selbstsicheren Fehlern: falsche Struktur, gerechnete Werte, strukturfremde
Zeilen. Bevor weitere Schemaarbeit Sinn hat, muss die Quelle stimmen —
Vision statt Textlayer — und die Strukturwahl aus der Tabelle belegt werden,
nicht aus dem Fließtext geraten.
