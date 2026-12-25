"""Bytes per packet of the simple counter-measures, on all recordings (half-second packets)"""
from attack import *
def job(a): s, f = a; r = D.load(f); z = P.block_sizes(r['x'], int(r['fs']) // 2, BITS[s]); rng = np.random.default_rng(0); return [z.sum(), len(z)] + [PAD[k](z).sum() for k in list(PAD)[1:]] + [(z + rng.integers(0, int(z.mean()) + 1, len(z))).sum(), P.block_sizes(r['x'], int(r['fs']) // 2, BITS[s], 1).sum(), P.block_sizes(r['x'], int(r['fs']) // 2, BITS[s], 2).sum(), P.block_sizes(r['x'], int(r['fs']) // 2, BITS[s], 3).sum()]
out = {}
for s in SETS:
    v = np.sum(pmap(job, [(s, f) for f in D.files(s)]), 0, dtype=float); O = P.OVER * v[1]; out[s] = dict(zip(['mean'] + list(PAD)[1:] + ['random', 'kind1', 'kind2', 'kind3'], [(v[0] + O) / v[1]] + [(q + O) / (v[0] + O) for q in v[2:]])); print(s, out[s])
save('padding_cost', out)
