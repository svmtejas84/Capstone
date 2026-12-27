#!/usr/bin/env python3
"""Download the raw OpenAQ archive files of every regulatory station in the candidate cities.

Files are saved unopened: the daily gzip files of one location are concatenated into one gzip stream per location
(data/raw/openaq/<id>.csv.gz). Nothing here parses a reading. Days after END are never requested, because the forward
test (london/docs/PROTOCOL_V4_FORWARD.md) starts on 23 December 2026.
  python multicity/pull_openaq.py [--network] [city ...]
"""
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
RAW = ROOT/'data/raw/openaq'
BUCKET = 'https://openaq-data-archive.s3.amazonaws.com/'
START, END = '20200101', '20261130'
LATER_START = {'Tokyo': '20230801', 'Osaka': '20230801', 'Nagoya': '20230801', 'Bangkok': '20230801',
               'Yamagata': '20230801', 'Mito': '20230801', 'Utsunomiya': '20230801', 'Fukui': '20230801', 'Kofu': '20230801', 'Nagano': '20230801', 'Matsue': '20230801', 'Yamaguchi': '20230801', 'Tokushima': '20230801', 'Matsuyama': '20230801', 'Nagasaki': '20230801', 'Miyazaki': '20230801', 'Kagoshima': '20230801'}  # data-rich training starts here (amendment 3)
local = threading.local()


def get(key='', **q):
    if not hasattr(local, 's'):
        local.s = requests.Session()
    for k in range(7):
        try:
            r = local.s.get(BUCKET + key, params=q, timeout=60)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(min(30, 2**k/2))
    raise RuntimeError(f'gave up: {key} {q}')


def day_keys(loc, start=START):
    out = []
    for year in range(int(start[:4]), int(END[:4]) + 1):
        token = None
        while True:
            q = {'list-type': '2', 'prefix': f'records/csv.gz/locationid={loc}/year={year}/'}
            if token:
                q['continuation-token'] = token
            x = get(**q).text
            out += re.findall(r'<Key>([^<]+)</Key>', x)
            m = re.search(r'<NextContinuationToken>([^<]+)<', x)
            if not m:
                break
            token = m[1]
    return sorted(k for k in out if start <= k[-15:-7] <= END)


def main(cities):
    st = pd.read_csv(ROOT/'candidate_stations.csv')
    network = '--network' in cities; cities = [c for c in cities if c != '--network']  # only the stations the models use
    st = st[st.city.isin(cities)] if cities else st
    if network:
        used = {int(i) for v in pd.read_csv(ROOT/'coverage/network.csv').ids.astype(str) for i in v.split()}
        st = st[st.location_id.isin(used)]
    RAW.mkdir(parents=True, exist_ok=True)
    todo = [i for i in st.location_id if not (RAW/f'{i}.csv.gz').exists()]
    first = dict(zip(st.location_id, st.city))
    with ThreadPoolExecutor(48) as pool:
        lists = dict(zip(todo, pool.map(day_keys, todo, [LATER_START.get(first[i], START) for i in todo])))
        for i in todo:
            blobs = list(pool.map(lambda k: get(k).content, lists[i]))
            tmp = RAW/f'{i}.tmp'; tmp.write_bytes(b''.join(blobs)); tmp.replace(RAW/f'{i}.csv.gz')
            print(i, len(blobs), 'days', flush=True)
    print('PULL COMPLETE', len(st), 'locations', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
