import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import l1a_diagnostics as l1a


class L1ADiagnosticTests(unittest.TestCase):
    def test_distance_symmetry_and_zero(self):
        self.assertEqual(l1a.great_circle_km(51.5, -0.1, 51.5, -0.1), 0.0)
        a = l1a.great_circle_km(51.5, -0.1, 51.6, 0.1)
        b = l1a.great_circle_km(51.6, 0.1, 51.5, -0.1)
        self.assertAlmostEqual(a, b, places=12)

    def test_concurrency_counts_exact_coordinate_once_and_ratified_policy(self):
        frame = pd.DataFrame({
            "coordinate_group": ["A", "A", "B"],
            "utc_timestamp": pd.to_datetime(["2020-01-01T00:00Z", "2020-01-01T00:00Z", "2020-01-01T01:00Z"]),
            "qa_status": ["R", "P", "R"],
        })
        base = int(pd.Timestamp("2020-01-01T00:00Z").value // 3_600_000_000_000)
        combined = l1a.concurrent_counts(2, base, frame)
        ratified = l1a.concurrent_counts(2, base, frame, ratified_only=True)
        self.assertEqual(combined.tolist(), [1, 1])
        self.assertEqual(ratified.tolist(), [1, 1])

    def test_joint_feature_mask_uses_intersection_and_site_filter(self):
        a = pd.MultiIndex.from_tuples([("S1", 1), ("S1", 2), ("S2", 1)])
        b = pd.MultiIndex.from_tuples([("S1", 2), ("S2", 1)])
        masks = {"a": {"R": a}, "b": {"R": b}}
        result = l1a.intersect_feature_masks(masks, ["a", "b"], "R", {"S1"})
        self.assertEqual(list(result), [("S1", 2)])

    def test_expanded_screen_preserves_l0c_tiers_and_unknown_candidate(self):
        inventory = l1a.read_csv(l1a.OUT / "pm25_network_inventory.csv")
        l0c = l1a.read_csv(l1a.L0C / "station_eligibility_l0c.csv")
        evidence = l1a.read_csv(l1a.L0C / "measurement_evidence_register.csv")
        self.assertEqual(int(evidence.tier_proposed.eq("A").sum()), 0)
        self.assertEqual(int(evidence.tier_proposed.eq("B").sum()), 27)
        self.assertEqual(int(evidence.tier_proposed.eq("C").sum()), 8)
        self.assertEqual(int(l0c.tier_A_plus_B_ratified_coverage_pass.eq("YES").sum()), 25)
        self.assertEqual(int(l0c.tier_A_plus_B_combined_coverage_pass.eq("YES").sum()), 27)
        self.assertEqual(int(inventory.ratified_17520_screen_2022_2025.eq("YES").sum()), 31)
        self.assertEqual(int(inventory.combined_17520_screen_2022_2025.eq("YES").sum()), 36)
        self.assertEqual(int(inventory[inventory.site_code.isin(set(l0c.site_code))].combined_17520_screen_2022_2025.eq("YES").sum()), 35)
        extra = inventory[inventory.combined_17520_screen_2022_2025.eq("YES") & inventory.tier.eq("UNKNOWN_NOT_ASSESSED_OUTSIDE_L0C")]
        self.assertEqual(extra.site_code.tolist(), ["KC1"])


if __name__ == "__main__":
    unittest.main()
