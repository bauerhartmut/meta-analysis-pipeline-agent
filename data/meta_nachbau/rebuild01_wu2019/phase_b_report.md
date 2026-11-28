# META-REBUILD-01 — Phase B: OA-Zugangs- und Machbarkeitsaudit

**Fall:** Wu et al. 2019 (DOI `10.1111/jdi.12876`, PMC `PMC6400156`), zehn
eingeschlossene RCTs aus Schritt A.
**Stand:** 2026-11-27. **Freigabe:** ausschließlich Phase B (Zugangsprüfung).
**Werkzeug:** `scripts/audit_meta_nachbau_phase_b.py` — 53 HTTP-Anfragen,
Exit 0. Kein Modellaufruf, keine Extraktion, keine Statistik.

## 1 Auftrag und Grenzen

Geprüft wurde die tatsächliche Volltextverfügbarkeit aller zehn Primärstudien,
getrennt nach: PMCID vorhanden, OA-Volltext abrufbar, lokal gespeichert,
Tabellen und Supplementary Materials verfügbar.

Nicht gemacht: Paywalls umgehen, Ergebniswerte extrahieren, rechnen,
Goldwerte oder Benchmark ändern, Studien ergänzen oder entfernen. `studien.json`,
`studien_v2.json`, `phase0_report.md`, `schritt_a_report.md` und alle
Phase-0-/Schritt-A-Tabellen sind unverändert.

## 2 Wie geprüft wurde

Drei unabhängige legale Indizes, dann echte Abrufe:

| Quelle | Rolle |
|---|---|
| Europe PMC (`resultType=core`) | OA-Status, PMCID, Lizenz, `hasSuppl`, gemeldete Volltextwege inkl. Unpaywall-Codes |
| Europe PMC `fullTextXML` / `supplementaryFiles` | tatsächlicher Volltext- und Supplementabruf |
| OpenAlex | OA-Status und alle OA-Locations (Verlag, Repositorium) mit Lizenz und PDF-URL |
| Semantic Scholar | dritte Meinung zu OA-Status und PDF-Quelle |

Ein Abruf zählt nur als Zugriff, wenn die Datei lokal liegt, die SHA-256
stimmt und der Inhalt strukturell ein Artikel ist (JATS-Wurzel `article`
bzw. PDF-Signatur `%PDF`). Eine PMCID allein wurde nie als Zugriff gewertet.

**Korrekturhinweis zur Methode.** Der erste Lauf meldete 3/10, weil die
XML-Erkennung eine Deklaration `<?xml …?>` verlangte. Europe PMC liefert
gültiges JATS aber auch ohne Deklaration, beginnend mit `<!DOCTYPE article`.
Das war ein Fehler der Prüfung, nicht des Zugangs; nach der Korrektur sind
es 6/10. Der Fehler ist hier dokumentiert, weil er die Zahl verändert hat —
die 6/10 sind keine nachträgliche Ausweitung der Kriterien, sondern die
korrekte Anwendung desselben Kriteriums.

## 3 Ergebnis in Zahlen

| Kennzahl | Wert |
|---|---:|
| Volltext automatisiert abrufbar und gespeichert | **6/10** |
| Volltext insgesamt zugänglich (davon 2 nur manuell im Browser) | **8/10** |
| Volltext nicht verfügbar | **2/10** (BN 2015, EA 2016) |
| Supplementary automatisiert abgerufen | 4/10 |
| Studien ohne Supplement laut Europe PMC | 2/10 (NI 2016, KS 2016) |
| Supplement verlinkt, nicht abgerufen | 2/10 (JR 2014, EA 2016) |
| Supplement unbekannt | 2/10 (JPW 2014, BN 2015) |

Gespeichert: 6 JATS-Volltexte, 4 Supplement-ZIPs, 1 PDF (KS 2016 als
Zweitkopie) — zusammen ca. 3,4 MB unter `quellen/` und `volltexte/`
(beide gitignoriert).

## 4 Die zehn Studien im Einzelnen

### 4.1 Kennung, Zugang, Lizenz

| Studie | DOI | PMID | PMCID | Zugang | Lizenz | Weg |
|---|---|---|---|---|---|---|
| JPW 2009 | 10.2337/dc09-0517 | 19528367 | PMC2732143 | **ja** | cc by-nc-nd | Europe PMC XML |
| JPW 2014 | 10.1111/dom.12187 | 23911013 | — | manuell | frei lesbar (kein OA-Lizenzhinweis) | Verlags-PDF im Browser |
| JR 2014 | 10.2337/dc13-3055 | 24929430 | — | manuell | CC BY-NC-ND (Hybrid, Semantic Scholar) | Verlags-Volltext im Browser |
| JR 2015 | 10.1111/dom.12503 | 26040302 | PMC5034797 | **ja** | cc by-nc-nd | Europe PMC XML |
| BN 2015 | 10.2337/dc14-1237 | 25468945 | — | **nein** | Paywall („Available to Purchase") | — |
| NI 2016 | 10.1186/s12933-016-0407-4 | 27316668 | PMC4912792 | **ja** | cc by | Europe PMC XML |
| HI 2016 | 10.1111/dom.12745 | 27436788 | PMC5484364 | **ja** | cc by-nc | Europe PMC XML |
| EA 2016 | 10.1111/dom.12853 | 27987240 | — | **nein** | nur Abstract | — |
| KS 2016 | 10.14740/jocmr2741w | 27738482 | PMC5047019 | **ja** | cc by-nc | Europe PMC XML |
| YT 2017 | 10.1111/dom.12957 | 28371205 | PMC5637911 | **ja** | cc by-nc-nd | Europe PMC XML |

NCT-IDs bleiben leer: Der Artikel nennt keine, und es wurde nichts ergänzt,
was nicht im Artikel steht.

### 4.2 Vollständigkeit, Tabellen, Ablage

| Studie | Fließtext | Tabellen / Abb. | Supplement | Datei | SHA-256 (gekürzt) |
|---|---|---|---|---|---|
| JPW 2009 | 21.098 Zeichen, Methoden/Ergebnisse/Fazit | 3 / 2 | 6 Dateien (inkl. Online Appendix .doc) | `quellen/PMC2732143.xml` | `16ed34230acc10aa…` |
| JPW 2014 | — | — | unbekannt | — | — |
| JR 2014 | — (Browser: Volltext sichtbar) | im Browser | verlinkt, nicht geladen | — | — |
| JR 2015 | 34.490 Zeichen, Methoden/Ergebnisse/Diskussion | 2 / 2 | 5 Dateien (inkl. .docx) | `quellen/PMC5034797.xml` | `c7eae4f028d4fbd7…` |
| BN 2015 | — | — | unbekannt | — | — |
| NI 2016 | 46.121 Zeichen, Methoden/Ergebnisse/Diskussion | 6 / 3 | keines gemeldet | `quellen/PMC4912792.xml` | `094b37a407518de8…` |
| HI 2016 | 39.861 Zeichen, Methoden/Ergebnisse/Diskussion | 3 / 3 | 7 Dateien (inkl. .docx) | `quellen/PMC5484364.xml` | `1caea0e60c5bcf03…` |
| EA 2016 | — | — | 3 Dateien verlinkt, Abruf 403 | — | — |
| KS 2016 | 25.783 Zeichen, Methoden/Ergebnisse/Diskussion | 4 / 6 | keines gemeldet | `quellen/PMC5047019.xml`, `volltexte/ks_2016.pdf` | `4b2e0e23f47a09f0…` |
| YT 2017 | 32.652 Zeichen, Methoden/Ergebnisse/Diskussion | 3 / 2 | 5 Dateien (inkl. .doc) | `quellen/PMC5637911.xml` | `e1540c3ee5e91e52…` |

Vollständige Prüfsummen und alle Rohbefunde: `phase_b_zugang.csv` bzw.
`phase_b_zugang.json`.

### 4.3 Bekannte Einschränkungen je Studie

- **JPW 2009** — älterer JATS-Satz ohne Abschnitt „Discussion"; der Artikel
  schließt mit „CONCLUSIONS". Inhaltlich vollständig, formal anders aufgebaut.
  Das Supplement enthält zusätzlich Bilddateien des Artikels, nicht nur
  Zusatzmaterial.
- **JPW 2014** — kein PMCID, in Europe PMC und OpenAlex als „closed" geführt,
  laut Unpaywall aber Freikopie beim Verlag. Skriptabruf: HTTP 403
  (Cloudflare), im Browser lädt das PDF.
- **JR 2014** — kein PMCID, Europe PMC „closed", OpenAlex „hybrid" ohne URL,
  Semantic Scholar „HYBRID" mit DOI als PDF-Ziel. Im Browser ist der Volltext
  samt Methoden und Ergebnissen sichtbar; Skriptabruf: HTTP 403.
- **JR 2015** — unauffällig.
- **BN 2015** — kein PMCID; Weiterleitung auf `article-abstract` mit dem
  Hinweis „Available to Purchase". Der von Unpaywall gemeldete Freikopien-Link
  liefert 403. Ohne Kauf/Abo/Bibliothek nicht verfügbar.
- **NI 2016** — **Interventionsspalte in Tabelle 1 des Originals nennt
  „Canagliflozin", die Publikation ist Ipragliflozin.** Der Widerspruch aus
  Schritt A ist damit am Volltext prüfbar (nicht in diesem Schritt geprüft).
- **HI 2016** — gleicher Trial-Name „IOLITE" wie NI 2016; beide Volltexte
  liegen jetzt lokal.
- **EA 2016** — kein PMCID, nur Abstract erreichbar. Supporting Information
  ist verlinkt (3 Dateien), per Skript aber 403. Die Diskrepanz „16 Wochen"
  (Tab. 1) gegen „over 1 year" (Titel) bleibt ohne Volltext ungeprüft.
- **KS 2016** — XML und zusätzlich ein 10-seitiges OA-PDF vom Verlag
  (Diamond OA). Zwei Interventionszeilen gegen eine Kontrollzeile.
- **YT 2017** — unauffällig.

## 5 Was die vier Fehlschläge wirklich sind

Wichtig für die Entscheidung: „403" ist nicht gleich „Paywall".

| Studie | Automatisiert | Browser-Gegenprüfung | Bewertung |
|---|---|---|---|
| JPW 2014 | HTTP 403 | PDF lädt als `application/pdf`, kein Paywall-Hinweis | **frei lesbar**, nur Bot-Schutz |
| JR 2014 | HTTP 403 | Volltextseite mit Methoden/Ergebnissen, kein Kaufhinweis | **frei lesbar**, nur Bot-Schutz |
| BN 2015 | HTTP 403 | `article-abstract`, „Available to Purchase" | **Paywall** |
| EA 2016 | kein Weg | nur strukturiertes Abstract (5.648 Zeichen) | **Paywall**, Supplement verlinkt |

Belegt in `phase_b_browser_pruefung.json`. Es wurde nichts heruntergeladen,
was eine Anmeldung erfordern würde, und kein Zugangsschutz umgangen. Ein
Kontrollabruf mit Browser-Kennung blieb bei 403 — die Sperre ist
Bot-Erkennung, kein Bibliotheks- oder Kontoproblem.

## 6 Mögliche Extraktionshindernisse

1. **Zwei fehlende Studien (BN 2015, EA 2016).** Beide tragen zu allen
   kontinuierlichen Endpunkten bei (HbA1c, Nüchternblutzucker, Blutdruck,
   Gewicht) und zu den binären Endpunkten. Ohne sie lässt sich kein gepoolter
   Effekt, kein Konfidenzintervall und kein I² exakt nachrechnen.
2. **Geteilte Kontrollarme.** Bei 6 von 10 Studien stehen mehrere Dosisarme
   gegen eine Kontrollzeile, bei KS 2016 sogar zwei Interventionszeilen
   studienintern. Die Behandlung dieser Arme steht nicht im Text.
3. **NI 2016 vs. HI 2016 (IOLITE).** Doppelzählungsverdacht aus Schritt A.
   Positiv: beide Volltexte liegen jetzt lokal, die Frage ist ohne weitere
   Netzabrufe entscheidbar.
4. **k je Endpunkt.** Der Artikel nennt nur das Gesamt-k = 10. Die Zahl der
   Studien je Endpunkt steht ausschließlich in den Forest-Plots (Abb. 1–8),
   die im XML nicht als Zahlen vorliegen.
5. **Supplemente in Altformaten.** Zwei der vier Supplemente liegen als
   `.doc` vor (JPW 2009, YT 2017); Konvertierung vor der Auswertung nötig.
6. **EA 2016 Zeitangabe.** 16 Wochen in Tabelle 1 gegen „over 1 year" im
   Titel — ohne Volltext nicht auflösbar.

## 7 Bewertung nach den vereinbarten Regeln

Die Projektregel aus der Freigabe:

| Ergebnis | Entscheidung |
|---|---|
| 10/10 | behalten |
| 9/10 | fehlende Studie auf Extrahierbarkeit prüfen |
| 8/10 | nur behalten, wenn die fehlende Studie nicht kritisch ist |
| unter 8/10 | Alternativen suchen |

Angewendet:

- **Automatisiert: 6/10** → unter 8/10.
- **Mit manuellem Browser-Download: 8/10.** Die zwei fehlenden Studien
  (BN 2015, EA 2016) sind aber **nicht unkritisch**: beide sind gewöhnliche
  Wirksamkeitsstudien mit Beiträgen zu jedem gepoolten Endpunkt. Ohne sie
  weicht jede gepoolte Schätzung ab, und die Abweichung wäre nicht
  diagnostizierbar, sondern nur konstatierbar.

**Empfehlung: Kandidat wechseln.** Nicht weil die Studien schlecht wären,
sondern weil zwei von zehn Primärvolltexten nicht legal beschaffbar sind und
damit das Ziel „vollständig nachvollziehbare Reproduktion vom
Literaturverzeichnis bis zum gepoolten Effekt" nicht erreichbar ist.

**Alternative, falls ihr bewusst abweicht:** Kandidat behalten und das Ziel
auf eine **8/10-Teilreproduktion mit dokumentierter Lücke** abschwächen.
Dann müssen JPW 2014 und JR 2014 manuell im Browser geladen werden (beide
frei lesbar), BN 2015 und EA 2016 über Bibliothek/Fernleihe beschafft werden.
Das Ergebnis wäre eine Reproduktion mit zwei offenen Studien — wissenschaftlich
vertretbar, aber kein Beleg für exakte Reproduzierbarkeit.

Was **nicht** in Frage kommt: die zwei fehlenden Studien stillschweigend
weglassen und die gepoolten Werte als „reproduziert" melden.

## 8 Was in diesem Schritt nicht passiert ist

- Keine Extraktion von Ergebniswerten, keine Tabellenwerte gelesen.
- Keine statistische Berechnung.
- Keine Modellaufrufe.
- Keine Änderung an `public_benchmark/`, Yun-Benchmark, Goldwerten oder den
  Piloten `pilot_cbti` / `pilot_dcbti`.
- Keine Änderung an Phase-0- oder Schritt-A-Artefakten; alle neuen Dateien
  liegen daneben (`phase_b_*`).
- Keine Paywall umgangen, kein Konto benutzt, keine Anmeldung.

## 9 Stopppunkt

Hier endet Phase B wie vereinbart. Keine Methodikrekonstruktion, keine
Goldstandard-Extraktion, keine Freigabe der nächsten Stufe.

**Nächster Schritt (zur Entscheidung):** entweder neuer Kandidat mit
≥ 9/10 OA-Volltexten (dann Phase B erneut, ~1 Stunde), oder ausdrückliche
Freigabe der 8/10-Teilreproduktion mit manueller Beschaffung von JPW 2014 und
JR 2014. Unabhängig davon ist die IOLITE-Frage (NI/HI) jetzt offline
entscheidbar, weil beide Volltexte lokal liegen.

## Nachtrag 2026-11-28: zwei manuell beschaffte Volltexte liegen vor

Die Zahlen in Abschnitt 3 und 4 beschreiben den Stand vom 2026-11-27 und
bleiben als Protokoll unverändert. Nach manueller Beschaffung durch den
Nutzer sind zwei der vier offenen Studien lokal vorhanden und geprüft:

| Studie | Datei | Seiten | DOI im PDF-Text | SHA-256 |
|---|---|---:|---|---|
| JPW 2014 | `volltexte/jpw_2014.pdf` | 13 | `10.1111/dom.12187` (18×) | `4b9404940f3ee02be2eabef43b845d949542fc01ba79ed966ed1c082e99f9629` |
| JR 2014 | `volltexte/jr_2014.pdf` | 9 | `10.2337/dc13-3055` (2×) | `e286eadd97fc5a8ae05074411eef884ed72583a7c0ef8b4ccd3657bd7636a0ed` |

Begleitende Belege: JPW 2014 nennt im Kopf „Diabetes, Obesity and Metabolism
16: 124–136, 2014", NCT00673231 zweimal, Erstautor Wilding; JR 2014 nennt im
Kopf „Diabetes Care 2014;37:1815–1823", Erstautor Rosenstock. Beide PDFs
haben eine Textebene (64.756 bzw. 44.178 Zeichen) und je 3 Tabellen.

Damit sind **8 von 10** Volltexten lokal; offen sind BN 2015 und EA 2016
(beide Paywall, nur Bibliothek/Fernleihe). `phase_b_zugang.json` /
`phase_b_zugang.csv` sind fortgeschrieben (`volltext_verfuegbar: 8`). Die
Entscheidung aus Abschnitt 7 ist noch offen, betrifft aber jetzt nur noch
zwei statt vier Studien.
