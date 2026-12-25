"""Lost packets, and changed, repeated, swapped and foreign packets"""
from common import *
def loss(a):
    f, p, burst = a; r = D.load(f); x = r['x'][:3600 * 4 * int(r['fs'])]; n = int(r['fs']) // 2; s = P.pack(x, n, 12, int(r['fs'])); rng = np.random.default_rng(int(p * 1000)); m = len(s.pay)
    if burst: h = np.ones(m, 'u1'); [h.__setitem__(slice(a, a + burst), 0) for a in rng.integers(0, m, max(1, int(m * p / burst)))]
    else: h = (rng.random(m) >= p).astype('u1')
    y, lv, ms = P.unpack(s.pay, h, s.nb, n, 12); e = np.abs(y.astype(int) - x[:s.nb * n]).reshape(-1, n).max(1); got = ms < 255; assert (e[ms == 0] == 0).all() and (got == h[:s.nb].astype(bool)).all()
    return s.nb, int((h[:s.nb] == 0).sum()), int((ms == 0).sum()), int(got.sum()), int(e[got].max())
out = {'loss': {}}
for p, b in ((.01, 0), (.05, 0), (.1, 0), (.2, 0), (.05, 20), (.05, 120)):
    v = np.array(pmap(loss, [(f, p, b) for f in D.files('afdb')])); t = v.sum(0); out['loss']['%s|%d' % (p, b)] = dict(lost=t[1] / t[0], exact=t[2] / t[3], open=int(t[3] - t[2]), err=v[:, 4].max()); print(p, b, out['loss']['%s|%d' % (p, b)])
r = D.load(D.files('afdb')[0]); x = r['x'][:250 * 5400]; inf = P.info(125, 12, 250); N = bytes(16); s = P.pack(x, 125, 12, 250); C = P.seal(K, N, s, inf); rng = np.random.default_rng(5); T = {}
pay, have, bad = P.open_(K, N, C, inf); assert bad == 0 and (pay == s.pay).all(); y = P.unpack(pay, have, s.nb, 125, 12)[0]; assert (y == x[:len(y)]).all()
def bits(c, k): c = bytearray(c); [c.__setitem__(j >> 3, c[j >> 3] ^ 1 << (j & 7)) for j in rng.choice(len(c) * 8, k, replace=False)]; return bytes(c)
t = 10000; ix = rng.integers(0, len(C), t)
def refused(L, key=K, nonce=N, i=inf): return sum(P.open_(key, nonce, [c], i)[2] for c in L)
T['one bit changed'] = refused([bits(C[i], 1) for i in ix]); T['ten bits changed'] = refused([bits(C[i], 10) for i in ix]); T['counter changed'] = refused([int.to_bytes(int(i + 1 + rng.integers(1000)), 4, 'big') + C[i][4:] for i in ix]); T['cut to a smaller size'] = refused([C[i][:P.SIZES[P.SIZES.index(len(C[i]) - 20) - 1] + 20] for i in ix])
N2 = bytes(15) + b'\1'; C2 = P.seal(K, N2, s, inf); T['packet of another session'] = refused([C2[i] for i in ix]); T['packet with another key'] = refused([C[i] for i in ix], key=bytes(32)); T['wrong settings'] = refused([C[i] for i in ix], i=P.info(125, 12, 360))
a, h, bad = P.open_(K, N, C + [C[i] for i in ix], inf); T['packet repeated'] = bad; assert (a == s.pay).all(); q = rng.permutation(len(C)); a, h, bad = P.open_(K, N, [C[i] for i in q], inf); out['shuffled_ok'] = bool((a == s.pay).all() and bad == 0)
out['refused'] = T; out['tries'] = t; print(T, out['shuffled_ok'])
# simple checks of the encrypted bytes
B = np.frombuffer(b''.join(c[4:] for c in C), 'u1'); PB = np.concatenate([p[:r] for p, r in zip(s.pay, s.size)]); H = lambda v: float(-sum(q * np.log2(q) for q in np.bincount(v, minlength=256) / len(v) if q)); chi = lambda v: float(((np.bincount(v, minlength=256) - len(v) / 256)**2 / (len(v) / 256)).sum()); cor = lambda v: float(np.corrcoef(v[:-1], v[1:])[0, 1])
k2 = bytearray(K); k2[0] ^= 1; d = lambda A: float(np.mean([np.unpackbits(np.frombuffer(a[4:], 'u1') ^ np.frombuffer(b[4:], 'u1')).mean() for a, b in zip(C, A)])); x2 = x.copy(); x2[700000] += 1; s2 = P.pack(x2, 125, 12, 250); C3 = P.seal(K, N2, s2, inf); m = min(len(C), len(C3))
out['bytes'] = dict(n=len(B), entropy=H(B), entropy_plain=H(PB), chi=chi(B), chi_plain=chi(PB), corr=cor(B), corr_plain=cor(PB), key=d(P.seal(bytes(k2), N, s, inf)), session=d(C2)); print(out['bytes']); save('loss_and_attacks', out)
