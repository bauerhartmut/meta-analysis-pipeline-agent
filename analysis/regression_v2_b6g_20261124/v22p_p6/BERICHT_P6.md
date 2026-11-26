# P6 – Zeilenidentität statt Konkurrenzauflösung

P6 macht die Tabellenzeile zur Einheit der Zuordnung. Eine Bindung darf nicht
mehr davon abhängen, welche anderen Kandidaten gerade im Lauf sind.

## Umsetzung

**P6a – Zeilenkontext (`zuordnung/zeilenidentitaet.py`)**

`zeilenkontext(kandidat, graph)` liefert `ZeilenKontext` mit Dokument, Tabelle,
Abschnitt, Zeilenindex, Zeilenlabel und Gruppenzeile. Die Gruppenzeile wird
**nur** vererbt, wenn der Graph sie als eigene Einzelzellzeile oberhalb der
Zeile führt (`_trenne_gruppen_und_noten`); Nachbarschaft allein genügt nicht.
Ohne Zeilenindex bleibt `belegt=False`.

**P6b – Signatur erweitern (`validator._signatur`)**

Die Deduplizierungssignatur ist jetzt
`(Dokument, Tabelle, Arm, Outcome, Zeitpunkt, Kennzahl, Zeilenidentität)`.
Ohne belegte Zeile fällt sie auf den alten, gröberen Schlüssel zurück – dann
wird keine Zeile behauptet. `entdopple(..., zeilenidentitaet=False)` stellt den
P2-Stand wieder her und dient nur dem Vergleich. Die zelllokale Regel
(eine Zelle kann nicht zu mehreren Outcomes oder Armen gehören) bleibt
unverändert; sie war schon vorher zeilengebunden.

**P6c – Konkurrenztest**

Jede `bound`-Zuordnung wird zusätzlich allein, ohne jede andere Zeile,
entdoppelt. Nur wenn sie dann noch `bound` ist, folgt sie aus ihrer eigenen
Zeile.

## Ergebnis auf dem Korpus (57.250 Hypothesen)

| Stand | unbound | ambiguous | bound |
| --- | --- | --- | --- |
| A – P2-Referenz (keine Sperren, keine Zeile) | 56.710 | 511 | 29 |
| B – P5 (Sperren, keine Zeile) | 56.928 | 293 | 29 |
| C – P6 (Sperren + Zeile) | 56.928 | 290 | **32** |

- **A reproduziert P2 exakt** (56.710 / 511 / 29) – die Fahne
  `zeilenidentitaet=False` ist der Nachweis, dass nur die Signatur wirkt.
- **3 Bindungen gewonnen, 0 verloren.** Alle drei tragen
  „Arm, Outcome und Kennzahl belegt".
- **Konkurrenztest: 32 von 32 Bindungen sind allein gebunden.** Keine Bindung
  entsteht mehr durch den Wegfall eines Konkurrenten. Das war das
  Erfolgskriterium, und es ist erfüllt.
- **Zeilenidentität:** 57.250 von 57.250 Zuordnungen mit belegter Zeile
  (100 %), 26.991 mit vererbter Gruppenzeile.
- **Reproduzierbarkeit:** zwei vollständige Läufe, gleicher SHA-256-Auszug
  (`a2fdea8399de5e23`).
- **P3 reproduziert unverändert:** 181 / 430 / 266 / 50, Arm Anchor Coverage
  15,58 %, Outcome 21,95 %. P3 nutzt `entdopple` nicht.

## Die drei gewonnenen Bindungen

| Zelle | Struktur | Bewertung |
| --- | --- | --- |
| `yun2024:114 / PMC4319071 / table2 / Z11 / S3` | Zeile 11 = Armzeile „Control" unter Gruppe „4-month follow-up", Spalte = „Fruit (pieces), Mean change (95% CI)" | Arme stehen hier in Zeilen; vorher kollidierte „Control" mit der Nachbararmzeile „Basic" |
| `yun2024:114 / PMC4319071 / table2 / Z11 / S3` (Position 6) | dieselbe Zelle, zweite Zahl im Zelltext | **derselbe Zellinhalt, andere Position** – siehe Grenze 2 |
| `yun2024:481 / PMC4144850 / pmed-1001709-t002 / Z22 / S4` | Zeile 22 = „Reported main sanitation facility …" unter Gruppe „Sanitation", Spalte „Control (C), Mean or Percent" | eigene Zeile mit eigenem Outcome, strukturell getragen |

Die ersten beiden sind derselbe Zellinhalt (Mean change und die Zahl daneben im
selben Text). Für die Bindungslogik sind es zwei Positionen, für die
Ankerprüfung ist es eine Zeile.

## Grenzen

1. **`zeile_belegt` ist auf diesem Korpus nicht auslösbar.** Jede Zuordnung hat
   einen Zeilenindex, also 100 % belegt. Der Fail-closed-Zweig (Rückfall auf den
   groben Schlüssel) ist nur im Test belegt, nicht in echten Daten.
2. **Positionen innerhalb einer Zelle zählen als getrennte Bindungen.** Die
   Signatur enthält keine Position; zwei Zahlen derselben Zelle mit gleicher
   Kennzahl können daher zwei Zeilen ergeben. Für den Ankerlauf muss auf
   Zellebene dedupliziert werden.
3. **32 `bound` sind kein Genauigkeitsnachweis.** P6 zeigt, dass die
   Entscheidungen lokal begründet sind, nicht dass sie richtig sind. Ohne
   unabhängige Referenz bleibt die Ankerprüfung der nächste Beleg.
4. **Gruppenvererbung endet nicht explizit am Blockende.** `_trenne_gruppen_und_noten`
   setzt die letzte Gruppenzeile bis zur letzten breiten Datenzeile fort. Bei
   mehreren Blöcken wird sie durch die nächste Gruppenzeile ersetzt; ein
   Zurücksetzen nach dem letzten Datenzeilenblock fehlt, ist aber durch die
   Fußnotengrenze praktisch nicht erreichbar.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_p6/v22p_06_zeilenidentitaet.py
python -m pytest public_benchmark/tests -q
python scripts/pruefe_report_patch.py
```

Artefakt: `v22p_06_zeilenidentitaet.json` (drei Stände, Konkurrenztest,
Reproduzierbarkeitshashes).
