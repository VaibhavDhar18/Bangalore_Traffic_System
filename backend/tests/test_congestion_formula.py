"""Run from backend/:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils.congestion_formula import ROADS, estimate  # noqa: E402


class CongestionFormula(unittest.TestCase):
    def test_no_vehicles_no_change(self):
        r = estimate("Outer Ring Road", 0)
        self.assertEqual(r["congestion_reduction"], 0)
        self.assertEqual(r["buses_added"], 0)

    def test_more_vehicles_more_reduction(self):
        values = [estimate("Outer Ring Road", v)["congestion_reduction"] for v in (25, 100, 200, 500, 1000, 3000)]
        self.assertEqual(values, sorted(values))
        self.assertLess(values[0], values[-1])

    def test_reduction_stays_within_0_and_100(self):
        for road in ROADS:
            for v in (1, 50, 500, 5000, 100000):
                r = estimate(road, v)
                self.assertGreaterEqual(r["congestion_reduction"], 0)
                self.assertLessEqual(r["congestion_reduction"], 100)
                self.assertLessEqual(r["travel_time_reduction"], r["congestion_reduction"])

    def test_buses_take_road_space(self):
        r = estimate("Outer Ring Road", 200)
        # 200 cars x 1.5 people / 60 per bus = 5 buses of 3 PCU each
        self.assertEqual(r["buses_added"], 5)
        self.assertEqual(r["pcu_removed"], 185.0)

    def test_same_vehicles_matter_more_on_a_smaller_road(self):
        # Equal congestion, fewer lanes -> each vehicle is a bigger share of traffic
        wide = estimate("Hosur Road", 300)["congestion_reduction"]           # 6 lanes, 0.88
        narrow = estimate("Bannerghatta Road", 300)["congestion_reduction"]  # 4 lanes, 0.87
        self.assertGreater(narrow, wide)

    def test_road_name_is_case_insensitive_and_unknown_roads_work(self):
        self.assertEqual(estimate("outer ring road", 200)["road"], "Outer Ring Road")
        self.assertGreater(estimate("Some New Road", 200)["congestion_reduction"], 0)

    def test_negative_vehicles_rejected(self):
        with self.assertRaises(ValueError):
            estimate("Outer Ring Road", -1)


if __name__ == "__main__":
    unittest.main()
