# Stage 0 protocol: does the wind help ST-PIGNN v2?

Fixed on 25 December 2026, before any Stage 0 model was trained. Approved by Tejas the same day. Later changes are
appended under "Amendments" with date and reason; nothing above that line changes.

## Question

At 1 h in London, does ST-PIGNN v2 with the real wind and station map beat (a) v2 with shuffled wind and (b) v2 with
swapped station positions? Until now no control separated v2's transport physics from its attention.

## Data

Protocol v4 London arrays, unchanged: train 2021-2024, score 2025 validation, the same stations and station-hours.
The 2026 test stays closed; the code refuses to read it. 2025 was already used to choose v2's settings, so this is a
development check, not a confirmatory test. It decides what is tested next, not what the paper claims.

## Versions

The reference is the five frozen protocol v4 checkpoints per horizon (not retrained). Seven versions are trained at
1, 3 and 6 h. All have the same inputs, hidden size, lookback and initial weights per seed.

| Version | Change |
|---|---|
| `shuffled_wind` | Transport wind permuted across hours within each month, the whole field together, also in the penalty |
| `swapped_map` | Station positions permuted between stations; graph, distances and bearings follow |
| `distance_only` | Wind-derived transport features set to 0 |
| `no_transport` | No distance, wind or neighbour graph: local messages come from all stations equally |
| `self_only` | Self loops and self-attention only |
| `raw_metres` | Distance feature in metres instead of tens of km |
| `no_embedding` | No learned station embedding |

* The ordinary weather inputs, wind included, stay real in every version. Only the transport use of wind is tested.
* Each training seed has its own fixed shuffle (generator seed 7000 + training seed).
* The network-mean input stays in every version, so `self_only` still sees that one network summary.
* v2's chosen penalty weight is 0 at 1 and 3 h and 0.1 at 6 h. It is 0 in the three versions without wind.

## Training

The protocol v4 loop, unchanged: AdamW, batch 512, up to 30 epochs, patience 5, selection from epoch 10. Learning rate
from {3e-4, 1e-3} per version and horizon at seed 11, then seeds 23, 37, 51 and 79. In total 126 fits. Lookback and
penalty weight are those selected for the real v2, which can favour the reference slightly.

## Pass mark

Real v2 must beat **both** `shuffled_wind` and `swapped_map` at 1 h. Each comparison needs all four:

1. the 7-day block-bootstrap 95% CI of the ensemble MAE difference is below 0;
2. the sign-flip p, Holm-corrected over 1, 3 and 6 h, is below 0.05;
3. at least 4 of 5 matched seeds are better (real seed s against control seed s);
4. the gain is at least 0.5% of the control's MAE.

Everything else is secondary and is reported whatever it shows.

## What follows

* **Pass:** fix the v2 design, then pre-register the new-city test before any new-city reading is pulled.
* **Fail:** the physics claim is dropped and DN-GBM leads the paper. v2 is not adjusted and tried again.
* `no_embedding` replaces the embedding in the new-city design if its 1 h ensemble MAE is at most 0.5% worse.

## Amendments
