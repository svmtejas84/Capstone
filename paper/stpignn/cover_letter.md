# Cover letter: Environmental Modelling & Software

Dear Editor,

Please consider our manuscript, "ST-PIGNN: a physics-informed GRU-graph transformer for station-level PM2.5 forecasting in data-rich and data-sparse cities", for publication in *Environmental Modelling & Software* as a research article.

The manuscript presents ST-PIGNN, a physics-informed GRU-graph transformer, and compares it with our earlier GINE-GRU and published models in data-sparse Bengaluru and data-rich London. Its individual parts have precedents; the contribution is their combination and the way it is tested. In Bengaluru the transformer overfitted, and the compact GINE-GRU had a lower mean absolute error than DCRNN and Graph WaveNet at every horizon. In London the transformer had the lowest 1 h error of all models compared. We tested the physical components against matched controls and report where they did not help.

Four further cities (Tokyo, Nagoya, Matsue and Lucknow) serve as supporting evidence. The transformer's short-range advantage recurred in the first three. Our registered prediction that station density decides the better architecture failed, and we report that. The registered primary claim, beating the best reference model, was not met in London; LightGBM remained a strong reference. The article ends with an application to exposure-aware routing. The code, registered protocols and result files are public.

**Related submission.** The manuscript extends a six-page conference paper, "Causal Graph-Recurrent PM2.5 Forecasting Across Data-Sparse and Data-Rich Cities", which is under review and cited in the manuscript. That paper has three further authors (Mounanjali L, Punati Hitesh and Tharun P) who are not authors of this manuscript. The two share the comparison of data-rich London with data-sparse Bengaluru. The conference paper introduced the GINE-GRU (called ST-PIGNN there) and the leakage-safe protocol, with results for Bengaluru and for London in 2024 and 2025. It also reported that model's graph, wind-penalty and terrain controls, its attribution, the scaling defect in its graph layer, and its test with forecast weather. The following are new here:

- the GRU-graph transformer and its variants;
- the 2026 tests in London and Bengaluru, and the registered test in Tokyo, Nagoya, Matsue and Lucknow;
- comparisons with LightGBM, DCRNN, Graph WaveNet and a GRU-transformer;
- the retrained transport controls, with a pass mark fixed in advance;
- the departure-from-normal features in the appendix and their registered confirmation on 2019-2021;
- the slope-aware routing application;
- the attribution, terrain and forecast-weather tests of LightGBM and the GRU-transformer.

Results taken from the conference paper are marked in the text and in Tables 8, B.13, B.14, B.15 and C.16 and Figures 7 and 8. None is presented as new. No figure is reused; the figures that show earlier GINE-GRU results were redrawn. We can provide the conference manuscript on request.

The manuscript has not been published elsewhere and is not under consideration by another journal.

Sincerely,
Tejas V K (corresponding author, tejasvk3000@gmail.com), on behalf of both authors
Department of Computer Science and Business Systems, Nitte Meenakshi Institute of Technology, Bengaluru, India
