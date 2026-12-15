# Vorregistrierung: Interventionsfilter und Zitatrand (15.12.2026)

Festgelegt **vor** der Umsetzung und **vor** jeder Messung auf den
Laufkopien. Anlass ist die Telemetrie des 397B-Laufs 20261215_103159
(`lauf_397b_telemetrie.md`).

## Befunde, die zu den Regeln führen

1. **Interventionsfilter auf Studienebene.** In beiden echten Läufen
   verwarf er PMC9036222 mit dem Grund „Studie nennt die Intervention nicht
   (Titel/Abstract)“. Im 27B-Lauf traf es außerdem PMC13230833, PMC11051028
   und PMC13701648.
   - Das Abstract von PMC9036222 sagt „cognitive ability“, nie „IQ“.
   - Die Interventionswörter übersetzt in jedem Lauf das Modell. Sie werden
     nicht gespeichert und sind deshalb nicht nachprüfbar.
   - Das Zieltor v2 nutzt für die Zeilen schon die Expositionsfamilie, also
     IQ, intelligence, cognitive ability(ies). Der Studienfilter nutzt sie
     nicht.
2. **Zitatrand.** Bei PMC5175510 (397B) stehen alle r-Zeilen in Quarantäne.
   Das Modellzitat `|IQ percentile|0.299 **|0.186 **|` trägt am Ende einen
   `|`, die Fundzeile im Volltext endet ohne ihn.

## Regeln

1. **Interventionsfilter im Beobachtungspfad.** Eine Studie nennt die
   Intervention auch dann, wenn Titel oder Abstract eine Phrase der
   Expositionsfamilie enthalten. Es gilt dieselbe Menge wie
   `_expositionsmuster_zeile` (Zieltor v2, Regel 1), nicht deren
   Einzelwörter. Der RCT-Pfad bleibt unverändert.
2. **Zitatrand.** Für eine Zeile ohne Span (`quote_start < 0`) werden vor
   der Quarantäne am **Rand** des Zitats Leerraum und `|` entfernt, im
   Inneren nichts.
   - Steht das gekürzte Zitat **genau einmal** zeichengleich im Volltext,
     erhält die Zeile diesen Span und das gekürzte Zitat.
   - Das gekürzte Zitat muss mindestens 12 Zeichen lang sein und den
     gelesenen Effektwert als Text enthalten.
   - Sonst bleibt die Quarantäne. Die Zeile bekommt die Markierung
     `zitat_rand = 1`.
3. **Begriffe festhalten.** Der Lauf schreibt die verwendeten Begriffe nach
   `berichte/begriffe.json`, damit eine Nachstellung genau dieselben
   Begriffe nutzt.

## Abnahme

Die Nachstellung nutzt Titel und **echtes Abstract** (Europe PMC,
`abstracts.json`, 15.12.2026). Sie läuft auf den Kopien beider Läufe. Die
Begriffe sind deterministisch erzeugt (ohne Modell), denn die
Modellbegriffe der Läufe sind verloren. Das ist eine Einschränkung.

- **Zwei Begriffsszenarien.**
  - *deterministisch:* Die Begriffe entstehen ohne Modell, wie in den
    bisherigen Proben.
  - *eng:* `intervention = ["IQ"]` und
    `intervention_englisch = ["early childhood", "IQ"]`. Dieses Szenario
    bildet den Ausschluss aus den echten Läufen nach.
  - Vorbedingung im Szenario *eng*: Ohne Regel 1 muss PMC9036222 am
    Interventionsfilter scheitern, sonst ist das Szenario untauglich.
- **Muss (b):** Jede Zeile, die durch Regel 2 aus der Quarantäne kommt,
  wird von Hand geprüft. Ihr Span muss die Wertzeile treffen. Erlaubt
  sind **0** Fehlzuordnungen.
- **Muss (a):** Jede Studie, die durch Regel 1 neu durch den Filter kommt,
  wird von Hand geprüft. Sie muss IQ oder kognitive Fähigkeit als Variable
  führen. Erlaubt sind **0** Fehlgriffe.
- Berichtet werden die Zeilen, die zusätzlich ins Zieltor kommen, je Lauf
  und Regel. Ein Pool wird nicht als Erfolgsmaß gewertet.
- **Grenze:** Beide Regeln entstehen an diesen beiden Läufen. Die Abnahme
  ist deskriptiv. Erst ein neuer Lauf ist eine Prüfung an neuen Daten.
