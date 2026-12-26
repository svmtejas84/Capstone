#!/usr/bin/env python3
"""Per-array fingerprint of a city's build, to compare two machines. Prints hashes and shapes only, plus sums rounded to
5 significant digits over the TRAINING period, never a validation or test statistic.  python multicity/check_build.py <city>"""
import hashlib
import sys
from pathlib import Path

import numpy as np

c = sys.argv[1]
z = np.load(Path(__file__).resolve().parents[1]/f'london/data/processed/model/protocol_v4_{c}/london_v4_{c}_causal_arrays.npz')
tr = z['times_ns'] <= np.datetime64('2025-06-29T23:00', 'ns').astype(np.int64)
for k in sorted(z.files):
    a = z[k]; h = hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:12]
    s = ''
    if a.dtype.kind == 'f' and len(a) == len(tr):
        b = a[tr].astype(np.float64); s = f'train mean {np.nanmean(b):.5g} abs {np.nanmean(np.abs(b)):.5g}'
        if k == 'features':
            s += ' per channel ' + ' '.join(f'{v:.5g}' for v in np.abs(b).mean((0, 1)))
    print(k, a.dtype, a.shape, h, s)
