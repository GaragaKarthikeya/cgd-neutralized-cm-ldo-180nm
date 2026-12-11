"""Generate an ISSCC / IEEE JSSC publication-grade Motivation visual
(ablation/slide0_motivation.png + standalone transparent panels)
using real LTspice AC & transient data comparing a Conventional 5T-OTA LDO
against the 180 nm NCM-LDO powering a SerDes TX PLL VCO.
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
from matplotlib.patches import Rectangle, Circle
from matplotlib.ticker import LogLocator, MultipleLocator

from spice import ROOT, run, db
import conventional, ncm

OUT = ROOT / 'ablation'
OUT.mkdir(exist_ok=True)

# Strict IEEE / ISSCC publication styling
INK = '#1F2937'
SUB = '#4B5563'
GRID = '#E5E7EB'
NAVY = '#0F4C81'
RED = '#A93226'
TINT = '#F5EFEF'

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'mathtext.fontset': 'stixsans',
    'font.size': 9.0,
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
    'xtick.major.width': 0.7,
    'ytick.major.width': 0.7,
    'xtick.minor.width': 0.45,
    'ytick.minor.width': 0.45,
    'legend.fontsize': 8.3,
    'legend.frameon': False,
})


def style_axes(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(INK)
    ax.spines['bottom'].set_color(INK)


def run_sims():
    # 1. AC PSRR (1.8 V, 10 mA)
    fc, hc = conventional.psrr(1.8, 10e-3)
    fn, hn = ncm.psrr(1.8, 10e-3)

    # 2. Real transient: 1.8 V rail with 35 mV @ 3.5 MHz + 35 mV @ 50 MHz (140 mVpp combined)
    vin_expr = "1.8 + 0.035*sin(2*pi*3.5Meg*time) + 0.035*sin(2*pi*50Meg*time)"

    nl_conv = conventional.netlist(1.8, 10e-3).replace(
        "Vin vin 0 1.8 AC 1", f"Bvin vin 0 V={vin_expr}"
    )
    rc = run('mot_c', nl_conv + '.tran 0 1.2u 0.4u 0.5n\n')[0]

    nl_ncm = ncm.netlist(1.8, 10e-3, ac=False).replace(
        "Vin vin 0 1.8", f"Bvin vin 0 V={vin_expr}"
    )
    rn = run('mot_n', nl_ncm + ncm._seed(1.8, 10e-3) + '\n.tran 0 1.2u 0.4u 0.5n\n')[0]

    return fc, hc, fn, hn, rc, rn


def draw_gnd(ax, x, y, s=0.18, col=INK):
    ax.plot([x, x], [y, y - 0.14], color=col, lw=0.9)
    ax.plot([x - s, x + s], [y - 0.14, y - 0.14], color=col, lw=0.9)
    ax.plot([x - 0.62*s, x + 0.62*s], [y - 0.23, y - 0.23], color=col, lw=0.9)
    ax.plot([x - 0.26*s, x + 0.26*s], [y - 0.32, y - 0.32], color=col, lw=0.9)


def draw_cap(ax, x, y_top, y_bot, w=0.22, col=INK):
    ym = 0.5 * (y_top + y_bot)
    g = 0.075
    ax.plot([x, x], [y_top, ym + g], color=col, lw=0.9)
    ax.plot([x - w, x + w], [ym + g, ym + g], color=col, lw=1.1)
    ax.plot([x - w, x + w], [ym - g, ym - g], color=col, lw=1.1)
    ax.plot([x, x], [ym - g, y_bot], color=col, lw=0.9)


def draw_block(ax, x, y, w, h, title, sub='', ec=INK, lw=1.0, fill='white', tc=INK):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=ec, lw=lw, zorder=3))
    if sub:
        ax.text(x + w/2, y + h*0.64, title, color=tc, fontsize=8.4, fontweight='bold',
                ha='center', va='center', zorder=4)
        ax.text(x + w/2, y + h*0.28, sub, color=SUB, fontsize=7.4, ha='center', va='center', zorder=4)
    else:
        ax.text(x + w/2, y + h*0.50, title, color=tc, fontsize=8.4, fontweight='bold',
                ha='center', va='center', zorder=4)


def draw_system_diagram(ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.4)
    ax.axis('off')
    ax.text(0.0, 5.25, '(a) SerDes TX Power-Delivery Architecture', color=INK,
            fontsize=9.6, fontweight='bold', ha='left', va='top')

    # Shared 1.8 V rail bus
    y_rail = 4.50
    ax.plot([0.3, 9.7], [y_rail, y_rail], color=INK, lw=1.5, zorder=2)
    ax.text(0.3, y_rail + 0.14, r'Shared $V_{\mathrm{in}} = 1.8\ \mathrm{V} \pm 5\%$',
            color=INK, fontsize=8.2, ha='left', va='bottom')

    # Aggressor block on left injecting noise onto rail
    draw_block(ax, 0.35, 2.55, 2.25, 1.12, 'Digital / I/O', 'Buck & switching')
    ax.annotate('', xy=(1.475, y_rail - 0.04), xytext=(1.475, 3.67),
                arrowprops=dict(arrowstyle='-|>', color=RED, lw=1.1, mutation_scale=9))
    # Small ripple indicator on rail between aggressor and LDO tap
    tx = np.linspace(2.35, 3.65, 90)
    ty = y_rail + 0.085 * np.sin(2*np.pi*3*(tx - 2.35)) + 0.045 * np.sin(2*np.pi*11*(tx - 2.35))
    ax.plot(tx, ty, color=RED, lw=1.0, zorder=4)
    ax.text(4.8, y_rail + 0.14, r'Switching + buck ripple $v_{\mathrm{in}}(f)$',
            color=RED, fontsize=7.8, ha='left', va='bottom')

    # Tap down from shared rail into On-Chip LDO
    x_ldo_in = 4.45
    ax.plot([x_ldo_in, x_ldo_in], [y_rail, 3.67], color=INK, lw=1.0)
    ax.scatter([x_ldo_in], [y_rail], s=14, color=INK, zorder=5)

    # On-Chip LDO block (subtle navy border — sole visual accent)
    draw_block(ax, 3.30, 2.55, 2.30, 1.12, 'On-Chip LDO', r'1.4 V, $\leq 1\ \mathrm{nF}$',
               ec=NAVY, lw=1.35, fill='#F8FAFC', tc=NAVY)

    # Regulated output bus -> Cout -> TX PLL VCO
    y_mid = 3.11
    ax.plot([5.60, 7.25], [y_mid, y_mid], color=NAVY, lw=1.2)
    ax.annotate('', xy=(7.30, y_mid), xytext=(6.85, y_mid),
                arrowprops=dict(arrowstyle='-|>', color=NAVY, lw=1.2, mutation_scale=9))
    ax.text(6.42, y_mid + 0.18, r'$V_{\mathrm{out}} = 1.4\ \mathrm{V}$',
            color=NAVY, fontsize=8.0, ha='center', va='bottom')

    # Shunt Cout node
    x_cap = 6.42
    ax.scatter([x_cap], [y_mid], s=12, color=NAVY, zorder=5)
    draw_cap(ax, x_cap, y_mid, 2.15, w=0.20, col=INK)
    draw_gnd(ax, x_cap, 2.15, s=0.16, col=INK)
    ax.text(x_cap + 0.30, 2.58, r'$C_{\mathrm{out}}$', color=SUB, fontsize=7.6, ha='left', va='center')

    # TX PLL VCO block
    draw_block(ax, 7.30, 2.55, 2.35, 1.12, 'TX PLL VCO', r'$8\text{–}10\ \mathrm{mA}$ load')

    # Physics equation + specification hairline strip with generous vertical breathing room
    ax.plot([0.3, 9.7], [1.52, 1.52], color=GRID, lw=0.9)
    ax.text(0.3, 0.96,
            r'Supply-induced VCO spur:   $\mathrm{Spur}(f_m) = 20\log_{10}\!\left(\dfrac{K_{\mathrm{VDD}}\, v_{\mathrm{out}}(f_m)}{2 f_m}\right)$',
            color=INK, fontsize=8.4, ha='left', va='center')
    ax.text(0.3, 0.22,
            r'180 nm target:   $V_{\mathrm{out}} = 1.4\ \mathrm{V}\ (\pm 1\%)$   |   $I_q \leq 300\ \mu\mathrm{A}$   |   $C_{\mathrm{tot}} \leq 1\ \mathrm{nF}$   |   $\mathrm{PSRR} \leq {-40}\ \mathrm{dB}$',
            color=SUB, fontsize=7.8, ha='left', va='center')


def make_figure(fc, hc, fn, hn, rc, rn):
    fig = plt.figure(figsize=(13.33, 6.2), facecolor='white')
    outer = GridSpec(1, 2, width_ratios=[1.02, 1.18], wspace=0.24,
                     left=0.045, right=0.985, top=0.94, bottom=0.095)

    # Left column: (a) System block diagram (top) + (b) Transient verification (bottom)
    left = GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[0], height_ratios=[1.05, 1.18], hspace=0.26)
    ax_sys = fig.add_subplot(left[0])
    draw_system_diagram(ax_sys)

    # Bottom-left: Two aligned time-domain axes sharing 0..400 ns
    tran_gs = GridSpecFromSubplotSpec(2, 1, subplot_spec=left[1], height_ratios=[1.0, 1.0], hspace=0.18)
    ax_tin = fig.add_subplot(tran_gs[0])
    ax_tout = fig.add_subplot(tran_gs[1], sharex=ax_tin)

    tc = rc['time'].real * 1e9
    vin_c = (rc['v(vin)'].real - 1.8) * 1e3
    vout_c = (rc['v(out)'].real - np.mean(rc['v(out)'].real)) * 1e3
    tn = rn['time'].real * 1e9
    vout_n = (rn['v(out)'].real - np.mean(rn['v(out)'].real)) * 1e3

    vpp_in = np.ptp(vin_c)
    vpp_c = np.ptp(vout_c)
    vpp_n = np.ptp(vout_n)

    # Top transient strip: Vin ripple
    ax_tin.plot(tc, vin_c, color='#4B5563', lw=1.0)
    ax_tin.axhline(0, color=GRID, lw=0.6, zorder=0)
    ax_tin.set_ylim(-85, 85)
    ax_tin.set_yticks([-70, 0, 70])
    ax_tin.set_ylabel(r'$\Delta V_{\mathrm{in}}$ (mV)')
    ax_tin.grid(True, axis='x', color=GRID, lw=0.5)
    style_axes(ax_tin)
    plt.setp(ax_tin.get_xticklabels(), visible=False)
    ax_tin.set_title('(b) Time-Domain Supply Rejection (LTspice, 3.5 + 50 MHz)', loc='left',
                     fontsize=9.6, fontweight='bold', pad=7, color=INK)
    ax_tin.text(394, 72, f'Injected rail ripple: {vpp_in:.0f} mVpp', color=SUB,
                fontsize=7.8, ha='right', va='top')

    # Bottom transient strip: Overlaid Vout ripple on identical scale
    ax_tout.plot(tc, vout_c, color=RED, ls='--', lw=1.35, label=f'Conv. 5T-OTA ({vpp_c:.1f} mVpp)')
    ax_tout.plot(tn, vout_n, color=NAVY, lw=1.7, label=f'Proposed LDO ({vpp_n:.2f} mVpp, {vpp_c/vpp_n:.0f}× lower)')
    ax_tout.axhline(0, color=GRID, lw=0.6, zorder=0)
    ax_tout.set_xlim(0, 400)
    ax_tout.set_ylim(-85, 85)
    ax_tout.set_yticks([-70, 0, 70])
    ax_tout.set_xlabel('Time (ns)')
    ax_tout.set_ylabel(r'$\Delta V_{\mathrm{out}}$ (mV)')
    ax_tout.grid(True, axis='x', color=GRID, lw=0.5)
    style_axes(ax_tout)
    ax_tout.legend(loc='upper right', ncol=1, handlelength=2.2, borderaxespad=0.3)

    # =========================================================================
    # Right column (Hero Plot): (c) Frequency-Domain PSRR & PLL Blind Spot
    # =========================================================================
    ax_psrr = fig.add_subplot(outer[1])

    # Single restrained tint ONLY on the uncorrected 1 MHz - 500 MHz band
    ax_psrr.axvspan(1e6, 5e8, color=TINT, alpha=0.85, zorder=0)
    ax_psrr.axvline(1e6, color='#D1D5DB', ls=':', lw=0.9, zorder=1)
    ax_psrr.axvline(5e8, color='#D1D5DB', ls=':', lw=0.9, zorder=1)

    ax_psrr.semilogx(fc, db(hc), color=RED, ls='--', lw=1.7,
                     label='Conventional 5T-OTA LDO (1.0 nF)')
    ax_psrr.semilogx(fn, db(hn), color=NAVY, lw=2.1,
                     label='Proposed LDO (1.0 nF, 297 µA)')
    ax_psrr.axhline(-40, color=SUB, ls='-.', lw=0.95, label='Target specification (−40 dB)')

    # Quiet typographic region headers along top
    ax_psrr.text(3.2e3, 4.2, 'PLL loop tracks\nlow-frequency drift', color=SUB,
                 fontsize=7.9, ha='center', va='center')
    ax_psrr.text(2.2e7, 4.2, 'Uncorrected VCO jitter band\n(1 MHz – 500 MHz)', color=RED,
                 fontsize=8.0, fontweight='bold', ha='center', va='center')
    ax_psrr.text(2.3e9, 4.2, r'$C_{\mathrm{out}}$ shunts', color=SUB,
                 fontsize=7.9, ha='center', va='center')

    # Clean dimension annotation at the 5T-OTA 0 dB peak
    pk_i = np.argmax(db(hc))
    f_pk = fc[pk_i]
    y_pk = db(hc)[pk_i]
    y_ncm = float(np.interp(f_pk, fn, db(hn)))

    ax_psrr.annotate('0 dB peaking\n(loop gain rolls off)', xy=(f_pk, y_pk), xytext=(3.5e3, -15),
                     arrowprops=dict(arrowstyle='->', color=RED, lw=0.95, shrinkA=2, shrinkB=4),
                     fontsize=8.0, color=RED, ha='left', va='center')

    ax_psrr.annotate('', xy=(f_pk, y_ncm + 1.2), xytext=(f_pk, y_pk - 1.2),
                     arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.2))
    ax_psrr.text(f_pk * 0.72, -32.5, f'−{y_pk - y_ncm:.0f} dB\nattenuation',
                 color=NAVY, fontsize=8.3, fontweight='bold', ha='right', va='center')

    # Annotate worst-case NCM peak cleanly in open upper-right space
    w_ncm, f_w = ncm.worst(fn, hn, 10, 10e9)
    ax_psrr.scatter([f_w], [w_ncm], s=22, color=NAVY, zorder=5)
    ax_psrr.annotate(f'Worst-case: {w_ncm:.1f} dB\n@ {f_w/1e6:.0f} MHz',
                     xy=(f_w, w_ncm), xytext=(1.3e9, -22),
                     arrowprops=dict(arrowstyle='->', color=NAVY, lw=0.9, shrinkB=5),
                     fontsize=8.0, color=NAVY, ha='center', va='center')

    ax_psrr.set_xlim(10, 1e10)
    ax_psrr.set_ylim(-98, 10)
    ax_psrr.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    ax_psrr.yaxis.set_major_locator(MultipleLocator(20))
    ax_psrr.grid(True, which='major', color=GRID, lw=0.55)
    style_axes(ax_psrr)

    ax_psrr.set_xlabel('Frequency (Hz)')
    ax_psrr.set_ylabel(r'PSRR = $|V_{\mathrm{out}} / V_{\mathrm{in}}|$ (dB)')
    ax_psrr.set_title('(c) Broadband Supply Rejection Across the PLL Uncorrected Band',
                      loc='left', fontsize=9.6, fontweight='bold', pad=7, color=INK)
    ax_psrr.legend(loc='lower left', handlelength=2.4, borderaxespad=0.5)

    out_path = OUT / 'slide0_motivation.png'
    fig.savefig(out_path, dpi=300, facecolor='white')
    plt.close(fig)
    print(f'Saved {out_path} | Vin={vpp_in:.1f} mVpp -> Conv={vpp_c:.1f} mVpp vs NCM={vpp_n:.2f} mVpp ({vpp_c/vpp_n:.0f}x)')


if __name__ == '__main__':
    make_figure(*run_sims())
