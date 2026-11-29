# extraction.py: Armgrößen, Rohwert/Skala, Ausgabelimit (2026-11-29)

**Entscheidung:** `research_agent/meta/extraction.py` bleibt gitignored. Der
Patch wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Phase 2C, Schritte 2-4. Drei belegte Ausfaelle:

* S007: die Konversion `d = t * sqrt(1/n1 + 1/n2)` rechnete mit `n/2`, weil
  das Schema nur die Gesamtstichprobe kannte. Mit den berichteten 300/300
  bzw. 504/504 trifft dieselbe Zeile den Goldwert (0,0223 / -0,0526 gegen
  0,0223 / -0,0528).
* S003: das Papier schreibt "+81.2 %" als Odds-Veraenderung, die Zeile trug
  0,812; die Konversion machte daraus g = -0,1148 (fuer OR > 1 unmoeglich).
  Ohne Rohwert und Einheit ist ein Skalenfehler von einem Lesefehler nicht
  zu trennen.
* S001: bei 60.000 Zeichen Prompt war die Antwort 18.241 Zeichen lang. Mit
  `max_tokens=4096` wurde sie abgeschnitten, der Parser scheiterte dreimal,
  das Dokument lieferte 0 Zeilen - ohne dass das Artefakt den Grund nannte.

## Ankerpunkt

`research_agent/meta/extraction.py`:

1. `EffectExtractor.MAX_OUTPUT_TOKENS = 8192` (neue Klassenkonstante direkt
   ueber `__init__`); `_one_pass` benutzt sie statt der festen 4096.
2. `EffectExtractor.__init__`: `self.last_failure = ""`; `_one_pass` setzt
   `"json_parse_failed (cap N)"` bzw. `"exception: ..."`, wenn `chat_json`
   `None` liefert oder wirft.
3. `_messages`, Feldliste (beide Reihenfolgen): `n_treatment, n_control,
   raw_value, raw_unit, transformation` ergaenzt.
4. `_messages`, Systemtext: drei Regeln - Armgroessen woertlich, nie aus `n`
   teilen, leer lassen wenn nicht berichtet; `raw_value` wie gedruckt,
   `raw_unit` benennt die Einheit, `transformation` die Rechenregel; steht
   eine Prozentveraenderung der Odds im Text, ist der Effekt `1 + p/100`.
5. `_normalize`: neue Felder (zwei Integer, drei Text, auf 40/60 Zeichen
   gekuerzt).
6. `_store`: reicht die fuenf Felder an `StudyEffect` weiter.

## Wirkung

* Zeilen tragen jetzt Arm-Level und Rohskala; `n` bleibt die Gesamtprobe.
* Kein Feld wird geschaetzt: fehlt eine Angabe, bleibt sie `None`/`''`.
* Ein fehlgeschlagener Modellaufruf ist im Lauf-Artefakt als `fehlschlag`
  sichtbar statt als "0 Effekte".
* Prompt, Plausibilitaetspruefung und Zitatverifikation sind unveraendert;
  die Zusatzfelder sind additiv und optional.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0, Marker `MAX_OUTPUT_TOKENS`,
   `n_treatment`, `raw_unit`, `last_failure` vorhanden.
2. `python -m pytest research_agent/tests/test_fulltext.py test_scales.py test_components.py -q`
   - 181 Tests gruen.
3. Schreib-/Lesetest der fuenf neuen Spalten auf frischer DB (Smoke, in
   `scripts/phase2c_validierung.py`-Bericht dokumentiert).
4. Messung: `scripts/phase2c_diagnose.py` - S001 bei 60k mit 8192 Token
   liefert 22 plausible Zeilen (vorher 0).

## Lokale Sicherung

`local_patches/extraction_20261129_arme.py`, Arbeitsstand vom 2026-11-29
(nach Phase 2C, inklusive der Textauswahl-Aenderung derselben Sitzung).

## Grenze

Die Extraktion der Armgroessen aus dem Text ist mit diesem Patch **noch nicht
gemessen** - belegt ist nur, dass die Konversion mit korrekten Armen trifft.
Dafuer ist ein Lauf mit dem neuen Schema noetig.
