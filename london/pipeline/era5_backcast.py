"""ERA5 for London 2019-2020, the backcast confirmation period (docs/PROTOCOL_V4_BACKCAST.md).

Same request (area, variables, GRIB) and processing as era5.py, but its own job file
(data/pipeline/era5_backcast_jobs.json) so the main pipeline state is never touched. Writes the usual monthly
station-hour files for 2019 and 2020. Restart-safe: job ids are saved before anything else; rerun to resume.
  cd london/pipeline && PYTHONPATH=../.deps:../scripts python era5_backcast.py
"""
import json
import time

from common import ERA5_RAW, ROOT, log, now
from era5 import DATASET, month_path, request_for

YEARS = (2019, 2020)
JOBS = ROOT/'data/pipeline/era5_backcast_jobs.json'


def main(blocks=None, jobs_file=JOBS, label='era5_backcast'):
    """blocks: {key: (year, [months])}; default the two backcast years."""
    blocks = blocks or {str(y): (y, list(range(1, 13))) for y in YEARS}
    JOBS = jobs_file
    from d4_cds_process import decode_grib, write_parquet_immutable
    from d4_cds_recover import STATUS, authenticated_client
    from d4_cds_validate_source import validate_grib
    client = authenticated_client()
    jobs = json.loads(JOBS.read_text()) if JOBS.exists() else {}
    for key, (y, months) in blocks.items():
        if key not in jobs and not all(month_path(y, m).exists() for m in months):
            req = request_for(y, months); r = client.submit(DATASET, req)
            jobs[key] = dict(year=y, months=months, request=req, provider_id=r.request_id,
                             status=STATUS.get(r.status, 'UNKNOWN'), submitted_utc=now().isoformat(),
                             raw_file=str((ERA5_RAW/f'{label}_{key}.grib').relative_to(ROOT)))
            JOBS.parent.mkdir(parents=True, exist_ok=True); JOBS.write_text(json.dumps(jobs, indent=1))
            log(f'{label}_submitted', key=key, provider_id=r.request_id)
    while any(j['status'] != 'PROCESSED' for j in jobs.values()):
        for j in jobs.values():
            if j['status'] in ('QUEUED', 'RUNNING', 'UNKNOWN'):
                j['status'] = STATUS.get(client.get_remote(j['provider_id']).status, 'UNKNOWN')
            if j['status'] == 'COMPLETED':
                target = ROOT/j['raw_file']; target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_name(target.name + '.part')
                client.download_results(j['provider_id'], str(part)); part.replace(target); j['status'] = 'DOWNLOADED'
            if j['status'] == 'DOWNLOADED':
                raw = ROOT/j['raw_file']; validate_grib(raw, j['request'])
                frame = decode_grib(raw, j['year'], months=j['months'])
                for m in j['months']:
                    if not month_path(j['year'], m).exists():
                        write_parquet_immutable(frame[frame.utc_timestamp.dt.month == m], month_path(j['year'], m))
                j['status'] = 'PROCESSED'; log(f'{label}_processed', year=j['year'], months=j['months'])
            if j['status'] == 'FAILED':
                raise SystemExit(f"CDS job failed: {j}")
            JOBS.write_text(json.dumps(jobs, indent=1))
        print(now().isoformat(), {k: j['status'] for k, j in jobs.items()}, flush=True)
        if any(j['status'] != 'PROCESSED' for j in jobs.values()):
            time.sleep(300)


if __name__ == '__main__':
    main()
