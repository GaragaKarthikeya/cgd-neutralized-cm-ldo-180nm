"""NCM-LDO netlist and the standard measurements (LTspice batch).

Nodes: vin (supply), out (1.4 V), g (pass/mirror gate), r (reference drain, held = out), gc (cascode gate),
od (error-amp output), z (lag-lead), dd (driver drain), fbd (divider tap), tp (OTA tail), a2, d1, os, rsh, s1, s2.
"""
import numpy as np
from spice import run, db
from design import D

NODESET = (".nodeset V(out)=1.400 V(vcn)=1.00 V(vbpc)=0.73 V(bcnl)=0.54 V(vbp)=0.83 V(bn1m)=0.39 V(bn2m)=0.39 "
           "V(tpm)=1.23 V(bp2m)=1.23 V(g)=1.05 V(r)=1.396 V(gc)=0.84 V(od)=0.635 V(tp)=1.05 V(a2)=0.636 "
           "V(d1)=0.74 V(st)=0.22 V(dd)=0.31 V(os)=0.79 V(rsh)=0.79 V(k)=0.25")


def netlist(vin=1.8, load=10e-3, ac=True, loop=False, d=D):
    """load: a number (A, current-source load), 'R<ohms>' (resistive load) or a PWL(...) string.
    ac: 1 V AC on the supply (PSRR).  loop: break the loop at the error-amp input gate for loop gain."""
    vsrc = f"Vin vin 0 {vin}" + (" AC 1" if ac else "") if isinstance(vin, (int, float)) else f"Vin vin 0 {vin}"
    ld = f"RL out 0 {load[1:]}" if isinstance(load, str) and load.startswith('R') else f"Iload out 0 {load}"
    lb = f"{d['Lbias']*1e9:g}n"
    lbc = f"{d['Lbias_c']*1e6:g}u"
    s = [vsrc,
         # real cascoded Vref-referenced bias network (0 pA DC from Vref = 0.5 V; zero ideal bias sources)
         f"Mbp0 vbp vbp out out pmos292p W={d['Wbp0']*1e6:g}u L={lbc}",
         f"Mbn1c vbp vcn bn1m 0 nmos292p W={d['Wbn_c']*1e6:g}u L={lbc}",
         f"Mbn1 bn1m refd 0 0 nmos292p W={d['Wbn1']*1e6:g}u L={lb}",
         f"Mbpc vbpc vbpc out out pmos292p W={d['Wpc']*1e6:g}u L={lbc}",
         f"Mbn2c vbpc vcn bn2m 0 nmos292p W={d['Wbn_c']*1e6:g}u L={lbc}",
         f"Mbn2 bn2m refd 0 0 nmos292p W={d['Wbn1']*1e6:g}u L={lb}",
         f"Mbp2 bp2m vbp out out pmos292p W={d['Wbp0']*1e6:g}u L={lbc}",
         f"Mbp2c vcn vbpc bp2m bp2m pmos292p W={2*d['Wbp0']*1e6:g}u L={lbc}",
         f"Rbcn vcn bcnl {d['Rbcn']}",
         f"Mbcn bcnl bcnl 0 0 nmos292p W={d['Wbcn']*1e6:g}u L={lb}",
         f"Ccn vcn 0 {d['Ccn']}",
         # error amplifier (supply = out, cascoded PMOS tail Mtail + Mtailc)
         f"Rtop out fbd {d['Rtop']}", f"Rbot fbd 0 {d['Rbot']}", f"Cff out fbd {d['Cff']}", f"Vref refd 0 {d['Vref']}",
         f"Mtail tpm vbp out out pmos292p W={d['Wtail']*1e6:g}u L={lbc}",
         f"Mtailc tp vbpc tpm tpm pmos292p W={d['Wtc']*1e6:g}u L={lbc}",
         f"Mpi1 a2 refd tp tp pmos292p W={d['Wpi']*1e6:g}u L={d['Lea']*1e9:g}n",
         f"Mpi2 od {'fbg' if loop else 'fbd'} tp tp pmos292p W={d['Wpi']*1e6:g}u L={d['Lea']*1e9:g}n",
         f"Mnl1 a2 a2 0 0 nmos292p W={d['Wnl']*1e6:g}u L={d['Lea']*1e9:g}n",
         f"Mnl2 od a2 0 0 nmos292p W={d['Wnl']*1e6:g}u L={d['Lea']*1e9:g}n",
         f"Rz od z {d['Rz']}", f"Cz z 0 {d['Cz']}",
         # driver (cascoded by Mcn biased from real vcn ~ 1.0 V)
         f"Mdrv dd od 0 0 nmos292p W={d['Wdrv']*1e6:g}u L={d['Ldrv']*1e6:g}u",
         f"Mcn g vcn dd 0 nmos292p W={d['Wcn']*1e6:g}u L=540n",
         # mirror power stage
         f"Mc g gc r r pmos292p W={d['Wc']*1e6:g}u L=180n",
         f"Mref r g vin vin pmos292p W={d['Wpass']*1e6/d['N']:.3f}u L=180n",
         f"Mpass out g vin vin pmos292p W={d['Wpass']*1e6:.0f}u L=180n",
         f"Cn vin r {d['Cn']}", f"Rg vin g {d['Rg']}",
         # start-up kick (supply = vin): k is high only while Vout is below ~2 Vth; kicks od (Mku) and vcn (Mku2)
         f"Msp k out vin vin pmos292p W={d['Wsp']*1e6:g}u L={d['Lsp']*1e6:g}u",
         f"Msn k out sd 0 nmos292p W={d['Wsn']*1e6:g}u L={d['Lsn']*1e9:g}n",
         f"Msd sd sd 0 0 nmos292p W={d['Wsd']*1e6:g}u L={d['Lsn']*1e9:g}n",
         f"Mku vin k od 0 nmos292p W={d['Wku']*1e6:g}u L={d['Lku']*1e6:g}u",
         f"Mku2 vin k vcn 0 nmos292p W={d['Wku2']*1e6:g}u L={d['Lku2']*1e6:g}u",
         # tracking amplifier (supply = out): AC-bypassed followers -> single-tail NMOS pair -> PMOS mirror + Rd/Cd damper
         f"Mfo out out os 0 nmos292p W={d['Wf']*1e6:g}u L=180n", f"Mbo os refd 0 0 nmos292p W={d['Wbo']*1e6:g}u L={lb}",
         f"Csho out os {d['Csh']}",
         f"Mfr out r rsh 0 nmos292p W={d['Wf']*1e6:g}u L=180n", f"Mbr rsh refd 0 0 nmos292p W={d['Wbo']*1e6:g}u L={lb}",
         f"Cshr r rsh {d['Csh']}",
         f"M1 d1 os st 0 nmos292p W={d['Wp']*1e6:g}u L=180n", f"M2 gc rsh st 0 nmos292p W={d['Wp']*1e6:g}u L=180n",
         f"Mbta st refd 0 0 nmos292p W={d['Wbta']*1e6:g}u L={lb}",
         f"Ml1 d1 d1 out out pmos292p W={d['Wl']*1e6:g}u L=180n", f"Ml2 gc d1 out out pmos292p W={d['Wl']*1e6:g}u L=180n",
         f"Rd gc gcrd {d['Rd']}", f"Cd gcrd out {d['Cd']}",
         # load and output capacitor
         ld, f"Co out 0 {d['Cout']}", ".options numdgt=12"]
    if loop:
        s.append("Vt fbg fbd 0 AC 1")
    return '\n'.join(s) + '\n'


def _seed(vin, il, d=D):
    """Both amplifiers and the bias network run from Vout, so the DC solution is not unique: seed with a .nodeset
    taken from the exact .dc operating point at (vin, il)."""
    if isinstance(il, (int, float)):
        o = op(vin, il, seed=NODESET, d=d)
        return '.nodeset ' + ' '.join(f"V({k})={o[f'v({k})']:.4f}" for k in
                                      ('out', 'vcn', 'vbpc', 'bcnl', 'vbp', 'bn1m', 'bn2m', 'tpm', 'bp2m',
                                       'g', 'r', 'gc', 'od', 'tp', 'a2', 'd1', 'st', 'dd',
                                       'fbd', 'os', 'rsh', 'k', 'sd', 'gcrd') if f'v({k})' in o)
    return NODESET


def op(vin=1.8, il=10e-3, seed=None, d=D):
    n = netlist(vin, il, ac=False, d=d) + (seed or NODESET) + '\n'
    r = run('op', n + f'.dc Vin {vin} {vin + 0.001} 0.001\n')[0]
    return {k: float(v.real[0]) for k, v in r.items()}


def psrr(vin=1.8, il=10e-3, fmin=10, fmax=10e9, ppd=50, d=D):
    r = run('psrr', netlist(vin, il, d=d) + _seed(vin, il, d=d) + f'\n.ac dec {ppd} {fmin} {fmax}\n')[0]
    return r['frequency'].real, r['v(out)']


def worst(f, h, lo=1e4, hi=1e9):
    b = (f >= lo) & (f <= hi); y = db(h)[b]
    return float(y.max()), float(f[b][np.argmax(y)])


def loopgain(vin=1.8, il=10e-3, d=D):
    """Series AC source between the divider tap and the error-amp input gate (an exact break: a gate draws no DC)."""
    r = run('loop', netlist(vin, il, ac=False, loop=True, d=d) + _seed(vin, il, d=d) + '\n.ac dec 100 10 10G\n')[0]
    f = r['frequency'].real; T = -r['v(fbd)'] / r['v(fbg)']
    m = db(T); ph = np.unwrap(np.angle(T)) * 180 / np.pi
    c = np.where((m[:-1] >= 0) & (m[1:] < 0))[0]
    fu = float(f[c[-1]]) if len(c) else np.nan
    pm = float(min((180 + ph[k]) % 360 for k in c)) if len(c) else np.nan
    A_ea = float(db(r['v(od)'][0] / r['v(fbg)'][0]))  # error-amplifier DC gain (its other input is AC-grounded)
    return f, T, dict(T0_dB=float(m[0]), fu_Hz=fu, pm_deg=pm, A_ea_dB=A_ea)


def noise(vin=1.8, il=10e-3, d=D):
    r = run('noise', netlist(vin, il, d=d) + _seed(vin, il, d=d) + '\n.noise V(out) Vin dec 20 1k 100Meg\n')[0]
    return r['frequency'].real, np.abs(r['v(onoise)'])


def load_step(vin=1.8, lo=8e-3, hi=10e-3, d=D):
    pwl = f"PWL(0 {lo} 20u {lo} 20.01u {hi} 60u {hi} 60.01u {lo})"
    r = run('lstep', netlist(vin, pwl, ac=False, d=d) + _seed(vin, lo, d=d) + '\n.tran 0 100u 0 1n\n')[0]
    return r['time'].real, r['v(out)'].real


def line_step(il=10e-3, lo=1.71, hi=1.89, d=D):
    pwl = f"PWL(0 {lo} 20u {lo} 20.01u {hi} 60u {hi} 60.01u {lo})"
    r = run('vstep', netlist(pwl, il, ac=False, d=d) + _seed(lo, il, d=d) + '\n.tran 0 100u 0 1n\n')[0]
    return r['time'].real, r['v(out)'].real, r['v(vin)'].real
