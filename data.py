"""Recordings used in the paper. Every recording becomes data/<set>/<name>.npz with
x (int16 samples), fs, person, rhythm (start, code) and, where available, beats (sample, kind)."""
import os, glob, bz2, numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(ROOT, 'data'); RAW = os.environ.get('ECG_RAW', os.path.join(ROOT, 'raw'))
AF, NORMAL, OTHER = 1, 0, -1
CODE = {'(AFIB': AF, '(N': NORMAL}

def save(s, name, x, fs, person, rhythm, beats=None):
    os.makedirs(os.path.join(DATA, s), exist_ok=True); x = np.asarray(x); assert np.abs(x).max() < 32000
    b = np.zeros((0, 2), 'i4') if beats is None else np.asarray(beats, 'i4').reshape(-1, 2)
    np.savez(os.path.join(DATA, s, name + '.npz'), x=x.astype('i2'), fs=fs, person=str(person), rhythm=np.asarray(rhythm, 'i4').reshape(-1, 2), beats=b)
def load(p): z = np.load(p); return {k: z[k] for k in z.files}
def files(s): return sorted(glob.glob(os.path.join(DATA, s, '*.npz')))

def labels(r, w, m):
    """label of each of m windows of w samples: 1 = only atrial fibrillation, 0 = only normal rhythm (cpsc2021: no atrial fibrillation), -1 = mixed, other or unknown"""
    lo = np.zeros(m, 'i1') - 1; ry = r['rhythm']
    for i, (s, c) in enumerate(ry):
        t = ry[i + 1, 0] if i + 1 < len(ry) else len(r['x'])
        if c >= 0: lo[-(-s // w):max(-(-s // w), t // w)] = c
    return lo
def rhythm(sample, aux): return [(s, CODE.get(a, OTHER)) for s, a in zip(sample, aux) if a.startswith('(')]

def wfdb_set(s, folder, beats=False):
    import wfdb
    for f in sorted(glob.glob(os.path.join(RAW, folder, '**', '*.dat'), recursive=True)):
        p = f[:-4]
        if not os.path.basename(p).isdigit(): continue
        h = wfdb.rdheader(p); x = wfdb.rdrecord(p, physical=False).d_signal[:, 0]; a = wfdb.rdann(p, 'atr'); aux = [t.strip('\x00') for t in a.aux_note]; n = os.path.basename(p)
        x = np.where(x < -30000, 0, x)
        k = [(q, 1 if c in 'VE' else 0) for q, c in zip(a.sample, a.symbol) if c in 'NLRBAaJSVrFejnE/fQ'] if beats else None
        save(s, n, x, h.fs, '201' if n == '202' else n, rhythm(a.sample, aux), k)       # records 201 and 202 are one person
def step(v):
    """size of one converter step, found from the values themselves (the public copy holds rounded millivolts)"""
    u = np.unique(v[np.abs(v) < 1]); g0 = np.median(np.diff(u)); best = None
    for g in np.linspace(.8 * g0, 1.2 * g0, 8001):
        e = np.abs(u / g - np.round(u / g)).mean(); best = min(best or (9, 0), (e, g))
    return best[1], best[0]
def ltaf():
    import pandas as pd
    d = pd.read_parquet(glob.glob(os.path.join(RAW, 'ltafdb', '*.parquet'))[0]); import json; bad = 0
    for _, q in d.iterrows():
        n = json.loads(q['header'])['record_name']; v = np.load(os.path.join(RAW, 'ltafdb', n + '_ecg.npy'))[:, 0].astype('f8'); g, e = step(v); x = np.round(v / g); a = q['atr_annotations']
        bad = max(bad, e); save('ltafdb', n, x, 128, n, rhythm(a['annotation_sample'], [t.strip('\x00') for t in a['aux_note']]))
    print('ltafdb largest mean rounding rest (0.25 = no grid)', round(bad, 3))
def cpsc_one(f):
    import pandas as pd
    b = f[:-4]; n = os.path.basename(b).split('.')[0]; mv = pd.read_csv(b + '.csv.bz2', usecols=['I'])['I'].values; a = pd.read_csv(b + '.atr.csv.bz2', na_filter=False)
    ry = [(0, NORMAL)] if '# non atrial fibrillation' in open(f).read() else rhythm(a['sample'], [str(t) for t in a['aux_note']])   # the label of the whole file is in the header
    save('cpsc2021', n, np.round(mv * 200), 200, n.split('_')[1], ry)   # 5 microvolt per step
def cpsc():
    import multiprocessing as mp
    with mp.Pool() as p: p.map(cpsc_one, sorted(glob.glob(os.path.join(RAW, 'cpsc2021', '**', '*.hea'), recursive=True)), chunksize=8)
if __name__ == '__main__':
    import sys
    {'afdb': lambda: wfdb_set('afdb', 'afdb'), 'mitdb': lambda: wfdb_set('mitdb', 'mitdb', True), 'ltafdb': ltaf, 'cpsc2021': cpsc}[sys.argv[1]]()
