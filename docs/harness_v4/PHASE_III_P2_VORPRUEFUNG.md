# Phase III – P2-Vorpruefung (read-only, keine Pipeline-Aenderung)

Stand: 24.11.2026 · Basis B6g unveraendert · Kein Modellaufruf, kein Netz,
keine Gold-/Matching-/Metrikveraenderung, kein Code-Commit.

## 1. Fragestellung (aus Referenz §5)

P2 (Tabellen-Kopfpfad als Hypothesen-Fallback) nur dann angehen, wenn vorab
ein konkretes Beispiel belegt, dass Kopfpfad-Information final durch Evidenz
und Resolution kommt. Sonst verwerfen statt ausbauen.

## 2. Methode (nur lesend)

- `erstursachen.jsonl`: `cause == semantik_ohne_hypothese` mit
  `generation_paths == ["table"]`: **135 Zellen**.
- Stichprobe: erste 40 dieser 135, Kandidaten je Record neu aufgebaut
  (`_candidates_for`), Binder (`bind_candidates`) nur zur Diagnose,
  keine Regel geaendert, keine Datei geschrieben.
- Tiefenbeispiel: `yun2024:208` / `PMC5459456` (Tabelle 02/03/04),
  Gold `intervention_mean 6.3`, `comparator_mean 6.5` u.a.
- Zustaende aus `phaseB_b6g_dev379/resolution.json` (alle `not_found`,
  B6-Referenz: `PMC5459456` 92 Gold, 0 TP, 0 Entscheidungen).

## 3. Befund am Beispiel `yun2024:208`

Kandidaten (Tabellenpfad, read-only beobachtet):

- `PMC5459456|table|00085`: 6.3, Pfad `table`, `cell_number 1/2`,
  Kopf `Group C(ACVC-HA group)`, Zeile `Flexion-Extension`,
  Caption `Ranges of motion profiles ... before the fatigue test ...`,
  Hypothesen `[]`.
- `PMC5459456|table|00081`: 6.5, Pfad `table`, `cell_number 1/2`,
  Kopf `Group A(Control group)`, Zeile `Flexion-Extension`, Hypothesen `[]`.
- SD-Schwesterzellen (1.1/0.9): gleiche Koepfe/Zeilen, `cell_number 2/2`.

Binder-Diagnose (unveraendert, nur beobachtet):

- Arm wird erkannt (`intervention`/`comparator` aus `Group ...`),
  Statistik fehlt: Status `unresolved`, Grund `statistik_fehlt`,
  Feld leer. Volle Binder-Verteilung fuer Record 208:
  413-mal `statistik_fehlt`, 12-mal `arm_fehlt`, Rest mehrdeutig/aufgeloest.
- Tabellenkopf `header_rows` enthaelt nur Gruppen
  (`Group A/B/C/D ...`), keine Statistikwoerter (`Mean`, `SD`, `N =`).
  Zeile nennt den Endpunkt (`Flexion-Extension`), keine Statistikart.
  Das `±` steht im Zelltext (`4.0±0.6`-Format), nicht in Kopf/Zeile.
- Binder-Regel `_statistic` verlangt fuer `1/2→mean` / `2/2→sd`
  Kopf- oder Zeilenbeleg (`Mean (SD)`-Muster, `SD`-Kopf, deklarierte Rolle).
  Ohne diesen Beleg waere `1/2 = mean` / `2/2 = sd` eine Vermutung aus der
  Zellposition (Verwechslung mit SE/CI moeglich), kein Durchreichen
  vorhandener Kopfpfad-Information.

Zellrollen in der 40er-Stichprobe (read-only gezaehlt):
`1/2`: 23, `2/2`: 14, `1/1`: 3. Die Rolle ist vorhanden, der Kopfbeleg fehlt.

Resolution: `yun2024:208` alle Mean/SD-Zellen `not_found`
(`keine_entschiedene_zuordnung`); ohne vollstaendiges Feld
(Arm + Statistik) kann Evidenz/Resolution nichts entscheiden.

## 4. Entscheidung

**P2 ohne Pipeline-Umbau verwerfen.**

Begruendung:

- Der Kopfpfad traegt hier nur den Arm (Gruppe), nicht die Statistikart.
  Der Arm fliesst bereits durch den Binder; das fehlende Stueck ist die
  Statistik, fuer die es im Kopf/Zeile/Caption keinen Beleg gibt.
- Ein `cell_number`-Fallback (`1/2→mean`, `2/2→sd`) waere eine neue
  semantische Vermutung, kein Freischalten vorhandener Kopfpfad-Information.
  Das ist genau das FP-Risiko, das die Referenz ausschliesst.
- Kein Beispiel zeigt Kopfpfad-Statistik, die final durch Evidenz und
  Resolution kommt. Damit ist die Vorbedingung aus
  `PHASE_III_DOKUMENTREFERENZ_B6.md` §5 nicht erfuellt.

## 5. Naechster Schritt

P2 bleibt zurueckgestellt. Offene P1/P3-Entscheidung (Satz-Statistik,
Caption-/Kopf-Arm) faellt separat; auch dort gilt: nur gepaarter
Dokumentvergleich gegen `dokumentreferenz.json`, kein Pool-F1-Erfolg allein.
Kein weiterer Netzlauf noetig.

## 6. Reproduktion (read-only)

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_dokumentreferenz.py
# plus read-only Kandidaten-/Binder-Inspektion wie in §2 beschrieben
pytest research_agent/tests/test_harness_v4_semantics.py -q
python scripts/pruefe_report_patch.py
```

Quellen: `erstursachen.jsonl` (135 Tabellen ohne Hypothese),
`phaseB_b6g_dev379/resolution.json` (Record 208),
`research_agent/harness_v4/semantics/binder.py` (`_statistic`, `_arm`),
`docs/harness_v4/PHASE_III_DOKUMENTREFERENZ_B6.md` §5.
