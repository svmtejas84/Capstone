#!/usr/bin/env python3
"""Live, read-only view of the Stage 0 wind check. Closing it (Ctrl+C) does not affect the training.

Usage: python watch_stage0.py [--root ~/Capstone_stage0] [--every 5]
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

from tqdm import tqdm

TOTAL, MAX_EPOCHS, SLOTS = 126, 30, 2


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):  # a file being replaced or not written yet
        return None


def snapshot(train):
    done, live = [], []
    for cell in train.glob('*/h*_seed*'):
        name = f'{cell.parent.name} {cell.name}'
        rec = read(cell/'COMPLETE.json')
        if rec:
            done.append(((cell/'COMPLETE.json').stat().st_mtime, name, rec))
        elif (hist := read(cell/'epochs.json')):
            live.append(((cell/'epochs.json').stat().st_mtime, name, hist))
    return sorted(done, key=lambda r: r[0]), sorted(live, key=lambda r: -r[0])


def running():
    return subprocess.run(['pgrep', '-f', 'stage0_controls.py (train|predict|analyze)'], capture_output=True).returncode == 0


def eta(done, workers):
    if not done:
        return 'estimating'
    mean = sum(r['elapsed_seconds'] for *_, r in done)/len(done)
    finish = time.time() + mean*(TOTAL - len(done))/max(workers, 1)
    return time.strftime('%a %H:%M', time.localtime(finish)) + ' server time'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='~/Capstone_stage0'); ap.add_argument('--every', type=float, default=5)
    ap.add_argument('--once', action='store_true', help='print one snapshot and exit')
    a = ap.parse_args(); root = Path(a.root).expanduser()
    train = root/'london/data/processed/model/protocol_v4/training_stage0'
    result, log = root/'london/results/stage0/stage0.md', root/'london/logs/runs/stage0_run.log'
    if not train.exists():
        raise SystemExit(f'No Stage 0 training folder at {train}. Pass the right folder with --root.')
    total = tqdm(total=TOTAL, position=0, desc='All runs', bar_format='{desc}: {percentage:3.0f}%|{bar:30}| {n_fmt}/{total_fmt} {postfix}')
    bars = [tqdm(total=MAX_EPOCHS, position=i + 1, bar_format='{desc:<40}|{bar:20}| epoch {n_fmt}/{total_fmt} {postfix}') for i in range(SLOTS)]
    note = tqdm(total=0, position=SLOTS + 1, bar_format='{desc}')
    try:
        while True:
            done, live = snapshot(train); alive = running()
            total.n = len(done)
            total.set_postfix_str(f"finish about {eta(done, min(len(live), SLOTS))}" if len(done) < TOTAL else 'training complete', refresh=False)
            total.refresh()
            for i, bar in enumerate(bars):
                if i < len(live):
                    _, name, hist = live[i]
                    bar.n = len(hist); bar.set_description_str(name, refresh=False)
                    bar.set_postfix_str(f"error now {hist[-1]['validation_mae']:.3f}, lowest {min(e['validation_mae'] for e in hist):.3f}", refresh=False)
                else:
                    bar.n = 0; bar.set_description_str('(waiting for the next run)', refresh=False); bar.set_postfix_str('', refresh=False)
                bar.refresh()
            last = f"last finished: {done[-1][1]}, error {done[-1][2]['validation_mae']:.3f}" if done else 'no run finished yet'
            note.set_description_str(('RUNNING' if alive else 'NOT RUNNING') + ' | ' + last)
            if a.once or result.exists() or not alive:
                break
            time.sleep(a.every)
    except KeyboardInterrupt:
        pass
    finally:
        for b in [total, *bars, note]:
            b.close()
    if result.exists():
        print('\n' + result.read_text())
    elif not a.once and not running():
        tail = log.read_text().splitlines()[-3:] if log.exists() else ['no log found']
        print('\nNo training process is running. Last log lines:', *tail, sep='\n')


if __name__ == '__main__':
    main()
