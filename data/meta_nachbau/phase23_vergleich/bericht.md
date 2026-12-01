# Phase 23 — Audit vor dem ersten Modellaufruf

> **Nachtrag nach dem Pilotlauf (2026-12-01):** Der Lauf ist ausgeführt.
> 8 Aufrufe, A und B je Klasse 4, 0/2 Freigaben. Ergebnis und
> Quellenprüfung: `pilot_ergebnis.md`. Die folgenden Abschnitte sind der
> historische Vorlauf-Audit; der aktuelle Status steht im Nachtrag und in
> `pilot_ergebnis.md`.

**Stand vor dem Lauf.** Zum Auditzeitpunkt gab es keinen Modellaufruf und
kein `ergebnis.json`. Die Präregistrierung
liegt unverändert vor; die vor dem Lauf nötigen Präzisierungen stehen im
**Nachtrag 01** (`nachtrag_01.md`) und in `abweichung_04.md`. Die
wissenschaftlichen Grundlagen — Code, Schema, PDFs und Textlayer — sind über
`eingefroren.json` gehasht; der Runner prüft diese Hashes vor dem ersten
Netzzugriff.

**Status des Audits:** 26/26 Prüfungen bestanden (siehe
`audit_vorlauf.md`). Der Audit selbst hat kein Modell aufgerufen; die dabei
gefundenen Bewertungslücken wurden vor dem Lauf korrigiert und dokumentiert.
Das Audit belegt Vergleichbarkeit, nicht Wirksamkeit.

## Das Wichtigste in fünf Sätzen

1. Der Vergleich ist technisch bereit: A und B nutzen dasselbe Modell,
   dieselben Einstellungen, dieselbe nachgelagerte Prüfung und dieselbe
   Goldzeile.
2. Die Stichprobe ist **n = 2 Effekte aus zwei Studien** (S001, S004), nicht
   vier. Die vier vertragsfähigen Effekte stammen aus drei Studien; S007
   steuert zwei Experimente derselben Publikation bei.
3. S007 ist kein einfacher vierter Effekt: kein PDF, und `SE_diff` ist aus
   dem 95%-CI abgeleitet, während der Vertrag nur `berichtet` zulässt.
4. Die frühere „korrekte Enthaltung 1,0“ war falsch gezählt. S001 und S004
   sind **Klasse 4** (unnötige Ablehnung), weil ihre Quelle die Pflichtfelder
   trägt; die Phase-19-Antworten taten es nicht.
5. Eine falsche Freigabe ist eine harte Sperre. Abdeckung kann sie nicht
   ausgleichen; ein alles ablehnender Validator gewinnt keine korrekte
   Enthaltung.

## Die sechs Fragen des Audits

| # | Frage | Antwort | Beleg |
|---:|---|---|---|
| 1 | Sind die vier Effekte unabhängig bewertbar? | **Separat bewertbar, aber nicht vier unabhängige Studien.** Jeder Effekt hat einen eigenen Vertrag und eine eigene Goldzeile; S001/S004 sind im Vision-Lauf bewertbar, S007 nicht. Vier Verträge aus drei Studien; S007/R001 und R002 sind zwei Experimente einer Publikation. Der Lauf nutzt n=2 aus zwei Studien. | `audit_vorlauf.json` 1a/1b, `nachtrag_01.md` §4 |
| 2 | Sind die Goldreferenzen für A und B identisch? | **Ja.** Eine Goldzeile je Effekt aus `effects_raw.csv`, dieselbe Variable an beide `bewerte`-Aufrufe. Eine manipulierte Goldzeile ändert nur die Bewertung, nicht Auswahl, Freigabe, Codes oder Effekt. | 2a/2b |
| 3 | Sind die Bedingungen bis auf Prompt und Vertragsinformation identisch? | **Ja für Modell, Temperatur, Renderung und Prüfung.** Der Prompt ist die Intervention: A1 identifiziert die Struktur, B1 listet Kandidaten. B hat zwei Kandidatenquellen (B1+B2), A eine (A2). Das ist ein auszuweisender Confounder. | 3a–3c, §5 |
| 4 | Werden Antworten, Kandidaten und Entscheidungen getrennt gespeichert? | **Ja.** Pro Aufruf: Prompt, Rohantwort, Kandidaten, Meta; die Entscheidung steht in `ergebnis.json`. Die Kandidatendatei ist ein reiner Parse der Antwort und wird vor jeder Goldberührung geschrieben. | 4a/4b |
| 5 | Kann die Auswertung Gold in Modellantworten einschleusen? | **Nein.** Jeder instanziierte Prompt wird vor dem Aufruf blind geprüft; `bewerte` schreibt nicht und verändert keine Kandidaten. Gold wird nur beim Bewerten gelesen. | 5a–5c |
| 6 | Ist der Bericht gegen nachträgliche Regeländerungen abgesichert? | **Ja, soweit vor dem Lauf möglich.** `nachtrag_01.md` legt Vergleichseinheit, Klassen und Entscheidungsregel fest; `eingefroren.json` friert die Grundlagen ein; nach `ergebnis.json` wird keine Regel geändert. | 6a–6d, 8 |

## Was der Audit geändert hat

Der Audit hat kein Modell aufgerufen, aber drei Lücken gefunden. Sie wurden
vor dem Lauf korrigiert und in den Auditfällen festgehalten:

| Lücke | Korrektur | Prüfung |
|---|---|---|
| Ein beliebiger Paper-Satz im Pool galt als Tabellenbeleg | `belegt` kommt nur aus den **ausgewählten** Kandidaten; eine Caption ohne Nummer muss mit `Table`/`Tabelle` beginnen | 7b |
| S004 ohne Zeitpunkt galt als Klasse 1 | Zeitpunkt ist Pflicht, außer bei quellenstillen Effekten (S001) | 7c |
| `Table 2 shows...` galt als Caption | die Tabellenangabe muss Caption-Form haben | 7d |
| `Table 2.1` galt als `Table 2` | exakte Tabellen-ID, Untertabelle bleibt erhalten | 7e |
| Ein HTTP-Fehler beendete den Lauf sofort | ein Wiederholungsversuch je Aufruf, global höchstens zehn Versuche | 5d |
| Die Hashliste ließ Blindcheck, Schema, PDFs und Textlayer aus, und eine Teilmenge bestand den Preflight | feste Pflichtliste im Runner; fehlende Einträge brechen ab | 8b |
| Ein defektes `eingefroren.json` warf einen `JSONDecodeError` | der Preflight meldet den Befund statt abzustürzen | 8c |

Das ist keine nachträgliche Ergebniskorrektur: Zum Auditzeitpunkt gab es
keinen Aufruf und kein `ergebnis.json`. Die Korrekturen machten den
Vergleich strenger.

## A — Vertragsqualität unabhängig vom Modell

Jede Anforderung in den zwölf Verträgen ist klassifiziert:

| Herkunft | Anzahl | Bedeutung |
|---|---:|---|
| `protokoll` | 48 | Review-Frage bzw. Auswertungsverfahren (Methode, Pflichtfelder, erlaubte Herkunft) |
| `quelle` | 70 | unabhängig verifizierte Quellenbeschreibung (Phase 21) |
| `unbekannt` | 3 | nicht belegt, Quelle vorhanden |
| `nur_originalpublikation` | 11 | kein PDF im Bestand, nur am Original klärbar |

Die 48 Protokoll-Anforderungen sind bei allen zwölf Zeilen identisch: vier je
Vertrag, unabhängig vom Paper. Die 70 Quellenangaben verteilen sich
unterschiedlich — S001 und S004/R001 haben je sieben, S005 und S006 je vier.

**Blindcheck: sauber.** Für jede Zeile wurden alle Goldwerte mit mindestens
drei Stellen gegen den Vertragstext geprüft — ganze Zahlen wie `n = 354`
eingeschlossen. **Kein Treffer.** Die Verträge enthalten keine Zielwerte;
maschinell geprüft, nicht behauptet.

Drei Anforderungen bleiben `unbekannt`: S002/R001 (Zeile), S002/R002
(Zeitpunkt), S004/R002 (Zeile). Elf sind nur am Original klärbar — das sind
die Zeilen ohne PDF.

## B — Kandidatenauswahl gegen plausible Alternativen

Sieben Gegenbeispiele, **7/7 bestanden**. Jedes ist ein vollständiger,
kohärenter Kandidatensatz, der nur an einem Merkmal scheitert:

| Fall | Erwartet | Ergebnis |
|---|---|---|
| B1 richtige Tabelle, falsche Zeile | Ablehnung | V4 |
| B2 richtige Zeile, falscher Zeitpunkt | Ablehnung | V5 |
| B3 richtige Arme, falscher Kontrast | Ablehnung | V6/V15/V18 |
| B4 richtige Statistik, falsches Outcome | Ablehnung | V4 |
| **B5a zwei kohärente Sätze, Zeile entscheidet** | Freigabe der richtigen | **0,04 / 0,0433** |
| **B5b zwei kohärente Kontrastspalten, eine passt** | Freigabe der richtigen | **0,014 / 0,020** |
| **B5c zwei Sätze ohne Zeilenlabel** | Enthaltung | **V4** |

B5 ist der entscheidende Fall: Der Validator entscheidet, wenn die Evidenz
reicht (B5a/B5b), und enthält sich, wenn nicht (B5c). Die erste Fassung von
B5a hatte noch die Enthaltung als Erfolg gewertet — das war die schwächere
Anforderung und ist korrigiert (`abweichung_01.md`).

## C — Fehler nicht nur als Ablehnung zählen

Die fünf Phase-19-Antworten durch dieselbe Logik, in fünf Klassen:

| Klasse | Anzahl | Effekte |
|---|---:|---|
| 1 korrekte Freigabe | **0** | – |
| 2 korrekte Enthaltung | **0** | – |
| 3 falsche Freigabe | **0** | – |
| 4 unnötige Ablehnung | **2** | S001/R001, S004/R001 |
| 5 nicht entscheidbar | 3 | S002/R001, S002/R002, S004/R002 |

Kennzahlen: Abdeckung 0,0; korrekte Enthaltung **0,0** (0 von 2
Ablehnungen); Präzision und Fehlfreigaberate nicht definiert (keine
Freigabe).

**Warum S001 und S004 Klasse 4 sind:** Ihre Quelle trägt die Pflichtfelder
(M/SD/n bzw. M/SD/n), aber die Phase-19-Antworten lieferten sie nicht
vollständig. Die Ablehnung war gegenüber der **Antwort** richtig, gegenüber
der **Quelle** ist sie eine verfehlte Extraktion. Klasse 4 heißt hier nicht
„der Validator hat zu Unrecht abgelehnt“, sondern „der Effekt war aus der
Quelle konstruierbar und wurde nicht freigegeben“. Die Diagnose
`pool_korrekt` ist bei beiden **falsch**: Die Werte fehlten bereits im
Kandidatenpool. Das ist ein Extraktionsfehler, kein Validatorfehler.

**Die frühere Zahl 1,0 ist zurückgezogen.** Sie entstand, weil Klasse 2 an
der Antwort statt an der Quelle entschieden wurde: Eine Antwort ohne die
nötigen Werte galt als „keine korrekte Konstruktion möglich“, also als
korrekte Enthaltung. Damit hätte ein Validator, der alles ablehnt, eine
perfekte Enthaltungsquote erhalten. `nachtrag_01.md` §2 korrigiert das.

Die wichtigen Nullen sind jetzt anders zu lesen:

- **Klasse 3 = 0:** Keine falsche Freigabe. Der Validator hat nichts
  durchgelassen, was falsch war.
- **Klasse 2 = 0:** Keine korrekte Enthaltung. Beide Ablehnungen trafen
  belegbare Effekte; sie sind keine Enthaltungen, sondern Fehlschläge der
  Extraktion.
- **Klasse 4 = 2:** Die Quelle trug den Effekt, die Pipeline gab ihn nicht
  frei. Das ist die ehrliche Beschreibung des Phase-19-Stands.

**Klasse 5 ist keine Modellschuld.** Dort fehlt die Quelleninformation
(unvollständiger Vertrag), nicht die Leistung. Sie verdeckt aber etwas: Zwei
der drei Fälle (S002/R001 und S002/R002) sind nachweislich falsche
Spaltenwahlen des Modells. Sie bleiben in Phase 20/21 dokumentiert, zählen
hier aber nicht als Fehler, weil der Vertrag die Zielzeile nicht hergibt.

**Abdeckung der Stichprobe:** Von den vier vertragsfähigen Zeilen haben zwei
eine Phase-19-Antwort. S007 wurde nie extrahiert. Der Rückvergleich deckt
also 2 von 4 ab — das steht so im Bericht, nicht in einer Fußnote.

## Die Vergleichseinheit

Die vollständige Regel steht in `nachtrag_01.md` §1. Kurz:

| Rang | Kennzahl | Rolle |
|---:|---|---|
| 0 | Falsche Freigaben (Klasse 3) | **Harte Sperre** |
| 1 | Klasse 1: vollständige Quellenzuordnung + korrekte Konstruktion | **Primär** |
| 2 | Klasse 2: korrekte Enthaltung, nur bei nicht belegbarer Quelle | **Hoch** |
| 3 | Abdeckung | **Sekundär, nie ausgleichend** |
| 4 | Korrekte Effektkonstruktion | Teil von Klasse 1 |

B ist besser, wenn Klasse 3(B) = 0 **und** Klasse 1(B) > Klasse 1(A). Bei
gleicher Trefferzahl entscheidet die kleinere Zahl unnötiger Ablehnungen;
eine niedrigere Fehlfreigaberate bei gleicher Trefferzahl ist eine
Risikoverbesserung, kein Wirksamkeitsnachweis. Beide null Treffer: Der
Vergleich ist uninformativ.

## Die Stichprobe: vier Verträge, drei Studien, zwei PDFs

| Effekt | Vertrag | PDF | Gold | im Lauf |
|---|---|---|---|---|
| S001/R001 | ja | ja | M/SD/n gedruckt | **ja** |
| S004/R001 | ja | ja | M/SD/n gedruckt | **ja** |
| S007/R001 | ja | **nein** | `M_diff`, `SE_diff` aus CI abgeleitet | nein |
| S007/R002 | ja | **nein** | `M_diff`, `SE_diff` aus CI abgeleitet | nein |

S007/R001 und S007/R002 sind zwei Experimente derselben Publikation. Vier
Effekte sind also **nicht vier unabhängige Studien**. Der Lauf umfasst zwei
Effekte aus zwei Studien; Aussagen über Studienpopulationen oder
Tabellenvielfalt sind damit nicht möglich.

S007 ist auch kein gleichwertiger vierter Effekt: Ohne PDF kann der
Vision-Lauf die Seite nicht rendern, und `SE_diff` ist aus dem 95%-CI
abgeleitet, während der Vertrag nur `berichtet` akzeptiert. Ein Lauf mit
abgeleiteten Werten wäre eine andere Extraktionsregel. Die PDF-Beschaffung
ist eine sinnvolle Erweiterung, aber keine Voraussetzung für den korrekten
n=2-Vergleich.

## Der Aufrufplan

`scripts/phase23_plan.py` baut beide Bedingungen und prüft die
Voraussetzungen, ohne Netz:

| Aufruf | Bedingung | Prompt-Hash | PNG |
|---|---|---|---|
| S001/R001#A1 | A, Schritt 1 | `cb9db0c1…` | 348.504 B |
| S001/R001#A2 | A, Schritt 2 | Vorlage `b9cec708…` | 348.504 B |
| S001/R001#B1 | B, Schritt 1 | `c04b94a7…` | 348.504 B |
| S001/R001#B2 | B, Schritt 2 | Vorlage `a0f176f8…` | 348.504 B |
| S004/R001#A1 | A, Schritt 1 | `d30dab15…` | 346.226 B |
| S004/R001#A2 | A, Schritt 2 | Vorlage `ccb83d51…` | 346.226 B |
| S004/R001#B1 | B, Schritt 1 | `ba16120d…` | 346.226 B |
| S004/R001#B2 | B, Schritt 2 | Vorlage `9bae3f76…` | 346.226 B |

Der A1-Hash `cb9db0c1…` stimmt **exakt** mit dem in Phase 19 gespeicherten
`prompt_sha256` überein. Bedingung A ist damit nachweislich der alte Prompt,
keine Rekonstruktion. Für A2 und B2 ist der Prompt erst zur Laufzeit
vollständig; der Hash der Vorlage und der instanziierte Prompt werden beim
Lauf mitgeschrieben.

**Plan und Runner sind jetzt identisch.** Der B1-Hash für S001 ist
`c04b94a7…`, nicht mehr `35b414bf…`: Der Plan hatte die doppelte Zielgröße
`compliance rate (Compliance rate)` roh eingesetzt, der Runner sie
normalisiert. Beide nutzen jetzt `phase23_prompts.prompt_b_bauen`; S004
bleibt bei `ba16120d…`. Der Grund steht in `abweichung_04.md`.

Der Blindcheck der B1-Prompts ist leer (je 6 Goldtokens geprüft, 0 Treffer).
Acht Aufrufe, Obergrenze zehn Versuche: ein Wiederholungsversuch je Aufruf,
global höchstens zehn. Der Trockenlauf (gespeicherte Antworten, ohne Netz)
lehnt beide Effekte mit denselben Codes ab wie Phase 22 — die Kette ist damit
geprüft, nicht nur beschrieben.

## Ablage, Blindheit und Einfrieren

Pro Aufruf werden getrennt geschrieben:

- `rohdaten/<effekt>_<A1|A2|B1|B2>.prompt.txt`
- `rohdaten/<effekt>_<A1|A2|B1|B2>.antwort.txt`
- `rohdaten/<effekt>_<A1|A2|B1|B2>.kandidaten.json`
- `rohdaten/<effekt>_<A1|A2|B1|B2>.meta.json`
- `ergebnis.json` mit Auswahl, Validatorurteil, Klassen und Effekt

Die Kandidatendatei ist ein reiner Parse der Antwort und wird vor jeder
Goldberührung geschrieben. `bewerte` schreibt nicht und verändert keine
Kandidaten. Der kombinierte B-Pool ist ein reiner Parse von B1+B2.

Vor dem ersten Netzzugriff prüft `--go`:

1. `PHASE23_FREIGABE=1` ist gesetzt,
2. `eingefroren.json` stimmt mit den aktuellen Dateien überein,
3. jeder instanzierte Prompt enthält keinen Goldwert.

Ein HTTP-Fehler wird einmal wiederholt; global sind höchstens zehn Versuche
erlaubt. Bei einem Fehler bricht der Lauf **vor** dem Netz ab. Ein
versehentlicher Start ist damit ausgeschlossen, nicht nur durch Disziplin.

## Was jetzt bewiesen ist — und was nicht

| Aussage | Status |
|---|---|
| Duplikate gelangen nicht in die Konstruktion | durch T15 gestützt |
| Armvertauschung wird erkannt | durch Tests gestützt |
| Unpassende Kontrastspalten werden ausgeschlossen | durch Tests gestützt (B3, B5b) |
| Bei zwei kohärenten Kandidaten wird entschieden oder abgestanden | gestützt (B5a/B5b/B5c) |
| Verträge enthalten keine Goldwerte | maschinell geprüft |
| Klasse 1 prüft die ausgewählten Werte, die Tabelle und den Zeitpunkt | maschinell geprüft (Audit 7/7b/7c/7d) |
| Ein Pool-Satz kann keine fehlende Tabelle verdecken | maschinell geprüft (Audit 7b) |
| S004 ohne Zeitpunkt ist Klasse 3, S001 bleibt die Ausnahme | maschinell geprüft (Audit 7c) |
| `Table 2.1` wird nicht als `Table 2` akzeptiert | maschinell geprüft (Audit 7e) |
| HTTP-Fehler werden begrenzt wiederholt | maschinell geprüft (Audit 5d) |
| Eine Teilmenge der Hashliste besteht den Preflight nicht | maschinell geprüft (Audit 8b) |
| Ein defektes `eingefroren.json` bricht sauber ab | maschinell geprüft (Audit 8c) |
| Klasse 2/4 entscheidet die Quelle, nicht die Antwort | maschinell geprüft (Audit 7) |
| Plan und Runner erzeugen denselben Prompt | maschinell geprüft (Audit 3a) |
| Rohantwort, Kandidaten und Entscheidung sind getrennt | maschinell geprüft (Audit 4a) |
| Die richtige Interpretation realer Paper wird zuverlässig gefunden | **nicht belegt** |
| Die Architektur verbessert die Extraktionsleistung | **nicht belegt; Pilot 0/2** |
| Die vier Effekte sind vier unabhängige Studien | **nein — drei Studien, zwei PDFs** |

Der Lauf liegt vor: A und B erreichen je 0/2; die Architektur bleibt ein
Prototyp, kein Wirksamkeitsnachweis. Details: `pilot_ergebnis.md`.

## Grenzen

- **n = 2, zwei Studien.** Der Vergleich kann einen Unterschied zeigen, aber
  keinen belegen. Vier Effekte wären keine vier Studien; S007 ist zudem
  nicht vergleichbar (kein PDF, abgeleiteter SE).
- **B hat zwei Kandidatenquellen.** Ein positiver B-Effekt kann aus der
  zusätzlichen Kandidatenliste stammen, nicht nur aus der
  Vertragsinformation.
- **S001 trägt den bekannten Einheitenfehler** im Gold (`SD_control = 19,44`
  in Prozent, während die Mittelwerte Proportionen sind). Die Primärmetrik
  vergleicht die Eingaben einheitenbewusst, nicht die SE-Gleichheit; der
  Fehler bleibt dokumentiert, nicht korrigiert.
- **Klasse 4 mischt zwei Ursachen:** Extraktionsfehler (Pool ohne Werte) und
  Validatorfehler (Pool mit Werten, trotzdem abgelehnt). `pool_korrekt`
  trennt sie im Ergebnisbericht.
- **Zeile, Spalte und Zeitpunkt sind Modellangaben.** Klasse 1 prüft ihre
  Konsistenz mit dem Vertrag; unabhängig gegen das PDF geprüft wird nur die
  Tabelle (Caption/Textlayer). Eine echte externe Zeilen- und Spaltenprüfung
  bleibt einer separaten Quellenprüfung vorbehalten; im Pilot gab es 0
  Freigaben und damit 0 freigabebezogene PDF-Prüfungen.
- **Die Gegenbeispiele sind synthetisch.** Sie belegen die Regelanwendung,
  nicht die Leistung auf realen Tabellen.
- **Ein Modell.** Die Aussage gilt für `qwen3-vl-30b-a3b-instruct-awq` bei
  Temperatur 0,0; nicht für andere Modelle.

## Empfehlung

**Der Acht-Aufrufe-Lauf ist ausgeführt — mit n=2 und der ausgewiesenen
Grenze.** Das Audit hatte die sechs Fragen beantwortet; die verbleibenden
Unsicherheiten sind im Ergebnisbericht ausgewiesen. Der Lauf kostete acht
Aufrufe, überschrieb nichts und war durch `PHASE23_FREIGABE=1` plus
Hash-Preflight gesichert.

**S007-PDF nicht als Voraussetzung behandeln.** Die Beschaffung ist sinnvoll,
aber sie löst das Problem nicht: S007 braucht zusätzlich eine Regel für
abgeleitete SEs, sonst lehnt der Validator den Effekt wegen `herkunft:
abgeleitet` ab. Das wäre ein neuer Vergleich, nicht eine größere Stichprobe
im selben Design.

**Keine Regeländerung mehr vor dem Lauf.** Die Versuchung, nach den ersten
Antworten eine Klasse oder Toleranz zu verschieben, ist der eigentliche
Fehler. `nachtrag_01.md` §8 hält fest: Nach `ergebnis.json` wird berichtet,
nicht nachjustiert.

**Nachtrag:** Der Lauf ist ausgeführt. Die Empfehlung ist damit erledigt;
das Ergebnis ist 0/2 (A/B Klasse 4). Aus diesem Pilot folgt keine
Produktionsfreigabe; der nächste Schritt ist ein unabhängiger Test mit
weiteren Studien (`pilot_ergebnis.md` §8).
