#!/usr/bin/env python3
"""Reproducible data-only London L1A network feasibility diagnostics.

Reads the local observed-only LAQN Parquet archive and versioned L0/L0C metadata.
No model, forecasting score, pollutant-value selection, or final split is created.
"""
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import math

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "results/historical_acquisition"
L0 = ROOT / "results/gate_l0"
L0C = ROOT / "results/gate_l0c"
OUT = ROOT / "results/l1a"
PARQUET = ROOT / "data/processed/hourly_pollutants/source=laqn"
YEARS = range(2016, 2026)
START_YEAR = pd.Timestamp("2016-01-01", tz="UTC")


def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def write_csv(path, rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False, lineterminator="\n")


def great_circle_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(min(1, math.sqrt(a)))


def concurrent_counts(n_hours, base_hour, frame, ratified_only=False):
    """Count active provisional coordinate locations; colocated codes count once/hour."""
    if ratified_only:
        frame = frame[frame.qa_status.eq("R")]
    counts = np.zeros(n_hours, dtype=np.uint16)
    if frame.empty:
        return counts
    work = frame.assign(hour=frame.utc_timestamp.astype("int64") // 3_600_000_000_000)
    for _, block in work.groupby("coordinate_group", sort=False):
        ix = block.hour.to_numpy(dtype=np.int64)-base_hour
        ix = ix[(ix >= 0) & (ix < n_hours)]
        counts[np.unique(ix)] += 1
    return counts


def intersect_feature_masks(masks, feature_codes, policy, sites):
    result = masks[feature_codes[0]][policy]
    for code in feature_codes[1:]:
        result = result.intersection(masks[code][policy])
    return result[[site in sites for site in result.get_level_values(0)]]


def read_species(code, site_codes=None):
    """Read one species in chunks from partitioned Parquet; keep observed rows only."""
    directory = PARQUET / f"species={code}"
    if not directory.exists():
        return pd.DataFrame(columns=["source_station_id", "utc_timestamp", "qa_status", "original_unit"])
    dataset = ds.dataset(str(directory), format="parquet", partitioning="hive")
    cols = ["source_station_id", "utc_timestamp", "qa_status", "original_unit"]
    filt = ds.field("year").isin(list(YEARS))
    if site_codes is not None:
        filt = filt & ds.field("source_station_id").isin(list(site_codes))
    table = dataset.to_table(columns=cols, filter=filt)
    frame = table.to_pandas()
    frame["source_station_id"] = frame.source_station_id.astype(str)
    if site_codes is not None:
        frame = frame[frame.source_station_id.isin(set(site_codes))]
    frame["utc_timestamp"] = pd.to_datetime(frame.utc_timestamp, utc=True)
    frame["qa_status"] = frame.qa_status.astype(str).str.strip().str.upper()
    frame["original_unit"] = frame.original_unit.astype(str)
    return frame


def observed_unit_strings(code):
    """Inspect only the original_unit column across all ten-year Parquet parts."""
    directory = PARQUET / f"species={code}"
    if not directory.exists():
        return []
    dataset = ds.dataset(str(directory), format="parquet", partitioning="hive")
    scanner = dataset.scanner(columns=["original_unit"], filter=ds.field("year").isin(list(YEARS)))
    values = set()
    for batch in scanner.to_batches():
        values.update(str(x) for x in batch.column(0).to_pylist() if x is not None and str(x).strip())
    return sorted(values)


def build_metadata():
    inv = read_csv(HIST / "station_species_inventory.csv")
    stations = inv.drop_duplicates("site_code").copy()
    stations["latitude"] = pd.to_numeric(stations.latitude, errors="coerce")
    stations["longitude"] = pd.to_numeric(stations.longitude, errors="coerce")
    stations["site_opened"] = stations.site_opened.astype(str)
    stations["site_closed"] = stations.site_closed.astype(str)
    stations = stations.sort_values("site_code").reset_index(drop=True)
    # Exact coordinate groups are provisional geographic location keys only.
    stations["coordinate_group"] = stations.apply(
        lambda r: f"coord_{r.latitude:.8f}_{r.longitude:.8f}" if pd.notna(r.latitude) and pd.notna(r.longitude) else "UNKNOWN", axis=1)
    return inv, stations


def coverage_and_identity():
    _, stations = build_metadata()
    q = read_csv(HIST / "data_quality_summary.csv")
    station_species = read_csv(HIST / "station_species_inventory.csv")
    pm_meta = station_species[station_species.source_species_code.eq("PM25m")].drop_duplicates("site_code").set_index("site_code")
    q = q[q.source_species_code.eq("PM25m")].copy()
    for col in ("year", "observed_rows", "ratified_observed_rows", "provisional_observed_rows", "negative_observed_rows", "negative_ratified_rows"):
        q[col] = pd.to_numeric(q[col], errors="coerce").fillna(0).astype(int)
    annual = []
    for _, r in q.iterrows():
        annual.append({"site_code": r.site_code, "year": int(r.year),
                       "ratified_hours": int(r.ratified_observed_rows),
                       "ratified_plus_provisional_hours": int(r.ratified_observed_rows+r.provisional_observed_rows),
                       "provisional_hours": int(r.provisional_observed_rows), "negative_hours_retained": int(r.negative_observed_rows),
                       "ratified_nonnegative_hours": int(r.ratified_observed_rows-r.negative_ratified_rows),
                       "combined_nonnegative_hours": int(r.observed_rows-r.negative_observed_rows),
                       "data_source": "historical_acquisition/data_quality_summary.csv; source species PM25m",
                       "filter_rule": "finite numeric LAQN Value; no imputation; R-only and R+P reported separately"})
    annual_df = pd.DataFrame(annual)
    site_cov = annual_df.groupby("site_code").agg(
        ratified_years=("ratified_hours", lambda x: int((x > 0).sum())),
        combined_years=("ratified_plus_provisional_hours", lambda x: int((x > 0).sum())),
        ratified_total=("ratified_hours", "sum"), combined_total=("ratified_plus_provisional_hours", "sum"),
        ratified_nonnegative_total=("ratified_nonnegative_hours", "sum"), combined_nonnegative_total=("combined_nonnegative_hours", "sum")).reset_index()
    # The historical L0C screen is nonnegative distinct hours in 2022-2025.
    recent = annual_df[annual_df.year.between(2022, 2025)].groupby("site_code").agg(
        ratified_2022_25=("ratified_nonnegative_hours", "sum"), combined_2022_25=("combined_nonnegative_hours", "sum"))
    site_cov = site_cov.join(recent, on="site_code")
    site_cov = site_cov.fillna(0)
    l0 = read_csv(L0C / "station_eligibility_l0c.csv")
    ev = read_csv(L0C / "measurement_evidence_register.csv")
    tier = dict(zip(ev.site_code, ev.tier_proposed))
    names = stations.set_index("site_code")
    l0_lookup = l0.set_index("site_code")
    identity_pairs = read_csv(HIST / "station_identity_candidates.csv")
    pair_map = defaultdict(list)
    for _, p in identity_pairs.iterrows():
        pair_map[p.site_code_a].append(p.site_code_b)
        pair_map[p.site_code_b].append(p.site_code_a)
    codes_pm = set(q.loc[pd.to_numeric(q.observed_rows, errors="coerce").fillna(0).gt(0), "site_code"])
    location_groups = stations[stations.site_code.isin(codes_pm)].groupby("coordinate_group").site_code.apply(list)
    identity_rows = []
    aurn_sites = {"BL0", "BQ9", "CD1", "HP1"}  # prior L0B/L0C Defra crosswalk; same locations, not extra sites
    for _, r in stations.iterrows():
        code = r.site_code
        rel = pair_map.get(code, [])
        evidence = "historical_acquisition/station_identity_candidates.csv; LAQN site metadata in station_species_inventory.csv"
        confidence = "HIGH_COORDINATE_MATCH; physical identity UNKNOWN" if rel else "MODERATE; no <=100m candidate pair, authoritative identity still unverified"
        identity_rows.append({"source_site_code": code, "provisional_coordinate_location_id": r.coordinate_group,
                              "site_name": r.site_name, "site_type": r.site_type, "local_authority": r.local_authority,
                              "latitude": r.latitude, "longitude": r.longitude, "site_opened": r.site_opened,
                              "site_closed": r.site_closed, "pm25_numeric_2016_2025": "YES" if code in codes_pm else "NO",
                              "nearby_or_colocated_source_codes": ";".join(sorted(rel)),
                              "same_exact_coordinate_codes": "",
                              "measurement_tier": tier.get(code, "UNKNOWN_NOT_ASSESSED_OUTSIDE_L0C"),
                              "prior_AURN_crosswalk": "YES" if code in aurn_sites else "NO",
                              "AURN_identity_note": "prior L0B/L0C crosswalk to Defra; do not double-count" if code in aurn_sites else "",
                              "l0c_ratified_screen": l0_lookup.loc[code, "ratified_only_coverage_pass"] if code in l0_lookup.index else "NOT_ASSESSED_L0C",
                              "physical_location_identity": "UNKNOWN; coordinate key is a descriptive grouping only",
                              "instrument_or_series_identity": "UNKNOWN unless source code and species; no merge performed",
                              "identity_confidence": confidence, "evidence_reference": evidence,
                              "filter_rule": "All LAQN site codes from official form inventory; <=100m links flagged only; exact-coordinate groups never treated as verified merge"})
    # Fill exact-coordinate memberships without implying a merger.
    for row in identity_rows:
        members = location_groups.get(row["provisional_coordinate_location_id"], [row["source_site_code"]])
        row["same_exact_coordinate_codes"] = ";".join(sorted(members))
    write_csv(OUT / "pm25_annual_coverage.csv", annual)
    write_csv(OUT / "station_identity_register.csv", identity_rows)
    inventory = []
    for code in sorted(set(stations.site_code)):
        sr = site_cov[site_cov.site_code.eq(code)]
        if sr.empty:
            ryears = cyears = rtot = ctot = rrecent = crecent = 0
        else:
            z = sr.iloc[0]
            ryears, cyears = int(z.ratified_years), int(z.combined_years)
            rtot, ctot, rrecent, crecent = int(z.ratified_total), int(z.combined_total), int(z.ratified_2022_25), int(z.combined_2022_25)
        meta = names.loc[code]
        inventory.append({"site_code": code, "site_name": meta.site_name, "site_type": meta.site_type,
                          "local_authority": meta.local_authority, "latitude": meta.latitude, "longitude": meta.longitude,
                          "coordinate_location_id": meta.coordinate_group, "tier": tier.get(code, "UNKNOWN_NOT_ASSESSED_OUTSIDE_L0C"),
                          "ratified_years_any": ryears, "combined_years_any": cyears,
                          "ratified_hours_all_years": rtot, "combined_hours_all_years": ctot,
                          "ratified_hours_2022_2025": rrecent, "combined_hours_2022_2025": crecent,
                          "first_observed_utc": pm_meta.loc[code, "first_observed_timestamp_source"] if code in pm_meta.index else "",
                          "last_observed_utc": pm_meta.loc[code, "last_observed_timestamp_source"] if code in pm_meta.index else "",
                          "longest_internal_gap_hours_2016_2025": pm_meta.loc[code, "longest_internal_gap_hours_2016_2025"] if code in pm_meta.index else "",
                          "longest_calendar_gap_hours_2016_2025": pm_meta.loc[code, "longest_calendar_gap_hours_2016_2025"] if code in pm_meta.index else "",
                          "ratified_nonnegative_hours_2016_2025": int(z.ratified_nonnegative_total) if not sr.empty else 0,
                          "combined_nonnegative_hours_2016_2025": int(z.combined_nonnegative_total) if not sr.empty else 0,
                          "ratified_years_with_observations": ryears, "combined_years_with_observations": cyears,
                          "ratified_at_least_1_year": ryears >= 1, "ratified_at_least_2_years": ryears >= 2,
                          "ratified_at_least_3_years": ryears >= 3, "ratified_at_least_5_years": ryears >= 5,
                          "combined_at_least_1_year": cyears >= 1, "combined_at_least_2_years": cyears >= 2,
                          "combined_at_least_3_years": cyears >= 3, "combined_at_least_5_years": cyears >= 5,
                          "ratified_17520_screen_2022_2025": "YES" if rrecent >= 17520 else "NO",
                          "combined_17520_screen_2022_2025": "YES" if crecent >= 17520 else "NO",
                          "coverage_year_categories_R": ";".join([str(y) for y in YEARS if (annual_df.site_code.eq(code) & annual_df.year.eq(y) & annual_df.ratified_hours.gt(0)).any()]),
                          "coverage_year_categories_RP": ";".join([str(y) for y in YEARS if (annual_df.site_code.eq(code) & annual_df.year.eq(y) & annual_df.ratified_plus_provisional_hours.gt(0)).any()]),
                          "source": "historical_acquisition/data_quality_summary.csv; L0C tier register",
                          "filter_rule": "PM25m only; annual observed counts include numeric negatives; historical screen is distinct finite nonnegative hours in 2022-2025 for direct L0C comparability"})
    write_csv(OUT / "pm25_network_inventory.csv", inventory)
    return stations, pd.DataFrame(annual), pd.DataFrame(inventory), ev, l0


def concurrency(stations, annual, inventory, ev, l0):
    pm = read_species("PM25m")
    pm = pm[pm.source_station_id.isin(set(inventory.site_code))].copy()
    pm = pm.merge(stations[["site_code", "coordinate_group"]], left_on="source_station_id", right_on="site_code", how="left")
    pm["year"] = pm.utc_timestamp.dt.year
    tier_ab_combined = set(l0.loc[l0.tier_A_plus_B_combined_coverage_pass.eq("YES"), "site_code"])
    tier_ab_r = set(l0.loc[l0.tier_A_plus_B_ratified_coverage_pass.eq("YES"), "site_code"])
    all_pm_codes = set(inventory.loc[inventory.combined_hours_all_years.gt(0), "site_code"])
    cohorts = {
        "all_pm25_locations_R_plus_P": all_pm_codes,
        "tier_A_B_27_R_plus_P": tier_ab_combined,
        "tier_A_B_R_only_25": tier_ab_r,
        "historical_L0C_25_R_only": tier_ab_r,
    }
    years_out, detail = [], []
    for year in YEARS:
        start = pd.Timestamp(f"{year}-01-01", tz="UTC")
        end = pd.Timestamp(f"{year+1}-01-01", tz="UTC")
        n = int((end-start).total_seconds()/3600)
        base = start.value // 3_600_000_000_000
        hrs = np.arange(base, base+n, dtype=np.int64)
        dfy = pm[pm.year.eq(year)]
        for label, codes in cohorts.items():
            sub = dfy[dfy.source_station_id.isin(codes)]
            # Coordinate-group OR combines colocated series as one potential geographic location.
            if "R_only" in label:
                sub = sub[sub.qa_status.eq("R")]
            if label == "tier_A_B_27_R_plus_P":
                sub = sub[sub.source_station_id.isin(codes)]
            coordinates = sorted(sub.coordinate_group.dropna().unique())
            coord_index = {c:i for i,c in enumerate(coordinates)}
            counts = concurrent_counts(n, base, sub, ratified_only="R_only" in label)
            thresholds = {k: float((counts >= k).mean()*100) for k in (5,10,15,20,25,30,40)}
            q10, med, q90 = np.percentile(counts, [10,50,90])
            years_out.append({"year":year,"network":label,"source_site_codes":len(codes),"coordinate_groups_observed":len(coordinates),
                              "mean_concurrent_locations":float(counts.mean()),"median":float(med),"p10":float(q10),"p90":float(q90),
                              "min":int(counts.min()),"max":int(counts.max()),**{f"pct_hours_ge_{k}":v for k,v in thresholds.items()},
                              "data_source":"observed-only PM25m Parquet; LAQN site coordinates; L0C tier map",
                              "filter_rule":"UTC hourly mask; R-only or R+P as named; exact-coordinate site codes ORed as one provisional geographic location; no pollution-value use"})
            detail.extend({"utc_hour":pd.Timestamp(int(h*3_600_000_000_000), tz="UTC").isoformat(),"year":year,"network":label,"concurrent_locations":int(c)} for h,c in zip(hrs,counts))
    write_csv(OUT / "annual_network_density.csv", years_out)
    write_csv(OUT / "concurrent_station_availability.csv", detail)
    return pd.DataFrame(years_out)


def pollutant_and_joint(inventory, l0):
    summary = read_csv(HIST / "pollutant_year_coverage.csv")
    summary = summary[pd.to_numeric(summary.year, errors="coerce").between(2016,2025)].copy()
    summary["year"] = pd.to_numeric(summary.year).astype(int)
    for field in ("record_rows","observed_rows","blank_value_rows","ratified_observed_rows","provisional_observed_rows","unknown_quality_observed_rows","negative_observed_rows","stations_with_observations","distinct_exact_coordinate_points_with_observations"):
        if field in summary.columns:
            summary[field] = pd.to_numeric(summary[field], errors="coerce").fillna(0).astype(int)
    summary["filter_rule"] = "finite numeric original Value; R/P/unknown separated; years 2016-2025; source species codes retained"
    write_csv(OUT/"pollutant_annual_coverage.csv",summary.to_dict("records"))
    codes = sorted(summary.source_species_code.unique())
    labels = {"PM25m":"PM2.5","FINE":"FINE particulate (distinct LAQN code)","PM10m":"PM10","DUSTm":"DUST particulate","PM1m":"PM1","TSPm":"Total suspended particulates","NO2m":"NO2","NOm":"NO","NOXm":"NOx","O3m":"O3","SO2m":"SO2","COm":"CO","BENZm":"Benzene"}
    rows=[]
    for code in codes:
        b=summary[summary.source_species_code.eq(code)]
        total=int(pd.to_numeric(b.observed_rows).sum())
        rat=int(pd.to_numeric(b.ratified_observed_rows).sum())
        sites=int(pd.to_numeric(b.stations_with_observations).max()) if len(b) else 0
        first=int(pd.to_numeric(b.loc[pd.to_numeric(b.observed_rows).gt(0),"year"]).min()) if total else ""
        last=int(pd.to_numeric(b.loc[pd.to_numeric(b.observed_rows).gt(0),"year"]).max()) if total else ""
        rows.append({"source_species_code":code,"scientific_name":labels.get(code,code),"observations_2016_2025":total,
                     "ratified_observations":rat,"stations_max_in_year":sites,"first_year":first,"last_year":last,
                     "years_with_observations":int((pd.to_numeric(b.observed_rows)>0).sum()),
                     "original_returned_unit":"; ".join(observed_unit_strings(code)) or "UNKNOWN; no numeric records",
                     "temporal_resolution":"hourly LAQN export","measurement_limitations":"instrument/equivalence and station-specific comparability not adjudicated here; preserve source code and returned units",
                     "data_source":"historical_acquisition/pollutant_year_coverage.csv and data_quality_summary.csv",
                     "filter_rule":"finite numeric original Value; all QA statuses; years 2016-2025; distinct unit strings scanned from original_unit column and preserved as returned"})
    write_csv(OUT/"pollutant_inventory.csv",rows)
    # Features: derive same-site/hour mask from partitioned Parquet. Limit stations to L0C 35 plus expanded Tier B candidates.
    tier_codes=set(l0.loc[l0.tier_A_plus_B_combined_coverage_pass.eq("YES"),"site_code"])
    primary=set(l0.loc[l0.tier_A_plus_B_ratified_coverage_pass.eq("YES"),"site_code"])
    all_pm=set(inventory.loc[inventory.combined_hours_all_years.gt(0),"site_code"])
    networks={"L0C_25_R_only":primary,"Tier_AB_27_RP":tier_codes,
              "all_78_PM25_codes_descriptive_only":all_pm}
    needed={"PM25m":"PM2.5","PM10m":"PM10","NO2m":"NO2","SO2m":"SO2","COm":"CO"}
    combo={"PM2.5":["PM25m"],"PM2.5+PM10":["PM25m","PM10m"],"PM2.5+NO2":["PM25m","NO2m"],"PM2.5+PM10+NO2":["PM25m","PM10m","NO2m"],"PM2.5+SO2":["PM25m","SO2m"],"PM2.5+CO":["PM25m","COm"],"Bengaluru pollutant channels (PM2.5+PM10+NO2+SO2+CO)":["PM25m","PM10m","NO2m","SO2m","COm"]}
    masks={}
    for code in needed:
        f=read_species(code, set.union(*networks.values()))
        keys=f[["source_station_id","utc_timestamp","qa_status"]].drop_duplicates()
        masks[code]={}
        for policy in ("R_ONLY","R_PLUS_P"):
            selected=keys[keys.qa_status.eq("R") if policy=="R_ONLY" else keys.qa_status.isin(["R","P"])]
            masks[code][policy]=pd.MultiIndex.from_frame(selected[["source_station_id","utc_timestamp"]]).unique()
    joint=[]
    for network,sites in networks.items():
        for policy in ("R_ONLY","R_PLUS_P"):
            for label,feature_codes in combo.items():
                all_keys=intersect_feature_masks(masks, feature_codes, policy, sites)
                target=len(masks["PM25m"][policy][[s in sites for s in masks["PM25m"][policy].get_level_values(0)]])
                joint.append({"network":network,"quality_policy":policy,"feature_combination":label,"same_site_utc_hours":len(all_keys),
                              "pm25_site_hours_denominator":len({k for k in masks["PM25m"][policy] if k[0] in sites}),
                              "fraction_of_network_PM25_site_hours":len(all_keys)/target if target else "",
                              "data_source":"observed-only species-partitioned Parquet; QA field",
                              "filter_rule":"strict same LAQN source code and UTC timestamp intersection; R-only or R+P; no imputation or unit conversions"})
    write_csv(OUT/"joint_feature_availability.csv",joint)


def spatial_identity(stations):
    active=stations.dropna(subset=["latitude","longitude"]).drop_duplicates("coordinate_group").copy()
    coords=list(active.itertuples(index=False))
    pairs=[]; near=[]
    for i,a in enumerate(coords):
        ds=[]
        for j,b in enumerate(coords):
            if i==j: continue
            d=great_circle_km(a.latitude,a.longitude,b.latitude,b.longitude)
            ds.append((d,b.coordinate_group))
            if j>i: pairs.append({"location_id_a":a.coordinate_group,"location_id_b":b.coordinate_group,"distance_km":d})
        near.append(min(ds) if ds else (math.nan,""))
    pd.DataFrame(pairs).to_csv(OUT/"spatial_pairwise_distances.csv",index=False)
    nearest={x.coordinate_group:(n[0],n[1]) for x,n in zip(coords,near)}
    return active,nearest


def dem_crosscheck():
    import rasterio
    from rasterio.transform import rowcol
    elev=read_csv(HIST/"dem_station_elevations.csv").sort_values("site_code").head(5)
    raster=ROOT/"data/interim/dem/greater_london_10km_copernicus_glo30_dsm.tif"
    rows=[]
    with rasterio.open(raster) as src:
        for _,r in elev.iterrows():
            lat,lon=float(r.latitude_wgs84),float(r.longitude_wgs84)
            sampled=float(next(src.sample([(lon,lat)]))[0])
            rr,cc=rowcol(src.transform,lon,lat)
            direct=float(src.read(1,window=rasterio.windows.Window(cc,rr,1,1))[0,0])
            expected=float(r.elevation_m_egm2008)
            delta=abs(sampled-expected)
            if not np.isclose(sampled,direct,equal_nan=True) or delta>0.000051:
                raise RuntimeError(f"DEM sample mismatch for {r.site_code}: {sampled} vs {expected}")
            rows.append({"site_code":r.site_code,"latitude":lat,"longitude":lon,"csv_elevation_m_egm2008":expected,
                         "direct_raster_value_m_egm2008":sampled,"absolute_difference_m":delta,
                         "source_raster_sha256":json.loads((HIST/"dem_spatial_metadata.json").read_text())["sha256"],
                         "filter_rule":"first five site codes after lexical sort; nearest native raster cell; CSV rounded to 4 decimals"})
    write_csv(OUT/"dem_deterministic_crosscheck.csv",rows)


def write_output_manifest():
    rows=[]
    for path in sorted(p for p in OUT.iterdir() if p.is_file() and p.name!="l1a_output_manifest.csv"):
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append({"file":path.name,"bytes":path.stat().st_size,"sha256":digest,
                     "scope":"L1A derived report/table; hourly availability mask included locally",
                     "source_commit":"1f7e974a3411e5dfe40306c76eef05a2f9597617"})
    write_csv(OUT/"l1a_output_manifest.csv",rows)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    stations,annual,inventory,ev,l0=coverage_and_identity()
    density=concurrency(stations,annual,inventory,ev,l0)
    pollutant_and_joint(inventory,l0)
    active,nearest=spatial_identity(stations)
    dem_crosscheck()
    # deterministic checksum verification and source row reconciliation summary
    checks=json.loads((HIST/"checksum_verification.json").read_text())
    if checks.get("problems") or checks.get("files_checked",0)<6000:
        raise RuntimeError("historical source verification did not pass")
    coverage=pd.DataFrame(inventory)
    summary={"site_codes_in_inventory":int(len(inventory)),"pm25_site_codes_2016_2025":int((inventory.combined_hours_all_years>0).sum()),
             "exact_coordinate_groups_with_PM25":int(inventory.loc[inventory.combined_hours_all_years>0,"coordinate_location_id"].nunique()),
             "historical_screen_2022_2025_R":int(inventory.ratified_17520_screen_2022_2025.eq("YES").sum()),
             "historical_screen_2022_2025_RP":int(inventory.combined_17520_screen_2022_2025.eq("YES").sum()),
             "Tier_A_count_L0C":int(ev.tier_proposed.eq("A").sum()),"Tier_B_count_L0C":int(ev.tier_proposed.eq("B").sum()),"Tier_C_count_L0C":int(ev.tier_proposed.eq("C").sum()),
             "L0C_Tier_AB_screen_R":int(l0.tier_A_plus_B_ratified_coverage_pass.eq("YES").sum()),
             "L0C_Tier_AB_screen_RP":int(l0.tier_A_plus_B_combined_coverage_pass.eq("YES").sum()),
             "acquisition_files_verified":checks["files_checked"],"verification_problems":len(checks.get("problems",[])),
             "analysis_rule":"No model fitting, predictions, performance metrics, final split, or test-set materialization."}
    (OUT/"l1a_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    write_output_manifest()
    print(json.dumps(summary,indent=2))


if __name__=="__main__": run()
