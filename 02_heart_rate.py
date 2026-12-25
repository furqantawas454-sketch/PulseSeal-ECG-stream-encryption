"""Heart rate and extra beats from packet sizes (MIT-BIH Arrhythmia Database, 30 s windows)."""
from attack import *
def rate_from_sizes(z, d):
    """strongest rhythm between 40 and 180 beats per minute in the autocorrelation"""
    z = z - z.mean(); T = len(z); m = 4 * T; f = np.abs(np.fft.rfft(z, m))**2; up = max(1, int(np.ceil(d / .01))); F = np.zeros(m * up // 2 + 1, complex); F[:len(f)] = f; ac = np.fft.irfft(F, m * up); lag = np.arange(len(ac)) * d / up
    q = (lag >= 60 / 180) & (lag <= 60 / 40); return 60 / lag[q][ac[q].argmax()]
def job(a):
    f, d = a; r = D.load(f); fs = 360; n = round(d * fs); z = P.block_sizes(r['x'], n, 12).astype(float); w = round(30 / d); b = r['beats']; o = []
    for i in range(len(z) // w):
        t = b[(b[:, 0] >= i * w * n) & (b[:, 0] < (i + 1) * w * n)]
        if len(t) >= 10: o.append((60 * fs / np.median(np.diff(t[:, 0])), rate_from_sizes(z[i * w:(i + 1) * w], d), t[:, 1].sum()))
    return o
out = {}
for d in (.1, .2, .25, .3, .5):
    v = np.array(sum(pmap(job, [(f, d) for f in D.files('mitdb')], JOBS), [])); e = np.abs(v[:, 0] - v[:, 1]); m = np.abs(v[:, 0] - np.median(v[:, 0])); out[str(d)] = dict(median=np.median(e), within5=(e < 5).mean(), guess=np.median(m), guess5=(m < 5).mean(), windows=len(v)); print(d, out[str(d)], flush=True)
    if d == .1: out['points'] = v[:, :2].round(1)
# windows with at least three ventricular beats against windows with none
def vjob(a):
    f, d = a; r = D.load(f); n = round(d * 360); w = round(30 / d); z = P.block_sizes(r['x'], n, 12); b = r['beats']; m = len(z) // w; c = np.array([b[(b[:, 0] >= i * w * n) & (b[:, 0] < (i + 1) * w * n), 1].sum() for i in range(m)]); return z[:m * w].reshape(m, w), np.where(c >= 3, 1, np.where(c == 0, 0, -1)), str(r['person'])
for d in (.1, .25, .5, 1):
    R = pmap(vjob, [(f, d) for f in D.files('mitdb')], JOBS); S = np.concatenate([r[0] for r in R]); y = np.concatenate([r[1] for r in R]); g = np.concatenate([[r[2]] * len(r[1]) for r in R]); k = y >= 0; out['extra%s' % d] = report(y[k], folds(S[k], y[k], g[k]), g[k]); print('extra beats', d, out['extra%s' % d], flush=True)
save('heart_rate', out)
