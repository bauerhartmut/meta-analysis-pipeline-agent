# Phase 18: Kontrollierter Vorher-nachher-Vergleich — Bericht

Präregistrierung: `801e517b1ed6a12ad54e550404ef284e93975be6f2a40b2dde2144b871fb990c`,
committet vor dem ersten Aufruf. Nachtrag (Feldnamen-Menü) ebenfalls vor dem
ersten Aufruf, dokumentiert.

## Prüfung A: keine Informationsleckage — bestanden

| Prüfung | Ergebnis |
|---|---|
| Textfenster byte-identisch zur Quelle (10 Payloads) | ja |
| Goldzahl im Prompt-Gerüst | keine |
| Gerüst je Effekt identisch (nach ID-Ersetzung) | ja |
| `alt`-Prompt ohne Strukturtoken | ja |
| `neu`-Prompt nennt alle vier Strukturen | ja |
| `calculation_method`, `gold`, `hedges_g`, `cohens_d` | nicht enthalten |

## Prüfung B: Unabhängigkeit des Validators — bestanden

Der Phase-17-Validator lief mit blockiertem Zugriff auf `effects_raw.csv`,
`referenz_v3.json`, `referenz_schema_v1.json` und
`effect_size_reconstruction.json`: kein Zugriffsversuch, kein Fehler. Er
bewertet ausschließlich die Agentenausgabe.

## Lauf

5 Effekte × 2 Konfigurationen = 10 Aufrufe, 16.002 Tokens. Gleiches Modell,
`temperature 0.0`, `max_tokens 1200`, identisches Textfenster.

Ausschlüsse (Quellenverfügbarkeit, nicht Ergebnis): S003/S005 ohne Zahlen im
Textlayer, S006 ohne Dokument, S007 ohne Tabellenanker — als `UNSCORABLE`,
nicht als FN.

## Ergebnis

| Metrik | alt | neu |
|---|---:|---:|
| TP / FP / FN | 0 / 3 / 19 | 0 / 4 / 18 |
| Precision / Recall | 0,00 / 0,00 | 0,00 / 0,00 |
| Pflichtfeld-Recall | 0,136 | 0,182 |
| Pflichtfeld-Precision | 1,00 | 0,40 |
| Schema-Accuracy | – (keine Deklaration) | **0,40** |
| Status-Accuracy | 1,00 (degeneriert) | 1,00 (degeneriert) |
| stillschweigend ausgelassen | 19 | 18 |
| Parse-Rate | 0,80 | 1,00 |
| doppelte Felder | 0 | **2** |
| Ebene B | 0 TP | 0 TP |

## Urteil: Phase 18 nicht bestanden

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | Vollständigkeit steigt | **met**, aber marginal (+1 Feld) |
| 2 | Statusklassifikation korrekt | **nicht aussagekräftig** — 1,00 ist degeneriert: alle lauffähigen Goldfelder sind `present`, kein Feld verlangte `unverified`/`unresolved` |
| 3 | Extraktions-F1 sinkt nicht | **vakuos** — beide 0,00 |
| 4 | keine zusätzlichen falschen Werte | **verletzt** — FP 3 → 4 |
| 5 | `unverified`/`unresolved` nicht als Fehler | eingehalten (keine emittiert) |

Ein Kriterium ist verletzt, zwei sind nicht aussagekräftig. Das ist kein
Bestanden.

## Was tatsächlich passiert ist

**1. Das Schema-Prompt erzeugt Konfidenz, nicht Korrektheit.** Beim neuen
Lauf deklariert das Modell für S001 `md_se` statt `mean_sd` und für S004
beide Male `f` statt `mean_sd` — Schema-Accuracy 0,40. Es wählt die Struktur,
die im Text am prominentesten aussieht (F-Tabelle, Mittelwertdifferenz), nicht
die, aus der der Effekt gerechnet wurde.

**2. Das Modell rechnet, obwohl es ausdrücklich verboten ist.** S001:
`SE_diff = 1,504` ist exakt 7,61 / 5,06 — aus `M_diff` und `t` zurückgerechnet,
nicht gelesen.

**3. Das Modell dupliziert Felder.** S004/R001 liefert acht `F_value`-Zeilen
mit je einem `df` — genau der Fall „doppelte Extraktion" aus dem
Phase-16-Test 7. Der Scorer erkennt das (`doppelte_felder: 2`).

**4. Die Werte stimmen nicht, weil die Quelle sie nicht hergibt.** S002 liefert
für beide Reports `M_diff = 0,001`; Gold ist 0,014 bzw. −0,059. S004 liefert
`3,47 (0,66)` als **einen** String statt Zahl — das Textfenster zerlegt die
Tabelle.

**5. Das alte Format degeneriert.** Ohne Schema schreibt das Modell bei S001
alle Felder in **eine** Zeile (`{...},{...},{...}`), 0 gültige Zeilen. Die
Parse-Rate 0,80 ist ein Formatartefakt, keine Extraktionsleistung.

## Wichtige Einschränkung des Designs

Die `alt`-Konfiguration ist **nicht der historische Agent**. Sie ist ein
bewusst nackter Prompt auf demselben Modell. Der Vergleich misst daher
„nackter Prompt gegen Schema-Prompt", nicht „Phase-5-Agent gegen Phase-18-Agent".
Der historische Agent hatte ein anderes Ausgabeformat, das parste.

## Grenzen

* n = 5 Effekte, ein Modell, ein Durchgang je Konfiguration. Keine
  Streuungsmessung (Temperatur 0).
* Textlayer statt Vision: Bei S004 zerlegt der Text die Tabelle. Ein
  Vision-Lauf könnte anders abschneiden — ist aber nicht gemessen.
* Status-Accuracy ist strukturell degeneriert und darf nicht als Beleg für
  kalibrierte Unsicherheit gelesen werden.
* Referenz v3 und die Phase-16-Metriken sind unverändert.

## Konsequenz

Die Vollständigkeitslücke aus Phase 16 ist **nicht** durch ein Prompt-Schema
zu schließen. Das Modell liefert jetzt Statusangaben, aber es füllt sie mit
selbstsicheren Fehlern: falsche Struktur, gerechnete Werte, Duplikate. Bevor
weitere Schemaarbeit Sinn hat, muss die Quelle stimmen — Vision statt
Textlayer — und die Strukturwahl muss aus der Tabelle belegt werden, nicht
aus dem Fließtext geraten.
