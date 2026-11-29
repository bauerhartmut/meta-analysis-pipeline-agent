# Arbeitsregeln für dieses Repository

Diese Datei hält fest, wie in diesem Projekt gearbeitet wird. Sie gilt für
jede Sitzung.

## Antworten und Sprache

- Antworten auf Deutsch.
- **Keine chinesischen Zeichen** in Code, Kommentaren, Commits oder Dateien.
- Keine Secrets im Chat und im Code. `.env` nie lesen oder ausgeben.

## Commits

- Kleine, thematische Commits. Jeder Commit endet mit:

  ```
  🤖 Generated with Codebuff
  Co-Authored-By: Codebuff <noreply@codebuff.com>
  ```

- Push ist dauerhaft freigegeben; kein Force-Push, keine History-Rewrites.
- `research_agent/orchestrator.py` ist gitignored und geschützt: lokal ändern
  ist erlaubt, **niemals committen**. Das gilt für alle Kerndateien in der
  `.gitignore`-Sektion „Kernbausteine“ (u. a. `report.py`,
  `meta/pooling.py`).
- Änderungen an geschützten Dateien werden in `research_agent/patches/`
  dokumentiert (Anlass, Ankerpunkt, Wirkung, Prüfung) und müssen
  `python scripts/pruefe_report_patch.py` bestehen. Kein Quellcode und kein
  Diff im Repo; Sicherung in `local_patches/`.

## Läufe und Kosten

- Netzläufe sind teuer und rate-limit-anfällig: höchstens 2-3 pro
  Untersuchungsfrage, keinen Lauf ohne ausdrückliche Freigabe starten oder
  abbrechen.
- Vor einem neuen Netzlauf: Telemetrie des letzten Laufs auswerten, nicht
  blind wiederholen.

## Tabellen- und Layoutdiagnose

Gelernt aus S004 (ANOVA-Tabellen, Phase 3/4). Diese Regeln gelten für jede
neue Tabelle, nicht nur für S004:

- **Bei verschmolzenen Layoutzeilen zusätzlich geometrisch prüfen.** Wenn der
  Layouttext Labels unplausibel zusammenzieht (`Study 12` aus `Study 1` plus
  Fußnote `2`), ist die y/x-Sicht über den pypdf-Visitor die nächste Instanz.
- **Textpositionen und Fontgrößen als Evidenz erfassen**, nicht nur als
  Debug-Ausgabe: x, y und Größe gehören in das Diagnoseartefakt.
- **Hochgestellte Fußnoten von Tabellenzeilen unterscheiden.** Eine Fußnote
  steht in eigener Zeile versetzt (S004: 8,5 pt tiefer); sie ist kein
  Zeilenlabel und keine Gruppenzugehörigkeit.
- **Study-Blöcke nur bei explizitem Text- oder Geometrienachweis erkennen,**
  nie aus der Reihenfolge. `Study 1` als eigene Zeile ist ein Nachweis; die
  Annahme "der zweite Block ist Study 2" ist keiner.
- **Unsicher heißt abstinieren, nicht raten.** Lieber eine Zelle offen mit
  dokumentiertem Grund als eine falsche Zuordnung. Falsche Zuordnungen sind
  schwerwiegender als fehlende.
- **Bei verschmolzenen Labels zusätzlich den Content-Stream lesen.** Der
  pypdf-Visitor ist keine verlustfreie Sicht: er fasst Text zu Chunks
  zusammen, und ohne Zeilenlabel wird die ganze Zahlenzeile ein Stück
  (S004: 7 Zeilen je Tabelle). `Tj`/`TJ` mit Textmatrix und Breiten aus
  `/Widths` erhalten Position und Abstand. Zellzahlen aus dem Visitor sind
  eine Untergrenze, keine Wahrheit.
- **Getrennte Textoperationen sind kein Beweis für getrennte Spalten.**
  Die Zuordnung Label zu Spaltengruppe braucht einen Residualtest
  (Labelmitte gegen Gruppenmitte) mit dokumentiertem Abstand zur
  zweitbesten Gruppe. Ohne diesen Abstand: abstinieren.
- **Zeilengleichheit ist kein Labelkriterium.** Zeilenlabels können auf
  einer eigenen Grundlinie stehen (S004: 5,6–5,8 pt tiefer) und umgebrochen
  sein. Ohne belastbaren Nachweis bleibt das Label leer; die Tiefe wird als
  Evidenz erfasst.
- **Umgebrochene Zeilenlabels nur bei Symmetrie zusammensetzen.** Ein
  zweizeiliges Label liegt eine halbe Zeilenhöhe über **und** unter der
  Zahlenzeile (S004: 5,76/5,64 pt), also symmetrisch um deren Grundlinie.
  Eine einseitige Labelzeile daneben ist kein Label: sie ist von der
  Fortsetzung einer Nachbarzeile nicht zu unterscheiden. Die Leserichtung
  oben→unten ist Geometrie, nicht Textreihenfolge.
- **Faktorlabels nur im Kopfbereich suchen, nicht auf der ganzen Seite.**
  Ohne Obergrenze zählt jeder Seitentext als Kandidat; in S004 lag der
  Watermark `PREPRINT` 4,83 pt von der Gruppenmitte `Message Source`
  entfernt und wurde als zweites Label akzeptiert. Die Tabellen-Caption ist
  die Grenze; ohne Caption gilt ein begrenztes Band über der Armlabel-Zeile.
  Die frühere y-Fensterung war eine stille S004-Annahme.
- **Goldabgleich nur gegen gedruckte Rohwerte, Faktoridentität suchen statt
  annehmen.** Verglichen wird M/SD als Text, wie gedruckt. Welche
  Faktorgruppe das Goldpaar trägt, wird gesucht (eindeutig oder kein
  Treffer) - nie aus der Spaltenreihenfolge geschlossen.
- **Dubletten in der Quelle prüfen, bevor Zellzahlen als Gewinn zählen.**
  In S004 ist Table 3 eine wertegleiche Kopie von Table 2 (88/88 Zellen).
  176 Zellen sind dort 88 distinkte Zellen in 22 Zeilen; doppelte Tabellen
  dürfen die Coverage nicht künstlich erhöhen.
- **Diagnose und produktive Parseränderung strikt trennen.** Erst lesend
  messen und belegen, dann (mit Freigabe) aktivieren. Prototypen bleiben
  deaktiviert, bis die Validierung vorliegt.
- **Stichproben vor der Prüfung festlegen, nicht danach.** Auswahlkriterien,
  Seed und Rahmen gehören in einen eigenen Commit, bevor ein Wert gelesen
  wird. Keine Auswahl über bereits bekannte Treffer.
- **Zellzahlen und Zeilenzahlen getrennt ausweisen.** 176 Zellen können 22
  Zeilen mit je vier Armen sein; wer Zellen als Zeilen zählt, überschätzt die
  Unabhängigkeit der Beobachtungen.

## Qualitätsregeln

- Keine erfundenen Werte. Jede Zahl im Bericht muss aus DB, Log oder einer
  nachrechenbaren Quelle stammen; Schätzungen werden als solche markiert.
- Diagnosen zuerst read-only und auf DB-Kopien, nie auf laufenden Datenbanken.
- Jeder Arbeitsschritt hinterlässt ein Artefakt (Skript, JSON, Markdown) und
  einen Commit.

## Am Ende jeder Antwort

- Eine kurze, konkrete **Empfehlung für den nächsten Schritt** mit Begründung
  (was bringt den größten Hebel, was kostet Zeit/Guthaben, was ist riskant).
