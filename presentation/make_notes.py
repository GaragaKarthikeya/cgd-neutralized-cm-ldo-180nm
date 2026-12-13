"""Write slides.pdfpc: speaker notes for pdfpc (presenter console).

Budget: about 27 min of talking in a 30-min slot (3 min slack). Each note
starts with the countdown-timer reading at which you should move on
(pdfpc -d 30 counts down from 30:00). The times below are elapsed times;
they are converted to countdown readings when the file is written.
Run:  python make_notes.py   (re-run after editing the notes below)
Present: present.bat  (or: pdfpc -d 30 slides.pdf)
"""
import json
from pathlib import Path

# (page, leave-by mm:ss, note in Markdown). Pages are 1-based PDF pages.
NOTES = [
(1, "0:30", """
- Good morning. I'm Garaga Karthikeya.
- One LDO for a SerDes PLL in 180 nm: **at most -40 dB PSRR from 10 Hz to 10 GHz**, with 1 nF and 297 uA.
- The plot on the right is the result. The talk explains how I got there.
"""),
(2, "1:30", """
- **Why it matters:** the VCO turns supply ripple into frequency error, df = K_VDD * dV, so the ripple becomes jitter.
- A conventional LDO rejects almost nothing near its own loop crossover, which is a few MHz. That's exactly where the PLL is most sensitive.
- So I need rejection that stays high across the whole band, not only at DC.
"""),
(3, "2:30", """
- 1.8 V +-5% in, 1.4 V +-1% out, 8-10 mA, stable from 0 to 10 mA.
- **Three specs in red fight each other:** PSRR to 10 GHz, Iq <= 300 uA, C <= 1 nF on chip.
- The usual fixes cost either current (more bandwidth) or a big capacitor. Both are capped.
- Only 310 mV of headroom at 1.71 V, so there's no room for a series isolation device.
"""),
(4, "3:30", """
- **The punchline first:** 140 mVpp of ripple (3.5 + 50 MHz) on Vin.
- Conventional LDO: **54.6 mVpp** at the output. This design: **0.53 mVpp**. About 100x less, at the same 1 nF.
- The rest of the talk shows how.
"""),
(5, "4:30", """
- Ripple leaks through **three paths** in the PMOS pass device: gm (gate-source), gds (channel), Cgd (gate-drain).
- **The plan:** remove one path per step. Read the right column: 0 -> -23.5 -> -22.2 -> -31.3 -> **-40.01 dB**.
- "Worst" means the worst point from 10 Hz to 10 GHz over all 12 line/load conditions. That's the honest number.
- Step 2 doesn't move the worst case. It fixes low frequencies (-50 dB at 1 MHz). I'll explain why.
"""),
(6, "5:30", """
- Each step **buys PSRR by spending something** on Razavi's analog design octagon.
- You'll see a small badge on each step slide naming its trade.
- Don't read the list. Just point out the theme: mostly power or headroom traded for speed and gain, and input/output impedance is the one corner I never used.
"""),
(7, "6:45", """
- The leak current formula is the backbone of the talk: i_leak = gm(vin - vg) + gds(vin - vout) + sCgd(vg - vout).
- Above the loop crossover fu, the loop stops correcting, so the output is just i_leak / (s Cout).
- Every later step kills one of these three terms.
"""),
(8, "8:00", """
- **Stage 0, the baseline:** at fu = 2.8 MHz the gate error is about -18 dB, and gm(ro||RL) is about +18 dB.
- They cancel, so PSRR is about **0 dB**: all the ripple passes.
- Point at the 0 dB peak on the plot, and at the scoreboard at the bottom.
"""),
(9, "9:15", """
- **Prior art:** nobody holds -40 dB across the full band. Point at the "Worst PSR" column.
- El-Nozahi and Choe look strong, but they use **uF external caps** and only report up to 10 MHz / 1 GHz.
- Why not an NMOS pass device: its gate would need about 2.1 V, more than 1.71 V, so a charge pump. And 310 mV leaves no room for an isolator.
- **My starting point:** Iriarte's VDS-matched mirror. I replace Park's active Cgd amplifier with one passive capacitor.
- Honesty: they're measured silicon; I'm a simulation.
"""),
(10, "10:15", """
- **Step 1:** make the pass device a **95x current mirror** of M_REF.
- M_REF sits on a high-impedance sink, so its V_SG is fixed and vg follows vin. The gm term disappears.
- Trade 1: I spend 107 uA on the reference branch to get that speed.
"""),
(11, "11:15", """
- **0 dB -> -23.5 dB** worst case.
- Two new limits show up:
  - unequal V_SD on M_REF and M_PASS caps low frequencies at about -55 dB (the gds path);
  - **N * s * Cgd** now peaks at 36 MHz.
- -> The next step fixes the first one.
"""),
(12, "12:15", """
- **Step 2:** a tracking amplifier drives cascode M_C so that **v_r = v_out**.
- Both devices then see the same V_SD, so the gds term cancels.
- Trade 2: M_C is stacked inside the 310 mV headroom.
"""),
(13, "13:15", """
- Low frequencies improve from **-55 to -80 dB**.
- **The worst case doesn't improve** (-22 dB at 40 MHz). That's expected: what's left is purely N * s * Cgd * vin, the one remaining path.
- It's a clean diagnosis: only one term is left to fight.
"""),
(14, "14:30", """
- **Step 3, the key idea:** one capacitor C_N from Vin to node r.
- It injects s C_N vin into node g through common-gate M_C, opposite in sign to the Cgd current. With C_N about Cgd, they cancel.
- It's passive: zero current, no amplifier bandwidth limit, **except** that the cancellation works only up to f_ceil = gm,C / (2 pi C_N).
"""),
(15, "15:45", """
- The 40 MHz peak is gone, but the result **stalls at -31.3 dB**.
- Above about 30 MHz the tracking loop runs out of gain, so v_r drifts away from v_out.
- The brute-force fix, raising gm,C with current, would need about **770 uA, 2.5x the whole budget**. Trade 3: rejected.
- -> So how do I get 9 dB for free?
"""),
(16, "17:15", """
- **Shrink C_N instead of raising gm,C**: f_ceil = gm,C / (2 pi C_N).
- Change 1: pass gm/Id 10 -> 6.3. Smaller device, half the Cgd, so C_N 1.0 -> 0.62 pF. Costs dropout: 25 -> 51 mV (limit is 300).
- Change 2: AC-bypass the followers. Frees 30 uA, which goes to the tracking pair (60 -> 100 uA).
- Change 3: drop the degeneration resistor for mid-band gain, and add an R_D C_D damper for a 350 MHz peak.
- **Zero extra current: -31.3 -> -40.01 dB.** This is the design insight of the project.
- (Q: details -> backup page 30.)
"""),
(17, "18:15", """
- The final result: **-40.01 dB worst case** over 12 conditions (1.71/1.8/1.89 V; 8/10 mA; current-source and resistive loads), 10 Hz-10 GHz.
- The worst point is 347 MHz at 1.89 V, 8 mA. It rolls off to about -65 dB at 10 GHz, because Cout takes over.
"""),
(18, "18:30", """
- So far the ideal pieces. Now: does it survive being a real circuit? Stability, real bias, start-up.
"""),
(19, "19:45", """
- **C_FF = 8 pF** across the divider sets beta -> 1 above 110 kHz. fu becomes 20.9 MHz, so the load step is +-16.8 mV, and noise drops from 106 to **18.5 nV/rtHz**.
- **R_G = 36 kOhm** from Vin to g: at light load M_REF goes subthreshold and the gate pole falls into crossover. R_G sets a floor. Its 20.7 uA isn't mirrored to the output.
- PM >= **48.9 deg** from 0 to 10 mA (worst case at 1.89 V, 0 mA).
"""),
(20, "21:00", """
- **A debugging story.** The first transistor-level bias made the loop gain collapse to 43.7 dB at -180 deg.
- Cause: the bias was derived from Vout, and with vout/vod about 450 that closed a **positive-feedback loop, T_pos about 71**.
- Fix: a long-channel (L = 1.08 um) cascode referenced to Vout. Loop gain is back to **73.6-93.4 dB at 0 deg** everywhere.
- Trade 8: headroom for gain.
"""),
(21, "21:45", """
- The amplifiers run from Vout, so **Vout = 0 is a stable state**. That's why I need a kick.
- A Vin-powered detector charges both nodes. **18/18 cases** (3 ramps x 2 Vin x 3 loads) settle within 6.3 us.
- Afterwards the kick devices leak < 2 pA, so there's no effect on PSRR or Iq.
"""),
(22, "22:45", """
- Every spec met. **Be upfront about the red margins:** PSRR by 0.01 dB, Iq by 2.9 uA, capacitance at exactly 1 nF.
- That's deliberate: I tuned to the limit at one condition (TT, 27 C). Silicon would need margin (see Limitations).
- 29/29 devices saturated at 1.71 V, 10 mA; all bias is transistor-generated.
"""),
(23, "24:00", """
- **What the PSRR buys a PLL.** The formula in the text: f0 cancels, so I only need the VCO pushing k_n and the PLL bandwidth.
- **Both are taken from the literature, not assumed:** the median of 10 measured LC VCOs (0.86 %/V) and a 2 MHz PLL bandwidth (IBM 10 Gb/s).
- vs the conventional LDO: **8.08 ps -> 43 fs, 188x** (89-249x over the bandwidth range).
- **Say it plainly:** some prior LDOs come out lower. Jitter is set by PSRR near 1-2 MHz, where uF external caps win. The gain is over the conventional LDO under the same budget.
"""),
(24, "24:45", """
- **The differentiation:** the only point at or beyond -40 dB **all the way to 10 GHz**, with **51 mV dropout** (3-6x less) and **no external capacitor**.
- Caveat: prior art is measured silicon over its reported range; this is a TT simulation.
"""),
(25, "25:45", """
- Name the limits before someone else does:
  - dropout traded for Cgd;
  - C_N mismatch: +-10% gives -36 dB, so it needs a trim bank (backup page 31);
  - below 1 mA at 1.89 V, PSRR falls to about -20 dB (still stable);
  - the bias follows V_TH (Iq 228-403 uA for +-25 mV);
  - TT/27 C only, no corners, Monte Carlo or layout.
"""),
(26, "26:30", """
- Three takeaways:
  1. **The idea:** cancel each leak path: mirror for gm, VDS tracking for gds, one passive cap for Cgd.
  2. **The result:** -40.01 dB, 10 Hz-10 GHz, 297 uA, 1 nF.
  3. **The insight:** the last 9 dB came from reallocating current, not adding it (770 uA avoided).
"""),
(27, "27:00", """
- Report (11 pages), LTspice schematic, gm/Id design sheet, scripts. Everything is regenerated from one design file. GitHub link at the bottom.
- **"Thank you, happy to take questions."**
"""),
(28, "", """
- Only if asked. Prior-art LDO references.
"""),
(29, "", """
- Only if asked. Sources for VCO pushing and PLL bandwidth, with three exclusions explained at the bottom. Data: sim/data/vco_literature.csv.
"""),
(30, "", """
- **Backup: the three zero-current changes**, numbers side by side.
- Likely Q: "Why not just add current?" Because 770 uA is needed vs the 300 uA budget. Reallocating 30 uA from the followers did it.
"""),
(31, "", """
- **Backup: C_N sensitivity.** 0.62 pF balances Cgd(V_SD) between 1.71 and 1.89 V.
- +-10% gives -36 dB worst case. A 3-bit trim (40 fF LSB) would recover it.
"""),
(32, "", """
- **Backup: loop gain, PM, line step.** T0 73.6-93.4 dB, fu 20.9 MHz, PM min 48.9 deg, line step -0.35/+0.51 mV.
"""),
(33, "", """
- **Backup: operating point** at the worst headroom corner (1.71 V, 10 mA). Everything saturated, kick devices off.
- Iq breakdown: mirror reference 106.5 + tracking pair 99.7 + error amp 47.5 + R_G 20.7 + rest = 297.1 uA.
"""),
]

# Likely questions -> where to jump (press g, type the page, Enter)
QA = """

---
**Q&A jumps** (g + page): zero-current details **30** - C_N mismatch **31** - Bode/PM **32** - operating point **33** - prior art **9** - stability **19**
"""

SLOT_MIN = 30  # pdfpc -d 30: the timer counts DOWN from 30:00


def countdown(elapsed):
    """'0:30' elapsed -> '29:30', the value pdfpc's countdown timer shows at that moment."""
    m, s = map(int, elapsed.split(":"))
    left = SLOT_MIN * 60 - (m * 60 + s)
    return f"{left // 60}:{left % 60:02d}"


pages = []
for idx, (pg, t, note) in enumerate(NOTES):
    assert pg == idx + 1, pg
    head = f"**[{pg}]  move on at {countdown(t)}**\n" if t else f"**[{pg}]  backup**\n"
    body = head + "\n" + note.strip() + "\n"   # blank line: pdfpc Markdown needs it before a list
    if pg in (27, 30, 31, 32, 33):
        body += QA
    pages.append({"idx": idx, "label": str(pg), "overlay": 0,
                  "forcedOverlay": False, "hidden": False, "note": body})

out = {"pdfpcFormat": 2, "duration": SLOT_MIN, "disableMarkdown": False, "noteFontSize": 20,
       "endSlide": 27, "pages": pages}
Path(__file__).with_name("slides.pdfpc").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"Wrote slides.pdfpc with {len(pages)} notes")
