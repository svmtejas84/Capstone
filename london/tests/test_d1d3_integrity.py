"""Small source-level integrity checks; no forecasts or model fitting."""
import csv
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class D1D3Integrity(unittest.TestCase):
    def test_laqn_hourly_csv_rejects_duplicate(self):
        weather = load("d1d3_laqn_weather")
        row = {"site_code": "X1", "species_codes": "WSPD", "start_date_utc": "2023-01-01",
               "end_date_utc_exclusive": "2023-01-02"}
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(weather.HEADER)
        for hour in range(24):
            writer.writerow(["X1", "WSPD", f"01/01/2023 {hour:02d}:00", "2.0", "m/s", "P"])
        data = out.getvalue().encode()
        self.assertEqual(weather.inspect(data, row), (24, 24, 0, 24))
        self.assertRaises(ValueError, weather.inspect, data.replace(b"01/01/2023 23:00", b"01/01/2023 22:00"), row)

    def test_reanalysis_field_nulls_not_counted_as_weather(self):
        era = load("d1d3_reanalysis")
        self.assertEqual(len(era.plan()), 120)
        self.assertEqual(len(era.coordinates()), 148)
        import pandas as pd
        times = pd.date_range("2021-01-01", "2022-01-01", freq="h", inclusive="left").strftime("%Y-%m-%dT%H:%M").tolist()
        fields = {key: [None] * len(times) for key in era.FIELDS}
        fields["temperature_2m"] = [3.0] * len(times)
        item = {"utc_offset_seconds": 0, "hourly_units": {key: "source-unit" for key in era.FIELDS},
                "hourly": dict(time=times, **fields)}
        row = {"year": 2021, "coordinate_keys": "test_coord"}
        locations, hours, counts = era.inspect(json.dumps(item).encode(), row)
        self.assertEqual((locations, hours), (1, 8760))
        self.assertEqual(counts["temperature_2m"], 8760)
        self.assertEqual(counts["wind_speed_10m"], 0)

    def test_integration_keeps_missing_values_missing(self):
        import pandas as pd
        integrate = load("d1d3_integrate")
        hours = pd.date_range("2021-01-01", periods=2, freq="h", tz="UTC")
        base = pd.DataFrame(index=pd.MultiIndex.from_product([["X1"], hours], names=["source_station_id", "utc_timestamp"]))
        source = pd.DataFrame({"source_station_id": ["X1"], "utc_timestamp": [hours[0]],
                               "v": [1.5], "q": ["R"], "u": ["ug/m3"]})
        integrate.aligned_columns(base, source, "source_station_id", "utc_timestamp", "PM25m", "v", "q", "u")
        self.assertEqual(base.PM25m_observed.tolist(), [True, False])
        self.assertTrue(pd.isna(base.PM25m_value.iloc[1]))
        self.assertEqual(base.PM25m_qa.iloc[0], "R")

    def test_migrated_path_preserves_bytes_and_hash(self):
        migrate = load("d1d3_migrate")
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "x").write_bytes(b"source")
            self.assertEqual(migrate.tree_fingerprint(p)[0:2], (1, 6))


if __name__ == "__main__":
    unittest.main()
