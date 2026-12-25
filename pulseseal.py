"""PulseSeal: constant-size sealed packets for one ECG lead. Codec in codec.c, sealing with AES-256-GCM."""
import ctypes as C, os, subprocess, struct, numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag
HERE = os.path.dirname(os.path.abspath(__file__)); SO = os.path.join(HERE, 'codec.so')
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(os.path.join(HERE, 'codec.c')): subprocess.check_call(['gcc', '-O3', '-march=native', '-shared', '-fPIC', '-o', SO, os.path.join(HERE, 'codec.c'), '-lz'])
L = C.CDLL(SO); I = C.c_int; G = C.c_long; L.encode.restype = G
def ptr(a): return a.ctypes.data_as(C.c_void_p)
SIZES = tuple(range(32, 128, 8)) + tuple(range(128, 256, 16)) + (256, 320, 384, 448, 512)      # public list of payload sizes
LIST = np.array(SIZES, 'i4'); KEEP, CAL, REVIEW, TAIL, OVER, F = 4, 300, 3600, 60, 20, 1.2
# bits of a sample that are always sent live | seconds before the first choice | seconds between reviews | step of the stream length in seconds | counter + tag bytes per packet | size factor
class Stream: pass

def block_sizes(x, n, B, kind=0): nb = len(x) // n; o = np.zeros(nb, 'i4'); x = np.ascontiguousarray(x[:nb * n], 'i2'); L.sizes(ptr(x), G(nb), I(n), I(B), I(kind), ptr(o)); return o
def pack(x, n, B, fs, f=F, mode=1, review=REVIEW, fixed=None):
    """codec for a whole recording. mode 0: size chosen once, 1: reviewed every hour, 2: reviewed, may only grow. fixed: one given size from the start"""
    d = n / fs; per = lambda t: max(1, round(t / d)); nb = len(x) // n; assert nb <= 2**24, 'start a new session'; x = np.ascontiguousarray(x[:nb * n], 'i2'); mx = 6 * nb + 20 * per(TAIL); W = int(LIST[-1]); s = Stream()
    pay = np.empty((mx, W), 'u1'); ru = np.zeros(mx, 'i4'); s.shift = np.zeros(nb, 'u1'); done = np.zeros(nb, 'i8'); bl = np.zeros(mx, 'i4'); R0 = fixed or next(v for v in SIZES if v >= 2 + -(-n * B // 8))
    u = L.encode(ptr(x), G(nb), I(n), I(B), I(W), I(R0), I(2**31 - 1 if fixed else per(CAL)), I(per(review)), I(mode), C.c_double(f), ptr(LIST), I(len(LIST)), I(B - KEEP), I(per(TAIL)), ptr(pay), ptr(ru), ptr(s.shift), ptr(done), ptr(bl), G(mx)); assert u > 0, u
    s.pay, s.size, s.wait, s.backlog, s.n, s.B, s.nb = pay[:u], ru[:u], done - np.arange(nb), bl[:u], n, B, nb; return s
def unpack(pay, have, nb, n, B):
    y = np.zeros(nb * n, 'i2'); lv = y.copy(); ms = np.zeros(nb, 'u1'); pay = np.ascontiguousarray(pay); have = np.ascontiguousarray(have, 'u1')
    L.decode(ptr(pay), ptr(have), G(len(pay)), G(nb), I(n), I(B), I(pay.shape[1]), ptr(y), ptr(lv), ptr(ms)); return y, lv, ms
def key(K, N, inf): return HKDF(hashes.SHA256(), 32, N, b'PulseSeal v1|' + inf).derive(K)
def info(n, B, fs): return struct.pack('<3I', n, B, fs)
def seal(K, N, s, inf):
    """packet = 4 byte counter | ciphertext | 16 byte tag; the counter is also the nonce of AES-GCM"""
    a = AESGCM(key(K, N, inf)); return [struct.pack('>I', u) + a.encrypt(struct.pack('>QI', 0, u), p[:r].tobytes(), None) for u, (p, r) in enumerate(zip(s.pay, s.size))]
def open_(K, N, packets, inf):
    """returns payloads and arrival flags; packets with a wrong tag, unknown size or repeated counter are refused"""
    a = AESGCM(key(K, N, inf)); got = {}; bad = 0
    for c in packets:
        try:
            if len(c) - OVER not in SIZES: raise InvalidTag
            u = struct.unpack('>I', c[:4])[0]
            if u in got: raise InvalidTag
            got[u] = a.decrypt(struct.pack('>QI', 0, u), c[4:], None)
        except InvalidTag: bad += 1
    m = max(got) + 1 if got else 0; pay = np.zeros((m, SIZES[-1]), 'u1'); have = np.zeros(m, 'u1')
    for u, p in got.items(): pay[u, :len(p)] = np.frombuffer(p, 'u1'); have[u] = 1
    return pay, have, bad
