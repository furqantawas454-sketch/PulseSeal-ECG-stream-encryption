"""All data figures (vector PDF + 600 dpi PNG). usage: 09_figures.py [names]"""
from attack import *; import glob, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
for p in glob.glob('/usr/share/**/texgyrepagella-*.otf', recursive=True): fm.fontManager.addfont(p)
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['TeX Gyre Pagella', 'Palatino', 'DejaVu Serif'], 'mathtext.fontset': 'stix', 'font.size': 8, 'axes.labelsize': 8, 'axes.titlesize': 8.5, 'legend.fontsize': 7, 'xtick.labelsize': 7, 'ytick.labelsize': 7, 'axes.linewidth': .6, 'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'legend.frameon': False})
BL, OR, GN, PK, YE, GR = '#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#666666'; COL = dict(afdb=BL, ltafdb=OR, cpsc2021=GN); NAME = dict(afdb='AFDB', ltafdb='LTAFDB', cpsc2021='CPSC2021'); MK = dict(afdb='o', ltafdb='s', cpsc2021='^')
def out(f, n): f.savefig(os.path.join(FIG, n + '.pdf'), bbox_inches='tight', pad_inches=.02, dpi=300); f.savefig(os.path.join(FIG, n + '.png'), bbox_inches='tight', pad_inches=.02, dpi=600); plt.close(f)
def allres(pre): r = {}; [r.update(json.load(open(p))) for p in sorted(glob.glob(os.path.join(RES, pre + '*.json')))]; return r
def example(label, name='04936', skip=0):
    """a clean minute of the wanted rhythm"""
    r = D.load(os.path.join(D.DATA, 'afdb', name + '.npz')); l = D.labels(r, 15000, len(r['x']) // 15000); i = np.where(l == label)[0][skip]; return r['x'][i * 15000:(i + 1) * 15000].astype(float)
EX = {0: ('04936', 20), 1: ('04936', 40)}
def idea():
    f, ax = plt.subplots(2, 2, figsize=(7.1, 2.7), sharex='col', gridspec_kw=dict(hspace=.18, wspace=.1, height_ratios=[1.1, 1])); n = 62
    for j, (c, t, col) in enumerate(((0, 'Normal rhythm', BL), (1, 'Atrial fibrillation', OR))):
        x = example(c, *EX[c])[:2500]; z = P.block_sizes(x.astype('i2'), n, 12); a = ax[0, j]; a.plot(np.arange(len(x)) / 250, (x - np.median(x)) / 200, color='k', lw=.6); a.set_title('(%s) %s' % ('ab'[j], t)); a.set_ylim(-2.1, 1.0); b = ax[1, j]; b.bar((np.arange(len(z)) + .5) * n / 250, z, n / 250 * .86, color=col); b.set_ylim(20, 62); b.set_xlabel('time (s)'); b.set_xlim(0, 10)
        if j: a.set_yticklabels([]); b.set_yticklabels([])
    ax[0, 0].set_ylabel('ECG (mV)'); ax[1, 0].set_ylabel('packet size (bytes)'); f.align_ylabels(); out(f, 'fig_idea')
def leak():
    L_ = allres('leak_length'); f, ax = plt.subplots(1, 3, figsize=(7.1, 2.25), gridspec_kw=dict(wspace=.5, width_ratios=[1.15, 1, .9])); a = ax[0]; ds = (.25, .5, 1, 2, 4)
    for s in SETS: v = [L_['%s|%s|trees' % (s, d)] for d in ds]; q = [r['auc'] for r in v]; a.errorbar(np.arange(5) + {'afdb': -.06, 'ltafdb': 0, 'cpsc2021': .06}[s], q, [[r['auc'] - r['lo'] for r in v], [r['hi'] - r['auc'] for r in v]], color=COL[s], marker=MK[s], ms=3.5, lw=1, elinewidth=.7, capsize=1.5, label=NAME[s])
    a.axhline(.5, color=GR, lw=.7, ls=':'); a.text(-.1, .507, 'guessing', fontsize=6.5, color=GR, va='bottom'); a.set_xticks(range(5), ['0.25', '0.5', '1', '2', '4']); a.set(xlabel='seconds of ECG in one packet', ylabel='AUC of the attack', ylim=(.45, 1.01)); a.legend(loc='upper right', bbox_to_anchor=(1.04, 1.03), handlelength=1.2); a.set_title('(a) Atrial fibrillation')
    v = np.array(res('heart_rate')['points']); b = ax[1]; b.plot([30, 180], [30, 180], color=GR, lw=.6, ls=':'); b.scatter(v[:, 0], v[:, 1], s=2, color=BL, alpha=.35, linewidths=0, rasterized=True); b.set(xlabel='true heart rate (1/min)', ylabel='rate from sizes (1/min)', xlim=(35, 165), ylim=(35, 185)); b.set_title('(b) Heart rate')
    T = res('leak_transfer'); c = ax[2]; M = np.array([[T[a_ + '>' + b_]['auc'] if a_ != b_ else L_[a_ + '|0.5|trees']['auc'] for b_ in SETS] for a_ in SETS]); im = c.imshow(M, cmap='cividis', vmin=.5, vmax=1); N = [NAME[s] for s in SETS]; c.set_xticks(range(3), N, rotation=25, ha='right', rotation_mode='anchor'); c.set_yticks(range(3), N); c.set_xlabel('attacked set'); c.set_ylabel('training set', labelpad=1); c.set_title('(c) Other training data'); [s.set_visible(False) for s in c.spines.values()]
    [c.text(j, i, '%.2f' % M[i, j], ha='center', va='center', fontsize=8, color='k') for i in range(3) for j in range(3)]; out(f, 'fig_leak')
def stream():
    """a noisy stretch: what the sender does"""
    r = D.load(os.path.join(D.DATA, 'afdb', '08378.npz')); x = r['x']; n = 125; q = P.pack(x, n, 12, 250); z = P.block_sizes(x, n, 12); sh = q.shift.astype(int); c = np.convolve(sh > 0, np.ones(240), 'same'); c[:7200] = 0; m = int(np.where((c > 30) & (c < 100))[0][0]); a0 = max(m - 180, 0); w = np.arange(a0, a0 + 720); t = (w - a0) * .5
    y, lv, ms = P.unpack(q.pay, np.ones(len(q.pay), 'u1'), q.nb, n, 12); f, ax = plt.subplots(4, 1, figsize=(7.1, 4.1), sharex=True, gridspec_kw=dict(hspace=.2, height_ratios=[1.2, 1, .75, .75])); xx = x[a0 * n:(a0 + 720) * n].astype(float)
    ax[0].plot(np.arange(len(xx)) / 250, (xx - np.median(xx)) / 200, color='k', lw=.35, rasterized=True); ax[0].set_ylabel('ECG (mV)'); ax[1].step(t, z[w], where='post', color=GR, lw=.6, label='bytes needed without loss'); ax[1].step(t, q.size[w], where='post', color=OR, lw=1.3, label='bytes sent'); ax[1].set_ylabel('bytes'); ax[1].legend(loc='upper right', ncol=2); ax[1].set_ylim(50, max(z[w].max(), q.size[w].max()) * 1.3)
    e = np.abs(lv.astype(int) - x[:len(lv)]).reshape(-1, n).max(1); ax[2].step(t, e[w] * 5, where='post', color=BL, lw=.8); ax[2].set_ylabel('live error\n(µV)'); ax[2].set_ylim(0, max(12, e[w].max() * 5 * 1.15)); ax[3].fill_between(t, q.backlog[w], step='post', color=GN, alpha=.35, lw=0); ax[3].step(t, q.backlog[w], where='post', color=GN, lw=.8); ax[3].set_ylabel('waiting\n(bytes)'); ax[3].set_ylim(0); ax[3].set_xlabel('time (s)'); ax[3].set_xlim(0, 360); f.align_ylabels(); print('stream', a0, 'max dropped', sh[w].max(), 'late blocks', (sh[w] > 0).sum(), 'max wait s', q.wait[w].max() * .5); out(f, 'fig_stream')
def trade():
    R = allres('scheme_'); Fs = (1, 1.1, 1.2, 1.3, 1.5); f, ax = plt.subplots(1, 3, figsize=(7.1, 2.2), gridspec_kw=dict(wspace=.5)); edges = [.25, 1, 5, 10, 30, 60, 300, 1800, 7200]
    for s in SETS:
        v = [R['%s|0.5|%s|1|3600' % (s, q)] for q in Fs]; ax[0].plot(Fs, [r['cost'] for r in v], color=COL[s], marker=MK[s], ms=3.5, lw=1, label=NAME[s]); ax[1].plot(Fs, [100 * r['live'] for r in v], color=COL[s], marker=MK[s], ms=3.5, lw=1); h = np.array(v[2]['waits'], float); ax[2].plot(edges, 100 * (1 - np.cumsum(h) / h.sum())[:-1], color=COL[s], marker=MK[s], ms=3.5, lw=1)
    ax[0].set(xlabel='size factor $f$', ylabel='cost (times unprotected)', title='(a) Bytes sent'); ax[1].set(xlabel='size factor $f$', ylabel='exact at once (% of blocks)', title='(b) Live signal'); ax[2].set(xlabel='waiting time (s)', ylabel='blocks not yet exact (%)', title='(c) Waiting for exact values', xscale='log'); ax[2].set_xticks([1, 10, 100, 1000], ['1', '10', '100', '1000']); ax[2].set_ylim(0); [a.axvline(1.2, color=GR, lw=.6, ls=':') for a in ax[:2]]; ax[1].legend(*ax[0].get_legend_handles_labels(), loc='lower right'); out(f, 'fig_trade')
def defence():
    K_ = allres('leak_kind'); C_ = res('padding_cost'); R = allres('scheme_'); A = res('after'); L_ = allres('leak_length'); f, ax = plt.subplots(1, 3, figsize=(7.1, 2.35), sharey=True, gridspec_kw=dict(wspace=.1)); T = (('none', 'none', 'o', GR), ('16 bytes', 'multiples of 16', 's', BL), ('32 bytes', 'multiples of 32', 'D', GN), ('power of two', 'powers of two', '^', YE), ('random', 'random', 'v', PK))
    for a, s in zip(ax, SETS):
        for k, t, m, c in T: r = L_[s + '|0.5|trees'] if k == 'none' else K_[s + '|pad ' + k]; x = 1 if k == 'none' else C_[s][k]; a.errorbar(x, r['auc'], [[r['auc'] - r['lo']], [r['hi'] - r['auc']]], color=c, marker=m, ms=4.5, elinewidth=.7, capsize=1.5, ls='', label=t)
        a.plot(R[s + '|0.5|1.2|1|3600']['plain'], .5, marker='X', ms=6, color='k', ls='', label='no compression'); a.plot(R[s + '|0.5|1.2|1|3600']['cost'], .5, marker='*', ms=10, color=OR, ls='', label='PulseSeal'); a.axhline(.5, color=GR, lw=.6, ls=':', zorder=0); a.set_title('(%s) %s' % ('abc'[SETS.index(s)], NAME[s])); a.set_xlabel('cost (times unprotected)'); a.set_xlim(.9, 2.7); a.set_ylim(.44, 1.0)
    ax[0].set_ylabel('AUC of the attack'); h, l = ax[0].get_legend_handles_labels(); f.legend(h, l, loc='lower center', bbox_to_anchor=(.5, -.17), ncol=7, columnspacing=1.1, handletextpad=.2); out(f, 'fig_defence')
def day():
    """one person with episodes of atrial fibrillation over a day"""
    best = None
    for p in D.files('ltafdb'):
        r = D.load(p); l = D.labels(r, 7680, len(r['x']) // 7680); a, b = (l == 1).mean(), (l == 0).mean()
        if a > .2 and b > .35 and (np.diff(l) != 0).sum() < 60: best = p; break
    r = D.load(best); l = D.labels(r, 7680, len(r['x']) // 7680); z = P.block_sizes(r['x'], 64, 12); q = P.pack(r['x'], 64, 12, 128); m = len(l); zz = z[:m * 120].reshape(m, 120); t = np.arange(m) / 60; T = [f for f in D.files('ltafdb') if f != best][::2]; S, y, g = windows('ltafdb', .5); w = str(r['person']); p = trees(feats(S[g != w]), y[g != w], feats(zz)); f, ax = plt.subplots(3, 1, figsize=(7.1, 2.9), sharex=True, gridspec_kw=dict(hspace=.25, height_ratios=[1, 1, .9]))
    for a in ax: [a.axvspan(i / 60, (i + 1) / 60, color=YE, alpha=.35, lw=0) for i in np.where(l == 1)[0]]
    ax[0].plot(t, zz.mean(1), color=BL, lw=.6); ax[0].plot(t, zz.max(1), color=GR, lw=.35); ax[0].plot(t, zz.min(1), color=GR, lw=.35); ax[0].set_ylabel('unprotected\n(bytes)'); ax[1].plot(t, p, color=OR, lw=.5); ax[1].axhline(.5, color=GR, lw=.5, ls=':'); ax[1].set_ylabel('score of\nthe attacker'); ax[1].set_ylim(0, 1); ax[2].step(np.arange(m * 120) / 7200, q.size[:m * 120], where='post', color=GN, lw=1.2); ax[2].set_ylabel('PulseSeal\n(bytes)'); ax[2].set_ylim(0, 110); ax[2].set_xlabel('time (h)'); ax[2].set_xlim(0, m / 60); f.align_ylabels(); ok = l >= 0; print('day', best, 'AUC', roc_auc_score(l[ok], p[ok])); save('day', dict(record=os.path.basename(best), auc=roc_auc_score(l[ok], p[ok]), af=float((l == 1).mean()))); out(f, 'fig_day')
if __name__ == '__main__':
    for n in sys.argv[1:] or ('idea', 'leak', 'stream', 'trade', 'defence', 'day'): globals()[n]()
