# London graph and tensor dry run (2021) — 2026-12-05

**Status: plumbing check only.** No splits, scalers, model fits or concentration statistics. The 25-code network, channels, 12 h window and Bengaluru 4-NN graph rule are *candidates* pending supervisor review (`docs/UNRESOLVED_L1B_DECISIONS.md`). Command (CPU, from repository root):

```sh
CUDA_VISIBLE_DEVICES= PYTHONPATH=london/.deps python london/scripts/dryrun_graph_tensor.py --year 2021
```

Full output: `dryrun_2021.json`.

## Builds cleanly
- Tensor `[8760 h, 25 stations, 16 channels]`, float32, 13.4 MiB, all finite. Complete hour grid, no missing station-hours.
- Channels: value / ratified mask / hours-since-last-ratified for PM2.5, PM10, NO2; six ERA5 fields; DSM elevation (static, constant per station).
- ERA5 present for 100% of station-hours, no non-finite values.
- Graph: 25 nodes, 100 directed edges (UTM 30N), edge lengths 1.1–9.9 km (median 3.0 km), no duplicate coordinates, all bearings finite, one weakly connected component.
- All 8,748 12-hour windows have at least one next-hour PM2.5 target (147,180 target station-hours).

## Needs a decision before training
1. **4 of the 25 "primary" stations have no ratified PM2.5 at all in 2021**: BQ7, BX2, CW3, LB4. The L0C screen is over two years, so a 2021 train period effectively has 21 PM2.5 stations. PM10 is absent at 5 stations and NO2 at 4 for the whole year.
2. **BY7 receives no graph messages.** With the Bengaluru rule (station → its 4 nearest; adjacency `[dst, src]`), BY7 in the far south-east is nobody's nearest neighbour, so in-degree is 0 and it only sees its own history. The graph is not strongly connected. Options: symmetrise edges, use a receiver-side k-NN, or accept it.
3. **Negative ratified values**: 498 PM2.5, 113 PM10, 385 NO2 hours in 2021. The target/input negative policy is still open.
4. **Long gaps**: longest stretch without a ratified PM2.5 value at a station is 4,570 h (~190 days). The age channel needs a cap or a normalisation rule.
5. In 2021 every observed hour is ratified (R), so R-only vs R+P makes no difference for this year; later years should be checked once ERA5 is complete.
