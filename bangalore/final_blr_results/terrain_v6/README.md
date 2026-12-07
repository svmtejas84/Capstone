# Terrain v6: SRTM terrain in the Bengaluru final model (7 December 2026)

This study tests the V5 final model (ST-PIGNN + daily lag) with real terrain: SRTM ground elevation and valley/hill position (TPI) as node channels, plus hourly edge features. The edge features are the height difference, the ridge barrier, wind × grade, distance in km and the wind along the arc.

There are two controls. `lag24_tscaled` has the same edges with no terrain. `lag24_terrain_shuffled` has the real terrain values assigned to the wrong stations. Each variant was trained with 5 seeds at 5 horizons using the V5 learning rates and training loop.

* `train_terrain.py`: training (`--stage smoke|train`). Run from `bangalore/` with `PYTHONPATH=.:../london/model`.
* `compare.py`: validation and exploratory test scores, plus paired tests against V5 lag24. Output goes to `TERRAIN_RESULTS.md` and `TERRAIN_RESULTS.json`.
* `training/`: checkpoints, with a `COMPLETE.json` per cell. `predictions/`: 5-seed ensembles. `logs/train.log`: the training log.

**Result:** real terrain never beats shuffled terrain, and V5 stays the final model. The full cross-city write-up is `london/docs/TERRAIN_STUDY.md`.
