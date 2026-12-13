"""Closing-slide figures: what the PSRR buys in PLL jitter, and where the design sits among published LDOs.

jitter_vs_ldo.png : supply-induced deterministic jitter of a PLL's LC VCO fed by each LDO.
positioning.png   : worst-case PSRR vs. the frequency up to which it is reported, for this work and prior art.

VCO and PLL parameters are not assumed. They come from sim/data/vco_literature.csv (every value traced to a
table or section of a published paper): normalized LC-VCO supply pushing kn = (df/f0)/dV is the median and
interquartile range over the listed sources, and the PLL bandwidth is the published SerDes TX value.

Model (single supply tone of amplitude a on the 1.8 V rail, first-order PLL high-pass on VCO noise):
    ripple at the VCO      a_vco = a * |PSRR(f)|
    peak phase deviation   phi   = kn * f0 * a_vco / sqrt(f^2 + f_bw^2)         [rad]
    pk-pk jitter           DJ    = 2 * phi / (2 pi f0) = kn * a_vco / (pi * sqrt(f^2 + f_bw^2))
The VCO frequency f0 cancels, so only the normalized pushing kn is needed.
"""
import csv
import statistics as st
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from spice import ROOT, db
import conventional, ncm
from ablation import INK, GHOST, GRID, RED, style_axes

FS = 1.5        # slide figures are shown at ~40 % of drawn size
FS_LEG = 1.2
JOUT = ROOT / 'ablation' / 'journey'
LIT = ROOT / 'sim' / 'data' / 'vco_literature.csv'

plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix', 'font.size': 10.2*FS, 'axes.edgecolor': INK, 'axes.linewidth': 0.9,
    'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'savefig.facecolor': 'white',
})

A_RIPPLE = 10e-3   # 10 mV peak supply tone on the 1.8 V rail (results scale linearly)
F_BW = 2e6         # PLL bandwidth: Bulzacchelli et al., JSSC 2006 (PLL on its own 1.8 V supply)
F_BW_RANGE = (0.46e6, 13e6)   # Loke et al. JSSC 2006 (min) ... Chiang et al. JSSC 2005 (max)
UI_10G = 100e-12

# Prior-art PSR at the frequencies each paper reports (same values as the comparison slide / report Table VII).
# (name, {freq: PSR dB}, dropout mV, external uF cap?)
PRIOR = [
    ("El-Nozahi '10", {1e6: -67, 1e7: -56}, 150, True),
    ("Park '14",      {1e6: -70, 1e7: -37}, 200, False),
    ("Iriarte '15",   {1e6: -66, 1e7: -47, 1e8: -35, 1e9: -21}, 300, False),
    ("Lim '18",       {1e6: -52, 1e7: -37, 1e8: -37, 1e9: -36}, 200, False),
    ("Choe '20",      {1e6: -76.8, 1e7: -58.3, 1e8: -39, 1e9: -36}, 220, True),
    ("Lee & Kim '24", {1e6: -36, 1e7: -28, 1e8: -39, 1e9: -59}, 200, False),
]
# Worst broadband PSR and the upper frequency it is reported to (comparison table, "Worst Broadband PSR" row).
PRIOR_WORST = {"El-Nozahi '10": (-56, 10e6), "Park '14": (-37, 10e6), "Iriarte '15": (-21, 1e9),
               "Lim '18": (-36, 1e9), "Choe '20": (-35, 1e9), "Lee & Kim '24": (-28, 1e9)}


def literature_kn():
    """Median and IQR of normalized LC-VCO pushing (1/V), one value (the worst) per paper."""
    per_paper = {}
    with open(LIT, newline='') as fh:
        for r in csv.DictReader(l for l in fh if not l.startswith('#')):
            if r['kind'] != 'pushing' or r['use'] != '1' or not r['kn_pct_per_V']:
                continue
            key = 'ADI ADF4350' if 'ADF4350' in r['source'] else r['source']
            per_paper[key] = max(per_paper.get(key, 0.0), float(r['kn_pct_per_V']) / 100)
    v = sorted(per_paper.values())
    q1, med, q3 = st.quantiles(v, n=4)[0], st.median(v), st.quantiles(v, n=4)[2]
    return med, q1, q3, len(v)


def dj(f, psrr_db, kn, f_bw=F_BW):
    return kn * A_RIPPLE * 10**(np.asarray(psrr_db)/20) / (np.pi * np.sqrt(np.asarray(f)**2 + f_bw**2))


def simulate():
    """Conventional LDO at 1.8 V/10 mA, and the proposed LDO's worst-of-12-conditions envelope."""
    fc, hc = conventional.psrr(1.8, 10e-3)
    curves = []
    for vin in (1.71, 1.8, 1.89):
        for ld in (8e-3, 10e-3, 'R175', 'R140'):
            f, h = ncm.psrr(vin, ld, fmin=10, fmax=10e9, ppd=50)
            curves.append(np.interp(np.log10(fc), np.log10(f), db(h)))
    return fc, db(hc), np.max(curves, axis=0)


def fig_jitter(f, conv_db, ours_db, kn):
    med, q1, q3, n = kn
    band = (f >= 1e4) & (f <= 1e10)
    f, conv_db, ours_db = f[band], conv_db[band], ours_db[band]
    fig, (ax, axb) = plt.subplots(1, 2, figsize=(12.4, 4.85), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.26))

    # (a) jitter vs ripple frequency
    for y, col, ls, lab in [(conv_db, RED, '--', 'Conventional 5T-OTA LDO (1 nF)'),
                            (ours_db, INK, '-', 'This work, worst of 12 conditions')]:
        ax.fill_between(f, dj(f, y, q1)*1e12, dj(f, y, q3)*1e12, color=col, alpha=0.13, lw=0)
        ax.loglog(f, dj(f, y, med)*1e12, color=col, ls=ls, lw=2.0, label=lab)
    marks = ['o', 's', '^', 'D', 'v', 'P']
    for (name, pts, _, ext), m in zip(PRIOR, marks):
        ff = np.array(sorted(pts)); yy = np.array([pts[k] for k in ff])
        ax.loglog(ff, dj(ff, yy, med)*1e12, m, ms=7, mec=GHOST, mfc='white' if ext else GHOST, mew=1.3,
                  ls='none', label=name + (' (µF ext.)' if ext else ''))
    ax.axhline(0.01*UI_10G*1e12, color=GHOST, ls='-.', lw=1.0)
    ax.text(1.3e4, 0.01*UI_10G*1e12*1.25, '1 % UI at 10 Gb/s', color=GHOST, fontsize=8.0*FS, va='bottom')
    ax.set_xlim(1e4, 1e10); ax.set_ylim(1e-6, 30)
    ax.set_xlabel('Supply Ripple Frequency (Hz)')
    ax.set_ylabel('VCO Jitter, pk-pk (ps)')
    ax.set_title('(a) Jitter per 10 mV Rail Ripple Tone', loc='left', fontsize=10.2*FS, fontweight='bold', color=INK)
    ax.grid(True, which='major', color=GRID, lw=0.55); style_axes(ax)
    ax.legend(loc='lower left', fontsize=6.6*FS_LEG, frameon=True, framealpha=0.95, ncol=2, handlelength=1.6)

    # (b) worst case per design
    names = ['Conv.\nLDO']; lower_bound = [False]
    w = lambda y, ff, k: np.max(dj(ff, y, k))*1e12
    vals = [(w(conv_db, f, med), w(conv_db, f, q1), w(conv_db, f, q3))]
    for name, pts, _, ext in PRIOR:
        ff = np.array(sorted(pts)); yy = np.array([pts[k] for k in ff])
        names.append(name.replace(' & Kim', '&K.').replace("El-Nozahi", "El-Noz.").replace(" '", "\n'"))
        vals.append((w(yy, ff, med), w(yy, ff, q1), w(yy, ff, q3))); lower_bound.append(True)
    names.append('This\nwork'); vals.append((w(ours_db, f, med), w(ours_db, f, q1), w(ours_db, f, q3))); lower_bound.append(False)
    x = np.arange(len(names))
    v = np.array(vals)
    cols = [RED] + ['#BBBBBB']*len(PRIOR) + [INK]
    bars = axb.bar(x, v[:, 0], color=cols, edgecolor=INK, lw=0.8, width=0.68)
    for b, lb in zip(bars, lower_bound):
        if lb:
            b.set_hatch('///')
    # IQR range bars: black with a white halo so they stay visible inside the black "This work" bar
    eb = axb.errorbar(x, v[:, 0], yerr=[v[:, 0]-v[:, 1], v[:, 2]-v[:, 0]], fmt='none', ecolor=INK, capsize=4, lw=1.3, zorder=5)
    from matplotlib import patheffects as pe
    halo = [pe.Stroke(linewidth=3.4, foreground='white'), pe.Normal()]
    for art in list(eb[1]) + list(eb[2]):
        art.set_path_effects(halo)
    axb.set_yscale('log'); axb.set_ylim(1e-3, 60)
    axb.set_xticks(x); axb.set_xticklabels(names, fontsize=6.6*FS)
    axb.set_ylabel('Worst-Case Jitter, pk-pk (ps)')
    axb.set_title('(b) Worst Case over Frequency', loc='left', fontsize=10.2*FS, fontweight='bold', color=INK)
    axb.grid(True, axis='y', which='major', color=GRID, lw=0.55); axb.set_axisbelow(True); style_axes(axb)
    ratio = v[0, 0] / v[-1, 0]
    axb.annotate('', xy=(x[-1], v[-1, 0]*1.6), xytext=(x[-1], v[0, 0]),
                 arrowprops=dict(arrowstyle='->', color=INK, lw=1.3))
    axb.text(x[-1]-0.15, np.sqrt(v[0, 0]*v[-1, 0]), f'{ratio:.0f}×\nless', ha='right', va='center',
             fontsize=8.6*FS, fontweight='bold', color=INK)
    axb.text(0.98, 0.97, 'Hatched: only at reported\nfrequencies (lower bound)', transform=axb.transAxes,
             ha='right', va='top', fontsize=6.6*FS, color=GHOST)
    fig.savefig(JOUT / 'jitter_vs_ldo.png', dpi=300, bbox_inches='tight', pad_inches=0.05)
    plt.close(fig)
    return v, ratio


def fig_positioning():
    fig, ax = plt.subplots(figsize=(10.4, 4.7))
    ax.axhspan(-40, -60, xmin=0, xmax=1, color='#F3F3F3', zorder=0)
    offs = {"El-Nozahi '10": (12, 0), "Park '14": (12, 0), "Iriarte '15": (12, 0), "Lim '18": (-12, -6),
            "Choe '20": (12, 10), "Lee & Kim '24": (12, 0)}
    for name, pts, do, ext in PRIOR:
        y, fx = PRIOR_WORST[name]
        ax.semilogx(fx, y, 'o', ms=11, mec=GHOST, mfc='white' if ext else '#BBBBBB', mew=1.6, zorder=3)
        dx, dy = offs[name]
        ax.annotate(f'{name}\n{do} mV' + (', µF ext.' if ext else ''), (fx, y), xytext=(dx, dy),
                    textcoords='offset points', fontsize=7.4*FS, color='#555555', va='center',
                    ha='right' if dx < 0 else 'left')
    ax.semilogx(10e9, -40.01, '*', ms=22, color=RED, mec=INK, mew=0.8, zorder=4)
    ax.annotate('This work\n51 mV, 1 nF on chip', (10e9, -40.01), xytext=(-16, 26), textcoords='offset points',
                ha='right', va='center', fontsize=8.4*FS, fontweight='bold', color=RED)
    ax.axhline(-40, color=GHOST, ls='-.', lw=1.0)
    ax.text(2.3e6, -40.6, '−40 dB target', color=GHOST, fontsize=7.6*FS, va='bottom')
    ax.set_xlim(2e6, 3e10); ax.set_ylim(-18, -60)   # better PSRR plotted upward
    ax.set_xlabel('Highest Frequency of Reported Worst-Case PSRR (Hz)')
    ax.set_ylabel('Worst-Case PSRR (dB)')
    ax.grid(True, which='major', color=GRID, lw=0.55); style_axes(ax)
    ax.text(0.99, 0.97, 'Filled: on-chip capacitance only\nHollow: external µF capacitor\nLabels: dropout voltage',
            transform=ax.transAxes, fontsize=7.0*FS, color=GHOST, ha='right', va='top')
    fig.savefig(JOUT / 'positioning.png', dpi=300, bbox_inches='tight', pad_inches=0.05)
    plt.close(fig)


def main():
    kn = literature_kn()
    print(f'LC-VCO pushing: median {kn[0]*100:.2f} %/V, IQR {kn[1]*100:.2f}-{kn[2]*100:.2f} %/V over {kn[3]} papers')
    f, conv_db, ours_db = simulate()
    v, ratio = fig_jitter(f, conv_db, ours_db, kn)
    for bw in F_BW_RANGE:
        b = (f >= 1e4) & (f <= 1e10)
        r = np.max(dj(f[b], conv_db[b], kn[0], bw)) / np.max(dj(f[b], ours_db[b], kn[0], bw))
        print(f'  ratio at f_bw = {bw/1e6:.2f} MHz: {r:.0f}x')
    print(f'Worst-case jitter (median kn, 2 MHz BW): conventional {v[0,0]:.2f} ps, this work {v[-1,0]*1e3:.1f} fs, ratio {ratio:.0f}x')
    fig_positioning()
    print('Saved jitter_vs_ldo.png, positioning.png')


if __name__ == '__main__':
    main()
