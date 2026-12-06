"""Protocol v1 array checks: causal lag, train-only stats, no test reads in normalisation."""
import json
from pathlib import Path

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
ARR=ROOT/'data/processed/model/protocol_v1/london_v1_causal_arrays.npz'
FIT=ROOT/'data/processed/model/protocol_v1/london_v1_fit.json'
pytestmark=pytest.mark.skipif(not ARR.exists(),reason='protocol v1 arrays not built on this machine')


def test_pollutant_inputs_are_one_hour_behind_targets():
    z=np.load(ARR);fit=json.loads(FIT.read_text())
    k=fit['feature_names'].index('pm25_valid')
    # input mask at row t equals target availability at row t-1
    assert np.array_equal(z['features'][1:,:,k].astype(bool),z['observed_mask'][:-1])
    assert np.array_equal(z['input_observed_mask'][1:],z['observed_mask'][:-1])
    assert not z['features'][0,:,:fit['n_causally_lagged_channels']].any()


def test_anchor_never_uses_the_current_hour():
    z=np.load(ARR)
    y,obs,anchor=z['observed_target'],z['observed_mask'],z['input_anchor']
    t=np.argwhere(obs[1:]&obs[:-1])[:1000]
    for row,col in t:
        assert anchor[row+1,col]==y[row,col]


def test_normalisation_uses_training_period_only():
    fit=json.loads(FIT.read_text())
    assert fit['periods']['train'][1].startswith('2022-12-31')
    z=np.load(ARR);k=fit['feature_names'].index('cds_era5_temperature_2m_k_z')
    times=z['times_ns'].astype('datetime64[ns]')
    train=times<np.datetime64('2023-01-01')
    assert abs(float(z['features'][train][:,:,k].mean()))<1e-3
