"""Tests for the cost maths. No network needed.

    python -m unittest -v test_commute
"""

import unittest

from commute import cost_for, litres_for, load_prices, parse_point


class LitresTests(unittest.TestCase):
    def test_hundred_km(self):
        self.assertAlmostEqual(litres_for(100, 7.5), 7.5)

    def test_half(self):
        self.assertAlmostEqual(litres_for(50, 8), 4.0)

    def test_zero_distance(self):
        self.assertAlmostEqual(litres_for(0, 8), 0.0)

    def test_negative_distance_is_rejected(self):
        with self.assertRaises(ValueError):
            litres_for(-5, 8)

    def test_zero_consumption_is_rejected(self):
        with self.assertRaises(ValueError):
            litres_for(10, 0)


class CostTests(unittest.TestCase):
    def test_cost_of_a_known_trip(self):
        # 100 km at 7.5 L/100km is 7.5 litres, at 24.50 EGP is 183.75
        self.assertAlmostEqual(cost_for(100, 7.5, 24.50), 183.75)

    def test_price_table_matches_the_cited_prices(self):
        fuels = load_prices()["fuels"]
        self.assertAlmostEqual(fuels["92"]["price_per_litre"], 24.50)
        self.assertAlmostEqual(fuels["95"]["price_per_litre"], 26.50)
        self.assertAlmostEqual(fuels["80"]["price_per_litre"], 22.75)
        self.assertAlmostEqual(fuels["diesel"]["price_per_litre"], 22.50)


class PointTests(unittest.TestCase):
    def test_parses_a_pair(self):
        self.assertEqual(parse_point("29.31,30.84"), (29.31, 30.84))

    def test_rejects_one_number(self):
        with self.assertRaises(ValueError):
            parse_point("29.31")

    def test_rejects_words(self):
        with self.assertRaises(ValueError):
            parse_point("fayoum,cairo")

    def test_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            parse_point("129.31,30.84")


if __name__ == "__main__":
    unittest.main()
