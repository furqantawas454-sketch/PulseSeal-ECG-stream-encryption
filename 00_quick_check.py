"""Small test without any download: an artificial heartbeat signal is sealed, opened and compared (a few seconds)."""
import os, numpy as np, pulseseal as P
fs, B = 250, 12; n = fs // 2; t = np.arange(fs * 1200) / fs; rng = np.random.default_rng(1)
beats = np.cumsum(rng.normal(.8, .05, 1600)); x = np.zeros(len(t))
for b in beats[beats < t[-1] - 1]: i = int(b * fs); q = np.arange(-15, 16); x[i - 15:i + 16] += 200 * np.exp(-q**2 / 12.)
noise = np.where((t > 500) & (t < 530), 40, 2); x = np.round(np.clip(x + rng.normal(0, 1, len(t)) * noise, -2000, 2000)).astype('i2')     # 30 s of strong noise
key, N, inf = os.urandom(32), os.urandom(16), P.info(n, B, fs)
s = P.pack(x, n, B, fs); C = P.seal(key, N, s, inf); pay, have, bad = P.open_(key, N, C, inf); y, live, missing = P.unpack(pay, have, s.nb, n, B)
assert bad == 0 and (y == x).all() and not missing.any(); print('exact after', len(C), 'packets; sizes used:', sorted({len(c) for c in C}))
print('largest live error:', np.abs(live.astype(int) - x).max(), 'steps; longest wait:', s.wait.max() / 2, 's')
c = bytearray(C[10]); c[30] ^= 1; assert P.open_(key, N, [bytes(c)], inf)[2] == 1; print('changed packet refused')
