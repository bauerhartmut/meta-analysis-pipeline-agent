# Beschaffungsliste — die vier fehlenden Primärvolltexte

**Fall:** Wu et al. 2019 (DOI `10.1111/jdi.12876`), zehn eingeschlossene RCTs.
**Stand:** 2026-11-28, nach der zweiten Beschaffungsrunde. Grundlage:
`phase_b_zugang.json` / `phase_b_zugang.csv` (8/10 Volltexte lokal;
offen: BN 2015, EA 2016).
**Zweck:** Die zwei verbleibenden Volltexte manuell beschaffen, damit aus
8/10 eine vollständige Abdeckung wird.

## 1 Wohin die Dateien gehören

**Ablageort (absolut):**

```
D:\daswu\AIResearch\data\meta_nachbau\rebuild01_wu2019\volltexte\
```

Namensschema laut `volltexte/README.md`: `<study_code>_<jahr>.pdf`, also
`jpw_2014.pdf`. Die Namen sind **nicht frei wählbar** — `audit_meta_nachbau_phase0.py`
sucht den Volltext über `code.lower() + "_" + jahr` im Dateistamm, und
`audit_meta_nachbau_phase_b.py` schreibt selbst nach genau diesem Muster
(siehe `ks_2016.pdf`). Ein anders benanntes PDF wird nicht gefunden.

**Supplemente** gehören nicht in `volltexte/`, sondern nach:

```
D:\daswu\AIResearch\data\meta_nachbau\rebuild01_wu2019\quellen\
```

als `<study_code>_<jahr>_suppl.pdf` bzw. `.docx` / `.zip` / `.xlsx`.

Beide Ordner sind gitignoriert (`.gitignore` Zeilen 156–157), es wird also
nichts davon committet. Zulässig sind PDF, JATS/XML und UTF-8-Text; ein PDF
**mit Textebene** ist nötig, ein reiner Scan ohne Textebene ist für die
Extraktion wertlos (die Kette nimmt nur Dokumente mit extrahierbarem Text).

## 2 Die vier Studien

| Prio | Studie | Dateiname | DOI | PMID | Zeitschrift, Jahr, Seiten | Zugang |
|---|---|---|---|---|---|---|
| 1 | JPW 2014 (Wilding) | `jpw_2014.pdf` | `10.1111/dom.12187` | 23911013 | Diabetes Obes Metab 2014; 16: 124–136 | frei lesbar, nur Bot-Schutz — **beschafft** |
| 1 | JR 2014 (Rosenstock) | `jr_2014.pdf` | `10.2337/dc13-3055` | 24929430 | Diabetes Care 2014; 37: 1815–1823 | CC BY-NC-ND, frei lesbar im Browser — **beschafft** |
| 2 | BN 2015 (Neal) | `bn_2015.pdf` | `10.2337/dc14-1237` | 25468945 | Diabetes Care 2015; 38: 403–411 | Paywall („Available to Purchase") |
| 2 | EA 2016 (Araki, DAISY) | `ea_2016.pdf` | `10.1111/dom.12853` | 27987240 | Diabetes Obes Metab 2017; 19: 562–570 (online first 2016) | Paywall, nur Abstract |

Priorität 1 = im Browser frei lesbar, Skript kam nur an Cloudflare/403
vorbei. Priorität 2 = ohne Bibliothek/Fernleihe nicht legal beschaffbar.

## 3 Je Studie: Link und was zu holen ist

### JPW 2014 — Wilding JP et al.

*Dapagliflozin in patients with type 2 diabetes receiving high doses of
insulin: efficacy and safety over 2 years.* Diabetes Obes Metab 2014;
16: 124–136.

- DOI-Seite: `https://doi.org/10.1111/dom.12187`
- PDF direkt: `https://onlinelibrary.wiley.com/doi/pdfdirect/10.1111/dom.12187`
  (Skript: HTTP 403; im Browser lädt es als `application/pdf`)
- Ablage: `volltexte/jpw_2014.pdf`
- Supplement: Europe PMC meldet `hasSuppl=N`, Status also **unbekannt**.
  Falls auf der Verlagseite „Supporting Information" steht: zusätzlich
  `quellen/jpw_2014_suppl.*` mitnehmen.
- Beim Ablegen prüfen: 2-Jahres-Verlauf (104 Wochen), Dosiszeile „5/10 mg" —
  im Volltext muss erkennbar sein, welche Dosisarme getrennt berichtet sind.

### JR 2014 — Rosenstock J et al.

*Improved glucose control with weight loss, lower insulin doses, and no
increased hypoglycemia with empagliflozin added to titrated multiple daily
injections of insulin in obese inadequately controlled Type 2 diabetes.*
Diabetes Care 2014; 37: 1815–1823.

- DOI-Seite: `https://doi.org/10.2337/dc13-3055`
- Verlagsseite: `https://diabetesjournals.org/care/article/37/7/1815`
- Ablage: `volltexte/jr_2014.pdf`
- Supplement: laut Phase B **verlinkt, nicht geladen** → bitte
  `quellen/jr_2014_suppl.pdf` mitnehmen.
- Beim Ablegen prüfen: vollständiger Text (Methoden **und** Ergebnisse),
  nicht die Abstract-Seite.

### BN 2015 — Neal B et al.

*Efficacy and safety of canagliflozin, an inhibitor of sodium-glucose
cotransporter 2, when used in conjunction with insulin therapy in patients
with Type 2 diabetes.* Diabetes Care 2015; 38: 403–411.

- DOI-Seite: `https://doi.org/10.2337/dc14-1237`
- Status: Paywall. Der von Unpaywall gemeldete Freikopien-Link
  (`care.diabetesjournals.org/.../403.full.pdf`) liefert 403, die
  Abstract-Seite sagt „Available to Purchase".
- Weg: Bibliothekszugang oder Fernleihe (subito). Kein Sci-Hub, keine
  Umgehung — das ist Projektregel.
- Ablage: `volltexte/bn_2015.pdf`
- Supplement: Status unbekannt; falls vorhanden `quellen/bn_2015_suppl.*`.

### EA 2016 — Araki E et al. (DAISY)

*Efficacy and safety of dapagliflozin over 1 year as add-on to insulin
therapy in Japanese patients with type 2 diabetes: the DAISY Trial.*
Diabetes Obes Metab 2017; 19: 562–570.

- DOI-Seite: `https://doi.org/10.1111/dom.12853`
- Status: Paywall, nur strukturiertes Abstract erreichbar. Drei
  Supporting-Information-Dateien sind verlinkt, Abruf per Skript 403.
- Weg: Bibliothek/Fernleihe; Supplemente möglichst mitbestellen.
- Ablage: `volltexte/ea_2016.pdf`, Supplemente `quellen/ea_2016_suppl.*`
- Beim Ablegen prüfen: **16 Wochen** (Tabelle 1 der Metaanalyse) gegen
  „over 1 year" im Titel — diese Diskrepanz ist nur am Volltext auflösbar.

## 4 Erste Beschaffung am 2026-11-28: vier Fehlgriffe

Alle vier geladenen PDFs wurden inhaltlich geprüft (DOI, Titelbegriffe,
Erstautor, Jahr, Seiten aus dem PDF-Text — nicht der Dateiname). Keine der
vier Dateien ist eine der gesuchten Studien. Sie liegen jetzt in
`volltexte/_nicht_zugeordnet/`, das Protokoll in `beschaffung_verworfen.json`.

| Datei | Was es tatsächlich ist | DOI | Warum es nicht passt |
|---|---|---|---|
| `dc141142.pdf` | Saxagliptin plus Dapagliflozin als Dual-Add-on, Diabetes Care 2015; 38: 376–383 | `10.2337/dc14-1142` | gleiches Heft und gleiches Jahr wie BN 2015, aber falscher Artikel — BN 2015 steht auf S. 403–411 |
| `kosiborod-et-al-2017-…-sodium-glucose-cotransporter-2.pdf` | Kosiborod et al., CVD-REAL, Circulation 2017; 136: 249–259 | `10.1161/CIRCULATIONAHA.117.029190` | Beobachtungsstudie, keine der zehn RCTs |
| `11892_2017_Article_916.pdf` | Jerram, Dang, Leslie: Epigenetik bei Typ-1-Diabetes, Curr Diab Rep 2017; 17: 89 | `10.1007/s11892-017-0916-x` | anderes Thema |
| `2024-fishing-…-salmon-fishery.pdf` | del Valle et al., kommerzielle Lachsfischerei in British Columbia | — | anderes Fach; enthält den Co-Autor „Benjamin Neal" — genau die Falle einer Suche nach dem Nachnamen „Neal" |

Lehre daraus: nicht nach Autor oder Dateiname suchen, sondern über DOI oder
Heft und erste Seite. Und nach jedem Download prüfen lassen:

```
python scripts/pruefe_beschaffte_volltexte.py
```

Das Skript liest DOI, Titelbegriffe, Erstautor, Jahr und Seiten aus dem PDF,
nennt die erkannte Studie oder sagt, dass es keine ist, und schreibt das
Protokoll nach `beschaffung_pruefung.json`. Der Dateiname ist dabei egal;
die passende Datei wird anschließend auf `jpw_2014.pdf`, `jr_2014.pdf`,
`bn_2015.pdf` bzw. `ea_2016.pdf` umbenannt, damit die Skripte sie finden.

## 5 Zweite Runde am 2026-11-28: 2 von 4 beschafft

Der Nutzer fand zwei der vier Studien. Beide wurden inhaltlich geprüft und
übernommen (vorher `1815.pdf` bzw. der lange Wiley-Dateiname):

| Studie | Datei | Seiten | Textebene | Identitätsbeleg am PDF-Text |
|---|---|---:|---:|---|
| JPW 2014 | `volltexte/jpw_2014.pdf` | 13 | 64.756 Zeichen | DOI `10.1111/dom.12187` 18×, Kopfzeile „Diabetes, Obesity and Metabolism 16: 124–136, 2014", Erstautor Wilding, NCT00673231 2× |
| JR 2014 | `volltexte/jr_2014.pdf` | 9 | 44.178 Zeichen | DOI `10.2337/dc13-3055` 2×, Kopfzeile „Diabetes Care 2014;37:1815–1823", Erstautor Rosenstock |

Beide enthalten 3 Tabellen (JPW 2014 zusätzlich 3 Abbildungen, JR 2014 2) —
also Volltexte, keine Abstract-Seiten. Pfade und volle Prüfsummen stehen in
`phase_b_zugang.json` (Feld `volltext_pdf`) und `phase_b_zugang.csv`,
eingetragen mit `scripts/trage_phase_b_pdf_ein.py`:

- `jpw_2014.pdf` — `4b9404940f3ee02be2eabef43b845d949542fc01ba79ed966ed1c082e99f9629`
- `jr_2014.pdf` — `e286eadd97fc5a8ae05074411eef884ed72583a7c0ef8b4ccd3657bd7636a0ed`

**Offen bleiben BN 2015 und EA 2016** — beide Paywall, beide nur über
Bibliothek/Fernleihe. Stand damit: 6/10 automatisiert, 8/10 lokal, 2/10 offen.

## 6 Was danach passiert

1. Ich prüfe je Datei PDF-Signatur, Textebene und Erstautor auf Seite 1–3
   (Identitätsprobe aus Phase B), berechne SHA-256 und trage Pfad + Prüfsumme
   in `phase_b_zugang.json` und `phase_b_zugang.csv` nach.
2. Zähler wird aktualisiert: 8/10 lokal → bis zu 10/10 automatisiert.
3. Erst dann beginnt die Auswertung; bis dahin keine Extraktion, keine
   Modellaufrufe, keine Statistik.

Sollte eine der beiden Paywall-Studien nicht beschaffbar sein, bleibt es bei
einer Teilreproduktion mit **dokumentierter** Lücke — nicht bei stillem
Weglassen.

## Anhang — nur falls Kandidat `hollands2016` doch gewählt wird

Diese sieben Studien fehlten in der Vollprüfung von Hollands et al. 2016
(`phase_c_zugang.csv`). Ablage dann unter
`data/meta_nachbau/phase_c_kandidaten/vollpruefung_hollands2016-26979548/volltexte/`,
Dateiname beliebig, ich ordne zu.

| Studie | DOI | PMID | Hindernis in Phase C |
|---|---|---|---|
| Chao S 2008 | `10.1097/wad.0b013e31815a9dcc` | 18317253 | Europe PMC HTTP 500, efetch nur Abstract (PMC2483341) |
| Komiya Y 2006 | `10.1539/joh.48.161` | 16788276 | kein PMCID, kein OA |
| Lerman C 1997 | `10.1037//0278-6133.16.1.87` | 9028818 | kein PMCID, kein OA |
| Marteau T 2004 | `10.1002/ajmg.a.30102` | 15216550 | kein PMCID, kein OA |
| McBride CM 2002 | — (keine DOI) | 12050092 | kein PMCID, kein OA |
| Audrain J 1997 | `10.1016/s0306-4603(97)00060-9` | 9426791 | kein PMCID, ScienceDirect 403 |
| Hietaranta-Luoma HL 2014 | `10.1159/000371743` | 25720616 | „gold", aber keine PDF-URL auffindbar |
