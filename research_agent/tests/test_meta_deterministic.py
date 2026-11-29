"""Tests fuer die deterministische Lesung (Phase 5, ohne Modell und Netz).

Geprueft wird, was das Modul behauptet:
* eine Regressionstabelle mit benannten Spalten wird gelesen,
* eine Tabelle ohne Spaltenkopf (Klammernform) wird NICHT gelesen,
* Armwerte kommen als Paar, der Effekt bleibt leer ohne Fallzahl,
* die neuen Felder sind additiv (alte Zeilen bleiben gueltig),
* die DB-Migration legt die Spalten an und gibt sie zurueck.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research_agent.database import Database
from research_agent.meta.deterministic import (arm_zeilen, regression_zeilen,
                                               rows_for_document)
from research_agent.models import StudyEffect

ROOT = Path(__file__).resolve().parents[2]
S002 = ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S002.txt"
S004 = ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf"

KOPF = """
Table A.11: Study 2, Pooling Across Issues

        Category    Chatbot vs. Human Coefficient  SE        p-value

        Binary DVs  -0.001                         0.010     0.896
        Scale DVs   -0.059                         0.025     0.018
"""

KLAMMER = """
Table A.5: Study 1 Treatment Effects by Outcome

Outcome                     Chatbot vs. Placebo  Human vs. Placebo   Chatbot vs. Human p-value

outcome_college_tuition      0.155 (0.013)        0.157 (0.015)       0.899
"""


class RegressionstabelleTest(unittest.TestCase):
    def test_benannte_spalten_werden_gelesen(self):
        rows = regression_zeilen(KOPF, "S002", "t1")
        self.assertEqual([r.outcome for r in rows], ["Binary DVs", "Scale DVs"])
        self.assertAlmostEqual(rows[1].effect, -0.059)
        self.assertAlmostEqual(rows[1].se, 0.025)
        self.assertEqual(rows[1].effect_type, "beta")
        self.assertEqual(rows[1].extraction_kind, "deterministic")
        self.assertEqual(rows[1].confidence, "exact")

    def test_kaputte_tabelle_ohne_kopf_bleibt_ungelesen(self):
        self.assertEqual(regression_zeilen(KLAMMER, "S001", "t"), [])

    def test_beleg_und_caption_bleiben_anhaengen(self):
        rows = regression_zeilen(KOPF, "S002", "t1")
        self.assertIn("Scale DVs", rows[1].quote)
        self.assertIn("Table A.11", rows[1].section)
        self.assertGreaterEqual(rows[1].quote_start, 0)
        self.assertGreater(rows[1].quote_end, rows[1].quote_start)

    def test_standardfehler_null_wird_verworfen(self):
        text = ("Table X: y\n\n Category  Coefficient  SE  p-value\n\n"
                " A  0.5  0.0  0.4\n")
        self.assertEqual(regression_zeilen(text, "S", "t"), [])


class ArmTest(unittest.TestCase):
    def test_arm_paar_ohne_fallzahl_hat_keinen_effekt(self):
        from research_agent.meta import deterministic

        original = deterministic._arm_zellen
        try:
            class Zelle:
                def __init__(self, zeile, faktor, level, m, sd):
                    self.zeile, self.faktor, self.level = zeile, faktor, level
                    self.mittelwert, self.streuung = m, sd
            deterministic._arm_zellen = lambda pfad: [
                Zelle("Policy Support", "Message Source", "AI", "4.17", "0.62"),
                Zelle("Policy Support", "Message Source", "Human", "4.21", "0.51"),
            ]
            rows = arm_zeilen("x.pdf", "S004", "t")
        finally:
            deterministic._arm_zellen = original

        self.assertEqual(len(rows), 1)
        zeile = rows[0]
        self.assertIsNone(zeile.effect)
        self.assertIsNone(zeile.se)
        self.assertAlmostEqual(zeile.arm1_mean, 4.17)
        self.assertEqual(zeile.arm1_label, "AI")
        self.assertAlmostEqual(zeile.arm2_sd, 0.51)
        self.assertEqual(zeile.confidence, "uncertain")
        self.assertIn("Fallzahl", zeile.rejection_reason)

    def test_einseitiger_arm_erzeugt_keine_zeile(self):
        from research_agent.meta import deterministic

        original = deterministic._arm_zellen
        try:
            class Zelle:
                def __init__(self, level):
                    self.zeile, self.faktor, self.level = "X", "F", level
                    self.mittelwert, self.streuung = "1.0", "0.5"
            deterministic._arm_zellen = lambda pfad: [Zelle("AI")]
            rows = arm_zeilen("x.pdf", "S", "t")
        finally:
            deterministic._arm_zellen = original
        self.assertEqual(rows, [])

    @unittest.skipUnless(S004.exists(), "S004.pdf nicht vorhanden")
    def test_s004_arme_am_echten_pdf(self):
        rows = arm_zeilen(str(S004), "S004", "t")
        self.assertGreaterEqual(len(rows), 20)
        treffer = [r for r in rows if r.outcome == "Policy Support"]
        werte = {(r.arm1_mean, r.arm1_sd, r.arm2_mean, r.arm2_sd) for r in treffer}
        self.assertIn((4.17, 0.62, 4.21, 0.51), werte)
        self.assertTrue(all(r.effect is None for r in rows))


class SchemaTest(unittest.TestCase):
    def test_alte_zeile_bleibt_gueltig(self):
        zeile = StudyEffect(source_id="s", outcome="x", effect=0.2, se=0.1)
        self.assertEqual(zeile.extraction_kind, "llm")
        self.assertEqual(zeile.confidence, "")
        self.assertIsNone(zeile.arm1_mean)
        self.assertIn("arm1_sd", zeile.to_dict())

    def test_migration_und_rueckgabe(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "t.db"))
            zeile = StudyEffect(source_id="S1", outcome="Policy Support",
                                arm1_label="AI", arm1_mean=4.17, arm1_sd=0.62,
                                arm2_label="Human", arm2_mean=4.21,
                                arm2_sd=0.51, extraction_kind="deterministic",
                                confidence="uncertain")
            db.save_study_effects([zeile.to_dict()])
            rows = db.get_study_effects(source_id="S1")
            self.assertEqual(len(rows), 1)
            self.assertAlmostEqual(rows[0]["arm1_mean"], 4.17)
            self.assertEqual(rows[0]["extraction_kind"], "deterministic")

    @unittest.skipUnless(S002.exists(), "S002.txt nicht vorhanden")
    def test_s002_scale_dvs_am_echten_text(self):
        text = S002.read_text(encoding="utf-8", errors="replace")
        rows = regression_zeilen(text, "S002", "t")
        werte = [(r.effect, r.se) for r in rows]
        self.assertIn((-0.059, 0.025), werte)

    def test_rows_for_document_ohne_pdf_liest_nur_text(self):
        rows = rows_for_document("", KOPF, "S", "t")
        self.assertEqual(len(rows), 2)
