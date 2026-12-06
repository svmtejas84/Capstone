"""Incremental LAQN pull: one CSV per station-year, resumed from the checkpoint.

Checkpoint rule: a station-year is FINAL once the year is over and every row
in it is ratified (R). Final years are never fetched again. Open years (the
current year, or any year still holding provisional rows) are re-fetched on
each run, because LAQN ratifies data months after publication. Each fetch is
a new dated snapshot; older snapshots are kept, the newest one is used.
"""
import csv
import io
import time
from datetime import date, timedelta
from urllib.parse import urlencode

import requests
from tqdm import tqdm

from common import LAQN_RAW, ROOT, atomic_bytes, load_state, log, now, save_state, sha256

BASE='https://www.londonair.org.uk/london/asp/downloadsite.asp'
HEADER='Site,Species,ReadingDateTime,Value,Units,Provisional or Ratified'
LABEL_TO_CODE={'PM2.5':'PM25m','PM10':'PM10m','NO2':'NO2m','FINE':'FINE','NO':'NOm','NOX':'NOXm',
               'O3':'O3m','SO2':'SO2m','CO':'COm','PM1':'PM1m','TSP':'TSPm','DUST':'DUSTm'}
MONTHS=['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']


def site_species(config):
    """Only request species a station is known to report (from the archive inventory)."""
    wanted=set(config['species'])
    result={s:[] for s in config['stations']}
    with (ROOT/'results/historical_acquisition/station_species_inventory.csv').open(newline='') as handle:
        for row in csv.DictReader(handle):
            if row['site_code'] in result and row['source_species_code'] in wanted:
                result[row['site_code']].append(row['source_species_code'])
    return {s:sorted(v) for s,v in result.items() if v}


def site_years(config):
    """First and last calendar year each station was open (LAQN site metadata)."""
    years={}
    with (ROOT/'results/historical_acquisition/station_species_inventory.csv').open(newline='') as handle:
        for row in csv.DictReader(handle):
            if row['site_code'] in config['stations']:
                opened=int(row['site_opened'][:4]) if row['site_opened'] else 0
                closed=int(row['site_closed'][:4]) if row['site_closed'] else 9999
                years[row['site_code']]=(opened,closed)
    return years


def ldate(d):
    return f'{d.day}-{MONTHS[d.month-1]}-{d.year}'


def url(site,species,start,end):
    params={'site':site}
    params.update({f'species{i}':species[i-1] if i<=len(species) else '' for i in range(1,7)})
    params.update(start=ldate(start),end=ldate(end),res='6',period='hourly',units='ugm3')
    return BASE+'?'+urlencode(params)


def window(year,today):
    """[start, end) for a station-year; the current year ends today (exclusive)."""
    start=date(year,1,1)
    end=min(date(year+1,1,1),today)
    return start,end


def validate(data,end):
    """Reject truncated downloads and ASP error pages; return parsed rows."""
    if not data.startswith((HEADER+'\r\n').encode()) or b'Response Buffer to exceed' in data:
        raise ValueError('not an LAQN CSV response')
    rows=list(csv.DictReader(io.StringIO(data.decode('utf-8','strict'))))
    last=(end-timedelta(days=1)).strftime('%d/%m/%Y')+' 23:00'
    if not rows or rows[-1]['ReadingDateTime']!=last:
        raise ValueError(f'response does not reach {last}')
    unknown={r['Species'] for r in rows}-set(LABEL_TO_CODE)
    if unknown:
        raise ValueError(f'unknown species labels {sorted(unknown)}')
    return rows


def fetch_one(site,species,year,config,today):
    start,end=window(year,today)
    target=LAQN_RAW/site/f'{site}_{year}_{today:%Y%m%d}.csv'
    if target.exists():  # already fetched today; reuse
        data=target.read_bytes()
        rows=validate(data,end)
    else:
        error=None
        for attempt in range(4):
            try:
                response=requests.get(url(site,species,start,end),timeout=config['laqn']['timeout_seconds'],
                                      headers={'User-Agent':config['laqn']['user_agent']})
                response.raise_for_status()
                data=response.content
                rows=validate(data,end)
                break
            except Exception as exc:  # network or truncated response: back off and retry
                error=exc
                time.sleep(5*2**attempt)
        else:
            raise RuntimeError(f'LAQN {site} {year} failed after retries: {error!r}')
        atomic_bytes(target,data)
    valued=[r for r in rows if r['Value']!='']
    provisional=sum(r['Provisional or Ratified']!='R' for r in valued)
    complete_year=end==date(year+1,1,1)
    return {'file':str(target.relative_to(ROOT)),'sha256':sha256(target),'fetched_utc':now().isoformat(),
            'species':species,'end_exclusive':end.isoformat(),'rows_with_value':len(valued),
            'provisional_rows':provisional,'final':bool(complete_year and provisional==0 and valued)}


def update(config,refresh_all=False,today=None):
    today=today or now().date()
    state=load_state()
    plan=[]
    open_years=site_years(config)
    for site,species in site_species(config).items():
        opened,closed=open_years.get(site,(0,9999))
        for year in range(max(config['start_year'],opened),min(today.year,closed)+1):
            entry=state['laqn'].get(f'{site}:{year}')
            if entry and entry.get('final') and not refresh_all:
                continue
            plan.append((site,species,year))
    log('laqn_plan',requests=len(plan))
    failures=[]
    with tqdm(plan,desc='LAQN station-years',unit='req',dynamic_ncols=True) as bar:
        for site,species,year in bar:
            bar.set_postfix_str(f'{site} {year}')
            try:
                entry=fetch_one(site,species,year,config,today)
            except Exception as exc:
                failures.append(f'{site}:{year}')
                log('laqn_failed',site=site,year=year,error=repr(exc))
                continue
            state['laqn'][f'{site}:{year}']=entry
            save_state(state)  # checkpoint after every request
            log('laqn_saved',site=site,year=year,**{k:entry[k] for k in ('file','rows_with_value','provisional_rows','final')})
            time.sleep(config['laqn']['request_pause_seconds'])
    return {'requested':len(plan),'failed':failures}
