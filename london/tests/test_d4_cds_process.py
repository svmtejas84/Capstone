"""Deterministic checks for ERA5 spatial extraction and source preservation."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from d4_cds_process import bilinear_mapping, write_parquet_immutable, read_native_parquet
from d4_cds_audit import longest_false_run
import pandas as pd


def test_bilinear_spatial_mapping_exact_and_midpoint():
    # Source point order need not match sorted latitude or longitude order.
    lat=np.array([1.,1.,0.,0.])
    lon=np.array([0.,1.,1.,0.])
    idx,w=bilinear_mapping(lat,lon,[("exact",0.,0.),("middle",.5,.5)])
    values=np.array([10.,20.,30.,40.])
    got=(values[idx]*w).sum(axis=1)
    assert np.allclose(got,[40.,25.])
    assert np.allclose(w.sum(axis=1),1.)


def test_bilinear_rejects_extrapolation():
    lat=np.array([0.,0.,1.,1.]); lon=np.array([0.,1.,0.,1.])
    try:
        bilinear_mapping(lat,lon,[("outside",2.,.5)])
    except ValueError as exc:
        assert "outside ERA5 grid" in str(exc)
    else:
        raise AssertionError("extrapolation was accepted")


def test_missing_weather_run():
    assert longest_false_run([True,False,False,True,False])==2
    assert longest_false_run([False,False])==2
    assert longest_false_run([True,True])==0


def test_processed_partition_is_immutable(tmp_path):
    path=tmp_path/"weather.parquet"
    first=write_parquet_immutable(pd.DataFrame({"a":[1,2]}),path)
    second=write_parquet_immutable(pd.DataFrame({"a":[999]}),path)
    assert first==second
    assert pd.read_parquet(path)["a"].tolist()==[1,2]


def test_file_reader_does_not_infer_hive_partition_columns(tmp_path):
    path=tmp_path/'year=2021'/'month=01'/'weather.parquet'
    write_parquet_immutable(pd.DataFrame({'source_station_id':['A'], 'value':[2.0]}),path)
    frame=read_native_parquet(path)
    assert frame.columns.tolist()==['source_station_id','value']
