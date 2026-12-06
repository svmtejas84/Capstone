"""Shared paths, config and checkpoint state for the London update pipeline."""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))  # reuse the audited D4 / LAQN helpers

CONFIG=ROOT/'pipeline/config.json'
STATE=ROOT/'data/pipeline/state.json'
LOG=ROOT/'logs/runs/pipeline.jsonl'
LAQN_RAW=ROOT/'data/raw/laqn_pipeline'
ERA5_RAW=ROOT/'data/raw/meteorology/reanalysis/cds_era5_single_levels/pipeline'
WEATHER=ROOT/'data/processed/meteorology/reanalysis/cds_era5_single_levels'
CLEAN=ROOT/'data/processed/cleaned/london_pm25'
STATIC=ROOT/'data/processed/static/station_dsm_elevation.parquet'
IDENTITY=ROOT/'results/l1a/station_identity_register.csv'
REPORT=ROOT/'results/pipeline'


def now():
    return datetime.now(timezone.utc)


def load_config():
    text=CONFIG.read_text()
    config=json.loads(text)
    config['_sha256']=hashlib.sha256(text.encode()).hexdigest()
    return config


def load_state():
    if not STATE.exists():
        return {'laqn':{},'era5':{'jobs':{}},'clean':{}}
    return json.loads(STATE.read_text())


def save_state(state):
    """Atomic write so an interrupted run never leaves a half-written checkpoint."""
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix('.json.part')
    tmp.write_text(json.dumps(state,indent=1,sort_keys=True,default=str)+'\n')
    os.replace(tmp,STATE)


def log(event,**fields):
    LOG.parent.mkdir(parents=True,exist_ok=True)
    with LOG.open('a') as handle:
        handle.write(json.dumps({'utc':now().isoformat(),'event':event,**fields},default=str)+'\n')


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1<<20),b''):
            h.update(block)
    return h.hexdigest()


def atomic_bytes(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.part')
    tmp.write_bytes(data)
    os.replace(tmp,path)
