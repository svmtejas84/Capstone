#!/usr/bin/env python3
"""One command to bring the London dataset up to date from the last checkpoint.

    london/update.sh             pull new LAQN + ERA5, then rebuild the cleaned dataset
    london/update.sh --watch     keep polling ERA5 jobs until every available month is in
    london/update.sh --status    show what is saved, open, and queued (no network)

Every step checkpoints to london/data/pipeline/state.json after each unit of
work, so Ctrl-C or a crash is safe: rerunning continues where it stopped.
"""
import argparse
import fcntl
import json
import sys
import time

from tqdm import tqdm

from common import CLEAN, STATE, ROOT, load_config, load_state, log, now

LOCK=ROOT/'data/pipeline/run.lock'


def status(config):
    state=load_state()
    laqn=state['laqn']
    final=sum(e.get('final',False) for e in laqn.values())
    open_years=sorted(k for k,e in laqn.items() if not e.get('final'))
    latest=max((e['end_exclusive'] for e in laqn.values()),default='none')
    from era5 import available_months, missing_blocks
    today=now().date()
    months=available_months(config,today)
    missing=sum(len(v) for v in missing_blocks(config,state,today).values())
    jobs=state['era5']['jobs']
    open_jobs={k:j['status'] for k,j in jobs.items() if j['status'] not in ('PROCESSED','FAILED')}
    print(f'Checkpoint: {STATE.relative_to(ROOT)}')
    print(f'LAQN station-years: {len(laqn)} pulled, {final} final (ratified, never refetched), '
          f'{len(open_years)} still open; data up to {latest}')
    print(f'ERA5 months: {len(months)-missing-sum(len(j["months"]) for j in jobs.values() if j["status"] not in ("PROCESSED","FAILED"))}'
          f'/{len(months)} processed; open CDS jobs: {open_jobs or "none"}; not yet requested: {missing}')
    print(f'Cleaned dataset: {state["clean"].get("years","not built")} built {state["clean"].get("built_utc","never")}'
          f' -> {CLEAN.relative_to(ROOT)}')


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--status',action='store_true',help='print checkpoint state and exit (no network)')
    parser.add_argument('--watch',action='store_true',help='repeat the ERA5 step until no CDS job is open')
    parser.add_argument('--skip-laqn',action='store_true')
    parser.add_argument('--skip-era5',action='store_true')
    parser.add_argument('--skip-clean',action='store_true')
    parser.add_argument('--refresh-all',action='store_true',help='refetch LAQN years already marked final')
    parser.add_argument('--rebuild',action='store_true',help='rebuild the cleaned dataset even if inputs are unchanged')
    args=parser.parse_args()
    config=load_config()
    if args.status:
        status(config);return 0
    LOCK.parent.mkdir(parents=True,exist_ok=True)
    lock=LOCK.open('w')
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        print('Another update is already running; check it with --status.');return 1
    log('run_start',args=vars(args))
    if not args.skip_laqn:
        import laqn
        result=laqn.update(config,refresh_all=args.refresh_all)
        print('LAQN:',json.dumps(result))
    if not args.skip_era5:
        import era5
        while True:
            result=era5.update(config)
            print('ERA5:',json.dumps({k:v for k,v in result.items() if v}))
            if not args.watch or not (result['waiting'] or result['submitted'] or result['missing_months']):
                break
            wait=config['era5']['poll_seconds']
            for _ in tqdm(range(wait),desc='Next CDS check',unit='s',leave=False,dynamic_ncols=True):
                time.sleep(1)
    if not args.skip_clean:
        import clean
        print('Clean:',json.dumps(clean.run(config,force=args.rebuild)))
    log('run_end')
    status(config)
    return 0


if __name__=='__main__':
    sys.exit(main())
