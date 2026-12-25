"""What can still be read from the hourly packet size?"""
from attack import *; import importlib; S3 = importlib.import_module('03_scheme')
def job(a):
    s, k, F = a; r = [D.load(f) for f in F]; x = np.concatenate([q['x'] for q in r]); fs = int(r[0]['fs']); n = fs // 2
    if len(x) < 2 * P.CAL * fs: return None
    lab = []; 
    for q in r: l = np.zeros(len(q['x']), 'i1') - 1; ry = q['rhythm']; [l.__setitem__(slice(s0, ry[i + 1, 0] if i + 1 < len(ry) else None), c) for i, (s0, c) in enumerate(ry)]; lab.append(l)
    lab = np.concatenate(lab); q = P.pack(x, n, BITS[s], fs); w = 120; m = q.nb // w; R = q.size[:m * w].reshape(m, w); L_ = lab[:m * w * n].reshape(m, -1); y = np.where((L_ == 1).all(1), 1, np.where((L_ == 0).all(1), 0, -1)); 
    h = []                                                   # hours between two reviews: the size chosen after the hour, before it, and the usual size of the person
    H = [10 + 120 * 0] ; st = 2 * P.CAL; 
    for i in range((q.nb - st) // 7200):
        t = lab[(st + i * 7200) * n:(st + (i + 1) * 7200) * n]; ok = t[t >= 0]; nx = st + (i + 1) * 7200
        if len(ok) > .8 * len(t) and nx < len(q.size): h.append((q.size[nx], q.size[st + i * 7200], np.median(q.size[:q.nb]), (ok == 1).mean()))
    return R, y, k, h
out = {}
for s in SETS:
    J = [r for r in pmap(job, S3.sessions(s), JOBS) if r]; Rm = np.concatenate([r[0] for r in J]); y = np.concatenate([r[1] for r in J]); g = np.concatenate([[r[2]] * len(r[1]) for r in J]); rng = np.random.default_rng(1); k = []
    for i in np.unique(g):
        for c in (0, 1): q = np.where((g == i) & (y == c))[0]; k.append(rng.permutation(q)[:60])
    k = np.sort(np.concatenate(k)); X = Rm[k]; o = out[s] = report(y[k], folds(X, y[k], g[k]), g[k]); o['changing_minutes'] = int((X.max(1) != X.min(1)).sum()); w = [roc_auc_score(y[k][g[k] == i], X[g[k] == i, 0]) for i in np.unique(g[k]) if 0 < y[k][g[k] == i].mean() < 1]; o['within'] = np.mean(w); o['within_n'] = len(w); print(s, o, flush=True)
    h = [(a, r[2]) for r in J for a in r[3]]; H = np.array([a for a, _ in h], float); gh = np.array([b for _, b in h]); yh = (H[:, 3] >= .5).astype(int); XH = np.c_[H[:, 0], H[:, 0] / H[:, 2], H[:, 0] / H[:, 1]] if len(H) else 0
    if len(H) and len(np.unique(gh)) > 8:
        p = np.zeros(len(yh)); [p.__setitem__(b, trees(XH[a], yh[a], XH[b])) for a, b in GroupKFold(8).split(XH, yh, gh)]; out[s + '|hour'] = report(yh, p, gh); print(s, 'hours', out[s + '|hour'], flush=True)
save('after', out)
