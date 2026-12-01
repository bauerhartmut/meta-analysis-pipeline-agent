# Nachtrag 01 zur Präregistrierung — Vergleichseinheit, Klassen und Einfrieren

**Zeitpunkt:** vor dem ersten Modellaufruf. Es gibt kein `ergebnis.json`.
**Verhältnis zur Präregistrierung:** Die Präregistrierung bleibt unverändert.
Dieser Nachtrag präzisiert die Auswertung und ersetzt die veralteten
Hashzeilen in §9. Er ist bindend, weil er vor dem ersten Aufruf geschrieben
und committet wird.

## 1. Was als Verbesserung zählt

Die Reihenfolge ist lexikografisch, nicht additiv. Eine höhere Abdeckung kann
eine falsche Freigabe nicht ausgleichen.

| Rang | Kennzahl | Bedeutung | Rolle |
|---:|---|---|---|
| 0 | Falsche Freigaben (Klasse 3) | Ein falscher Effekt wird akzeptiert | **Harte Sperre** |
| 1 | Vollständige Quellenzuordnung + korrekte Konstruktion (Klasse 1) | Tabelle, Zeile, Spalte, Zeitpunkt, Kontrast und ausgewählte Werte stimmen | **Primär** |
| 2 | Korrekte Enthaltung (Klasse 2) | Die Quelle trägt den Vertrag nicht; die Ablehnung ist begründet | **Hoch** |
| 3 | Abdeckungsrate | Anteil freigegebener Effekte | **Sekundär, nie ausgleichend** |
| 4 | Korrekte Effektkonstruktion | Die ausgewählten Werte ergeben den Effekt | **Teil von Klasse 1** |

Die Entscheidungsregel:

1. Hat B **eine** falsche Freigabe (Klasse 3 > 0), ist B **nicht besser** —
   unabhängig von Klasse 1, Klasse 2 oder Abdeckung.
2. Ist Klasse 3(B) = 0 und Klasse 1(B) > Klasse 1(A), ist B besser.
3. Sind Klasse 1 und Klasse 3 gleich, entscheidet die kleinere Zahl
   unnötiger Ablehnungen (Klasse 4). Ist auch die gleich, ist kein
   Unterschied nachweisbar.
4. Haben beide Bedingungen null korrekte Freigaben, ist der Vergleich
   **uninformativ**. Dann wird ohne neue Hypothese kein weiterer Lauf
   gestartet.
5. Eine niedrigere Fehlfreigaberate bei gleicher Trefferzahl ist eine
   **Risikoverbesserung**, kein Wirksamkeitsnachweis. Sie wird getrennt
   ausgewiesen.

Damit wiegt eine falsche Freigabe schwerer als eine korrekte Enthaltung. Ein
Validator, der alles ablehnt, gewinnt dadurch nichts: Er erzeugt Klasse 4,
nicht Klasse 2 (siehe Abschnitt 2).

## 2. Klasse 2 und Klasse 4 entscheidet die Quelle, nicht die Antwort

„Eine korrekte Konstruktion war möglich“ heißt in diesem Vergleich: **aus der
Quelle belegbar**, nicht „in der Modellantwort enthalten“.

- **Klasse 2 (korrekte Enthaltung):** Der Vertrag ist vollständig, aber die
  Quelle trägt die Pflichtfelder nicht. Die Ablehnung ist begründet.
- **Klasse 4 (unnötige Ablehnung):** Die Quelle trägt die Pflichtfelder, der
  Effekt wurde aber nicht freigegeben. Das kann zwei Ursachen haben:
  - Der Kandidatenpool enthielt die Werte nicht → **Extraktionsfehler**.
  - Der Pool enthielt sie, der Validator lehnte trotzdem ab →
    **Validatorfehler**.

Die Diagnose `pool_korrekt` trennt beide Fälle. Sie entscheidet **nicht**
über die Klasse: Klasse 1 prüft die tatsächlich ausgewählten Werte **und die
Tabelle des ausgewählten Kandidaten**, nicht irgendeinen Treffer im Pool. Ein
korrekter Wert in einer falschen Spalte ist keine korrekte Freigabe; ein
Beleg an einem nicht ausgewählten Kandidaten zählt nicht. Ein beliebiger
Paper-Satz ist keine Tabellen-Caption, auch wenn er wortgleich im Quelltext
steht; `Table 2 shows...` trägt zwar die Nummer, ist aber keine Caption.

Klasse 1 verlangt außerdem einen **gedruckten, passenden Zeitpunkt**. S004
druckt `post`; `None` und `unbestimmt` sind dort Klasse 3. S001 ist
quellenstill (Table 1 druckt keinen Zeitpunkt) und bleibt die dokumentierte
Ausnahme: Dort ist ein fehlender Zeitpunkt kein Fehler.

Die Tabellen-ID wird **exakt** verglichen: `Table 2.1` ist nicht `Table 2`,
auch wenn die Hauptnummer stimmt. Eine Untertabelle ist eine andere Tabelle.
Eine Caption ohne Nummer braucht nach `Table`/`Tabelle` ein Satzzeichen oder
einen großgeschriebenen Anfang; `Table shows...` ist keine Caption.

**Konsequenz für Phase 23C:** S001/R001 und S004/R001 sind **Klasse 4**,
nicht Klasse 2. Ihre Quelle trägt die Pflichtfelder; die Phase-19-Antworten
taten es nicht. Die frühere „korrekte Enthaltung 1,0“ war ein Artefakt der
antwortbasierten Zählung und wird zurückgezogen. Die neue Kennzahl ist
**0,0** (0 von 2 Ablehnungen waren korrekte Enthaltungen). Das ist die
ehrliche Zahl: Die beiden Ablehnungen waren verfehlte Extraktionen, keine
belegten Enthaltungen.

## 3. Klasse 5 ist enger als bisher

Klasse 5 gilt **nur** bei unvollständigem Vertrag oder fehlender Quelle
(kein PDF für den Vision-Lauf). Eine fehlende Tabellen-Caption in der
Modellantwort ist **keine** Quellelücke: Sie ist ein Modellfehler. Eine
Freigabe ohne prüfbare Tabelle ist **Klasse 3**, keine korrekte Freigabe.

Für den Lauf sind beide Verträge vollständig und beide PDFs vorhanden.
Klasse 5 ist damit im Vergleich **unmöglich**. Das ist beabsichtigt: Ein
Modell, das die Tabelle nicht benennt, kann sich nicht in „nicht
entscheidbar“ retten.

## 4. Stichprobe: vier Effekte, drei Studien, zwei PDFs

Jeder der vier Effekte ist separat bewertbar: eigener Vertrag, eigene
Goldzeile. Vier Zeilen haben einen vollständigen Vertrag:

| Effekt | PDF | Gold | im Lauf |
|---|---|---|---|
| S001/R001 | ja | M/SD/n gedruckt | **ja** |
| S004/R001 | ja | M/SD/n gedruckt | **ja** |
| S007/R001 | **nein** | `M_diff`, `SE_diff` aus 95%-CI abgeleitet | nein |
| S007/R002 | **nein** | `M_diff`, `SE_diff` aus 95%-CI abgeleitet | nein |

Die vier Effekte stammen aus **drei Studien**: S001, S004 und S007.
S007/R001 und S007/R002 sind zwei Experimente **derselben** Publikation,
keine zwei unabhängigen Studien. Vier Effekte sind also nicht vier Studien.

S007 ist auch kein einfacher vierter Effekt: Es hat kein PDF, und `SE_diff`
ist aus dem CI abgeleitet, während der Vertrag nur `berichtet` zulässt. Ein
Vision-Lauf könnte S007 nicht rendern; ein Lauf mit abgeleiteten Werten wäre
eine andere Extraktionsregel und damit ein neuer Vergleich. Die Beschaffung
eines PDFs ist eine sinnvolle Erweiterung, aber **keine Voraussetzung** für
den korrekten n=2-Vergleich.

Der Lauf umfasst **n = 2 Effekte aus zwei Studien** (S001, S004). Aussagen
über Studienpopulationen oder Tabellenvielfalt sind damit nicht möglich.

## 5. Bedingungen: was gleich ist und was nicht

Gleich sind: Modell, Temperatur, `max_tokens`, Seitenrenderung (150 dpi),
Resolver, Auswahl, Validator, Konstruktion und Goldzeile.

Nicht gleich sind die Prompts — das ist die Intervention:

- **A1** identifiziert die Tabelle und die Struktur aus der Tabelle.
- **B1** listet alle Kandidatenzellen zum vorab formulierten Vertrag.
- **A2** liest Werte zur eigenen Struktur aus A1.
- **B2** liest Werte zur Vertragsstruktur.

B hat damit **zwei Kandidatenquellen** (B1 und B2), A nur eine
Wertequelle (A2). Ein positiver B-Effekt kann deshalb auch aus der
zusätzlichen Kandidatenliste stammen, nicht nur aus der Vertragsinformation.
Das ist im Ergebnisbericht auszuweisen; es ist kein Messfehler, aber ein
Confounder.

Die Goldreferenz ist für A und B dieselbe Zeile aus `effects_raw.csv`. Gold
wird nur zur Bewertung gelesen, nie in einen Prompt geschrieben. Der Runner
prüft jeden instanziierten Prompt vor dem Aufruf gegen die Goldtokens und
bricht bei einem Treffer ab.

## 6. Ablage, Blindheit und Einfrieren

Pro Aufruf werden getrennt geschrieben:

- `rohdaten/<effekt>_<A1|A2|B1|B2>.prompt.txt` — der instanziierte Prompt,
- `rohdaten/<effekt>_<...>.antwort.txt` — die Rohantwort des Modells,
- `rohdaten/<effekt>_<...>.kandidaten.json` — der reine Parse der Antwort,
- `rohdaten/<effekt>_<...>.meta.json` — Prompt-Hash, Antwort-Hash, `usage`,
- `ergebnis.json` — Auswahl, Validatorurteil, Klassen und Effekt.

Die Kandidatendatei wird vor jeder Goldberührung geschrieben. Keine
Bewertungsfunktion schreibt in Rohantwort oder Kandidaten. Der kombinierte
B-Pool ist ein reiner Parse von B1+B2 und wird mit eigenem Hash abgelegt.

`--go` prüft zuerst `eingefroren.json`; bei einer Hashabweichung bricht der
Lauf **vor** dem Netz ab. Zusätzlich gilt weiterhin
`PHASE23_FREIGABE=1`. Ein HTTP-Fehler wird einmal wiederholt; global sind
höchstens zehn Versuche erlaubt.

## 7. Aktuelle Hashes (ersetzen die veralteten Zeilen in §9)

| Datei | SHA-256 | Status |
|---|---|---|
| `scripts/phase22_kern.py` | `38bbf79ffa6e5c829bd21fe005f16a9b9b7901f526af85363defa0b6f058f31e` | ersetzt `1f76c2f9…` (Abweichung 03) |
| `scripts/phase22_tests.py` | `7a67aa77121eb9070829ba260e58051d07e468b192a995acf7b800ff1f571c25` | ersetzt `eb5cc2d7…` (T15, Abweichung 03) |
| `scripts/phase22_lauf.py` | `181250f17561000fe5caeb4a026443f7a449d16446108182752ed87178cf046f` | unverändert |
| `scripts/phase19_vision.py` | `434251e0967571ff6db5c80201f8755d9731931de706bc763d38c9993a77fe65` | unverändert |
| `data/meta_nachbau/phase21_gold_v4/referenz_v4.json` | `05d160064e403640f815cc44cf098df1e53720c5b1f9d04dd99defb7464131c4` | unverändert |
| `data/meta_nachbau/phase20_definition/definitionen.json` | `7c07c2f100095dc5f8976b23ce351fc2b1b736918f6ad171809615a170dda1fa` | unverändert |
| `data/meta_nachbau/arxiv_2512.01431/daten/effects_raw.csv` | `8f28e8e0bfdea628580dc0cb998867be86110ae3a892cd202c60e3bcac09cfcd` | unverändert |
| `scripts/phase23_prompts.py` | `d96397f51bdc21d22a29448693a007c7f9d24c08471c307471723281765c21cc` | neu, ein Prompt für Plan und Runner |
| `scripts/phase23_auswertung.py` | `d8d2af07ee279a921ebfef45821193c4f63467d0addeed5ba14e0d8085cd85b4` | ein Bewertungspfad, exakte Tabelle und Zeitpunkt |
| `scripts/phase23_lauf.py` | `6a89f178821cc3b050281bfd726a88e0d672c0fe4d330fdcf800c8f5ee3424cf` | Ablage, Retry, Pflichtliste, robuster Preflight |
| `scripts/phase23_blind.py` | `64e62baddc7dccaab1d54846646e3ea5693504d1e86b4e202daa193f30e25dd7` | Blindcheck, eingefroren |
| `data/meta_nachbau/phase14_referenzvalidierung/referenz_schema_v1.json` | `7f981c3474f67848beb532f663e85b8037b6fd502d5bd2cd224d2d2448d6a67b` | Vertragsmethode |
| `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.pdf` | `cafb8b865dcdf5c2891752881de60949f0b7e724fc89d46e91c236efa8ae400c` | Eingabeseite |
| `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf` | `f2c4a88ef22a4c54b121a7f6df65f15b16f80f2da0f7d873914bd7a6a7c014f3` | Eingabeseite |
| `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.txt` | `2fca086ea37e110d89591337c7bcc24e0f5e88d54c9916848a25bb1a29826ef2` | Caption-Beleg |
| `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.txt` | `052935588fb529f771928103b8a2d0aba32ebc467bdd3f578c0bd9ad360b286b` | Caption-Beleg |
| `scripts/phase23_plan.py` | `4254ad4ec2be59ee73cab9ea45ba297b0e2986fd8c8d3c0d3f1fef9302b61346` | nutzt dieselbe Promptfunktion |
| `data/meta_nachbau/phase23_vergleich/praeregistrierung.md` | `ae6113b9b1a10e11e589e96755d767c5a41908881b1179fce4f18afa5ac22dd1` | unverändert |

`eingefroren.json` enthält dieselbe Liste maschinenlesbar; sie umfasst Code,
Schema, PDFs und Textlayer. Der Runner prüft sie vor dem ersten Aufruf und
lehnt eine leere oder abweichende Liste ab.

## 8. Keine Regeländerung nach dem Lauf

Sobald `ergebnis.json` existiert, werden Klassen, Schwellen, Prompt,
Stichprobe und Entscheidungsregel **nicht mehr geändert**. Ein Fehlschlag
wird berichtet, nicht durch eine nachträgliche Regel korrigiert. Jede
Änderung nach dem Lauf ist eine neue Phase mit neuer Präregistrierung.

Was den Vergleich falsifiziert:

- B hat eine falsche Freigabe (Klasse 3 > 0) → B ist nicht besser.
- B hat nicht mehr korrekte Freigaben als A → kein Wirksamkeitsnachweis.
- Beide haben null korrekte Freigaben → uninformativ.
- B ist nur wegen der zusätzlichen Kandidatenliste besser, nicht wegen der
  Vertragsinformation → der Bericht muss das als Confounder ausweisen.
