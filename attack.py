"""The attacker: sees only the size of every packet and says whether a minute shows atrial fibrillation."""
from common import *
JOBS = int(os.environ.get('JOBS', 4))
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
def feats(S):
    """level, spread, quantiles, change from packet to packet, autocorrelation, spectrum"""
    S = S.astype(float); m = S.mean(1, keepdims=True); sd = S.std(1, keepdims=True); Z = (S - m) / (sd + 1e-9); T = S.shape[1]
    F = np.abs(np.fft.rfft(Z, axis=1))[:, 1:]**2; F /= F.sum(1, keepdims=True) + 1e-9; f = np.fft.rfft(Z, 2 * T); ac = np.fft.irfft(np.abs(f)**2)[:, 1:min(41, T // 2)] / T
    fb = np.stack([c.sum(1) for c in np.array_split(F, min(40, F.shape[1]), axis=1)], 1)
    return np.hstack([m, sd, np.quantile(Z, [.05, .25, .5, .75, .95], axis=1).T, np.abs(np.diff(Z)).mean(1, keepdims=True), -(F * np.log(F + 1e-12)).sum(1, keepdims=True), F.max(1, keepdims=True), ac, fb])
def rocket(S, n=500, seed=0):
    """random convolution kernels (Dempster et al.): share of positive values and maximum of each filtered signal"""
    rng = np.random.default_rng(seed); T = S.shape[1]; Z = S.astype('f4'); Z = (Z - Z.mean(1, keepdims=True)) / (Z.std(1, keepdims=True) + 1e-6); f = np.fft.rfft(Z, 2 * T); o = []
    for _ in range(n):
        k = rng.choice([5, 7, 9] if T < 60 else [7, 9, 11]); w = rng.normal(size=k); w -= w.mean(); d = int(2**rng.uniform(0, np.log2(max((T - 1) / (k - 1), 1.01)))); q = np.zeros(2 * T); q[np.arange(k) * d] = w
        y = np.fft.irfft(f * np.fft.rfft(q), 2 * T)[:, (k - 1) * d:T] + rng.uniform(-1, 1); o += [(y > 0).mean(1), y.max(1)]
    return np.array(o, 'f4').T
def trees(A, ya, B): return ExtraTreesClassifier(200, min_samples_leaf=3, max_features=.3, class_weight='balanced', random_state=0, n_jobs=JOBS).fit(A, ya).predict_proba(B)[:, 1]
def ridge(A, ya, B): s = StandardScaler().fit(A); w = np.where(ya == 1, (1 - ya).sum() / ya.sum(), 1.); return Ridge(alpha=1000).fit(s.transform(A), 2 * ya - 1, w).predict(s.transform(B)) / 2 + .5
KIND = {'trees': (feats, trees), 'kernels': (rocket, ridge)}
def folds(S, y, g, kind='trees', k=8):
    """every person is tested by a model that has never seen this person"""
    F, f = KIND[kind]; X = F(S); p = np.zeros(len(y))
    for a, b in GroupKFold(k).split(X, y, g): p[b] = f(X[a], y[a], X[b])
    return p
def transfer(S, y, S2, kind='trees'): F, f = KIND[kind]; return f(F(S), y, F(S2))
def report(y, p, g, boot=1000):
    """area under the curve and balanced accuracy, with 95% interval from drawing persons again"""
    u = np.unique(g); ix = [np.where(g == i)[0] for i in u]; rng = np.random.default_rng(0); b = []
    for _ in range(boot):
        q = np.concatenate([ix[i] for i in rng.integers(len(u), size=len(u))])
        if 0 < y[q].mean() < 1: b.append(roc_auc_score(y[q], p[q]))
    return dict(auc=roc_auc_score(y, p), acc=balanced_accuracy_score(y, p > .5), lo=np.quantile(b, .025) if b else None, hi=np.quantile(b, .975) if b else None, windows=len(y), persons=len(u), af=int(y.sum()))
def one(a):
    """windows of one minute: sizes, label, person"""
    s, f, d, kind, minutes = a; r = D.load(f); fs = int(r['fs']); n = round(d * fs); w = round(60 * minutes / d); z = P.block_sizes(r['x'], n, BITS[s], kind); m = len(z) // w; return z[:m * w].reshape(m, w).astype('i4'), D.labels(r, w * n, m), str(r['person'])
def windows(s, d, kind=0, cap=60, minutes=1):
    """at most `cap` windows per person and class, drawn at random"""
    R = pmap(one, [(s, f, d, kind, minutes) for f in D.files(s)], JOBS); S = np.concatenate([r[0] for r in R]); y = np.concatenate([r[1] for r in R]); g = np.concatenate([[r[2]] * len(r[1]) for r in R]); rng = np.random.default_rng(1); k = []
    for i in np.unique(g):
        for c in (0, 1): q = np.where((g == i) & (y == c))[0]; k.append(rng.permutation(q)[:cap])
    k = np.sort(np.concatenate(k)); return S[k], y[k].astype(int), g[k]
def shuffled(S): rng = np.random.default_rng(2); return np.array([rng.permutation(r) for r in S])
PAD = {'none': lambda S: S, '16 bytes': lambda S: -(-S // 16) * 16, '32 bytes': lambda S: -(-S // 32) * 32, 'power of two': lambda S: 2**np.ceil(np.log2(S)).astype(int)}
