"""Validate mixed annual/monthly source coverage without fitting a model."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from d4_cds_finalize import missing_source_months


def test_annual_source_covers_every_month_of_one_year():
    rows={'era5_2021_annual':{'last_observed_status':'SAVED'}}
    assert missing_source_months(rows,years=[2021])==[]


def test_monthly_source_coverage_requires_every_month():
    rows={f'era5_2022{m:02d}':{'last_observed_status':'SAVED'} for m in range(1,12)}
    assert missing_source_months(rows,years=[2022])==['2022-12']
