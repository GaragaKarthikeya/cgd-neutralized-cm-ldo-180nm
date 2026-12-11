"""Forward-ablation study from baseline 5T-OTA LDO -> NCM-LDO.

Runs LTspice for Stages 0..4 and generates paired (schematic + key plots) figures
in ablation/ for presentation and deep understanding.
"""
import pathlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, FancyBboxPatch, Circle
from matplotlib.ticker import LogLocator

from spice import ROOT, run, db
from design import D
import conventional, ncm

OUT = ROOT / 'ablation'
OUT.mkdir(exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['DejaVu Sans', 'Arial'],
    'font.size': 9,
    'axes.labelsize': 9.5,
    'axes.labelweight': 'bold',
    'axes.titlesize': 10.5,
    'axes.titleweight': 'bold',
    'axes.linewidth': 0.9,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'legend.fontsize': 8,
    'legend.framealpha': 0.95,
})


# ---------------------------------------------------------------------------
# Stage 1 netlist: Plain 100x diode-connected mirror (no Mc, no tracking, no Cn)
# ---------------------------------------------------------------------------
def stage1_netlist(vin=1.8, load=10e-3, d=D):
    ld = f"Iload out 0 {load}"
    s = [
        f"Vin vin 0 {vin} AC 1",
        f"Rtop out fbd {d['Rtop']}", f"Rbot fbd 0 {d['Rbot']}",
        f"Cff out fbd {d['Cff']}", f"Vref refd 0 {d['Vref']}",
        f"Itail out tp {d['Itail']}",
        f"Mpi1 a2 refd tp tp pmos292p W={d['Wpi']*1e6:g}u L={d['Lea']*1e9:g}n",
        f"Mpi2 od fbd tp tp pmos292p W={d['Wpi']*1e6:g}u L={d['Lea']*1e9:g}n",
        f"Mnl1 a2 a2 0 0 nmos292p W={d['Wnl']*1e6:g}u L={d['Lea']*1e9:g}n",
        f"Mnl2 od a2 0 0 nmos292p W={d['Wnl']*1e6:g}u L={d['Lea']*1e9:g}n",
        f"Rz od z {d['Rz']}", f"Cz z 0 {d['Cz']}",
        f"Mdrv dd od 0 0 nmos292p W={d['Wdrv']*1e6:g}u L={d['Ldrv']*1e6:g}u",
        f"Mcn g vcn dd 0 nmos292p W={d['Wcn']*1e6:g}u L=540n", f"Vcn vcn 0 {d['Vcn']}",
        # Plain diode-connected mirror: Mref drain tied directly to gate g
        f"Mref g g vin vin pmos292p W={d['Wpass']*1e6/d['N']:.3f}u L=180n",
        f"Mpass out g vin vin pmos292p W={d['Wpass']*1e6:.0f}u L=180n",
        f"Rg vin g {d['Rg']}",
        ld, f"Co out 0 {d['Cout']}",
        ".nodeset V(out)=1.401 V(g)=1.14 V(od)=0.64 V(tp)=1.07 V(a2)=0.64",
        ".options numdgt=12",
    ]
    return '\n'.join(s) + '\n'


def sim_stage0():
    r = run('abl_s0', conventional.netlist(1.8, 10e-3) + '.ac dec 50 10 10G\n')[0]
    f = r['frequency'].real
    return f, r['v(out)'], r['v(g)']


def sim_stage1():
    r = run('abl_s1', stage1_netlist(1.8, 10e-3) + '.ac dec 50 10 10G\n')[0]
    f = r['frequency'].real
    return f, r['v(out)'], r['v(g)']


def sim_stage2():
    d2 = {**D, 'Cn': 1e-18}
    r = run('abl_s2', ncm.netlist(1.8, 10e-3, d=d2) + ncm.NODESET + '\n.ac dec 50 10 10G\n')[0]
    f = r['frequency'].real
    return f, r['v(out)'], r['v(g)'], r['v(r)']


def sim_stage3():
    r = run('abl_s3', ncm.netlist(1.8, 10e-3, d=D) + ncm.NODESET + '\n.ac dec 50 10 10G\n')[0]
    f = r['frequency'].real
    return f, r['v(out)'], r['v(g)'], r['v(r)']


def sim_stage4():
    # (a) Cff ablation: load step & noise
    d_nocff = {**D, 'Cff': 1e-18}
    t_with, y_with = ncm.load_step(1.8, d=D)
    t_no, y_no = ncm.load_step(1.8, d=d_nocff)
    fn_with, n_with = ncm.noise(1.8, 10e-3, d=D)
    fn_no, n_no = ncm.noise(1.8, 10e-3, d=d_nocff)

    # (b) Rg ablation: crossover frequency & phase margin vs load at 1.71 V (clean convergence down to 10 uA)
    d_norg = {**D, 'Rg': 1e9}
    loads = [10e-6, 30e-6, 0.1e-3, 0.3e-3, 1e-3, 3e-3, 8e-3, 10e-3]
    res_with = [ncm.loopgain(1.71, il, d=D)[2] for il in loads]
    pm_with = [x['pm_deg'] for x in res_with]
    fu_with = [x['fu_Hz'] / 1e6 for x in res_with]
    pm_no_rev, fu_no_rev = [], []
    seed = ncm.NODESET
    for il in reversed(loads):
        o = ncm.op(1.71, il, seed=seed, d=d_norg)
        seed = '.nodeset ' + ' '.join(
            f"V({k})={o[f'v({k})']:.4f}"
            for k in ('out', 'g', 'r', 'gc', 'od', 'tp', 'a2', 'd1', 'dd', 'fbd')
        )
        r = run('loop_norg', ncm.netlist(1.71, il, ac=False, loop=True, d=d_norg) + seed + '\n.ac dec 100 10 10G\n')[0]
        f = r['frequency'].real
        T = -r['v(fbd)'] / r['v(fbg)']
        m = db(T)
        ph = np.unwrap(np.angle(T)) * 180 / np.pi
        c = np.where((m[:-1] >= 0) & (m[1:] < 0))[0]
        fu = float(f[c[-1]] / 1e6) if len(c) else np.nan
        pm = float(min((180 + ph[k]) % 360 for k in c)) if len(c) else np.nan
        pm_no_rev.append(pm)
        fu_no_rev.append(fu)
    pm_no = list(reversed(pm_no_rev))
    fu_no = list(reversed(fu_no_rev))
    return dict(
        t_with=t_with, y_with=y_with, t_no=t_no, y_no=y_no,
        fn_with=fn_with, n_with=n_with, fn_no=fn_no, n_no=n_no,
        loads=np.array(loads), pm_with=np.array(pm_with), pm_no=np.array(pm_no),
        fu_with=np.array(fu_with), fu_no=np.array(fu_no),
    )


# ---------------------------------------------------------------------------
# Clean vector schematic primitives (matplotlib)
# ---------------------------------------------------------------------------
def setup_schem(ax, title):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.6)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, pad=6, loc='left', fontsize=10.5)


def wire(ax, pts, color='#1a1a1a', lw=1.4, ls='-'):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle='round', zorder=2)


def dot(ax, x, y, color='#1a1a1a', r=0.075):
    ax.add_patch(Circle((x, y), r, color=color, zorder=5))


def gnd(ax, x, y, color='#1a1a1a'):
    wire(ax, [(x, y), (x, y - 0.25)], color)
    for dy, w in [(0.25, 0.26), (0.35, 0.17), (0.45, 0.08)]:
        wire(ax, [(x - w, y - dy), (x + w, y - dy)], color, lw=1.3)


def draw_mos(ax, x, y, kind='pmos', flip=False, color='#1a1a1a', label='', sub='', lx=None, ly=None):
    """Draw a clean MOSFET centered at (x, y).
    Returns dict of pin coords: G, D, S.
    PMOS: S at top (y+0.55), D at bottom (y-0.55).
    NMOS: D at top (y+0.55), S at bottom (y-0.55).
    flip=False: gate on left (x-0.55); flip=True: gate on right (x+0.55).
    """
    s = -1 if flip else 1
    # Gate vertical bar & channel vertical bar
    gx = x - s * 0.22
    cx = x - s * 0.08
    wire(ax, [(gx, y - 0.30), (gx, y + 0.30)], color, lw=1.6)
    wire(ax, [(cx, y - 0.34), (cx, y + 0.34)], color, lw=1.6)
    # Gate lead
    g_pin = (x - s * 0.55, y)
    wire(ax, [g_pin, (gx, y)], color, lw=1.4)
    # Top and bottom leads
    top_pin = (x + s * 0.22, y + 0.55)
    bot_pin = (x + s * 0.22, y - 0.55)
    wire(ax, [(cx, y + 0.24), (x + s * 0.22, y + 0.24), top_pin], color, lw=1.4)
    wire(ax, [(cx, y - 0.24), (x + s * 0.22, y - 0.24), bot_pin], color, lw=1.4)
    # Arrow on source
    if kind == 'pmos':
        # Arrow on top lead pointing into channel (from source)
        ax.annotate('', xy=(cx, y + 0.24), xytext=(x + s * 0.20, y + 0.24),
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=1.1, mutation_scale=8), zorder=4)
        S, D_pin = top_pin, bot_pin
    else:
        # Arrow on bottom lead pointing out of channel (to source)
        ax.annotate('', xy=(x + s * 0.22, y - 0.24), xytext=(cx, y - 0.24),
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=1.1, mutation_scale=8), zorder=4)
        D_pin, S = top_pin, bot_pin
    if label:
        tx = lx if lx is not None else (x + s * 0.55)
        ty = ly if ly is not None else (y + 0.08)
        ha = 'left' if (lx is None and not flip) else ('right' if (lx is None and flip) else 'center')
        ax.text(tx, ty, label, color=color, fontsize=8.5, fontweight='bold', ha=ha, va='center')
        if sub:
            ax.text(tx, ty - 0.30, sub, color=color, fontsize=7.2, ha=ha, va='center')
    return {'G': g_pin, 'D': D_pin, 'S': S}


def draw_cap(ax, x, y, horiz=False, color='#1a1a1a', label='', side='right'):
    if horiz:
        wire(ax, [(x - 0.45, y), (x - 0.08, y)], color)
        wire(ax, [(x + 0.08, y), (x + 0.45, y)], color)
        wire(ax, [(x - 0.08, y - 0.24), (x - 0.08, y + 0.24)], color, lw=1.8)
        wire(ax, [(x + 0.08, y - 0.24), (x + 0.08, y + 0.24)], color, lw=1.8)
        if label:
            ax.text(x, y + (0.38 if side == 'top' else -0.40), label, color=color,
                    fontsize=8, fontweight='bold', ha='center', va='center')
        return (x - 0.45, y), (x + 0.45, y)
    else:
        wire(ax, [(x, y + 0.45), (x, y + 0.08)], color)
        wire(ax, [(x, y - 0.08), (x, y - 0.45)], color)
        wire(ax, [(x - 0.24, y + 0.08), (x + 0.24, y + 0.08)], color, lw=1.8)
        wire(ax, [(x - 0.24, y - 0.08), (x + 0.24, y - 0.08)], color, lw=1.8)
        if label:
            dx = 0.34 if side == 'right' else -0.34
            ax.text(x + dx, y, label, color=color, fontsize=8, fontweight='bold',
                    ha='left' if side == 'right' else 'right', va='center')
        return (x, y + 0.45), (x, y - 0.45)


def draw_res(ax, x, y, horiz=False, color='#1a1a1a', label='', side='right'):
    if horiz:
        xs = np.linspace(x - 0.30, x + 0.30, 7)
        ys = [y, y + 0.13, y - 0.13, y + 0.13, y - 0.13, y + 0.13, y]
        wire(ax, [(x - 0.45, y), (x - 0.30, y)], color)
        ax.plot(xs, ys, color=color, lw=1.4)
        wire(ax, [(x + 0.30, y), (x + 0.45, y)], color)
        if label:
            ax.text(x, y + (0.30 if side == 'top' else -0.32), label, color=color,
                    fontsize=8, fontweight='bold', ha='center', va='center')
        return (x - 0.45, y), (x + 0.45, y)
    else:
        ys = np.linspace(y - 0.30, y + 0.30, 7)
        xs = [x, x + 0.12, x - 0.12, x + 0.12, x - 0.12, x + 0.12, x]
        wire(ax, [(x, y + 0.45), (x, y + 0.30)], color)
        ax.plot(xs, ys, color=color, lw=1.4)
        wire(ax, [(x, y - 0.30), (x, y - 0.45)], color)
        if label:
            dx = 0.22 if side == 'right' else -0.22
            ax.text(x + dx, y, label, color=color, fontsize=8, fontweight='bold',
                    ha='left' if side == 'right' else 'right', va='center')
        return (x, y + 0.45), (x, y - 0.45)


def draw_isrc(ax, x, y, color='#1a1a1a', label='', side='right'):
    ax.add_patch(Circle((x, y), 0.28, fill=False, edgecolor=color, lw=1.4, zorder=3))
    wire(ax, [(x, y + 0.45), (x, y + 0.28)], color)
    wire(ax, [(x, y - 0.28), (x, y - 0.45)], color)
    ax.annotate('', xy=(x, y - 0.20), xytext=(x, y + 0.20),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.2, mutation_scale=9), zorder=4)
    if label:
        dx = 0.36 if side == 'right' else -0.36
        ax.text(x + dx, y, label, color=color, fontsize=8, fontweight='bold',
                ha='left' if side == 'right' else 'right', va='center')
    return (x, y + 0.45), (x, y - 0.45)


def draw_amp(ax, x, y, color='#1a1a1a', fill='#f4f6fa', label='', sub='', scale=0.65, flip=False):
    s = -1 if flip else 1
    pts = [(x - s * scale, y - 0.72 * scale),
           (x - s * scale, y + 0.72 * scale),
           (x + s * scale, y)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fill, edgecolor=color, lw=1.5, zorder=3))
    ax.text(x - s * 0.72 * scale, y + 0.32 * scale, '+', color=color, fontsize=9, fontweight='bold', ha='center', va='center', zorder=4)
    ax.text(x - s * 0.72 * scale, y - 0.32 * scale, '−', color=color, fontsize=9, fontweight='bold', ha='center', va='center', zorder=4)
    if label:
        ax.text(x - s * 0.12 * scale, y + 0.06, label, color=color, fontsize=7.5, fontweight='bold', ha='center', va='center', zorder=4)
    if sub:
        ax.text(x, y - 0.85 * scale - 0.18, sub, color=color, fontsize=7.2, ha='center', va='top')
    return {
        'in+': (x - s * scale, y + 0.32 * scale),
        'in-': (x - s * scale, y - 0.32 * scale),
        'out': (x + s * scale, y),
    }


def badge(ax, x, y, text, fc='#fff3cd', ec='#b8860b', tc='#5a4000'):
    ax.text(x, y, text, fontsize=7.6, fontweight='bold', color=tc, ha='left', va='center',
            bbox=dict(boxstyle='round,pad=0.32', facecolor=fc, edgecolor=ec, lw=1.0), zorder=6)


def decorate_log(ax, ylim=None):
    ax.set_xscale('log')
    ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    ax.grid(True, which='major', color='#cccccc', lw=0.6)
    ax.grid(True, which='minor', color='#eeeeee', lw=0.4)
    if ylim:
        ax.set_ylim(ylim)


# ---------------------------------------------------------------------------
# Figure Builders (Schematic + Key Plots per Stage)
# ---------------------------------------------------------------------------
def make_stage0_fig(f0, h0, g0):
    fig, (axS, axP, axG) = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={'width_ratios': [1.35, 1.0, 0.95]})

    # Schematic
    setup_schem(axS, 'Stage 0: Baseline 5T-OTA PMOS LDO')
    wire(axS, [(0.6, 6.7), (9.3, 6.7)], lw=2.0)
    axS.text(0.45, 6.7, r'$V_{\mathrm{IN}}$ (1.8 V)', ha='right', va='center', fontweight='bold', fontsize=8.5, color='#b22222')
    axS.text(0.45, 6.35, '+ noisy ripple', ha='right', va='center', fontsize=7.2, color='#b22222')

    # Pass device
    mp = draw_mos(axS, 6.4, 5.4, 'pmos', label=r'$M_{\mathrm{PASS}}$', sub='1223/0.18 µm')
    wire(axS, [mp['S'], (mp['S'][0], 6.7)])
    dot(axS, mp['S'][0], 6.7)
    # Gate node
    wire(axS, [(4.3, 5.4), mp['G']])
    dot(axS, 5.1, 5.4)
    axS.text(5.1, 5.05, r'$g$', fontsize=8.5, fontweight='bold', ha='center')
    # Cc from g to Vin
    ct, cb = draw_cap(axS, 5.1, 6.05, label=r'$C_c$=369 pF', side='left')
    wire(axS, [ct, (5.1, 6.7)]); dot(axS, 5.1, 6.7)
    wire(axS, [cb, (5.1, 5.4)])
    # Output node
    vo_x, vo_y = mp['D'][0], 4.2
    wire(axS, [mp['D'], (vo_x, vo_y), (9.1, vo_y)])
    dot(axS, vo_x, vo_y); dot(axS, 7.9, vo_y)
    axS.text(9.15, vo_y, r'$V_{\mathrm{OUT}}$' + '\n1.4 V', ha='left', va='center', fontweight='bold', fontsize=8.5)
    # Cout & Iload
    ct2, cb2 = draw_cap(axS, 7.9, 2.7, label=r'$C_{\mathrm{OUT}}$' + '\n470 pF', side='right')
    wire(axS, [(7.9, vo_y), ct2]); gnd(axS, cb2[0], cb2[1])
    it, ib = draw_isrc(axS, 6.62, 2.7, label='10 mA', side='left')
    wire(axS, [(vo_x, vo_y), it]); gnd(axS, ib[0], ib[1])

    # 5T OTA powered from Vin (red dashed supply arrow!)
    ea = draw_amp(axS, 2.7, 4.1, color='#b22222', fill='#fdecea', label='5T OTA', sub=r'100 $\mu$A (from $V_{\mathrm{IN}}$)', scale=0.85)
    wire(axS, [(2.7, 6.7), (2.7, 4.5)], color='#b22222', ls='--')
    dot(axS, 2.7, 6.7, color='#b22222')
    wire(axS, [ea['out'], (4.3, 4.1), (4.3, 5.4)])
    # Unity feedback & Vref
    wire(axS, [ea['in+'], (1.3, ea['in+'][1]), (1.3, 1.3), (vo_x, 1.3), (vo_x, vo_y)], color='#444')
    wire(axS, [ea['in-'], (1.1, ea['in-'][1])])
    axS.text(1.0, ea['in-'][1], r'$V_{\mathrm{REF}}$=1.4 V', ha='right', va='center', fontsize=8)

    # Leak path annotations
    badge(axS, 0.35, 0.45,
          'ALL 3 LEAK PATHS UNCANCELLED:\n'
          '✗ (1) gm(vin−vg)  ✗ (2) gds(vin−vout)  ✗ (3) sCgd(vg−vout)',
          fc='#fdecea', ec='#c0392b', tc='#7b1a1a')

    # Plot 1: PSRR
    axP.plot(f0, db(h0), color='#c0392b', lw=2.0, label='Stage 0: 5T-OTA LDO')
    axP.axhline(-30, color='#2c3e50', ls='-.', lw=1.1, label='Spec (−30 dB)')
    pk_i = np.argmax(db(h0))
    axP.annotate(f'Hump: {db(h0)[pk_i]:.1f} dB\n@ {f0[pk_i]/1e6:.1f} MHz',
                 xy=(f0[pk_i], db(h0)[pk_i]), xytext=(3e4, -12),
                 arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.2),
                 fontsize=8.5, fontweight='bold', color='#c0392b')
    decorate_log(axP, ylim=(-85, 8))
    axP.set_xlim(10, 1e10)
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel('PSRR (dB)')
    axP.set_title('Key Plot 1: PSRR (Fails by ~30 dB!)')
    axP.legend(loc='lower left')

    # Plot 2: Gate tracking error |1 - vg/vin|
    err0 = np.abs(1.0 - g0)
    axG.plot(f0, db(err0), color='#c0392b', lw=2.0, label=r'$|(v_{\mathrm{in}} - v_g)/v_{\mathrm{in}}|$')
    axG.axhline(0, color='#666', ls=':', lw=1.0)
    decorate_log(axG, ylim=(-65, 10))
    axG.set_xlim(10, 1e10)
    axG.set_xlabel('Frequency (Hz)')
    axG.set_ylabel('Gate-Source Ripple |v_sg / v_in| (dB)')
    axG.set_title('Key Plot 2: Pass Gate Tracking Error')
    axG.legend(loc='lower right')

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / 'stage0_baseline.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


def make_stage1_fig(f0, h0, f1, h1, g1):
    fig, (axS, axP, axG) = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={'width_ratios': [1.35, 1.0, 0.95]})

    NEW = '#1565c0'
    setup_schem(axS, 'Stage 1: 100× Current-Mode Mirror (No Vds Track, No Cn)')
    wire(axS, [(0.6, 6.7), (9.3, 6.7)], lw=2.0)
    axS.text(0.45, 6.7, r'$V_{\mathrm{IN}}$', ha='right', va='center', fontweight='bold', fontsize=8.5)

    # Mref (diode-connected) & Mpass
    mr = draw_mos(axS, 4.5, 5.4, 'pmos', flip=True, color=NEW, label=r'$M_{\mathrm{REF}}$', sub='1×', lx=3.55, ly=5.55)
    mp = draw_mos(axS, 7.2, 5.4, 'pmos', color='#1a1a1a', label=r'$M_{\mathrm{PASS}}$', sub='100×')
    wire(axS, [mr['S'], (mr['S'][0], 6.7)]); dot(axS, mr['S'][0], 6.7, color=NEW)
    wire(axS, [mp['S'], (mp['S'][0], 6.7)]); dot(axS, mp['S'][0], 6.7)
    # Gate shared + diode connection
    wire(axS, [mr['G'], mp['G']], color=NEW)
    dot(axS, 5.85, 5.4, color=NEW); axS.text(5.85, 5.72, r'$g$', color=NEW, fontweight='bold', ha='center')
    wire(axS, [mr['D'], (mr['D'][0], 4.45), (5.85, 4.45), (5.85, 5.4)], color=NEW)
    dot(axS, mr['D'][0], 4.45, color=NEW)

    # Cascoded NMOS driver (Mcn + Mdrv)
    mcn = draw_mos(axS, 4.06, 3.25, 'nmos', color=NEW, label=r'$M_{\mathrm{CN}}$', lx=4.85, ly=3.3)
    mdrv = draw_mos(axS, 4.06, 1.85, 'nmos', color=NEW, label=r'$M_{\mathrm{DRV}}$', lx=4.85, ly=1.85)
    wire(axS, [(mr['D'][0], 4.45), mcn['D']], color=NEW)
    wire(axS, [mcn['S'], mdrv['D']], color=NEW)
    gnd(axS, mdrv['S'][0], mdrv['S'][1], color=NEW)
    wire(axS, [mcn['G'], (3.1, 3.25)], color=NEW)
    axS.text(3.0, 3.25, r'$V_{\mathrm{CN}}$', ha='right', va='center', fontsize=7.8, color=NEW)

    # Clean-supply EA powered from Vout
    ea = draw_amp(axS, 1.9, 2.0, color=NEW, fill='#e3f2fd', label='EA', sub=r'powered from $V_{\mathrm{OUT}}$', scale=0.68)
    wire(axS, [ea['out'], (3.1, 2.0), (3.1, 1.85), mdrv['G']], color=NEW)
    wire(axS, [ea['in-'], (0.8, ea['in-'][1])])
    axS.text(0.75, ea['in-'][1], r'$V_{\mathrm{REF}}$', ha='right', va='center', fontsize=7.8)

    # Output node + Cout + Iload
    vo_x, vo_y = mp['D'][0], 4.1
    wire(axS, [mp['D'], (vo_x, vo_y), (9.2, vo_y)])
    dot(axS, vo_x, vo_y); dot(axS, 8.3, vo_y)
    axS.text(9.25, vo_y, r'$V_{\mathrm{OUT}}$', ha='left', va='center', fontweight='bold', fontsize=8.5)
    ct, cb = draw_cap(axS, 8.3, 2.7, label=r'$C_{\mathrm{OUT}}$' + '\n891 pF', side='right')
    wire(axS, [(8.3, vo_y), ct]); gnd(axS, cb[0], cb[1])
    it, ib = draw_isrc(axS, vo_x, 2.7, label='10 mA', side='left')
    wire(axS, [(vo_x, vo_y), it]); gnd(axS, ib[0], ib[1])

    # Cgd warning arrow
    axS.annotate(r'$sC_{gd}v_{\mathrm{in}}$ ×100!', xy=(5.85, 5.35), xytext=(6.0, 6.2),
                 arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.3),
                 fontsize=7.8, fontweight='bold', color='#c0392b')

    badge(axS, 0.35, 0.35,
          '✓ (1) gm path CANCELLED (vg tracks vin)\n'
          '✗ (2) Vds mismatch (gds leaks)   ✗ (3) Cgd MULTIPLIED ×100!',
          fc='#fff3cd', ec='#d35400', tc='#6e2c00')

    # Plot 1: PSRR Stage 0 vs Stage 1
    axP.plot(f0, db(h0), color='#999999', ls='--', lw=1.4, label='Stage 0: 5T-OTA')
    axP.plot(f1, db(h1), color=NEW, lw=2.0, label='Stage 1: Plain Mirror')
    axP.axhline(-30, color='#2c3e50', ls='-.', lw=1.1, label='Spec (−30 dB)')
    pk_i = np.argmax(db(h1))
    axP.annotate(f'HF peak: {db(h1)[pk_i]:.1f} dB @ {f1[pk_i]/1e6:.0f} MHz\n(100× Cgd → worse >20 MHz!)',
                 xy=(f1[pk_i], db(h1)[pk_i]), xytext=(3e4, -12),
                 arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.2),
                 fontsize=7.8, fontweight='bold', color='#c0392b')
    decorate_log(axP, ylim=(-85, 8))
    axP.set_xlim(10, 1e10)
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel('PSRR (dB)')
    axP.set_title('Key Plot 1: PSRR (Still Fails Above 10 MHz)')
    axP.legend(loc='lower left')

    # Plot 2: Gate tracking |1 - vg/vin|
    axG.plot(f1, db(np.abs(1.0 - g1)), color=NEW, lw=2.0, label=r'$|(v_{\mathrm{in}} - v_g)/v_{\mathrm{in}}|$')
    axG.axhline(0, color='#666', ls=':', lw=1.0)
    decorate_log(axG, ylim=(-65, 10))
    axG.set_xlim(10, 1e10)
    axG.set_xlabel('Frequency (Hz)')
    axG.set_ylabel('Gate-Source Ripple |v_sg / v_in| (dB)')
    axG.set_title('Key Plot 2: Gate Tracks Vin at LF, Fails at HF')
    axG.legend(loc='lower right')

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / 'stage1_mirror.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


def make_stage2_fig(f0, h0, f1, h1, f2, h2, r2):
    fig, (axS, axP, axR) = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={'width_ratios': [1.35, 1.0, 0.95]})

    NEW = '#6a1b9a'
    setup_schem(axS, 'Stage 2: Add Cascode Mc + Tracking Amp (Vds Matched)')
    wire(axS, [(0.6, 6.7), (9.3, 6.7)], lw=2.0)
    axS.text(0.45, 6.7, r'$V_{\mathrm{IN}}$', ha='right', va='center', fontweight='bold', fontsize=8.5)

    # Mref, Mc, Mpass
    mr = draw_mos(axS, 4.8, 5.65, 'pmos', flip=True, label=r'$M_{\mathrm{REF}}$', sub='1×', lx=3.85, ly=5.8)
    mc = draw_mos(axS, 4.8, 4.15, 'pmos', flip=False, color=NEW, label=r'$M_C$', lx=5.5, ly=4.15)
    mp = draw_mos(axS, 7.5, 5.65, 'pmos', label=r'$M_{\mathrm{PASS}}$', sub='100×')
    wire(axS, [mr['S'], (mr['S'][0], 6.7)]); dot(axS, mr['S'][0], 6.7)
    wire(axS, [mp['S'], (mp['S'][0], 6.7)]); dot(axS, mp['S'][0], 6.7)
    # Node r between Mref and Mc
    wire(axS, [mr['D'], (4.58, 4.9), (mc['S'][0], 4.9), mc['S']], color=NEW)
    dot(axS, 4.58, 4.9, color=NEW)
    axS.text(3.65, 5.15, r'$r = V_{\mathrm{OUT}}$', color=NEW, fontsize=8.0, fontweight='bold', ha='center', va='center')
    # Gate connection from Mc drain to g
    wire(axS, [mr['G'], mp['G']])
    dot(axS, 6.15, 5.65); axS.text(6.15, 5.95, r'$g$', fontweight='bold', ha='center')
    wire(axS, [mc['D'], (mc['D'][0], 3.35), (6.15, 3.35), (6.15, 5.65)])
    dot(axS, mc['D'][0], 3.35)

    # Tracking amplifier
    ta = draw_amp(axS, 2.25, 4.15, color=NEW, fill='#f3e5f5', label='TA', sub=r'Track Amp (from $V_{\mathrm{OUT}}$)', scale=0.72)
    wire(axS, [ta['out'], mc['G']], color=NEW)
    wire(axS, [ta['in-'], (1.0, ta['in-'][1]), (1.0, 4.9), (4.58, 4.9)], color=NEW, ls='-')
    wire(axS, [ta['in+'], (0.65, ta['in+'][1])], color=NEW)
    axS.text(0.6, ta['in+'][1], r'$V_{\mathrm{OUT}}$', color=NEW, ha='right', va='center', fontsize=7.8, fontweight='bold')

    # Driver block (compact)
    it_d, ib_d = draw_isrc(axS, mc['D'][0], 2.2, label=r'$I_{\mathrm{REF}}$' + '\n(EA+Mdrv)', side='left')
    wire(axS, [(mc['D'][0], 3.35), it_d]); gnd(axS, ib_d[0], ib_d[1])

    # Output
    vo_x, vo_y = mp['D'][0], 4.1
    wire(axS, [mp['D'], (vo_x, vo_y), (9.2, vo_y)])
    dot(axS, vo_x, vo_y); dot(axS, 8.4, vo_y)
    axS.text(9.25, vo_y, r'$V_{\mathrm{OUT}}$', ha='left', va='center', fontweight='bold', fontsize=8.5)
    ct, cb = draw_cap(axS, 8.4, 2.6, label=r'$C_{\mathrm{OUT}}$', side='right')
    wire(axS, [(8.4, vo_y), ct]); gnd(axS, cb[0], cb[1])
    it, ib = draw_isrc(axS, vo_x, 2.6, label='10 mA', side='left')
    wire(axS, [(vo_x, vo_y), it]); gnd(axS, ib[0], ib[1])

    badge(axS, 0.35, 0.35,
          '✓ (1) gm cancelled   ✓ (2) gds CANCELLED (Vds matched!)\n'
          '✗ (3) 100× Cgd path STILL uncancelled → huge HF hump!',
          fc='#f3e5f5', ec=NEW, tc='#4a148c')

    # Plot 1: PSRR Stage 0, 1, 2
    axP.plot(f0, db(h0), color='#aaaaaa', ls='--', lw=1.2, label='Stage 0: 5T-OTA')
    axP.plot(f1, db(h1), color='#64b5f6', ls=':', lw=1.5, label='Stage 1: Plain Mirror')
    axP.plot(f2, db(h2), color=NEW, lw=2.0, label='Stage 2: +Vds Tracking')
    axP.axhline(-30, color='#2c3e50', ls='-.', lw=1.1, label='Spec (−30 dB)')
    axP.annotate('DC drops to −80 dB\n(gds cancelled!)', xy=(2e3, -78), xytext=(3e4, -76),
                 arrowprops=dict(arrowstyle='->', color=NEW, lw=1.2), fontsize=7.8, fontweight='bold', color=NEW)
    pk_i = np.argmax(db(h2))
    axP.annotate(f'Cgd×100 hump:\n{db(h2)[pk_i]:.1f} dB @ {f2[pk_i]/1e6:.0f} MHz',
                 xy=(f2[pk_i], db(h2)[pk_i]), xytext=(3e5, -14),
                 arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.2), fontsize=8, fontweight='bold', color='#c0392b')
    decorate_log(axP, ylim=(-85, 8))
    axP.set_xlim(10, 1e10)
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel('PSRR (dB)')
    axP.set_title('Key Plot 1: PSRR (LF Fixed, HF Still Fails)')
    axP.legend(loc='upper left', fontsize=7.2)

    # Plot 2: Node r tracking |vr / vin|
    axR.plot(f2, db(r2), color=NEW, lw=2.0, label=r'$|v_r / v_{\mathrm{in}}|$')
    axR.plot(f2, db(h2), color='#555555', ls='--', lw=1.3, label=r'$|v_{\mathrm{out}} / v_{\mathrm{in}}|$')
    decorate_log(axR, ylim=(-85, 5))
    axR.set_xlim(10, 1e10)
    axR.set_xlabel('Frequency (Hz)')
    axR.set_ylabel('Ripple Magnitude (dB)')
    axR.set_title('Key Plot 2: Node r Tracks Vout up to ~30 MHz')
    axR.legend(loc='lower right')

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / 'stage2_vds_tracking.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


def make_stage3_fig(f0, h0, f1, h1, f2, h2, f3, h3, g3, r3):
    fig, (axS, axP, axT) = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={'width_ratios': [1.35, 1.0, 0.95]})

    NEW = '#1b8a5a'
    setup_schem(axS, 'Stage 3: Add Cn = 1 pF into Node r (Full NCM-LDO)')
    wire(axS, [(0.6, 6.7), (9.3, 6.7)], lw=2.0)
    axS.text(0.45, 6.7, r'$V_{\mathrm{IN}}$', ha='right', va='center', fontweight='bold', fontsize=8.5)

    mr = draw_mos(axS, 4.8, 5.65, 'pmos', flip=True, label=r'$M_{\mathrm{REF}}$', sub='1×', lx=3.95, ly=5.95)
    mc = draw_mos(axS, 4.8, 4.15, 'pmos', flip=False, label=r'$M_C$', lx=5.5, ly=4.15)
    mp = draw_mos(axS, 7.5, 5.65, 'pmos', label=r'$M_{\mathrm{PASS}}$', sub='100×')
    wire(axS, [mr['S'], (mr['S'][0], 6.7)]); dot(axS, mr['S'][0], 6.7)
    wire(axS, [mp['S'], (mp['S'][0], 6.7)]); dot(axS, mp['S'][0], 6.7)
    wire(axS, [mr['D'], (4.58, 4.9), (mc['S'][0], 4.9), mc['S']])
    dot(axS, 4.58, 4.9)
    wire(axS, [mr['G'], mp['G']])
    dot(axS, 6.15, 5.65); axS.text(6.15, 5.95, r'$g$', fontweight='bold', ha='center')
    wire(axS, [mc['D'], (mc['D'][0], 3.35), (6.15, 3.35), (6.15, 5.65)])
    dot(axS, mc['D'][0], 3.35)

    # NEW: Neutralization capacitor Cn from Vin into node r!
    ct_n, cb_n = draw_cap(axS, 3.15, 5.8, color=NEW, label=r'$C_N$=1 pF' + '\n(= Cgd)', side='left')
    wire(axS, [(3.15, 6.7), ct_n], color=NEW, lw=2.0); dot(axS, 3.15, 6.7, color=NEW)
    wire(axS, [cb_n, (3.15, 4.9), (4.58, 4.9)], color=NEW, lw=2.0)
    axS.annotate('', xy=(4.45, 4.9), xytext=(3.3, 4.9),
                 arrowprops=dict(arrowstyle='-|>', color=NEW, lw=1.8, mutation_scale=11), zorder=5)
    axS.text(3.85, 5.15, r'$sC_N v_{\mathrm{in}}$', color=NEW, fontsize=7.8, fontweight='bold', ha='center')

    # Tracking amp
    ta = draw_amp(axS, 2.0, 3.85, label='TA', sub='Track Amp', scale=0.65)
    wire(axS, [ta['out'], (3.6, 3.85), (3.6, 4.15), mc['G']])
    wire(axS, [ta['in-'], (0.85, ta['in-'][1]), (0.85, 4.9), (3.15, 4.9)], color='#555', ls=':')
    wire(axS, [ta['in+'], (0.65, ta['in+'][1])])
    axS.text(0.6, ta['in+'][1], r'$V_{\mathrm{OUT}}$', ha='right', va='center', fontsize=7.8)

    # Driver
    it_d, ib_d = draw_isrc(axS, mc['D'][0], 2.2, label=r'$I_{\mathrm{REF}}$', side='left')
    wire(axS, [(mc['D'][0], 3.35), it_d]); gnd(axS, ib_d[0], ib_d[1])

    # Output
    vo_x, vo_y = mp['D'][0], 4.1
    wire(axS, [mp['D'], (vo_x, vo_y), (9.2, vo_y)])
    dot(axS, vo_x, vo_y); dot(axS, 8.4, vo_y)
    axS.text(9.25, vo_y, r'$V_{\mathrm{OUT}}$', ha='left', va='center', fontweight='bold', fontsize=8.5)
    ct, cb = draw_cap(axS, 8.4, 2.6, label=r'$C_{\mathrm{OUT}}$', side='right')
    wire(axS, [(8.4, vo_y), ct]); gnd(axS, cb[0], cb[1])
    it, ib = draw_isrc(axS, vo_x, 2.6, label='10 mA', side='left')
    wire(axS, [(vo_x, vo_y), it]); gnd(axS, ib[0], ib[1])

    badge(axS, 0.35, 0.35,
          '✓ (1) gm cancelled   ✓ (2) gds cancelled   ✓ (3) Cgd NEUTRALIZED!\n'
          'Result: PSRR ≤ −31.4 dB (1.8 V) / −31.3 dB worst-case (10 Hz–10 GHz)',
          fc='#e8f5e9', ec=NEW, tc='#0b4f32')

    # Plot 1: Full ablation PSRR progression!
    axP.plot(f0, db(h0), color='#aaaaaa', ls='--', lw=1.2, label='0: 5T-OTA')
    axP.plot(f1, db(h1), color='#64b5f6', ls=':', lw=1.4, label='1: Plain Mirror')
    axP.plot(f2, db(h2), color='#ab47bc', ls='-.', lw=1.4, label='2: +Vds Track')
    axP.plot(f3, db(h3), color=NEW, lw=2.3, label='3: +Cn (NCM-LDO)')
    axP.axhline(-30, color='#c0392b', ls='--', lw=1.1, label='Spec (−30 dB)')
    pk_i = np.argmax(db(h3))
    axP.annotate(f'Floor: {db(h3)[pk_i]:.1f} dB\n@ {f3[pk_i]/1e6:.0f} MHz',
                 xy=(f3[pk_i], db(h3)[pk_i]), xytext=(3e5, -20),
                 arrowprops=dict(arrowstyle='->', color=NEW, lw=1.3),
                 fontsize=8.2, fontweight='bold', color=NEW)
    decorate_log(axP, ylim=(-85, 8))
    axP.set_xlim(10, 1e10)
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel('PSRR (dB)')
    axP.set_title('Key Plot 1: Full PSRR Ablation (0 → 3)')
    axP.legend(loc='lower left', fontsize=7.2)

    # Plot 2: Why the -32 dB floor exists
    axT.plot(f3, db(r3), color='#6a1b9a', lw=1.8, label=r'Node $r$: $|v_r/v_{\mathrm{in}}|$')
    axT.plot(f3, db(np.abs(1.0 - g3)), color=NEW, lw=1.8, label=r'Gate error: $|(v_{\mathrm{in}}-v_g)/v_{\mathrm{in}}|$')
    axT.axvline(265e6, color='#c0392b', ls=':', lw=1.2, label=r'$f_{\mathrm{ceil}} \approx 265$ MHz')
    decorate_log(axT, ylim=(-65, 5))
    axT.set_xlim(1e4, 1e10)
    axT.set_xlabel('Frequency (Hz)')
    axT.set_ylabel('Error Magnitude (dB)')
    axT.set_title('Key Plot 2: Origin of the −32 dB Floor')
    axT.legend(loc='lower right', fontsize=7.5)

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / 'stage3_neutralized.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


def make_stage4_fig(s4):
    fig, (axL, axN, axFU) = plt.subplots(1, 3, figsize=(14.5, 4.2))

    # Plot 1: Cff effect on Load Step (8 -> 10 mA)
    for t, y, lab, col, ls in [
        (s4['t_no'], s4['y_no'], 'Without Cff (−44 mV — FAIL)', '#c0392b', '--'),
        (s4['t_with'], s4['y_with'], 'With Cff = 8 pF (−17 mV — PASS)', '#1b8a5a', '-'),
    ]:
        k = (t > 19e-6) & (t < 26e-6)
        v0 = np.interp(19.5e-6, t, y)
        axL.plot((t[k] - 20e-6) * 1e6, (y[k] - v0) * 1e3, color=col, ls=ls, lw=1.9, label=lab)
    axL.axhline(-20, color='#2c3e50', ls='-.', lw=1.0, label='Spec (±20 mV)')
    axL.set_xlim(-0.5, 5.0); axL.set_ylim(-52, 6)
    axL.grid(True, color='#dddddd', lw=0.6)
    axL.set_xlabel('Time from 8→10 mA Step (µs)')
    axL.set_ylabel('ΔVout (mV)')
    axL.set_title('Stage 4a: Cff Fixes Load-Step Droop')
    axL.legend(loc='lower right', fontsize=7.5)

    # Plot 2: Cff effect on Output Noise
    axN.loglog(s4['fn_no'], s4['n_no'] * 1e9, color='#c0392b', ls='--', lw=1.8, label='Without Cff (104 nV/√Hz @ 1 MHz)')
    axN.loglog(s4['fn_with'], s4['n_with'] * 1e9, color='#1b8a5a', lw=2.0, label='With Cff = 8 pF (18.4 nV/√Hz)')
    axN.axhline(20, color='#2c3e50', ls='-.', lw=1.0, label='Spec (20 nV/√Hz @ 1 MHz)')
    axN.axvline(1e6, color='#888', ls=':', lw=1.0)
    axN.set_xlim(1e3, 1e8); axN.set_ylim(1, 500)
    axN.grid(True, which='both', color='#e2e2e2', lw=0.5)
    axN.set_xlabel('Frequency (Hz)')
    axN.set_ylabel('Output Noise (nV/√Hz)')
    axN.set_title('Stage 4b: Cff Cuts Noise by ~5.7×')
    axN.legend(loc='lower left', fontsize=7.5)

    # Plot 3: Rg effect on Light-Load Crossover Bandwidth (1.71 V)
    axFU.semilogx(s4['loads'] * 1e3, s4['fu_no'], 'o--', color='#c0392b', lw=1.8, ms=4.5,
                  label=f"Without Rg (drops to {s4['fu_no'][0]:.2f} MHz @ 10 µA)")
    axFU.semilogx(s4['loads'] * 1e3, s4['fu_with'], 's-', color='#1b8a5a', lw=2.0, ms=4.5,
                  label=f"With Rg = 20 kΩ ({s4['fu_with'][0]:.2f} MHz, ~4× higher)")
    axFU.set_ylim(0, 24)
    axFU.grid(True, which='both', color='#e2e2e2', lw=0.5)
    axFU.set_xlabel('Load Current (mA)')
    axFU.set_ylabel('Unity-Gain Bandwidth fu (MHz)')
    axFU.set_title('Stage 4c: Rg Prevents Light-Load BW Collapse')
    axFU.legend(loc='upper left', fontsize=7.5)

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / 'stage4_closure.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


def main():
    print('Running Stage 0 (5T-OTA baseline)...')
    f0, h0, g0 = sim_stage0()
    print('Running Stage 1 (Plain 100x mirror)...')
    f1, h1, g1 = sim_stage1()
    print('Running Stage 2 (+Vds tracking, no Cn)...')
    f2, h2, g2, r2 = sim_stage2()
    print('Running Stage 3 (+Cn = 1 pF, full NCM-LDO)...')
    f3, h3, g3, r3 = sim_stage3()
    print('Running Stage 4 (Cff & Rg ablations)...')
    s4 = sim_stage4()

    make_stage0_fig(f0, h0, g0)
    make_stage1_fig(f0, h0, f1, h1, g1)
    make_stage2_fig(f0, h0, f1, h1, f2, h2, r2)
    make_stage3_fig(f0, h0, f1, h1, f2, h2, f3, h3, g3, r3)
    make_stage4_fig(s4)

    for name, f, h in [('Stage 0 (5T-OTA)', f0, h0),
                       ('Stage 1 (Plain Mirror)', f1, h1),
                       ('Stage 2 (+Vds Track)', f2, h2),
                       ('Stage 3 (+Cn NCM-LDO)', f3, h3)]:
        y = db(h)
        i = int(np.argmax(y))
        dc = float(y[0])
        at1m = float(np.interp(1e6, f, y))
        print(f'{name:24s} | DC: {dc:6.1f} dB | 1 MHz: {at1m:6.1f} dB | Worst: {y[i]:6.1f} dB @ {f[i]/1e6:.2f} MHz')
    print(f"Stage 4a (no Cff vs Cff) | 1 MHz noise: {np.interp(1e6, s4['fn_no'], s4['n_no'])*1e9:.1f} -> {np.interp(1e6, s4['fn_with'], s4['n_with'])*1e9:.1f} nV/rtHz")
    print(f"Stage 4c (no Rg  vs Rg ) | min PM (1.89V): {s4['pm_no'].min():.1f} -> {s4['pm_with'].min():.1f} deg")
    print('Saved figures to', OUT)


if __name__ == '__main__':
    main()
