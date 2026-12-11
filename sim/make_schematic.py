"""NCM-LDO LTspice schematic, laid out by hand like a textbook drawing (NCM_LDO.asc).

Topology drawn as circuits are drawn by people:
  - VIN rail across the top of the power stage; VOUT rail across the top of the two Vout-powered amplifiers
  - power stack in one column: Mref -> (r) -> Mc -> (g) -> Mcn -> (dd) -> Mdrv, with Mpass beside Mref (gates tied)
  - error amplifier: PMOS pair on a tail source, NMOS mirror load, divider, lag-lead Rz-Cz on its output
  - tracking amplifier: two followers flanking a degenerated NMOS pair with a PMOS mirror load
Only the two long feedback nets (r, gc) and the divider tap (fb) use net labels.
Values come from design.py through ncm.netlist(), so the drawing and the simulations cannot drift apart.
"""
import pathlib
from ncm import netlist, op, NODESET

OUT = pathlib.Path(__file__).resolve().parents[1] / 'design' / 'NCM_LDO.asc'

# ---- element values from the simulated netlist ----
vals = {}
for l in netlist(1.8, 'R140').splitlines():
    t = l.split()
    if not t or t[0].startswith('.') or t[0] == 'Rfb':
        continue
    if t[0][0] == 'M':
        vals[t[0]] = (t[5], ' '.join(t[6:]))
    elif t[0][0] == 'V':
        vals[t[0]] = (' '.join(t[3:]), '')
    else:
        vals[t[0]] = (t[3], '')

# ---- placements: name -> (symbol, x, y, orientation) ----
P = {
    # real cascoded Vref-referenced bias network (generates vbp, OUT-referenced vbpc, and vcn ~ 1.0 V; 0 pA DC from Vref)
    'Mbp0': ('pmos4', -1104, -96, 'M180'), 'Mbn1c': ('nmos4', -1104, 0, 'R0'), 'Mbn1': ('nmos4', -1104, 128, 'R0'),
    'Mbpc': ('pmos4', -848, -96, 'M180'), 'Mbn2c': ('nmos4', -848, 0, 'R0'), 'Mbn2': ('nmos4', -848, 128, 'R0'),
    'Mbp2': ('pmos4', -592, -96, 'M180'), 'Mbp2c': ('pmos4', -592, 0, 'M180'),
    'Rbcn': ('res', -560, 16, 'R0'), 'Mbcn': ('nmos4', -592, 128, 'R0'), 'Ccn': ('cap', -464, 16, 'R0'),
    # error amplifier
    'Rtop': ('res', -128, -160, 'R0'), 'Rbot': ('res', -128, 0, 'R0'), 'Cff': ('cap', -272, -144, 'R0'),
    'Vref': ('voltage', 96, 80, 'R0'),
    'Mtail': ('pmos4', 384, -96, 'M180'), 'Mtailc': ('pmos4', 384, 0, 'M180'),
    'Mpi1': ('pmos4', 272, 128, 'M180'), 'Mpi2': ('pmos4', 592, 128, 'R180'),
    'Mnl1': ('nmos4', 368, 224, 'M0'), 'Mnl2': ('nmos4', 496, 224, 'R0'),
    'Rz': ('res', 640, 208, 'R0'), 'Cz': ('cap', 640, 352, 'R0'),
    # supply, power stack, driver
    'Vin': ('voltage', 880, -224, 'R0'),
    'Cn': ('cap', 992, -112, 'R0'), 'Rg': ('res', 1216, -272, 'R0'),
    'Mref': ('pmos4', 1152, -64, 'R180'), 'Mpass': ('pmos4', 1312, -64, 'M180'),
    'Mc': ('pmos4', 1056, 128, 'M180'),
    'Mcn': ('nmos4', 1056, 224, 'R0'), 'Mdrv': ('nmos4', 1056, 416, 'R0'),
    # load
    'RL': ('res', 1488, 48, 'R0'), 'Co': ('cap', 1600, 64, 'R0'),
    # start-up kick (below the load, connected by vin / out / od / vcn labels)
    'Msp': ('pmos4', 1520, 400, 'M180'), 'Msn': ('nmos4', 1520, 432, 'R0'), 'Msd': ('nmos4', 1520, 528, 'R0'),
    'Mku': ('nmos4', 1824, 400, 'R0'), 'Mku2': ('nmos4', 2032, 400, 'R0'),
    # tracking amplifier
    'Mfo': ('nmos4', 1840, -112, 'R0'), 'Mbo': ('nmos4', 1840, 64, 'R0'), 'Csho': ('cap', 1744, -96, 'R0'),
    'Ml1': ('pmos4', 2384, -48, 'R180'), 'Ml2': ('pmos4', 2512, -48, 'M180'),
    'M1': ('nmos4', 2288, 96, 'R0'), 'M2': ('nmos4', 2608, 96, 'M0'),
    'Mbta': ('nmos4', 2400, 288, 'R0'),
    'Cd': ('cap', 2800, -160, 'R0'), 'Rd': ('res', 2800, -96, 'R0'),
    'Mfr': ('nmos4', 3056, -112, 'M0'), 'Mbr': ('nmos4', 2960, 64, 'R0'), 'Cshr': ('cap', 3120, -16, 'R0'),
}
assert sorted(P) == sorted(vals), (sorted(set(P) ^ set(vals)))

# ---- wires as polylines (every segment orthogonal) ----
W = [
    # real cascoded Vref-referenced bias network (VOUT rail across top)
    [(-1056, -192), (-112, -192)],
    # Branch 1 (vbp): Mbp0 (diode) -> Mbn1c (vcn) -> Mbn1 (refd)
    [(-1056, -144), (-1008, -144), (-1008, -192)],
    [(-1104, -176), (-1136, -176), (-1136, -64), (-1056, -64)],
    [(-1056, -96), (-1056, 0)],
    [(-1104, 80), (-1136, 80)], [(-1056, 48), (-1008, 48)],
    [(-1056, 96), (-1056, 128)],
    [(-1104, 208), (-1136, 208)], [(-1056, 176), (-1008, 176)], [(-1056, 224), (-1056, 256)],
    # Branch 2 (vbpc, OUT-referenced): Mbpc (diode) -> Mbn2c (vcn) -> Mbn2 (refd)
    [(-800, -144), (-752, -144), (-752, -192)],
    [(-848, -176), (-880, -176), (-880, -64), (-800, -64)],
    [(-800, -96), (-800, 0)],
    [(-848, 80), (-880, 80)], [(-800, 48), (-752, 48)],
    [(-800, 96), (-800, 128)],
    [(-848, 208), (-880, 208)], [(-800, 176), (-752, 176)], [(-800, 224), (-800, 256)],
    # Branch 3 (vcn ~ 1.0 V): Mbp2 -> Mbp2c -> Rbcn -> Mbcn (diode), with Ccn to GND
    [(-544, -144), (-496, -144), (-496, -192)], [(-592, -176), (-624, -176)],
    [(-544, -48), (-496, -48), (-496, -96), (-544, -96)], [(-592, -80), (-624, -80)],
    [(-544, 0), (-544, 32)], [(-544, 16), (-448, 16)], [(-448, 80), (-448, 112)],
    [(-544, 112), (-544, 128)],
    [(-592, 208), (-624, 208), (-624, 128), (-544, 128)],
    [(-544, 176), (-496, 176)], [(-544, 224), (-544, 256)],
    # error amplifier: VOUT rail, divider, reference
    [(-112, -192), (480, -192)], [(-112, -144), (-112, -192)],
    [(432, -144), (480, -144), (480, -192)], [(384, -176), (352, -176)],
    [(432, -48), (480, -48), (480, -96), (432, -96)], [(384, -80), (352, -80)],
    [(-112, -64), (-112, 16)], [(-112, -16), (-160, -16)], [(-112, 96), (-112, 144)],
    [(-256, -144), (-256, -176), (-112, -176)], [(-256, -80), (-256, -56), (-112, -56)],   # Cff across Rtop
    [(96, 96), (96, 48), (272, 48)], [(96, 176), (96, 224)],
    # cascoded tail (Mtail -> Mtailc -> tp) and pair
    [(320, 0), (544, 0)], [(320, 32), (320, 0)], [(544, 32), (544, 0)],
    [(320, 80), (368, 80), (368, 0)], [(544, 80), (496, 80), (496, 0)],
    [(592, 48), (640, 48)],
    # mirror load
    [(320, 128), (320, 224)], [(544, 128), (544, 224)],
    [(368, 304), (496, 304)], [(320, 176), (432, 176), (432, 304)],
    [(320, 320), (320, 368)], [(544, 320), (544, 368)],
    [(320, 272), (272, 272), (272, 320)], [(544, 272), (592, 272), (592, 320)],
    # od -> Rz/Cz and on to the driver gate
    [(544, 176), (800, 176), (800, 560), (1008, 560), (1008, 496), (1056, 496)],
    [(656, 176), (656, 224)], [(656, 304), (656, 352)], [(656, 416), (656, 464)],
    # supply rail and Vin
    [(880, -208), (880, -256), (1408, -256)], [(880, -128), (880, -80)],
    [(1008, -112), (1008, -256)], [(1104, -160), (1104, -256)], [(1360, -160), (1360, -256)],
    [(1104, -112), (1056, -112), (1056, -256)], [(1360, -112), (1408, -112), (1408, -256)],
    # mirror gates, r node, Cn, cascode
    [(1152, -144), (1312, -144)], [(1232, -176), (1232, -144)],   # Rg: top pin on the VIN rail, bottom to g
    [(1104, -64), (1104, 32)], [(1008, -48), (1008, -16), (1104, -16)],
    [(1104, 80), (1152, 80), (1152, -16), (1104, -16)],
    [(1056, 48), (1008, 48)],
    # g node: Mc drain -> Mcn drain, and back up to the mirror gates
    [(1104, 128), (1104, 224)], [(1104, 176), (1296, 176), (1296, -144)],
    # driver
    [(1056, 304), (944, 304)],
    [(1104, 320), (1104, 368), (1104, 416)], [(1104, 512), (1104, 560)],
    [(1104, 272), (1152, 272), (1152, 320)], [(1104, 464), (1152, 464), (1152, 512)],
    # output and load, then up to the tracking amplifier's VOUT rail
    [(1360, -64), (1360, 16), (1712, 16), (1712, -192), (3008, -192)],
    [(1504, 16), (1504, 64)], [(1504, 144), (1504, 192)],
    [(1616, 16), (1616, 64)], [(1616, 128), (1616, 176)],
    # start-up kick: Msp pull-up from vin, Msn+Msd stack pull-down (gates = out), node k drives Mku (od) and Mku2 (vcn)
    [(1568, 304), (1568, 272)], [(1568, 352), (1616, 352), (1616, 288), (1568, 288)], [(1520, 320), (1472, 320)],
    [(1568, 400), (1568, 432)], [(1520, 512), (1472, 512)], [(1568, 480), (1600, 480)],
    [(1520, 608), (1488, 608), (1488, 528), (1568, 528)], [(1568, 576), (1600, 576)], [(1568, 624), (1568, 656)],
    [(1568, 416), (2000, 416), (2000, 480), (2032, 480)], [(1792, 416), (1792, 480), (1824, 480)],
    [(1872, 400), (1872, 368)], [(1872, 496), (1872, 528)], [(1872, 448), (1920, 448)],
    [(2080, 400), (2080, 368)], [(2080, 496), (2080, 528)], [(2080, 448), (2128, 448)],
    # follower for Vout (Mfo), AC bypass Csho, and real bias sink Mbo
    [(1888, -112), (1888, -192)], [(1840, -32), (1792, -32), (1792, -192)],
    [(1760, -192), (1760, -96)], [(1760, -32), (1760, 16), (1888, 16)],
    [(1888, -16), (1888, 64)], [(1888, -64), (1936, -64), (1936, -16)],
    [(1888, 160), (1888, 192)], [(1888, 112), (1936, 112)], [(1840, 144), (1792, 144)],
    [(1888, 16), (2192, 16), (2192, 176), (2288, 176)],
    # PMOS mirror load
    [(2336, -144), (2336, -192)], [(2560, -144), (2560, -192)],
    [(2336, -96), (2288, -96), (2288, -192)], [(2560, -96), (2608, -96), (2608, -192)],
    [(2384, -128), (2512, -128)],
    [(2336, -48), (2336, 96)], [(2336, 32), (2448, 32), (2448, -128)],
    [(2560, -48), (2560, 96)], [(2560, 32), (2656, 32)],
    # NMOS pair and real single-tail sink Mbta
    [(2336, 144), (2400, 144), (2400, 192)], [(2560, 144), (2512, 144), (2512, 192)],
    [(2336, 192), (2336, 240), (2560, 240), (2560, 192)],
    [(2448, 240), (2448, 288)], [(2448, 384), (2448, 416)], [(2448, 336), (2496, 336)], [(2400, 368), (2352, 368)],
    # Rd-Cd damper on gc -> out
    [(2816, -192), (2816, -160)], [(2816, -96), (2816, -80)],
    # follower for r (Mfr), AC bypass Cshr, and real bias sink Mbr
    [(3008, -112), (3008, -192)], [(3056, -32), (3136, -32), (3136, -16)],
    [(3136, 48), (3008, 48)],
    [(3008, -16), (3008, 64)], [(3008, -64), (2960, -64), (2960, -16)],
    [(3008, 160), (3008, 192)], [(3008, 112), (3056, 112)], [(2960, 144), (2912, 144)],
    [(3008, 16), (2704, 16), (2704, 176), (2608, 176)],
]
F = [  # net labels and grounds
    (-1008, 48, '0'), (-1008, 176, '0'), (-1056, 256, '0'),
    (-1056, -64, 'vbp'), (-1136, 80, 'vcn'), (-1136, 208, 'refd'),
    (-752, 48, '0'), (-752, 176, '0'), (-800, 256, '0'),
    (-800, -64, 'vbpc'), (-880, 80, 'vcn'), (-880, 208, 'refd'),
    (-624, -176, 'vbp'), (-624, -80, 'vbpc'), (-544, 16, 'vcn'),
    (-448, 112, '0'), (-496, 176, '0'), (-544, 256, '0'),
    (352, -176, 'vbp'), (352, -80, 'vbpc'),
    (-112, -192, 'out'), (-160, -16, 'fb'), (640, 48, 'fb'), (-112, 144, '0'), (96, 224, '0'),
    (320, 368, '0'), (544, 368, '0'), (272, 320, '0'), (592, 320, '0'), (656, 464, '0'),
    (880, -256, 'vin'), (880, -80, '0'), (1008, 48, 'gc'), (1008, -16, 'r'),
    (944, 304, 'vcn'), (1104, 560, '0'), (1152, 320, '0'), (1152, 512, '0'),
    (1712, 16, 'out'), (1504, 192, '0'), (1616, 176, '0'),
    (1936, -16, '0'), (1888, 192, '0'), (1936, 112, '0'), (1792, 144, 'refd'),
    (2400, 192, '0'), (2512, 192, '0'),
    (2448, 416, '0'), (2496, 336, '0'), (2352, 368, 'refd'), (2656, 32, 'gc'), (2816, 0, 'gc'), (3104, -32, 'r'),
    (2960, -16, '0'), (3008, 192, '0'), (3056, 112, '0'), (2912, 144, 'refd'),
    (1568, 272, 'vin'), (1472, 320, 'out'), (1472, 512, 'out'), (1600, 480, '0'), (1600, 576, '0'), (1568, 656, '0'),
    (1872, 368, 'vin'), (1872, 528, 'od'), (1920, 448, '0'),
    (2080, 368, 'vin'), (2080, 528, 'vcn'), (2128, 448, '0'),
]
TITLES = [(-1120, -352, 'Cascoded Vref-referenced bias network (0 pA DC from Vref)'),
         (-160, -352, 'Error amplifier (powered from Vout)'), (880, -352, 'Supply, mirror power stage and driver'),
         (1792, -352, 'Tracking amplifier (powered from Vout): holds r = Vout'),
         (1440, 240, 'Start-up kick (powered from Vin)')]

DIRECTIVES = ['!.include ../models/models_292p.txt', '!' + NODESET, '!.options numdgt=12',
              '!.ac dec 50 1k 10G', '!.meas AC worst_psrr MAX mag(V(out)) FROM 10k TO 1G',
              '!.meas AC f_worst WHEN mag(V(out))=worst_psrr', ';.op', ';.noise V(out) Vin dec 20 1k 100Meg',
              ';Cgd-Neutralized Current-Mirror LDO (100% real-transistor bias, 180 nm): 1.8 V -> 1.40 V, 10 mA, Iq 297 uA, 1.0 nF, <= -40 dB PSRR.',
              ';Pass = 95 x Mref mirror (gm/Id=6.3, gds cancelled); Cn=0.62p supplies the gate current at node r;',
              ';AC-bypassed tracking amp (Csho/Cshr + Rd/Cd damper on gc) holds r = Vout through cascode Mc (body tied to r).',
              ';Cascoded Vref-referenced bias (Mbp0/Mbpc/Mbp2/Mbp2c + Mbn1/Mbn2 cascodes): 0 pA from Vref, T0 = 86 dB (0 deg), zero ideal bias sources.',
              ';Start-up: while Vout < ~2 Vth, k is high; Mku charges od (held by Cz) and Mku2 pulls vcn high; both off (<1 pA) once regulated.']
# Named internal nodes so the netlist reads like the design (wire points that carry these names)
NAMED = [(320, 0, 'tp'), (432, -96, 'tpm'), (544, 176, 'od'), (656, 304, 'z'), (320, 176, 'a2'), (1104, 176, 'g'),
         (1104, 368, 'dd'), (96, 48, 'refd'), (2336, 32, 'd1'), (1888, 16, 'os'),
         (3008, 16, 'rsh'), (2448, 240, 'st'), (2816, -96, 'gcrd'), (1568, 416, 'k'), (1568, 528, 'sd'),
         (-1056, 96, 'bn1m'), (-800, 96, 'bn2m'), (-544, -96, 'bp2m'), (-544, 112, 'bcnl')]

# Spread crowded regions: every coordinate right of a boundary moves right by its shift. Boundaries sit in empty
# columns (no symbol has its origin and a pin on opposite sides), so pins stay on their wires and only
# horizontal wires that cross a boundary stretch.
SHIFTS = [(464, 320),    # error-amp pair / mirror: room for both inner text blocks
          (600, 160),    # Mnl2 text vs Rz/Cz
          (960, 128),    # Vin vs Cn
          (1040, 256),   # Cn vs Mref text
          (1250, 96),    # Mc text vs the gate-feedback wire and Mpass
          (2260, 128),   # Mfo text vs Ml1 text
          (2504, 384),   # tracking pair M1/M2 text blocks and the degeneration network
          (2680, 128)]   # Ml2 text vs Mfr text


def X(x):
    return x + sum(s for b, s in SHIFTS if x > b)


def eng(v):
    """180000.0 -> 180k, 1.15e-12 -> 1.15p (leave non-numeric values alone)."""
    try:
        f = float(v)
    except ValueError:
        return v
    for p, s in [(1e9, 'G'), (1e6, 'Meg'), (1e3, 'k'), (1, ''), (1e-3, 'm'), (1e-6, 'u'), (1e-9, 'n'), (1e-12, 'p'), (1e-15, 'f')]:
        if abs(f) >= p * 0.999:
            return f'{f / p:.4g}{s}'
    return v


lines = ['Version 4.1', f'SHEET 1 {X(3328)} 1120']
for pl in W:
    for (x1, y1), (x2, y2) in zip(pl[:-1], pl[1:]):
        assert x1 == x2 or y1 == y2, ('diagonal', pl)
        lines.append(f'WIRE {X(x1)} {y1} {X(x2)} {y2}')
for x, y, n in F + NAMED:
    lines.append(f'FLAG {X(x)} {y} {n}')
# ---- DC operating point of the same netlist (shown on the drawing) ----
_o = op(1.8, 10e-3)
OPV = {k[2:-1]: v for k, v in _o.items() if k.startswith('v(')}
OPI = {k[3:-1].lower(): abs(v) for k, v in _o.items() if k.startswith('id(')}


def amps(i):
    return f'{i*1e3:.3g}mA' if i >= 1e-3 else f'{i*1e6:.3g}uA'


idtext = []
for name, (sym, x, y, rot) in P.items():
    lines.append(f'SYMBOL {sym} {X(x)} {y} {rot}')
    if sym in ('nmos4', 'pmos4'):
        # show name and W/L; hide the model name (as in the project's existing schematics)
        # text block beside the device, beyond its bulk wire and ground symbol: name / W/L / Id, top to bottom
        fy = rot in ('M180', 'R180')                # vertically flipped: local y counts up from the bottom
        lines.append(f"WINDOW 0 128 {72 if fy else 24} Left 2")
        lines.append('WINDOW 3 56 72 Invisible 2')  # model name hidden
        lines.append(f"WINDOW 39 128 {40 if fy else 56} Left 2")
    lines.append(f'SYMATTR InstName {name}')
    v, sl = vals[name]
    lines.append(f'SYMATTR Value {eng(v) if sym in ("res", "cap", "current") else v}')
    if sl:
        lines.append(f'SYMATTR SpiceLine {sl}')
    if sym in ('nmos4', 'pmos4'):  # drain current one line beyond W/L, on the same side as the attribute text
        flip_x = rot in ('M0', 'R180'); flip_y = rot in ('M180', 'R180')
        tx = X(x) + (-128 if flip_x else 128); ty = y + (-8 if flip_y else 88)
        idtext.append(f"TEXT {tx} {ty} {'Right' if flip_x else 'Left'} 2 ;Id={amps(OPI[name.lower()])}")
lines += idtext
for x, y, t in TITLES:
    lines.append(f'TEXT {X(x)} {y} Left 2 ;{t}')
# node voltages next to the named nodes
for x, y, n in NAMED + [(1712, 16, 'out'), (1008, 48, 'gc'), (1008, -16, 'r'), (880, -256, 'vin'), (-160, -16, 'fb')]:
    if n in OPV and n != 'z':
        if n in ('os', 'rsh'):   # these sit where the follower's Id text goes: put the voltage below-left instead
            lines.append(f'TEXT {X(x) - 8} {y + 24} Right 1 ;{OPV[n]:.3f} V')
        else:
            lines.append(f'TEXT {X(x) + 8} {y - 24} Left 1 ;{OPV[n]:.3f} V')
for i, d in enumerate(DIRECTIVES):
    lines.append(f'TEXT -160 {672 + 32 * i} Left 2 {d}')
txt = '\n'.join(lines) + '\n'
assert all(ord(c) < 128 for c in txt)
OUT.write_bytes(txt.encode('ascii'))
print(OUT, len(P), 'symbols', sum(len(p) - 1 for p in W), 'wire segments')
