"""Tests fuer die deterministische Skalenkonvertierung nach Hedges' g.

Kein Modell, kein Netz: jede Umrechnung wird gegen einen nachrechenbaren
Wert geprueft. Die Referenzwerte sind die publizierten Effekte der
Meta-Analyse arXiv 2512.01431 (Autorentabelle `effects_raw.csv`, fertige
g-Werte in `daten/effect_size_reconstruction.json`). Wer eine Formel
aendert, faellt hier auf - und nicht erst im Pool.
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

from research_agent.meta import convert
from research_agent.meta.pooling import SCALE_G, SCALE_LOG, standardize

ROOT = Path(__file__).resolve().parents[2]
REKONSTRUKTION = (ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
                  / "daten" / "effect_size_reconstruction.json")

# Autorenwerte (volle Genauigkeit) - dieselben Zahlen wie in der
# Rekonstruktionsdatei, damit der Test auch ohne Datensatz laeuft.
AUTOREN_G = {
    ("S002", "R001"): 0.017609809163891731,
    ("S002", "R002"): -0.070266977877188011,
    ("S003", "R001"): 0.32690159203102542,
    ("S003", "R002"): 0.10890511714304750,
    ("S004", "R001"): -0.070310521758712302,
    ("S004", "R002"): -0.035621767499459223,
    ("S005", "R001"): -0.13135941250354030,
    ("S007", "R001"): 0.022318182339680710,
    ("S007", "R002"): -0.052794343141542209,
}


# Die Autorentabelle druckt M/SD mit zwei Nachkommastellen; ihr g stammt aus
# den ungerundeten Zwischenwerten. Gegen die Gedruckten ist deshalb 1e-6 die
# richtige Toleranz (gemessene groesste Abweichung: 1,8e-8), nicht 1e-9.
TOLERANZ = 1e-6


def _zeile(**felder) -> dict:
    """Eine gespeicherte Effektzeile mit gueltigem Beleg (Span 0)."""
    row = {"quote_start": 0, "quote_end": 1, "quote": "x",
           "disputed": 0, "rejection_reason": "", "ci_level": 0.95}
    row.update(felder)
    return row


class HedgesJTest(unittest.TestCase):
    def test_rechenweg(self):
        # J = 1 - 3/(4 df - 1)
        self.assertAlmostEqual(convert.hedges_j(10), 1 - 3 / 39, places=12)
        self.assertAlmostEqual(convert.hedges_j(346), 1 - 3 / 1383, places=12)

    def test_ungueltiges_df_liefert_nichts(self):
        self.assertIsNone(convert.hedges_j(0))
        self.assertIsNone(convert.hedges_j(-5))
        self.assertIsNone(convert.hedges_j(float("nan")))


class MittelwerteTest(unittest.TestCase):
    """Zwei Arme mit M/SD/n - der Weg der Autoren (metafor SMD)."""

    def test_s004_policy_support(self):
        c = convert.g_from_means(4.17, 0.62, 174, 4.21, 0.51, 174)
        self.assertTrue(c)
        self.assertAlmostEqual(c.g, AUTOREN_G[("S004", "R001")], delta=TOLERANZ)
        self.assertEqual(c.method, convert.METHOD_MEANS)

    def test_s004_behavioral_intention(self):
        c = convert.g_from_means(3.85, 0.87, 193, 3.88, 0.81, 193)
        self.assertAlmostEqual(c.g, AUTOREN_G[("S004", "R002")], delta=TOLERANZ)

    def test_s005_propaganda_skala(self):
        c = convert.g_from_means(51.72, 30.75, 1395, 55.63, 29.24, 2721)
        self.assertAlmostEqual(c.g, AUTOREN_G[("S005", "R001")], delta=TOLERANZ)

    def test_varianz_folgt_der_formel(self):
        c = convert.g_from_means(4.17, 0.62, 174, 4.21, 0.51, 174)
        sd_pooled = math.sqrt((173 * 0.62 ** 2 + 173 * 0.51 ** 2) / 346)
        d = (4.17 - 4.21) / sd_pooled
        j = convert.hedges_j(346)
        v_d = 348 / (174 * 174) + d * d / (2 * 348)
        self.assertAlmostEqual(c.g, j * d, places=12)
        self.assertAlmostEqual(c.se, math.sqrt(j * j * v_d), places=12)

    def test_fehlende_streuung_wird_nicht_geschaetzt(self):
        c = convert.g_from_means(4.17, 0.0, 174, 4.21, 0.51, 174)
        self.assertIsNone(c.g)
        self.assertIn("Streuung", c.note)


class DifferenzTest(unittest.TestCase):
    """Regressionskoeffizient / Mittelwertsdifferenz + SE -> t -> g."""

    def test_s002_zwei_berichte(self):
        c1 = convert.g_from_difference(0.014, 0.027, 2600, 1300)
        self.assertAlmostEqual(c1.g, AUTOREN_G[("S002", "R001")], delta=TOLERANZ)
        c2 = convert.g_from_difference(-0.059, 0.025, 2235, 2276)
        self.assertAlmostEqual(c2.g, AUTOREN_G[("S002", "R002")], delta=TOLERANZ)

    def test_s007_zwei_berichte(self):
        c1 = convert.g_from_difference(0.26, 0.95, 300, 300)
        self.assertAlmostEqual(c1.g, AUTOREN_G[("S007", "R001")], delta=TOLERANZ)
        c2 = convert.g_from_difference(-0.52, 0.62, 504, 504)
        self.assertAlmostEqual(c2.g, AUTOREN_G[("S007", "R002")], delta=TOLERANZ)

    def test_ohne_fallzahl_keine_konvertierung(self):
        c = convert.g_from_difference(0.26, 0.95, None, None)
        self.assertIsNone(c.g)
        self.assertIn("Fallzahl", c.note)


class OddsRatioTest(unittest.TestCase):
    """OR + Intervall -> ln(OR) -> d -> g (Hasselblad & Hedges)."""

    def test_s003_zwei_vergleiche(self):
        c1 = convert.g_from_or(1.812, 1.26, 2.607, n1=150, n2=150)
        self.assertAlmostEqual(c1.g, AUTOREN_G[("S003", "R001")], delta=TOLERANZ)
        c2 = convert.g_from_or(1.219, 0.838, 1.773, n1=150, n2=150)
        self.assertAlmostEqual(c2.g, AUTOREN_G[("S003", "R002")], delta=TOLERANZ)

    def test_konstante_ist_sqrt3_durch_pi(self):
        c = convert.g_from_or(2.0, 1.2, 3.3)
        d = math.log(2.0) * math.sqrt(3) / math.pi
        self.assertAlmostEqual(c.g, d, places=12)
        self.assertIn("ohne J-Korrektur", c.note)

    def test_konfidenzniveau_wirkt(self):
        eng = convert.g_from_or(1.3, 1.1, 1.5, ci_level=0.95)
        weit = convert.g_from_or(1.3, 1.1, 1.5, ci_level=0.90)
        self.assertGreater(weit.se, eng.se)

    def test_ohne_praezision_keine_konvertierung(self):
        c = convert.g_from_or(1.8)
        self.assertIsNone(c.g)
        self.assertIn("Intervall", c.note)

    def test_se_ln_or_als_ersatz(self):
        c = convert.g_from_or(1.812, se_log_or=0.185, n1=150, n2=150)
        self.assertTrue(c)


class CohenDTest(unittest.TestCase):
    def test_j_korrektur_mit_fallzahl(self):
        c = convert.g_from_d(-0.070311, 174, 174)
        self.assertAlmostEqual(c.g, -0.070311 * convert.hedges_j(346), places=12)

    def test_ohne_n_kein_standardfehler(self):
        c = convert.g_from_d(0.4)
        self.assertIsNone(c.se)
        self.assertIn("Fallzahl", c.note)


class KorrelationTest(unittest.TestCase):
    def test_r_nach_g(self):
        c = convert.g_from_r(0.5, 100)
        d = 2 * 0.5 / math.sqrt(1 - 0.25)
        j = convert.hedges_j(98)
        self.assertAlmostEqual(c.g, j * d, places=12)
        var_d = 4 * ((1 - 0.25) ** 2 / 99) / ((1 - 0.25) ** 3)
        self.assertAlmostEqual(c.se, math.sqrt(j * j * var_d), places=12)

    def test_r_ausserhalb_bereich(self):
        self.assertIsNone(convert.g_from_r(1.0, 50).g)
        self.assertIsNone(convert.g_from_r(0.5, 1).g)


class ZweiMalZweiTest(unittest.TestCase):
    def test_log_or_ohne_nullzelle(self):
        log_or, var, note = convert.log_or_from_2x2(10, 50, 20, 50)
        self.assertAlmostEqual(log_or, math.log((10 * 30) / (40 * 20)), places=12)
        self.assertEqual(note, "")
        self.assertAlmostEqual(var, 1 / 10 + 1 / 40 + 1 / 20 + 1 / 30, places=12)

    def test_nullzelle_bekommt_haldane_korrektur(self):
        log_or, var, note = convert.log_or_from_2x2(0, 50, 10, 50)
        self.assertIsNotNone(log_or)
        self.assertIn("Haldane", note)
        self.assertGreater(var, 0)

    def test_nullzelle_ohne_korrektur_wird_abgelehnt(self):
        log_or, var, note = convert.log_or_from_2x2(0, 50, 10, 50, correct=False)
        self.assertIsNone(log_or)
        self.assertIn("undefiniert", note)

    def test_unplausible_zellen(self):
        log_or, _, note = convert.log_or_from_2x2(60, 50, 10, 50)
        self.assertIsNone(log_or)
        self.assertIn("unplausibel", note)


class StandardizeIntegrationTest(unittest.TestCase):
    """Die Konvertierung greift nur, wenn die Zutaten in der Zeile stehen."""

    def test_beta_mit_fallzahl_wird_g(self):
        est, se, scale, reason = standardize(_zeile(
            effect_type="beta", effect=-0.059, se=0.025,
            n_treatment=2235, n_control=2276))
        self.assertEqual((scale, reason), (SCALE_G, ""))
        self.assertAlmostEqual(est, AUTOREN_G[("S002", "R002")], delta=TOLERANZ)
        self.assertGreater(se, 0)

    def test_beta_ohne_fallzahl_bleibt_rohskala(self):
        # Bestehendes Verhalten: ohne n gibt es keine Rechenregel, also keine
        # stille Konvertierung.
        _, _, scale, _ = standardize(_zeile(effect_type="beta", effect=1.2, se=0.05))
        self.assertEqual(scale, "raw:beta")

    def test_or_mit_fallzahl_wird_g_ohne_bleibt_log(self):
        _, _, scale, _ = standardize(_zeile(
            effect_type="or", effect=1.812, ci_low=1.26, ci_high=2.607,
            n_treatment=150, n_control=150))
        self.assertEqual(scale, SCALE_G)
        _, _, scale, _ = standardize(_zeile(
            effect_type="or", effect=1.30, ci_low=1.10, ci_high=1.50))
        self.assertEqual(scale, SCALE_LOG)

    def test_d_mit_fallzahl_bekommt_j(self):
        est, se, scale, _ = standardize(_zeile(
            effect_type="d", effect=-0.5, se=0.1, n_treatment=50, n_control=50))
        self.assertEqual(scale, SCALE_G)
        j = convert.hedges_j(98)
        self.assertAlmostEqual(est, j * -0.5, places=12)
        self.assertAlmostEqual(se, j * 0.1, places=12)

    def test_zwei_mal_zwei_aus_ereignissen(self):
        est, se, scale, _ = standardize(_zeile(
            effect_type="or", effect=1.0, events=10, events_control=20,
            n_treatment=50, n_control=50))
        self.assertEqual(scale, SCALE_G)
        self.assertLess(est, 0)      # 10/50 gegen 20/50
        self.assertGreater(se, 0)

    def test_berichtetes_smd_bleibt_unveraendert(self):
        est, se, scale, _ = standardize(_zeile(
            effect_type="smd", effect=-0.4, se=0.1))
        self.assertEqual((est, se, scale), (-0.4, 0.1, SCALE_G))

    def test_beleg_gate_gilt_weiterhin(self):
        _, _, scale, reason = standardize(_zeile(
            effect_type="beta", effect=-0.059, se=0.025,
            n_treatment=2235, n_control=2276, quote_start=-1))
        self.assertEqual(scale, "")
        self.assertIn("Beleg", reason)


class ReferenzdateiTest(unittest.TestCase):
    """Die Literale im Test muessen zur Rekonstruktionsdatei passen."""

    @unittest.skipUnless(REKONSTRUKTION.exists(), "Referenzdatensatz fehlt")
    def test_literale_stimmen_mit_der_datei(self):
        daten = json.loads(REKONSTRUKTION.read_text(encoding="utf-8"))
        datei = {(e["Study_ID"], e["Report_ID"]): e["autoren_g"]
                 for e in daten.get("effekte") or []}
        for schluessel, wert in AUTOREN_G.items():
            self.assertIn(schluessel, datei)
            self.assertAlmostEqual(datei[schluessel], wert, places=12,
                                   msg=str(schluessel))

    @unittest.skipUnless(REKONSTRUKTION.exists(), "Referenzdatensatz fehlt")
    def test_konvertierung_trifft_die_datei_unter_1e_6(self):
        """Die acht konvertierbaren Effekte gegen die Autorenwerte."""
        daten = json.loads(REKONSTRUKTION.read_text(encoding="utf-8"))
        werte = {(e["Study_ID"], e["Report_ID"]): e["autoren_g"]
                 for e in daten.get("effekte") or []}
        umrechnungen = {
            ("S002", "R001"): convert.g_from_difference(0.014, 0.027, 2600, 1300),
            ("S002", "R002"): convert.g_from_difference(-0.059, 0.025, 2235, 2276),
            ("S003", "R001"): convert.g_from_or(1.812, 1.26, 2.607, n1=150, n2=150),
            ("S003", "R002"): convert.g_from_or(1.219, 0.838, 1.773, n1=150, n2=150),
            ("S004", "R001"): convert.g_from_means(4.17, 0.62, 174, 4.21, 0.51, 174),
            ("S004", "R002"): convert.g_from_means(3.85, 0.87, 193, 3.88, 0.81, 193),
            ("S005", "R001"): convert.g_from_means(51.72, 30.75, 1395, 55.63, 29.24, 2721),
            ("S007", "R001"): convert.g_from_difference(0.26, 0.95, 300, 300),
            ("S007", "R002"): convert.g_from_difference(-0.52, 0.62, 504, 504),
        }
        for schluessel, conv in umrechnungen.items():
            self.assertIsNotNone(conv.g, str(schluessel))
            self.assertLess(abs(conv.g - werte[schluessel]), 1e-6,
                            "%s: %r vs %r" % (schluessel, conv.g, werte[schluessel]))


if __name__ == "__main__":
    unittest.main()
