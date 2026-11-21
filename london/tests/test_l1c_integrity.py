import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from l1c_integrity import (corrected_cone_active, initial_bearing, laqn_hour_end,
                           permissible_forecast, permissible_observation, wind_bearings_from_uv)

U = timezone.utc


class L1CIntegrityTests(unittest.TestCase):
    def test_laqn_label_is_interval_start(self):
        start = datetime(2024, 1, 1, 12, tzinfo=U)
        self.assertEqual(laqn_hour_end(start), datetime(2024, 1, 1, 13, tzinfo=U))
        self.assertFalse(permissible_observation(start, None, datetime(2024, 1, 1, 15, tzinfo=U)))
        self.assertFalse(permissible_observation(start, datetime(2024, 1, 1, 12, 30, tzinfo=U), datetime(2024, 1, 1, 14, tzinfo=U)))
        self.assertFalse(permissible_observation(start, datetime(2024, 1, 1, 13, 5, tzinfo=U), datetime(2024, 1, 1, 13, tzinfo=U)))
        self.assertTrue(permissible_observation(start, datetime(2024, 1, 1, 13, 5, tzinfo=U), datetime(2024, 1, 1, 14, tzinfo=U)))

    def test_issued_is_not_published(self):
        issue = datetime(2024, 1, 1, 0, tzinfo=U)
        self.assertFalse(permissible_forecast(issue, None, issue + timedelta(hours=8)))
        self.assertFalse(permissible_forecast(issue, issue + timedelta(hours=6), issue + timedelta(hours=5)))
        self.assertTrue(permissible_forecast(issue, issue + timedelta(hours=6), issue + timedelta(hours=7)))

    def test_wind_uv_and_true_bearing(self):
        self.assertEqual(wind_bearings_from_uv(1, 0), (270.0, 90.0))
        self.assertEqual(wind_bearings_from_uv(0, -1), (0.0, 180.0))
        self.assertEqual(wind_bearings_from_uv(0, 0), (None, None))
        self.assertAlmostEqual(initial_bearing(51.5, -0.1, 51.5, 0), 89.96, places=0)
        self.assertTrue(corrected_cone_active(90, 270))
        self.assertTrue(corrected_cone_active(127.5, 270))
        self.assertFalse(corrected_cone_active(128, 270))
        self.assertFalse(corrected_cone_active(90, None))

    def test_utc_required(self):
        with self.assertRaises(ValueError):
            laqn_hour_end(datetime(2024, 1, 1, 0))


if __name__ == "__main__":
    unittest.main()
