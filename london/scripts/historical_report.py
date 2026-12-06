#!/usr/bin/env python3
"""Render the acquired historical archive reports from versioned inventories."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/historical_acquisition"


def markdown_table(frame):
    cols = list(frame.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |",
             "| " + " | ".join("---" for _ in cols) + " |"]
    for row in frame.itertuples(index=False, name=None):
        cells = [str(value).replace("|", "\\|").replace("\n", " ") for value in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run():
    manifest = pd.read_csv(OUT / "acquisition_manifest.csv", keep_default_na=False)
    partial_manifest = pd.read_csv(OUT / "partial_2026_manifest.csv", keep_default_na=False)
    source = pd.read_csv(OUT / "source_inventory.csv", keep_default_na=False)
    station = pd.read_csv(OUT / "station_species_inventory.csv", keep_default_na=False)
    annual = pd.read_csv(OUT / "pollutant_year_coverage.csv", keep_default_na=False)
    joint = pd.read_csv(OUT / "joint_feature_availability.csv", keep_default_na=False)
    quality = pd.read_csv(OUT / "data_quality_summary.csv", keep_default_na=False)
    partial = pd.read_csv(OUT / "partial_2026_coverage.csv", keep_default_na=False)
    dem = pd.read_csv(OUT / "dem_station_elevations.csv", keep_default_na=False)
    summary = pd.read_json(OUT / "acquisition_summary.json", typ="series")
    if not manifest.status.eq("SAVED").all() or not partial_manifest.status.eq("SAVED").all():
        raise RuntimeError("acquisition manifest incomplete")

    labels = {code: block.source_species_label.iloc[0] for code, block in annual.groupby("source_species_code")}
    form_codes = station.groupby(["source_species_code", "species_category", "acquisition_status"], as_index=False).agg(
        site_codes=("site_code", "nunique"), observed_hours=("observed_rows", "sum"))
    species_rows = []
    for code in sorted(station.source_species_code.unique()):
        block = annual[annual.source_species_code.eq(code)]
        inventory = station[station.source_species_code.eq(code)]
        obs = block.observed_rows.sum() if len(block) else 0
        years = sorted(block.loc[block.observed_rows.gt(0), "year"].astype(int).unique().tolist()) if len(block) else []
        species_rows.append({"source code": code, "meaning": labels.get(code, inventory.source_form_species_label.iloc[0]),
                             "site codes with observations": int(block.stations_with_observations.max()) if len(block) else 0,
                             "years with observations": f"{min(years)}–{max(years)} ({len(years)}/10)" if years else "0/10",
                             "observed values": f"{int(obs):,}",
                             "status": "METADATA ONLY; not acquired" if inventory.species_category.iloc[0] == "METEOROLOGY_METADATA_ONLY" else
                                      "No numeric hourly values returned" if obs == 0 else
                                      "Partial years" if len(years) < 10 else "Observed in all ten calendar years"})
    species_table = markdown_table(pd.DataFrame(species_rows))

    pm = annual[annual.source_species_code.eq("PM25m")].sort_values("year")
    pm_table = pm[["year", "stations_with_observations", "distinct_exact_coordinate_points_with_observations",
                   "observed_rows", "ratified_observed_rows", "provisional_observed_rows"]].rename(columns={
                       "year": "year", "stations_with_observations": "LAQN site codes", "distinct_exact_coordinate_points_with_observations": "exact coordinate points",
                       "observed_rows": "numeric PM2.5 hours", "ratified_observed_rows": "R", "provisional_observed_rows": "P"})
    pm_table = markdown_table(pm_table)
    joint_s = joint.groupby(["quality_policy", "feature_combination"], as_index=False).agg(
        observed_station_hours=("joint_observed_hours", "sum"))
    pm_totals = joint_s[joint_s.feature_combination.eq("PM2.5")].set_index("quality_policy").observed_station_hours
    joint_s["joint_share_of_PM25"] = joint_s.apply(
        lambda r: f"{r.observed_station_hours / pm_totals[r.quality_policy]:.2%}" if pm_totals[r.quality_policy] else "n/a", axis=1)
    joint_table = markdown_table(joint_s)
    types = station[station.acquisition_status.eq("OBSERVED")].drop_duplicates("site_code").site_type.value_counts()
    type_table = ", ".join(f"{key}: {int(value)}" for key, value in types.items())
    file_rows = int(source.record_rows.astype(int).sum())
    obs_rows = int(source.observed_rows.astype(int).sum())
    r_rows = int(source.ratified_observed_rows.astype(int).sum())
    p_rows = int(source.provisional_observed_rows.astype(int).sum())
    unknown_rows = int(source.unknown_quality_observed_rows.astype(int).sum())
    neg_rows = int(source.negative_observed_rows.astype(int).sum())
    partial_obs = int(partial.observed_rows.sum())
    partial_source_bytes = int(partial_manifest.bytes.astype(int).sum())
    raster_meta = pd.read_json(OUT / "dem_spatial_metadata.json", typ="series")
    parquet = pd.read_csv(OUT / "processed_parquet_manifest.csv", keep_default_na=False)
    parquet_bytes = int(parquet.bytes.astype(int).sum())
    partial_parquet = pd.read_csv(OUT / "partial_2026_parquet_manifest.csv", keep_default_na=False)
    partial_parquet_bytes = int(partial_parquet.bytes.astype(int).sum())
    raw_rejected = pd.read_csv(OUT / "rejected_response_manifest.csv", keep_default_na=False)
    rejected_bytes = int(raw_rejected.bytes.astype(int).sum())
    complete_codes = [x["source code"] for x in species_rows if "all ten" in x["status"]]

    text = f"""# London expanded historical archive — acquisition report

**Status:** acquisition complete for the bounded LAQN hourly pollutant inventory and October 2026 partial-year extract. This is a data availability report; it contains no model fitting, protocol selection, or forecasting performance. All source readings remain local and raw data are excluded from Git.

## Recovery and provenance

- Branch: `research/controlled-validation-v5`.
- Starting repository commit before this phase: `a9da65e8cbc0accf2a721eebe794ef06cc6342f5`.
- Ten-year window: `[2016-01-01 00:00 UTC, 2026-01-01 00:00 UTC)`.
- LAQN official site/species forms: 158 station codes and 856 site/species pairs, including codes with no numeric values. The forms exposed 13 pollutant/particulate and 7 meteorological codes. Seven meteorological codes are inventoried but no meteorology records were downloaded in this phase.
- Ten-year raw manifest: {len(manifest)} accepted partitions, SHA-256 and request URL per file; {int(manifest.bytes.astype(int).sum()):,} bytes. Eight first-pass long-window responses containing an ASP buffer error are retained and hashed separately in `rejected_response_manifest.csv`; they were excluded from counts. Nine complete long-window responses were reused. The final partitions were checked for complete requested end hour, correct site, selected species, parseable timestamp, numeric fields, and checksum.
- LAQN return labels were mapped through a deterministic source-code/return-label crosswalk and checked against every request's selected species set. Source labels/codes were preserved separately; PM25m/PM2.5 and FINE, PM10m/PM10 and DUSTm/DUST were not merged.
- Raw observations: {file_rows:,} returned hourly rows, including {file_rows-obs_rows:,} blank-value rows. Numeric observations: **{obs_rows:,}**, comprising **{r_rows:,} R**, **{p_rows:,} P**, **{unknown_rows:,} unknown QA**, and **{neg_rows:,} negative numeric values**. Negative values were retained. No QA-unknown numeric observations occurred in the acquired 2016–2025 responses.
- Analytical Parquet: {len(parquet)} hashed source/year/species files, {int(parquet.rows.astype(int).sum()):,} rows, {parquet_bytes:,} bytes compressed. Row count reconciles exactly to the numeric source values. The archive keeps source values as text, returned Units, source time text, UTC interpretation, QA status and raw-source checksum; there is no imputation or downstream unit conversion.
- Python 3.9.7, requests 2.32.5, Beautiful Soup 4.10.0, pandas 2.3.3, PyArrow 21.0.0, NumPy 1.26.4. DEM isolated environment: rasterio 1.4.3, NumPy 2.0.2, Shapely 2.0.7 and pyproj 3.6.1. Full pins: `london/requirements_historical.txt`.

## Species and ten-year coverage

The inventory has {len(complete_codes)} source codes with numeric hourly observations in all ten calendar years ({', '.join(complete_codes)}). `DUSTm` has observations in fewer years; `BENZm` is listed by one site form but the returned rows contain no numeric values. Species summaries keep the LAQN measurement codes distinct.

{species_table}

No 15-minute or daily archive was requested. The official form offers hourly averaging; the available metadata did not identify a pollutant represented only at daily resolution. If later station-specific evidence identifies daily-only observations, they remain an acquisition gap rather than being upsampled.

### PM2.5 year coverage

The 2022–2025 union recovers all **35 previous two-year coverage candidates** with numeric PM25m values. The year counts below are source site codes and exact coordinate points, not adjudicated unique physical instruments; the source identity file flags co-located/replacement codes. Coverage reflects current LAQN manual-export snapshots and can differ from the earlier frozen API/L0B extract after ratification or source refresh.

{pm_table}

### Joint pollutant availability

The following sums count same-site, same-hour observation-mask intersections across 2016–2025; they are not forecasts or scored outcomes. R-only includes ratified numeric values; R+P includes both provider statuses. Shares use the corresponding PM2.5 observed station-hour total.

{joint_table}

`station_year_coverage.csv`, `station_monthly_coverage.csv`, `pollutant_year_coverage.csv`, `data_quality_summary.csv`, and `joint_feature_availability.csv` provide source-level annual/monthly counts, blanks, QA status, negative values, gaps, units and filtering rules. `station_species_inventory.csv` includes all form species/site pairs and distinguishes no numeric result from metadata-only meteorology.

## Station coverage and identity

- {station.site_code.nunique()} LAQN site codes with a pollutant association in the forms; {int(station[station.acquisition_status.eq('OBSERVED')].site_code.nunique())} site codes returned at least one numeric pollutant value during 2016–2025.
- Site-type composition among site codes with numeric pollutant data: {type_table}.
- LAQN metadata has 148 distinct exact coordinate points among the 158 codes; co-location/replacement labels mean the 158 codes are not proven to be 158 distinct physical locations. `station_identity_candidates.csv` lists 20 pairs within 100 m; 12 have identical reported coordinates. No source series were merged. Prior L0B crosswalked four AURN-labelled candidates; this phase did not duplicate their observations from Defra.
- PM2.5 coverage is less extensive than the whole-pollutant inventory: 26 site codes with observations in 2016 and 55 in 2025. The 35 previously screened 2022–2025 coverage candidates are present in the current PM25m snapshot. These are availability counts, not new instrument eligibility decisions.

## DEM

Acquired Copernicus DEM GLO-30 Public (2021) source tiles for N51 W001 and N51 E000, a Greater London Authority polygon and layer metadata. This product is a **DSM** containing buildings and vegetation, not a bare-earth DTM. The two tiles total 63,617,734 bytes; the buffered 10 km Greater London clip is {int(raster_meta['bytes']):,} bytes at native postings of 0.0004166667° × 0.0002777778° in EPSG:4326, with EGM2008 heights. Bounds, NoData, valid range, hashes and CRS are in `dem_spatial_metadata.json`. Nearest native-cell samples succeeded for **{int(dem.sample_status.eq('SAMPLED').sum())}/{len(dem)}** coordinates in LAQN metadata. This does not establish predictive value.

## 2026 partial year

The separate January–October 2026 manifest contains {len(partial_manifest)} accepted site/species requests for 83 sites, {partial_obs:,} numeric observations, {partial_source_bytes:,} raw bytes, and R/P/unknown statuses in `partial_2026_coverage.csv`. The separate analytical copy has {len(partial_parquet)} Parquet parts and {partial_parquet_bytes:,} bytes, with {int(partial_parquet.rows.astype(int).sum()):,} rows. This interval ends 2026-11-01 UTC (last complete month before acquisition) and is excluded from all ten-year totals.

## Units, QA and limitations

The LAQN download response reports values to five decimal places and an explicit `Units` field, along with R/P. Its help says selected mass/volumetric output can use standard conversion factors and particulate unit labels can identify gravimetric conversion. This pipeline requests `units=ugm3` when available and preserves the returned numeric text and unit string byte-for-byte in the raw CSV; the analytical copy preserves both without additional conversion. A bounded BQ9 PM10 check with the optional units parameter omitted returned the same first-hour value/unit as the archive. The returned LAQN units should therefore be treated as the provider's chosen export units, not assumed to be an unprocessed instrument-native unit. Unit harmonization must be explicit in any later protocol.

The acquired P/R fields preserve provisional and ratified rows; LAQN states P can change during QA and R has completed its QA/QC procedure. This does not certify historical model equivalence or comparability across instrument replacements. Current instrument labels and the L0C evidence tiers remain as previously adjudicated; no new eligibility rules are applied. The 2016–2025 coverage inventory includes all returned site codes without imputing missing values.

## Licensing

LAQN's copyright statement allows informational and educational use, consistent with this local academic research archive, but identifies local authorities as data owners. Raw public redistribution remains unresolved because LAQN API terms v1.1 clause 9 restricts third-party availability of API data while LAQN also links OGL language; whether the API clause applies to manual CSV export and which rights holder controls contributed records remain unclear. The new raw observations were not committed or uploaded. Non-reconstructive derived coverage statistics appear distinguishable from raw hourly records, but public disclosure requirements need provider confirmation. The exact questions and source-specific terms are in `licensing_status.md`. Copernicus and GLA boundary source terms are documented separately with attribution requirements.

## Meteorology and emissions

No meteorology archive was downloaded. Feasible candidates are ERA5 hourly 10 m u/v wind, gust, 2 m temperature/dewpoint, surface pressure, precipitation and radiation (0.25° global grid) or ERA5-Land (0.1° grid; native resolution about 9 km); both are hourly historical reanalysis with CC-BY terms. Reanalysis is delayed and revised, so operational forecast-origin availability is not established. LAQN WSPD/WDIR/TMP/BP/RAIN/RHUM/SOLR station codes were inventoried only. The 2022 LAEI provides annual gridded/road-link estimates but not observed hourly source rate Q. No emissions allocation or Q feature was constructed. See `meteorology_feasibility.md`.

## Reproducibility and remaining issues

Tests cover request construction, response truncation, source-code preservation, UTC timestamp parsing, checksums, duplicate detection, QA/value accounting, feature intersections, coordinate transforms, DEM sampling and co-location flags. Run:

```sh
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_historical_*.py' -v
python london/scripts/historical_archive.py self-test
python london/scripts/historical_2026.py plan
python london/scripts/historical_2026.py report
python london/scripts/historical_coverage.py summarize
python london/scripts/historical_coverage.py reconcile
python london/scripts/historical_coverage.py joint
python london/scripts/historical_identity.py
PYTHONPATH=london/.deps python london/scripts/historical_dem.py self-test
PYTHONPATH=london/.deps python london/scripts/historical_dem.py build
python london/scripts/historical_parquet.py
python london/scripts/historical_summary.py
python london/scripts/historical_report.py
python london/scripts/historical_verify.py
```

Longer than 10 years was not acquired. Black carbon was not exposed in the LAQN site forms reviewed; this does not establish that no separate London programme has black-carbon data. The 2026 extract may contain provisional values and is explicitly partial. Raw LAQN redistribution permission remains unresolved. Site-code co-location and historic replacement mapping require authoritative identity review before station counts are used as counts of unique physical monitors. No meteorology, daily-only separate archive, external forecast, station-test split, model input tensor or training result was created.

The ten-year raw-source bytes, including rejected responses kept for provenance, occupy approximately {int((manifest.bytes.astype(int).sum()+rejected_bytes)/1024**3*100)/100} GiB on disk; the accepted ten-year export bytes total {int(manifest.bytes.astype(int).sum()):,}. The 2026 partial raw files and historical L0/L0B data add to this local figure. The workspace had over 90 GiB free before acquisition; no storage constraint was reached. Source hashes and exact bytes are in the manifests. Repository starting commit is the provenance anchor; the final London-only review commit is recorded in the session response and action log.

**Current gate:** L1-DATA acquisition complete. This does not authorize experimental protocol freezing, training or forecasting evaluation. Supervisor review should decide whether and how the wider multi-pollutant archive, provider output units, temporal resolution, station co-location and LAQN data terms fit a future independent protocol.
"""
    (OUT / "ACQUISITION_REPORT.md").write_text(text)
    print("wrote", OUT / "ACQUISITION_REPORT.md", "with", len(species_rows), "source-code rows")


if __name__ == "__main__":
    run()
