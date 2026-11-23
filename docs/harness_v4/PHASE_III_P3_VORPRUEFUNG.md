# Phase III – P3-Vorpruefung (read-only, keine Pipeline-Aenderung)

Stand: 24.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code-Commit.

## 1. Fragestellung

P3 (Caption-/Kopf-Arm als schwache Hypothese) nur dann angehen, wenn vorab
ein konkretes Beispiel belegt, dass eine minimale Kopfregel (Treffer eines
Record-Gruppenlabels in Kopf/Zeile, vor Caption-Veto und Hypothesen) final
durch Binder, Evidenz und Resolution bis `resolved` auf dem Goldfeld kommt.
Sonst verwerfen statt ausbauen. Dieselbe Vorbedingungslogik wie P1/P2.

## 2. Methode (nur lesend)

- `erstursachen.jsonl`: `cause == goldarm_nicht_erkannt`, gesamt 111
  (Pfade: 64 Prosa, 29 Prosa+Tabelle, 17 Tabelle pur, 1 gemischt).
- Hypothesen-Arme: 71-mal leer, 26-mal nur Intervention, 14-mal nur
  Comparator. Faelle mit genau einem falschen Hypothesen-Arm brauchen eine
  Regel, die Hypothesen ueberstimmt (FP-Risiko, siehe §4).
- Breitenprobe: Klammer-Labels aus den Record-Armnamen
  (`(Group I)` → `group i`) gegen Kopf/Zeile des Goldwert-Kandidaten mit
  Wortgrenzen (`\b…\b`; reiner Substring wuerde `group i` in `group ii`
  finden und wurde deshalb ausgeschlossen).
- Tiefenbeispiel: `yun2024:21` / `PMC2972614` (`comparator_mean` 4.63,
  Kopf `Group II`, Zeile `Posttreatment (mean±SD)`).
- Ende-zu-Ende-Test nur in-memory (Monkeypatch von `Binder._arm`, danach
  verworfen): Gruppenlabel-Regel + `repair` + `resolve_record` fuer
  Record 21. Keine Datei geaendert.

## 3. Befund

### 3.1 Breite: 17 Treffer, davon 16 aus einer einzigen Tabelle

Mit Wortgrenzen tragen 17 Goldarm-Zellen ein Gold-Label in Kopf/Zeile.
Davon entfallen 16 auf dieselbe Tabelle (`PMC2972614`, Records 21–29:
`Group II`-Spalte) und 1 auf `yun2024:390` (Label `tm` in
`P-valuea / TM / (n=27)`). Das ist kein breiter Beleg, sondern ein Klumpen
plus Einzelfall. 30 Faelle haben weder Label noch Treffer.

### 3.2 Tiefenbeispiel `yun2024:21`: Binder wird korrekt, Resolution nicht

Ausgang: Kopf `Group II` gibt kein Arm-Signal (Aliasse beider Arme sind
leer, weil `laser`/`therapy`/`group`/`placebo` generisch oder geteilt
sind), Caption `between the groups` nennt beide Arme → Binder
`ambiguous mehrere_arme_im_bildunterschrift`.

Mit der minimalen Label-Regel bindet der Goldkandidat korrekt:
`resolved arm_aus_kopf_gruppenlabel+mittelwert_mit_streuung comparator_mean`.
**Aber:** Die Resolution meldet `conflicting gleichstand_gleicher_evidenz`
fuer alle vier Felder. Diagnose: 22 Kandidaten binden auf
`comparator_mean` mit identischem Schluessel `(3,0,2,1,1,3)` – Werte aus
verschiedenen Tabellenbloecken (Schmerz 4.63, ROM 167.5, SPADI 39.31 …).
Die Zeilenbeschriftung (`Posttreatment (mean±SD)`) traegt den
Ziel-Endpunkt nicht, die Caption matcht alle Bloecke. Die Resolution kann
bei perfektem Arm und perfekter Statistik nicht entscheiden, **welche
Zeile** zum Record-Endpunkt gehoert.

### 3.3 Kein Beispiel mit Durchkommen bis `resolved`

- Der einzige fast-positive Fall scheitert eine Stufe tiefer
  (Zeilen-Endpunkt-Ambiguität, kein Arm-Problem mehr).
- Eine Aufweichung dort (z. B. erste passende Zeile gewinnt) waere Raten
  zwischen Schmerz-, ROM- und SPADI-Zeilen und verstoesst gegen Regel 7
  (`Gleichstand wird nicht aufgeloest`).
- 128 veraenderte Zuordnungen im Dokument bei einer einzigen Regel zeigen
  zusaetzlich Hebelwirkung ohne Beleg: Viele Zellen bekommen erstmals einen
  Arm, ohne dass die Resolution sie unterscheiden koennte.

## 4. Entscheidung

**P3 ohne Struktur-Umbau (Zeilen-/Outcome-Block-Zuordnung) verwerfen.**

Begruendung:

- Kein einziges Beispiel fliesst bis `resolved`; der beste Fall endet in
  `conflicting` aus Zeilen-, nicht Arm-Gruenden.
- Der verbleibende Weg (Outcome-Block-Parsing: welche Zeilen gehoeren zu
  welchem Endpunkt) ist ein Tabellenstruktur-Umbau, kein minimaler
  Fallback, und faellt unter „keine neue Gesamtarchitektur ohne
  Fehlerhypothese".
- 26+14 Faelle mit genau einem falschen Hypothesen-Arm wuerden eine
  hypothesen-ueberstimmende Regel brauchen – das ist eine
  Praezedenz-Aenderung mit FP-Risiko, kein schwacher Fallback.

## 5. Reproduktion (read-only)

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py
# plus read-only Kandidaten-/Binder-/Resolution-Inspektion wie in §2
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `erstursachen.jsonl` (111 `goldarm_nicht_erkannt`),
`phaseB_b6g_dev379/resolution.json`,
`research_agent/harness_v4/semantics/binder.py` (`_arm`, `_build_arm_aliases`),
`research_agent/harness_v4/resolution/resolve.py` (Regeln 6–7),
`docs/harness_v4/PHASE_III_DOKUMENTREFERENZ_B6.md` §5.
