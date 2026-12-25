# Protocol v4 forward test: the departure features on data that did not exist when the models were frozen

Fixed on 25 December 2026 (08:45 UTC), before any value from the forward window was read. Every later change is
appended under "Amendments" with its date and reason; nothing above that line changes.

## Why

The backcast (`docs/PROTOCOL_V4_BACKCAST.md`) confirmed the Bengaluru gain on untouched earlier years. A reviewer
can still ask whether the gain holds on the future. Tejas asked (25 Dec 2026) for the forward test as well: "do
forward, whatever you need to make it work and make it airtight for the journal". This test is prospective: when
this file was committed, most of the forward window had not happened yet.

## Frozen models

The same boosters as the backcast, unchanged since commit 64e7568 (per-file SHA-256 in
`results/protocol_v4_backcast/frozen_models.json`; the scoring script refuses any other file):

* **A: LightGBM + departure features** (`lgbm_departure/h*_seed*.txt`)
* **B: LightGBM** (`lgbm/h*_seed*.txt`), the protocol v4 baseline

Persistence is reported as a reference. Code is frozen at the commit that adds this file, apart from the data
pull and build scripts for the forward window, which may be finished afterwards but may not change any model,
feature definition, statistic or rule. Those scripts must reproduce the protocol v4 rows before the window exactly
(a check that reads no forward value) before scoring.

## Forward window

**23 December 2026 00:00 UTC to 28 February 2027 23:00 UTC**, both cities. The 24 h embargo at the start applies.
The window starts the hour after the last hour any earlier round used (Bengaluru v4 test ended 22 Dec 2026). In
London the rows from 1 November to 22 December 2026 have never been used either; they serve as input history only.

## Data

All statistics come from the protocol v4 training fits, unchanged. Rows up to the end of the v4 arrays are copied
from them byte for byte.

* **Bengaluru:** stations from the public OpenAQ archive (as in the backcast, 15-minute timestamp correction), the
  15 v4 network stations; weather from Open-Meteo (same request as `scripts/pull_weather.py`). Scoring: every
  observed station-hour (the Bengaluru v4 test rule).
* **London:** LAQN through the pipeline's own fetch (R and P values accepted, as v4), the 46 v4 network stations;
  ERA5 from CDS with the v4 request. Scored stations: network stations with at least 50% valid PM2.5 hours in the
  window (the v4 rule, from the observation mask only).

**When:** data are pulled once, on or after **10 March 2027** (OpenAQ archive, Open-Meteo and ERA5 all lag the
real time by about a week), and the window is scored once, with one command (`london/model/run_forward.sh`).
Nobody reads a forward-window value before then: no plots, no summaries, no partial scores.

## Decision rule (fixed now)

* **Primary (Bengaluru):** A beats B at a horizon when the paired 7-day block-bootstrap 95% CI of the MAE
  difference (A − B) is below 0, the sign-flip p (Holm over the 5 horizons) is below 0.05, and all 5 seeds of A
  beat B's ensemble. "Confirmed forward" only if this holds at all 5 horizons; otherwise the paper states where it
  holds and where it does not.
* **Secondary:** London with the same rule.
* The window is about 9.5 weeks, so the bootstrap has fewer independent blocks than the 2026 test; the paper
  reports the window length next to the result.
* Scored once. If a data source fails, the window is not changed; an amendment records what failed before any
  score is computed.

## Amendments

**1 (25 Dec 2026, before any forward-window value was read): stricter p value and the London raw files.**
* A dry run on 1-22 Dec 2026 (already scored in v4) showed that with few weekly blocks the Monte Carlo sign-flip p
  of `analyze.paired` can come out near 0 when every block has the same sign, because the all-positive pattern can
  miss the observed value by rounding. For the forward test the scoring script also computes the exact sign-flip p
  over every block sign pattern, and the rule uses the larger of the two before Holm. With about 10 blocks the
  smallest possible exact p is 2/1024, so a horizon can still pass after Holm.
* London rows up to the end of the 6 Dec 2026 LAQN files come from those files (the ones v4 used); the new pull only
  adds later hours (`pipeline/forward_data.py`). The rebuilt 15 Jan - 31 Oct 2026 rows must equal v4's exactly.
* One command does everything: `bash london/model/run_forward.sh` (it refuses to run before 10 March 2027);
  `--dry-run` exercises the same chain on already-scored data.
