"""How much do packet sizes say? Packet length, data sets, compressors, padding, control, transfer between data sets."""
from attack import *
part = sys.argv[1]; out = {}
def show(k, r): out[k] = r; print(k, '%.3f [%.3f-%.3f] acc %.3f' % (r['auc'], r['lo'], r['hi'], r['acc']), r['persons'], r['windows'], flush=True)
if part == 'length':
    for s in sys.argv[2:]:
        for d in (.25, .5, 1, 2, 4): S, y, g = windows(s, d); [show('%s|%s|%s' % (s, d, n), report(y, folds(S, y, g, n), g)) for n in (('trees', 'kernels') if d == .5 else ('trees',))]
if part == 'kind':
    for s in sys.argv[2:]:
        for k in (1, 2, 3): S, y, g = windows(s, .5, k); show('%s|kind%d' % (s, k), report(y, folds(S, y, g), g))
        S, y, g = windows(s, .5); show(s + '|shuffled', report(y, folds(shuffled(S), y, g), g))
        for n in list(PAD)[1:]: show(s + '|pad ' + n, report(y, folds(PAD[n](S), y, g), g))
        rng = np.random.default_rng(0); mx = int(S.mean()); show(s + '|pad random', report(y, folds(S + rng.integers(0, mx + 1, S.shape), y, g), g))
if part == 'transfer':
    W = {s: windows(s, .5) for s in SETS}
    for a in SETS:
        for b in SETS:
            if a != b: show(a + '>' + b, report(W[b][1], transfer(W[a][0], W[a][1], W[b][0]), W[b][2]))
save('_'.join(['leak', part] + sys.argv[2:]), out)
