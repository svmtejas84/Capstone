"""Geometry and bounded-request checks independent of weather acquisition."""
import importlib.util
import math
import unittest
from pathlib import Path


def module(name):
    path = Path(__file__).resolve().parents[1] / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


class D4WeatherTests(unittest.TestCase):
    def test_wind_bearings_and_calm(self):
        weather = module("d4_weather_math")
        self.assertEqual(weather.wind_from_uv(0, -2), (2.0, 0.0, 180.0))
        self.assertEqual(weather.wind_from_uv(3, 0), (3.0, 270.0, 90.0))
        self.assertEqual(weather.wind_from_uv(0, 0), (0.0, None, None))

    def test_relative_humidity_no_clipping(self):
        weather = module("d4_weather_math")
        self.assertAlmostEqual(weather.relative_humidity_from_kelvin(293.15, 293.15), 100.0)
        self.assertLess(weather.relative_humidity_from_kelvin(293.15, 283.15), 100.0)
        self.assertRaises(ValueError, weather.relative_humidity_from_kelvin, -1, 280)

    def test_request_bounds_and_leap_year(self):
        plan = module("d4_era5_plan")
        count, (south, north, west, east) = plan.station_bounds()
        self.assertEqual(count, 158)
        self.assertLessEqual(plan.AREA[2], south)
        self.assertGreaterEqual(plan.AREA[0], north)
        self.assertLessEqual(plan.AREA[1], west)
        self.assertGreaterEqual(plan.AREA[3], east)
        self.assertEqual(len(plan.request(2024, 2)["day"]), 29)
        self.assertEqual(len(plan.request(2023, 2)["day"]), 28)
        self.assertEqual(plan.estimated_bytes()["hours"], 35064)

    def test_mask_gap_count(self):
        coverage = module("d4_existing_coverage")
        self.assertEqual(coverage.longest_false_run([True, False, False, True, False]), 2)
        self.assertEqual(coverage.longest_false_run([False] * 24), 24)
        self.assertEqual(len(coverage.primary_codes()), 25)


if __name__ == "__main__":
    unittest.main()
