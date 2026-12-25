# Bengaluru forward test: LightGBM + departure features vs LightGBM (scored once)

Pre-registered in `london/docs/PROTOCOL_V4_FORWARD.md`. Frozen protocol v4 boosters (hashes checked), 5-seed ensembles; period 2026-12-01T00:00:00Z to 2026-12-22T23:00:00Z, never used before.

| Horizon | Pairs | Persistence | LightGBM | LightGBM + departure | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|---|---|---|---|
| 1 h | 3190 | 8.984 | 7.353 | 7.114 | -0.239 | [-0.370, -0.108] | 1.000 | 5/5 | inconclusive |
| 3 h | 3190 | 12.762 | 9.323 | 8.754 | -0.569 | [-0.726, -0.422] | 1.000 | 5/5 | inconclusive |
| 6 h | 3190 | 15.835 | 10.612 | 9.911 | -0.701 | [-0.940, -0.437] | 1.000 | 5/5 | inconclusive |
| 12 h | 3190 | 16.201 | 11.531 | 10.785 | -0.746 | [-1.044, -0.096] | 1.000 | 5/5 | inconclusive |
| 24 h | 3190 | 11.781 | 11.159 | 10.781 | -0.378 | [-0.508, -0.195] | 1.000 | 5/5 | inconclusive |

Exact sign-flip p over all block sign patterns (before Holm): 1 h 0.2500, 3 h 0.2500, 6 h 0.2500, 12 h 0.2500, 24 h 0.2500. The forward rule uses the larger of this and the Monte Carlo p.

## By year (descriptive, no test)

| Horizon | Year | Pairs | LightGBM | LightGBM + departure | A − B |
|---|---|---|---|---|---|
| 1 h | 2026 | 3190 | 7.353 | 7.114 | -0.239 |
| 3 h | 2026 | 3190 | 9.323 | 8.754 | -0.569 |
| 6 h | 2026 | 3190 | 10.612 | 9.911 | -0.701 |
| 12 h | 2026 | 3190 | 11.531 | 10.785 | -0.746 |
| 24 h | 2026 | 3190 | 11.159 | 10.781 | -0.378 |
