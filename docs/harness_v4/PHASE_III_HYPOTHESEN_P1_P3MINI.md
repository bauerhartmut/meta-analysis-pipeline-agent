# Phase III – Fehlerhypothesen P1 und P3-mini (Implementierungsvorbereitung)

Stand: 23.11.2026 · Basis HEAD `f9e681a` · Keine Netzlaeufe, keine Gold-/Matching-/Metrikveraenderung.

## A. Fehlerhypothesen

### H1 (P1 Statistik-Proximitaet, Prosa)

Befund: Prosa-Kandidat ohne Tabellenbezug erbt seine Statistik aus dem ganzen Satz (`sentence_stats` ueber `STATISTIC_RE` auf dem vollen Satz). Beispiel `yun2024:138` Wert 32: Satz enthaelt weit entfernt „patients“, daher `group_size`, obwohl die Zahl nah nur „live births (32 in the 3 h group …“ traegt. Gold ist `events` bei binaerem Endpunkt. Der Generator (`_prose_statistic`, Fenster 45 vor / 35 nach) vergibt zu Recht keine Hypothese, der Binder ueberschreibt das mit Fernwort.

Hypothese: Wird `group_size` aus generischen Woertern (`patients|participants|subjects`) nur bei Naehe zur Zahl gewertet, faellt dieser Fehlschluss weg. Der Kandidat wird `statistik_fehlt` statt falsch `group_size` und ist fuer einen binaeren Fallback frei.

### H2 (P1b Binaer-Fallback, Prosa-Zaehldaten)

Befund: 38 der 158 `goldstatistik_nicht_erkannt`-Zellen sind Ereignisse (25 intervention, 13 comparator). Bei binaerem `outcome_type` duerfen Zaehler geloest werden (B5-Regel). Saetze wie „live births (32 in the 3 h group …“ nennen keine Statistikwoerter, enthalten aber ganze Zahlen ohne Prozent/p-Marker.

Hypothese: Prosa-Kandidat ohne Tabelle, mit binaerem Endpunkt, ganzzahligem Wert und ohne Statistikwort in Naehe ist mit hoher Prioritaet `events`. Das schliesst die Luecke zwischen Generator (keine Hypothese) und Binder (Fernwort oder Leere), ohne Tabellen- oder Prozentlogik zu beruehren.

### H3 (P3-mini Kurzcode-Arme im Satz)

Befund: Record `yun2024:138`: Intervention „Patients in the 3h group“, Comparator „Patients in the 20h group“. Unterscheidend sind nur Kurzcodes `3h` vs. `20h`. `_build_arm_aliases` laesst nur Tokens ≥ 4 Buchstaben zu (`[a-z][a-z-]{3,}`), daher keine Aliasse. Zusaetzlich gelten Aliasse nur in Kopf/Zeile, nicht im Satz. Folge: `arm_fehlt` fuer beide 32/22-Kandidaten, obwohl der Satz „in the 3 h group“ den Arm nennt (mit Leerzeichen `3 h`).

Hypothese: Distinctive Kurzcodes (Ziffern plus 1–2 Buchstaben, z. B. `3h`, `20h`) aus den Armnamen, normalisiert und mit optionalem Leerzeichen gematcht, loesen genau diese Faelle im Satz, ohne lange Beschreibungen freizugeben. Gleichstand bleibt offen.

## B. Geplante minimale Aenderung (nur `research_agent/harness_v4/semantics/binder.py`)

1. Kurzcode-Aliasse zusaetzlich zu bestehenden Aliassen extrahieren, nur distinctiv zwischen den Armen, normalisiert ohne Leerzeichen.
2. Alias-Matching erlaubt optionalen Leerraum (`3\s*h`), nur fuer Kurzcodes auch im Satz; Kopf-/Zeilenverhalten unveraendert.
3. Prosa-`group_size` aus `patients|participants|subjects` nur bei Naehe (Fenster wie Generator: 45 vor / 35 nach der Zahlstelle); sonst `statistik_fehlt`.
4. Binaer-Fallback: Prosa ohne Tabelle, `outcome_type == binary`, ganzzahlig, kein Statistikwort in Naehe, kein Prozent/p-Marker → `events` mit Regel `satz_zaehlung_binaer_fallback`. Prozent/p bleiben `unresolved`, nicht-binaere bleiben unveraendert.
5. Reihenfolge: Kopf/Zeile/Zellrolle unveraendert zuerst; nur Prosa-Satzebene und Hypothesen-Fallback beruehrt. Aufloesung (`resolve.py`), Evidenz, Kandidaten, Retrieval, Dokumentmodell unveraendert.

Jede Teilregel ist einzeln per Unit-Test abschaltbar pruefbar (eigene Regel-Strings).

## C. Tests

- Unit: Prosa-Fernwort „patients“ erzeugt kein `group_size` ohne Naehe; `32 in the 3 h group` mit Record 138-Kontext ergibt Arm intervention; binaerer Integer ohne Statistikwort ergibt `events`; nicht-binaer bleibt unveraendert; Prozent bleibt `percentage`; beide Kurzcodes im Satz bleiben ambig.
- Regression: bestehende `test_harness_v4_semantics.py` muessen gruene bleiben; zusaetzlich `semantic_metrics` auf Dev-Slice.
- Evaluation: Vorher/Nachher auf Dev 379 (`evidence` + `resolve`): Erstursachen-Verteilung, Key-Recall, Zell-Recall/Precision, TP/FP/FN. Erwartung: kleine FN-Reduktion in `goldstatistik_nicht_erkannt`/`goldarm_nicht_erkannt`, keine Precision-Senkung unter Leitplanke 0,4613.

## D. Risiken

- Kurzcodes koennten Zeitpunkte statt Armen sein (`3h` als Zeitpunkt). Begrenzung: nur aus Armnamen extrahiert, nur distinctiv, nur mit Gruppenwort-Naehe im Satz? Erste Stufe ohne Gruppenwort-Bedingung, aber Messung von FP auf Dev 379 entscheidet. Bei FP-Anstieg wird H3 verworfen.
- Binaer-Fallback koennte Gruppengroessen als Events fehlbinden (`74 patients in the 3h group` vs. `32 live births`). Begrenzung: Naehe-Pruefung plus Ganzzahl plus binaer; Gruppengroessen mit `n=`/`patients` in Naehe behalten `group_size` (Generator-Hypothese bzw. Naehe-Treffer geht vor).
