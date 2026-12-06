"""Source site codes remain distinct while co-location is flagged."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "historical_identity.py"
SPEC = importlib.util.spec_from_file_location("historical_identity", SCRIPT)
identity = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(identity)


class IdentityTests(unittest.TestCase):
    def test_same_coordinates_flagged_without_canonical_merge(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            fields = ["site_code", "site_name", "latitude", "longitude", "site_opened", "site_closed", "site_type"]
            with (out / "station_species_form_inventory.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows([{"site_code": "A1", "site_name": "Example A", "latitude": "51.5", "longitude": "-0.1",
                             "site_opened": "2016-01-01", "site_closed": "", "site_type": "Roadside"},
                            {"site_code": "A2", "site_name": "Example B", "latitude": "51.5", "longitude": "-0.1",
                             "site_opened": "2018-01-01", "site_closed": "", "site_type": "Roadside"}])
            old = identity.OUT
            try:
                identity.OUT = out
                identity.run()
            finally:
                identity.OUT = old
            with (out / "station_identity_candidates.csv").open() as f:
                pairs = list(csv.DictReader(f))
            self.assertEqual(len(pairs), 1)
            self.assertEqual((pairs[0]["site_code_a"], pairs[0]["site_code_b"]), ("A1", "A2"))
            self.assertEqual(pairs[0]["identical_reported_coordinates"], "True")
            self.assertEqual(pairs[0]["metadata_operating_intervals_overlap_2016_2025"], "True")


if __name__ == "__main__":
    unittest.main()
