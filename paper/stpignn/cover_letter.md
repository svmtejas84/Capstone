# Cover letter: Environmental Modelling & Software (provisional until the four-city test is scored)

Dear Editor,

Please consider our manuscript, "ST-PIGNN: physics-informed graph learning for station-level PM2.5 forecasting in data-rich and data-sparse cities", for publication in *Environmental Modelling & Software* as a research article.

The manuscript presents ST-PIGNN, a forecasting framework with two network architectures, and tests it with one protocol in data-rich London and data-sparse Bengaluru. In London its GRU-graph transformer had the lowest 1 h error of all models compared on a 2026 test that was scored once. In Bengaluru its smaller GINE-GRU with a daily lag had a lower error than DCRNN, Graph WaveNet and a transformer at every horizon from 1 to 24 h, in tests designed after scoring and labelled post hoc. We tested the physical components against matched controls and report where they did not help. We also report where LightGBM is more accurate, and that the registered primary claim, beating the best reference model, was not met in London. The code, registered protocols and result files are public.

**Related submission.** The manuscript extends a six-page conference paper by the same authors, "Causal Graph-Recurrent PM2.5 Forecasting Across Data-Sparse and Data-Rich Cities", which is under review and cited in the manuscript. The two share the setting of a data-rich and a data-sparse city. The conference paper introduced the GINE-GRU (called ST-PIGNN there) and the leakage-safe protocol, with results for Bengaluru and for London in 2024 and 2025. It also reported that model's graph, wind-penalty and terrain controls, its attribution, the scaling defect in its graph layer, and its test with forecast weather. The following are new here:

- the GRU-graph transformer and its variants;
- the 2026 tests in both cities;
- comparisons with LightGBM, DCRNN, Graph WaveNet and a GRU-transformer;
- the retrained transport controls, with a pass mark fixed in advance;
- the attribution, terrain and forecast-weather tests of LightGBM and the GRU-transformer.

Results taken from the conference paper are marked in the text and in Tables 6, B.10, B.11, B.12 and C.13 and Figures 6 and 7. None is presented as new. No figure is reused; the figures that show earlier GINE-GRU results were redrawn. We can provide the conference manuscript on request.

The manuscript has not been published elsewhere and is not under consideration by another journal.

Sincerely,
Tejas V K (corresponding author), on behalf of all authors
Department of Computer Science and Business Systems, Nitte Meenakshi Institute of Technology, Bengaluru, India
