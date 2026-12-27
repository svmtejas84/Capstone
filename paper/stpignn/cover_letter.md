# Cover letter: Environmental Modelling & Software

Dear Editor,

Please consider our manuscript, "ST-PIGNN: a physics-informed GRU-graph transformer for station-level PM2.5 forecasting in data-rich and data-sparse cities", for publication in *Environmental Modelling & Software* as a research article.

The manuscript presents ST-PIGNN, a physics-informed GRU-graph transformer, and tests it in six cities. Its individual parts have precedents; the contribution is their combination and the way it is tested. It had the lowest 1 h error of all models compared in London, Tokyo and Nagoya on 2026 tests that were scored once. In data-sparse Bengaluru it lost to our earlier and smaller GINE-GRU. We registered the prediction that data-rich and data-sparse cities would keep differing in this way and tested it in Tokyo, Nagoya, Matsue and Lucknow. The prediction failed, and we report that. We also tested the physical components against matched controls and report where they did not help, and where LightGBM is more accurate. A separate set of features, which describes each reading as a departure from the station's recent normal, improves LightGBM in Bengaluru by 2-5%, confirmed in a registered test on 2019-2021. The article ends with an application to exposure-aware routing. The registered primary claim, beating the best reference model, was not met in London. The code, registered protocols and result files are public.

**Related submission.** The manuscript extends a six-page conference paper by the same authors, "Causal Graph-Recurrent PM2.5 Forecasting Across Data-Sparse and Data-Rich Cities", which is under review and cited in the manuscript. The two share the comparison of data-rich London with data-sparse Bengaluru. The conference paper introduced the GINE-GRU (called ST-PIGNN there) and the leakage-safe protocol, with results for Bengaluru and for London in 2024 and 2025. It also reported that model's graph, wind-penalty and terrain controls, its attribution, the scaling defect in its graph layer, and its test with forecast weather. The following are new here:

- the GRU-graph transformer and its variants;
- the 2026 tests in London and Bengaluru, and the registered test in Tokyo, Nagoya, Matsue and Lucknow;
- comparisons with LightGBM, DCRNN, Graph WaveNet and a GRU-transformer;
- the retrained transport controls, with a pass mark fixed in advance;
- the departure-from-normal features and their registered confirmation on 2019-2021;
- the slope-aware routing application;
- the attribution, terrain and forecast-weather tests of LightGBM and the GRU-transformer.

Results taken from the conference paper are marked in the text and in Tables 9, B.14, B.15, B.16 and C.17 and Figures 8 and 9. None is presented as new. No figure is reused; the figures that show earlier GINE-GRU results were redrawn. We can provide the conference manuscript on request.

The manuscript has not been published elsewhere and is not under consideration by another journal.

Sincerely,
Tejas V K (corresponding author), on behalf of all authors
Department of Computer Science and Business Systems, Nitte Meenakshi Institute of Technology, Bengaluru, India
