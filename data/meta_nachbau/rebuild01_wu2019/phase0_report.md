# META-REBUILD-01 — Phase 0: Quellen- und Reproduzierbarkeits-Audit

**Fall:** Wu et al. (2019), *Effects of sodium-glucose cotransporter 2
inhibitors in addition to insulin therapy on cardiovascular risk factors in
type 2 diabetes patients*. Journal of Diabetes Investigation.
DOI `10.1111/jdi.12876`, PMC `PMC6400156`.
**Stand:** 2026-11-27. **Modus:** offline, read-only, kein Modellaufruf.

## 1. Auftrag und Modus

Geprüft werden sollte, ob die zehn eingeschlossenen RCTs dieser Meta-Analyse
eindeutig identifizierbar und im Volltext zugänglich sind — Vorbedingung
Gate G0, ohne das kein Nachbau beginnt.

Der Auftrag erlaubt Netzabrufe **nur nach gesonderter Freigabe**. Diese
Freigabe liegt nicht vor. Konsequenz: kein einziger HTTP-Aufruf in diesem
Schritt. Alles, was ohne Netz belegbar ist, ist belegt; alles andere steht
als `offen` in den Tabellen, nicht als Vermutung.

Damit ist das Ergebnis dieser Phase eine belastbare **Aussage über den
Prüfstand**, nicht über die Studien selbst. Das ist kein Mangel des
Vorgehens: Ein Audit, das ohne Zugriff „10/10 verfügbar" meldet, wäre
wertlos.

## 2. Repository-Bestandsaufnahme

### 2.1 Was für den Nachbau direkt verwendbar ist

| Baustein | Ort | Rolle für META-REBUILD-01 |
|---|---|---|
| Studien-Registry (Publikation ≠ Studie) | `research_agent/meta/studies.py` | Mehrfachpublikationen derselben Kohorte, Zuordnung mit Begründung statt stiller Zusammenführung — genau die Anforderung „Mehrfachpublikationen erkennen" |
| Eingefrorenes Protokoll + Screening | `research_agent/meta/screening.py` | Protokoll vor dem Pooling, Ausschlussgründe je Quelle; PRISMA-Zählung nur aus der DB |
| Pooling (random effects, Heterogenität) | `research_agent/meta/pooling.py`, `_PRIVAT.md` | geschützter Kernbaustein, LLM-frei; für Phase 4 wiederverwenden, nicht nachbauen |
| Release-Gate vor dem Pool | `research_agent/meta/verified_pool.py` | filtert unverifizierte Zeilen, bevor `build_analysis` läuft — passt auf den Goldstandard-Zwang |
| Gates ohne belastbares Intervall | `research_agent/meta/pool_gates.py` | verhindert Intervalle bei einem einzigen unabhängigen Cluster (Relevanz: dosierungsbedingte Mehrfachzeilen) |
| Arm-/Effekt-/Zeitpunktspalten | `research_agent/meta/arm_level.py`, `arm_text.py`, `arm_change.py`, `effect_columns.py`, `baseline_columns.py`, `outcome_labels.py` | Schema für Arme, Änderungswerte, Spaltenzuordnung, Outcome-Namen |
| Evidenzprüfung | `research_agent/meta/evidence.py`, `quote_gaps.py` | Zitat gegen Volltext, Lückenausweis |
| Validierungsschicht | `research_agent/meta/validation.py` | deterministischer Release-Status (`BLOCKED` / `NEEDS_REVIEW`) über die eigene Evidenzkette |
| RoB und GRADE (maschinell) | `research_agent/meta/risk_of_bias.py`, `rob2_signalling.py`, `grade.py` | nur mit wörtlichem Beleg, sonst `unclear` |
| Volltext-Registry | `research_agent/coverage/manager.py` | kanonische Statuskette (`DISCOVERED` … `DATA_VALIDATED`); holt selbst nichts aus dem Netz |
| Rechts-Policy für Abrufe | `scripts/fulltext_acquisition.py` | PMC-OA-Subset, arXiv, Repositorien mit anerkannter Lizenz; Verlags-Hosts bewusst gesperrt (`PUBLISHER_ALLOWLIST` leer) |
| Lizenz-/Zugangsprüfung | `scripts/pruefe_studien_zugang.py`, `fetch_oa_zugangsliste.py` | Europe PMC `resultType=core` + Crossref, Urteil je Dokument |
| Offline-Verfügbarkeitsprüfung | `scripts/check_pdf_verfuegbarkeit.py` | drei Belegklassen (lokale PDF, lokale XML, „abgeleitet, nicht verifiziert") |
| Extraktions- und Prüf-Harness | `research_agent/harness_v3/`, `harness_v4/` | Ingestion, Parsing, Arm-Tausch, Evidenzindex, Kandidaten-Union, Auflösung, Semantik |
| Auswertung | `research_agent/evals/` (`stat_repro.py`, `quality_eval.py`) | statistische Reproduktion und Qualitätsmessung |
| Nachbau-Konvention | `data/meta_nachbau/pilot_cbti/`, `pilot_dcbti/` + `scripts/pruefe_meta_nachbau_*.py` | Protokoll ohne Zielwert, getrennter Antwortschlüssel, netzfreies Prüfskript mit Toleranzen |

### 2.2 Die bestehende Konvention, an die dieser Fall anschließt

Die beiden vorhandenen Piloten (CBT-I, dCBT-I) trennen strikt:

- `protokoll.md` — was die Pipeline sieht, **ohne** Zielwert;
- `volltexte/` — die Primärtexte, nicht versioniert;
- `antwortschluessel.json` — Studienwerte und publizierter Pool, **nicht**
  an die Pipeline;
- `scripts/pruefe_meta_nachbau_*.py` — netzfreie Nachrechnung mit Toleranzen.

META-REBUILD-01 übernimmt dieses Schema. Ein Unterschied ist schon jetzt
sichtbar: die beiden Piloten hatten k = 4 bzw. k = 6 mit einem einzigen
Zielwert. Hier sind es k = 10 mit mindestens vier kontinuierlichen und zwei
binären Outcomes, also sechs Pools mit unterschiedlichem Studienbesatz.

### 2.3 Was nicht angefasst wurde

Keine Änderung an `research_agent/` (insbesondere nicht an den geschützten
Kernbausteinen), keine Änderung an `public_benchmark/`, am Yun-Benchmark,
an Goldwerten oder an den bestehenden Pilotfällen. Neu sind ausschließlich
der Fallordner `data/meta_nachbau/rebuild01_wu2019/` und ein lesendes
Prüfskript `scripts/audit_meta_nachbau_phase0.py`.

## 3. Ergebnisse

### 3.1 Auflösung der zehn Kürzel: 0 von 10

Die Studienübersicht nennt die Kürzel `JPW 2009`, `JPW 2014`, `JR 2014`,
`JR 2015`, `BN 2015`, `NI 2016`, `HI 2016`, `EA 2016`, `KS 2016`,
`YT 2017`. Diese Kürzel sind Autoreninitialen plus Jahr, keine Kennungen.
Ohne das Literaturverzeichnis der Meta-Analyse ist nicht entscheidbar,
welche Publikation gemeint ist.

Damit sind **0 von 10** eindeutig identifiziert. Auffällig und für den
Nachbau relevant: `JPW` und `JR` erscheinen je zweimal mit
unterschiedlichem Jahr. Das ist entweder dieselbe Kohorte in zwei
Publikationen (dann droht Doppelzählung) oder zwei getrennte Studien
(dann sind es zehn verschiedene Studien mit zwei Namenskollisionen). Diese
Frage ist vor jeder Datenerhebung zu klären; sie steht als eigene Zeile in
`study_linkage.csv` (`mehrfachpublikation_von`).

`study_linkage.csv`: 10 Zeilen, alle `status = offen`.

### 3.2 Volltextverfügbarkeit: 0 von 10 verifiziert

Nicht geprüft, weil ohne Netz nicht prüfbar. Der Auftrag nennt das selbst
als Kernrisiko: Eine Open-Access-Meta-Analyse bedeutet nicht, dass die
eingeschlossenen Studien offen sind. Der eigene Bestand zeigt genau diesen
Effekt — im 93-DOI-Prototyp von `FULLTEXT_ACQUISITION.md` waren 30 von 93
Studien vollständig geschlossen, und 22 hatten eine PMCID, aber kein
abrufbares OA-XML.

`fulltext_availability.csv`: 10 Zeilen, `volltext_verifiziert = nein`,
`epmc_oa` leer, `status = offen`.

Auch die Meta-Analyse selbst liegt nicht lokal vor
(`source_inventory.csv`, `status = offen`). Das ist die erste Lücke, weil
ohne sie das Literaturverzeichnis nicht lesbar ist.

### 3.3 Lokaler Bestand: 0 Treffer bei 1.454 Dateien

Geprüft wurden alle lokalen Caches:

| Bestand | Dateien |
|---|---:|
| `data/fulltext_inbox` | 62 |
| `data/fulltext_metadata` | 101 |
| `data/fulltext` | 1291 |
| **Summe** | **1454** |
| **Treffer für diesen Fall** | **0** |

Keine der Dateien ist der Meta-Analyse oder einer ihrer Primärstudien
zuzuordnen. Die Lauf-Datenbanken unter `data/*.db` wurden nach der DOI
`10.1111/jdi.12876` durchsucht: kein Treffer.

Einschränkung, die im Protokoll steht: Die Texte unter `data/fulltext` sind
hash-benannt. Ohne Lauf-Datenbank ist eine DOI-Zuordnung nicht möglich, ein
fehlender Treffer dort also kein Beweis der Abwesenheit.

### 3.4 Supplementary Materials: 0 von 10 erfasst

Ohne Volltext ist nicht bekannt, ob eine Studie Supplemente hat. Für diesen
Fall ist das kein Nebenaspekt: Bei SGLT2-Studien liegen Dosisarme und
Sicherheitsendpunkte häufig in Supplementtabellen.

### 3.5 Extrahierbarkeit: keine Aussage möglich

Die Stichprobenprüfung aus Auftragspunkt 4 (Gruppengrößen, HbA1c, Nüchtern-
blutzucker, Blutdruck, Gewicht, Hypoglykämien) setzt Volltexte voraus. Sie
ist **nicht** durchgeführt. `extractability_audit.csv` enthält die zehn
Zeilen mit den sechs Zielwerten, jeder Wert `offen` — das ist der ehrliche
Stand, keine Vorbereitung mit Platzhalterzahlen.

## 4. Gate-Status

| Gate | Voraussetzung | Stand |
|---|---|---|
| **G0** | 10/10 Primärstudien mit verifiziert zugreifbarem Volltext | **nicht bestanden** (0/10 aufgelöst, 0/10 verifiziert) |
| G1 | Population und Einschlusskriterien rekonstruiert | gesperrt (setzt G0) |
| G2 | Goldwerte mit Belegstellen und unabhängiger Prüfung | gesperrt |
| G3 | Originale statistische Methoden reproduziert | gesperrt |
| G4 | Abweichungen nachvollziehbar erklärt | gesperrt |
| G5 | Agentenleistung auf eingefrorenem Benchmark | gesperrt |

**Keine GO-Entscheidung für den vollständigen Nachbau.** Phase 1 beginnt
nicht, bevor G0 bestanden ist.

## 5. Methodische Schwierigkeiten

Diese Punkte sind aus der Aufgabenstellung und der Studienlage ableitbar,
nicht aus dem Artikel — sie bleiben gültig, unabhängig davon, was der
Volltext später zeigt.

1. **Dosierungsarme und Doppelzählung.** Bei SGLT2-Studien sind mehrere
   Dosierungen gegen einen gemeinsamen Kontrollarm üblich. Wird die
   Kontrollgruppe je Dosis einmal gezählt, ist sie mehrfach im Pool; das
   verkleinert das Konfidenzintervall künstlich. Der Nachbau muss die
   Originalentscheidung rekonstruieren, nicht eine plausible eigene wählen.
2. **Zeitpunkte 12 bis 104 Wochen.** Ein gemeinsamer Pool über acht
   verschiedene Horizonte beantwortet keine der beiden Fragen (kurzfristige
   Stoffwechseleffekte vs. kardiovaskuläre Langzeitwirkung) sauber. Der
   Zeithorizont je Studie muss vor dem Pooling feststehen.
3. **Rekonstruierte Zellen.** Mittelwerte aus Medianen oder
   Konfidenzintervallen sind berechnet, nicht abgelesen. Diese Zellen
   brauchen eine Kennzeichnung und eine zweite Prüfung; ohne sie ist später
   nicht unterscheidbar, ob eine Abweichung auf falsches Lesen oder auf eine
   andere Konvertierungsformel zurückgeht.
4. **Unterschiedlicher Studienbesatz je Outcome.** Sicherheitsendpunkte
   werden oft nur von einem Teil der Studien berichtet, und oft mit
   anderen Nennerpopulationen als die Wirksamkeitsendpunkte. Ein RR für
   Hypoglykämie über k = 10 und einer über k = 6 sind zwei verschiedene
   Aussagen.
5. **Zwei Studienpaare mit gleichen Initialen.** `JPW` und `JR` je zweimal
   ist die Stelle, an der eine automatische Zuordnung stillschweigend die
   falsche Publikation wählen würde. Sie ist vor Phase 2 manuell zu
   entscheiden und zu protokollieren.
6. **Nachbau ist nicht Nachrechnen.** Ein eigener Pool mit passendem
   Ergebnis, aber anderem τ²-Verfahren, anderer Effektskala oder anderer
   Armauswahl, ist kein Nachbau. Die zu belegenden Methodikfelder stehen
   vollständig in `meta_analysis_methodology.md`; derzeit ist dort **kein**
   Feld belegt.

## 6. Was ein Netzabruf liefern würde

Der Abruf ist vorbereitet und auf zwei Schritte begrenzt. `--netz` ist im
Skript ausdrücklich nicht Standard.

**Schritt A — 2 Anfragen, Zweck: Artikel und Literaturverzeichnis**

```
python scripts/audit_meta_nachbau_phase0.py --netz
```

- 1 × Europe PMC Suche (`DOI:"10.1111/jdi.12876"`, `resultType=core`)
- 1 × Europe PMC `fullTextXML` für `PMC6400156`, geprüft auf HTTP-Status,
  Bytezahl und Wurzelelement `article`

Ergebnis: belegter Volltextzugriff der Meta-Analyse, damit lesbares
Literaturverzeichnis. Kein Verlagszugang, keine Paywall, keine Umgehung —
PMC-OA-Subset gemäß der Policy in `FULLTEXT_ACQUISITION.md`.

**Schritt B — bis zu ~32 Anfragen, Zweck: die zehn Primärstudien**

Erst nach Auflösung der Kürzel (Eintrag der DOIs in `studien.json`) und
erneut nur mit Freigabe:

```
python scripts/audit_meta_nachbau_phase0.py --netz
```

- bis zu 10 × Europe PMC Suche (je DOI)
- bis zu 10 × `fullTextXML`-Abruf, also **echter** Volltextzugriff statt
  OA-Flag
- bis zu 10 × Crossref als Rückfall für die Lizenzangabe

Gesamtkosten: rund 34 HTTP-Anfragen, keine Modellaufrufe, etwa zwei Minuten
bei 0,6 s Pause. Keine Zahl wird dabei extrahiert; das Skript schreibt
ausschließlich Status, HTTP-Code, Bytezahl und Wurzelelement.

**Was auch dieser Abruf nicht liefert:** Volltexte, die nicht im PMC-OA-
Subset liegen. Für diese Fälle schreibt das Skript `volltext_nicht_verifiziert`
und legt nichts an. Beschaffung über Bibliothek, Fernleihe oder
Autorenanfrage bleibt ein menschlicher Schritt — genau wie beim CBT-I-Pilot,
der an dieser Stelle abgebrochen wurde.

## 7. Grenzen dieses Audits

- **Kein Netz:** OA-Status, PMCID und Volltextzugriff sind ungeprüft. Alle
  Felder, die davon abhängen, sind leer statt geschätzt.
- **Keine Kürzelauflösung:** ohne Literaturverzeichnis nicht möglich. Eine
  Zuordnung aus dem Gedächtnis wäre kein Beleg und ist unterblieben.
- **Keine Extrahierbarkeitsprüfung:** setzt Volltexte voraus.
- **Keine Methodikrekonstruktion:** `meta_analysis_methodology.md` ist eine
  Beleg-Checkliste mit 25 offenen Feldern, kein Bericht über das Original.
- **Referenzwerte unverifiziert:** die sechs publizierten Effekte aus der
  Auftragsbeschreibung stehen mit `"verifiziert": false` in `studien.json`.
  Sie sind nicht nachgerechnet und dürfen nicht als Zielwert in einen
  Prompt gelangen.

## 8. Empfehlung

**Nächster Schritt: Freigabe für Schritt A (2 Anfragen).** Begründung: Ohne
den Artikel ist keine der zehn Studien auflösbar, also blockiert genau eine
Anfrage den gesamten Fall. Zwei Anfragen sind der kleinste mögliche Einsatz
und liefern die Entscheidungsgrundlage für alles Weitere.

Was danach den größten Hebel hat: die Auflösung der Kürzel, nicht der
Volltextabruf. Zeigt das Literaturverzeichnis, dass mehrere Primärstudien
geschlossen sind, ist der Fall für einen vollständigen Nachbau ungeeignet
und wir sparen Schritt B sowie Phase 1 bis 3. Deshalb ist die Reihenfolge
bewusst Artikel → Abgleich → erst dann die zehn Volltexte.

Risiko, das vorher benannt sein muss: Bei zehn RCTs zu SGLT2 plus Insulin
ist ein Teil der Primärliteratur mit hoher Wahrscheinlichkeit
verlagsgebunden. Der dCBT-I-Pilot hat gezeigt, dass gemischter Zugang
(PMC plus Repositorien) für einen Nachbau ausreicht — er hat aber auch
gezeigt, dass zwei von vier Studien nur als Repository-Version vorlagen und
diese Entscheidung dokumentiert werden musste. Dasselbe wird hier
voraussichtlich gelten.

Nicht empfohlen: Phase 1 auf Basis eines Abstracts oder eines
Sekundärzitats beginnen. Das würde die Methodikrekonstruktion zur Vermutung
machen und die Aussagekraft des gesamten Nachbaus zerstören.
