"""Speed on one core and size of the working memory"""
from common import *
r = D.load(D.files('ltafdb')[0]); out = {}
for s, f in (('afdb', D.files('afdb')[0]), ('ltafdb', D.files('ltafdb')[0])):
    r = D.load(f); fs = int(r['fs']); n = fs // 2; t = [time.perf_counter()]; q = P.pack(r['x'], n, 12, fs); t.append(time.perf_counter()); inf = P.info(n, 12, fs); C = P.seal(K, bytes(16), q, inf); t.append(time.perf_counter()); a, h, bad = P.open_(K, bytes(16), C, inf); t.append(time.perf_counter()); y = P.unpack(a, h, q.nb, n, 12)[0]; t.append(time.perf_counter()); assert (y == r['x'][:len(y)]).all()
    d = np.diff(t); m = len(C); out[s] = dict(hours=m * .5 / 3600, packets=m, encode=d[0] / m * 1e6, seal=d[1] / m * 1e6, open=d[2] / m * 1e6, decode=d[3] / m * 1e6, backlog=int(q.backlog.max())); print(s, out[s])
save('speed', out)
