"""Skalennormalisierung: Prozent-OR und Prozentpunkte, deterministisch.

Der Fall, der das Modul erzwungen hat: S003 berichtet "+81.2 %" als
Odds-Veraenderung, die Zeile trug 0.812, und die Konversion machte daraus
g = -0.1148 - ein fuer OR > 1 unmoeglicher Wert.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from research_agent.meta.scales import normalize, percent_odds

S003_QUOTE = ("We estimate that the odds of greater agreement with opponents "
              "is +81.2% (95% confidence interval ...)")


class TestPercentOdds(unittest.TestCase):
    def test_percent_is_found_with_its_wording(self):
        self.assertEqual(percent_odds(S003_QUOTE), (81.2, "+81.2"))
        self.assertIsNone(percent_odds("The mean rose by 81.2 % across groups."))

    def test_proportion_is_lifted_to_the_odds_ratio(self):
        norm = normalize("or", 0.812, S003_QUOTE)
        self.assertIsNotNone(norm)
        self.assertAlmostEqual(norm.effect, 1.812, places=6)
        self.assertEqual(norm.effect_type, "or")
        self.assertEqual(norm.raw_unit, "percent_odds_change")
        self.assertEqual(norm.transformation, "OR=1+p/100")
        self.assertEqual(norm.raw_value, "+81.2")

    def test_percent_without_division_is_also_lifted(self):
        norm = normalize("or", 81.2, S003_QUOTE)
        self.assertIsNotNone(norm)
        self.assertAlmostEqual(norm.effect, 1.812, places=6)

    def test_already_correct_odds_ratio_is_left_alone(self):
        self.assertIsNone(normalize("or", 1.812, S003_QUOTE))

    def test_quote_without_odds_wording_is_not_transformed(self):
        quote = "For the Human-AI (+21.9%, 95% CI [-16.2%, +77.3%], P = 0.30)"
        self.assertIsNone(normalize("or", 0.219, quote))

    def test_value_that_matches_neither_reading_is_left_alone(self):
        self.assertIsNone(normalize("or", 0.5, S003_QUOTE))


class TestPercentagePoints(unittest.TestCase):
    def test_percentage_points_stay_absolute(self):
        norm = normalize("mean_diff", 2.9,
                         "the difference was 2.9 percentage points (95% CI ...)")
        self.assertIsNotNone(norm)
        self.assertAlmostEqual(norm.effect, 2.9)
        self.assertEqual(norm.raw_unit, "percentage_points")
        self.assertEqual(norm.transformation, "identity")

    def test_plain_mean_difference_is_not_touched(self):
        self.assertIsNone(normalize("mean_diff", 7.61,
                                    "This 7.61% difference is significant"))


if __name__ == "__main__":
    unittest.main()
