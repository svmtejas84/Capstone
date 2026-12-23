#!/usr/bin/env bash
# Second GPU queue (23 Dec): v2 needs ~10 GB with 48 h lookback, so it runs with at most two other small jobs,
# and the London attention baseline (14 GB) waits until both v2 campaigns are done.
cd "$(dirname "$0")/../.."
L=london/logs/runs
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
export PYTHONPATH=london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LONDON_PROTOCOL=v4 python -u london/model/train_v4.py --stage all >> $L/protocol_v4_v2.log 2>&1; stamp "london v2 exit $?"
LONDON_PROTOCOL=v4_blr python -u london/model/train_v4.py --stage all >> $L/protocol_v4_blr_v2.log 2>&1; stamp "blr v2 exit $?"
LONDON_PROTOCOL=v4 python -u london/model/train_v2.py --stage grid >> $L/protocol_v4_attn.log 2>&1 &&
LONDON_PROTOCOL=v4 python -u london/model/train_v2.py --stage seeds >> $L/protocol_v4_attn.log 2>&1; stamp "london attn exit $?"
