#!/usr/bin/env python3
"""Validate a CDS ERA5 GRIB against its exact planned UTC request."""
import calendar
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from d4_cds_process import RANGES, UNITS, station_coordinates


def expected_hours(request):
    result=set()
    for year in map(int,request['year']):
        for month in map(int,request['month']):
            last=calendar.monthrange(year,month)[1]
            for day in map(int,request['day']):
                if day>last:continue
                for clock in request['time']:
                    hour,minute=map(int,clock.split(':'))
                    if minute!=0:raise ValueError('non-hourly request time')
                    result.add(datetime(year,month,day,hour,tzinfo=timezone.utc))
    return result


def validate_grib(path, request):
    import eccodes
    path=Path(path)
    with path.open('rb') as header:
        if header.read(4)!=b'GRIB':raise ValueError('not GRIB')
    expected=expected_hours(request)
    fields=set(UNITS)
    if not expected or len(request['variable'])!=6:
        raise ValueError('request does not have the six planned source fields')
    seen=set();fingerprint=None;latitudes=longitudes=None
    with path.open('rb') as handle:
        while True:
            gid=eccodes.codes_grib_new_from_file(handle)
            if gid is None:break
            try:
                field=eccodes.codes_get(gid,'shortName')
                if field not in fields or eccodes.codes_get(gid,'units')!=UNITS[field]:
                    raise ValueError('source field or native unit mismatch')
                date=int(eccodes.codes_get(gid,'validityDate'))
                clock=int(eccodes.codes_get(gid,'validityTime'))
                valid=datetime.strptime(f'{date}{clock:04d}','%Y%m%d%H%M').replace(tzinfo=timezone.utc)
                key=(field,valid)
                if valid not in expected or key in seen:
                    raise ValueError('duplicate or outside-request field/hour')
                seen.add(key)
                if int(eccodes.codes_get(gid,'numberOfMissing')):
                    raise ValueError('source grid has missing cells')
                values=eccodes.codes_get_values(gid)
                lo,hi=RANGES[field]
                if not math.isfinite(float(values.min())) or not math.isfinite(float(values.max())) or values.min()<lo or values.max()>hi:
                    raise ValueError('source physical-range violation')
                grid=(eccodes.codes_get(gid,'gridType'),int(eccodes.codes_get(gid,'Ni')),
                      int(eccodes.codes_get(gid,'Nj')),
                      float(eccodes.codes_get(gid,'latitudeOfFirstGridPointInDegrees')),
                      float(eccodes.codes_get(gid,'longitudeOfFirstGridPointInDegrees')),
                      float(eccodes.codes_get(gid,'iDirectionIncrementInDegrees')),
                      float(eccodes.codes_get(gid,'jDirectionIncrementInDegrees')))
                if fingerprint is None:
                    fingerprint=grid
                    latitudes=set(map(float,eccodes.codes_get_array(gid,'latitudes')))
                    longitudes=set(map(float,eccodes.codes_get_array(gid,'longitudes')))
                elif grid!=fingerprint:raise ValueError('source grid changed within file')
            finally:
                eccodes.codes_release(gid)
    if len(seen)!=len(expected)*len(fields):
        raise ValueError(f'incomplete field/hour matrix {len(seen)}/{len(expected)*len(fields)}')
    if fingerprint[0]!='regular_ll' or fingerprint[-2:]!=(0.25,0.25):
        raise ValueError('unexpected ERA5 spatial grid')
    stations=station_coordinates()
    if any(not (min(latitudes)<=lat<=max(latitudes) and min(longitudes)<=lon<=max(longitudes))
           for _,lat,lon in stations):
        raise ValueError('station coordinate outside source grid centres')
    return {'utc_hours':len(expected),'fields':sorted(fields),'messages':len(seen),
            'grid_type':fingerprint[0],'grid_cells':fingerprint[1]*fingerprint[2],
            'station_coordinates_covered':len(stations)}
