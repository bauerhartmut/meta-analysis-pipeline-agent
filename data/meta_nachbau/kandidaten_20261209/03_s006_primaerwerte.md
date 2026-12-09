# S006 im Volltext: was der Aufsatz wirklich druckt (09.12.2026)

Der Nutzer hat das PDF beschafft: `https://dl.acm.org/doi/pdf/10.1145/3579592`
(Karinshak, Liu, Park, Hancock 2023, Proc. ACM Hum.-Comput. Interact. 7,
CSCW1, Art. 116). Der Text liegt jetzt in der Lauf-DB, Ablage
`data/fulltext_inbox/S006_10_1145_3579592.txt` (gitignored) und
`repro_e2e_20261208/fulltext/<sha>.txt`.

**Abdeckung: 7/7 Quellen mit Volltext** (vorher 6/7).

## 1. Ist es der richtige Aufsatz?

Ja. Titel, Autoren, DOI `10.1145/3579592` und die Fundstelle stehen im Text.
111 093 Zeichen, eine einzige Zeile (der Text kommt ohne Zeilenumbrueche, daher
erkennt `split_sections` nur einen Abschnitt).

## 2. Die gesuchte Gegenueberstellung

Tabelle 7 (Study 3, Bewertung ohne Quellen-Etikett, "None"):

| Groesse | GPT-3 M (SD) | CDC M (SD) |
|---|---|---|
| Message Effectiveness | **3.61 (0.93)** | **3.42 (1.01)** |
| Argument Strength | 3.93 (0.95) | 3.60 (1.05) |
| Attitude | 2.80 (2.10) | 2.29 (2.40) |

Das sind genau die Werte aus dem Autorendatensatz (`S006/R002`: 3.61 / 0.93
gegen 3.42 / 1.01). **M und SD sind also gedruckt.**

## 3. Was fehlt: die Zell-N

Gedruckt sind nur Gesamtgroessen:

- Study 3: 1633 Teilnehmende, minus 120 (Manipulation Check), minus 17
  (unter einer Minute) = **N = 1496**. Acht Zellen (4 Etiketten x 2 Ersteller).
- Study 2: 873 minus 21 = **N = 852**.
- Study 2 prueft mit `F(1, 820) = 4.43` (Effektivitaet), `F(1, 807) = 9.03`
  (Argument Strength), `F(1, 822) = 17.77` (Attitude). Diese df passen weder
  zu 852 noch zu 802.

Die Zell-N steht **nirgends** im Aufsatz. Der Autorendatensatz nennt fuer
`S006/R002` 222 gegen 221; aus 1496 und acht Zellen folgt 187 gegen 187. Beide
Zahlen sind nicht belegbar aus dem gedruckten Text.

## 4. Folge fuer die Umrechnung

- `S006/R002` (Message Effectiveness, ohne Etikett) ist mit gedrucktem M und
  SD umrechenbar, aber nur mit **abgeleiteter** Zell-N (`derived_equal_split`,
  1496/8 = 187 je Arm). Das ist derselbe Weg wie bei S003 und muss im Bericht
  als abgeleitet stehen.
- `S006/R001` bleibt **nicht** umrechenbar: gedruckt ist nur `F(1, 820) = 4.43`,
  keine Mittelwerte, keine Zell-N.

## 5. Offene Punkte

- Der Text hat keine Zeilenumbrueche. Fuer die Zitatpruefung ist es besser, die
  Abschnitte neu zu setzen (Umbruch vor `6.1.2`, `Table 7`, `Proc. ACM ...`).
- Die Lauf-DB hat fuer S006 noch keine `study_effects`-Zeilen. Sie entstehen
  erst im Extraktionsschritt (Modellaufruf) oder durch einen belegten Nachtrag.
