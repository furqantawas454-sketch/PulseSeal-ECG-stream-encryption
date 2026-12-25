# PulseSeal: ECG streams whose packet sizes tell nothing about the heart

Code for the paper *Encrypted but Still Beating: Hiding the Heart Rhythm Revealed by ECG Packet Sizes* (Furqan Ahmad).

A heartbeat needs more bytes than the quiet part between two beats. When an ECG is compressed and then encrypted, the packet sizes still follow the heart. The first part of this code measures how much an attacker learns from the sizes. The second part is PulseSeal, which hides them.

* All packets between two hourly reviews have the same size
* The live signal has no extra delay. If a block does not fit, its lowest bits are sent later in free space
* In the end every sample is exact
* Built from a simple lossless coder, AES-256-GCM and HKDF-SHA256

## Quick use

```python
import os, numpy as np, pulseseal as P

fs, B = 250, 12                                     # samples per second, bits per sample
n = fs // 2                                         # half a second per packet
x = np.cumsum(np.random.default_rng(1).integers(-3, 4, fs * 1200)).astype('i2')

key, N = os.urandom(32), os.urandom(16)             # master key; new random session number for every session
inf = P.info(n, B, fs)
s = P.pack(x, n, B, fs)                             # payloads of equal size
packets = P.seal(key, N, s, inf)
pay, have, refused = P.open_(key, N, packets, inf)
exact, live, missing = P.unpack(pay, have, s.nb, n, B)
assert (exact == x[:s.nb * n]).all()
```

`python3 00_quick_check.py` runs a similar test in a few seconds.

## Requirements and running

Linux, `gcc` with zlib, Python 3.10 or newer, then `pip install -r requirements.txt`. The C part is compiled at the first import.

`./run_all.sh` runs everything. It first downloads the recordings to `raw/` and converts them to `data/`. The measured values of the paper are in `results/`, so `10_tables.py` can be run without the recordings. The key in `common.py` is for tests only.

## Files

| File | Purpose |
|---|---|
| `codec.c` | Lossless coder, live layer, refinement, choice of the packet size |
| `pulseseal.py` | The method: packing, sealing, opening, unpacking |
| `attack.py` | The attacks that see only packet sizes, and the padding methods |
| `data.py` | Readers for the recordings |
| `common.py` | Test key and helper functions |

## Scripts, figures and tables

| Script | Produces |
|---|---|
| `00_quick_check.py` | Small test without recordings |
| `00_download_recordings.sh` | Downloads and converts the recordings |
| `01_leak.py` | Table 2, Fig. 2(a) and 2(c), AUC values of Table 4 |
| `02_heart_rate.py` | Fig. 2(b) and Section 4.4 |
| `03_scheme.py` | Table 3, Fig. 7, lower part of Table 4 |
| `04_after.py` | Table 5 |
| `05_loss_and_attacks.py` | Tables 6, 8 and 9 |
| `06_live_quality.py` | Section 6.4 |
| `07_speed.py` | Table 7 |
| `08_padding_cost.py` | Cost values of Table 4 |
| `09_figures.py` | Figs. 1 to 3 and 6 to 8 |
| `10_tables.py` | LaTeX files of the tables, written to `paper/` |

Figures 4 and 5 are drawn in LaTeX.

## Recordings

The recordings are not included. Please follow the licences of their owners.

* MIT-BIH Atrial Fibrillation Database, <https://doi.org/10.13026/C2MW2D>
* Long-Term AF Database, <https://physionet.org/content/ltafdb/1.0.0/>
* 4th China Physiological Signal Challenge 2021, <https://doi.org/10.13026/ksya-qw89>
* MIT-BIH Arrhythmia Database, <https://doi.org/10.13026/C2F305>

The download script uses public copies on Hugging Face and Zenodo.

## Limits

The packet sizes were computed from recordings and not captured from a device. The size that is chosen once per hour and the length of the recording are public. This is research code and not a medical product.

## License

MIT, see `LICENSE`.
