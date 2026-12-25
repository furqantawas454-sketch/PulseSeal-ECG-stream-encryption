"""Cost, live error, waiting time and exact recovery of whole recordings, for several size factors and packet lengths."""
from common import *
def sessions(s):
    """one session per person: recordings of the same person are joined"""
    g = {}
    for f in D.files(s): g.setdefault(str(np.load(f)['person']), []).append(f)
    return [(s, k, sorted(v)) for k, v in g.items()]
def queue(z, R):
    """same packet size, plain queue: seconds until the last byte of each block is sent"""
    c = np.cumsum(z.astype('i8') - R); b = c - np.minimum(np.minimum.accumulate(np.r_[0, c[:-1]]), 0); b = np.maximum(b, 0); return b / R      # R may change with time; the rest is then sent at the present size
def job(a):
    (s, k, F), d, fac, mode, rev = a; r = [D.load(f) for f in F]; x = np.concatenate([q['x'] for q in r]); fs = int(r[0]['fs']); n = round(d * fs); B = BITS[s]
    if len(x) < 2 * P.CAL * fs: return None
    q = P.pack(x, n, B, fs, fac, mode, rev); y, lv, ms = P.unpack(q.pay, np.ones(len(q.pay), 'u1'), q.nb, n, B); m = q.nb * n; x = x[:m]; e = np.abs(lv.astype(int) - x); z = P.block_sizes(x, n, B); h = q.wait * d; dl = queue(z, q.size[:len(z)]) * d; ch = np.flatnonzero(np.diff(q.size))
    return dict(person=k, hours=m / fs / 3600, exact=bool((y == x).all() and ms.max() == 0), R=q.size[::max(1, round(P.REVIEW / d))].tolist(), changes=len(ch), mean=z.mean(), biggest=int(z.max()), plain=2 + -(-n * B // 8), sent=int(q.size.sum()), packets=len(q.size), blocks=len(z), z=int(z.sum()), live=(q.shift == 0).mean(), smax=int(q.shift.max()), err=int(e.max()), err999=float(np.quantile(e, .999)),
                w99=float(np.quantile(h, .99)), w999=float(np.quantile(h, .999)), wmax=float(h.max()), late=float((h > 60).mean()), q99=float(np.quantile(dl, .99)), qmax=float(dl.max()), extra=(len(q.size) - len(z)) * d, hist=np.bincount(q.shift, minlength=11).tolist(), waits=np.histogram(h, [-1, .25, 1, 5, 10, 30, 60, 300, 1800, 7200, 1e9])[0].tolist())
def total(R):
    R = [r for r in R if r]; S = lambda k: sum(r[k] for r in R); b = S('blocks'); O = P.OVER
    return dict(persons=len(R), hours=S('hours'), exact=sum(r['exact'] for r in R), cost=(S('sent') + O * S('packets')) / (S('z') + O * b), cost_payload=S('sent') / S('z'), plain=sum((r['plain'] + O) * r['blocks'] for r in R) / (S('z') + O * b), live=sum(r['live'] * r['blocks'] for r in R) / b, worst_live=min(r['live'] for r in R), err=max(r['err'] for r in R), smax=max(r['smax'] for r in R), late=sum(r['late'] * r['blocks'] for r in R) / b, wmax=max(r['wmax'] for r in R), wmax_median=float(np.median([r['wmax'] for r in R])), qmax=max(r['qmax'] for r in R), qmax_median=float(np.median([r['qmax'] for r in R])), qover10=sum(r['qmax'] > 10 for r in R), extra=max(r['extra'] for r in R), changes=S('changes'), hist=np.sum([r['hist'] for r in R], 0), waits=np.sum([r['waits'] for r in R], 0), maxsize=sum((r['biggest'] + O) * r['blocks'] for r in R) / (S('z') + O * b))
if __name__ == '__main__':
    out = {}; J = [(.5, f, 1, 3600) for f in (1, 1.1, 1.2, 1.3, 1.5)] + [(.5, 1.2, 0, 3600), (.5, 1.2, 2, 3600), (.5, 1.2, 1, 900), (.25, 1.2, 1, 3600), (1, 1.2, 1, 3600)]
    if len(sys.argv) > 2: J = [J[int(i)] for i in sys.argv[2].split(',')]
    for s in sys.argv[1].split(','):
        A = sessions(s)
        for d, f, mode, rev in J:
            R = pmap(job, [(a, d, f, mode, rev) for a in A]); t = total(R); k = '%s|%s|%s|%d|%d' % (s, d, f, mode, rev); out[k] = t; print(k, ' '.join('%s=%s' % (q, round(float(t[q]), 4)) for q in ('persons', 'exact', 'cost', 'live', 'worst_live', 'err', 'late', 'wmax', 'wmax_median', 'qmax', 'qover10', 'extra', 'changes', 'plain', 'maxsize')), flush=True)
            if (d, f, mode, rev) == (.5, 1.2, 1, 3600): out[s + '|each'] = [r for r in R if r]
    save('scheme_' + sys.argv[1], out)
