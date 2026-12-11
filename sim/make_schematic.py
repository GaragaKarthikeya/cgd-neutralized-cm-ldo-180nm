"""Textbook-grade 2-row widescreen LTspice schematic generator for the Cgd-Neutralized Current-Mirror LDO (design/NCM_LDO.asc).

Layout architecture (clean ~1.9:1 widescreen aspect ratio so Spacebar / Zoom-to-Fit fills a monitor cleanly):
  TOP ROW (Main Signal Path, Left -> Right):
    1. Error Amplifier (Vout-powered): Divider + Cff, Vref, cascoded tail Mtail/Mtailc, Mpi1/Mpi2, Mnl1/Mnl2, Rz/Cz
    2. Supply, Mirror Power Stage (1:95), Driver & Load (Vin-powered): Vin, Cn, Mref:Mpass + Rg, Mc (body->r), Mcn, Mdrv, RL, Co
  BOTTOM ROW (Support Blocks, Left -> Right):
    3. Real Cascoded Vref-Referenced Bias Network (0 pA DC from Vref): vbp, OUT-referenced vbpc, and vcn (~1.0 V)
    4. 5-Transistor Dual-Node Start-Up Kick (Vin-powered): Msp/Msn/Msd detector -> Mku (od) & Mku2 (vcn)
    5. High-Speed Tracking Amplifier (Vout-powered): Csh-bypassed followers Mfo/Mfr, Ml1/Ml2, M1/M2, Mbta, Rd/Cd damper

Every element value comes directly from design.py via ncm.netlist() and is verified netlist-for-netlist by check_schematic.py.
"""
import pathlib
from ncm import netlist, op, NODESET

OUT = pathlib.Path(__file__).resolve().parents[1] / 'design' / 'NCM_LDO.asc'

# ---- 1. Exact element values from the verified simulated netlist ----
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

# ---- 2. Exact LTspice .asy pin coordinates helper ----
PINS = {
    'pmos4':   {'D': (48, 0), 'G': (0, 80), 'S': (48, 96), 'B': (48, 48)},
    'nmos4':   {'D': (48, 0), 'G': (0, 80), 'S': (48, 96), 'B': (48, 48)},
    'res':     {'A': (16, 16), 'B': (16, 96)},
    'cap':     {'A': (16, 0),  'B': (16, 64)},
    'voltage': {'+': (0, 16),  '-': (0, 96)},
}


def _xf(px, py, rot):
    if rot == 'R0':   return (px, py)
    if rot == 'R90':  return (-py, px)
    if rot == 'R180': return (-px, -py)
    if rot == 'R270': return (py, -px)
    if rot == 'M0':   return (-px, py)
    if rot == 'M90':  return (-py, -px)
    if rot == 'M180': return (px, -py)
    if rot == 'M270': return (py, px)
    raise ValueError(rot)


def pin(name, pname):
    sym, x, y, rot = P[name]
    dx, dy = _xf(*PINS[sym][pname], rot)
    return (x + dx, y + dy)


# ---- 3. Clean 2-Row Widescreen Placements (zero overlapping text/attributes) ----
P = {
    # =========================================================================
    # BLOCK 1: ERROR AMPLIFIER (Top-Left, x = 48..1344, y = 0..864)
    # =========================================================================
    'Cff':    ('cap',      128, 176, 'R0'),
    'Rtop':   ('res',      288, 160, 'R0'),
    'Rbot':   ('res',      288, 368, 'R0'),
    'Vref':   ('voltage',  416, 496, 'R0'),
    'Mtail':  ('pmos4',    720, 224, 'M180'),
    'Mtailc': ('pmos4',    720, 384, 'M180'),
    'Mpi1':   ('pmos4',    528, 544, 'M180'),   # gate on LEFT (Vref)
    'Mpi2':   ('pmos4',   1008, 544, 'R180'),   # gate on RIGHT (fb)
    'Mnl1':   ('nmos4',    624, 624, 'M0'),
    'Mnl2':   ('nmos4',    912, 624, 'R0'),
    'Rz':     ('res',     1168, 560, 'R0'),
    'Cz':     ('cap',     1168, 704, 'R0'),

    # =========================================================================
    # BLOCK 2: SUPPLY, MIRROR POWER STAGE, DRIVER & LOAD (Top-Right, x = 1392..3728)
    # =========================================================================
    'Vin':    ('voltage', 1520, 176, 'R0'),
    'Cn':     ('cap',     1824, 224, 'R0'),
    'Mref':   ('pmos4',   2240, 288, 'R180'),
    'Rg':     ('res',     2416,  80, 'R0'),
    'Mpass':  ('pmos4',   2624, 288, 'M180'),
    'Mc':     ('pmos4',   2144, 464, 'M180'),
    'Mcn':    ('nmos4',   2144, 544, 'R0'),
    'Mdrv':   ('nmos4',   2144, 704, 'R0'),
    'RL':     ('res',     3120, 400, 'R0'),
    'Co':     ('cap',     3376, 416, 'R0'),

    # =========================================================================
    # BLOCK 3: CASCODED VREF-REFERENCED BIAS NETWORK (Bottom-Left, x = 48..1280)
    # =========================================================================
    'Mbp0':   ('pmos4',    160, 1184, 'M180'),
    'Mbn1c':  ('nmos4',    160, 1280, 'R0'),
    'Mbn1':   ('nmos4',    160, 1456, 'R0'),
    'Mbpc':   ('pmos4',    528, 1184, 'M180'),
    'Mbn2c':  ('nmos4',    528, 1280, 'R0'),
    'Mbn2':   ('nmos4',    528, 1456, 'R0'),
    'Mbp2':   ('pmos4',    896, 1184, 'M180'),
    'Mbp2c':  ('pmos4',    896, 1328, 'M180'),
    'Rbcn':   ('res',      928, 1360, 'R0'),
    'Mbcn':   ('nmos4',    896, 1504, 'R0'),
    'Ccn':    ('cap',     1120, 1408, 'R0'),

    # =========================================================================
    # BLOCK 4: 5T DUAL-NODE START-UP KICK (Bottom-Center, x = 1328..1984)
    # =========================================================================
    'Msp':    ('pmos4',   1424, 1216, 'M180'),
    'Msn':    ('nmos4',   1424, 1296, 'R0'),
    'Msd':    ('nmos4',   1424, 1472, 'R0'),
    'Mku':    ('nmos4',   1712, 1216, 'R0'),
    'Mku2':   ('nmos4',   1712, 1440, 'R0'),

    # =========================================================================
    # BLOCK 5: HIGH-SPEED TRACKING AMPLIFIER (Bottom-Right, x = 2032..3728)
    # =========================================================================
    'Csho':   ('cap',     2096, 1136, 'R0'),
    'Mfo':    ('nmos4',   2240, 1120, 'R0'),
    'Mbo':    ('nmos4',   2240, 1344, 'R0'),
    'Ml1':    ('pmos4',   2688, 1200, 'R180'),
    'Ml2':    ('pmos4',   3040, 1200, 'M180'),
    'M1':     ('nmos4',   2592, 1296, 'R0'),
    'M2':     ('nmos4',   3136, 1296, 'M0'),
    'Mbta':   ('nmos4',   2816, 1488, 'R0'),
    'Cd':     ('cap',     3328, 1088, 'R0'),
    'Rd':     ('res',     3328, 1168, 'R0'),
    'Mfr':    ('nmos4',   3616, 1120, 'M0'),
    'Mbr':    ('nmos4',   3520, 1344, 'R0'),
    'Cshr':   ('cap',     3680, 1200, 'R0'),
}
assert sorted(P) == sorted(vals), (sorted(set(P) ^ set(vals)))

# ---- 4. Orthogonal Wires (computed from exact pin coordinates) ----
W, F, NAMED = [], [], []


def wire(*pts):
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        assert x1 == x2 or y1 == y2, f'Diagonal wire segment {(x1,y1)} -> {(x2,y2)}'
    W.append(list(pts))


def gnd(pt):
    F.append((pt[0], pt[1], '0'))


def lbl(pt, name):
    F.append((pt[0], pt[1], name))


def nmos_bulk_gnd(dev, side='R'):
    bx, by = pin(dev, 'B')
    dx = 32 if side == 'R' else -32
    wire((bx, by), (bx + dx, by), (bx + dx, by + 32))
    gnd((bx + dx, by + 32))


def pmos_bulk_src(dev, side='R'):
    bx, by = pin(dev, 'B')
    sx, sy = pin(dev, 'S')
    dx = 32 if side == 'R' else -32
    wire((bx, by), (bx + dx, by), (bx + dx, sy), (sx, sy))


# =============================================================================
# WIRING BLOCK 1: ERROR AMPLIFIER (out rail at y = 112)
# =============================================================================
Y_EA_OUT = 112
wire((144, Y_EA_OUT), (768, Y_EA_OUT))
lbl((304, Y_EA_OUT), 'out')

wire(pin('Cff', 'A'), (144, Y_EA_OUT))
wire(pin('Rtop', 'A'), (304, Y_EA_OUT))
wire(pin('Rtop', 'B'), (304, 304), pin('Rbot', 'A'))
wire(pin('Cff', 'B'), (144, 304), (304, 304))
wire((304, 304), (240, 304)); lbl((240, 304), 'fb')
wire(pin('Rbot', 'B'), (304, 496)); gnd((304, 496))

wire(pin('Vref', '+'), (416, 464), pin('Mpi1', 'G'))
NAMED.append((416, 464, 'refd'))
wire(pin('Vref', '-'), (416, 624)); gnd((416, 624))

wire(pin('Mtail', 'S'), (768, Y_EA_OUT))
pmos_bulk_src('Mtail', 'R')
wire(pin('Mtail', 'G'), (672, pin('Mtail', 'G')[1])); lbl((672, pin('Mtail', 'G')[1]), 'vbp')

wire(pin('Mtail', 'D'), pin('Mtailc', 'S'))
NAMED.append((768, 256, 'tpm'))
pmos_bulk_src('Mtailc', 'R')
wire(pin('Mtailc', 'G'), (672, pin('Mtailc', 'G')[1])); lbl((672, pin('Mtailc', 'G')[1]), 'vbpc')

Y_TP = 416
wire(pin('Mtailc', 'D'), (768, Y_TP))
wire((576, Y_TP), (960, Y_TP))
NAMED.append((768, Y_TP, 'tp'))
wire((576, Y_TP), pin('Mpi1', 'S'))
wire((960, Y_TP), pin('Mpi2', 'S'))
pmos_bulk_src('Mpi1', 'R')
pmos_bulk_src('Mpi2', 'L')
wire(pin('Mpi2', 'G'), (1056, pin('Mpi2', 'G')[1])); lbl((1056, pin('Mpi2', 'G')[1]), 'fb')

wire(pin('Mpi1', 'D'), pin('Mnl1', 'D'))
wire(pin('Mpi2', 'D'), pin('Mnl2', 'D'))
NAMED.append((576, 576, 'a2'))
wire(pin('Mnl1', 'G'), pin('Mnl2', 'G'))
wire((576, 576), (768, 576), (768, pin('Mnl1', 'G')[1]))
wire(pin('Mnl1', 'S'), (576, 768)); gnd((576, 768))
wire(pin('Mnl2', 'S'), (960, 768)); gnd((960, 768))
nmos_bulk_gnd('Mnl1', 'L')
nmos_bulk_gnd('Mnl2', 'R')

wire((960, 560), (1184, 560))
lbl((1088, 560), 'od')
wire((1184, 560), pin('Rz', 'A'))
wire(pin('Rz', 'B'), pin('Cz', 'A'))
NAMED.append((1184, 680, 'z'))
wire(pin('Cz', 'B'), (1184, 800)); gnd((1184, 800))


# =============================================================================
# WIRING BLOCK 2: SUPPLY, MIRROR POWER STAGE, DRIVER & LOAD (vin rail at y = 96)
# =============================================================================
Y_VIN = 96
wire((1520, Y_VIN), (2672, Y_VIN))
lbl((1520, Y_VIN), 'vin')
wire(pin('Vin', '+'), (1520, Y_VIN))
wire(pin('Vin', '-'), (1520, 304)); gnd((1520, 304))

wire(pin('Cn', 'A'), (1840, Y_VIN))
wire(pin('Cn', 'B'), (1840, 320), (2192, 320))
lbl((1840, 320), 'r')

wire(pin('Mref', 'S'), (2192, Y_VIN)); pmos_bulk_src('Mref', 'L')
wire(pin('Mpass', 'S'), (2672, Y_VIN)); pmos_bulk_src('Mpass', 'R')
wire(pin('Mref', 'G'), pin('Mpass', 'G'))
wire(pin('Rg', 'A'), (2432, Y_VIN))
wire(pin('Rg', 'B'), (2432, pin('Mref', 'G')[1]))

wire(pin('Mref', 'D'), pin('Mc', 'S'))
pmos_bulk_src('Mc', 'R')
wire(pin('Mc', 'G'), (2048, pin('Mc', 'G')[1])); lbl((2048, pin('Mc', 'G')[1]), 'gc')

wire(pin('Mc', 'D'), pin('Mcn', 'D'))
NAMED.append((2192, 504, 'g'))
wire((2192, 504), (2432, 504), (2432, pin('Mref', 'G')[1]))

wire(pin('Mcn', 'G'), (2048, pin('Mcn', 'G')[1])); lbl((2048, pin('Mcn', 'G')[1]), 'vcn')
nmos_bulk_gnd('Mcn', 'R')
wire(pin('Mcn', 'S'), pin('Mdrv', 'D'))
NAMED.append((2192, 672, 'dd'))
wire(pin('Mdrv', 'G'), (2048, pin('Mdrv', 'G')[1])); lbl((2048, pin('Mdrv', 'G')[1]), 'od')
nmos_bulk_gnd('Mdrv', 'R')
wire(pin('Mdrv', 'S'), (2192, 832)); gnd((2192, 832))

Y_OUT_BUS = 352
wire(pin('Mpass', 'D'), (2672, Y_OUT_BUS), (3392, Y_OUT_BUS))
lbl((2896, Y_OUT_BUS), 'out')
wire((3136, Y_OUT_BUS), pin('RL', 'A'))
wire(pin('RL', 'B'), (3136, 528)); gnd((3136, 528))
wire((3392, Y_OUT_BUS), pin('Co', 'A'))
wire(pin('Co', 'B'), (3392, 528)); gnd((3392, 528))


# =============================================================================
# WIRING BLOCK 3: CASCODED VREF-REFERENCED BIAS NETWORK (out rail at y = 1040)
# =============================================================================
Y_BIAS_OUT = 1040
wire((208, Y_BIAS_OUT), (944, Y_BIAS_OUT))
lbl((576, Y_BIAS_OUT), 'out')

wire(pin('Mbp0', 'S'), (208, Y_BIAS_OUT)); pmos_bulk_src('Mbp0', 'R')
wire(pin('Mbp0', 'G'), (128, pin('Mbp0', 'G')[1]), (128, 1216), (208, 1216))
lbl((128, 1216), 'vbp')
wire(pin('Mbp0', 'D'), pin('Mbn1c', 'D'))
wire(pin('Mbn1c', 'G'), (128, pin('Mbn1c', 'G')[1])); lbl((128, pin('Mbn1c', 'G')[1]), 'vcn')
nmos_bulk_gnd('Mbn1c', 'R')
wire(pin('Mbn1c', 'S'), pin('Mbn1', 'D'))
NAMED.append((208, 1408, 'bn1m'))
wire(pin('Mbn1', 'G'), (128, pin('Mbn1', 'G')[1])); lbl((128, pin('Mbn1', 'G')[1]), 'refd')
nmos_bulk_gnd('Mbn1', 'R')
wire(pin('Mbn1', 'S'), (208, 1600)); gnd((208, 1600))

wire(pin('Mbpc', 'S'), (576, Y_BIAS_OUT)); pmos_bulk_src('Mbpc', 'R')
wire(pin('Mbpc', 'G'), (496, pin('Mbpc', 'G')[1]), (496, 1216), (576, 1216))
lbl((496, 1216), 'vbpc')
wire(pin('Mbpc', 'D'), pin('Mbn2c', 'D'))
wire(pin('Mbn2c', 'G'), (496, pin('Mbn2c', 'G')[1])); lbl((496, pin('Mbn2c', 'G')[1]), 'vcn')
nmos_bulk_gnd('Mbn2c', 'R')
wire(pin('Mbn2c', 'S'), pin('Mbn2', 'D'))
NAMED.append((576, 1408, 'bn2m'))
wire(pin('Mbn2', 'G'), (496, pin('Mbn2', 'G')[1])); lbl((496, pin('Mbn2', 'G')[1]), 'refd')
nmos_bulk_gnd('Mbn2', 'R')
wire(pin('Mbn2', 'S'), (576, 1600)); gnd((576, 1600))

wire(pin('Mbp2', 'S'), (944, Y_BIAS_OUT)); pmos_bulk_src('Mbp2', 'R')
wire(pin('Mbp2', 'G'), (864, pin('Mbp2', 'G')[1])); lbl((864, pin('Mbp2', 'G')[1]), 'vbp')
wire(pin('Mbp2', 'D'), pin('Mbp2c', 'S'))
NAMED.append((944, 1200, 'bp2m'))
pmos_bulk_src('Mbp2c', 'R')
wire(pin('Mbp2c', 'G'), (864, pin('Mbp2c', 'G')[1])); lbl((864, pin('Mbp2c', 'G')[1]), 'vbpc')
wire(pin('Mbp2c', 'D'), pin('Rbcn', 'A'))
wire((944, 1360), (1136, 1360), pin('Ccn', 'A'))
lbl((1136, 1360), 'vcn')
wire(pin('Ccn', 'B'), (1136, 1520)); gnd((1136, 1520))
wire(pin('Rbcn', 'B'), pin('Mbcn', 'D'))
NAMED.append((944, 1488, 'bcnl'))
wire(pin('Mbcn', 'G'), (864, pin('Mbcn', 'G')[1]), (864, 1488), (944, 1488))
nmos_bulk_gnd('Mbcn', 'R')
wire(pin('Mbcn', 'S'), (944, 1632)); gnd((944, 1632))


# =============================================================================
# WIRING BLOCK 4: 5T DUAL-NODE START-UP KICK (vin-powered)
# =============================================================================
wire(pin('Msp', 'S'), (1472, 1088)); lbl((1472, 1088), 'vin')
pmos_bulk_src('Msp', 'R')
wire(pin('Msp', 'G'), (1392, pin('Msp', 'G')[1])); lbl((1392, pin('Msp', 'G')[1]), 'out')
wire(pin('Msp', 'D'), pin('Msn', 'D'))
NAMED.append((1472, 1264, 'k'))
wire(pin('Msn', 'G'), (1392, pin('Msn', 'G')[1])); lbl((1392, pin('Msn', 'G')[1]), 'out')
nmos_bulk_gnd('Msn', 'R')
wire(pin('Msn', 'S'), pin('Msd', 'D'))
NAMED.append((1472, 1424, 'sd'))
wire(pin('Msd', 'G'), (1392, pin('Msd', 'G')[1]), (1392, 1424), (1472, 1424))
nmos_bulk_gnd('Msd', 'R')
wire(pin('Msd', 'S'), (1472, 1616)); gnd((1472, 1616))

wire((1472, 1264), (1664, 1264), (1664, pin('Mku', 'G')[1]), pin('Mku', 'G'))
wire((1664, pin('Mku', 'G')[1]), (1664, pin('Mku2', 'G')[1]), pin('Mku2', 'G'))
wire(pin('Mku', 'D'), (1760, 1184)); lbl((1760, 1184), 'vin')
wire(pin('Mku', 'S'), (1760, 1344)); lbl((1760, 1344), 'od')
nmos_bulk_gnd('Mku', 'R')
wire(pin('Mku2', 'D'), (1760, 1408)); lbl((1760, 1408), 'vin')
wire(pin('Mku2', 'S'), (1760, 1568)); lbl((1760, 1568), 'vcn')
nmos_bulk_gnd('Mku2', 'R')


# =============================================================================
# WIRING BLOCK 5: HIGH-SPEED TRACKING AMPLIFIER (out rail at y = 1040)
# =============================================================================
Y_TA_OUT = 1040
wire((2112, Y_TA_OUT), (3568, Y_TA_OUT))
lbl((2864, Y_TA_OUT), 'out')

wire(pin('Csho', 'A'), (2112, Y_TA_OUT))
wire(pin('Mfo', 'D'), (2288, Y_TA_OUT))
wire(pin('Mfo', 'G'), (2192, pin('Mfo', 'G')[1]), (2192, Y_TA_OUT))
nmos_bulk_gnd('Mfo', 'R')
wire(pin('Mfo', 'S'), pin('Mbo', 'D'))
NAMED.append((2288, 1264, 'os'))
wire(pin('Csho', 'B'), (2112, 1264), (2288, 1264))
wire(pin('Mbo', 'G'), (2192, pin('Mbo', 'G')[1])); lbl((2192, pin('Mbo', 'G')[1]), 'refd')
nmos_bulk_gnd('Mbo', 'R')
wire(pin('Mbo', 'S'), (2288, 1488)); gnd((2288, 1488))
wire((2288, 1264), (2544, 1264), (2544, pin('M1', 'G')[1]), pin('M1', 'G'))

wire(pin('Ml1', 'S'), (2640, Y_TA_OUT)); pmos_bulk_src('Ml1', 'L')
wire(pin('Ml2', 'S'), (3088, Y_TA_OUT)); pmos_bulk_src('Ml2', 'R')
wire(pin('Ml1', 'G'), pin('Ml2', 'G'))
wire(pin('Ml1', 'D'), pin('M1', 'D'))
NAMED.append((2640, 1248, 'd1'))
wire((2640, 1248), (2864, 1248), (2864, pin('Ml1', 'G')[1]))
wire(pin('Ml2', 'D'), pin('M2', 'D'))
wire((3088, 1248), (3168, 1248)); lbl((3168, 1248), 'gc')

nmos_bulk_gnd('M1', 'R')
nmos_bulk_gnd('M2', 'L')
wire(pin('M1', 'S'), (2640, 1440), (3088, 1440), pin('M2', 'S'))
NAMED.append((2864, 1440, 'st'))
wire((2864, 1440), pin('Mbta', 'D'))
wire(pin('Mbta', 'G'), (2768, pin('Mbta', 'G')[1])); lbl((2768, pin('Mbta', 'G')[1]), 'refd')
nmos_bulk_gnd('Mbta', 'R')
wire(pin('Mbta', 'S'), (2864, 1616)); gnd((2864, 1616))

wire(pin('Cd', 'A'), (3344, Y_TA_OUT))
wire(pin('Cd', 'B'), pin('Rd', 'A'))
NAMED.append((3344, 1168, 'gcrd'))
wire(pin('Rd', 'B'), (3344, 1296)); lbl((3344, 1296), 'gc')

wire(pin('Mfr', 'D'), (3568, Y_TA_OUT))
wire(pin('Mfr', 'G'), (3696, pin('Mfr', 'G')[1]), pin('Cshr', 'A'))
lbl((3696, pin('Mfr', 'G')[1]), 'r')
nmos_bulk_gnd('Mfr', 'L')
wire(pin('Mfr', 'S'), pin('Mbr', 'D'))
NAMED.append((3568, 1312, 'rsh'))
wire(pin('Cshr', 'B'), (3696, 1312), (3568, 1312))
wire(pin('Mbr', 'G'), (3472, pin('Mbr', 'G')[1])); lbl((3472, pin('Mbr', 'G')[1]), 'refd')
nmos_bulk_gnd('Mbr', 'R')
wire(pin('Mbr', 'S'), (3568, 1488)); gnd((3568, 1488))
wire((3568, 1312), (3184, 1312), (3184, pin('M2', 'G')[1]), pin('M2', 'G'))


# ---- 5. Native LTspice Section Boxes & Block Headers ----
FRAMES = [
    (  48,    0, 1344,  864, '1. ERROR AMPLIFIER (Vout-powered)'),
    (1392,    0, 3776,  864, '2. SUPPLY, MIRROR POWER STAGE (1:95), DRIVER & LOAD'),
    (  48,  928, 1280, 1696, '3. CASCODED Vref-REFERENCED BIAS (0 pA DC from Vref)'),
    (1328,  928, 1984, 1696, '4. 5T START-UP KICK (Vin-powered)'),
    (2032,  928, 3776, 1696, '5. HIGH-SPEED TRACKING AMPLIFIER (holds r = Vout)'),
]

_ns_terms = NODESET.split()[1:]
_ns_mid = len(_ns_terms) // 2
DIRECTIVES_LEFT = [
    '!.include ../models/models_292p.txt',
    '!.nodeset ' + ' '.join(_ns_terms[:_ns_mid]),
    '!.nodeset ' + ' '.join(_ns_terms[_ns_mid:]),
    '!.options numdgt=12',
    '!.ac dec 50 1k 10G',
    '!.meas AC worst_psrr MAX mag(V(out)) FROM 10k TO 1G',
    '!.meas AC f_worst WHEN mag(V(out))=worst_psrr',
]
DIRECTIVES_RIGHT = [
    ';Cgd-Neutralized Current-Mirror LDO (180-nm CMOS, 100% real-transistor bias)',
    ';1.8 V (+/-5%) -> 1.40 V (+/-1%) | 8-10 mA (stable 0-10 mA) | Iq = 297 uA | Ctot = 1.000 nF | PSRR <= -40.0 dB (10 Hz-10 GHz)',
    ';Pass Mpass = 95 x Mref (gm/Id = 6.3); tracking amp holds r = Vout via Mc (body->r); Cn = 0.62 pF neutralizes N*Cgd at node r.',
    ';Real bias: cascoded Vref sinks + Vout-referenced PMOS cascode vbpc (eliminates minor positive feedback -> T0 = 86 dB, 0 deg).',
    ';Start-up: Vin-powered 5T kick charges od (Mku) & vcn (Mku2) from 0 V (18/18 PASS <= 6.1 us), then shuts off (< 2 pA).',
    ';Optional analyses (uncomment to run):  .op   |   .noise V(out) Vin dec 20 1k 100Meg',
]


def eng(v):
    try:
        f = float(v)
    except ValueError:
        return v
    for p, s in [(1e9, 'G'), (1e6, 'Meg'), (1e3, 'k'), (1, ''), (1e-3, 'm'), (1e-6, 'u'), (1e-9, 'n'), (1e-12, 'p'), (1e-15, 'f')]:
        if abs(f) >= p * 0.999:
            return f'{f / p:.4g}{s}'
    return v


def amps(i):
    if i < 1e-9:
        return 'OFF'
    if i < 1e-6:
        return f'{i*1e9:.2g}nA'
    return f'{i*1e3:.3g}mA' if i >= 1e-3 else f'{i*1e6:.3g}uA'


# ---- 6. Emit LTspice .asc file ----
_o = op(1.8, 10e-3)
OPI = {k[3:-1].lower(): abs(v) for k, v in _o.items() if k.startswith('id(')}

lines = ['Version 4.1', 'SHEET 1 3824 1984']

for x1, y1, x2, y2, title in FRAMES:
    lines.append(f'RECTANGLE Normal {x1} {y1} {x2} {y2} 2')
    lines.append(f'TEXT {x1 + 24} {y1 + 28} Left 2 ;{title}')

for pl in W:
    for (x1, y1), (x2, y2) in zip(pl[:-1], pl[1:]):
        lines.append(f'WIRE {x1} {y1} {x2} {y2}')

for x, y, n in F + NAMED:
    lines.append(f'FLAG {x} {y} {n}')

idtext = []
for name, (sym, x, y, rot) in P.items():
    lines.append(f'SYMBOL {sym} {x} {y} {rot}')
    if sym in ('nmos4', 'pmos4'):
        fy = rot in ('M180', 'R180')
        lines.append(f"WINDOW 0 96 {72 if fy else 24} Left 1")
        lines.append('WINDOW 3 56 72 Invisible 1')
        lines.append(f"WINDOW 39 96 {44 if fy else 52} Left 1")
    elif sym == 'res':
        lines.append('WINDOW 0 36 32 Left 1')
        lines.append('WINDOW 3 36 64 Left 1')
    elif sym == 'cap':
        lines.append('WINDOW 0 36 16 Left 1')
        lines.append('WINDOW 3 36 48 Left 1')
    elif sym == 'voltage':
        lines.append('WINDOW 0 36 32 Left 1')
        lines.append('WINDOW 3 36 64 Left 1')

    lines.append(f'SYMATTR InstName {name}')
    v, sl = vals[name]
    lines.append(f'SYMATTR Value {eng(v) if sym in ("res", "cap", "current") else v}')
    if sl:
        lines.append(f'SYMATTR SpiceLine {sl}')
    if sym in ('nmos4', 'pmos4'):
        flip_x = rot in ('M0', 'R180')
        flip_y = rot in ('M180', 'R180')
        tx = x + (-96 if flip_x else 96)
        ty = y + (-16 if flip_y else 80)
        idtext.append(f"TEXT {tx} {ty} {'Right' if flip_x else 'Left'} 1 ;Id={amps(OPI[name.lower()])}")

lines += idtext

lines.append('RECTANGLE Normal 48 1728 3776 1968 2')
for i, d in enumerate(DIRECTIVES_LEFT):
    lines.append(f'TEXT 72 {1752 + 28 * i} Left 1 {d}')
for i, d in enumerate(DIRECTIVES_RIGHT):
    lines.append(f'TEXT 1520 {1752 + 28 * i} Left 1 {d}')

txt = '\n'.join(lines) + '\n'
assert all(ord(c) < 128 for c in txt)
OUT.write_bytes(txt.encode('ascii'))
print(OUT, len(P), 'symbols,', sum(len(p) - 1 for p in W), 'wire segments')
