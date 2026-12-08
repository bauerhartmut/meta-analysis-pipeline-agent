# extraction.py: Herkunft der Praezision beim Lesen setzen (2026-12-08)

**Entscheidung:** `research_agent/meta/extraction.py` bleibt gitignored. Der
Patch wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

`_normalize` rechnet seit Phase 2C einen Standardfehler aus den Intervall-
grenzen, wenn keiner gedruckt ist - und ueberschreibt damit die Herkunft.
Beim Abgleich mit den Autoren blieb S007 bei 2,4e-5 und 2,1e-4 stehen,
waehrend dieselbe Formel mit dem gedruckten SE auf 1e-9 traf. Die Zahl war
also richtig gerechnet und trotzdem die ungenauere: es fehlte die Angabe,
welche der beiden Praezisionen in der Zeile steht.

## Ankerpunkt

`research_agent/meta/extraction.py`:

1. `_normalize`: `se_source = "reported"` wenn `se` im Objekt steht, sonst
   `"derived_from_ci"` nach erfolgreichem `derive_se`. Beide Werte landen im
   Zeilen-Dict (`"se_source"`, `"events_control"`).
2. `_to_effects`: die beiden Felder werden in `StudyEffect` uebergeben.
3. Prompt-Feldliste (beide Varianten `effect_first`/`precision_first`) und
   ein Satz in den Regeln: `events_control` ist die Ereigniszahl des
   Kontrollarms und bleibt leer, wenn der Text sie nicht druckt.

## Wirkung

* Neue Zeilen tragen ihre Herkunft; alte Zeilen (vor der Migration) tragen
  `''` und rechnen unveraendert.
* Der Modelloutput kann `se_source` nicht setzen: der Wert entsteht im
  Code aus der Frage "war ein `se` im Objekt?". Damit ist die Angabe nicht
  halluzinierbar.
* Die Feldliste bleibt in beiden Prompt-Varianten deckungsgleich (der
  bestehende Vertragstest `test_return_contract_identical_both_frames` prueft
  das als Mengengleichheit).

## Pruefung

1. `pytest research_agent/tests/test_meta_se_source.py -q` - `_normalize`
   kennzeichnet gedruckt (`0.95` -> `reported`) und abgeleitet
   (`[1.26, 2.607]` -> `derived_from_ci`, SE 0.3436) korrekt.
2. `pytest research_agent/tests -k "meta or determin or pooling or verif" -q`
   - 437 passed.
3. `python scripts/pruefe_report_patch.py` - Exit 0, Marker `se_source`,
   `derived_from_ci`, `events_control`.

## Lokale Sicherung

`local_patches/extraction_20261208_se_source.py`.

## Grenze

`derived_from_p` ist vorgesehen (p-Wert -> SE), aber im Extraktor noch nicht
gesetzt: ein p-Wert allein bestimmt bei zweiseitigem Test nur |z|, nicht die
Richtung. Das Feld bleibt fuer diesen Weg leer statt geraten.
