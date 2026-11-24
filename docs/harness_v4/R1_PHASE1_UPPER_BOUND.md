# R1 Phase 1 – Read-only Upper-Bound-Analyse Mean/SD (Pflichtbericht)

Stand: 24.11.2026 · Seed `20261124` · Read-only, kein Produktionscode geaendert, kein Modellaufruf, kein Netz. Skript: `scripts/r1_phase0_phase1_upperbound.py`. Artefakte: `data/harness_v4/r1_phase1/upper_bound.json`, `upper_bound_details.json`.

## 1. Pflichtzahlen

- Relevante Mean-/SD-Bindungsverluste (strikt: Gold im Text, Wertkandidat > 0, kein entschiedener Goldkandidat): **433 von 819**.
- Verteilung nach Ursache: `semantik_ohne_hypothese` 193, `goldstatistik_nicht_erkannt` 110, `goldarm_nicht_erkannt` 51, `feld_anders_gebunden` 19, `bindung_mehrdeutig_statistik` 18, `hypothese_ohne_goldbezug` 17, `arm_statistik_getrennt` 13, `bindung_mehrdeutig_arm` 12.
- Verteilung nach Pfad: `table` 148, `endpoint|table` 126, `prose` 93, `prose|table` 35, `endpoint|prose|table` 31. Tabellennah (rein table/endpoint): 274. Mit Prose-Anteil: 159.
- Identifizierbarkeit (Wertebene, je Goldzelle ueber alle Wertkandidaten): Arm eindeutig 270, Statistik eindeutig 273, Blockhinweis (Outcome-Overlap > 0 oder Endpoint-Match) 307. Gemeinsam Arm und Statistik je eindeutig (nicht zwingend derselbe Kandidat): **176 (L3)**.
- Vorhandene Wertkandidaten (L2): 433 (per 819-Definition garantiert, in-memory verifiziert). Feld-plus-Wert-gebundene Kandidaten (L2 streng): **0** – per Definition der Bindungsverluste (`key_candidates_total == 0`).
- Realistisch erreichbar L4 (konservativ: Wert vorhanden, Arm und Statistik je eindeutig, Blockhinweis vorhanden, Ursache auf Entscheidungsebene `feld_anders_gebunden`/`bindung_mehrdeutig_*`): **15 Faelle in 8 Dokumenten** (Top-Dokument 3/15 = 20 %).
- Zeitklassen auf Wertebene (433): `only_unknown` 253, `only_change` 78, `only_baseline` 42, `other_multi` 42, `only_followup` 17, `both` 1. Hinweis: Die bekannte Aussage 0/601 `only_baseline` gilt auf Feld-plus-Wert-Ebene; auf reiner Wertebene existieren 42 baseline-only Kandidaten. Kein Widerspruch, andere Ebene. Eine Zeitpraeferenz auf Wertebene wuerde 42 Faelle auf Baseline festlegen, ohne dass die Feldzuordnung geprueft ist.
- Benoetigte TP fuer +0,02 F1: **22**. L4 (15) < 22.

## 2. Produktionsverfuegbarkeit gegen Oracle (Auszug)

| Information | Im Dokument? | Ohne Oracle identifizierbar? | Produktion nutzbar? | Oracle-Abhaengigkeit |
|---|---|---|---|---|
| Sichtbare Tabellenueberschrift / Blockkopfzeile | ja | teils (nur mit praeziser Blockkarte, vgl. yun24-Tripel) | ja, falls strukturell verankert | nein, sofern ohne Gold abgeleitet |
| Spaltenkopf Group I/II bzw. A-D | ja (wo vorhanden) | teils (Label vorhanden, Abbildungsregel braucht Dokumentevidenz, keine Hardcodes) | ja, falls generisch | nein, sofern generisch |
| Gold-Arm / Gold-Zeitpunkt / Gold-Outcome | nein (nur Golddatei) | nein | nein | ja – verboten |
| Hartfilter „Baseline verwerfen“ aus yun24 | nein (setzt Gold-Zeitpunkt voraus) | nein | nein | ja – verboten |
| Manuelle Blockfestlegung fuer yun2024:24 | nein | nein | nein | ja – verboten |
| Weiche Posttreatment-Bevorzugung nur Mean/SD zwischen sonst gleichen Kandidaten | Regel, keine Dokumentinfo | nur Tie-Break | eingeschraenkt | nein, sofern `unknown` nicht abgewertet und Baseline nicht hart verworfen wird |

Lexikalische Aehnlichkeit allein zaehlt nicht als Identitaetsnachweis (Blockhinweis oben ist Proxy, kein Beleg).

## 3. Kandidatenlage und Mehrdeutigkeit

- 0/433 mit feldgebundenem Kandidaten: Die Mechanik muesste Bindungen neu erzeugen, nicht nur umsortieren.
- 384 von 433 ausserhalb der Entscheidungsursachen (Hypothese fehlt oder Arm/Statistik fehlt): Dort fehlt die gemeinsame Traegerbasis; Block+Arm+Zeit kann nur wirken, wenn erst eine belastbare Hypothese entsteht – das ist der nicht belegte Schritt (vgl. verworfene P1/P2/P3, Rang-1-Outcome-Block).
- Selbst im Positivfall yun2024:24 blieb mit Doppel-Orakel ein Restgleichstand (Baseline vs. Posttreatment, Fremdtabelle); erst ein harter Gold-Zeitfilter loeste ihn. Das belegt False-Resolved-Risiko statt Produktionsreife.

## 4. Entscheidung

**Stop-Regel greift: ABBRUCH, keine Implementierung.** Die konservative realistische Obergrenze (15) liegt unter dem Bedarf (22). Die grosszuegigere L3-Zahl (176) ist keine erreichbare TP-Zahl: Sie prueft nicht, ob Arm und Statistik auf demselben Kandidaten gemeinsam ohne Oracle ableitbar sind, und ignoriert Wechselwirkungen sowie False-Resolved-Risiko. Ein Aufweichen der Kriterien zur Erhoehung der Bound ist verboten und unterbleibt.

Dies ist ein negativer Entwicklungsbefund (Ergebnis B), kein Generalisierungsnachweis in irgendeine Richtung.

## 5. Reproduktion

```bash
PYTHONIOENCODING=utf-8 python scripts/r1_phase0_phase1_upperbound.py
```

Determinismus: zweimal ausgefuehrt, identische Ebenen (L4 beide Male 15).
