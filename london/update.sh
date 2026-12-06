#!/usr/bin/env bash
# One-command London data update. Resumes from data/pipeline/state.json.
#   london/update.sh            pull new LAQN + ERA5, rebuild the cleaned dataset
#   london/update.sh --watch    also keep polling ERA5 until all available months are in
#   london/update.sh --status   show progress only (no network)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE/.."
PYTHONPATH="$HERE/.deps:$HERE/pipeline:$HERE/scripts${PYTHONPATH:+:$PYTHONPATH}" exec python -u "$HERE/pipeline/run.py" "$@"
