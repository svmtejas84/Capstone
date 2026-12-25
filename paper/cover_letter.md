# Cover letter: Environmental Modelling & Software

Dear Editor,

Please consider our manuscript, "Departure-from-normal learning and transport-scaled graph networks for multi-horizon PM2.5 forecasting in sparse and dense monitoring networks", for publication in *Environmental Modelling & Software* as a research article.

The manuscript proposes a departure-from-normal (DN) representation for station-level PM2.5 forecasting, and ST-PIGNN v2, a graph network conditioned on along-wind transport and advection time. We built both with a leakage-safe pipeline in Bengaluru, a sparse network, and London, a dense one. In Bengaluru, the DN representation lowers the error of a tuned gradient-boosting model by 2–5% at every horizon from 1 to 24 h. This holds in a pre-registered confirmation on three years that the work had never used, with the models frozen. The code, frozen model selections and pre-registration records are public.

**Related submission.** This manuscript extends a six-page conference paper by the same authors, "Causal Graph-Recurrent PM2.5 Forecasting Across Data-Sparse and Data-Rich Cities". That paper is currently under review and is cited in the manuscript.

The conference paper introduced ST-PIGNN v1, the leakage-safe protocol and a London replication on 2025. The following are new in this manuscript:
- the departure-from-normal representation and DN-GBM;
- ST-PIGNN v2 and its hybrid with gradient boosting;
- comparisons with LightGBM, cross-station attention, DCRNN and Graph WaveNet;
- untouched 2026 tests in both cities;
- the pre-registered 2019–2021 confirmation;
- the explanation of the new models;
- the DN feature ablation, the per-station and pollution-regime analysis of the gain, and the cost and practical-guidance analysis.

No figure from the conference paper is reused. Three of its results are summarised, with citation, in the development-findings section, because they motivated the new methods: the 15-method Bengaluru benchmark on an earlier, exploratory test period (Table 9, adapted from the conference paper's Table I), the design-choice contrasts for ST-PIGNN v1 (Table 10, adapted from its Table III), and the ST-PIGNN v1 rows of the London 2025 table (Table 11), and the v1-versus-ridge differences of its 2024 test, quoted in the text. Each is labelled "adapted from" the conference paper, and none is presented as a new result. We can provide the conference manuscript to the editor and reviewers on request.

The manuscript has not been published elsewhere and is not under consideration by another journal.

Sincerely,
Tejas V K (corresponding author), on behalf of all authors
Department of Computer Science and Business Systems, Nitte Meenakshi Institute of Technology, Bengaluru, India
