"""Generate a sleek, ultra-clean Cover Hero figure (ablation/journey/01_cover_hero.png)
for Slide 1 in the Deep Forest Pine + Muted Terracotta + Warm Charcoal palette.
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, MultipleLocator

from spice import ROOT, db
import conventional, ncm

JOUT = ROOT / 'ablation' / 'journey'
JOUT.mkdir(parents=True, exist_ok=True)

INK = '#111111'
SUB = '#444444'
GRID = '#E5E5E5'
PINE = '#111111'
RUST = '#A62626'
TINT = '#F3F3F3'

# Shown at ~45 % of drawn size on a 16:9 slide: scale every font so labels stay legible.
FS = 1.6
FS_LEG = 1.3

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 9.4*FS,
    'axes.edgecolor': INK,
    'axes.linewidth': 0.8,
    'axes.labelcolor': INK,
    'xtick.color': INK,
    'ytick.color': INK,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.top': True,
    'ytick.right': True,
    'legend.frameon': True,
    'legend.facecolor': 'white',
    'legend.edgecolor': '#CCCCCC',
})

fc, hc = conventional.psrr(1.8, 10e-3)
fn, hn = ncm.psrr(1.8, 10e-3)

fig, ax = plt.subplots(figsize=(5.7, 4.35), facecolor='white')
ax.axvspan(1e6, 5e8, color=TINT, alpha=0.9, zorder=0)
ax.axvline(1e6, color='#D4D4D8', ls=':', lw=0.9)
ax.axvline(5e8, color='#D4D4D8', ls=':', lw=0.9)

ax.semilogx(fc, db(hc), color=RUST, ls='--', lw=1.9, label='Conventional 5T-OTA (1.0 nF)')
ax.semilogx(fn, db(hn), color=PINE, lw=2.4, label='Proposed LDO (1.0 nF, 297 µA)')
ax.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')

pk = int(np.argmax(db(hc)))
y_p = float(np.interp(fc[pk], fn, db(hn)))
ax.annotate('', xy=(fc[pk], y_p + 1.5), xytext=(fc[pk], db(hc)[pk] - 1.5),
            arrowprops=dict(arrowstyle='<->', color=PINE, lw=1.35))
ax.text(2.0e1, -12, f'−{db(hc)[pk] - y_p:.0f} dB at 2.8 MHz',
        color=PINE, fontsize=8.8*FS, fontweight='bold', ha='left', va='center')

ax.text(5.5e7, 4, 'VCO jitter band', color=RUST, fontsize=8.2*FS, fontweight='bold', ha='center', va='center')

for s in ('top', 'right', 'left', 'bottom'):
    ax.spines[s].set_visible(True)
    ax.spines[s].set_color(INK)
    ax.spines[s].set_linewidth(0.75)
ax.set_xlim(10, 1e10)
ax.set_ylim(-125, 10)
ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
ax.yaxis.set_major_locator(MultipleLocator(20))
ax.grid(True, which='major', color=GRID, lw=0.55)
ax.set_xlabel('Supply Ripple Frequency (Hz)', fontsize=9.5*FS)
ax.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)', fontsize=9.5*FS)
ax.legend(loc='lower left', fontsize=7.0*FS_LEG)

fig.tight_layout(pad=0.6)
out = JOUT / '01_cover_hero.png'
fig.savefig(out, dpi=300, facecolor='white')
plt.close(fig)
print('Saved', out)
