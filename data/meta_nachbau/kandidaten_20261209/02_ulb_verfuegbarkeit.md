# Verfuegbarkeit ueber die ULB TU Darmstadt (09.12.2026)

Regel dieser Runde: **zugaenglich = Open Access ODER online ueber die ULB TU
Darmstadt** (ACM, IEEE, Springer, Wiley, Elsevier, Nature, SAGE). Dazu muss
die Ziel-Metaanalyse **gedruckte Einzelstudien-Werte** tragen, nicht nur einen
Forest Plot ohne Zahlen.

Kein Modellaufruf. Alle Angaben sind aus den Rohantworten unter `rohdaten/`
nachpruefbar (`scripts/pruefe_ulb_bestand.py`).

## 1. Wie geprueft wurde - und was die Pruefung nicht kann

| Dienst | Antwort | Nutzung |
|---|---|---|
| TUfind `api/v1/search` | liefert HTML statt JSON (VuFind 3.1, kein Schluessel) | nicht nutzbar |
| TUfind `Search/Results?view=rss` | **funktioniert**, liefert Titel und Datensaetze | Titeltreffer |
| Crossref | DOI, Verlag, Zeitschrift | Zuordnung |
| OpenAlex | `open_access.is_oa` und `oa_location.pdf_url` | offene Fassung |
| `dl.acm.org/doi/pdf/...` | **HTTP 403** (Cloudflare) | automatischer Abruf gesperrt |

Damit ist die Pruefung eine **Vorpruefung**: sie sagt, ob ein Datensatz
existiert, ob OpenAlex eine offene Fassung kennt und ob die ULB-Seite ein
Online-Merkmal traegt. Den Lizenznachweis liefert erst der Download im
TU-Netz.

Die TUfind-Trefferquote fuer Zeitschriftenartikel ist schwach: TUfind
indexiert ueberwiegend Baende und Zeitschriften, nicht jeden Aufsatz. Deshalb
steht bei den meisten Zeilen der TUfind-Link zum Nachklicken statt eines
Treffers.

## 2. Fall A: `arxiv:2512.01431` - die eine fehlende Studie

| Kennung | Titel | DOI | Verlag | Klasse | Titel-Aehnlichkeit |
|---|---|---|---|---|---|
| S006 | Working With AI to Persuade: Examining a Large Language Model's Ability to Generate Pro-Vaccination Messages | [10.1145/3579592](https://doi.org/10.1145/3579592) | ACM (PACM HCI) | **oa** | 1.00 |

OpenAlex meldet `is_oa = true` mit `pdf_url = https://dl.acm.org/doi/pdf/10.1145/3579592`.
Der automatische Abruf scheitert an Cloudflare (403). Ein Download im TU-Netz
per Shibboleth sollte gehen, weil der Verlag den Artikel als offen fuehrt.

**Folge:** Mit diesem einen PDF steht `2512.01431` bei **7/7 (100 %)** statt
6/7. Zielpfad:
`data/fulltext_inbox/S006_10_1145_3579592.pdf`.

**Inhaltlich:** Der Autorendatensatz druckt fuer S006/R002 Armwerte
(222 Teilnehmende, M 3.61, SD 0.93 gegen 221, M 3.42, SD 1.01). Ob der
Primaertext diese Zahlen genau so druckt, entscheidet der Blick ins PDF -
das ist die erste Pruefung nach dem Download.

## 3. Fall B: `arxiv:2605.04779` (Produktivitaet) - acht fehlende Studien

| Kennung | Titel (gekuerzt) | DOI | Verlag | Klasse |
|---|---|---|---|---|
| P004 Weber | Significant productivity gains through programming with LLMs | 10.1145/3661145 | ACM | **oa** |
| P012 Shihab | Effects of GitHub Copilot on students' programming effectiveness | 10.1145/3702652.3744219 | ACM | **oa** |
| P014 Piscitelli | Influence of LLMs on programming assignments | 10.1145/3702163.3702168 | ACM | **oa** |
| P-Cui | Effects of generative AI on high skilled work | 10.2139/ssrn.4945566 | SSRN | **oa** |
| L001 Kosar | CS education in the ChatGPT era | 10.1109/cste62025.2024.00036 | IEEE | doi-unsicher (0.48) |
| L002 Choi & Kim | LLM-based programming learning | 10.1007/s10639-024-13107-x | Springer | doi-unsicher (0.68) |
| L003 Sun | ChatGPT-facilitated programming mode | 10.1186/s41239-024-00446-5 | Springer | doi-unsicher (0.59) |
| L004 Abdulla | Using ChatGPT in teaching programming | 10.2139/ssrn.5169678 | SSRN | doi-unsicher (0.33) |

Mit OA + ULB sind damit **10 von 14** Studien erreichbar (6 arXiv + 4 oben);
die vier mit `doi-unsicher` brauchen eine Titelsuche von Hand.

**Der Kandidat bleibt trotzdem ausgeschlossen.** Die Einzelwerte stehen nur im
Forest Plot; der Textlayer traegt Studien-IDs, Gewichte und den Poolwert, die
Effektschaetzer selbst sind Grafikmarken. Damit fehlt der studienweise
Vergleichsmassstab - unabhaengig davon, wie viele PDFs wir beschaffen.

## 4. Fall C: `PMC13747444` (Dokha) - der Kandidat mit 68 %

Die 68 % sind eine Referenzquote, keine Studienquote. Unter OA + ULB waeren die
Verlagsartikel (Springer, Elsevier, Wiley) im TU-Netz erreichbar; die Quote
stiege also deutlich. **Inhaltlich passt der Fall aber nicht:** die
Einzelwerte sind Praevalenzanteile je Studie, kein Effekt mit zwei Armen. Das
ist ein anderer Schaetzer als `pooling.py` bildet. Nicht weiter verfolgt.

## 5. Neuauswertung der Kandidatenliste

| Kandidat | Studien | mit OA + ULB | gedruckte Einzelwerte | Urteil |
|---|---:|---|---|---|
| `2512.01431` | 7 | **7/7** nach 1 Download | ja (Tabelle je Effekt) | **geeignet** |
| `2605.04779` Produktivitaet | 14 | 10/14 (+4 manuell) | **nein** (nur Forest Plot) | ausgeschlossen |
| `2605.04779` Lernen | 10 | 1/10 bekannt, Rest ungeprueft | nein | ausgeschlossen |
| `PMC13747444` | 12 | wahrscheinlich hoch | Praevalenz, kein Arm-Effekt | ausgeschlossen |
| `PMC13812393`, `PMC13753880`, `PMC13793648`, `PMC13811278`, `PMC13747248` | 7-11 | 31-50 % Referenzquote | nicht geprueft | zurueckgestellt |

## 6. Empfehlung

**`2512.01431` mit S006 nachziehen.** Ein einziges PDF hebt die Abdeckung auf
7/7, und der Kandidat ist der einzige, der schon jetzt eine studienweise
Tabelle druckt. Danach laeuft die Pipeline auf einer **vollstaendigen**
Primaermenge - das ist die Bedingung, die bei allen anderen Kandidaten fehlt.

Was danach offen bleibt, ist bekannt und dokumentiert: S002 braucht die
Tabellen-Arme (Teil C, erledigt), S003 nur die Sensitivitaet (N/k), und S006
liefert hoffentlich einen vierten konvertierbaren Effekt.

Die Download-Liste steht in `ulb_download_liste.md`.
