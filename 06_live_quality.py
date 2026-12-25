"""Is the live signal good enough to find heartbeats? Peaks found in the live signal against peaks found in the original"""
from common import *; import wfdb.processing as W
def job(f):
    r = D.load(f); x = r['x']; s = P.pack(x, 180, 12, 360, f=1.0, mode=0); y, lv, ms = P.unpack(s.pay, np.ones(len(s.pay), 'u1'), s.nb, 180, 12); x = x[:len(lv)]; b = r['beats'][:, 0]; b = b[b < len(x)]; o = []
    for v in (x, lv): q = W.xqrs_detect(v / 200., 360, verbose=False); c = W.compare_annotations(b, q, 54); o += [c.tp, c.fn, c.fp]
    e = np.abs(lv.astype(int) - x); return o + [int((s.shift > 0).sum()), s.nb, int(e.max()), float((e.astype(float)**2).sum()), len(x)]
R = np.array(pmap(job, D.files('mitdb'))); t = R.sum(0); o = {n: dict(sens=t[i] / (t[i] + t[i + 1]), ppv=t[i] / (t[i] + t[i + 2])) for n, i in (('original', 0), ('live', 3))}; o.update(rounded=t[6] / t[7], err=R[:, 8].max(), rms=float((t[9] / t[10])**.5)); save('live_quality', o); print(o)
