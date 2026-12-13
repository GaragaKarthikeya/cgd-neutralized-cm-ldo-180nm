"""Analog design octagon (Razavi, Design of Analog CMOS Integrated Circuits) mapped onto this LDO's trade-offs.

Writes to ablation/journey/:
  oct_overview.png    : full octagon, numbered chords for every trade made in the design, unused vertex greyed
  oct_<name>.png      : small per-slide badges that highlight only the vertices one design step traded
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

from spice import ROOT

JOUT = ROOT / 'ablation' / 'journey'
JOUT.mkdir(parents=True, exist_ok=True)

INK, SUB, GHOST, RED = '#111111', '#444444', '#BDBDBD', '#A62626'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
                     'mathtext.fontset': 'stix'})

# Vertex order chosen so the traded pairs spread across the octagon (Razavi's figure uses its own order).
VERTS = ['Speed', 'Noise', 'Linearity', 'Supply\nVoltage', 'Power\nDissipation', 'Gain', 'I/O\nImpedance', 'Voltage\nSwings']
KEY = {'SP': 0, 'N': 1, 'L': 2, 'SV': 3, 'P': 4, 'G': 5, 'IO': 6, 'VS': 7}
ANG = np.deg2rad(90 - 45 * np.arange(8) + 22.5)          # flat top, vertices clockwise
XY = np.c_[np.cos(ANG), np.sin(ANG)]

# Trade-offs in talk order: (number, vertex a, vertex b); b=None marks a single vertex that was managed.
TRADES = [(1, 'P', 'SP'), (2, 'VS', 'G'), (3, 'SP', 'P'), (4, 'SV', 'SP'), (5, 'P', 'SP'),
          (6, 'L', 'G'), (7, 'P', 'SP'), (7, 'N', None), (8, 'G', 'VS')]
UNUSED = {'IO'}
SHORT = ['Speed', 'Noise', 'Linearity', 'Supply', 'Power', 'Gain', 'I/O', 'Swing']   # badge labels


def _base(ax, lim):
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect('equal'); ax.axis('off')
    ax.add_patch(Polygon(XY, closed=True, fill=False, edgecolor=GHOST, lw=1.4, zorder=1))


def _label(ax, i, color, fs, weight='normal', r=1.30, names=VERTS):
    x, y = r * XY[i]
    ha = 'center' if abs(x) < 0.3 else ('left' if x > 0 else 'right')
    ax.text(x, y, names[i], color=color, fontsize=fs, fontweight=weight, ha=ha, va='center', linespacing=0.95)


def overview():
    fig, ax = plt.subplots(figsize=(5.4, 5.0), facecolor='white')
    _base(ax, 1.15)
    used = {KEY[a] for _, a, b in TRADES} | {KEY[b] for _, a, b in TRADES if b}
    pairs = {}
    for n, a, b in TRADES:
        if b:
            pairs.setdefault(tuple(sorted((KEY[a], KEY[b]))), []).append(n)
    for (i, j), ns in pairs.items():
        ax.plot(*zip(XY[i], XY[j]), color=RED, lw=1.2 + 0.9 * len(ns), alpha=0.85, zorder=2, solid_capstyle='round')
        mx, my = 0.5 * (XY[i] + XY[j])
        ax.text(mx, my, '·'.join(str(n) for n in sorted(set(ns))), fontsize=19, fontweight='bold', color=RED,
                ha='center', va='center', zorder=4,
                bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=RED, lw=1.0))
    for k, i in KEY.items():
        on = i in used
        ax.scatter(*XY[i], s=110 if on else 55, color=INK if on else GHOST, zorder=3)
        _label(ax, i, INK if on else GHOST, 22, 'bold' if on else 'normal', r=1.16)
    n_single = [n for n, a, b in TRADES if b is None]
    x, y = XY[KEY['N']] * 0.80
    ax.text(x, y, str(n_single[0]), fontsize=19, fontweight='bold', color=RED, ha='center', va='center', zorder=4,
            bbox=dict(boxstyle='circle,pad=0.2', fc='white', ec=RED, lw=1.0))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(JOUT / 'oct_overview.png', dpi=300, facecolor='white', bbox_inches='tight', pad_inches=0.04)
    plt.close(fig)


def badge(name, chords, singles=()):
    """Small octagon: only the traded vertices are labelled; each traded pair is a red chord."""
    fig, ax = plt.subplots(figsize=(2.9, 2.7), facecolor='white')
    _base(ax, 1.15)
    hot = {KEY[v] for c in chords for v in c} | {KEY[v] for v in singles}
    for a, b in chords:
        ax.plot(*zip(XY[KEY[a]], XY[KEY[b]]), color=RED, lw=3.2, zorder=2, solid_capstyle='round')
    for i in range(8):
        on = i in hot
        ax.scatter(*XY[i], s=95 if on else 30, color=RED if on else GHOST, zorder=3)
        if on:
            _label(ax, i, INK, 18, 'bold', r=1.22, names=SHORT)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(JOUT / f'oct_{name}.png', dpi=300, facecolor='white', bbox_inches='tight', pad_inches=0.04)
    plt.close(fig)


if __name__ == '__main__':
    overview()
    badge('power_speed', [('P', 'SP')])
    badge('swing_gain', [('VS', 'G')])
    badge('levers', [('SV', 'SP'), ('P', 'SP'), ('L', 'G')])
    badge('comp', [('P', 'SP')], singles=('N',))
    print('Saved octagon figures to', JOUT)
