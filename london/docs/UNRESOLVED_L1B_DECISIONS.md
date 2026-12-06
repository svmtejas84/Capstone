> **Closed 2026-12-06.** Every item below is decided in `LONDON_PROTOCOL_V1.md`.

# L1B supervisor decision register

No item below is resolved by writing this protocol candidate. Decide and version these before L2 implementation or final test partition materialization. Evidence references: [L1A report](../results/l1a/L1A_REPORT.md), [L0C report](../results/gate_l0c/GATE_L0C_REPORT.md), [licensing review](../results/l1a/licensing_review.md), [feature registry](LONDON_FULL_FEATURE_REGISTRY_CANDIDATE.md).

| Decision | Evidence and consequence | Candidate recommendation |
|---|---|---|
| Measurement standard and primary sites | Tier A=0, Tier B=27 of old 35; 25 Tier B meet R-only two-year nonnegative screen. Exact historical model/correction dates remain incomplete. | Approve a clearly qualified Tier B analysis only if this uncertainty is acceptable; do not label the network certified equivalent. |
| QA and signed values | 25 Tier A+B R-only versus 27 R+P passers; ratified negative PM25 exists. | R-only primary; retain P and signed raw values; specify target/input negative policy before tensors. |
| Physical identities | 158 source codes are not verified unique locations; BQ9/BX9 and KC1/KF1 share exact coordinates. | Obtain dated provider identity history or hold all ambiguous aliases together; never count them as independent geography by default. |
| Full pollutant registry | PM10+NO2 observed with R PM25 at 69.4% of 25-site hours; SO2 0.54%, CO 0%; FINE method unresolved, PM1/TSP/DUST no R. | Freeze scientifically suitable channels with explicit sparse masks, unit and QA review. Do not force complete-case sites or claim that every archived species contributes. |
| Architecture/input interface | London Full value/mask/age channels widen the 18-input, 43,393-parameter Bengaluru model. | Approve exact first-layer input adaptation and parameter/fairness treatment; keep GINEConv–GRU backbone structure fixed unless separately authorized. |
| Weather information set | ERA5/ERA5-Land are delayed reanalyses; no London weather acquired; Bengaluru shared one station-0 wind series. | Choose retrospective reanalysis versus operational issue-time evaluation, release cutoff, spatial assignment, wind convention and missingness before acquisition. |
| DSM | GLO-30 is a 2021 digital surface model with 254/254 samples, not terrain. | Decide whether its static value is a primary input and how historical relocations affect sampling. |
| Chronology | L1A schedules A/C differ in early-network size and 2025 R availability; 24 h embargo proposed. | Pick one exact UTC train/validation/test schedule, carry-in and embargo from masks only; no concentration or model outcomes. |
| Geographic test | 25-site network is roadside-heavy and clustered; physical aliases unresolved. | Choose fixed unseen-location set and strict cold-start history rule before fitting; use site types/geography/masks only. |
| Density | With five held-out locations, at most 20 of 25 remain for training; effective concurrency changes by year. | Freeze 5/10/15/20 nominal levels only if mask and type balance support them in one period; fix balanced subset generator and repeats. |
| Graph and controls | Corrected Bengaluru used directed 4-NN, half-angle 37.5°, shared station-0 wind. | Approve coordinate CRS/bearings, held-out-node attachment, London wind field, λ search and Laplacian strength calibration before fitting. |
| Baselines and statistics | Full-information parity across neural models is needed; PM-only references have less information. | Freeze statistical/neural families, primary contrast family, MAE, Holm correction, paired CI block scheme and random seeds. |
| Compute and failure policy | Fit time and VRAM not measured for wider input or density matrix. | Approve resource envelope after training-only/synthetic pilot; retain failed cells and stop before test if matrix cannot be completed. |
| LAQN rights | API v1.1 clause 9 restricts third-party API data sharing; manual CSV applicability, aggregate/model output rights unresolved. | Continue local educational analysis with raw private; obtain written provider interpretation before sharing data or publishing disputed outputs. |

The supervisor must explicitly authorize the frozen protocol and the next phase. L1B itself authorizes documentation only, not L2, L3, training, or test evaluation.
