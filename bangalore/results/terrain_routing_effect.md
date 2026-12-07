# Terrain effect on routing doses (Bengaluru, SRTM)

Road graph: 392,151 directed edges; 154,902 nodes with SRTM elevation. Share of road length steeper than 2/4/6/10%: 2% 33.8%, 4% 11.3%, 6% 3.5%, 10% 0.4%.

300 random origin-destination pairs 2-8 km apart, uniform 1 µg/m³ concentration (terrain effect only).

| Mode | Flat model under-estimates true dose (mean / p90 / max) | Least-dose route changes | Dose saved by terrain-aware route (mean / p90 / max) | Mean climb on route |
|---|---|---|---|---|
| walking | 12.0% / 17.1% / 25.7% | 87% of trips | 0.91% / 2.13% / 5.26% | 67 m |
| cyclist | 13.7% / 27.6% / 50.0% | 96% of trips | 4.89% / 10.57% / 17.25% | 67 m |
