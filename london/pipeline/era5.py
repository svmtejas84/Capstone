"""Incremental ERA5 pull for months not yet processed, resumed from saved CDS job IDs.

One CDS job covers every missing, available month of one year (a full past
year becomes one annual job). Job IDs are saved before anything else happens,
so a rerun polls the same job and never submits a duplicate. Finished results
are downloaded immediately (CDS purges them after a few days), validated and
processed into the same monthly station-hour Parquet layout D4 uses.
"""
import calendar
import json
from datetime import date, timedelta

from common import ERA5_RAW, ROOT, WEATHER, load_state, log, now, save_state, sha256

TEMPLATE={'product_type':['reanalysis'],
          'variable':['10m_u_component_of_wind','10m_v_component_of_wind','2m_temperature',
                      '2m_dewpoint_temperature','surface_pressure','total_precipitation'],
          'day':[f'{d:02d}' for d in range(1,32)],'time':[f'{h:02d}:00' for h in range(24)],
          'area':[51.85,-0.75,51.15,0.5],'data_format':'grib','download_format':'unarchived'}
DATASET='reanalysis-era5-single-levels'


def month_path(year,month):
    return WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'


def available_months(config,today):
    """Complete months whose ERA5 data should be published (month end + lag)."""
    lag=timedelta(days=config['era5']['availability_lag_days'])
    result=[]
    for year in range(config['start_year'],today.year+1):
        for month in range(1,13):
            last=date(year,month,calendar.monthrange(year,month)[1])
            if last+lag<today:
                result.append((year,month))
    return result


def missing_blocks(config,state,today):
    """Missing months grouped by year, excluding months already covered by an open job."""
    covered={(j['year'],m) for j in state['era5']['jobs'].values() if j['status'] not in ('PROCESSED','FAILED')
             for m in j['months']}
    blocks={}
    for year,month in available_months(config,today):
        if not month_path(year,month).exists() and (year,month) not in covered:
            blocks.setdefault(year,[]).append(month)
    return blocks


def request_for(year,months):
    request=dict(TEMPLATE)
    request['year']=[str(year)]
    request['month']=[f'{m:02d}' for m in months]
    return request


def process(job):
    from d4_cds_process import decode_grib, write_parquet_immutable
    from d4_cds_validate_source import validate_grib
    raw=ROOT/job['raw_file']
    validate_grib(raw,job['request'])
    frame=decode_grib(raw,job['year'],months=job['months'])
    for month in job['months']:
        part=frame[frame.utc_timestamp.dt.month==month]
        write_parquet_immutable(part,month_path(job['year'],month))


def update(config,submit=True,today=None):
    from d4_cds_recover import STATUS, authenticated_client, results_expired
    today=today or now().date()
    state=load_state()
    jobs=state['era5']['jobs']
    client=authenticated_client()
    summary={'submitted':[],'downloaded':[],'processed':[],'waiting':[],'expired':[],'failed':[]}
    # 1. Advance every known job: poll -> download -> process.
    for key,job in sorted(jobs.items()):
        if job['status'] in ('PROCESSED','FAILED'):
            continue
        if job['status'] in ('QUEUED','RUNNING','COMPLETED'):
            remote=client.get_remote(job['provider_id'])
            job['status']=STATUS.get(remote.status,'UNKNOWN')
            job['checked_utc']=now().isoformat()
        if job['status']=='COMPLETED':
            target=ROOT/job['raw_file']
            target.parent.mkdir(parents=True,exist_ok=True)
            part=target.with_name(target.name+'.part')
            try:
                client.download_results(job['provider_id'],str(part))
            except Exception as exc:
                if not results_expired(exc):
                    raise
                # Result purged before download: forget this job so its months are requested again.
                job['status']='FAILED';job['note']='results expired before download';summary['expired'].append(key)
                save_state(state);continue
            part.replace(target)
            job['sha256']=sha256(target);job['bytes']=target.stat().st_size;job['status']='DOWNLOADED'
            summary['downloaded'].append(key);save_state(state)
        if job['status']=='DOWNLOADED':
            process(job)
            job['status']='PROCESSED';summary['processed'].append(key)
            log('era5_processed',job=key,months=job['months'])
        elif job['status'] in ('QUEUED','RUNNING'):
            summary['waiting'].append(key)
        elif job['status'] in ('FAILED','EXPIRED','UNKNOWN'):
            job['status']='FAILED';summary['failed'].append(key)
        save_state(state)
    # 2. Submit one job per year that still has missing months, up to the outstanding cap.
    if submit:
        outstanding=sum(j['status'] in ('QUEUED','RUNNING','COMPLETED','DOWNLOADED') for j in jobs.values())
        for year,months in sorted(missing_blocks(config,state,today).items()):
            if outstanding>=config['era5']['max_outstanding_jobs']:
                break
            request=request_for(year,months)
            key=f'{year}_{months[0]:02d}-{months[-1]:02d}_{now():%Y%m%dT%H%M%S}'
            remote=client.submit(DATASET,request)
            jobs[key]={'year':year,'months':months,'request':request,'provider_id':remote.request_id,
                       'status':STATUS.get(remote.status,'UNKNOWN'),'submitted_utc':now().isoformat(),
                       'raw_file':str((ERA5_RAW/f'era5_{key}.grib').relative_to(ROOT))}
            save_state(state)  # persist the provider ID before anything else
            log('era5_submitted',job=key,provider_id=remote.request_id,months=months)
            summary['submitted'].append(key);outstanding+=1
    summary['missing_months']=sum(len(v) for v in missing_blocks(config,state,today).values())
    return summary
