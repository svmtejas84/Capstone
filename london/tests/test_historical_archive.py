"""Integration checks for immutable LAQN archive parsing and DEM coordinates."""
import csv
import hashlib
import importlib.util
import tempfile
import unittest
from datetime import timezone
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "historical_archive.py"
SPEC = importlib.util.spec_from_file_location("historical_archive", SCRIPT)
archive = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive)


class HistoricalArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.saved = (archive.ROOT, archive.OUT, archive.MANIFEST)
        archive.ROOT = self.root
        archive.OUT = self.root / "results"
        archive.MANIFEST = archive.OUT / "acquisition_manifest.csv"
        archive.OUT.mkdir()
        self.raw = self.root / "raw.csv"
        self.payload = (archive.HEADER + "\r\n"
                        "S1,PM2.5,01/01/2016 00:00,-0.50000,ug m-3,R\r\n"
                        "S1,PM2.5,01/01/2016 01:00,,ug m-3,P\r\n"
                        "S1,PM2.5,01/01/2016 02:00,1.00000,ug m-3,P\r\n"
                        "S1,PM2.5,01/01/2016 02:00,1.00000,ug m-3,R\r\n"
                        "S1,PM2.5,31/12/2016 23:00,,ug m-3,P\r\n").encode()
        self.raw.write_bytes(self.payload)
        self.row = {"request_id": "S1_2016_2016_batch01", "site_code": "S1", "local_path": "raw.csv",
                    "end_utc_exclusive": "2017-01-01T00:00:00Z", "status": "SAVED",
                    "selected_source_species_codes": "PM25m",
                    "sha256": hashlib.sha256(self.payload).hexdigest()}
        archive.write_csv(archive.MANIFEST, [self.row])

    def tearDown(self):
        archive.ROOT, archive.OUT, archive.MANIFEST = self.saved
        self.tmp.cleanup()

    def test_checksum_idempotence_and_value_qa_counts(self):
        self.assertEqual(archive.one(self.row)[1], "CACHED")
        archive.audit()
        r = archive.read_csv(archive.OUT / "source_inventory.csv")[0]
        self.assertEqual(int(r["record_rows"]), 5)
        self.assertEqual(int(r["observed_rows"]), 3)
        self.assertEqual(int(r["blank_value_rows"]), 2)
        self.assertEqual(int(r["ratified_observed_rows"]), 2)
        self.assertEqual(int(r["provisional_observed_rows"]), 1)
        self.assertEqual(int(r["negative_observed_rows"]), 1)
        self.assertEqual(int(r["request_duplicate_site_species_timestamps"]), 1)
        self.assertEqual(r["original_unit"], "ug m-3")
        self.assertEqual(self.raw.read_bytes(), self.payload)

    def test_source_checksum_rejects_mutation(self):
        self.raw.write_bytes(self.payload + b"extra")
        with self.assertRaises(RuntimeError):
            archive.audit()

    def test_station_identity_rejects_mismatch(self):
        self.raw.write_bytes(self.payload.replace(b"S1,", b"S2,"))
        self.row["sha256"] = hashlib.sha256(self.raw.read_bytes()).hexdigest()
        archive.write_csv(archive.MANIFEST, [self.row])
        with self.assertRaises(RuntimeError):
            archive.audit()

    def test_request_keeps_source_species_codes(self):
        u = archive.request_url("S1", ["FINE", "PM25m", "NOXm"], 2018, 2020)
        self.assertIn("species1=FINE", u)
        self.assertIn("species2=PM25m", u)
        self.assertIn("species3=NOXm", u)
        self.assertIn("start=1-jan-2018", u)
        self.assertIn("end=1-jan-2020", u)
        self.assertEqual(archive.SOURCE_TO_LABEL["PM25m"], "PM2.5")
        self.assertEqual(archive.SOURCE_TO_LABEL["FINE"], "FINE")
        self.assertNotEqual(archive.SOURCE_TO_LABEL["PM10m"], archive.SOURCE_TO_LABEL["DUSTm"])

    def test_asp_buffer_error_after_csv_header_is_rejected(self):
        self.assertTrue(archive.response_complete(self.payload, 2017))
        self.assertFalse(archive.response_complete(self.payload + b"<p>Response Buffer to exceed</p>", 2017))

    def test_gmt_hour_normalization_including_dst_transition(self):
        a = archive.parse_laqn_hour("27/03/2022 01:00")
        b = archive.parse_laqn_hour("30/10/2022 01:00")
        self.assertEqual(a.tzinfo, timezone.utc)
        self.assertEqual(b.tzinfo, timezone.utc)
        self.assertEqual(a.isoformat(), "2022-03-27T01:00:00+00:00")


class DemCoordinateTests(unittest.TestCase):
    def test_transform_and_nearest_cell(self):
        import numpy as np
        import rasterio
        from pyproj import Transformer
        from rasterio.transform import from_origin, rowcol

        lon, lat = -0.12, 51.51
        forward = Transformer.from_crs(4326, 27700, always_xy=True)
        inverse = Transformer.from_crs(27700, 4326, always_xy=True)
        x, y = forward.transform(lon, lat)
        lon2, lat2 = inverse.transform(x, y)
        self.assertAlmostEqual(lon, lon2, places=5)
        self.assertAlmostEqual(lat, lat2, places=5)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "synthetic.tif"
            aff = from_origin(-0.13, 51.52, 0.01, 0.01)
            with rasterio.open(path, "w", driver="GTiff", width=3, height=3, count=1,
                               dtype="float32", crs="EPSG:4326", transform=aff, nodata=-9999) as dst:
                dst.write(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype="float32"), 1)
            with rasterio.open(path) as src:
                r, c = rowcol(src.transform, lon, lat)
                self.assertEqual((r, c), (1, 1))
                self.assertEqual(float(next(src.sample([(lon, lat)]))[0]), 5.0)


if __name__ == "__main__":
    unittest.main()
