# Four-city test: does the data-rich vs data-sparse pattern repeat?

Fixed on 26 December 2026, before any pollution reading from these cities was looked at. Later changes go under "Amendments" with
date and reason; nothing above that line changes.

## Question

On the 2026 tests, the GRU-graph transformer had the lower error of the two ST-PIGNN architectures in London (46 stations) and the
GINE-GRU with daily lag had the lower error in Bengaluru (15 stations). One city of each kind cannot support a statement about
data-rich and data-sparse cities. Tejas chose (26 Dec 2026) to test two more of each.

## What was known when this was fixed

* Only file listings, station names and coordinates, and the timestamps of readings (`coverage.py` does not load the value
  column). The station scan opened one daily file per location to get its name and coordinates; those files also hold readings,
  which were neither displayed, saved nor used. The raw files were downloaded unopened.
* The London and Bengaluru results, which are where the expected pattern comes from.

## Cities (`coverage.py`, `choose_cities.py`; counts only)

* **Candidates**, named before their coverage was checked: Delhi and Mumbai; Chennai, Patna, Lucknow and Jaipur.
* **Stations:** regulatory monitors (CPCB network) on OpenAQ within 35 km of the city centre. Ids with the same site name and
  operator within 3 km are one station.
* **Network stations:** at least 2,000 hours with PM2.5 in training, and at least 25% of hours in both validation and test.
* **Data-rich:** at least 30 network stations. **Data-sparse:** 5 to 15 (the graph needs 5). Take the two rich cities with the most
  stations and the two sparse cities with the fewest; ties go to fewer training station-hours.

| City | Kind | Stations | Training station-hours | Test station-hours |
|---|---|---|---|---|
| Delhi | rich | 54 | 587,275 | 269,630 |
| Mumbai | rich | 36 | 203,518 | 161,984 |
| Jaipur | sparse | 6 | 46,584 | 29,211 |
| Lucknow | sparse | 5 | 51,972 | 25,126 |

Not chosen: Chennai (6 stations, 48,334 training station-hours) and Patna (7). Their readings stay unread.

**Known limits.** The OpenAQ archive has no CPCB data from November 2022 to mid-February 2025, and thin data in parts of 2021 and
2022, in every one of these cities (and in Bengaluru). "Data-rich" here therefore means many stations, not a gap-free record.
Rich and sparse cities also differ in climate, size and pollution level, so four more cities can show whether the pattern
repeats, not that station density causes it.

## Data

* **Periods**, as in Bengaluru: training 2020-01-01 to 2025-06-29 (Bengaluru started in 2022; the earlier years make up for the
  gap), validation 2025-07-01 to 2026-03-28, **test 2026-04-01 to 2026-11-30**. 24 h embargo before validation and test. Nothing
  from 23 December 2026 onward is requested, because of the forward test.
* **Pollutants:** PM2.5, PM10 and NO2 (ppb × 1.88). UTC hour = floor(archive time − 15 min); hourly mean of accepted readings.
  Accepted: 0 ≤ PM < 999 and 0 ≤ NO2 < 500 µg/m³ (999 and above are monitor ceiling codes). Bengaluru's limit of 500 is not used,
  because Delhi can exceed it. Runs of 24 or more identical hourly values are removed as a stuck monitor.
* **Weather:** ERA5 from Open-Meteo's public S3 copy, bilinear at each station: 10 m wind, temperature, humidity, surface pressure
  (from sea-level pressure and elevation) and precipitation. Elevation: Copernicus DEM 90 m. ERA5 is reanalysis, not a forecast.
* **Layout, causal lag, scaling:** as London (`build_arrays.py`). Every network station is an input and every observed
  station-hour is scored (the Bengaluru rule).

## Models (code and grids unchanged from protocol v4)

| Model | Chosen on validation at seed 11, per horizon |
|---|---|
| GRU-graph transformer (`train_v4.py`) | lookback {24, 48} × LR {3e-4, 1e-3} × wind penalty {0, 0.1} |
| GINE-GRU with daily lag (`train.py`, stages lr and lag) | LR {1e-4, 3e-4, 1e-3, 3e-3} |
| DCRNN, Graph WaveNet (`train_st_baselines.py`) | LR {3e-4, 1e-3} |
| LightGBM (`lgbm.py`) | objective {l2, l1} × leaves {31, 127} |
| Ridge; persistence as a reference (`baselines.py`) | none |

Both architectures run in all four cities. Horizons 1, 3, 6, 12 and 24 h; seeds 11, 23, 37, 51 and 79; forecasts are 5-seed means.

## Decision rule

A beats B at a horizon when the 7-day block-bootstrap 95% CI of the MAE difference is below 0, the sign-flip p is below 0.05 after
Holm correction over the 5 horizons, and all 5 seeds of A beat the 5-seed ensemble of B (`london/model/analyze.py`).

* **Primary, per city:** the GRU-graph transformer beats the GINE-GRU in a rich city, and the GINE-GRU beats the GRU-graph
  transformer in a sparse city, at **both 1 h and 3 h**. That city then supports the pattern.
* **The pattern repeats** if all four cities support it. It **partly repeats** if at least one city of each kind supports it and no
  city shows the opposite result at 1 or 3 h under the same rule. Otherwise it **does not repeat**.
* **Secondary, reported whatever the outcome:** each architecture against LightGBM, ridge, DCRNN and Graph WaveNet at all five
  horizons, and the primary comparison at 6 to 24 h.
* All four selections are frozen and committed before any test period is scored. Each city is scored once. No model, setting, city
  or rule changes after that, and all four cities are reported.

## Amendments

**1 (26 December 2026, before any model was fitted or any validation or test reading was examined): readings of exactly 0 are
rejected** for PM2.5, PM10 and NO2. The first build of Jaipur and Lucknow showed that zeros in the training period are outage codes:
at Jaipur's Police Commissionerate 71% of 2021 readings are 0 for PM2.5, PM10 and NO2 alike, and 96% of its and
79-85% of the other two long-running Jaipur stations' PM2.5 zeros coincide with a PM10 of 0, while values between 0 and 2 are
almost absent. Only training-period values were looked at. The accepted range is now 0 < PM < 999 and 0 < NO2 < 500. The city and
station choice stands as fixed above: it used timestamp counts, which include these hours, so true coverage is lower. Bengaluru's
arrays keep their zeros (its rule was fixed earlier).

**2 (26 December 2026, before any model was trained on any of the four cities): the data-rich pair is being replaced.** Tejas asked
for cities whose records are actually rich, because Delhi and Mumbai share the November 2022 to February 2025 gap. Their readings
had been opened and built into arrays (training-period quantiles, station medians and mean wind were looked at), but no model was
trained or scored on them. Delhi and Mumbai are withdrawn. The selection rule for the new pair and the pair itself are added here,
from timestamps only, before their readings are opened. Jaipur and Lucknow stay, with the same archive gap, and may train
meanwhile. No city is selected, frozen or scored until all four are fixed.

**3 (26 December 2026, before any reading from the new cities was opened and before any model was trained): Tokyo and Nagoya are the
data-rich pair.** Chosen from station metadata and timestamps only (`choose_rich.py`; the value column is not loaded).

* **Search.** 35 cities outside India with OpenAQ stations, London excluded, were compared by days with files per year. Ids that
  also report PM1 were left out as low-cost sensors. Tokyo, Osaka, Nagoya and Bangkok were the only four with at least 30 stations
  that reported on most days of 2024, 2025 and 2026, and their hourly timestamps were then checked.
* **Rule.** A station qualifies with PM2.5 in at least 75% of the hours of each of training, validation and test. A city needs 30
  qualifying stations. Take the cities with the most, one per country if two countries qualify. The network is the 50 qualifying
  stations nearest the centre, close to London's 46.

| City | Stations | Qualifying | Median share of hours, training / validation / test |
|---|---|---|---|
| **Tokyo** | 161 | 149 (50 used) | 87% / 86% / 89% |
| **Nagoya** | 63 | 52 (50 used) | 87% / 87% / 90% |
| Osaka | 95 | 40 | 66% / 87% / 90% |
| Bangkok | 77 | 0 | 63% / 64% / 87% |

  Bangkok was preferred for a second country but no station reaches 75%. It was checked before the other three; the 75% threshold
  and the one-per-country preference had been written into the script before that.
* **Training starts on 2023-08-01** in the rich cities, when these stations entered the archive. Validation and test dates are the
  same in all four cities. Training holds about 733,000 (Tokyo) and 729,000 (Nagoya) station-hours, against 43,000 (Jaipur) and
  51,000 (Lucknow).
* **Data rules.** Japanese stations report NO2 in ppm (× 1,880) and no PM10; the PM10 channel is then marked missing throughout.
  A city that reports PM2.5 in whole µg/m³ (at least 95% of non-zero training readings) keeps zeros, which then mean below 0.5
  µg/m³; elsewhere amendment 1 applies. All else is unchanged, and the Jaipur and Lucknow arrays are unaffected.
* **In the decision rule, "rich city" now means Tokyo and Nagoya.** Everything else in it stands.
* **Limits.** Both rich cities are Japanese and both sparse cities are Indian, so station density, record completeness, country,
  pollution level and monitor type all differ together. If the pattern repeats, it repeats across these kinds of city; the test
  cannot say which of those differences causes it.

**4 (26 December 2026, before any reading from the new city was opened, and before any model was trained on Jaipur or Lucknow):
Matsue, Japan, replaces Jaipur as the second data-sparse city.** After amendment 3 both rich cities were Japanese and both sparse
ones Indian. Tejas asked for different cities, so that country and data richness are not the same split. No rich city qualified in a
second country, so the sparse pair changes.

* **Which Indian city leaves:** Jaipur, second in the original count-based ranking (6 stations against Lucknow's 5). Its readings had
  been opened for amendment 1, but no model was trained on it. Nothing seen in the readings entered this choice.
* **Which Japanese city enters** (`choose_sparse.py`, timestamps only): the prefectural capitals other than Tokyo, Nagoya and Osaka
  with 5 to 10 PM2.5 stations listed within 35 km (13 of 44) had their hours checked, with the periods and the 75% station rule of
  amendment 3. Of the cities with at least 5 qualifying stations, take the one with the fewest; ties go to fewer training
  station-hours. This is **Matsue**: 5 qualifying stations, 73,859 training and 25,946 test station-hours.
* **Decision rule:** "sparse city" now means Lucknow and Matsue. The rest is unchanged, and "at least one city of each kind" keeps
  its meaning.
* **Data-sparse means few stations.** Matsue's record is as complete as Tokyo's; Lucknow's also has the long archive gap. Matsue
  against Tokyo and Nagoya is therefore the cleaner contrast: same country and monitoring network, 5 stations against 50.
  Lucknow shows whether the result holds in another country with a patchier record.
* **Limits.** There is no rich city outside Japan in this test (London is the only other one), and Matsue is also smaller and more
  rural than Tokyo and Nagoya. Its five stations cover the surrounding region, not only the city.
* This is the last city change.
