"""Generate 3 ISSCC / IEEE JSSC publication-grade Backup Deep-Dive figures for Q&A:
  - ablation/backup1_cn_sensitivity.png : Cn mismatch (+-15%) & Vsd balancing across 1.71 / 1.89 V
  - ablation/backup2_bias_trap.png      : Diagnosing the self-bias positive-feedback trap (T0: 44 dB/-180 deg -> 86.5 dB/0 deg)
  - ablation/backup3_bode_pm_line.png   : Open-loop Bode (0..10 mA), Phase Margin vs Load, and 10 ns Line Step
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, MultipleLocator

from spice import ROOT, run, db
from design import D
import ncm

OUT = ROOT / 'ablation'
OUT.mkdir(exist_ok=True)

INK = '#111111'
SUB = '#444444'
GRID = '#E5E5E5'
NAVY = '#111111'
RED = '#A62626'
GHOST = '#888888'

# Shown at ~45 % of drawn size on a 16:9 slide: scale every font so labels stay legible.
FS = 1.5
FS_LEG = 1.2

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 9.4*FS,
    'axes.edgecolor': INK,
    'axes.linewidth': 0.8,
    'axes.labelcolor': INK,
    'axes.labelsize': 9.8*FS,
    'axes.titlesize': 10.2*FS,
    'xtick.color': INK,
    'ytick.color': INK,
    'xtick.labelsize': 8.6*FS,
    'ytick.labelsize': 8.6*FS,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.top': True,
    'ytick.right': True,
    'legend.fontsize': 8.2*FS_LEG,
    'legend.frameon': True,
    'legend.facecolor': 'white',
    'legend.edgecolor': '#CCCCCC',
    'legend.framealpha': 0.95,
})


def style_axes(ax):
    for s in ('top', 'right', 'left', 'bottom'):
        ax.spines[s].set_visible(True)
        ax.spines[s].set_color(INK)
        ax.spines[s].set_linewidth(0.75)


def style_log(ax, xlim=(10, 1e10), ylim=(-100, 8), ystep=20):
    ax.set_xscale('log')
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    ax.yaxis.set_major_locator(MultipleLocator(ystep))
    ax.grid(True, which='major', color=GRID, lw=0.55)
    style_axes(ax)


# ---------------------------------------------------------------------------
# BACKUP 1: Cn Sensitivity & Vsd Balancing (1.71 V vs 1.89 V)
# ---------------------------------------------------------------------------
def make_backup1():
    print('  [B1] Sweeping Cn sensitivity (-15% .. +15%)...')
    deltas = np.array([-15, -10, -5, 0, 5, 10, 15])
    cns = D['Cn'] * (1.0 + deltas / 100.0)
    w171, w189 = [], []
    curves = {}
    for dp, cn in zip(deltas, cns):
        d_mod = dict(D, Cn=float(cn), Cout=D['Cout'] + D['Cn'] - float(cn))
        f1, h1 = ncm.psrr(1.71, 10e-3, fmin=10, fmax=10e9, ppd=40, d=d_mod)
        f2, h2 = ncm.psrr(1.89, 10e-3, fmin=10, fmax=10e9, ppd=40, d=d_mod)
        w171.append(ncm.worst(f1, h1, 10, 10e9)[0])
        w189.append(ncm.worst(f2, h2, 10, 10e9)[0])
        if dp in (-10, 0, 10):
            curves[dp] = (f1, np.maximum(db(h1), db(h2)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.35), facecolor='white', gridspec_kw={'wspace': 0.26})

    ax1.plot(deltas, w171, 'o-', color=NAVY, lw=1.8, ms=4.5, label=r'$V_{\mathrm{in}} = 1.71\ \mathrm{V}$ (larger $C_{gd}$)')
    ax1.plot(deltas, w189, 's--', color=RED, lw=1.6, ms=4.5, label=r'$V_{\mathrm{in}} = 1.89\ \mathrm{V}$ (smaller $C_{gd}$)')
    ax1.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    ax1.axvline(0, color=GRID, ls=':', lw=1.0)
    ax1.axvspan(-10, 10, color='#F3F4F6', alpha=0.8, zorder=0)
    ax1.text(0, -33.2, r'Optimum $C_N = 0.62\ \mathrm{pF}$' + '\nbalances $C_{gd}(V_{SD})$',
             color=NAVY, fontsize=7.9*FS, fontweight='bold', ha='center', va='bottom')
    ax1.annotate(r'±10% mismatch: $\leq -36\ \mathrm{dB}$',
                 xy=(10, w189[5]), xytext=(1.5, -35.6),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.9, shrinkB=4),
                 fontsize=7.8*FS, color=RED)
    ax1.set_xlim(-16, 16)
    ax1.set_ylim(-43, -31)
    ax1.set_xticks(deltas)
    ax1.grid(True, color=GRID, lw=0.55)
    style_axes(ax1)
    ax1.set_xlabel(r'$C_N$ Deviation from Nominal 0.62 pF (%)')
    ax1.set_ylabel('Worst-Case PSRR, 10 Hz–10 GHz (dB)')
    ax1.set_title(r'(a) Saddle-Point Balancing of $C_{gd}(V_{SD})$ Across Line Voltage', loc='left',
                  fontsize=9.6*FS, fontweight='bold', color=INK)
    ax1.legend(loc='lower center')

    ax2.semilogx(curves[-10][0], curves[-10][1], color=RED, ls='--', lw=1.5, label=r'$C_N - 10\%$ (0.56 pF)')
    ax2.semilogx(curves[10][0], curves[10][1], color=GHOST, ls=':', lw=1.6, label=r'$C_N + 10\%$ (0.68 pF)')
    ax2.semilogx(curves[0][0], curves[0][1], color=NAVY, lw=2.0, label=r'Nominal $C_N = 0.62\ \mathrm{pF}$')
    ax2.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    style_log(ax2, xlim=(1e4, 1e10), ylim=(-82, -25), ystep=10)
    ax2.set_xlabel('Frequency (Hz)')
    ax2.set_ylabel('Worst-Line PSRR (dB)')
    ax2.set_title(r'(b) PSRR Under $\pm 10\%$ $C_N$ Mismatch', loc='left',
                  fontsize=9.6*FS, fontweight='bold', color=INK)
    ax2.legend(loc='lower center')

    fig.subplots_adjust(left=0.06, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'backup1_cn_sensitivity.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# BACKUP 2: Diagnosing the Self-Bias Positive-Feedback Trap
# ---------------------------------------------------------------------------
def old_bias_loopgain():
    """Exact prior Rb1/Rb2 + uncascoded Mtail broken-loop response (T0 = 43.7 dB, ph0 = -180 deg)."""
    nl = ncm.netlist(1.8, 10e-3, ac=False, loop=True)
    # Swap cascoded Vref bias back to naive Vout-powered Rb1/Rb2 + single Mtail
    drop_pfx = ('Mbp0 ', 'Mbn1c ', 'Mbn1 ', 'Mbpc ', 'Mbn2c ', 'Mbn2 ', 'Mbp2 ', 'Mbp2c ',
                'Rbcn ', 'Mbcn ', 'Ccn ', 'Mtail ', 'Mtailc ', 'Mbo ', 'Mbr ', 'Mbta ')
    lines = [l for l in nl.splitlines() if not any(l.startswith(p) for p in drop_pfx)]
    old_bias = [
        "Rb1 out vcn 133.3k", "Rb2 vcn vbn 144.0k", "Ccn vcn 0 2p",
        "Mbn0 vbn vbn 0 0 nmos292p W=0.9u L=540n",
        "Mbp0 vbp vbp out out pmos292p W=2.6u L=540n",
        "Mbn1 vbp vbn 0 0 nmos292p W=0.9u L=540n",
        "Mtail tp vbp out out pmos292p W=42u L=540n",
        "Mbo os vbn 0 0 nmos292p W=2.0u L=540n",
        "Mbr rsh vbn 0 0 nmos292p W=2.0u L=540n",
        "Mbta st vbn 0 0 nmos292p W=36u L=540n",
    ]
    nl_old = '\n'.join(lines[:1] + old_bias + lines[1:]) + '\n'
    s_old = (".nodeset V(out)=1.400 V(vcn)=1.00 V(vbn)=0.555 V(vbp)=0.835 V(g)=1.05 V(r)=1.396 V(gc)=0.84 "
             "V(od)=0.635 V(tp)=1.07 V(a2)=0.636 V(d1)=0.74 V(st)=0.22 V(dd)=0.31 V(os)=0.79 V(rsh)=0.79 V(k)=0.25")
    r = run('b2_old', nl_old + s_old + '\n.ac dec 60 10 1G\n')[0]
    f = r['frequency'].real
    T = -r['v(fbd)'] / r['v(fbg)']
    return f, T


def make_backup2():
    print('  [B2] Comparing naive Vout-divider bias vs cascoded Vref-referenced bias...')
    f_old, T_old = old_bias_loopgain()
    f_new, T_new, info_new = ncm.loopgain(1.8, 10e-3)

    ph_old = np.unwrap(np.angle(T_old)) * 180 / np.pi
    ph_new = np.unwrap(np.angle(T_new)) * 180 / np.pi
    # Normalize DC phase of old to -180 deg if wrapped to +180
    if ph_old[0] > 90:
        ph_old -= 360

    fig, (axM, axP) = plt.subplots(1, 2, figsize=(13.0, 4.35), facecolor='white', gridspec_kw={'wspace': 0.26})

    axM.semilogx(f_old, db(T_old), color=RED, ls='--', lw=1.7,
                 label=f'Naive $V_{{\\mathrm{{out}}}}$-divider bias ($T_0 = {db(T_old)[0]:.1f}$ dB, $T_{{\\mathrm{{pos}}}} \\approx 71$)')
    axM.semilogx(f_new, db(T_new), color=NAVY, lw=2.0,
                 label=f'Cascoded $V_{{\\mathrm{{ref}}}}$-ref. bias ($T_0 = {db(T_new)[0]:.1f}$ dB, $T_{{\\mathrm{{pos}}}} \\ll 1$)')
    axM.axhline(0, color=SUB, ls='-.', lw=0.9)
    axM.annotate('', xy=(1e2, db(T_new)[10]), xytext=(1e2, db(T_old)[10]),
                 arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.2))
    axM.text(1.5e2, 0.5 * (db(T_new)[10] + db(T_old)[10]),
             f'+{db(T_new)[0] - db(T_old)[0]:.1f} dB\n(minor loop\nbroken)',
             color=NAVY, fontsize=7.4*FS, fontweight='bold', ha='left', va='center')
    style_log(axM, xlim=(10, 1e9), ylim=(-35, 100), ystep=20)
    axM.set_xlabel('Frequency (Hz)')
    axM.set_ylabel(r'Loop Gain Magnitude $|T(j\omega)|$ (dB)')
    axM.set_title('(a) Broken-Loop Magnitude: Minor Positive Loop Eliminated', loc='left',
                  fontsize=9.6*FS, fontweight='bold', color=INK)
    axM.legend(loc='lower left')

    axP.semilogx(f_old, ph_old, color=RED, ls='--', lw=1.7, label=r'Naive bias ($\phi_0 = -180^\circ$: unbroken $T_{\mathrm{pos}} > 1$)')
    axP.semilogx(f_new, ph_new, color=NAVY, lw=2.0, label=rf'Cascoded bias ($\phi_0 = 0^\circ$, PM = ${info_new["pm_deg"]:.1f}^\circ$)')
    axP.axhline(-180, color=SUB, ls='-.', lw=0.9)
    axP.axhline(0, color=GRID, lw=0.7, zorder=0)
    axP.text(1.5e1, -125,
             r'$v_{bpc}$ tracks $V_{\mathrm{out}}$ 1:1:' + '\n' + r'$v_{tp}/v_{\mathrm{out}}$: $+0.038 \rightarrow +0.0004$' + '\n'
             + r'$v_{cn}/v_{\mathrm{out}}$: $+0.52 \rightarrow +0.002$',
             color=NAVY, fontsize=7.4*FS, ha='left', va='center')
    style_log(axP, xlim=(10, 1e9), ylim=(-220, 20), ystep=45)
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'Loop Phase $\angle T(j\omega)$ (deg)')
    axP.set_title('(b) Broken-Loop Phase: Textbook 0° DC Phase Restored', loc='left',
                  fontsize=9.6*FS, fontweight='bold', color=INK)
    axP.legend(loc='lower left')

    fig.subplots_adjust(left=0.06, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'backup2_bias_trap.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# BACKUP 3: Full Bode (0..10 mA), Phase Margin vs Load, & 10 ns Line Step
# ---------------------------------------------------------------------------
def make_backup3():
    print('  [B3] Running Bode (0/1/10 mA), PM vs load (1.71 & 1.89 V), and 10 ns line step...')
    fig, (axB, axPM, axLS) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white', gridspec_kw={'wspace': 0.28})

    # (a) Open-loop Bode magnitude at 1.89 V (0, 1, 10 mA)
    for il, col, ls, lab in [
        (0, GHOST, ':', '0 mA'),
        (1e-3, SUB, '--', '1 mA'),
        (10e-3, NAVY, '-', '10 mA'),
    ]:
        f, T, info = ncm.loopgain(1.89, il)
        axB.semilogx(f, db(T), color=col, ls=ls, lw=1.8 if il == 10e-3 else 1.5,
                     label=f"{lab}: $T_0={info['T0_dB']:.0f}$ dB, $f_u={info['fu_Hz']/1e6:.1f}$ MHz")
    axB.axhline(0, color=SUB, ls='-.', lw=0.9)
    style_log(axB, xlim=(10, 1e9), ylim=(-35, 115), ystep=25)
    axB.set_xlabel('Frequency (Hz)')
    axB.set_ylabel(r'$|T(j\omega)|$ (dB)')
    axB.set_title('(a) Open-Loop Gain Across Load (1.89 V)', loc='left', fontsize=9.4*FS, fontweight='bold', color=INK)
    axB.legend(loc='lower left', fontsize=7.3*FS_LEG)

    # (b) Phase Margin vs Load at 1.71 V & 1.89 V
    loads = np.array([1e-5, 1e-4, 1e-3, 8e-3, 10e-3])
    pm17 = [ncm.loopgain(1.71, il)[2]['pm_deg'] for il in loads]
    pm19 = [ncm.loopgain(1.89, il)[2]['pm_deg'] for il in loads]
    axPM.semilogx(loads * 1e3, pm17, 'o-', color=NAVY, lw=1.8, ms=4.5, label=r'$V_{\mathrm{in}} = 1.71\ \mathrm{V}$')
    axPM.semilogx(loads * 1e3, pm19, 's--', color=RED, lw=1.6, ms=4.5, label=r'$V_{\mathrm{in}} = 1.89\ \mathrm{V}$')
    axPM.axhline(45, color=SUB, ls='-.', lw=0.95, label=r'Spec ($\geq 45^\circ$)')
    axPM.set_ylim(30, 80)
    axPM.grid(True, which='major', color=GRID, lw=0.55)
    style_axes(axPM)
    axPM.set_xlabel('Load Current (mA)')
    axPM.set_ylabel('Phase Margin (deg)')
    axPM.set_title(r'(b) Unconditional Stability (Min PM = 48.9°)', loc='left', fontsize=9.4*FS, fontweight='bold', color=INK)
    axPM.legend(loc='lower right')

    # (c) 10 ns Line Step (1.71 <-> 1.89 V, 10 mA)
    t, y, _ = ncm.line_step(10e-3, 1.71, 1.89)
    b = np.interp(19e-6, t, y)
    k = (t >= 18e-6) & (t <= 66e-6)
    axLS.plot((t[k] - 20e-6) * 1e6, (y[k] - b) * 1e3, color=NAVY, lw=1.6)
    axLS.axhline(0, color=GRID, lw=0.7, zorder=0)
    axLS.text(2.5, 0.65, r'$1.71 \rightarrow 1.89\ \mathrm{V}$ (10 ns)', color=SUB, fontsize=7.6*FS)
    lo, hi = (y[t > 20e-6].min() - b) * 1e3, (y[t > 20e-6].max() - b) * 1e3   # same as spec_check.py
    axLS.text(9, -0.6, f'Peak error: ${lo:+.2f} / {hi:+.2f}$ mV' + '\n(4× lower than Stage 3a)',
              color=NAVY, fontsize=7.7*FS, fontweight='bold')
    axLS.set_xlim(-2, 46)
    axLS.set_ylim(-0.85, 0.85)
    axLS.grid(True, color=GRID, lw=0.55)
    style_axes(axLS)
    axLS.set_xlabel(r'Time from $1.71 \rightarrow 1.89\ \mathrm{V}$ Edge ($\mu$s)')
    axLS.set_ylabel(r'$\Delta V_{\mathrm{out}}$ (mV)')
    axLS.set_title('(c) 10-ns Line-Step Transient (10 mA)', loc='left', fontsize=9.4*FS, fontweight='bold', color=INK)

    fig.subplots_adjust(left=0.055, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'backup3_bode_pm_line.png', dpi=300, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    print('Generating IEEE Backup Deep-Dive figures...')
    make_backup1()
    make_backup2()
    make_backup3()
    print('Saved backup1..3 to', OUT)
