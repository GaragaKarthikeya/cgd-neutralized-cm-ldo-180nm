# $C_{gd}$-Neutralized Current-Mirror LDO (180-nm CMOS)

**Analog CMOS VLSI Design · Course Project · IIIT Bangalore**  
Author: **Garaga Karthikeya (IMT2024073)**

A fully integrated, **100% real-transistor-biased** low-dropout regulator in 180-nm CMOS that regulates a noisy shared `1.8 V ± 5%` rail down to a quiet `1.4 V ± 1%` supply (`8–10 mA`, stable `0–10 mA`) for an on-chip **SerDes TX PLL VCO** — achieving **`≤ −40.0 dB` broadband PSRR (`10 Hz–10 GHz`)** within **`297.1 µA`** quiescent current and **`1.000 nF`** total on-chip capacitance.

> **Deliverables**  
> 📄 **IEEE Report:** [`report/report.pdf`](report/report.pdf) ·
> 🎞️ **29-Slide Beamer Presentation (+4 backup):** [`presentation/slides.pdf`](presentation/slides.pdf) ([`slides.tex`](presentation/slides.tex)) ·
> 🔌 **LTspice Schematic:** [`design/NCM_LDO.asc`](design/NCM_LDO.asc) ·
> 📊 **$g_m/I_D$ Design Sheet:** [`design_sheet/NCM_LDO_Design.xlsx`](design_sheet/NCM_LDO_Design.xlsx) ·
> ✅ **Verified Metrics:** [`results/specs.json`](results/specs.json)

![Conventional 5T-OTA LDO vs Proposed Cgd-Neutralized Current-Mirror LDO PSRR](ablation/journey/01_cover_hero.png)

---

## Verified Performance (`180-nm TT, 27 °C, 100% Real-Transistor Bias`)

| Specification | Target | Achieved | Margin / Notes |
|---|---|---|---|
| Input supply $V_{\text{IN}}$ | `1.8 V ± 5%` | `1.71 – 1.89 V` | 310 mV low-line headroom |
| Regulated output $V_{\text{OUT}}$ | `1.40 V ± 1%` | `1.3999 – 1.4077 V` | `0–10 mA`, line reg `0.021 mV` |
| **Worst-case PSRR (`10 Hz – 10 GHz`)** | **`≤ −40 dB`** | **`−40.01 dB`** | All 12 corners (`1.71/1.8/1.89 V × 8/10 mA × I/R`) |
| Quiescent current $I_Q$ (`1.8 V, 10 mA`) | `≤ 300 µA` | **`297.1 µA`** | Includes all real bias branches (`0 pA` from `Vref`) |
| Total on-chip capacitance | `≤ 1.000 nF` | **`1.000 nF`** | `924.8 pF` $C_{\text{OUT}}$ + `75.2 pF` internal |
| Dropout voltage (`10 mA`) | `≤ 300 mV` | **`51.2 mV`** | `6×` below limit |
| DC loop gain (`0 – 10 mA`) | — | **`73.6 – 93.4 dB`** | Textbook `0°` DC phase (zero minor positive loop) |
| Phase margin (`0 – 10 mA`) | `≥ 45°` | **`48.9°` min** | `65.5°` at 10 mA, $f_u = 20.9\text{ MHz}$ |
| Spot output noise (`1 MHz`) | `≤ 20 nV/√Hz` | **`18.5 nV/√Hz`** | `105.0 µVrms` (`1 kHz – 100 MHz`) |
| Load step (`8 ↔ 10 mA`, `10 ns`) | `±20 mV` | **`−16.8 / +16.6 mV`** | Worst case across `1.71 – 1.89 V` |
| Line step (`1.71 ↔ 1.89 V`, `10 ns`) | — | **`−0.36 / +0.51 mV`** | `4×` quieter than Stage 3a |
| All-transistor start-up from `0 V` | Starts | **`18 / 18 PASS`** | `0.1 / 10 / 100 µs` ramps, `≤ 6.12 µs` settle |

*All 29 active MOSFETs are verified in saturation at low line (`1.71 V, 10 mA`); both start-up kick devices (`Mku`, `Mku2`) shut off cleanly (`< 2 pA` leakage) once $V_{\text{OUT}}$ regulates.*

---

## How It Works (Step-by-Step Design Intuition)

In a PMOS LDO, supply ripple $v_{\text{in}}$ leaks into $V_{\text{OUT}}$ through three physical paths inside the pass device:

$$i_{\text{leak}} = \underbrace{g_m(v_{\text{in}} - v_g)}_{(1)\text{ gate–source}} + \underbrace{g_{ds}(v_{\text{in}} - v_{\text{out}})}_{(2)\text{ channel}} + \underbrace{sC_{gd}(v_g - v_{\text{out}})}_{(3)\text{ gate–drain}}$$

1. **Why a conventional 5T-OTA LDO fails (`0 dB` hump):** Above loop crossover $f_u$, the pass gate stops tracking $V_{\text{IN}}$ while `1 nF` is too small to shunt ripple across `1–100 MHz` — right in the SerDes VCO jitter band.
2. **Cancel $g_m$ & $g_{ds}$ via a $V_{\text{OUT}}$-clamped $95\times$ current mirror:** Making `Mpass` a $95\times$ copy of `Mref` driven by a high-impedance cascoded sink forces $v_g \approx v_{\text{in}}$ automatically (cancelling $g_m$). A $V_{\text{OUT}}$-powered tracking loop drives cascode `Mc` to clamp reference drain $r = V_{\text{OUT}}$ (matching $V_{SD}$ and cancelling $g_{ds}$).
3. **Neutralize $N\cdot C_{gd}$ at zero extra $I_Q$:** Because $v_g$ moves with $v_{\text{in}}$, `Mpass`'s $C_{gd}$ draws $sC_{gd}v_{\text{in}}$ from node $g$, which the mirror would multiply by $95\times$. Injecting $C_N = 0.62\text{ pF}$ from $V_{\text{IN}}$ directly into clamped node $r$ routes the exact cancelling current through common-gate `Mc` straight to node $g$.
4. **Break the `−31.3 dB` floor to `−40.01 dB` at zero extra current:**
   - Lower pass $g_m/I_D$ (`10 → 6.3`): halves $W_{\text{pass}}$ (`1223 → 599 µm`) and $C_{gd}$ (`0.96 → 0.60 pF`), doubling neutralization bandwidth $f_{\text{ceil}} \approx g_{m,C}/(2\pi C_N)$.
   - AC-bypass the level-shifting followers with $C_{\text{SH}} = 1.0\text{ pF}$, freeing `30 µA` for a `100 µA` single-tail tracking pair.
   - Damp cascode gate `GC` with $R_D/C_D = 1.4\text{ k}\Omega / 2.6\text{ pF}$ to flatten the `100–600 MHz` shelf.
5. **Real-transistor bias & eliminating minor positive feedback:** Naive $V_{\text{OUT}}$-divider biasing of the error-amplifier tail creates an unbroken minor positive-feedback loop ($T_{\text{pos}} \approx 71 > 1$) that collapses broken-loop DC gain to `43.7 dB` at `−180°`. Cascoding the $V_{\text{REF}}$-referenced bias with a **$V_{\text{OUT}}$-referenced PMOS cascode (`vbpc`)** reduces tail coupling $v_{tp}/v_{\text{out}}$ by $\approx 95\times$ (`+0.038 → +0.0004`), restoring `73.6–93.4 dB` gain at `0°` DC phase. A dual-node kick (`Mku` on `OD` + `Mku2` on `Vcn`) guarantees `18/18` start-up from `0 V`.

---

## Repository Guide (Where to Start)

New to the repo? Start with [`report/report.pdf`](report/report.pdf) or the slide walkthrough in [`presentation/slides.pdf`](presentation/slides.pdf), then inspect [`sim/design.py`](sim/design.py) (the single source of truth for every device size) or open [`design/NCM_LDO.asc`](design/NCM_LDO.asc) directly in LTspice.

```text
├── design/                  # Standalone LTspice schematic (NCM_LDO.asc) — open & run .ac PSRR
├── design_sheet/            # Step-by-step gm/Id hand vs. SPICE workbook (NCM_LDO_Design.xlsx)
├── presentation/            # 25-slide (+4 backup) 16:9 LaTeX Beamer deck (slides.tex -> slides.pdf)
├── report/                  # IEEE conference paper (report.tex, circuitikz schematics, report.pdf; reuses the journey figures)
├── ablation/                # Publication-grade forward-ablation figures (journey/ + backup1–3)
├── results/                 # Single verified metrics file (specs.json) consumed by tables & slides
├── models/ & techplots/     # Course-provided 180-nm BSIM3 models & gm/Id lookup workbooks
└── sim/                     # Clean, modular Python + LTspice automation suite:
    ├── design.py            #   ★ Single source of truth for every W, L, R, C
    ├── ncm.py               #   Full 34-MOSFET netlist generator (real cascoded bias + start-up)
    ├── conventional.py      #   5T-OTA baseline LDO for apples-to-apples comparison
    ├── spice.py             #   LTspice batch runner & .raw binary parser
    ├── techplot.py          #   gm/Id techplot interpolator (W, gm*ro, Cgg, Cgd)
    ├── devop.py             #   All-29-MOSFET saturation & headroom auditor
    ├── spec_check.py        #   ★ Full verification suite -> results/specs.json
    ├── startup.py & trip.py #   18-case real-bias 0-V start-up & detector trip-point suite
    ├── make_schematic.py    #   Generates design/NCM_LDO.asc directly from design.py
    ├── check_schematic.py   #   Proves NCM_LDO.asc netlist == Python simulated circuit
    ├── make_design_sheet.py #   Generates design_sheet/NCM_LDO_Design.xlsx (+ xlcheck.py)
    ├── make_figures.py      #   Generates report/figures/*.pdf & *.png
    ├── make_tables.py       #   Generates report/tables/*.tex from specs.json
    ├── ablation.py          #   Stage 0 -> 1 -> 2 -> 3a -> 3b -> 4 circuit builders
    ├── make_cover_hero.py   #   Generates the title-slide / Summary / README hero PSRR plot
    ├── make_journey_figs.py #   Generates the journey plots (Slides 2–21 and report Figs. 1–11)
    ├── make_backup_figs.py  #   Generates Backup B1–B3 plots (Cn sensitivity, bias trap, Bode)
    ├── make_octagon.py      #   Generates the analog-design-octagon overview + per-step badges
    ├── make_jitter_figs.py  #   Supply-induced PLL jitter vs. LDO + prior-art positioning (from data/vco_literature.csv)
    ├── data/vco_literature.csv # Published VCO pushing / SerDes PLL bandwidth values, with source and location
    └── make_deliverables_preview.py # Renders report.pdf, NCM_LDO.asc & Excel previews (Deliverables slide)
```

---

## Reproducing Everything Locally

**Prerequisites:** [LTspice](https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html) (set `LTSPICE_EXE` if not at `C:\Program Files\ADI\LTspice\LTspice.exe`), Python 3.10+ (e.g. via `uv`), and MiKTeX / TeX Live for rebuilding `report.pdf`.

```powershell
# 1. Create environment & install Python dependencies
uv venv
uv pip install numpy matplotlib openpyxl pillow

# 2. Run full verification & regenerate all engineering deliverables
cd sim
..\.venv\Scripts\python.exe spec_check.py          # -> results/specs.json
..\.venv\Scripts\python.exe make_schematic.py      # -> design/NCM_LDO.asc
..\.venv\Scripts\python.exe check_schematic.py     # -> verifies .asc == netlist (0 mismatches)
..\.venv\Scripts\python.exe make_design_sheet.py   # -> design_sheet/NCM_LDO_Design.xlsx
..\.venv\Scripts\python.exe make_figures.py        # -> report/figures/*
..\.venv\Scripts\python.exe make_tables.py         # -> report/tables/*

# 3. Regenerate presentation figures & compile the LaTeX Beamer deck
..\.venv\Scripts\python.exe make_cover_hero.py
..\.venv\Scripts\python.exe make_journey_figs.py
..\.venv\Scripts\python.exe make_backup_figs.py
..\.venv\Scripts\python.exe make_octagon.py
..\.venv\Scripts\python.exe make_jitter_figs.py
..\.venv\Scripts\python.exe make_deliverables_preview.py
cd ..\presentation
pdflatex slides.tex; pdflatex slides.tex           # -> presentation/slides.pdf

# 4. Recompile the IEEE report
cd ..\report
pdflatex report.tex; pdflatex report.tex           # -> report/report.pdf
```

---

## Honest Limitations & Path to Silicon

- **$C_N$ mismatch sensitivity:** Nominal $C_N = 0.62\text{ pF}$ balances $C_{gd}(V_{SD})$ across `1.71–1.89 V`. Under $\pm 10\%$ mismatch, worst-case PSRR degrades from `−40.0 dB` to `−36.0 dB` (still `> 6 dB` better than `−30 dB`). A compact 3-bit MOM/MIM trim bank (`40 fF` LSB, `< 1%` area) recovers `−40 dB` across process variation.
- **Light load at high line (`< 1 mA`, `1.89 V`):** Cascode `Mc` headroom shrinks as $V_g$ rises toward $V_{\text{OUT}}$, degrading PSRR to `−18.5` to `−20.5 dB` outside the active `8–10 mA` PLL load band (while the loop remains unconditionally stable with `≥ 48.9°` PM).
- **Scope of verification (course project):** All results are TT, `27 °C`. Three modelling assumptions bound them:
  - **Bias:** The current sinks are biased by tying their gates directly to `Vref = 0.5 V`, only about `130 mV` above $V_{TH}$, so $I_Q$ depends strongly on threshold voltage. An exploratory `±25 mV` $V_{TH}$ shift gives `228–403 µA`. Silicon would use a reference current ($V_{\text{REF}}/R$ or constant-$g_m$).
  - **Junction caps:** Drain/source junction capacitances are not modelled (no `AD/AS/PD/PS`). Adding them costs about `1 dB` of PSRR.
  - **Reference:** `Vref` is ideal and noiseless, so the noise figure excludes reference noise, which the feedback divider amplifies `2.8×`.
- **Pre-tapeout checklist:** Corner/temperature verification (`FF/SS`, `−40..125 °C`), Monte Carlo mismatch (`Mpass:Mref`, `Cn:Cgd`), an integrated bandgap reference, and post-layout parasitic extraction.

---

## Key References

1. M. El-Nozahi *et al.*, "High PSR low drop-out regulator with feed-forward ripple cancellation technique," *IEEE J. Solid-State Circuits*, vol. 45, no. 3, pp. 565–577, Mar. 2010.
2. C.-J. Park, M. Onabajo, and J. Silva-Martinez, "External capacitor-less low drop-out regulator with 25 dB superior power supply rejection in the 0.4–4 MHz range," *IEEE J. Solid-State Circuits*, vol. 49, no. 2, pp. 486–501, Feb. 2014.
3. S. Iriarte and A. Marinas, "High power supply rejection ratio (PSRR) and low dropout regulator," U.S. Patent 8,928,296 B2, Jan. 2015 (Analog Devices, Inc.).
4. Y. Lim *et al.*, "An external capacitorless low-dropout regulator with high PSR at all frequencies from 10 kHz to 1 GHz using an adaptive supply-ripple cancellation technique," *IEEE J. Solid-State Circuits*, vol. 53, no. 9, pp. 2675–2685, Sep. 2018.
5. J.-G. Lee and H.-S. Kim, "A fully integrated, domino-like-buffered LDO regulator with high power-supply rejection across the full frequency spectrum," *IEEE J. Solid-State Circuits*, vol. 59, no. 12, pp. 4088–4100, Dec. 2024.
6. Y.-J. Choe, H. Nam, and J.-D. Park, "A low-dropout regulator with PSRR enhancement through feed-forward ripple cancellation technique in 65 nm CMOS process," *Electronics*, vol. 9, no. 1, p. 146, Jan. 2020.
