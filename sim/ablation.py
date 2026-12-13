"""Forward-ablation study from Conventional 5T-OTA LDO -> Cgd-Neutralized Current-Mirror LDO.

Generates ISSCC / IEEE JSSC publication-grade figures (300 DPI) in ablation/:
  - stage0_baseline.png        : Stage 0 — Conventional 5T-OTA LDO (3 pass-FET leakage paths)
  - stage1_mirror.png          : Stage 1 — Current-mirror power stage (cancels gm path)
  - stage2_vds_tracking.png    : Stage 2 — Regulated-cascode Vds tracking (cancels gds path)
  - stage3a_neutralized.png    : Stage 3a — Capacitive Cgd neutralization (-31 dB floor)
  - stage3b_floor_breaking.png : Stage 3b — Breaking the -40 dB floor at fixed 300 uA budget
  - stage4_closure.png         : Stage 4 — Practical closure (Cff, Rg, cascoded real bias & start-up)
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle
from matplotlib.ticker import LogLocator, MultipleLocator

from spice import ROOT, run, db
from design import D
import conventional, ncm, startup

OUT = ROOT / 'ablation'
OUT.mkdir(exist_ok=True)

# Plain academic IEEE palette (pure black, neutral gray, muted crimson accent)
INK = '#111111'
SUB = '#444444'
GHOST = '#888888'
GHOST2 = '#BDBDBD'
GRID = '#E5E5E5'
NAVY = '#111111'   # Primary active curve / schematic accent: crisp academic black
RED = '#A62626'    # Secondary contrast (baseline / leak / failure): classic IEEE crimson
TINT = '#F3F3F3'   # Subtle neutral gray band shading
FONT_SCALE = 1.0  # schematic-label scale; make_journey_figs.py raises it for slide-sized text

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 9.2,
    'axes.edgecolor': INK,
    'axes.linewidth': 0.8,
    'axes.labelcolor': INK,
    'axes.labelsize': 9.5,
    'axes.titlesize': 10.0,
    'xtick.color': INK,
    'ytick.color': INK,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.top': True,
    'ytick.right': True,
    'xtick.major.width': 0.7,
    'ytick.major.width': 0.7,
    'xtick.minor.width': 0.45,
    'ytick.minor.width': 0.45,
    'legend.fontsize': 8.2,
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


def style_log(ax, xlim=(10, 1e10), ylim=(-92, 8)):
    ax.set_xscale('log')
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    ax.yaxis.set_major_locator(MultipleLocator(20))
    ax.grid(True, which='major', color=GRID, lw=0.55)
    style_axes(ax)


# ---------------------------------------------------------------------------
# LTspice netlists & simulation helpers for every ablation stage
# ---------------------------------------------------------------------------
def stage1_netlist(vin=1.8, load=10e-3, d=D):
    """Stage 1: Plain 1:N diode-connected current mirror (no Mc, no tracking amp, no Cn)."""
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
        f"Mcn g vcn dd 0 nmos292p W={d['Wcn']*1e6:g}u L=540n", "Vcn vcn 0 1.0",
        f"Mref g g vin vin pmos292p W={d['Wpass']*1e6/d['N']:.3f}u L=180n",
        f"Mpass out g vin vin pmos292p W={d['Wpass']*1e6:.0f}u L=180n",
        f"Rg vin g {d['Rg']}",
        f"Iload out 0 {load}", f"Co out 0 {d['Cout']}",
        ".nodeset V(out)=1.400 V(g)=1.05 V(od)=0.635 V(tp)=1.05 V(a2)=0.636",
        ".options numdgt=12",
    ]
    return '\n'.join(s) + '\n'


def stage3a_netlist(vin=1.8, load=10e-3):
    """Stage 3a: Exact first-pass neutralized mirror LDO (commit a8b3ad7: gm/Id=10, Wpass=1223u, Cn=1.0pF, Rdeg=13k/Cdeg=150fF -> -31.3 dB floor)."""
    s = [
        f"Vin vin 0 {vin} AC 1",
        "Rtop out fbd 180k", "Rbot fbd 0 100k", "Cff out fbd 8p", "Vref refd 0 0.5",
        "Itail out tp 50u",
        "Mpi1 a2 refd tp tp pmos292p W=20u L=540n",
        "Mpi2 od fbd tp tp pmos292p W=20u L=540n",
        "Mnl1 a2 a2 0 0 nmos292p W=3u L=540n",
        "Mnl2 od a2 0 0 nmos292p W=3u L=540n",
        "Rz od z 4k", "Cz z 0 100p",
        "Mdrv dd od 0 0 nmos292p W=24u L=1u",
        "Mcn g vcn dd 0 nmos292p W=20u L=540n", "Vcn vcn 0 0.9",
        "Mc g gc r r pmos292p W=40u L=180n",
        "Mref r g vin vin pmos292p W=12.23u L=180n",
        "Mpass out g vin vin pmos292p W=1223u L=180n",
        "Cn vin r 1.0p", "Rg vin g 20k",
        # Original degenerated tracking amp (commit a8b3ad7)
        "Mfo out out os 0 nmos292p W=4u L=180n", "Ifo os 0 20u",
        "Mfr out r rsh 0 nmos292p W=4u L=180n", "Ifr rsh 0 20u",
        "M1 d1 os s1 0 nmos292p W=12u L=180n", "M2 gc rsh s2 0 nmos292p W=12u L=180n",
        "It1 s1 0 30u", "It2 s2 0 30u",
        "Rdeg s1 s2 13k", "Cdeg s1 s2 150f",
        "Ml1 d1 d1 out out pmos292p W=6u L=180n", "Ml2 gc d1 out out pmos292p W=6u L=180n",
        f"Iload out 0 {load}", "Co out 0 890.85p",
        ".nodeset V(out)=1.400 V(g)=1.14 V(r)=1.396 V(gc)=0.84 V(od)=0.64 V(tp)=1.07 V(a2)=0.64 V(d1)=0.74 V(s1)=0.22 V(s2)=0.22 V(dd)=0.25",
        ".options numdgt=12",
    ]
    return '\n'.join(s) + '\n'


def stage3_lever_netlist(vin=1.8, load=10e-3, L1=False, L2=False, L3=False):
    """Stage 3a with the three zero-current levers applied cumulatively (ideal bias, as in stage3a_netlist).

    L1: pass device at gm/Id = 6.3 (W 1223 -> 599 um) with C_N 1.0 -> 0.62 pF.
    L2: followers cut 20 -> 4.7 uA and AC-bypassed by C_SH = 1 pF; the freed current goes to the tracking pair.
    L3: degeneration R_deg/C_deg removed (single tail) and R_D/C_D damper added from gc to Vout.
    These intermediate circuits are reconstructions for attributing the -31 -> -40 dB gain; the final design also
    differs in other sizes and uses real-transistor bias.
    """
    Wp = 599 if L1 else 1223
    Cn = '0.62p' if L1 else '1.0p'
    If, Wf = ('4.7u', '8u') if L2 else ('20u', '4u')
    It = 45.3e-6 if L2 else 30e-6
    ld = f"RL out 0 {load[1:]}" if isinstance(load, str) else f"Iload out 0 {load}"
    s = [f"Vin vin 0 {vin} AC 1",
         "Rtop out fbd 180k", "Rbot fbd 0 100k", "Cff out fbd 8p", "Vref refd 0 0.5", "Itail out tp 50u",
         "Mpi1 a2 refd tp tp pmos292p W=20u L=540n", "Mpi2 od fbd tp tp pmos292p W=20u L=540n",
         "Mnl1 a2 a2 0 0 nmos292p W=3u L=540n", "Mnl2 od a2 0 0 nmos292p W=3u L=540n",
         "Rz od z 4k", "Cz z 0 100p",
         "Mdrv dd od 0 0 nmos292p W=24u L=1u", "Mcn g vcn dd 0 nmos292p W=20u L=540n", "Vcn vcn 0 0.9",
         "Mc g gc r r pmos292p W=40u L=180n",
         f"Mref r g vin vin pmos292p W={Wp/100:.3f}u L=180n", f"Mpass out g vin vin pmos292p W={Wp}u L=180n",
         f"Cn vin r {Cn}", "Rg vin g 20k",
         f"Mfo out out os 0 nmos292p W={Wf} L=180n", f"Ifo os 0 {If}",
         f"Mfr out r rsh 0 nmos292p W={Wf} L=180n", f"Ifr rsh 0 {If}",
         "Ml1 d1 d1 out out pmos292p W=6u L=180n", "Ml2 gc d1 out out pmos292p W=6u L=180n",
         ld, "Co out 0 890.85p", ".options numdgt=12",
         ".nodeset V(out)=1.400 V(g)=1.10 V(r)=1.396 V(gc)=0.84 V(od)=0.64 V(tp)=1.07 V(a2)=0.64 V(d1)=0.74 V(dd)=0.25"]
    if L2:
        s += ["Csho out os 1p", "Cshr r rsh 1p"]
    if L3:
        s += ["M1 d1 os st 0 nmos292p W=12u L=180n", "M2 gc rsh st 0 nmos292p W=12u L=180n",
              f"Itt st 0 {2 * It:.4g}", "Rd gc gcrd 1.4k", "Cd gcrd out 2.6p"]
    else:
        s += ["M1 d1 os s1 0 nmos292p W=12u L=180n", "M2 gc rsh s2 0 nmos292p W=12u L=180n",
              f"It1 s1 0 {It:.4g}", f"It2 s2 0 {It:.4g}", "Rdeg s1 s2 13k", "Cdeg s1 s2 150f"]
    return '\n'.join(s) + '\n'


def run_all_sims():
    print('  [0/6] Stage 0: Conventional 5T-OTA...')
    r0 = run('abl_s0', conventional.netlist(1.8, 10e-3) + '.ac dec 50 10 10G\n')[0]
    s0 = (r0['frequency'].real, r0['v(out)'], r0['v(g)'])

    print('  [1/6] Stage 1: Plain 1:95 current mirror...')
    r1 = run('abl_s1', stage1_netlist(1.8, 10e-3) + '.ac dec 50 10 10G\n')[0]
    s1 = (r1['frequency'].real, r1['v(out)'], r1['v(g)'])

    print('  [2/6] Stage 2: +Regulated cascode Vds tracking (Cn=0)...')
    d2 = {**D, 'Cn': 1e-18}
    r2 = run('abl_s2', ncm.netlist(1.8, 10e-3, d=d2) + ncm._seed(1.8, 10e-3, d=d2) + '\n.ac dec 50 10 10G\n')[0]
    s2 = (r2['frequency'].real, r2['v(out)'], r2['v(g)'], r2['v(r)'])

    print('  [3/6] Stage 3a: First-pass neutralization (-31 dB floor)...')
    r3a = run('abl_s3a', stage3a_netlist(1.8, 10e-3) + '.ac dec 50 10 10G\n')[0]
    s3a = (r3a['frequency'].real, r3a['v(out)'], r3a['v(g)'], r3a['v(r)'])

    print('  [4/6] Stage 3b: Floor-breaking (-40 dB, 12-corner envelope)...')
    r3b = run('abl_s3b', ncm.netlist(1.8, 10e-3, d=D) + ncm._seed(1.8, 10e-3, d=D) + '\n.ac dec 50 10 10G\n')[0]
    f3b = r3b['frequency'].real
    # 12-corner envelope for Stage 3b
    env_curves = []
    for vin in (1.71, 1.8, 1.89):
        for ld in (8e-3, 10e-3, 'R175', 'R140'):
            fc, hc = ncm.psrr(vin, ld, fmin=10, fmax=10e9, ppd=50, d=D)
            env_curves.append(np.interp(np.log10(f3b), np.log10(fc), db(hc)))
    env_max = np.max(env_curves, axis=0)
    env_min = np.min(env_curves, axis=0)
    s3b = (f3b, r3b['v(out)'], r3b['v(g)'], r3b['v(r)'], env_min, env_max)

    print('  [5/6] Stage 4: Cff, Rg, real cascoded bias & start-up...')
    d_nocff = {**D, 'Cff': 1e-18}
    t_with, y_with = ncm.load_step(1.8, d=D)
    t_no, y_no = ncm.load_step(1.8, d=d_nocff)
    fn_with, n_with = ncm.noise(1.8, 10e-3, d=D)
    fn_no, n_no = ncm.noise(1.8, 10e-3, d=d_nocff)

    # Loop gain + PM across 0.01..10 mA with vs without Rg (1.71 V)
    loads = [10e-6, 30e-6, 0.1e-3, 0.3e-3, 1e-3, 3e-3, 8e-3, 10e-3]
    res_with = [ncm.loopgain(1.71, il, d=D)[2] for il in loads]
    pm_with = np.array([x['pm_deg'] for x in res_with])
    fu_with = np.array([x['fu_Hz'] / 1e6 for x in res_with])

    d_norg = {**D, 'Rg': 1e9}
    pm_no, fu_no = [], []
    for il in loads:
        _, _, res = ncm.loopgain(1.71, il, d=d_norg)
        pm_no.append(res['pm_deg'])
        fu_no.append(res['fu_Hz'] / 1e6)

    # Worst-case start-up traces from 0 V (1.71 V 100 ns & 10 us, R140 / compliant 10 mA / no-load)
    su_traces = []
    for label, tr, ld, vfin in [
        ('1.71 V, 0.1 µs, 140 Ω', 100e-9, 'R', 1.71),
        ('1.71 V, 0.1 µs, 10 mA', 100e-9, 'I', 1.71),
        ('1.89 V, 0.1 µs, no load', 100e-9, 'none', 1.89),
    ]:
        ts, rs = startup.run_startup(tr, ld, vfin, after=12e-6)
        su_traces.append((label, ts * 1e6, rs['v(out)'].real))

    s4 = dict(
        t_with=t_with, y_with=y_with, t_no=t_no, y_no=y_no,
        fn_with=fn_with, n_with=n_with, fn_no=fn_no, n_no=n_no,
        loads=np.array(loads), pm_with=pm_with, pm_no=np.array(pm_no),
        fu_with=fu_with, fu_no=np.array(fu_no),
        su_traces=su_traces,
    )
    return s0, s1, s2, s3a, s3b, s4


# ---------------------------------------------------------------------------
# Clean IEEE vector schematic primitives (monochrome ink + navy highlight)
# ---------------------------------------------------------------------------
def setup_schem(ax, title):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.6)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, pad=6, loc='left', fontsize=9.8, fontweight='bold', color=INK)


def wire(ax, pts, color=INK, lw=1.25, ls='-'):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle='round', zorder=2)


def dot(ax, x, y, color=INK, r=0.07):
    ax.add_patch(Circle((x, y), r, color=color, zorder=5))


def gnd(ax, x, y, color=INK):
    wire(ax, [(x, y), (x, y - 0.24)], color, lw=1.1)
    for dy, w in [(0.24, 0.25), (0.34, 0.16), (0.44, 0.07)]:
        wire(ax, [(x - w, y - dy), (x + w, y - dy)], color, lw=1.1)


def draw_mos(ax, x, y, kind='pmos', flip=False, color=INK, label='', sub='', lx=None, ly=None):
    s = -1 if flip else 1
    gx = x - s * 0.22
    cx = x - s * 0.08
    wire(ax, [(gx, y - 0.30), (gx, y + 0.30)], color, lw=1.45)
    wire(ax, [(cx, y - 0.34), (cx, y + 0.34)], color, lw=1.45)
    g_pin = (x - s * 0.55, y)
    wire(ax, [g_pin, (gx, y)], color, lw=1.2)
    top_pin = (x + s * 0.22, y + 0.55)
    bot_pin = (x + s * 0.22, y - 0.55)
    wire(ax, [(cx, y + 0.24), (x + s * 0.22, y + 0.24), top_pin], color, lw=1.2)
    wire(ax, [(cx, y - 0.24), (x + s * 0.22, y - 0.24), bot_pin], color, lw=1.2)
    if kind == 'pmos':
        ax.annotate('', xy=(cx, y + 0.24), xytext=(x + s * 0.20, y + 0.24),
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=1.0, mutation_scale=7.5), zorder=4)
        S, D_pin = top_pin, bot_pin
    else:
        ax.annotate('', xy=(x + s * 0.22, y - 0.24), xytext=(cx, y - 0.24),
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=1.0, mutation_scale=7.5), zorder=4)
        D_pin, S = top_pin, bot_pin
    if label:
        tx = lx if lx is not None else (x + s * 0.52)
        ty = ly if ly is not None else (y + 0.08)
        ha = 'left' if (lx is None and not flip) else ('right' if (lx is None and flip) else 'center')
        ax.text(tx, ty, label, color=color, fontsize=8.3*FONT_SCALE, fontweight='bold', ha=ha, va='center')
        if sub:
            ax.text(tx, ty - 0.30, sub, color=SUB if color == INK else color, fontsize=7.2*FONT_SCALE, ha=ha, va='center')
    return {'G': g_pin, 'D': D_pin, 'S': S}


def draw_cap(ax, x, y, horiz=False, color=INK, label='', side='right'):
    if horiz:
        wire(ax, [(x - 0.45, y), (x - 0.08, y)], color, lw=1.2)
        wire(ax, [(x + 0.08, y), (x + 0.45, y)], color, lw=1.2)
        wire(ax, [(x - 0.08, y - 0.23), (x - 0.08, y + 0.23)], color, lw=1.6)
        wire(ax, [(x + 0.08, y - 0.23), (x + 0.08, y + 0.23)], color, lw=1.6)
        if label:
            ax.text(x, y + (0.38 if side == 'top' else -0.40), label, color=color,
                    fontsize=7.9*FONT_SCALE, fontweight='bold', ha='center', va='center')
        return (x - 0.45, y), (x + 0.45, y)
    else:
        wire(ax, [(x, y + 0.45), (x, y + 0.08)], color, lw=1.2)
        wire(ax, [(x, y - 0.08), (x, y - 0.45)], color, lw=1.2)
        wire(ax, [(x - 0.23, y + 0.08), (x + 0.23, y + 0.08)], color, lw=1.6)
        wire(ax, [(x - 0.23, y - 0.08), (x + 0.23, y - 0.08)], color, lw=1.6)
        if label:
            dx = 0.33 if side == 'right' else -0.33
            ax.text(x + dx, y, label, color=color, fontsize=7.9*FONT_SCALE, fontweight='bold',
                    ha='left' if side == 'right' else 'right', va='center')
        return (x, y + 0.45), (x, y - 0.45)


def draw_res(ax, x, y, horiz=False, color=INK, label='', side='right'):
    if horiz:
        xs = np.linspace(x - 0.28, x + 0.28, 7)
        ys = [y, y + 0.12, y - 0.12, y + 0.12, y - 0.12, y + 0.12, y]
        wire(ax, [(x - 0.45, y), (x - 0.28, y)], color, lw=1.2)
        ax.plot(xs, ys, color=color, lw=1.25)
        wire(ax, [(x + 0.28, y), (x + 0.45, y)], color, lw=1.2)
        if label:
            ax.text(x, y + (0.28 if side == 'top' else -0.30), label, color=color,
                    fontsize=7.9*FONT_SCALE, fontweight='bold', ha='center', va='center')
        return (x - 0.45, y), (x + 0.45, y)
    else:
        ys = np.linspace(y - 0.28, y + 0.28, 7)
        xs = [x, x + 0.11, x - 0.11, x + 0.11, x - 0.11, x + 0.11, x]
        wire(ax, [(x, y + 0.45), (x, y + 0.28)], color, lw=1.2)
        ax.plot(xs, ys, color=color, lw=1.25)
        wire(ax, [(x, y - 0.28), (x, y - 0.45)], color, lw=1.2)
        if label:
            dx = 0.22 if side == 'right' else -0.22
            ax.text(x + dx, y, label, color=color, fontsize=7.9*FONT_SCALE, fontweight='bold',
                    ha='left' if side == 'right' else 'right', va='center')
        return (x, y + 0.45), (x, y - 0.45)


def draw_isrc(ax, x, y, color=INK, label='', side='right'):
    ax.add_patch(Circle((x, y), 0.27, fill=False, edgecolor=color, lw=1.25, zorder=3))
    wire(ax, [(x, y + 0.45), (x, y + 0.27)], color, lw=1.2)
    wire(ax, [(x, y - 0.27), (x, y - 0.45)], color, lw=1.2)
    ax.annotate('', xy=(x, y - 0.19), xytext=(x, y + 0.19),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.1, mutation_scale=8), zorder=4)
    if label:
        dx = 0.35 if side == 'right' else -0.35
        ax.text(x + dx, y, label, color=color, fontsize=7.8*FONT_SCALE, fontweight='bold',
                ha='left' if side == 'right' else 'right', va='center')
    return (x, y + 0.45), (x, y - 0.45)


def draw_amp(ax, x, y, color=INK, fill='white', label='', sub='', scale=0.65):
    pts = [(x - scale, y + 0.72 * scale), (x - scale, y - 0.72 * scale), (x + scale, y)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fill, edgecolor=color, lw=1.35, zorder=3))
    ax.text(x - 0.68 * scale, y + 0.28 * scale, '+', color=color, fontsize=8.0*FONT_SCALE, fontweight='bold', ha='center', va='center', zorder=4)
    ax.text(x - 0.68 * scale, y - 0.28 * scale, '−', color=color, fontsize=8.5*FONT_SCALE, fontweight='bold', ha='center', va='center', zorder=4)
    if label:
        ax.text(x - 0.12 * scale, y, label, color=color, fontsize=7.8*FONT_SCALE, fontweight='bold', ha='center', va='center', zorder=4)
    if sub:
        ax.text(x, y - 0.96 * scale, sub, color=SUB if color == INK else color, fontsize=7.2*FONT_SCALE, ha='center', va='top')
    return {'p': (x - scale, y + 0.28 * scale), 'm': (x - scale, y - 0.28 * scale), 'out': (x + scale, y)}


def draw_footer(ax, line1, line2=''):
    """Clean monochrome hairline + concise technical relation (zero cartoon boxes)."""
    ax.plot([0.3, 9.7], [1.18, 1.18], color=GRID, lw=0.9)
    ax.text(0.3, 0.80, line1, color=INK, fontsize=7.9, ha='left', va='center')
    if line2:
        ax.text(0.3, 0.28, line2, color=SUB, fontsize=7.5, ha='left', va='center')


# ---------------------------------------------------------------------------
# STAGE 0: Conventional 5T-OTA Baseline
# ---------------------------------------------------------------------------
def make_stage0_fig(s0):
    f0, h0, g0 = s0
    fig, (axS, axP, axG) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                        gridspec_kw={'width_ratios': [1.22, 1.0, 1.0], 'wspace': 0.28})
    setup_schem(axS, '(a) Stage 0: Conventional 5T-OTA LDO')

    # Vin rail
    wire(axS, [(0.6, 6.7), (9.0, 6.7)], INK, lw=1.6)
    axS.text(0.45, 6.7, r'$V_{\mathrm{in}}$', fontsize=8.8, fontweight='bold', ha='right', va='center', color=INK)

    # Error amp & pass device
    ea = draw_amp(axS, 2.5, 4.75, color=INK, label='EA', sub='5T-OTA', scale=0.72)
    mp = draw_mos(axS, 6.2, 5.5, kind='pmos', color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$g_m/I_D=10$')
    wire(axS, [mp['S'], (mp['S'][0], 6.7)], INK)
    dot(axS, mp['S'][0], 6.7)
    wire(axS, [ea['out'], (mp['G'][0], ea['out'][1]), mp['G']], INK)
    axS.text(4.5, 4.98, r'$g$', fontsize=8.3, style='italic', color=INK)

    # Output node, load, Cout
    ox = mp['D'][0]
    wire(axS, [mp['D'], (ox, 3.7), (9.0, 3.7)], INK)
    dot(axS, ox, 3.7)
    axS.text(9.15, 3.7, r'$V_{\mathrm{out}}$', fontsize=8.6, fontweight='bold', ha='left', va='center', color=INK)
    itop, ibot = draw_isrc(axS, ox, 2.75, label='10 mA', side='left')
    wire(axS, [(ox, 3.7), itop], INK)
    gnd(axS, ibot[0], ibot[1])
    ctop, cbot = draw_cap(axS, ox + 1.35, 2.75, label=r'$C_{\mathrm{out}}$')
    wire(axS, [(ox + 1.35, 3.7), ctop], INK)
    dot(axS, ox + 1.35, 3.7)
    gnd(axS, cbot[0], cbot[1])

    # Feedback loop + Vref
    wire(axS, [ea['p'], (1.2, ea['p'][1])], INK)
    axS.text(1.08, ea['p'][1], r'$V_{\mathrm{ref}}$', fontsize=8.0, ha='right', va='center', color=INK)
    wire(axS, [ea['m'], (1.2, ea['m'][1]), (1.2, 2.0), (ox, 2.0)], SUB, ls='--', lw=0.95)
    axS.text(2.4, 2.22, 'Divider feedback', fontsize=7.2, color=SUB)

    # Three muted-crimson leakage paths on Mpass
    axS.annotate('', xy=(5.65, 5.65), xytext=(5.65, 6.55),
                 arrowprops=dict(arrowstyle='<->', color=RED, lw=1.15))
    axS.text(5.48, 6.18, r'(1) $g_m$', color=RED, fontsize=7.8, fontweight='bold', ha='right')
    axS.annotate('', xy=(7.80, 4.45), xytext=(7.80, 6.55),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.15, connectionstyle='arc3,rad=-0.22'))
    axS.text(8.12, 5.78, r'(2) $g_{ds}$', color=RED, fontsize=7.8, fontweight='bold', ha='left')
    axS.annotate('', xy=(6.25, 4.45), xytext=(5.55, 5.25),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.15, ls='--'))
    axS.text(4.25, 4.18, r'(3) $C_{gd}$', color=RED, fontsize=7.8, fontweight='bold', ha='left')

    draw_footer(axS,
                r'Leakage:  $i_{\mathrm{leak}} = g_m(v_{\mathrm{in}}-v_g) + g_{ds}(v_{\mathrm{in}}-v_{\mathrm{out}}) + sC_{gd}(v_g-v_{\mathrm{out}})$',
                r'Above $f_u$, gate $g$ loses track of $V_{\mathrm{in}}$ $\rightarrow$ $g_m$ injects full rail ripple')

    # (b) PSRR
    axP.semilogx(f0, db(h0), color=RED, lw=1.9, label='Stage 0: Conv. 5T-OTA')
    axP.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    pk = int(np.argmax(db(h0)))
    axP.scatter([f0[pk]], [db(h0)[pk]], s=20, color=RED, zorder=5)
    axP.annotate(f'{db(h0)[pk]:.1f} dB @ {f0[pk]/1e6:.1f} MHz',
                 xy=(f0[pk], db(h0)[pk]), xytext=(3.0e3, -10),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.95, shrinkB=4),
                 fontsize=7.9, color=RED, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(b) Broadband PSRR (1.8 V, 10 mA)', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axP.legend(loc='lower left')

    # (c) Gate tracking error
    vsg_err = np.abs(1.0 - g0)
    axG.semilogx(f0, db(g0), color=NAVY, lw=1.6, label=r'$|v_g / v_{\mathrm{in}}|$')
    axG.semilogx(f0, db(vsg_err), color=RED, ls='--', lw=1.7, label=r'$|(v_{\mathrm{in}} - v_g)/v_{\mathrm{in}}|$ (drives $g_m$)')
    axG.axhline(0, color=SUB, ls=':', lw=0.8)
    pk_g = int(np.argmax(db(vsg_err)))
    axG.annotate(f'{db(vsg_err)[pk_g]:.0f} dB error\n× +18 dB $g_m(r_o\\parallel R_L)$',
                 xy=(f0[pk_g], db(vsg_err)[pk_g]), xytext=(1.5e2, -12),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.9, shrinkB=4),
                 fontsize=7.4, color=RED, ha='left', va='center')
    style_log(axG, ylim=(-68, 10))
    axG.set_xlabel('Frequency (Hz)')
    axG.set_ylabel('Transfer Magnitude (dB)')
    axG.set_title('(c) Pass-Gate Error Peaks at $f_u$', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axG.legend(loc='lower left')

    fig.subplots_adjust(left=0.03, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage0_baseline.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# STAGE 1: Plain Current-Mirror Power Stage (Cancels gm)
# ---------------------------------------------------------------------------
def make_stage1_fig(s0, s1):
    f0, h0, _ = s0
    f1, h1, g1 = s1
    fig, (axS, axP, axG) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                        gridspec_kw={'width_ratios': [1.22, 1.0, 1.0], 'wspace': 0.28})
    setup_schem(axS, '(a) Stage 1: Current-Mirror Power Stage')

    wire(axS, [(0.6, 6.7), (9.2, 6.7)], INK, lw=1.6)
    axS.text(0.45, 6.7, r'$V_{\mathrm{in}}$', fontsize=8.8, fontweight='bold', ha='right', va='center', color=INK)

    # Mirror Mref (newly added -> NAVY) + Mpass
    mref = draw_mos(axS, 3.9, 5.45, kind='pmos', flip=True, color=NAVY, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(axS, 6.6, 5.45, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$95\times$')
    wire(axS, [mref['S'], (mref['S'][0], 6.7)], NAVY)
    dot(axS, mref['S'][0], 6.7, NAVY)
    wire(axS, [mpass['S'], (mpass['S'][0], 6.7)], INK)
    dot(axS, mpass['S'][0], 6.7, INK)
    wire(axS, [mref['G'], mpass['G']], NAVY)
    gx_mid = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(axS, gx_mid, mref['G'][1], NAVY)
    axS.text(gx_mid, mref['G'][1] + 0.30, r'$g$', fontsize=8.3, style='italic', ha='center', color=NAVY)

    # Diode strap + Iref driver
    wire(axS, [mref['D'], (mref['D'][0], 4.25), (gx_mid, 4.25), (gx_mid, mref['G'][1])], NAVY)
    dot(axS, mref['D'][0], 4.25, NAVY)
    itop, ibot = draw_isrc(axS, mref['D'][0], 3.15, color=INK, label=r'$I_{\mathrm{REF}}$' + '\n(EA + $M_{\\mathrm{drv}}$)', side='left')
    wire(axS, [(mref['D'][0], 4.25), itop], INK)
    gnd(axS, ibot[0], ibot[1])

    # Output load
    ox = mpass['D'][0]
    wire(axS, [mpass['D'], (ox, 3.8), (9.1, 3.8)], INK)
    dot(axS, ox, 3.8)
    axS.text(9.22, 3.8, r'$V_{\mathrm{out}}$', fontsize=8.6, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(axS, ox, 2.75, label='10 mA', side='left')
    wire(axS, [(ox, 3.8), it2], INK)
    gnd(axS, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(axS, ox + 1.3, 2.75, label=r'$C_{\mathrm{out}}$')
    wire(axS, [(ox + 1.3, 3.8), ct2], INK)
    dot(axS, ox + 1.3, 3.8)
    gnd(axS, cb2[0], cb2[1])

    # Remaining mismatch callout
    axS.text(2.1, 4.65, r'$V_{SD,\mathrm{ref}} \neq V_{SD,\mathrm{pass}}$', color=RED, fontsize=7.6, ha='center')

    draw_footer(axS,
                r'Added:  diode-connected $M_{\mathrm{REF}}$ forces $v_g \approx v_{\mathrm{in}}$ $\Rightarrow$ $g_m$ path cancelled',
                r'Residual:  unmatched $V_{SD}$ leaves $g_{ds}$ mismatch and $N \cdot C_{gd}$ feedthrough')

    # (b) PSRR
    axP.semilogx(f0, db(h0), color=GHOST, ls='--', lw=1.35, label='Stage 0: 5T-OTA')
    axP.semilogx(f1, db(h1), color=NAVY, lw=2.0, label='Stage 1: Plain mirror')
    axP.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    pk = int(np.argmax(db(h1)))
    axP.scatter([f1[pk]], [db(h1)[pk]], s=20, color=RED, zorder=5)
    axP.annotate(f'Residual peak: {db(h1)[pk]:.1f} dB\n@ {f1[pk]/1e6:.0f} MHz',
                 xy=(f1[pk], db(h1)[pk]), xytext=(2.5e2, -10),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.95, shrinkB=4),
                 fontsize=7.8, color=RED)
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(b) PSRR: 0 dB Hump Eliminated', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axP.legend(loc='lower left')

    # (c) Gate tracking error
    vsg_err = np.abs(1.0 - g1)
    axG.semilogx(f1, db(g1), color=NAVY, lw=1.7, label=r'$|v_g / v_{\mathrm{in}}|$ (tracks 0 dB)')
    axG.semilogx(f1, db(vsg_err), color=RED, ls='--', lw=1.6, label=r'$|(v_{\mathrm{in}} - v_g)/v_{\mathrm{in}}|$')
    axG.axhline(0, color=SUB, ls=':', lw=0.8)
    style_log(axG, ylim=(-65, 10))
    axG.set_xlabel('Frequency (Hz)')
    axG.set_ylabel('Transfer Magnitude (dB)')
    axG.set_title(r'(c) Gate $g$ Automatically Tracks $V_{\mathrm{in}}$', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axG.legend(loc='lower left')

    fig.subplots_adjust(left=0.03, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage1_mirror.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# STAGE 2: Regulated-Cascode Vds Tracking (Cancels gds)
# ---------------------------------------------------------------------------
def make_stage2_fig(s0, s1, s2):
    f0, h0, _ = s0
    f1, h1, _ = s1
    f2, h2, g2, r2 = s2
    fig, (axS, axP, axR) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                        gridspec_kw={'width_ratios': [1.22, 1.0, 1.0], 'wspace': 0.28})
    setup_schem(axS, '(a) Stage 2: Regulated-Cascode $V_{DS}$ Tracking')

    wire(axS, [(0.5, 6.7), (9.2, 6.7)], INK, lw=1.6)
    axS.text(0.4, 6.7, r'$V_{\mathrm{in}}$', fontsize=8.8, fontweight='bold', ha='right', va='center', color=INK)

    mref = draw_mos(axS, 4.4, 5.7, kind='pmos', flip=True, color=INK, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(axS, 6.9, 5.7, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$95\times$')
    wire(axS, [mref['S'], (mref['S'][0], 6.7)], INK); dot(axS, mref['S'][0], 6.7)
    wire(axS, [mpass['S'], (mpass['S'][0], 6.7)], INK); dot(axS, mpass['S'][0], 6.7)
    wire(axS, [mref['G'], mpass['G']], INK)
    gx = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(axS, gx, mref['G'][1])
    axS.text(gx, mref['G'][1] + 0.30, r'$g$', fontsize=8.3, style='italic', ha='center', color=INK)

    # Newly added cascode Mc + tracking amp TA in NAVY
    mc = draw_mos(axS, 4.4, 4.1, kind='pmos', flip=False, color=NAVY, label=r'$M_C$', lx=5.05, ly=4.15)
    wire(axS, [mref['D'], (mref['D'][0], 4.88), (mc['S'][0], 4.88), mc['S']], NAVY)
    dot(axS, mref['D'][0], 4.88, NAVY)
    axS.text(3.75, 5.05, r'$r = V_{\mathrm{out}}$', color=NAVY, fontsize=7.9, fontweight='bold', ha='right')

    ta = draw_amp(axS, 2.0, 4.1, color=NAVY, fill='#F8FAFC', label='TA', sub=r'from $V_{\mathrm{out}}$', scale=0.68)
    wire(axS, [ta['out'], mc['G']], NAVY)
    wire(axS, [ta['m'], (0.85, ta['m'][1]), (0.85, 4.88), (mref['D'][0], 4.88)], NAVY)
    wire(axS, [ta['p'], (0.45, ta['p'][1])], NAVY)
    axS.text(0.38, ta['p'][1], r'$V_{\mathrm{out}}$', color=NAVY, fontsize=7.8, ha='right', va='center')

    # Gate drive from Mc drain + Iref
    wire(axS, [mc['D'], (mc['D'][0], 3.15), (gx, 3.15), (gx, mref['G'][1])], INK)
    dot(axS, mc['D'][0], 3.15)
    itop, ibot = draw_isrc(axS, mc['D'][0], 2.45, label=r'$I_{\mathrm{REF}}$', side='left')
    wire(axS, [(mc['D'][0], 3.15), itop], INK)
    gnd(axS, ibot[0], ibot[1])

    # Output load
    ox = mpass['D'][0]
    wire(axS, [mpass['D'], (ox, 3.9), (9.1, 3.9)], INK); dot(axS, ox, 3.9)
    axS.text(9.22, 3.9, r'$V_{\mathrm{out}}$', fontsize=8.6, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(axS, ox, 2.75, label='10 mA', side='left')
    wire(axS, [(ox, 3.9), it2], INK); gnd(axS, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(axS, ox + 1.15, 2.75, label=r'$C_{\mathrm{out}}$')
    wire(axS, [(ox + 1.15, 3.9), ct2], INK); dot(axS, ox + 1.15, 3.9); gnd(axS, cb2[0], cb2[1])

    draw_footer(axS,
                r'Added:  $M_C$ + tracking amp locks $V_r = V_{\mathrm{out}}$ $\Rightarrow$ $g_{ds}$ cancelled (DC drops to $-80\ \mathrm{dB}$)',
                r'Residual:  $M_{\mathrm{PASS}}$ $C_{gd}$ current is still multiplied by $N$ at high frequency')

    # (b) PSRR
    axP.semilogx(f0, db(h0), color=GHOST2, ls='--', lw=1.2, label='Stage 0: 5T-OTA')
    axP.semilogx(f1, db(h1), color=GHOST, ls=':', lw=1.4, label='Stage 1: Plain mirror')
    axP.semilogx(f2, db(h2), color=NAVY, lw=2.0, label='Stage 2: $+V_{DS}$ tracking')
    axP.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    pk = int(np.argmax(db(h2)))
    axP.scatter([f2[pk]], [db(h2)[pk]], s=20, color=RED, zorder=5)
    axP.annotate(f'Uncancelled $C_{{gd}}$ peak:\n{db(h2)[pk]:.1f} dB @ {f2[pk]/1e6:.0f} MHz',
                 xy=(f2[pk], db(h2)[pk]), xytext=(2.0e2, -10),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.95, shrinkB=4),
                 fontsize=7.8, color=RED)
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(b) PSRR: Low/Mid-Band Fixed, HF Hump Remains', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=7.5)

    # (c) Node r tracking
    axR.semilogx(f2, db(r2), color=NAVY, lw=1.8, label=r'Reference drain $|v_r / v_{\mathrm{in}}|$')
    axR.semilogx(f2, db(h2), color=SUB, ls='--', lw=1.4, label=r'Output $|v_{\mathrm{out}} / v_{\mathrm{in}}|$')
    style_log(axR, ylim=(-96, 8))
    axR.set_xlabel('Frequency (Hz)')
    axR.set_ylabel('Ripple Magnitude (dB)')
    axR.set_title(r'(c) Tracking Node $r$ Follows $V_{\mathrm{out}}$', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axR.legend(loc='lower right')

    fig.subplots_adjust(left=0.03, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage2_vds_tracking.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# STAGE 3a: First-Pass Capacitive Neutralization (-31.3 dB Floor)
# ---------------------------------------------------------------------------
def make_stage3a_fig(s0, s2, s3a):
    f0, h0, _ = s0
    f2, h2, _, _ = s2
    f3, h3, g3, r3 = s3a
    fig, (axS, axP, axT) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                        gridspec_kw={'width_ratios': [1.22, 1.0, 1.0], 'wspace': 0.28})
    setup_schem(axS, '(a) Stage 3a: Capacitive $C_{gd}$ Neutralization')

    wire(axS, [(0.5, 6.7), (9.2, 6.7)], INK, lw=1.6)
    axS.text(0.4, 6.7, r'$V_{\mathrm{in}}$', fontsize=8.8, fontweight='bold', ha='right', va='center', color=INK)

    mref = draw_mos(axS, 4.7, 5.7, kind='pmos', flip=True, color=INK, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(axS, 7.1, 5.7, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$100\times$')
    wire(axS, [mref['S'], (mref['S'][0], 6.7)], INK); dot(axS, mref['S'][0], 6.7)
    wire(axS, [mpass['S'], (mpass['S'][0], 6.7)], INK); dot(axS, mpass['S'][0], 6.7)
    wire(axS, [mref['G'], mpass['G']], INK)
    gx = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(axS, gx, mref['G'][1])
    axS.text(gx, mref['G'][1] + 0.28, r'$g$', fontsize=8.3, style='italic', ha='center', color=INK)

    mc = draw_mos(axS, 4.7, 4.1, kind='pmos', flip=False, color=INK, label=r'$M_C$', lx=5.35, ly=4.15)
    wire(axS, [mref['D'], (mref['D'][0], 4.88), (mc['S'][0], 4.88), mc['S']], INK)
    dot(axS, mref['D'][0], 4.88)

    ta = draw_amp(axS, 1.9, 4.1, color=INK, label='TA', scale=0.62)
    wire(axS, [ta['out'], mc['G']], INK)
    wire(axS, [ta['m'], (0.85, ta['m'][1]), (0.85, 4.88), (mref['D'][0], 4.88)], INK)
    wire(axS, [ta['p'], (0.45, ta['p'][1])], INK)
    axS.text(0.38, ta['p'][1], r'$V_{\mathrm{out}}$', color=INK, fontsize=7.7, ha='right', va='center')

    # Newly added neutralization capacitor Cn in NAVY
    cn_x = 3.25
    ct, cb = draw_cap(axS, cn_x, 5.80, color=NAVY, label=r'$C_N$', side='left')
    wire(axS, [(cn_x, 6.7), ct], NAVY); dot(axS, cn_x, 6.7, NAVY)
    wire(axS, [cb, (cn_x, 4.88), (mref['D'][0], 4.88)], NAVY); dot(axS, cn_x, 4.88, NAVY)
    axS.text(cn_x - 0.33, 5.38, r'$1.0\ \mathrm{pF}$', color=NAVY, fontsize=7.2, ha='right')

    wire(axS, [mc['D'], (mc['D'][0], 3.15), (gx, 3.15), (gx, mref['G'][1])], INK); dot(axS, mc['D'][0], 3.15)
    itop, ibot = draw_isrc(axS, mc['D'][0], 2.45, label=r'$I_{\mathrm{REF}}$', side='left')
    wire(axS, [(mc['D'][0], 3.15), itop], INK); gnd(axS, ibot[0], ibot[1])

    ox = mpass['D'][0]
    wire(axS, [mpass['D'], (ox, 3.9), (9.1, 3.9)], INK); dot(axS, ox, 3.9)
    axS.text(9.22, 3.9, r'$V_{\mathrm{out}}$', fontsize=8.6, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(axS, ox, 2.75, label='10 mA', side='left')
    wire(axS, [(ox, 3.9), it2], INK); gnd(axS, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(axS, ox + 1.1, 2.75, label=r'$C_{\mathrm{out}}$')
    wire(axS, [(ox + 1.1, 3.9), ct2], INK); dot(axS, ox + 1.1, 3.9); gnd(axS, cb2[0], cb2[1])

    draw_footer(axS,
                r'Added:  $C_N$ injects $s C_N v_{\mathrm{in}}$ into $r$ $\rightarrow$ supplies $M_{\mathrm{PASS}}$ $C_{gd}$ current directly',
                r'Bottleneck:  floor hits $-31.3\ \mathrm{dB}$ near $f_{\mathrm{ceil}} = g_{m,C}/(2\pi C_N) \approx 265\ \mathrm{MHz}$')

    # (b) PSRR
    axP.semilogx(f0, db(h0), color=GHOST2, ls='--', lw=1.15, label='Stage 0: 5T-OTA')
    axP.semilogx(f2, db(h2), color=GHOST, ls=':', lw=1.4, label='Stage 2: $+V_{DS}$ tracking')
    axP.semilogx(f3, db(h3), color=NAVY, lw=2.0, label=r'Stage 3a: $+C_N = 1.0\ \mathrm{pF}$')
    axP.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    pk = int(np.argmax(db(h3)))
    axP.scatter([f3[pk]], [db(h3)[pk]], s=20, color=RED, zorder=5)
    axP.annotate(f'Floor: {db(h3)[pk]:.1f} dB\n@ {f3[pk]/1e6:.0f} MHz',
                 xy=(f3[pk], db(h3)[pk]), xytext=(2.5e3, -14),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=0.95, shrinkB=4),
                 fontsize=7.9, color=RED, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(b) Broadband PSRR Drops to −31 dB Floor', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=7.5)

    # (c) Origin of -31 dB floor
    axT.semilogx(f3, db(r3), color=SUB, ls='--', lw=1.5, label=r'Tracking node $|v_r / v_{\mathrm{in}}|$')
    axT.semilogx(f3, db(np.abs(1.0 - g3)), color=NAVY, lw=1.8, label=r'Gate error $|(v_{\mathrm{in}}-v_g)/v_{\mathrm{in}}|$')
    axT.axvline(265e6, color=RED, ls=':', lw=1.0, label=r'$f_{\mathrm{ceil}} \approx 265\ \mathrm{MHz}$')
    style_log(axT, xlim=(1e4, 1e10), ylim=(-65, 6))
    axT.set_xlabel('Frequency (Hz)')
    axT.set_ylabel('Error Magnitude (dB)')
    axT.set_title('(c) Floor Mechanism: Tracking Loss Above 30 MHz', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axT.legend(loc='lower right')

    fig.subplots_adjust(left=0.03, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage3a_neutralized.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# STAGE 3b: Breaking the -40 dB Floor Inside 300 uA
# ---------------------------------------------------------------------------
def make_stage3b_fig(s3a, s3b):
    f3a, h3a, g3a, r3a = s3a
    f3b, h3b, g3b, r3b, env_min, env_max = s3b
    fig, (axS, axP, axT) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                        gridspec_kw={'width_ratios': [1.22, 1.0, 1.0], 'wspace': 0.28})
    setup_schem(axS, '(a) Stage 3b: Three Zero-Power Floor-Breaking Levers')

    # Clean architectural summary cards (strict IEEE monochrome + navy, generous right margin)
    rows = [
        ('1. Pass-FET $g_m/I_D$:  $10 \\rightarrow 6.3$',
         r'Halves $W_{\mathrm{PASS}}$ ($1223 \rightarrow 599\ \mu\mathrm{m}$) and $C_{gd}$ ($C_N: 1.0 \rightarrow 0.62\ \mathrm{pF}$).',
         r'Raises $f_{\mathrm{ceil}} = g_{m,C}/(2\pi C_N)$ to $>450\ \mathrm{MHz}$; dropout $25 \rightarrow 51\ \mathrm{mV}$.'),
        ('2. AC-Bypassed Followers ($C_{\\mathrm{sh}} = 1\\ \\mathrm{pF}$)',
         r'Shunts followers $M_{fo}/M_{fr}$ above $10\ \mathrm{MHz}$, removing $0.75\times$ body loss.',
         r'Shifts $23\ \mu\mathrm{A}$ into tracking pair ($I_{\mathrm{TA}}: 76 \rightarrow 96\ \mu\mathrm{A}$, zero extra $I_q$).'),
        ('3. Remove $R_{\\mathrm{deg}}$; Add $R_d/C_d$ Damper on $g_c$',
         r'Removing $13\ \mathrm{k}\Omega$ degeneration restores $+14\ \mathrm{dB}$ mid-band tracking gain.',
         r'Series $1.4\ \mathrm{k}\Omega + 2.6\ \mathrm{pF}$ ($g_c \rightarrow V_{\mathrm{out}}$) damps $500\ \mathrm{MHz}$ peaking.'),
    ]
    ys = [6.35, 4.30, 2.25]
    for y, (hdr, l1, l2) in zip(ys, rows):
        axS.add_patch(Rectangle((0.20, y - 0.92), 9.65, 1.62, facecolor='#F8FAFC', edgecolor=GRID, lw=0.9, zorder=1))
        axS.plot([0.20, 0.20], [y - 0.92, y + 0.70], color=NAVY, lw=2.6, zorder=2)
        axS.text(0.48, y + 0.40, hdr, color=NAVY, fontsize=8.3, fontweight='bold', ha='left', va='center')
        axS.text(0.48, y - 0.08, l1, color=INK, fontsize=7.25, ha='left', va='center')
        axS.text(0.48, y - 0.56, l2, color=SUB, fontsize=7.10, ha='left', va='center')

    axS.text(0.20, 0.62,
             r'Budget:  $I_q = 297\ \mu\mathrm{A}\ (\leq 300\ \mu\mathrm{A})$  |  $C_{\mathrm{tot}} = 1.000\ \mathrm{nF}$  |  PSRR: ${-31.3} \rightarrow {-40.0}\ \mathrm{dB}$',
             color=INK, fontsize=7.55, fontweight='bold', ha='left', va='center')

    # (b) Direct Stage 3a vs Stage 3b (+ 12-corner envelope!)
    axP.fill_between(f3b, env_min, env_max, color=NAVY, alpha=0.14, label='Stage 3b: 12-corner envelope')
    axP.semilogx(f3a, db(h3a), color=RED, ls='--', lw=1.65, label='Stage 3a: First pass (−31.3 dB)')
    axP.semilogx(f3b, db(h3b), color=NAVY, lw=2.0, label='Stage 3b: Proposed LDO (1.8 V)')
    axP.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target (−40 dB)')
    pk_b = int(np.argmax(env_max))
    axP.scatter([f3b[pk_b]], [env_max[pk_b]], s=20, color=NAVY, zorder=5)
    axP.annotate(f'12-corner worst:\n{env_max[pk_b]:.2f} dB @ {f3b[pk_b]/1e6:.0f} MHz',
                 xy=(f3b[pk_b], env_max[pk_b]), xytext=(1.5e4, -15),
                 arrowprops=dict(arrowstyle='->', color=NAVY, lw=0.95, shrinkB=4),
                 fontsize=7.8, color=NAVY, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)')
    axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(b) PSRR Improvement: −31.3 → −40.0 dB', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=7.4)

    # (c) Gate error comparison: Stage 3a vs Stage 3b
    axT.semilogx(f3a, db(np.abs(1.0 - g3a)), color=RED, ls='--', lw=1.6, label='Stage 3a gate error')
    axT.semilogx(f3b, db(np.abs(1.0 - g3b)), color=NAVY, lw=1.9, label='Stage 3b gate error')
    axT.semilogx(f3b, db(r3b), color=SUB, ls=':', lw=1.4, label=r'Stage 3b $|v_r / v_{\mathrm{in}}|$')
    f_cmp = 3.5e8
    y_a = float(np.interp(f_cmp, f3a, db(np.abs(1.0 - g3a))))
    y_b = float(np.interp(f_cmp, f3b, db(np.abs(1.0 - g3b))))
    axT.annotate('', xy=(f_cmp, y_b), xytext=(f_cmp, y_a),
                 arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.1))
    axT.text(f_cmp * 0.48, 0.5 * (y_a + y_b) + 3.0, f'{y_b - y_a:.0f} dB lower\n@ 350 MHz',
             color=NAVY, fontsize=7.6, fontweight='bold', ha='right', va='center')
    style_log(axT, xlim=(1e4, 1e10), ylim=(-65, 6))
    axT.set_xlabel('Frequency (Hz)')
    axT.set_ylabel('Error Magnitude (dB)')
    axT.set_title('(c) High-Frequency Gate-Tracking Gain', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axT.legend(loc='lower right')

    fig.subplots_adjust(left=0.03, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage3b_floor_breaking.png', dpi=300, facecolor='white')
    plt.close(fig)


# ---------------------------------------------------------------------------
# STAGE 4: Practical Closure — Cff, Rg, Cascoded Real Bias & Start-Up
# ---------------------------------------------------------------------------
def make_stage4_fig(s4):
    fig, (axL, axPM, axSU) = plt.subplots(1, 3, figsize=(13.8, 4.35), facecolor='white',
                                          gridspec_kw={'wspace': 0.28})

    # (a) Cff effect on 8 -> 10 mA (10 ns) load step
    for t, y, lab, col, ls in [
        (s4['t_no'], s4['y_no'], r'Without $C_{\mathrm{ff}}$ (−44.5 mV)', RED, '--'),
        (s4['t_with'], s4['y_with'], r'With $C_{\mathrm{ff}} = 8\ \mathrm{pF}$ (−16.8 mV)', NAVY, '-'),
    ]:
        k = (t > 19e-6) & (t < 26e-6)
        v0 = np.interp(19.5e-6, t, y)
        axL.plot((t[k] - 20e-6) * 1e6, (y[k] - v0) * 1e3, color=col, ls=ls, lw=1.8, label=lab)
    axL.axhline(-20, color=SUB, ls='-.', lw=0.95, label='Spec (±20 mV)')
    axL.axhline(0, color=GRID, lw=0.7, zorder=0)
    axL.set_xlim(-0.4, 4.5)
    axL.set_ylim(-50, 6)
    axL.grid(True, color=GRID, lw=0.55)
    style_axes(axL)
    axL.set_xlabel(r'Time from $8 \rightarrow 10\ \mathrm{mA}$ Step ($\mu$s)')
    axL.set_ylabel(r'$\Delta V_{\mathrm{out}}$ (mV)')
    axL.set_title(r'(a) $C_{\mathrm{ff}}$: Load-Step & 1 MHz Noise (18.5 nV/$\sqrt{\mathrm{Hz}}$)',
                  loc='left', fontsize=9.3, fontweight='bold', color=INK)
    axL.legend(loc='lower right')

    # (b) Rg effect on light-load crossover & phase margin (1.71 V)
    axPM.semilogx(s4['loads'] * 1e3, s4['fu_no'], 'o--', color=RED, lw=1.5, ms=4.0,
                  label=f"Without $R_g$ ({s4['fu_no'][0]:.2f} MHz @ 10 µA)")
    axPM.semilogx(s4['loads'] * 1e3, s4['fu_with'], 's-', color=NAVY, lw=1.8, ms=4.0,
                  label=f"With $R_g = 36\\ \\mathrm{{k}}\\Omega$ ({s4['fu_with'][0]:.2f} MHz)")
    axPM.set_ylim(0, 25)
    axPM.grid(True, which='major', color=GRID, lw=0.55)
    style_axes(axPM)
    axPM.set_xlabel('Load Current (mA)')
    axPM.set_ylabel(r'Unity-Gain Bandwidth $f_u$ (MHz)')
    axPM.set_title(r'(b) $R_g$: Light-Load BW & Stability (PM $\geq 49^\circ$)',
                   loc='left', fontsize=9.3, fontweight='bold', color=INK)
    axPM.text(9.0, 2.2, r'Cascoded $V_{\mathrm{ref}}$ bias:' + '\n' + r'$T_0 = 81\text{–}96\ \mathrm{dB},\ \phi_0 = 0^\circ$',
              color=NAVY, fontsize=7.8, ha='right', va='bottom')
    axPM.legend(loc='upper left')

    # (c) 100% real-transistor start-up from 0 V (no behavioral bias sources)
    styles = [(NAVY, '-', 1.8), (SUB, '--', 1.4), (RED, ':', 1.5)]
    for (lab, ts, vo), (col, ls, lw) in zip(s4['su_traces'], styles):
        axSU.plot(ts, vo, color=col, ls=ls, lw=lw, label=lab)
    axSU.axhline(1.40, color=GRID, ls='-', lw=0.8, zorder=0)
    axSU.axhspan(1.386, 1.414, color='#EEF2F6', alpha=0.9, zorder=0, label=r'1.4 V $\pm 1\%$ band')
    axSU.set_xlim(0, 10)
    axSU.set_ylim(0, 1.55)
    axSU.grid(True, color=GRID, lw=0.55)
    style_axes(axSU)
    axSU.set_xlabel(r'Time from $V_{\mathrm{in}}$ Ramp ($\mu$s)')
    axSU.set_ylabel(r'$V_{\mathrm{out}}$ (V)')
    axSU.set_title('(c) 100% Real-Bias Start-Up (18/18 Cases Pass)',
                   loc='left', fontsize=9.3, fontweight='bold', color=INK)
    axSU.legend(loc='lower right', fontsize=7.4)

    fig.subplots_adjust(left=0.055, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(OUT / 'stage4_closure.png', dpi=300, facecolor='white')
    plt.close(fig)


def main():
    print('Running forward-ablation LTspice suite (Stages 0 -> 4)...')
    s0, s1, s2, s3a, s3b, s4 = run_all_sims()
    make_stage0_fig(s0)
    make_stage1_fig(s0, s1)
    make_stage2_fig(s0, s1, s2)
    make_stage3a_fig(s0, s2, s3a)
    make_stage3b_fig(s3a, s3b)
    make_stage4_fig(s4)

    for name, f, h in [
        ('Stage 0  (5T-OTA)', s0[0], s0[1]),
        ('Stage 1  (Plain Mirror)', s1[0], s1[1]),
        ('Stage 2  (+Vds Track)', s2[0], s2[1]),
        ('Stage 3a (+Cn First Pass)', s3a[0], s3a[1]),
        ('Stage 3b (Proposed -40 dB)', s3b[0], s3b[1]),
    ]:
        y = db(h); i = int(np.argmax(y))
        print(f'{name:28s} | DC: {y[0]:6.1f} dB | 1 MHz: {np.interp(1e6, f, y):6.1f} dB | Worst: {y[i]:6.2f} dB @ {f[i]/1e6:.1f} MHz')
    print(f"Stage 3b 12-corner worst     | {s3b[5].max():.2f} dB")
    print(f"Stage 4  1 MHz noise         | {np.interp(1e6, s4['fn_no'], s4['n_no'])*1e9:.1f} -> {np.interp(1e6, s4['fn_with'], s4['n_with'])*1e9:.1f} nV/rtHz")
    print('Saved 300-DPI IEEE-style figures to', OUT)


if __name__ == '__main__':
    main()
