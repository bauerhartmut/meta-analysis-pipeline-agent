# Phase 24A — Automatische Tabellenrekonstruktion aus den Original-PDFs

**Status:** rein lokal, **0 Modellaufrufe, 0 Netzzugriff, kein OCR, keine
Produktionsintegration**. Phase 23, Phase 24 und der Goldstandard bleiben
byte-gleich (Test A19, `git diff 6bd0201`). Die Präregistrierung wurde vor
der ersten Parserausführung committet.

**Commits**

| Commit | Inhalt |
|---|---|
| `d28b6cc` | Präregistrierung: Testfälle, Mehrdeutigkeitszustände, Metriken, Abnahmekriterien — **ohne** Prüfstandard |
| `cb5ad9f` | Nachtrag vor der Ausführung: S004/T2 hat 22 Zeilen (5/9/8), nicht 11 je Block |
| `fc41443` | Parser, Auswertung, 21 Tests, **Prüfstandard**, erste Maschinenausgaben |
| `b47654f` | Bericht v1 |
| `4cb85df` | Korrektur: M6 wird nicht nachträglich umdefiniert |
| `085da99` | Gruppenköpfe, Status, M7-Konfusionsmatrix, pdftotext-Gegenrechnung, 30 Tests |
| `ff1a557` | Bericht v2 |
| `b0987eb` | 6 pt primär, Shift-Prüfung an der zugewiesenen Spalte, 32 Tests |
| HEAD | Diese Fassung: Rechte-Kante-Diagnose, M3-Fehler bereinigt |

**Korrektur der Commit-Historie.** Bericht v1 behauptete, `d28b6cc` enthalte
den Prüfstandard. Das ist falsch: `d28b6cc` enthält ausschließlich
`praeregistrierung.md` (128 Zeilen). `pruefstandard.json` erscheint erst in
`fc41443`, zusammen mit Parser und Ausgaben. Die Unabhängigkeit der Referenz
ist aus der Git-Historie damit **nicht belegbar**. Was sich belegen lässt:
`pdftotext -layout` (xpdf) findet **299 von 299** Referenzwerten auf denselben
Seiten (Abschnitt 4.3). Das belegt die Transkription, nicht die Auswahl der
Zellen.

## 1. Ergebnis in einem Satz

Der Parser identifiziert **8 von 8 Tabellen** (7 mit Datenzeilen), erzeugt
**84 Zeilen** (81 Datenzeilen, 3 Gruppenköpfe), **573 Zellen** und **193
M/SD-Paare**. Beide Zielzeilen sind mit Seite, x, y und Rohtext belegt.

Unter der **präregistrierten Spaltentoleranz von 6 pt** erreichen **M1
(8/8) und M7 (28/28) den Wert 1,0**; M2 steht bei 0,8667 (26/30), M3 bei
0,9846 (256/260), M4 bei 0,9798 (97/99), M5 bei 0,9796 (96/98), M6 bei
**0,7557** (433/573). Sieben Zeilen werden als `spalte_unklar` ausgewiesen,
weil ihre Zellen 6,24–7,44 pt von der Spaltenmitte abweichen. Bei 14 pt
erreichen M2–M5 den Wert 1,0 — das ist eine **Sensitivitätsanalyse**, nicht
die primäre Messung. **Abnahmekriterium 2 (M6 = 1,0) ist nicht erfüllt.**

## 2. Architektur

Zwei Schichten, die sich gegenseitig prüfen:

1. **Textlayer.** `pypdf` liefert Textruns mit Textmatrix, Fontgröße und
   Fontbreiten. Gerätekoordinaten entstehen aus `tm × cm` (S001 skaliert mit
   0,24 und verschiebt um 14/584,92; S004 ist identisch). Hochgestellte
   Zeichen (η², `***`) werden an die Grundzeile geheftet.
2. **Geometrie.** Zeilen entstehen durch y-Clustering (±2,5 pt). Spalten
   entstehen aus den x-Positionen der Zahlenruns der Datenzeilen, nicht aus
   der Überschrift; die Überschrift wird den Spalten zugeordnet. Das ist
   nötig, weil „Claude M (SD)“ über 350 pt läuft, die Zelle aber 40 pt breit
   ist.

Darauf aufbauend:

- **Zeilenidentität:** Eine Zeile endet mit einer Folge von Zahlenruns;
  alles davor ist Label. Mehrzeilige Labels werden über die Nähe zur
  Zahlenzeile zusammengesetzt, nicht geraten.
- **Gruppenköpfe:** Eine Labelzeile oberhalb der Zahlenzeile gehört nur dann
  zum Label, wenn sie an derselben Labelkante steht. Steht sie deutlich
  anders (S004/T1: `Gender` x=147,24 vs `Female` x=235,20), ist sie ein
  Gruppenkopf und wird als eigene Zeile ohne Zahlen ausgewiesen.
- **Studienidentität:** `Study 1/2/3` eröffnet Blöcke; jede Datenzeile erbt
  den letzten Block oberhalb ihrer y-Position.
- **Arm und Rolle:** Der Arm kommt aus dem Headerpfad, sonst aus dem
  Zeilenlabel (`Claude Truthful` → Claude); die Quelle steht in
  `arm_quelle`. Die Rolle ist `control` nur bei `Control` im Zeilenlabel,
  `treatment` bei einem Arm, sonst `unknown`. „Diff. from Control“ im Kopf
  ist eine Vergleichsspalte, kein Control-Arm.
- **M/SD-Paarung:** M und SD sind eine Zelle. Ein M ohne SD erzeugt kein
  Paar; `—` ist ein Platzhalter, kein Wert.
- **Status:** `ok`, `ohne_m_sd` (Tabelle/Zelle ohne M/SD-Spalte oder
  n(%)-Zeile), `gruppe`, `unvollstaendig`, `spalte_unklar`,
  `mehrdeutig_zeile`, `mehrdeutig_zelle`; `seitenuebergreifend` ist ein
  Tabellenmerkmal, kein Zeilenstatus.
- **Mehrdeutigkeit:** doppelte Labels und doppelte `(M, SD, Arm, Study)`
  werden markiert, nie ausgewählt.

**Keine Goldworteingabe.** Test A18 prüft, dass weder `354` noch `174` noch
`4.17`/`4.21` im Parsercode stehen.

## 3. Tabelleninventar

| Tabelle | Seite | Status (6 pt) | Zeilen | davon Daten | Zellen | M/SD-Paare |
|---|---:|---|---:|---:|---:|---:|
| S001/T1 Compliance | 7 | ok | 3 | 3 | 15 | 6 |
| S001/T2 Accuracy | 9 | ok | 5 | 5 | 25 | 5 |
| S001/T3 Linguistic Complexity | 17 | ohne_m_sd | 13 | 13 | 39 | 0 |
| S001/S1 Repetitious Features | 38 | ok | 3 | 3 | 15 | 3 |
| S001/S2 Robustness Checks | 43 | unvollstaendig (`keine_zahlenzeilen`) | 0 | 0 | 0 | 0 |
| S004/T1 Demographics | 5 (+6) | seitenuebergreifend | 16 | 13 | 39 | 3 |
| S004/T2 ANOVA | 7 | unvollstaendig (4 `spalte_unklar`) | 22 | 22 | 220 | 88 |
| S004/T3 ANOVA | 11 | unvollstaendig (2 `spalte_unklar`) | 22 | 22 | 220 | 88 |

S004/T2 und T3 enthalten je **5/9/8** Zeilen in Study 1/2/3. S001/S1 trägt
eine n-Spalte mit 351/353/374; S001/T2 mit 180/354/353/354/353. Beide werden
als eigene Evidenz ausgegeben und **nicht** in einen Effekt übernommen.
S004/T1 hat 3 Gruppenköpfe (`Gender`, `Race`, `Education`), 12 n(%)-Zeilen
und die Alterszeile; die Fortsetzung auf Seite 6 (11 Zeilen) ist ausgewiesen,
aber nicht zugeordnet (Abschnitt 8.4).

## 4. Die drei Fehlerklassen, konkret

| Klasse | Prüfung | Ergebnis (6 pt primär) |
|---|---|---|
| **Zahlenerkennung** | Vollständig und unverändert gelesen? Sterne, Vorzeichen, Zellhälften, Platzhalter. | 256/260 Zellen der Referenztabellen; 97/99 Paare; 0 Lesefehler |
| **Semantische Zuordnung** | Tabelle, Studie, Zeile, Faktor, Arm getrennt. | 26/30 Zeilen; 96/98 Arme; 86/88 Faktoren; Zielzeilen exakt |
| **Provenienz** | Seite, y, Rohtext und (Zell-x oder Run-x + Offset). | 573/573 belegt; 433/573 mit eigener Zell-x |

Die 4 fehlenden Zellen und 2 fehlenden Paare sind **keine Lesefehler**: Der
Rohtext stimmt in allen 260 Zellen. Sie sind Geometrieausreißer zwischen
6,24 und 7,44 pt (Abschnitt 8.5).

### 4.1 Zahlenerkennung

Vier PDF-Eigenheiten, die zu falschen Zusammensetzungen führen konnten:

- **Signifikanzsterne:** `15.57***` ist 15,57 mit Sternen; der Rohtext bleibt.
- **Zellhälften:** `2.44` und `(0.82)` stehen als zwei Runs in derselben
  Zelle; sie werden nur zusammengeführt, wenn das zweite Stück eine
  Klammerzahl ist.
- **Vorzeichen als eigener Run:** `- 15.1 (2.6)` wird zu `-15.1 (2.6)`,
  wenn beide Runs weniger als 12 pt auseinanderliegen.
- **Gedankenstrich:** Eine Zeile aus `—` ist kein Datenanfang.

**Textintegrität:** Für jede Datenzeile gilt `Label_inline + Zellrohtexte =
Zahlenzeile` (Leerzeichen normalisiert). **81/81** Zeilen bestehen (A27,
unabhängig aus dem JSON nachgerechnet). Umgebrochene Labelteile stehen nicht
auf der Zahlenzeile und werden deshalb nicht hineingerechnet.

### 4.2 Semantische Zuordnung

1. **Mehrzeilige Labels.** `Attribution -` steht über der Zahlenzeile,
   `Social Cause` darunter; der Parser ordnet beide derselben Zeile zu.
   Die Gruppenkopf-Regel greift nur, wenn ein Inline-Label existiert.
2. **Gleiche Armnamen in zwei Faktoren.** `Message Source / Human` und
   `Message Label / Human`: A5 zeigt 4,21/0,51 und 4,22/0,53 und dass der
   Faktor sie trennt.
3. **Gruppenköpfe.** `Gender`, `Race`, `Education` sind keine Labelpräfixe;
   die x-Kanten belegen das (147,24 vs 235,20; 151,92 vs 86,28; 141,72 vs
   173,76).
4. **Zielzeile.** `Study 2 / Policy Support / Message Source` ergibt Human
   4,21 (0,51) und AI 4,17 (0,62); unter `Message Label` stehen 4,22 (0,53)
   und 4,16 (0,60).

### 4.3 Provenienz

Jede Zelle trägt `seite`, `y`, `rohtext` und entweder `x` (eigene
Zellposition) oder `run_x` + `offset` (Run-Position und Zeichenoffset).
Die zweite Form ist nötig, weil `pypdf` sieben Zeilen je S004-Tabelle als
**einen** Textoperator liefert:

`Attitudes towards character (Noni)`, `Attitudes towards character (Nimuk)`,
`Attribution - Social Cause`, `Attribution - Individual Cause`,
`Attribution - Social Solution`, `Attribution - Individual Solution`,
`Attitudes toward Skin Protection`.

Für diese Zeilen ist die Reihenfolge belegt, die einzelne Zell-x nicht. Der
Parser markiert sie mit `spaltenpruefung = "reihenfolge"` und erfindet keine
Koordinate. Deshalb:

- **M6 (präregistriert, eigene Zell-x):** 433/573 = **0,7557**; in den
  Referenztabellen 190/260 = 0,7308.
- **M6b (Zusatz: Zell-x *oder* Run-x + Offset):** 573/573 = 1,0.

**Unabhängige Gegenrechnung.** `scripts/phase24a_pdftotext_pruefung.py`
prüft jeden Referenzzelltext gegen `pdftotext -layout` (xpdf 4.06) auf
derselben Seite: **299/299** Treffer, davon S001/T1 15/15, S001/T2 22/22,
S004/T2 220/220, S004/T1 3/3, S001/T3 39/39. Das ist ein anderer Extraktor
als `pypdf`; die Werte sind damit unabhängig vom Parser belegt. Die Auswahl
der Zellen ist damit nicht unabhängig belegt.

## 5. Metriken

Prüfstandard: `pruefstandard.json`, handgeschrieben aus Textlayer und
gerenderter Seite, **nicht** aus Parserausgaben. Referenztabellen für
M2–M5: S001/T1, S001/T2, S004/T2 (30 Zeilen, 260 Zellen, 99 Paare).

**Primär (präregistrierte 6-pt-Toleranz):**

| Nr. | Metrik | Wert | Treffer/Soll | Anmerkung |
|---|---|---:|---|---|
| M1 | Tabellen-Recall | 1,0000 | 8/8 | 7 mit Datenzeilen; S001/S2 ohne |
| M2 | Zeilen-Recall | **0,8667** | 26/30 | 4 Zeilen `spalte_unklar` |
| M3 | Spaltenzuordnungsgenauigkeit | **0,9846** | 256/260 | 4 Zellen außerhalb 6 pt |
| M4 | M/SD-Paarungsgenauigkeit | **0,9798** | 97/99 | 2 Paare außerhalb 6 pt; 0 Platzhalter |
| M5 | Armzuordnungsgenauigkeit | **0,9796** | 96/98 | 2 Arme außerhalb 6 pt |
| M5b | Faktorzuordnung (Zusatz) | **0,9773** | 86/88 | 2 Faktoren außerhalb 6 pt |
| M6 | Provenienz (präregistriert) | **0,7557** | 433/573 | eigene Zell-x fehlt bei 140 |
| M6b | Beleg über Run + Offset (Zusatz) | 1,0000 | 573/573 | ersetzt M6 nicht |
| M7 | Korrekte Enthaltungen | 1,0000 | 28/28 | 25 Datenzeilen + 3 Gruppen |

**Sensitivität 14 pt (nicht primär):** M2 30/30, M3 260/260, M4 99/99,
M5 98/98, M5b 88/88. Die 7 betroffenen Zeilen sind dann `ok`. Diese Zahlen
sind getrennt in `metriken.json` unter `sensitivity_14pt` ausgewiesen.

**M7 ist gemessen, nicht gesetzt.** Die Referenzlisten
`S001/T3_abstinenz` (13) und `S004/T1_abstinenz` (15) werden einzeln
aufgelöst. Präregistriert sind alle Zeilen ohne M/SD, also **28** (25
Datenzeilen + 3 Gruppenköpfe):

| | Zahl |
|---|---:|
| richtig (Datenzeilen) | 25 |
| falsches Paar | 0 |
| Zeile fehlt | 0 |
| falsche Enthaltung | 0 |
| Gruppenköpfe richtig | 3/3 |
| **gesamt** | **28/28** |
| Datenzeilen separat | 25/25 |

Der Referenzeintrag `Gender Female` ist ein zusammengezogenes Label; der
Evaluator löst ihn explizit in Gruppenkopf `Gender` + Zeile `Female` auf.
Das ist in `pruefstandard.json` unter `_korrektur` dokumentiert; die
Referenzwerte bleiben unverändert.

**Was 1,0 hier nicht bedeutet.** Der Prüfstandard ist klein und wurde mit
Kenntnis dieser beiden PDFs geschrieben; er ist kein Held-out-Test. Die
Sensitivität 1,0 belegt nicht, dass der Parser unbekannte Layouts beherrscht.
Ein bestandener synthetischer Test ersetzt die Evaluation an den PDFs nicht;
beide werden getrennt berichtet.

## 6. Abnahmekriterien

| Nr. | Kriterium | Status | Beleg |
|---|---|---|---|
| 1 | M1 = 1,0 und beide Zielzeilen mit Provenienz | **erfüllt** | M1 8/8; beide `ok` |
| 2 | Kein Wert ohne Rohtextbeleg (M6 = 1,0) | **nicht erfüllt** | M6 0,7557; M6b 1,0 |
| 3 | Jede nicht rekonstruierbare Zeile ausgewiesen | **erfüllt** | S001/S2 `keine_zahlenzeilen`; T1 11 Rohzeilen; 7 `spalte_unklar` |
| 4 | Phase 23/24 und Gold byte-gleich | **erfüllt** | `git diff 6bd0201` leer (A19) |
| 5 | Synthetisch und PDF getrennt berichtet | **erfüllt** | 32 Tests + PDF-Evaluation getrennt |

**Kriterium 2 ist der einzige Fehlschlag.** Die Ursache ist eine Eigenschaft
des Textlayers, kein fehlender Beleg: Für sieben Zeilen je S004-Tabelle
liefert das PDF die Zahlen als einen Textoperator, sodass keine eigene
Zell-x existiert. Der Parser erfindet sie nicht. Eine Lösung wäre ein
zweiter Extraktionspfad (Content-Stream-Geometrie oder OCR); der ist in
Phase 24A nicht gebaut.

## 7. Zielzeilen (vollständige manuelle Prüfung)

| Zielzeile | Arm/Faktor | M | SD | Seite | x | y | Rohtext | Urteil |
|---|---|---:|---:|---:|---:|---:|---|---|
| S001/T1 Overall | Claude | 67,52 | 20,21 | 7 | 136,16 | 332,68 | `67.52 (20.21)` | ok |
| S001/T1 Overall | Human | 59,91 | 19,44 | 7 | 212,72 | 332,68 | `59.91 (19.44)` | ok |
| S004/T2 Study 2 Policy Support | Message Source / Human | 4,21 | 0,51 | 7 | 174,84 | 215,88 | `4.21 (0.51)` | ok |
| S004/T2 Study 2 Policy Support | Message Source / AI | 4,17 | 0,62 | 7 | 230,28 | 215,88 | `4.17 (0.62)` | ok |

Gegenprobe an `data/meta_nachbau/phase24_rekonstruktion/seiten/S004_p7.png`:
Die Spaltenfolge ist Human, AI; die Policy-Support-Zeile steht direkt über
`Study 3`. Die Gegenzeile unter `Message Label` (4,22/0,53 und 4,16/0,60)
ist ausgewiesen, damit die Verwechslung nicht unbemerkt bleibt.

## 8. Befunde

### 8.1 `354` ist gedruckt — aber in der falschen Tabelle

Phase 24 hielt fest: „Table 1 druckt keine Arm-n-Spalte“ und leitete daraus
„kein Tabellen-n“ ab. Der erste Satz bleibt richtig, der zweite ist zu weit:

- **S001/T1** (Compliance) hat keine n-Spalte. `t(695)` impliziert bei
  gleichen Varianzen 697 Beobachtungen.
- **S001/T2** (Accuracy) druckt `n` je Bedingung: 180, **354**, 353, 354, 353.
- **S001/S1** („Number of Repetitious Syntactic or Rhetorical Features by
  Persuader“) druckt 351, 353, 374 — **Meldungen**, keine Personen; S001/T3
  nennt für dieselben Persuader 3.414/3.598/3.107 Meldungen.
- Die OSF-Nachrechnung des Compliance-Datensatzes nennt 351 LLM und 346
  Mensch; 351 + 346 = 697, konsistent mit `t(695)`.

**Folgerung:** `354` ist kein fehlender Wert, sondern ein Wert aus einem
**anderen Outcome**. 354 + 346 = 700 und 354 + 351 = 705 passen nicht zu
`t(695)`. Die Gold-n 354 ist damit wahrscheinlich aus Tabelle 2 (Accuracy)
übernommen. Das ist eine Hypothese mit Indizien, keine Umklassifikation; der
Goldstandard bleibt unverändert.

Für S004 gilt weiter: `F(1,343)` ist ein Freiheitsgrad. Bei einer
zweifaktoriellen 2×2-ANOVA folgt N = 347, also etwa 173,5 je Arm. `174` ist
nicht gedruckt und liegt nur gerundet in dieser Nähe; die Herkunft bleibt
offen. Als belegt gilt sie nicht.

### 8.2 S004/T2 und T3 tragen dieselben M/SD

Beide Tabellen haben 22 Zeilen und **88 identische M/SD-Zellen**; keine
weicht ab. Sie unterscheiden sich in vier Zeilen bei F/η², also in
verschiedenen ANOVA-Modellen. Die M/SD sind **keine unabhängige zweite
Evidenz**; T3 darf nicht als Bestätigung von T2 zählen.

### 8.3 Gruppenköpfe waren ein Parser- und ein Referenzfehler

Die frühere Fassung erzeugte `Gender Female`, `Race White or Caucasian …`,
`Education Less than High School` und markierte die n(%)-Zeilen als
`unvollstaendig`. Beides ist behoben: 3 Gruppenköpfe, 12 n(%)-Zeilen als
`ohne_m_sd`, Alterszeile (bei 6 pt `spalte_unklar`), 0 `unvollstaendig`.

Der Referenzeintrag `Gender Female` zeigt, dass dieselbe Zusammenziehung
auch beim manuellen Schreiben passieren kann. Der Alias ist deshalb
explizit und dokumentiert, statt die Referenz still zu ändern.

### 8.4 Fortsetzung Seite 6: ausgewiesen, nicht integriert

S004/T1 endet auf Seite 5 bei y=66,36 und setzt auf Seite 6 mit **11
Datenzeilen** fort (4-year College, Master's, Doctoral, acht
Income-Kategorien). Die Zeilen sind als `fortsetzung.rohzeilen` vollständig
gelistet, aber nicht dem Tableau zugeordnet.

Grund: `pypdf` und `pdftotext -layout` sind sich bei der Label-Zahl-Paarung
im Income-Block **uneinig**. `pypdf` paart `Below $15,000` mit 32 (10,9 %),
`pdftotext` setzt `Income` auf diese Zeile und verschiebt die Labels um
eine Zeile. Eine gerenderte Seite 6 liegt nicht vor (`pdftoppm` fehlt).
Ohne unabhängige Sicht wäre die Zuordnung geraten; sie unterbleibt.

### 8.5 Die 6-pt-Toleranz ist primär — mit messbaren Kosten

Die Präregistrierung nennt ±6 pt um die Spaltenmitte und erklärt Toleranzen
für unveränderlich. **Die primäre Auswertung hält sich daran.** Gemessen
beträgt die Streuung der Linkskanten in diesen PDFs maximal **7,44 pt**.
Der minimale Spaltenabstand ist global **28,32 pt** (S001/TS1), in S004/T2
**42,84 pt**; die frühere Angabe „55,4 pt“ war nur der erste Pitch einer
Tabelle.

Folge bei 6 pt: **7 Zeilen** werden `spalte_unklar`:

| Tabelle | Zeile | links | rechts | Zelltyp |
|---|---|---:|---:|---|
| S004/T1 | Age | 7,08 | 7,03 | M/SD |
| S004/T2 | Study 1 Counterarguing | 7,44 | 2,46 | F |
| S004/T2 | Study 2 Transportation | 7,44 | 2,46 | F |
| S004/T2 | Study 3 Counterarguing | 6,24 | 6,21 | M/SD |
| S004/T2 | Study 3 Self-Referencing | 6,24 | 6,21 | M/SD |
| S004/T3 | Study 3 Counterarguing | 6,24 | 6,21 | M/SD |
| S004/T3 | Study 3 Self-Referencing | 6,24 | 6,21 | M/SD |

**Zweiter Geometriebeleg (rechte Zellkante, nur Diagnose).** Die rechte
Kante bestätigt 4 der 7 Zellen (2,46 pt): Die beiden F-Zellen und die
beiden M/SD-Zellen in Study 3 liegen auch rechts innerhalb von 6 pt. Drei
bleiben außerhalb: Age (7,03) und die beiden 6,21-Zellen. Damit sind 4/7
geometrisch bestätigt, 3/7 bleiben Grenzfälle. Die primären Metriken werden
dadurch **nicht** angehoben; die Diagnose steht in `rekonstruktion.json`
als `abw_rechts`.

Daraus folgen M2 26/30, M3 256/260, M4 97/99, M5 96/98, M5b 86/88. Bei
14 pt sind alle 7 Zeilen `ok` und M2–M5 erreichen 1,0 — diese Fassung steht
getrennt unter `sensitivity_14pt`. Sie ist **keine** Ersatzmessung.

**Die Shift-Prüfung war zwischenzeitlich falsch.** Eine frühere Fassung
prüfte den Abstand zur *nächstgelegenen* statt zur *zugewiesenen* Spalte;
ein Ein-Spalten-Shift passierte dadurch 7 von 10 Zellen. Jetzt gilt
`abs(x - x_zugewiesen) > Toleranz`; A32 testet einen Shift um 42,84 pt,
inklusive einer Platzhalterzelle ohne x. Bei 6 pt wird jede Verschiebung um
mindestens eine Spalte für **geometrisch belegte** Zellen erkannt. Die 140
Zellen mit `spaltenpruefung = "reihenfolge"` haben keine eigene x und
bleiben von dieser Prüfung unberührt.

### 8.6 Der Prüfstandard ist belegt, aber nicht unabhängig ausgewählt

`pruefstandard.json` wurde vor der ersten Parserausführung im Worktree
geschrieben, aber erst mit dem Parser committet. Die Git-Historie belegt
die Reihenfolge nicht. Zwei Gegenmittel:

1. **pdftotext:** 299/299 Referenzwerte stehen wortgleich in der Ausgabe
   eines anderen Extraktors auf derselben Seite.
2. **Kein Parserzugriff:** Der Parser liest die Datei nie; nur die Auswertung
   lädt sie nach dem Lauf.

Was fehlt: eine zweite, unabhängig geschriebene Referenz (andere Person oder
anderes Werkzeug) für die **Auswahl** der Zellen. Das bleibt offen.

### 8.7 Unbenannte Tabellen: Scanner vorhanden, aber eng

`_ohne_caption_scan` sucht Zahlenblöcke (≥3 Zahlen, ≥2 Zeilen) außerhalb
caption-gebundener Bereiche und außerhalb der T1-Fortsetzung, mit
`x0 > 60` und Zeilenlänge < 140. Auf diesen PDFs findet er **keinen**
Kandidaten; A30 prüft den Zustand synthetisch. Eine Tabelle am linken Rand
oder mit sehr langen Zeilen könnte ihm entgehen. Der Scanner ist damit ein
Netz, kein Beweis.

## 9. Fehlerfälle und Grenzen

| Fall | Zustand | Konsequenz |
|---|---|---|
| S004/T1 Fortsetzung Seite 6 | `seitenuebergreifend`, 11 `rohzeilen` | nicht zugeordnet; Extraktoren uneinig |
| S001/S2 ohne Zahlenzeilen | `unvollstaendig`, `keine_zahlenzeilen` | 0 Zeilen; ausgewiesen |
| 7 Zeilen außerhalb 6 pt | `spalte_unklar` | ausgewiesen, nicht stillschweigend übernommen |
| 140 Zellen ohne eigene Zell-x | `spaltenpruefung = "reihenfolge"` | Reihenfolge belegt, Geometrie nicht |
| Überlappende Tabellenbereiche | in diesen PDFs nicht beobachtet | nicht getestet |
| Fehlende Unterschrift | Scanner + A30 | erkannt, aber Scanner eng |
| Mehrdeutige Zeile/Zelle | `mehrdeutig_*` | kein Effekt aus mehrdeutigen Zeilen |
| Andere Verlage/Scans | nicht untersucht | keine Aussage |

Weitere Grenzen: nur zwei PDFs, zwei Layouttypen, keine OCR, keine
Produktionsfreigabe, keine Extraktion von F/p/η² als Effektgröße. Die
Fortsetzung von T1 ist die einzige bekannte Lücke im Inventar.

## 10. Testprotokoll

`scripts/phase24a_tests.py`: **32/32 bestanden** (`tests.json`, Exit 0).

| Test | Prüfung |
|---|---|
| A1 | 8 Tabellen, Seite/ID; 7 mit Datenzeilen, S001/S2 ohne |
| A2 | S004/T2: Studien 1/2/3, Zeilen 5/9/8, insgesamt 22 |
| A3 | S001/T1 Overall: Claude 67,52/20,21, Human 59,91/19,44 |
| A4 | Policy Support Message Source: 4,21/0,51 und 4,17/0,62 |
| A5 | Arm allein mehrdeutig; Faktor trennt 4,21/0,51 von 4,22/0,53 |
| A6 | n-Spalte S001/T2: 180/354/353/354/353 |
| A7 | n nur aus derselben Tabelle; S1 zählt Meldungen 351/353/374 |
| A8 | T2/T3: 88 identische M/SD-Zellen |
| A9 | Idempotenz der Zeilenlektüre |
| A10 | `15.57***` ist 15,57 mit Rohtext |
| A11 | Zellhälften `2.44` + `(0.82)` werden eine Zelle |
| A12 | Ganzzeilenrun `Word Count 69.87 51.07 14.18` |
| A13 | Gedankenstrichzeile ist kein Datenanfang |
| A14 | Jede Zelle hat Seite, y, Rohtext, x oder Run+Offset |
| A15 | S001/T3: 13 Zeilen `ohne_m_sd`, keine Paare |
| A16 | „Table 2 shows …“ ist keine Unterschrift |
| A17 | Parser + Evaluator neu; M1/M7 1,0, M2–M5/M5b unter 1,0, M6 0,7557, Sensitivität 1,0 |
| A18 | kein `354`, `174`, `4.17`, `4.21` im Parsercode |
| A19 | `git diff 6bd0201` für Phase 23/24/Gold leer |
| A20 | zwei Läufe erzeugen byte-gleiches `rekonstruktion.json` |
| A21 | T1-Fortsetzung: Seite 6, 11 Zeilen, 11 Rohzeilen |
| A22 | doppelte Labels/Werte → `mehrdeutig_*`, kein Überschreiben |
| A23 | Gruppenköpfe `Gender`/`Race`/`Education` eigene Zeilen; `Female` ohne Präfix |
| A24 | 12 n(%)-Zeilen `ohne_m_sd`, 3 Gruppen, 0 `unvollstaendig`, 1 `spalte_unklar` |
| A25 | M7: 28/28 gesamt, 25/25 Datenzeilen, 0 falsche Paare, 3/3 Gruppen |
| A26 | 6 pt primär; 7 `spalte_unklar`; 14 pt Sensitivität löst alle 7 |
| A27 | Textintegrität 81/81, unabhängig aus dem JSON nachgerechnet |
| A28 | pdftotext-Gegenrechnung 299/299 |
| A29 | Faktorzuordnung 86/88 (6 pt) |
| A30 | `ohne_caption` erkennt synthetischen Block, respektiert belegte Bereiche |
| A31 | Control- und Treatment-Rolle getrennt |
| A32 | Ein-Spalten-Shift (42,84 pt) wird an der zugewiesenen Spalte erkannt |

**Mapping zur Präregistrierung.** Die präregistrierten Fälle A1–A14 wurden
neu numeriert und erweitert:

| Präregistriert | Umgesetzt |
|---|---|
| A1 Tabellenidentität | A1 |
| A2 Studienidentität | A2 |
| A3 Zeilenidentität (5/9/8) | A2 |
| A4 9 Spalten je Studie | **Abweichung:** tatsächlich 10 numerische Spalten; die Präregistrierung war falsch. Geprüft über M3. |
| A5 M/SD-Paarung | A11, A14 |
| A6 Arm S004 | A4, A5 |
| A7 Arm S001/T1 | A3 |
| A8 n-Spalte T2 | A6 |
| A9 n-Trennung | A7 |
| A10 Mehrdeutigkeit | A22 |
| A11 Enthaltung | A15 |
| A12 Provenienz (x) | A14; M6 = 0,7557, M6b = 1,0 |
| A13 Textlayerintegrität | A27 (Inline-Label + Zellen = Zahlenzeile) |
| A14 Unveränderlichkeit | A19 |

## 11. Reproduktion

```bash
python scripts/phase24a_parser.py --dump
python scripts/phase24a_auswertung.py
python scripts/phase24a_pdftotext_pruefung.py
python scripts/phase24a_tests.py
```

Erwartet: 8 Tabellen, 84 Zeilen (81 Daten, 3 Gruppen), 573 Zellen,
193 M/SD-Paare; M1 1,0, M2 0,8667, M3 0,9846, M4 0,9798, M5 0,9796,
M5b 0,9773, M6 0,7557, M7 1,0; Sensitivität 14 pt M2–M5 1,0; 32/32 Tests;
pdftotext 299/299.

## 12. Was sich gegenüber Bericht v1 geändert hat

- „8 von 8 rekonstruiert“ → 8 identifiziert, 7 mit Datenzeilen; S001/S2
  ausgewiesen.
- T1: 13 → 16 Zeilen (13 Daten + 3 Gruppen); n(%)-Zeilen nicht mehr
  `unvollstaendig`.
- M7: fest verdrahtete 25 → 28/28 gesamt und 25/25 Datenzeilen.
- M4: Platzhalter ausgeschlossen; 97/99 bei 6 pt.
- M5: 94 → 96/98, weil Zeilenarme mitzählen.
- M5b: Faktorzuordnung 86/88 bei 6 pt.
- M6: unverändert 0,7557; nicht umdefiniert.
- Commit-Tabelle korrigiert: Prüfstandard in `fc41443`, nicht `d28b6cc`.
- Toleranz: **6 pt primär**, 7 Zeilen `spalte_unklar`, 14 pt nur Sensitivität.
- Shift-Prüfung: zugewiesene statt nächstgelegene Spalte; A32.
- Textintegrität 81/81 und pdftotext 299/299.
- Rechte Zellkante als zweiter Beleg: 4/7 der Grenzfälle bestätigt, 3/7 bleiben.
- `M3_fehler`: 4 Zeilen- und 4 Zelleneinträge, keine Folgefehler.
- Tests 21 → 32.

## 13. Nächster Schritt

**Phase 24B — n-Provenienz.** Vier Zustände (direkt belegt, rechnerisch
impliziert, widersprüchlich, fehlend), Quelle mit Zitat und Fundstelle
(Protokoll, Supplement, Register), Prüfung der Einheit (Personen vs.
Meldungen) und der Tabelle. Die OSF-Nachrechnung (351/346) ist
`rohdaten_reanalyse`, kein gedrucktes Tabellen-n.

**Danach:** Die 7 Zeilen außerhalb 6 pt brauchen einen zweiten
Geometriepfad (rechte Zellkante oder Content-Stream), damit die Toleranz
nicht über Validität entscheidet; die T1-Fortsetzung braucht eine gerenderte
Seite; dann eine zweite unabhängige Referenz und ein neuer, präregistrierter
Modelllauf mit mehr Studien. Phase 23 bleibt als 0/2-Pilot unverändert,
Phase 24 als Study-2-Prototyp unverändert.
