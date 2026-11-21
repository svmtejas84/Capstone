# London notebooks — future canonical experiment entry points

**Current state: L1B architecture planning only.** No executable `.ipynb` training notebook exists or is authorized yet. The proposed notebook names and responsibilities are in [NOTEBOOK_EXPERIMENT_ARCHITECTURE.md](../docs/NOTEBOOK_EXPERIMENT_ARCHITECTURE.md); the candidate scientific plan is [STPIGNN_LONDON_FULL_PROTOCOL_CANDIDATE.md](../docs/STPIGNN_LONDON_FULL_PROTOCOL_CANDIDATE.md).

After supervisor protocol approval and leakage-safe L2 verification, each model notebook will initiate a real training run through shared, tested London modules. It will show model identity, feature and split versions, graph, hyperparameters, seed, training/validation history, checkpoint rule, evaluation protocol, artifact locations and reproduction steps. Runs will record code/config/data hashes, hardware and dependencies and resume from atomic checkpoints after JupyterHub interruption. Notebooks will keep outputs small; raw observations, predictions and weights stay in ignored files. Validation alone selects models; independent-test evaluation follows the frozen comparison ledger.

Do not create or execute training notebooks from this README. Bengaluru artifacts remain frozen.
