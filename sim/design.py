"""NCM-LDO design point (180 nm, TT, 27 C). Every simulation, figure, the schematic and the design sheet use this.

Spec: 1.71-1.89 V in, 1.40 V out, 8-10 mA (stable 0-10 mA), <= 300 uA overhead, <= 1 nF total capacitance.
"""
from techplot import device

VIN_NOM, VOUT, ILOAD = 1.8, 1.4, 10e-3
VIN_MIN = 1.71

# Pass device: gm/Id = 6.3 at 10 mA, L = 180 nm, |VDS| = 1.71 - 1.40 = 0.31 V (saturated at low line, small Cgd)
PASS = device('p', 180e-9, 6.3, VIN_MIN - VOUT, ILOAD)

D = dict(
    # mirror power stage: Mpass = N x Mref; cascode Mc holds Mref's drain r at Vout; Cn neutralises N*Cgd
    N=95, Wpass=PASS['W'], Wc=50e-6, Cn=0.62e-12, Rg=36e3,
    # driver: NMOS Mdrv (W/L = 24/1 um) cascoded by Mcn (gate biased at ~1.0 V from real Vout-powered divider)
    Wdrv=24e-6, Ldrv=1e-6, Wcn=20e-6,
    # real cascoded Vref-referenced bias network (zero ideal sources, 0 pA DC from Vref = 0.5 V):
    # Mbn1/Mbn2 (gate=Vref, L=540n) + long-L cascode Mbn1c/Mbn2c (L=1.08u) -> vbp & OUT-referenced vbpc ->
    # cascoded Mbp2/Mbp2c + Rbcn/Mbcn -> vcn (~1.0 V); Lbias_c=1.08u keeps minor positive feedback T_pos << 1 at all corners
    Wbn1=2.6e-6, Wbn_c=8.0e-6, Wbp0=8.0e-6, Wpc=1.6e-6, Rbcn=180e3, Wbcn=1.5e-6, Ccn=2.0e-12, Lbias=540e-9, Lbias_c=1.08e-6,
    Wtail=140e-6, Wtc=200e-6, Wbo=4.2e-6, Wbta=104e-6,
    # error amplifier, powered from Vout: PMOS input pair (cascoded tail Mtail/Mtailc), NMOS mirror load, divider to 0.5 V reference
    Itail=48e-6, Wpi=20e-6, Wnl=3e-6, Lea=540e-9, Rtop=180e3, Rbot=100e3, Vref=0.5, Cff=8e-12,
    Rz=4e3, Cz=60e-12,
    # tracking amplifier, powered from Vout: AC-bypassed followers (Csh) -> single-tail NMOS pair (real Mbta) + Rd/Cd damper
    Wf=8e-6, If=4.7e-6, Csh=1.0e-12, Wp=22e-6, It=50e-6, Wl=6e-6, Rd=1.4e3, Cd=2.6e-12,
    # output capacitor (trimmed so the total intentional capacitance is exactly 1.000 nF)
    Cout=924.78e-12,
    # start-up kick (powered from Vin): Msp weak pull-up, Msn+Msd stack trips at ~2 Vth of Vout; while Vout is low,
    # Mku charges od (held by Cz) and Mku2 pulls vcn high so Mcn/Mbn1c/Mbn2c conduct; both shut off (<1 pA) once Vout regulates.
    Wsp=1e-6, Lsp=4e-6, Wsn=2e-6, Wsd=2e-6, Lsn=540e-9, Wku=2.6e-6, Lku=2e-6, Wku2=4e-6, Lku2=1e-6,
)

CAP_TOTAL = D['Cout'] + D['Cz'] + D['Cff'] + D['Cn'] + 2 * D['Csh'] + D['Cd'] + D['Ccn']
