"""Generate wide-format, 1-idea-per-slide ISSCC/IEEE 300-DPI figures in ablation/journey/
for a 20-slide visual-first storytelling presentation (17 core journey slides + 3 backups).

Each architectural stage gets TWO dedicated breathing visuals:
  (1) A large, uncluttered circuit-intuition schematic (never spoiling the simulation result)
  (2) A large, publication-grade LTspice result + diagnostic plot (exposing the next wall)
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Polygon, Rectangle, Circle
from matplotlib.ticker import LogLocator, MultipleLocator

from spice import ROOT, run, db
from design import D
import conventional, ncm, startup
from ablation import (
    INK, SUB, GHOST, GHOST2, GRID, NAVY, RED, TINT,
    style_axes, style_log, run_all_sims,
    wire, dot, gnd, draw_mos, draw_cap, draw_res, draw_isrc, draw_amp,
)

JOUT = ROOT / 'ablation' / 'journey'
JOUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['STIXGeneral', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 10.2,
    'axes.edgecolor': INK,
    'axes.linewidth': 0.85,
    'axes.labelcolor': INK,
    'axes.labelsize': 10.8,
    'axes.titlesize': 11.2,
    'xtick.color': INK,
    'ytick.color': INK,
    'xtick.labelsize': 9.4,
    'ytick.labelsize': 9.4,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.top': True,
    'ytick.right': True,
    'legend.fontsize': 9.0,
    'legend.frameon': True,
    'legend.facecolor': 'white',
    'legend.edgecolor': '#CCCCCC',
    'legend.framealpha': 0.95,
})


def setup_wide_schem(ax):
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 6.2)
    ax.set_aspect('equal')
    ax.axis('off')


def draw_note_col(ax, x0, y_top, heading, bullets, accent=INK):
    """Right-hand plain academic notes column beside a schematic (no colored pitch-deck bars)."""
    ax.plot([x0 - 0.35, x0 - 0.35], [0.55, 5.75], color='#CCCCCC', lw=0.75)
    ax.text(x0, y_top, heading, color=INK, fontsize=11.0, fontweight='bold', ha='left', va='top')
    y = y_top - 0.54
    for idx, (title, desc) in enumerate(bullets, start=1):
        ax.text(x0, y + 0.02, f'{idx}. {title}', color=INK, fontsize=9.8, fontweight='bold', ha='left', va='top')
        ax.text(x0 + 0.28, y - 0.32, desc, color=SUB, fontsize=8.9, ha='left', va='top')
        y -= 1.20


# =============================================================================
# SLIDE 2: Motivation (a) — System Architecture + The 1-500 MHz Blind Spot
# =============================================================================
def fig02_system_blindspot(fc, hc, fn, hn):
    fig = plt.figure(figsize=(12.4, 4.95), facecolor='white')
    gs = GridSpec(1, 2, width_ratios=[1.0, 1.25], wspace=0.22, left=0.03, right=0.985, top=0.91, bottom=0.13)

    # Left: clean SerDes TX PLL power-delivery diagram + explicit upfront assumptions
    ax = fig.add_subplot(gs[0])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)
    ax.axis('off')
    ax.text(0.0, 6.25, '(a) SerDes TX Power-Delivery Problem', color=INK, fontsize=10.8, fontweight='bold', va='top')

    y_rail = 5.35
    ax.plot([0.2, 9.8], [y_rail, y_rail], color=INK, lw=1.7)
    ax.text(0.2, y_rail + 0.16, r'Shared $V_{\mathrm{in}} = 1.8\ \mathrm{V} \pm 5\%$', color=INK, fontsize=9.2, va='bottom')
    tx = np.linspace(2.3, 3.65, 90)
    ax.plot(tx, y_rail + 0.09*np.sin(2*np.pi*3*(tx-2.3)) + 0.05*np.sin(2*np.pi*11*(tx-2.3)), color=RED, lw=1.1)
    ax.text(4.8, y_rail + 0.16, r'Buck + digital ripple $v_{\mathrm{in}}(f)$', color=RED, fontsize=8.8, va='bottom')

    def blk(x, y, w, h, t, s, ec=INK, fill='white', tc=INK, lw=1.1):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=ec, lw=lw, zorder=3))
        ax.text(x+w/2, y+h*0.64, t, color=tc, fontsize=9.2, fontweight='bold', ha='center', va='center', zorder=4)
        ax.text(x+w/2, y+h*0.26, s, color=SUB, fontsize=8.1, ha='center', va='center', zorder=4)

    blk(0.25, 3.35, 2.3, 1.18, 'Digital / I/O', 'Switching noise')
    ax.annotate('', xy=(1.40, y_rail - 0.05), xytext=(1.40, 4.53),
                arrowprops=dict(arrowstyle='-|>', color=RED, lw=1.25, mutation_scale=10))
    ax.plot([4.45, 4.45], [y_rail, 4.53], color=INK, lw=1.1)
    ax.scatter([4.45], [y_rail], s=18, color=INK, zorder=5)
    blk(3.25, 3.35, 2.4, 1.18, 'On-Chip LDO', r'1.4 V, $\leq 1\ \mathrm{nF}$', ec=INK, fill='white', tc=INK, lw=1.5)
    ax.plot([5.65, 7.25], [3.94, 3.94], color=NAVY, lw=1.35)
    ax.annotate('', xy=(7.30, 3.94), xytext=(6.85, 3.94),
                arrowprops=dict(arrowstyle='-|>', color=NAVY, lw=1.35, mutation_scale=10))
    ax.text(6.45, 4.12, r'$V_{\mathrm{out}} = 1.4\ \mathrm{V}$', color=NAVY, fontsize=8.8, ha='center', va='bottom')
    ax.scatter([6.45], [3.94], s=15, color=NAVY, zorder=5)
    draw_cap(ax, 6.45, 3.30, color=INK, label=r'$C_{\mathrm{out}}$')
    ax.plot([6.45, 6.45], [3.94, 3.75], color=INK, lw=1.1)
    gnd(ax, 6.45, 2.85, INK)
    blk(7.30, 3.35, 2.45, 1.18, 'TX PLL VCO', r'8–10 mA load')

    ax.plot([0.2, 9.8], [2.15, 2.15], color=GRID, lw=0.9)
    ax.text(0.2, 1.72,
            r'VCO spur physics:   $\mathrm{Spur}(f_m) = 20\log_{10}\!\left(\dfrac{K_{\mathrm{VDD}}\, v_{\mathrm{out}}(f_m)}{2 f_m}\right)$',
            color=INK, fontsize=9.2, va='center')
    ax.text(0.2, 0.92,
            r'• Assumption 1 (Headroom): $1.71 - 1.40 = 310\ \mathrm{mV}$ $\rightarrow$ single PMOS pass stage (no series isolator)',
            color=SUB, fontsize=8.4, va='center')
    ax.text(0.2, 0.34,
            r'• Assumption 2 (On-chip cap): $C_{\mathrm{tot}} \leq 1\ \mathrm{nF}$ $\rightarrow$ passive RC cannot filter 1–100 MHz; must cancel',
            color=SUB, fontsize=8.4, va='center')

    # Right: Hero PSRR blind-spot plot
    ax2 = fig.add_subplot(gs[1])
    ax2.axvspan(1e6, 5e8, color=TINT, alpha=0.85, zorder=0)
    ax2.axvline(1e6, color='#D1D5DB', ls=':', lw=1.0)
    ax2.axvline(5e8, color='#D1D5DB', ls=':', lw=1.0)
    ax2.semilogx(fc, db(hc), color=RED, ls='--', lw=2.0, label='Conventional 5T-OTA LDO (1.0 nF)')
    ax2.semilogx(fn, db(hn), color=NAVY, lw=2.3, label='Proposed LDO (1.0 nF, 297 µA)')
    ax2.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target specification (−40 dB)')

    ax2.text(3.2e3, 4.2, 'PLL loop tracks\nlow-freq drift', color=SUB, fontsize=8.8, ha='center', va='center')
    ax2.text(2.2e7, 4.2, 'Uncorrected VCO jitter band\n(1 MHz – 500 MHz)', color=RED, fontsize=9.0, fontweight='bold', ha='center', va='center')
    ax2.text(2.3e9, 4.2, r'$C_{\mathrm{out}}$ shunts', color=SUB, fontsize=8.8, ha='center', va='center')

    pk = int(np.argmax(db(hc)))
    y_ncm = float(np.interp(fc[pk], fn, db(hn)))
    ax2.annotate('0 dB peaking\n(loop gain rolls off)', xy=(fc[pk], db(hc)[pk]), xytext=(2.5e3, -15),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.0, shrinkB=4), fontsize=8.8, color=RED)
    ax2.annotate('', xy=(fc[pk], y_ncm + 1.2), xytext=(fc[pk], db(hc)[pk] - 1.2),
                 arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.3))
    ax2.text(fc[pk]*0.72, -37.5, f'−{db(hc)[pk]-y_ncm:.0f} dB\nsuppression', color=NAVY, fontsize=9.0, fontweight='bold', ha='right', va='center')

    style_log(ax2, xlim=(10, 1e10), ylim=(-100, 10))
    ax2.set_xlabel('Supply Ripple Frequency (Hz)')
    ax2.set_ylabel(r'PSRR = $|V_{\mathrm{out}} / V_{\mathrm{in}}|$ (dB)')
    ax2.set_title('(b) Broadband PSRR Across the PLL Uncorrected Band', loc='left', fontsize=10.8, fontweight='bold', color=INK)
    ax2.legend(loc='lower left')

    fig.savefig(JOUT / '02_system_blindspot.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 3: Motivation (b) — Full-Width LTspice Time-Domain Proof
# =============================================================================
def fig03_transient_proof():
    vin_expr = "1.8 + 0.035*sin(2*pi*3.5Meg*time) + 0.035*sin(2*pi*50Meg*time)"
    rc = run('j_tc', conventional.netlist(1.8, 10e-3).replace("Vin vin 0 1.8 AC 1", f"Bvin vin 0 V={vin_expr}") + '.tran 0 1.2u 0.4u 0.5n\n')[0]
    rn = run('j_tn', ncm.netlist(1.8, 10e-3, ac=False).replace("Vin vin 0 1.8", f"Bvin vin 0 V={vin_expr}") + ncm._seed(1.8, 10e-3) + '\n.tran 0 1.2u 0.4u 0.5n\n')[0]

    tc = rc['time'].real * 1e9; vin_c = (rc['v(vin)'].real - 1.8) * 1e3; vout_c = (rc['v(out)'].real - np.mean(rc['v(out)'].real)) * 1e3
    tn = rn['time'].real * 1e9; vout_n = (rn['v(out)'].real - np.mean(rn['v(out)'].real)) * 1e3
    vpp_in, vpp_c, vpp_n = np.ptp(vin_c), np.ptp(vout_c), np.ptp(vout_n)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.2, 4.9), facecolor='white', sharex=True, gridspec_kw={'hspace': 0.22})
    ax1.plot(tc, vin_c, color='#4B5563', lw=1.3)
    ax1.axhline(0, color=GRID, lw=0.7, zorder=0)
    ax1.set_ylim(-85, 85); ax1.set_yticks([-70, 0, 70])
    ax1.set_ylabel(r'Noisy Rail $\Delta V_{\mathrm{in}}$ (mV)')
    ax1.grid(True, axis='x', color=GRID, lw=0.55); style_axes(ax1)
    ax1.set_title(f'(a) Injected Shared-Rail Ripple: 3.5 MHz + 50 MHz ({vpp_in:.0f} mVpp Combined)', loc='left', fontsize=10.5, fontweight='bold', color=INK)

    ax2.plot(tc, vout_c, color=RED, ls='--', lw=1.8, label=f'Conventional 5T-OTA LDO:  {vpp_c:.1f} mVpp  (39% of rail ripple passes to VCO)')
    ax2.plot(tn, vout_n, color=NAVY, lw=2.3, label=f'Proposed Cgd-Neutralized Mirror LDO:  {vpp_n:.2f} mVpp  ({vpp_c/vpp_n:.0f}× quieter on identical scale)')
    ax2.axhline(0, color=GRID, lw=0.7, zorder=0)
    ax2.set_xlim(0, 400); ax2.set_ylim(-85, 85); ax2.set_yticks([-70, 0, 70])
    ax2.set_xlabel('Time (ns)  —  Identical Vertical Voltage Scale (±70 mV)')
    ax2.set_ylabel(r'VCO Supply $\Delta V_{\mathrm{out}}$ (mV)')
    ax2.grid(True, axis='x', color=GRID, lw=0.55); style_axes(ax2)
    ax2.set_title('(b) Resulting VCO Supply Ripple (LTspice Transient, 1.8 V → 1.4 V, 10 mA)', loc='left', fontsize=10.5, fontweight='bold', color=INK)
    ax2.legend(loc='upper right')

    fig.subplots_adjust(left=0.075, right=0.985, top=0.92, bottom=0.12)
    fig.savefig(JOUT / '03_transient_proof.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 4 & 5: Stage 0 — (4) Giant Schematic Intuition  |  (5) SPICE Result
# =============================================================================
def fig04_stage0_schem():
    fig, ax = plt.subplots(figsize=(12.4, 4.95), facecolor='white')
    setup_wide_schem(ax)

    wire(ax, [(0.6, 5.45), (8.4, 5.45)], INK, lw=1.8)
    ax.text(0.45, 5.45, r'$V_{\mathrm{in}}$', fontsize=10.5, fontweight='bold', ha='right', va='center', color=INK)

    ea = draw_amp(ax, 2.35, 3.65, color=INK, label='EA', sub='5T-OTA', scale=0.78)
    mp = draw_mos(ax, 5.65, 4.25, kind='pmos', color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$g_m/I_D = 10$')
    wire(ax, [mp['S'], (mp['S'][0], 5.45)], INK); dot(ax, mp['S'][0], 5.45)
    wire(ax, [ea['out'], (mp['G'][0], ea['out'][1]), mp['G']], INK)
    ax.text(4.15, 3.88, r'gate $g$', fontsize=9.2, style='italic', color=INK)

    ox = mp['D'][0]
    wire(ax, [mp['D'], (ox, 2.75), (8.3, 2.75)], INK); dot(ax, ox, 2.75)
    ax.text(8.45, 2.75, r'$V_{\mathrm{out}}$', fontsize=10.2, fontweight='bold', ha='left', va='center', color=INK)
    it, ib = draw_isrc(ax, ox, 1.85, label='10 mA', side='left')
    wire(ax, [(ox, 2.75), it], INK); gnd(ax, ib[0], ib[1])
    ct, cb = draw_cap(ax, ox + 1.25, 1.85, label=r'$C_{\mathrm{out}}$')
    wire(ax, [(ox + 1.25, 2.75), ct], INK); dot(ax, ox + 1.25, 2.75); gnd(ax, cb[0], cb[1])

    wire(ax, [ea['p'], (1.05, ea['p'][1])], INK)
    ax.text(0.92, ea['p'][1], r'$V_{\mathrm{ref}}$', fontsize=9.2, ha='right', va='center', color=INK)
    wire(ax, [ea['m'], (1.05, ea['m'][1]), (1.05, 1.15), (ox, 1.15)], SUB, ls='--', lw=1.05)
    ax.text(2.4, 1.38, 'Resistive divider feedback', fontsize=8.2, color=SUB)

    # 3 crisp red leakage arrows
    ax.annotate('', xy=(5.12, 4.40), xytext=(5.12, 5.30), arrowprops=dict(arrowstyle='<->', color=RED, lw=1.4))
    ax.text(4.92, 4.92, r'(1) $g_m(v_{\mathrm{in}} - v_g)$', color=RED, fontsize=8.8, fontweight='bold', ha='right')
    ax.annotate('', xy=(7.35, 3.20), xytext=(7.35, 5.30), arrowprops=dict(arrowstyle='->', color=RED, lw=1.4, connectionstyle='arc3,rad=-0.22'))
    ax.text(7.65, 4.60, r'(2) $g_{ds}(v_{\mathrm{in}} - v_{\mathrm{out}})$', color=RED, fontsize=8.8, fontweight='bold', ha='left')
    ax.annotate('', xy=(5.70, 3.25), xytext=(5.00, 4.02), arrowprops=dict(arrowstyle='->', color=RED, lw=1.35, ls='--'))
    ax.text(3.35, 3.05, r'(3) $sC_{gd}(v_g - v_{\mathrm{out}})$', color=RED, fontsize=8.8, fontweight='bold', ha='left')

    ax.text(0.6, 0.35, r'Total pass-FET ripple current:   $i_{\mathrm{leak}} = g_m(v_{\mathrm{in}}-v_g) + g_{ds}(v_{\mathrm{in}}-v_{\mathrm{out}}) + sC_{gd}(v_g-v_{\mathrm{out}})$',
            color=INK, fontsize=9.2, fontweight='bold')

    draw_note_col(ax, 9.75, 5.55, 'Why Voltage-Mode Fails', [
        ('1. The gm Leak (Biggest)', 'Below fu, the OTA moves gate g with Vin.\nNear fu, loop gain drops and vsg opens up.'),
        ('2. The gds Leak', 'Finite channel-length modulation leaks\nvin / ro directly to Vout (180 nm Lmin).'),
        ('3. The Cgd Leak', 'Even if vg tracks Vin, gate-drain cap\ninjects s·Cgd·vin straight into Vout.'),
        ('Design Roadmap', 'Kill (1), (2), and (3) one by one inside\nthe power stage — not by brute-force cap.'),
    ], accent=RED)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.savefig(JOUT / '04_stage0_schem.png', dpi=300, facecolor='white')
    plt.close(fig)


def fig05_stage0_plots(s0):
    f0, h0, g0 = s0
    fig, (axP, axG) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})
    axP.semilogx(f0, db(h0), color=RED, lw=2.2, label='Stage 0: Conventional 5T-OTA')
    axP.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target specification (−40 dB)')
    pk = int(np.argmax(db(h0)))
    axP.scatter([f0[pk]], [db(h0)[pk]], s=26, color=RED, zorder=5)
    axP.annotate(f'0.0 dB peak @ {f0[pk]/1e6:.1f} MHz\n(100% of rail ripple passes)',
                 xy=(f0[pk], db(h0)[pk]), xytext=(2.0e2, -12),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.1, shrinkB=5), fontsize=9.0, color=RED, fontweight='bold')
    style_log(axP, ylim=(-96, 8))
    axP.set_xlabel('Frequency (Hz)'); axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(a) Simulated Broadband PSRR (1.8 V, 10 mA)', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axP.legend(loc='lower left')

    vsg_err = np.abs(1.0 - g0)
    axG.semilogx(f0, db(g0), color=NAVY, lw=1.9, label=r'Gate transfer $|v_g / v_{\mathrm{in}}|$')
    axG.semilogx(f0, db(vsg_err), color=RED, ls='--', lw=2.0, label=r'Gate-source error $|(v_{\mathrm{in}}-v_g)/v_{\mathrm{in}}|$ (drives $g_m$)')
    axG.axhline(0, color=SUB, ls=':', lw=0.85)
    pk_g = int(np.argmax(db(vsg_err)))
    axG.annotate(f'−18 dB gate error at $f_u$\n× +18 dB $g_m(r_o\\parallel R_L)$  =  0 dB PSRR',
                 xy=(f0[pk_g], db(vsg_err)[pk_g]), xytext=(6.0e1, -11),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.05, shrinkB=5), fontsize=8.8, color=RED, fontweight='bold')
    style_log(axG, ylim=(-68, 10))
    axG.set_xlabel('Frequency (Hz)'); axG.set_ylabel('Transfer Magnitude (dB)')
    axG.set_title('(b) Root Cause: Gate-Source Error Multiplied by $M_{\\mathrm{PASS}}$ Gain', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axG.legend(loc='lower left')

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '05_stage0_plots.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 6 & 7: Stage 1 — (6) Current-Mirror Schematic  |  (7) SPICE Result
# =============================================================================
def fig06_stage1_schem():
    fig, ax = plt.subplots(figsize=(12.4, 4.95), facecolor='white')
    setup_wide_schem(ax)

    wire(ax, [(0.6, 5.45), (8.6, 5.45)], INK, lw=1.8)
    ax.text(0.45, 5.45, r'$V_{\mathrm{in}}$', fontsize=10.5, fontweight='bold', ha='right', va='center', color=INK)

    mref = draw_mos(ax, 3.6, 4.25, kind='pmos', flip=True, color=NAVY, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(ax, 6.2, 4.25, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$95\times$')
    wire(ax, [mref['S'], (mref['S'][0], 5.45)], NAVY); dot(ax, mref['S'][0], 5.45, NAVY)
    wire(ax, [mpass['S'], (mpass['S'][0], 5.45)], INK); dot(ax, mpass['S'][0], 5.45)
    wire(ax, [mref['G'], mpass['G']], NAVY)
    gx = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(ax, gx, mref['G'][1], NAVY)
    ax.text(gx, mref['G'][1] + 0.30, r'$g$ (rides $V_{\mathrm{in}}$ 1:1)', fontsize=8.8, color=NAVY, fontweight='bold', ha='center')

    wire(ax, [mref['D'], (mref['D'][0], 3.15), (gx, 3.15), (gx, mref['G'][1])], NAVY); dot(ax, mref['D'][0], 3.15, NAVY)
    it, ib = draw_isrc(ax, mref['D'][0], 2.10, color=INK, label=r'$I_{\mathrm{REF}}$' + '\n(EA + $M_{\\mathrm{drv}}$)', side='left')
    wire(ax, [(mref['D'][0], 3.15), it], INK); gnd(ax, ib[0], ib[1])

    ox = mpass['D'][0]
    wire(ax, [mpass['D'], (ox, 2.75), (8.5, 2.75)], INK); dot(ax, ox, 2.75)
    ax.text(8.65, 2.75, r'$V_{\mathrm{out}}$', fontsize=10.2, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(ax, ox, 1.80, label='10 mA', side='left')
    wire(ax, [(ox, 2.75), it2], INK); gnd(ax, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(ax, ox + 1.25, 1.80, label=r'$C_{\mathrm{out}}$')
    wire(ax, [(ox + 1.25, 2.75), ct2], INK); dot(ax, ox + 1.25, 2.75); gnd(ax, cb2[0], cb2[1])

    ax.text(1.7, 3.45, r'Note: $V_g \approx 1.05\ \mathrm{V} \neq V_{\mathrm{out}}$', color=RED, fontsize=8.4, ha='center')

    draw_note_col(ax, 9.75, 5.55, 'Intuition: Kill gm First', [
        ('Why a Current Mirror?', 'Drive Mpass with a cascoded NMOS current\nIref instead of a ground-referenced voltage.'),
        ('Automatic Vin Tracking', 'Diode-connected Mref clamps Vsg = const\nso vg follows vin even far above fu.'),
        ('Prediction Before SPICE', 'The 0 dB gm hump must disappear —\nbut watch what remains:'),
        ('Remaining Leaks', '1) Vsd,ref (0.75 V) != Vsd,pass (0.40 V) -> gds\n2) Gate cap current gets multiplied by N = 95.'),
    ], accent=NAVY)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.savefig(JOUT / '06_stage1_schem.png', dpi=300, facecolor='white')
    plt.close(fig)


def fig07_stage1_plots(s0, s1):
    f0, h0, _ = s0; f1, h1, g1 = s1
    fig, (axP, axG) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})
    axP.semilogx(f0, db(h0), color=GHOST, ls='--', lw=1.6, label='Stage 0: 5T-OTA (0 dB peak)')
    axP.semilogx(f1, db(h1), color=NAVY, lw=2.3, label='Stage 1: Plain 1:95 current mirror')
    axP.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target (−40 dB)')
    pk = int(np.argmax(db(h1)))
    axP.scatter([f1[pk]], [db(h1)[pk]], s=24, color=RED, zorder=5)
    axP.annotate(f'Residual peak: {db(h1)[pk]:.1f} dB @ {f1[pk]/1e6:.0f} MHz\n(gds mismatch + N·Cgd)',
                 xy=(f1[pk], db(h1)[pk]), xytext=(1.5e2, -11),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.05, shrinkB=5), fontsize=8.8, color=RED, fontweight='bold')
    style_log(axP, ylim=(-96, 8))
    axP.set_xlabel('Frequency (Hz)'); axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(a) 0 dB Hump Eliminated — Next Wall Exposed', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axP.legend(loc='lower left')

    axG.semilogx(f1, db(g1), color=NAVY, lw=2.1, label=r'Gate transfer $|v_g / v_{\mathrm{in}}|$ (tracks 0 dB)')
    axG.semilogx(f1, db(np.abs(1.0 - g1)), color=RED, ls='--', lw=1.9, label=r'Gate-source error $|(v_{\mathrm{in}}-v_g)/v_{\mathrm{in}}|$')
    axG.axhline(0, color=SUB, ls=':', lw=0.85)
    axG.text(2e2, -18, r'Flat $-26\ \mathrm{dB}$ gate error through $f_u$' + '\n(no peaking at 2.8 MHz)', color=NAVY, fontsize=8.7)
    style_log(axG, ylim=(-65, 10))
    axG.set_xlabel('Frequency (Hz)'); axG.set_ylabel('Transfer Magnitude (dB)')
    axG.set_title(r'(b) Pass Gate $g$ Automatically Rides $V_{\mathrm{in}}$ Past $f_u$', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axG.legend(loc='lower left')

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '07_stage1_plots.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 8 & 9: Stage 2 — (8) Regulated Cascode Schematic  |  (9) SPICE Result
# =============================================================================
def fig08_stage2_schem():
    fig, ax = plt.subplots(figsize=(12.4, 4.95), facecolor='white')
    setup_wide_schem(ax)

    wire(ax, [(0.5, 5.55), (8.6, 5.55)], INK, lw=1.8)
    ax.text(0.38, 5.55, r'$V_{\mathrm{in}}$', fontsize=10.5, fontweight='bold', ha='right', va='center', color=INK)

    mref = draw_mos(ax, 4.2, 4.55, kind='pmos', flip=True, color=INK, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(ax, 6.6, 4.55, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$95\times$')
    wire(ax, [mref['S'], (mref['S'][0], 5.55)], INK); dot(ax, mref['S'][0], 5.55)
    wire(ax, [mpass['S'], (mpass['S'][0], 5.55)], INK); dot(ax, mpass['S'][0], 5.55)
    wire(ax, [mref['G'], mpass['G']], INK)
    gx = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(ax, gx, mref['G'][1])
    ax.text(gx, mref['G'][1] + 0.28, r'$g$', fontsize=9.2, style='italic', ha='center', color=INK)

    # Newly added cascode Mc + Tracking Amp TA in NAVY
    mc = draw_mos(ax, 4.2, 3.00, kind='pmos', flip=False, color=NAVY, label=r'$M_C$', lx=4.90, ly=3.05)
    wire(ax, [mref['D'], (mref['D'][0], 3.78), (mc['S'][0], 3.78), mc['S']], NAVY); dot(ax, mref['D'][0], 3.78, NAVY)
    ax.text(3.55, 3.98, r'node $r = V_{\mathrm{out}}$', color=NAVY, fontsize=8.8, fontweight='bold', ha='right')

    ta = draw_amp(ax, 1.95, 3.00, color=INK, fill='white', label='TA', sub=r'powered from $V_{\mathrm{out}}$', scale=0.72)
    wire(ax, [ta['out'], mc['G']], NAVY)
    wire(ax, [ta['m'], (0.85, ta['m'][1]), (0.85, 3.78), (mref['D'][0], 3.78)], NAVY)
    wire(ax, [ta['p'], (0.45, ta['p'][1])], NAVY)
    ax.text(0.38, ta['p'][1], r'$V_{\mathrm{out}}$', color=NAVY, fontsize=8.8, ha='right', va='center')

    wire(ax, [mc['D'], (mc['D'][0], 2.05), (gx, 2.05), (gx, mref['G'][1])], INK); dot(ax, mc['D'][0], 2.05)
    it, ib = draw_isrc(ax, mc['D'][0], 1.35, label=r'$I_{\mathrm{REF}}$', side='left')
    wire(ax, [(mc['D'][0], 2.05), it], INK); gnd(ax, ib[0], ib[1])

    ox = mpass['D'][0]
    wire(ax, [mpass['D'], (ox, 2.85), (8.5, 2.85)], INK); dot(ax, ox, 2.85)
    ax.text(8.65, 2.85, r'$V_{\mathrm{out}}$', fontsize=10.2, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(ax, ox, 1.80, label='10 mA', side='left')
    wire(ax, [(ox, 2.85), it2], INK); gnd(ax, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(ax, ox + 1.15, 1.80, label=r'$C_{\mathrm{out}}$')
    wire(ax, [(ox + 1.15, 2.85), ct2], INK); dot(ax, ox + 1.15, 2.85); gnd(ax, cb2[0], cb2[1])

    draw_note_col(ax, 9.75, 5.55, 'Intuition: Kill gds Next', [
        ('Why Did gds Leak?', 'In Stage 1, Mref drain sat at Vg (~1.05 V)\nwhile Mpass drain sat at Vout (1.40 V).'),
        ('Regulated-Cascode Fix', 'Insert cascode Mc + tracking amp TA\nforcing Vr = Vout across frequency.'),
        ('Identical Bias Point', 'Now Mref and Mpass have exact same\nVsg AND exact same Vsd -> gds cancels.'),
        ('Why Power TA from Vout?', 'Zero direct Vin supply coupling into the\ntracking amp (clean local 1.4 V rail).'),
    ], accent=NAVY)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.savefig(JOUT / '08_stage2_schem.png', dpi=300, facecolor='white')
    plt.close(fig)


def fig09_stage2_plots(s0, s1, s2):
    f0, h0, _ = s0; f1, h1, _ = s1; f2, h2, _, r2 = s2
    fig, (axP, axR) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})
    axP.semilogx(f0, db(h0), color=GHOST2, ls='--', lw=1.3, label='Stage 0: 5T-OTA')
    axP.semilogx(f1, db(h1), color=GHOST, ls=':', lw=1.6, label='Stage 1: Plain mirror')
    axP.semilogx(f2, db(h2), color=NAVY, lw=2.3, label='Stage 2: $+V_{DS}$ tracking (no $C_N$)')
    axP.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target (−40 dB)')
    pk = int(np.argmax(db(h2)))
    axP.scatter([f2[pk]], [db(h2)[pk]], s=24, color=RED, zorder=5)
    axP.annotate(f'Uncancelled $N\\cdot C_{{gd}}$ peak:\n{db(h2)[pk]:.1f} dB @ {f2[pk]/1e6:.0f} MHz',
                 xy=(f2[pk], db(h2)[pk]), xytext=(2.0e2, -10),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.05, shrinkB=5), fontsize=8.8, color=RED, fontweight='bold')
    axP.annotate('DC drops to −80 dB\n(gds cancelled)', xy=(3e2, -80), xytext=(1.5e4, -74),
                 arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.0, shrinkB=4), fontsize=8.6, color=NAVY, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)'); axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(a) Low/Mid-Band Fixed — Isolating the HF $C_{gd}$ Peak', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=8.2)

    axR.semilogx(f2, db(r2), color=NAVY, lw=2.1, label=r'Reference drain $|v_r / v_{\mathrm{in}}|$')
    axR.semilogx(f2, db(h2), color=SUB, ls='--', lw=1.7, label=r'Output $|v_{\mathrm{out}} / v_{\mathrm{in}}|$')
    axR.text(3e2, -48, r'Tracking amp locks $r \approx V_{\mathrm{out}}$' + '\nthrough the 1–30 MHz band', color=NAVY, fontsize=8.7)
    style_log(axR, ylim=(-96, 8))
    axR.set_xlabel('Frequency (Hz)'); axR.set_ylabel('Ripple Magnitude (dB)')
    axR.set_title(r'(b) Tracking Node $r$ Holds $V_{\mathrm{out}}$ Until HF Cap Takes Over', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axR.legend(loc='lower right')

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '09_stage2_plots.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 10 & 11: Stage 3a — (10) Neutralization Cn Schematic | (11) -31 dB Wall
# =============================================================================
def fig10_stage3a_schem():
    fig, ax = plt.subplots(figsize=(12.4, 4.95), facecolor='white')
    setup_wide_schem(ax)

    wire(ax, [(0.5, 5.55), (8.6, 5.55)], INK, lw=1.8)
    ax.text(0.38, 5.55, r'$V_{\mathrm{in}}$', fontsize=10.5, fontweight='bold', ha='right', va='center', color=INK)

    mref = draw_mos(ax, 4.7, 4.55, kind='pmos', flip=True, color=INK, label=r'$M_{\mathrm{REF}}$', sub=r'$1\times$')
    mpass = draw_mos(ax, 7.0, 4.55, kind='pmos', flip=False, color=INK, label=r'$M_{\mathrm{PASS}}$', sub=r'$100\times$')
    wire(ax, [mref['S'], (mref['S'][0], 5.55)], INK); dot(ax, mref['S'][0], 5.55)
    wire(ax, [mpass['S'], (mpass['S'][0], 5.55)], INK); dot(ax, mpass['S'][0], 5.55)
    wire(ax, [mref['G'], mpass['G']], INK)
    gx = 0.5 * (mref['G'][0] + mpass['G'][0])
    dot(ax, gx, mref['G'][1])
    ax.text(gx, mref['G'][1] + 0.28, r'$g$', fontsize=9.2, style='italic', ha='center', color=INK)

    mc = draw_mos(ax, 4.7, 3.00, kind='pmos', flip=False, color=INK, label=r'$M_C$', lx=5.40, ly=3.05)
    wire(ax, [mref['D'], (mref['D'][0], 3.78), (mc['S'][0], 3.78), mc['S']], INK); dot(ax, mref['D'][0], 3.78)

    ta = draw_amp(ax, 1.8, 3.00, color=INK, label='TA', scale=0.68)
    wire(ax, [ta['out'], mc['G']], INK)
    wire(ax, [ta['m'], (0.85, ta['m'][1]), (0.85, 3.78), (mref['D'][0], 3.78)], INK)
    wire(ax, [ta['p'], (0.45, ta['p'][1])], INK)
    ax.text(0.38, ta['p'][1], r'$V_{\mathrm{out}}$', color=INK, fontsize=8.6, ha='right', va='center')

    # Newly added Cn cleanly placed at x=2.80 with current arrow on its LEFT (zero overlap with Mref!)
    cn_x = 2.80
    ct, cb = draw_cap(ax, cn_x, 4.65, color=NAVY, label=r'$C_N = 1.0\ \mathrm{pF}$', side='right')
    wire(ax, [(cn_x, 5.55), ct], NAVY); dot(ax, cn_x, 5.55, NAVY)
    wire(ax, [cb, (cn_x, 3.78), (mref['D'][0], 3.78)], NAVY); dot(ax, cn_x, 3.78, NAVY)
    ax.annotate('', xy=(2.32, 3.98), xytext=(2.32, 5.25), arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.35))
    ax.text(2.18, 4.65, r'$i_{C_N} = sC_N v_{\mathrm{in}}$', color=NAVY, fontsize=8.2, fontweight='bold', ha='right', va='center')

    wire(ax, [mc['D'], (mc['D'][0], 2.05), (gx, 2.05), (gx, mref['G'][1])], INK); dot(ax, mc['D'][0], 2.05)
    it, ib = draw_isrc(ax, mc['D'][0], 1.35, label=r'$I_{\mathrm{REF}}$', side='left')
    wire(ax, [(mc['D'][0], 2.05), it], INK); gnd(ax, ib[0], ib[1])

    ox = mpass['D'][0]
    wire(ax, [mpass['D'], (ox, 2.85), (8.6, 2.85)], INK); dot(ax, ox, 2.85)
    ax.text(8.72, 2.85, r'$V_{\mathrm{out}}$', fontsize=10.2, fontweight='bold', ha='left', va='center', color=INK)
    it2, ib2 = draw_isrc(ax, ox, 1.80, label='10 mA', side='left')
    wire(ax, [(ox, 2.85), it2], INK); gnd(ax, ib2[0], ib2[1])
    ct2, cb2 = draw_cap(ax, ox + 1.10, 1.80, label=r'$C_{\mathrm{out}}$')
    wire(ax, [(ox + 1.10, 2.85), ct2], INK); dot(ax, ox + 1.10, 2.85); gnd(ax, cb2[0], cb2[1])

    draw_note_col(ax, 9.75, 5.55, 'Intuition: Neutralize Cgd', [
        ('Why Stage 2 Peaked at 40 MHz', 'To move gate g with Vin, Mpass Cgd demands\ns·Cgd·vin — stolen from Mref, multiplied N×.'),
        ('One-Capacitor Neutralization', 'Inject s·CN·vin into node r; cascode Mc\nsteers it straight to gate g (not Mref).'),
        ('Exact Cancellation Condition', 'Choose CN ≈ Cgd,pass + Cpar,g (~1.0 pF)\nso Mref sees zero capacitive load error.'),
        ('Physical Speed Limit', 'Mc can only deliver i_CN cleanly up to\nf_ceil = gm,C / (2π CN) ≈ 265 MHz.'),
    ], accent=NAVY)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.savefig(JOUT / '10_stage3a_schem.png', dpi=300, facecolor='white')
    plt.close(fig)


def fig11_stage3a_plots(s0, s2, s3a):
    f0, h0, _ = s0; f2, h2, _, _ = s2; f3, h3, g3, r3 = s3a
    fig, (axP, axT) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})
    axP.semilogx(f0, db(h0), color=GHOST2, ls='--', lw=1.3, label='Stage 0: 5T-OTA')
    axP.semilogx(f2, db(h2), color=GHOST, ls=':', lw=1.6, label='Stage 2: $+V_{DS}$ tracking')
    axP.semilogx(f3, db(h3), color=NAVY, lw=2.3, label=r'Stage 3a: First pass ($C_N = 1.0\ \mathrm{pF}$)')
    axP.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target (−40 dB)')
    pk = int(np.argmax(db(h3)))
    axP.scatter([f3[pk]], [db(h3)[pk]], s=24, color=RED, zorder=5)
    axP.annotate(f'Hits flat floor: {db(h3)[pk]:.1f} dB @ {f3[pk]/1e6:.0f} MHz\n(brute-force −40 dB would cost ~770 µA)',
                 xy=(f3[pk], db(h3)[pk]), xytext=(2.0e2, -13),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.05, shrinkB=5), fontsize=8.6, color=RED, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)'); axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(a) 40 MHz Peak Gone — But Stalls at −31.4 dB Floor', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=8.2)

    axT.semilogx(f3, db(r3), color=SUB, ls='--', lw=1.8, label=r'Tracking node $|v_r / v_{\mathrm{in}}|$')
    axT.semilogx(f3, db(np.abs(1.0 - g3)), color=NAVY, lw=2.2, label=r'Gate error $|(v_{\mathrm{in}}-v_g)/v_{\mathrm{in}}|$')
    axT.axvline(265e6, color=RED, ls=':', lw=1.2, label=r'$f_{\mathrm{ceil}} = g_{m,C}/(2\pi C_N) \approx 265\ \mathrm{MHz}$')
    axT.annotate('Tracking amp loses gain > 30 MHz;\nCgs,C bootstraps gc',
                 xy=(6e7, np.interp(6e7, f3, db(r3))), xytext=(3e4, -14),
                 arrowprops=dict(arrowstyle='->', color=RED, lw=1.0, shrinkB=4), fontsize=8.5, color=RED)
    style_log(axT, xlim=(1e4, 1e10), ylim=(-65, 6))
    axT.set_xlabel('Frequency (Hz)'); axT.set_ylabel('Error Magnitude (dB)')
    axT.set_title('(b) Diagnosing the Wall: High-Frequency Tracking Collapse', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axT.legend(loc='lower right')

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '11_stage3a_plots.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 12 & 13: Stage 3b — (12) Three Zero-Power Levers | (13) -40 dB Payoff
# =============================================================================
def fig12_stage3b_levers():
    fig, ax = plt.subplots(figsize=(12.4, 4.95), facecolor='white')
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 5.0)
    ax.axis('off')

    cards = [
        ('LEVER 1 · TRADE SURPLUS DROPOUT',
         r'Resize $M_{\mathrm{PASS}}$:  $g_m/I_D = 10 \rightarrow 6.3$',
         [
             r'• Dropout was 25 mV vs 300 mV spec (12× spare margin)',
             r'• Shrinks $W_{\mathrm{PASS}}$: $1223 \rightarrow 599\ \mu\mathrm{m}$ (halves $C_{gd}$)',
             r'• Drops $C_N$: $1.00 \rightarrow 0.62\ \mathrm{pF}$ (balances 1.71 & 1.89 V)',
             r'• Pushes $f_{\mathrm{ceil}} = g_{m,C}/(2\pi C_N)$: $265 \rightarrow >450\ \mathrm{MHz}$',
             r'• Cost: dropout $25 \rightarrow 51\ \mathrm{mV}$ (still 6× below spec), 0 µA',
         ]),
        ('LEVER 2 · FREE TRACKING BANDWIDTH',
         r'AC-Bypass Followers ($C_{\mathrm{sh}} = 1.0\ \mathrm{pF}$)',
         [
             r'• Level shifters $M_{fo}/M_{fr}$ burned 40 µA just to pass AC',
             r'• Body effect also threw away 25% of tracking gain ($0.75\times$)',
             r'• 1 pF shunt caps bypass followers cleanly above ~10 MHz',
             r'• Cut follower bias $20 \rightarrow 4.7\ \mu\mathrm{A}$ each',
             r'• Shift 23 µA straight into tracking diff-pair ($I_{\mathrm{TA}} = 96\ \mu\mathrm{A}$)',
         ]),
        ('LEVER 3 · CLEAN GAIN + DAMPING',
         r'Drop $R_{\mathrm{deg}}$; Add $R_d/C_d$ on $g_c$',
         [
             r'• Original 13 kΩ degeneration sacrificed 14 dB of TA gain',
             r'• Removing $R_{\mathrm{deg}}$ restores full mid-band $r = V_{\mathrm{out}}$ lock',
             r'• Series $R_d = 1.4\ \mathrm{k}\Omega + C_d = 2.6\ \mathrm{pF}$ from $g_c \rightarrow V_{\mathrm{out}}$',
             r'• Damps 500 MHz peaking and stops $C_{gs,C}$ bootstrapping',
             r'• Zero extra DC current; fits inside exact $1.000\ \mathrm{nF}$ cap',
         ]),
    ]
    xs = [0.15, 4.25, 8.35]
    w_card = 3.90
    for x, (tag, title, lines) in zip(xs, cards):
        ax.add_patch(Rectangle((x, 0.92), w_card, 3.85, facecolor='white', edgecolor='#AAAAAA', lw=0.85, zorder=1))
        ax.add_patch(Rectangle((x, 4.70), w_card, 0.08, facecolor=NAVY, edgecolor='none', zorder=2))
        ax.text(x + 0.18, 4.46, tag, color=NAVY, fontsize=8.0, fontweight='bold', ha='left', va='top')
        ax.text(x + 0.18, 4.10, title, color=INK, fontsize=10.0, fontweight='bold', ha='left', va='top')
        ax.plot([x + 0.18, x + w_card - 0.18], [3.68, 3.68], color=GRID, lw=0.8)
        yy = 3.44
        for ln in lines:
            ax.text(x + 0.18, yy, ln, color=SUB if not ln.startswith('• Cost') else INK,
                    fontsize=8.1, ha='left', va='top')
            yy -= 0.50

    # Bottom clean comparison strip
    ax.add_patch(Rectangle((0.15, 0.12), 12.10, 0.58, facecolor='white', edgecolor=NAVY, lw=1.1, zorder=2))
    ax.text(6.20, 0.41,
            r'Combined impact:   Worst 12-corner PSRR  ${-31.3} \rightarrow {-40.01}\ \mathrm{dB}$   |   $I_q = 297.2\ \mu\mathrm{A}\ (\leq 300\ \mu\mathrm{A})$   |   $C_{\mathrm{tot}} = 1.000\ \mathrm{nF}$',
            color=NAVY, fontsize=9.4, fontweight='bold', ha='center', va='center', zorder=3)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    fig.savefig(JOUT / '12_stage3b_levers.png', dpi=300, facecolor='white')
    plt.close(fig)


def fig13_stage3b_plots(s3a, s3b):
    f3a, h3a, g3a, _ = s3a
    f3b, h3b, g3b, r3b, env_min, env_max = s3b
    fig, (axP, axT) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})
    axP.fill_between(f3b, env_min, env_max, color=NAVY, alpha=0.14, label='Stage 3b: 12-corner envelope (1.71–1.89 V, 8–10 mA, I/R)')
    axP.semilogx(f3a, db(h3a), color=RED, ls='--', lw=1.9, label='Stage 3a: First pass (−31.4 dB floor)')
    axP.semilogx(f3b, db(h3b), color=NAVY, lw=2.3, label='Stage 3b: Proposed LDO (1.8 V, 10 mA)')
    axP.axhline(-40, color=SUB, ls='-.', lw=1.0, label='Target (−40 dB)')
    pk_b = int(np.argmax(env_max))
    axP.scatter([f3b[pk_b]], [env_max[pk_b]], s=26, color=NAVY, zorder=5)
    axP.annotate(f'12-corner worst:\n{env_max[pk_b]:.2f} dB @ {f3b[pk_b]/1e6:.0f} MHz',
                 xy=(f3b[pk_b], env_max[pk_b]), xytext=(5e3, -15),
                 arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.1, shrinkB=5), fontsize=8.9, color=NAVY, fontweight='bold')
    style_log(axP, ylim=(-102, 8))
    axP.set_xlabel('Frequency (Hz)'); axP.set_ylabel(r'PSRR = $|V_{\mathrm{out}}/V_{\mathrm{in}}|$ (dB)')
    axP.set_title('(a) Breaking −40 dB Across All 12 Line/Load Corners', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axP.legend(loc='lower left', fontsize=8.0)

    axT.semilogx(f3a, db(np.abs(1.0 - g3a)), color=RED, ls='--', lw=1.8, label='Stage 3a gate error')
    axT.semilogx(f3b, db(np.abs(1.0 - g3b)), color=NAVY, lw=2.2, label='Stage 3b gate error (Proposed)')
    axT.semilogx(f3b, db(r3b), color=SUB, ls=':', lw=1.6, label=r'Stage 3b tracking node $|v_r / v_{\mathrm{in}}|$')
    f_cmp = 3.5e8
    ya = float(np.interp(f_cmp, f3a, db(np.abs(1.0 - g3a))))
    yb = float(np.interp(f_cmp, f3b, db(np.abs(1.0 - g3b))))
    axT.annotate('', xy=(f_cmp, yb), xytext=(f_cmp, ya), arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.25))
    axT.text(f_cmp*0.45, 0.5*(ya+yb)+2, f'{yb-ya:.0f} dB lower\n@ 350 MHz', color=NAVY, fontsize=8.7, fontweight='bold', ha='right', va='center')
    style_log(axT, xlim=(1e4, 1e10), ylim=(-65, 6))
    axT.set_xlabel('Frequency (Hz)'); axT.set_ylabel('Error Magnitude (dB)')
    axT.set_title('(b) High-Frequency Gate-Tracking Extension', loc='left', fontsize=10.6, fontweight='bold', color=INK)
    axT.legend(loc='lower right')

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '13_stage3b_plots.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 14: Stage 4a — Cff (Load Step + Noise) & Rg (Light-Load Stability)
# =============================================================================
def fig14_cff_rg(s4):
    fig, (axL, axN, axR) = plt.subplots(1, 3, figsize=(12.6, 4.65), facecolor='white', gridspec_kw={'wspace': 0.28})

    for t, y, lab, col, ls in [
        (s4['t_no'], s4['y_no'], r'No $C_{\mathrm{ff}}$ (−44.5 mV)', RED, '--'),
        (s4['t_with'], s4['y_with'], r'$C_{\mathrm{ff}}=8\ \mathrm{pF}$ (−16.8 mV)', NAVY, '-'),
    ]:
        k = (t > 19e-6) & (t < 26e-6); v0 = np.interp(19.5e-6, t, y)
        axL.plot((t[k] - 20e-6)*1e6, (y[k] - v0)*1e3, color=col, ls=ls, lw=1.9, label=lab)
    axL.axhline(-20, color=SUB, ls='-.', lw=0.95, label='Spec (±20 mV)')
    axL.set_xlim(-0.4, 4.5); axL.set_ylim(-50, 6); axL.grid(True, color=GRID, lw=0.55); style_axes(axL)
    axL.set_xlabel(r'Time from $8 \rightarrow 10\ \mathrm{mA}$ Step ($\mu$s)'); axL.set_ylabel(r'$\Delta V_{\mathrm{out}}$ (mV)')
    axL.set_title(r'(a) $C_{\mathrm{ff}}$ Fixes Load-Step Droop', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axL.legend(loc='lower right', fontsize=8.0)

    axN.loglog(s4['fn_no'], s4['n_no']*1e9, color=RED, ls='--', lw=1.7, label='No $C_{\\mathrm{ff}}$ (106 nV/$\\sqrt{\\mathrm{Hz}}$)')
    axN.loglog(s4['fn_with'], s4['n_with']*1e9, color=NAVY, lw=2.0, label='$C_{\\mathrm{ff}}=8\\ \\mathrm{pF}$ (18.5 nV/$\\sqrt{\\mathrm{Hz}}$)')
    axN.axhline(20, color=SUB, ls='-.', lw=0.95, label='Spec (20 nV/$\\sqrt{\\mathrm{Hz}}$)')
    axN.axvline(1e6, color=GHOST, ls=':', lw=0.9)
    axN.set_xlim(1e3, 1e8); axN.set_ylim(2, 400); axN.grid(True, which='major', color=GRID, lw=0.55); style_axes(axN)
    axN.set_xlabel('Frequency (Hz)'); axN.set_ylabel(r'Output Noise (nV/$\sqrt{\mathrm{Hz}}$)')
    axN.set_title(r'(b) $C_{\mathrm{ff}}$ Cuts 1-MHz Noise by 5.7×', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axN.legend(loc='lower left', fontsize=7.8)

    axR.semilogx(s4['loads']*1e3, s4['fu_no'], 'o--', color=RED, lw=1.6, ms=4.2, label=f"No $R_g$ ({s4['fu_no'][0]:.2f} MHz @ 10 µA)")
    axR.semilogx(s4['loads']*1e3, s4['fu_with'], 's-', color=NAVY, lw=1.9, ms=4.2, label=f"$R_g=36\\ \\mathrm{{k}}\\Omega$ ({s4['fu_with'][0]:.2f} MHz)")
    axR.set_ylim(0, 25); axR.grid(True, which='major', color=GRID, lw=0.55); style_axes(axR)
    axR.set_xlabel('Load Current (mA)'); axR.set_ylabel(r'Crossover $f_u$ (MHz)')
    axR.set_title(r'(c) $R_g$ Stabilizes Light Load (PM $\geq 49^\circ$)', loc='left', fontsize=9.8, fontweight='bold', color=INK)
    axR.legend(loc='upper left', fontsize=8.0)

    fig.subplots_adjust(left=0.06, right=0.985, top=0.90, bottom=0.14)
    fig.savefig(JOUT / '14_cff_rg.png', dpi=300, facecolor='white')
    plt.close(fig)


# =============================================================================
# SLIDE 16: Real-Bias Start-Up From 0 V (Realistic 10 us + 100 us + 0.1 us)
# =============================================================================
def fig16_startup():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.85), facecolor='white', gridspec_kw={'wspace': 0.25})

    # (a) 100 ns & 10 us ramps into 1.71 V and 1.89 V (140 ohm load)
    cases_a = [
        ('1.71 V, 0.1 µs ramp, 140 Ω', 100e-9, 'R', 1.71, NAVY, '-', 2.0),
        ('1.89 V, 0.1 µs ramp, 140 Ω', 100e-9, 'R', 1.89, SUB, '--', 1.6),
        ('1.71 V, 10 µs ramp, 140 Ω',  10e-6,  'R', 1.71, RED, ':', 1.8),
    ]
    for lab, tr, ld, vf, col, ls, lw in cases_a:
        t, r = startup.run_startup(tr, ld, vf, after=14e-6)
        ax1.plot(t*1e6, r['v(out)'].real, color=col, ls=ls, lw=lw, label=lab)
    ax1.axhspan(1.386, 1.414, color='#F0F0F0', alpha=0.95, zorder=0, label=r'$1.4\ \mathrm{V} \pm 1\%$ band')
    ax1.set_xlim(0, 18); ax1.set_ylim(0, 1.55); ax1.grid(True, color=GRID, lw=0.55); style_axes(ax1)
    ax1.set_xlabel(r'Time ($\mu$s)'); ax1.set_ylabel(r'$V_{\mathrm{out}}$ (V)')
    ax1.set_title('(a) Fast & Medium Supply Ramps (140 Ω Load, Zero Behavioral Bias)', loc='left', fontsize=10.2, fontweight='bold', color=INK)
    ax1.legend(loc='lower right', fontsize=8.2)

    # (b) Slow 100 us ramp: 1.71 V compliant 10 mA + 1.89 V no-load + kick node k turning off!
    t1, r1 = startup.run_startup(100e-6, 'I', 1.71, after=20e-6)
    t2, r2 = startup.run_startup(100e-6, 'none', 1.89, after=20e-6)
    ax2.plot(t1*1e6, r1['v(out)'].real, color=NAVY, lw=2.1, label='1.71 V, 100 µs ramp, 10 mA sink ($V_{\\mathrm{out}}$)')
    ax2.plot(t2*1e6, r2['v(out)'].real, color=SUB, ls='--', lw=1.7, label='1.89 V, 100 µs ramp, no load ($V_{\\mathrm{out}}$)')
    ax2.plot(t1*1e6, r1['v(k)'].real, color=RED, ls=':', lw=1.7, label='Kick node $k$ (drops to 0.22 V $\\rightarrow$ $I_{\\mathrm{Mku}} < 1$ pA)')
    ax2.axhspan(1.386, 1.414, color='#F0F0F0', alpha=0.95, zorder=0)
    ax2.set_xlim(0, 120); ax2.set_ylim(0, 1.60); ax2.grid(True, color=GRID, lw=0.55); style_axes(ax2)
    ax2.set_xlabel(r'Time ($\mu$s)'); ax2.set_ylabel('Voltage (V)')
    ax2.set_title('(b) Slow 100-µs Ramp & Automatic Kick Shut-Off (18/18 Pass)', loc='left', fontsize=10.2, fontweight='bold', color=INK)
    ax2.legend(loc='upper left', fontsize=8.0)

    fig.subplots_adjust(left=0.065, right=0.985, top=0.90, bottom=0.13)
    fig.savefig(JOUT / '16_startup_real.png', dpi=300, facecolor='white')
    plt.close(fig)


def main():
    print('Generating wide 1-visual-per-slide Journey figures...')
    s0, s1, s2, s3a, s3b, s4 = run_all_sims()
    fc, hc = conventional.psrr(1.8, 10e-3)
    fn, hn = ncm.psrr(1.8, 10e-3)
    fig02_system_blindspot(fc, hc, fn, hn)
    fig03_transient_proof()
    fig04_stage0_schem()
    fig05_stage0_plots(s0)
    fig06_stage1_schem()
    fig07_stage1_plots(s0, s1)
    fig08_stage2_schem()
    fig09_stage2_plots(s0, s1, s2)
    fig10_stage3a_schem()
    fig11_stage3a_plots(s0, s2, s3a)
    fig12_stage3b_levers()
    fig13_stage3b_plots(s3a, s3b)
    fig14_cff_rg(s4)
    fig16_startup()
    print('Saved 14 wide Journey figures to', JOUT)


if __name__ == '__main__':
    main()
