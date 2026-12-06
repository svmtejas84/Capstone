"""Observation-mask intersections keep species codes and QA policies separate."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import pandas as pd

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "historical_coverage.py"
SPEC = importlib.util.spec_from_file_location("historical_coverage", SCRIPT)
coverage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(coverage)


class JointAvailabilityTests(unittest.TestCase):
    def test_exact_codes_and_ratification(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "results"
            out.mkdir()
            raw = root / "source.csv"
            raw.write_text("Species,ReadingDateTime,Value,Provisional or Ratified\n"
                           "PM2.5,01/01/2016 00:00,1,R\n"
                           "PM2.5,01/01/2016 01:00,2,P\n"
                           "PM10,01/01/2016 00:00,3,R\n"
                           "PM10,01/01/2016 01:00,4,R\n"
                           "FINE,01/01/2016 02:00,5,R\n")
            pd.DataFrame([{"request_id": "R1", "site_code": "S1", "status": "SAVED", "local_path": "source.csv"}]).to_csv(out / "acquisition_manifest.csv", index=False)
            pd.DataFrame([{"request_id": "R1", "source_species_label": "PM2.5", "source_species_code": "PM25m"},
                          {"request_id": "R1", "source_species_label": "PM10", "source_species_code": "PM10m"},
                          {"request_id": "R1", "source_species_label": "FINE", "source_species_code": "FINE"}]).to_csv(out / "source_inventory.csv", index=False)
            old = coverage.ROOT, coverage.OUT
            try:
                coverage.ROOT, coverage.OUT = root, out
                coverage.joint()
                result = pd.read_csv(out / "joint_feature_availability.csv")
            finally:
                coverage.ROOT, coverage.OUT = old
            def count(policy, combo):
                r = result[(result.site_code == "S1") & (result.year == 2016) &
                           (result.quality_policy == policy) & (result.feature_combination == combo)]
                return int(r.iloc[0].joint_observed_hours)
            self.assertEqual(count("R_ONLY", "PM2.5+PM10"), 1)
            self.assertEqual(count("R_PLUS_P", "PM2.5+PM10"), 2)
            self.assertEqual(count("R_PLUS_P", "PM2.5"), 2)
            self.assertEqual(count("R_PLUS_P", "Bengaluru pollutant channels"), 0)


if __name__ == "__main__":
    unittest.main()
