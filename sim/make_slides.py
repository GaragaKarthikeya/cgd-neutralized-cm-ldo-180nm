"""Generate the 24-slide Defense-Grade Journey PowerPoint deck:
  presentation/Cgd_Neutralized_Current_Mirror_LDO.pptx

Bespoke editorial hardware palette: Deep Forest Pine (#1B4D3E) + Muted Terracotta (#A63A2B)
+ Warm Charcoal (#18181B) + Warm Paper Stone (#F7F6F3) on crisp white 16:9 slides.

Structure (21 Core Slides + 3 Trap-Door Q&A Backups):
  Slide 1       : Title + Hero PSRR Hook Visual
  Slide 2       : 5-Act Presentation Roadmap / Agenda
  Slides 3-4    : Motivation (System + PLL Blind Spot; 104x Quieter Transient Proof)
  Slide 5       : Literature Survey & Topology Selection (Verified IEEE JSSC / Patent Prior Art [1]-[5])
  Slides 6-13   : Forward Ablation Stages 0 -> 1 -> 2 -> 3a (Intuition Schematic -> SPICE Result)
  Slides 14-15  : Stage 3b — Breaking -40 dB at Fixed 300 uA via 3 Zero-Power Trades
  Slides 16-18  : Stage 4 — Loop Closure (Cff, Rg), Real-Bias Positive-Feedback Trap, 18/18 Real Start-Up
  Slide 19      : Final Scorecard, Trade-Offs & Honest Path to Silicon
  Slide 20      : Open-Source Deliverables & Reproducibility (GitHub, Updated report.pdf, LTspice, Excel, Python)
  Slide 21      : References [1]-[6] (IEEE Format)
  Slides 22-24  : Trap-Door Q&A Backups (B1 Cn Mismatch, B2 Bode/PM/Line-Step, B3 29-MOSFET Audit & Iq Budget)
"""
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).resolve().parents[1]
ABL = ROOT / 'ablation'
JRN = ABL / 'journey'
OUT_DIR = ROOT / 'presentation'
OUT_DIR.mkdir(exist_ok=True)
OUT_PPTX = OUT_DIR / 'Cgd_Neutralized_Current_Mirror_LDO.pptx'

# Bespoke editorial hardware palette (zero generic AI blue)
C_INK   = RGBColor(0x18, 0x18, 0x1B)   # Warm Charcoal
C_SUB   = RGBColor(0x52, 0x52, 0x5B)   # Slate Graphite
C_MUTED = RGBColor(0xA1, 0xA1, 0xAA)   # Muted Stone
C_RULE  = RGBColor(0xE4, 0xE2, 0xDC)   # Warm Hairline
C_PINE  = RGBColor(0x1B, 0x4D, 0x3E)   # Deep Forest Pine (primary accent)
C_RUST  = RGBColor(0xA6, 0x3A, 0x2B)   # Muted Terracotta (problem/baseline)
C_STONE = RGBColor(0xF7, 0xF6, 0xF3)   # Warm Paper Stone (subtle card/row fill)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = 'Arial'
W_SLIDE = Inches(13.333)
H_SLIDE = Inches(7.5)
N_CORE = 21


def set_bg_white(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = C_WHITE


def add_rect(slide, x, y, w, h, fill_rgb, line_rgb=None, line_pt=0.75):
    from pptx.oxml import parse_xml
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.shadow.inherit = False
    spPr = sh._element.spPr
    for el in spPr.findall('{http://schemas.openxmlformats.org/drawingml/2006/main}effectLst'):
        spPr.remove(el)
    spPr.append(parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if line_rgb is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line_rgb
        sh.line.width = Pt(line_pt)
    return sh


def add_textbox(slide, x, y, w, h, text, size=12, bold=False, color=C_INK, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_header_footer(slide, title, kicker, page_str):
    add_textbox(slide, Inches(0.55), Inches(0.24), Inches(10.55), Inches(0.64),
                title, size=20.0, bold=True, color=C_INK, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(slide, Inches(11.10), Inches(0.28), Inches(1.68), Inches(0.45),
                kicker, size=9.5, bold=True, color=C_PINE if not kicker.startswith('BACKUP') else C_SUB,
                align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
    add_rect(slide, Inches(0.55), Inches(0.94), Inches(12.23), Inches(0.014), C_RULE)
    add_textbox(slide, Inches(0.55), Inches(7.10), Inches(9.5), Inches(0.28),
                'Cgd-Neutralized Current-Mirror LDO  ·  180-nm CMOS  ·  Garaga Karthikeya (IMT2024073)',
                size=8.5, color=C_MUTED)
    add_textbox(slide, Inches(11.5), Inches(7.10), Inches(1.28), Inches(0.28),
                page_str, size=8.5, color=C_SUB, align=PP_ALIGN.RIGHT)


def add_takeaway(slide, label, body):
    y0 = Inches(6.28)
    h0 = Inches(0.58)
    add_rect(slide, Inches(0.55), y0, Inches(0.045), h0, C_PINE)
    tb = slide.shapes.add_textbox(Inches(0.72), y0 - Inches(0.02), Inches(12.05), h0 + Inches(0.04))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r1 = p.add_run()
    r1.text = label + '  '
    r1.font.name = FONT; r1.font.size = Pt(11.3); r1.font.bold = True; r1.font.color.rgb = C_PINE
    r2 = p.add_run()
    r2.text = body
    r2.font.name = FONT; r2.font.size = Pt(11.3); r2.font.bold = False; r2.font.color.rgb = C_INK


def place_picture_fit(slide, img_path, x, y, max_w, max_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = max_w / max_h
    if aspect > box_aspect:
        w = max_w; h = w / aspect
        px = x; py = y + (max_h - h) / 2
    else:
        h = max_h; w = h * aspect
        px = x + (max_w - w) / 2; py = y
    slide.shapes.add_picture(str(img_path), px, py, width=w, height=h)


def make_visual_slide(prs, title, kicker, page_num, img_path, take_label, take_body, notes):
    page_str = f'{page_num} / {N_CORE}' if isinstance(page_num, int) else page_num
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl)
    add_header_footer(sl, title, kicker, page_str)
    place_picture_fit(sl, img_path, Inches(0.45), Inches(1.06), Inches(12.43), Inches(5.08))
    add_takeaway(sl, take_label, take_body)
    add_notes(sl, notes)
    return sl


def style_cell(cell, text, size=9.5, bold=False, color=C_INK, align=PP_ALIGN.LEFT, fill=None):
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.09); cell.margin_right = Inches(0.09)
    cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill
    else:
        cell.fill.background()
    tf = cell.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text; r.font.name = FONT
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color


def build_deck():
    prs = Presentation()
    prs.slide_width = W_SLIDE
    prs.slide_height = H_SLIDE

    # =========================================================================
    # SLIDE 1: Title Slide WITH Hero PSRR Hook Figure on the Right
    # =========================================================================
    sl1 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl1)
    add_rect(sl1, Inches(0), Inches(0), W_SLIDE, Inches(0.08), C_PINE)

    # Left column: Title, context, 2x2 metric grid, author
    add_textbox(sl1, Inches(0.65), Inches(0.82), Inches(6.2), Inches(0.32),
                'ANALOG CMOS VLSI DESIGN  ·  COURSE PROJECT  ·  IIIT BANGALORE',
                size=9.8, bold=True, color=C_PINE)
    add_textbox(sl1, Inches(0.65), Inches(1.28), Inches(6.3), Inches(1.85),
                'A Cgd-Neutralized\nCurrent-Mirror LDO\nfor SerDes VCO Supplies',
                size=31, bold=True, color=C_INK)
    add_textbox(sl1, Inches(0.65), Inches(3.22), Inches(6.2), Inches(0.62),
                '180-nm CMOS · 1.8 V (±5%) to 1.4 V (±1%) · 8–10 mA Load\nFrom 0-dB 5T-OTA Peaking to −40 dB Broadband PSRR',
                size=12.2, color=C_SUB)
    add_rect(sl1, Inches(0.65), Inches(4.02), Inches(6.05), Inches(0.015), C_RULE)

    # Clean 2x2 key-metric strip
    metrics = [
        ('−40.0 dB', 'Worst PSRR (10 Hz–10 GHz, 12 corners)'),
        ('297 µA',   'Quiescent current (100% real bias)'),
        ('1.000 nF', 'Total on-chip capacitance'),
        ('51 mV',    'Dropout @ 10 mA (310 mV headroom)'),
    ]
    for i, (val, desc) in enumerate(metrics):
        col = i % 2; row = i // 2
        mx = Inches(0.65 + col * 3.10)
        my = Inches(4.24 + row * 0.96)
        add_textbox(sl1, mx, my, Inches(2.9), Inches(0.42), val, size=20, bold=True, color=C_PINE)
        add_textbox(sl1, mx, my + Inches(0.42), Inches(2.9), Inches(0.40), desc, size=8.8, color=C_SUB)

    add_textbox(sl1, Inches(0.65), Inches(6.36), Inches(6.2), Inches(0.58),
                'Garaga Karthikeya (IMT2024073)\nInstructor: Prof. Sakshi  ·  LTspice (180-nm BSIM3, TT, 27 °C)',
                size=10.5, color=C_INK)

    # Right column: Hero PSRR hook visual (immediate visual punch!)
    add_rect(sl1, Inches(7.05), Inches(0.85), Inches(5.75), Inches(5.78), C_STONE, line_rgb=C_RULE, line_pt=0.8)
    add_textbox(sl1, Inches(7.28), Inches(1.00), Inches(5.30), Inches(0.45),
                'Broadband Supply Rejection: 5T-OTA vs. Proposed LDO',
                size=11.0, bold=True, color=C_INK)
    place_picture_fit(sl1, JRN / '01_cover_hero.png', Inches(7.18), Inches(1.48), Inches(5.48), Inches(4.45))
    add_textbox(sl1, Inches(7.28), Inches(6.05), Inches(5.30), Inches(0.46),
                '−54 dB quieter right at the 2.8 MHz 5T-OTA hump; ≤ −40 dB across 10 Hz–10 GHz without off-chip capacitance.',
                size=8.8, color=C_SUB)

    add_notes(sl1, (
        "OPENING (~30 s):\n"
        "- Point straight to the hero plot on the right: this is what happens when you power a SerDes VCO from a conventional 5T-OTA LDO (red dashed, 0 dB hump right in the VCO jitter band) versus our Cgd-neutralized current-mirror LDO (deep green, <= -40 dB broadband inside 1 nF and 297 uA).\n"
        "- Today I'll walk through the actual design journey: the literature trade-offs, every physical wall I hit, the assumptions I made to move past them, and the real-transistor bias & start-up lessons learned."
    ))

    # =========================================================================
    # SLIDE 2: Visual 5-Act Presentation Roadmap / Agenda
    # =========================================================================
    sl2 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl2)
    add_header_footer(sl2, 'Presentation Roadmap: A Five-Act Design Journey', 'AGENDA', f'2 / {N_CORE}')

    acts = [
        ('01', 'Motivation &\nLiterature Survey', 'Slides 3–5',
         'SerDes 1–500 MHz PLL blind spot, upfront constraints, and why prior art [1]–[5] led to a VDS-matched mirror.',
         'Target: ≤ −40 dB'),
        ('02', 'Killing the Three\nPass-FET Leaks', 'Slides 6–13',
         'Forward ablation: 5T-OTA → Mirror (gm) → Regulated Cascode (gds) → CN Neutralization (Cgd).',
         '0 → −31.4 dB'),
        ('03', 'Breaking the\n−40 dB Floor', 'Slides 14–15',
         'Diagnosing the 265 MHz ceiling and applying 3 zero-power design trades instead of burning 770 µA.',
         '−31.4 → −40.0 dB'),
        ('04', 'Closing the\nReal Chip', 'Slides 16–18',
         'Cff (noise/step), Rg (0–10 mA stability), catching the real-bias positive-feedback trap, and 18/18 start-up.',
         'T0: 44 → 86 dB, 0°'),
        ('05', 'Scorecard, Repo\n& References', 'Slides 19–21 + B1–B3',
         'Final trade-offs, honest silicon limits, open-source GitHub deliverables + report.pdf, and Q&A backups.',
         '297 µA · 1.000 nF'),
    ]

    col_w = Inches(2.26); gap = Inches(0.23); x_start = Inches(0.55)
    card_y = Inches(1.52); hdr_h = Inches(0.46); body_h = Inches(3.86)
    C_SAGE_TXT = RGBColor(0xD4, 0xE6, 0xDF)

    for i, (num, title_a, rng, desc_a, badge) in enumerate(acts):
        cx = x_start + i * (col_w + gap)
        # Card body (Warm Stone, crisp 0.8 pt rule, no shadow)
        add_rect(sl2, cx, card_y + hdr_h, col_w, body_h, C_STONE, line_rgb=C_RULE, line_pt=0.8)
        # Integrated Deep Forest Pine header bar: act number on left, slide range on right
        add_rect(sl2, cx, card_y, col_w, hdr_h, C_PINE)
        add_textbox(sl2, cx + Inches(0.14), card_y, Inches(0.45), hdr_h,
                    num, size=13.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(sl2, cx + Inches(0.56), card_y, col_w - Inches(0.68), hdr_h,
                    rng, size=8.5, bold=True, color=C_SAGE_TXT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

        # Clean arrow in the gap between act headers (never touches any text)
        if i < len(acts) - 1:
            add_textbox(sl2, cx + col_w, card_y, gap, hdr_h,
                        '→', size=12, bold=True, color=C_MUTED, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

        # Act title
        add_textbox(sl2, cx + Inches(0.16), card_y + hdr_h + Inches(0.20), col_w - Inches(0.32), Inches(0.72),
                    title_a, size=12.6, bold=True, color=C_INK)
        # Thin divider rule
        add_rect(sl2, cx + Inches(0.16), card_y + hdr_h + Inches(1.00), col_w - Inches(0.32), Inches(0.012), C_RULE)
        # Act description
        add_textbox(sl2, cx + Inches(0.16), card_y + hdr_h + Inches(1.16), col_w - Inches(0.32), Inches(1.85),
                    desc_a, size=10.0, color=C_SUB)
        # Bottom metric outcome pill
        pill_y = card_y + hdr_h + body_h - Inches(0.62)
        add_rect(sl2, cx + Inches(0.16), pill_y, col_w - Inches(0.32), Inches(0.44), C_WHITE, line_rgb=C_PINE, line_pt=0.85)
        add_textbox(sl2, cx + Inches(0.16), pill_y, col_w - Inches(0.32), Inches(0.44),
                    badge, size=9.8, bold=True, color=C_PINE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_takeaway(sl2, 'Presentation Format:',
                 'Every architectural stage separates circuit intuition (prediction first) from the LTspice experiment (result + next bottleneck). Please interrupt anywhere to dig deeper.')
    add_notes(sl2, "AGENDA (~20 s): Give the 5-act shape of the talk so everyone knows where we are going and invite interruptions at any stage.")

    # =========================================================================
    # ACT 1: MOTIVATION & LITERATURE SURVEY (SLIDES 3 - 5)
    # =========================================================================
    make_visual_slide(
        prs,
        title='Why We Need This: The Uncorrected 1–500 MHz SerDes PLL Jitter Band',
        kicker='01 MOTIVATION',
        page_num=3,
        img_path=JRN / '02_system_blindspot.png',
        take_label='Upfront Assumptions:',
        take_body='310 mV headroom rules out a series isolator; ≤ 1 nF on chip rules out passive RC filtering — so supply ripple inside 1–500 MHz must be actively cancelled [1]–[4].',
        notes="ACT 1 · SLIDE 3 (~90 s): System problem, VCO spur physics, PLL blind spot (1-500 MHz), and explicit upfront headroom + capacitance assumptions."
    )

    make_visual_slide(
        prs,
        title='What the VCO Actually Sees: 104× Quieter Supply on Identical Voltage Scale',
        kicker='01 MOTIVATION',
        page_num=4,
        img_path=JRN / '03_transient_proof.png',
        take_label='Time-Domain Proof:',
        take_body='With 140 mVpp of 3.5 + 50 MHz ripple injected on Vin, a conventional 5T-OTA leaks 54.6 mVpp directly to the VCO; our proposed design holds ripple to 0.53 mVpp.',
        notes="ACT 1 · SLIDE 4 (~45 s): Let the identical-scale transient waveform sink in before asking how prior literature tackles this."
    )

    # =========================================================================
    # SLIDE 5: Literature Survey & Topology Selection (Verified IEEE Prior Art)
    # =========================================================================
    sl5 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl5)
    add_header_footer(sl5, 'Literature Survey: Why Existing High-PSR LDOs Did Not Fit Our Constraints',
                      '01 LITERATURE', f'5 / {N_CORE}')

    lit_hdr = ['Work / Architecture', 'Node & Cout', 'Reported PSRR', 'Iq', 'Why Suitable / Rejected for Our 180-nm Spec']
    lit_rows = [
        ('El-Nozahi et al., JSSC 2010 [1]\nFeed-Forward Ripple Cancel (FFRC)',
         '130 nm\n4 µF (off-chip)', '≤ −56 dB\nup to 10 MHz', '50 µA',
         'Requires bulky 4 µF off-chip ceramic cap; violates our ≤ 1 nF fully on-chip SoC budget.'),
        ('Park et al., JSSC 2014 [2]\nReplica External-Capless LDO',
         '180 nm\nCap-less', '≤ −56 dB\nup to 4 MHz', '80 µA',
         'Excellent up to 4 MHz, but lacks broadband suppression across 10–500 MHz SerDes harmonics.'),
        ('Lim et al., JSSC 2018 [4]\nAdaptive Body-Gate ASRC',
         '65 nm\n240 pF', '≤ −36 dB\n10 kHz–1 GHz', 'Low-Iq\nadaptive',
         'Broadband to 1 GHz, but PMOS body-injection needs adaptive tuning loop + risks well-diode forward bias; −36 dB < −40 dB.'),
        ('Lee & Kim, JSSC 2024 [5]\nDomino-Like-Buffered (DLB)',
         '28 nm\n50 pF', '≤ −28 dB\n10 Hz–1 GHz', 'Low-Iq\nOPD',
         'Recent 28-nm multi-stage buffered OPD LDO; achieves −28 dB (still 12 dB above our −40 dB target).'),
        ('Iriarte & Marinas, US8928296 [3]\nRegulated-Cascode Mirror LDO',
         'General\nCMOS', 'Cancels gm\nand gds', 'Mirror\nratio N',
         'Fits 310 mV headroom (unlike NMOS follower / series cascode); leaves N·Cgd HF hump → our exact starting point.'),
        ('This Work (180 nm, LTspice)\nCgd-Neutralized Mirror LDO',
         '180 nm\n1.000 nF', '≤ −40.0 dB\n10 Hz–10 GHz', '297 µA\n(real bias)',
         'Extends [3] with CN neutralization + 3 zero-power floor-breaking trades inside 1 nF & 300 µA (TT sim vs silicon [1]–[5]).'),
    ]
    tl = sl5.shapes.add_table(len(lit_rows) + 1, 5, Inches(0.55), Inches(1.16), Inches(12.23), Inches(4.92)).table
    for j, cw in enumerate([Inches(2.85), Inches(1.30), Inches(1.62), Inches(1.08), Inches(5.38)]):
        tl.columns[j].width = cw
    for j, h in enumerate(lit_hdr):
        style_cell(tl.cell(0, j), h, size=9.4, bold=True, color=C_WHITE,
                   align=PP_ALIGN.LEFT if j in (0, 4) else PP_ALIGN.CENTER, fill=C_PINE)
    for i, rdata in enumerate(lit_rows, start=1):
        is_us = (i == len(lit_rows))
        bg = RGBColor(0xED, 0xF3, 0xF0) if is_us else (C_STONE if i % 2 == 1 else C_WHITE)
        for j, val in enumerate(rdata):
            style_cell(tl.cell(i, j), val, size=8.8, bold=(is_us or j == 0),
                       color=C_PINE if is_us else (C_INK if j == 0 else C_SUB),
                       align=PP_ALIGN.LEFT if j in (0, 4) else PP_ALIGN.CENTER, fill=bg)

    add_takeaway(sl5, 'Decision From Literature:',
                 '310 mV headroom rules out an NMOS follower (needs charge pump → VCO spurs) or series isolator; we built on the VDS-matched mirror [3] and added capacitive Cgd neutralization to cover 10 Hz–10 GHz inside 1 nF.')
    add_notes(sl5, (
        "ACT 1 · SLIDE 5 (~75 s — SHOW RESEARCH DEPTH):\n"
        "- First rule out the two textbook shortcuts: (a) NMOS pass FET needs Vg ~ 2.1 V > 1.71 V (charge pump = switching spurs into VCO!), (b) series cascode/pre-regulator eats too much of our 310 mV headroom.\n"
        "- Walk Prof. Sakshi through the 4 canonical IEEE JSSC high-PSR PMOS families:\n"
        "  • El-Nozahi JSSC 2010 [1] invented FFRC (-56 dB to 10 MHz) — requires 4 uF off-chip cap.\n"
        "  • Park/Silva-Martinez JSSC 2014 [2] went cap-less in 180 nm (-56 dB to 4 MHz, 80 uA) — misses 10–500 MHz SerDes band.\n"
        "  • Lim JSSC 2018 [4] hit -36 dB (10 kHz–1 GHz) in 65 nm — uses PMOS N-well body injection + adaptive tuning loop (well-capacitance & forward-bias risk on large ripple, and -36 dB < -40 dB).\n"
        "  • Lee & Kim JSSC 2024 [5] hit -28 dB (10 Hz–1 GHz) in 28 nm with 50 pF using domino-like buffered OPD.\n"
        "  • ADI's US 8,928,296 [3] showed how a regulated-cascode current mirror cancels gm & gds in a single PMOS pass stage.\n"
        "- Be transparent: [1]–[5] are measured silicon; ours is 180-nm TT LTspice (mismatch & PVT addressed on Slide 19 & B1)."
    ))

    # =========================================================================
    # ACT 2: KILLING THE 3 PASS-FET LEAKS ONE BY ONE (SLIDES 6 - 13)
    # =========================================================================
    make_visual_slide(
        prs,
        title='Stage 0 (Intuition): Where Does Supply Ripple Actually Enter a PMOS LDO?',
        kicker='02 STAGE 0 · BASELINE',
        page_num=6,
        img_path=JRN / '04_stage0_schem.png',
        take_label='Three Physical Paths:',
        take_body='Every bit of ripple reaching Vout enters through three terms on Mpass: transconductance gm(vin − vg), output conductance gds(vin − vout), and gate-drain capacitance s·Cgd(vg − vout).',
        notes="ACT 2 · SLIDE 6 (~75 s): Point to the 3 terracotta arrows on Mpass (gm, gds, Cgd) and ask which fails first before clicking."
    )

    make_visual_slide(
        prs,
        title='Stage 0 (SPICE): Near Crossover, Gate Error Peaks and gm Drives a 0 dB Hump',
        kicker='02 STAGE 0 · RESULT',
        page_num=7,
        img_path=JRN / '05_stage0_plots.png',
        take_label='Diagnosis:',
        take_body='At fu = 2.8 MHz, the error-amp gate error |(vin − vg)/vin| peaks at −18 dB; multiplied by Mpass intrinsic voltage gain (+18 dB), 100% of Vin ripple appears at Vout.',
        notes="ACT 2 · SLIDE 7 (~60 s): -18 dB gate error x +18 dB pass-FET gain = exact 0 dB output hump at 2.8 MHz."
    )

    make_visual_slide(
        prs,
        title='Stage 1 (Intuition): Kill gm by Turning the Pass Stage Into a Current Mirror',
        kicker='02 STAGE 1 · IDEA',
        page_num=8,
        img_path=JRN / '06_stage1_schem.png',
        take_label='Circuit Intuition:',
        take_body='Driving Mpass as the 95× leg of a diode-connected PMOS mirror clamps Vsg to Iref — forcing gate g to track Vin 1:1 automatically without waiting for the error amplifier [3].',
        notes="ACT 2 · SLIDE 8 (~75 s): Pure intuition before showing SPICE — predict that the 0 dB hump vanishes, while unequal VSD leaves gds and N*Cgd."
    )

    make_visual_slide(
        prs,
        title='Stage 1 (SPICE): The 0 dB Hump Vanishes — Exposing gds Mismatch and N·Cgd',
        kicker='02 STAGE 1 · RESULT',
        page_num=9,
        img_path=JRN / '07_stage1_plots.png',
        take_label='Diagnosis:',
        take_body='Gate g now tracks Vin flat through crossover (panel b), collapsing the 0 dB peak to −24.4 dB — but unequal VSD leaves DC stuck at −55 dB and a 36 MHz peak.',
        notes="ACT 2 · SLIDE 9 (~60 s): Prediction confirmed. Now eliminate the Vsd mismatch between Mref and Mpass."
    )

    make_visual_slide(
        prs,
        title='Stage 2 (Intuition): Kill gds with Regulated-Cascode VDS Tracking [3]',
        kicker='02 STAGE 2 · IDEA',
        page_num=10,
        img_path=JRN / '08_stage2_schem.png',
        take_label='Circuit Intuition:',
        take_body='Inserting cascode Mc below Mref and driving its gate with a Vout-powered tracking amplifier locks Vr = Vout — matching both VSG and VSD so gds cancels [3].',
        notes="ACT 2 · SLIDE 10 (~75 s): Walk through Mc + TA powered from Vout (zero direct Vin coupling into TA). Predict DC drops to -80 dB, isolating N*Cgd."
    )

    make_visual_slide(
        prs,
        title='Stage 2 (SPICE): DC Plunges to −80 dB — Leaving One Clean N·Cgd Peak at 40 MHz',
        kicker='02 STAGE 2 · RESULT',
        page_num=11,
        img_path=JRN / '09_stage2_plots.png',
        take_label='Diagnosis:',
        take_body='With gds cancelled, DC reaches −80 dB and 1 MHz reaches −50 dB — isolating Leak #3: capacitive gate current stolen from Mref gets multiplied N× into a −23 dB peak at 40 MHz.',
        notes="ACT 2 · SLIDE 11 (~60 s): Only one leak left — high-frequency displacement current into gate g multiplied by N=95."
    )

    make_visual_slide(
        prs,
        title='Stage 3a (Intuition): Kill Cgd by Injecting Neutralization Current Through CN',
        kicker='02 STAGE 3a · IDEA',
        page_num=12,
        img_path=JRN / '10_stage3a_schem.png',
        take_label='Circuit Intuition:',
        take_body='Connecting one small capacitor CN from Vin to node r injects s·CN·vin straight through Mc into gate g — feeding Mpass Cgd directly so Mref sees zero HF current error.',
        notes="ACT 2 · SLIDE 12 (~75 s): Trace Vin -> CN -> r -> Mc -> gate g. Note the inherent physical speed limit f_ceil = gm,C / (2*pi*CN) ~ 265 MHz."
    )

    make_visual_slide(
        prs,
        title='Stage 3a (SPICE): First Pass Beats −30 dB — Then Hits a Flat −31.4 dB Wall',
        kicker='02 STAGE 3a · THE WALL',
        page_num=13,
        img_path=JRN / '11_stage3a_plots.png',
        take_label='The Turning Point:',
        take_body='Above 30 MHz the tracking amp loses gain, node r lifts off Vout, and Cgs,C bootstraps gc — stalling PSRR at −31.4 dB. Scaling current for −40 dB would burn ~770 µA (2.5× over budget).',
        notes="ACT 2 · SLIDE 13 (~90 s — THE CLIMAX SETUP): Show why brute-force current scaling fails the 300 uA budget, then pivot to trading surplus margin."
    )

    # =========================================================================
    # ACT 3: BREAKING -40 dB AT FIXED 300 uA (SLIDES 14 - 15)
    # =========================================================================
    make_visual_slide(
        prs,
        title='Stage 3b (Breakthrough): Three Zero-Power Trades to Break the −40 dB Floor',
        kicker='03 OPTIMIZATION',
        page_num=14,
        img_path=JRN / '12_stage3b_levers.png',
        take_label='Design Insight:',
        take_body='Instead of burning 770 µA, we traded surplus dropout margin (25 → 51 mV vs 300 mV spec) to halve Cgd/CN, AC-bypassed the level shifters to reallocate 23 µA for free, and damped gc.',
        notes="ACT 3 · SLIDE 14 (~90 s): Shrink the denominator CN instead of scaling gm,C; bypass Mfo/Mfr with Csh=1pF; drop Rdeg and add Rd/Cd damper on gc."
    )

    make_visual_slide(
        prs,
        title='Stage 3b (SPICE): −40.01 dB Across All 12 Line/Load Corners Inside 297 µA',
        kicker='03 OPTIMIZATION · RESULT',
        page_num=15,
        img_path=JRN / '13_stage3b_plots.png',
        take_label='Payoff:',
        take_body='Every single one of the 12 corners (1.71/1.8/1.89 V × 8/10 mA × current/resistive load) stays strictly ≤ −40.01 dB from 10 Hz to 10 GHz inside 297.2 µA and 1.000 nF.',
        notes="ACT 3 · SLIDE 15 (~60 s): Red dashed (-31.4 dB) -> Deep green 12-corner envelope (-40.01 dB worst). Jump to B1 if asked about Cn mismatch."
    )

    # =========================================================================
    # ACT 4: MAKING IT A REAL CHIP (SLIDES 16 - 18)
    # =========================================================================
    make_visual_slide(
        prs,
        title='Stage 4a (Closure): Cff Fixes Load-Step & Noise; Rg Stabilizes No-Load Operation',
        kicker='04 CLOSURE · LOOP',
        page_num=16,
        img_path=JRN / '14_cff_rg.png',
        take_label='Loop Closure:',
        take_body='Cff = 8 pF removes the divider pole and 1/β noise boost (step −44.5 → −16.8 mV, noise 106 → 18.5 nV/√Hz); Rg = 36 kΩ keeps gate pole above fu down to 0 mA (PM ≥ 49.0°).',
        notes="ACT 4 · SLIDE 16 (~75 s): Walk through load step, noise (5.7x drop), and light-load stability via Rg=36k."
    )

    make_visual_slide(
        prs,
        title='Stage 4b (Real-Bias Discovery): Catching & Fixing the Self-Bias Positive-Feedback Trap',
        kicker='04 CLOSURE · REAL BIAS',
        page_num=17,
        img_path=ABL / 'backup2_bias_trap.png',
        take_label='Key Analog Lesson:',
        take_body='A naive Vout-divider bias created a minor positive-feedback loop (Tpos ≈ 71, flipping DC phase to −180°); referencing NMOS sinks to Vref (0 pA DC) and PMOS cascode vbpc to Vout restored T0 = 86.2 dB, 0°.',
        notes="ACT 4 · SLIDE 17 (~90 s): Explain why A(out/od)=450 V/V turns small bias gds into Tpos>1, and why PMOS cascode gate vbpc MUST track Vout 1:1."
    )

    make_visual_slide(
        prs,
        title='Stage 4c (Power-Up): 100% Real-Transistor Start-Up From 0 V Across All 18 Cases',
        kicker='04 CLOSURE · START-UP',
        page_num=18,
        img_path=JRN / '16_startup_real.png',
        take_label='Zero Behavioral Sources:',
        take_body='Because both amps and bias run from Vout, Vout = 0 is a dead state; a 5-transistor Vin-powered kick charges od (Mku) and vcn (Mku2), settles 18/18 cases in ≤ 6.1 µs, then shuts off to < 1 pA.',
        notes="ACT 4 · SLIDE 18 (~60 s): Zero .nodeset, zero behavioral bias sources — all 18 ramp/line/load combinations lock cleanly and kick shuts off to <1 pA."
    )

    # =========================================================================
    # ACT 5: SCORECARD, DELIVERABLES & REFERENCES (SLIDES 19 - 21)
    # =========================================================================
    sl19 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl19)
    add_header_footer(sl19, 'Final Scorecard, Engineering Trade-Offs & Honest Path to Silicon',
                      '05 SUMMARY', f'19 / {N_CORE}')

    headers = ['Specification', 'Target', 'Stage 3a (First Pass)', 'Final Proposed LDO']
    rows_data = [
        ('Vout (0–10 mA, 1.71–1.89 V)',    '1.40 V ± 1%',     '1.400–1.407 V',       '1.3999–1.4077 V'),
        ('Worst PSRR (10 Hz–10 GHz, 12x)', '≤ −40 dB',        '−31.3 dB  (−30 spec)', '−40.01 dB  (PASS)'),
        ('DC Loop Gain / Phase (0–10 mA)', '—',               '75–85 dB (ideal bias)', '74.7–120 dB, 0° (real)'),
        ('Quiescent Current Iq',           '≤ 300 µA',        '289 µA (ideal bias)', '297.2 µA (100% real)'),
        ('Total On-Chip Capacitance',      '≤ 1.000 nF',      '1.000 nF',            '1.000 nF'),
        ('Dropout at 10 mA',               '≤ 300 mV',        '25 mV',               '51.2 mV  (traded for Cgd)'),
        ('Min Phase Margin (0–10 mA)',     '≥ 45°',           '48.9°',               '49.0°  (fu = 20.9 MHz)'),
        ('Output Noise @ 1 MHz',           '≤ 20 nV/√Hz',     '18.4 nV/√Hz',         '18.5 nV/√Hz'),
        ('Load Step (8↔10 mA, 10 ns)',     '±20 mV',          '±17.0 mV',            '−16.8 / +16.6 mV'),
        ('Line Step (1.71↔1.89 V, 10 ns)', '—',               '−2.0 / +2.1 mV',      '−0.36 / +0.51 mV (4×)'),
        ('Power-Up from 0 V (18 cases)',   'Clean start',     'Behavioral bias',     '18/18 real bias (≤ 6.1 µs)'),
    ]
    tbl = sl19.shapes.add_table(len(rows_data) + 1, 4, Inches(0.55), Inches(1.16), Inches(7.75), Inches(4.98)).table
    for j, cw in enumerate([Inches(2.80), Inches(1.28), Inches(1.78), Inches(1.89)]):
        tbl.columns[j].width = cw
    for j, h in enumerate(headers):
        style_cell(tbl.cell(0, j), h, size=9.5, bold=True, color=C_WHITE,
                   align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER, fill=C_PINE)
    for i, rdata in enumerate(rows_data, start=1):
        bg = C_STONE if i % 2 == 1 else C_WHITE
        for j, val in enumerate(rdata):
            is_hi = (i in (2, 4, 10, 11) and j == 3)
            style_cell(tbl.cell(i, j), val, size=9.0, bold=is_hi,
                       color=C_PINE if is_hi else (C_INK if j in (0, 3) else C_SUB),
                       align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER, fill=bg)

    rx = Inches(8.62); rw = Inches(4.16)
    add_textbox(sl19, rx, Inches(1.16), rw, Inches(0.36),
                'What Was Traded & Known Limitations', size=12.5, bold=True, color=C_INK)
    cards = [
        ('1. Primary Trade-Off',
         'Traded 26 mV of surplus dropout margin (25 → 51 mV vs 300 mV spec) to halve Mpass Cgd and reach −40.0 dB inside 297 µA.'),
        ('2. Main Sensitivity (CN Matching)',
         '±10% CN mismatch degrades worst PSRR from −40 to −36 dB (Backup B1). Silicon needs a 3-bit MIM trim cap or finger-matched layout.'),
        ('3. Light-Load High-Line Envelope',
         'Below 1 mA at 1.89 V, Vg approaches Vout and Mc loses headroom (−19 dB PSRR, outside 8–10 mA VCO spec; PM stays ≥ 49°).'),
        ('4. Next Steps Before Tapeout',
         'PVT + Monte Carlo mismatch verification (replace Vref-gate Vth sensitivity with bandgap Vref/R or cascoded beta-multiplier) + PEX.'),
    ]
    cy = Inches(1.62)
    for title_c, body_c in cards:
        add_rect(sl19, rx, cy, Inches(0.04), Inches(1.04), C_PINE if title_c.startswith('1.') else C_SUB)
        add_textbox(sl19, rx + Inches(0.14), cy, rw - Inches(0.14), Inches(0.24), title_c, size=9.8, bold=True, color=C_INK)
        add_textbox(sl19, rx + Inches(0.14), cy + Inches(0.24), rw - Inches(0.14), Inches(0.84), body_c, size=8.9, color=C_SUB)
        cy += Inches(1.16)

    add_takeaway(sl19, 'Bottom Line:',
                 'Every spec is met with 29/29 active MOSFETs saturated at 1.71 V, 100% real-transistor biasing, and a clear, honest roadmap to PVT-hardened silicon.')
    add_notes(sl19, "SCORECARD: Summarize every closed spec and proactively present all 3 honest engineering limitations.")

    # =========================================================================
    # SLIDE 20: Visual Deliverables Gallery (Report, LTspice .asc, Excel & GitHub)
    # =========================================================================
    sl20 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl20)
    add_header_footer(sl20, 'Open-Source Deliverables: IEEE Report, LTspice Schematic, Workbook & GitHub',
                      '05 DELIVERABLES', f'20 / {N_CORE}')

    # Column 1 (Portrait): Real rendered Page 1 of report/report.pdf
    c1x, c1w = Inches(0.55), Inches(3.40)
    add_textbox(sl20, c1x, Inches(1.04), c1w, Inches(0.26),
                '01 · IEEE Technical Report (7 pp.)', size=9.8, bold=True, color=C_PINE)
    add_rect(sl20, c1x, Inches(1.32), c1w, Inches(4.56), C_WHITE, line_rgb=C_RULE, line_pt=1.0)
    place_picture_fit(sl20, JRN / 'deliv_report_p1.png', c1x + Inches(0.05), Inches(1.36), c1w - Inches(0.10), Inches(4.48))
    add_textbox(sl20, c1x, Inches(5.90), c1w, Inches(0.24),
                'report/report.pdf  ·  LaTeX + TikZ', size=8.2, color=C_SUB, align=PP_ALIGN.CENTER)

    # Column 2 (Center, Wide 16:9): LTspice Schematic (Top) + gm/Id Workbook (Bottom)
    c2x, c2w = Inches(4.18), Inches(4.52)
    add_textbox(sl20, c2x, Inches(1.04), c2w, Inches(0.26),
                '02 · 51-Element LTspice Schematic (design/NCM_LDO.asc)', size=9.8, bold=True, color=C_PINE)
    add_rect(sl20, c2x, Inches(1.32), c2w, Inches(2.40), C_STONE, line_rgb=C_RULE, line_pt=1.0)
    place_picture_fit(sl20, JRN / 'deliv_ltspice_asc.png', c2x + Inches(0.03), Inches(1.35), c2w - Inches(0.06), Inches(2.34))

    add_textbox(sl20, c2x, Inches(3.80), c2w, Inches(0.24),
                '03 · gm/Id Design Sheet (Hand vs. LTspice)', size=9.8, bold=True, color=C_PINE)
    add_rect(sl20, c2x, Inches(4.06), c2w, Inches(2.08), C_WHITE, line_rgb=C_RULE, line_pt=1.0)
    place_picture_fit(sl20, JRN / 'deliv_xlsx_preview.png', c2x + Inches(0.03), Inches(4.08), c2w - Inches(0.06), Inches(2.04))

    # Column 3 (Right): Live GitHub Repo Screenshot (Top) + Single-Source Proof Card (Bottom)
    c3x, c3w = Inches(8.92), Inches(3.86)
    add_textbox(sl20, c3x, Inches(1.04), c3w, Inches(0.26),
                '04 · Public Repo · cgd-neutralized-cm-ldo-180nm', size=9.8, bold=True, color=C_PINE)
    add_rect(sl20, c3x, Inches(1.32), c3w, Inches(2.74), C_WHITE, line_rgb=C_RULE, line_pt=1.0)
    place_picture_fit(sl20, JRN / 'deliv_github.png', c3x + Inches(0.04), Inches(1.35), c3w - Inches(0.08), Inches(2.68))

    add_rect(sl20, c3x, Inches(4.18), c3w, Inches(1.96), C_STONE, line_rgb=C_RULE, line_pt=0.9)
    add_rect(sl20, c3x, Inches(4.18), Inches(0.06), Inches(1.96), C_PINE)
    add_textbox(sl20, c3x + Inches(0.16), Inches(4.28), c3w - Inches(0.24), Inches(0.26),
                'Single-Source Reproducible Flow (sim/)', size=9.8, bold=True, color=C_INK)
    add_textbox(sl20, c3x + Inches(0.16), Inches(4.56), c3w - Inches(0.24), Inches(0.88),
                'design.py  →  spec_check.py  →  all deliverables\n'
                'check_schematic.py: 51 elem · 0 mismatches · OK\n'
                'Zero hand-copied numbers — 100% LTspice-verified.',
                size=8.4, color=C_SUB)
    add_rect(sl20, c3x + Inches(0.14), Inches(5.52), c3w - Inches(0.26), Inches(0.46), C_PINE)
    add_textbox(sl20, c3x + Inches(0.14), Inches(5.52), c3w - Inches(0.26), Inches(0.46),
                'github.com/GaragaKarthikeya/cgd-neutralized-cm-ldo-180nm',
                size=7.9, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_takeaway(sl20, 'Single-Source Reproducibility:',
                 'All four artifacts — report.pdf, 51-element NCM_LDO.asc, NCM_LDO_Design.xlsx, and ablation scripts — build from sim/design.py at github.com/GaragaKarthikeya/cgd-neutralized-cm-ldo-180nm.')
    add_notes(sl20, "DELIVERABLES (~35 s): Show all 4 real deliverables live on screen — the compiled 7-page IEEE PDF, the cleanly framed 2-row 51-element LTspice .asc schematic (0 mismatches), the hand-vs.-SPICE Excel workbook, and the public GitHub repository.")

    # =========================================================================
    # SLIDE 21: References (Clean IEEE Format)
    # =========================================================================
    sl21 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl21)
    add_header_footer(sl21, 'References', 'REFERENCES', f'21 / {N_CORE}')

    refs = [
        ('[1]', 'M. El-Nozahi, A. Amer, J. Torres, K. Entesari, and E. Sánchez-Sinencio, "High PSR low drop-out regulator with feed-forward ripple cancellation technique," IEEE J. Solid-State Circuits, vol. 45, no. 3, pp. 565–577, Mar. 2010.'),
        ('[2]', 'C.-J. Park, M. Onabajo, and J. Silva-Martínez, "External capacitor-less low drop-out regulator with 25 dB superior power supply rejection in the 0.4–4 MHz range," IEEE J. Solid-State Circuits, vol. 49, no. 2, pp. 486–497, Feb. 2014.'),
        ('[3]', 'S. Iriarte and A. Marinas, "High power supply rejection ratio (PSRR) and low dropout regulator," U.S. Patent 8,928,296 B2, Analog Devices, Inc., Jan. 6, 2015.'),
        ('[4]', 'Y. Lim, J. Lee, S. Park, Y. Jo, and J. Choi, "An external capacitorless low-dropout regulator with high PSR at all frequencies from 10 kHz to 1 GHz using an adaptive supply-ripple cancellation technique," IEEE J. Solid-State Circuits, vol. 53, no. 9, pp. 2675–2685, Sep. 2018.'),
        ('[5]', 'J.-G. Lee and H.-S. Kim, "A fully integrated, domino-like-buffered LDO regulator with high power-supply rejection across the full frequency spectrum," IEEE J. Solid-State Circuits, vol. 59, no. 12, pp. 4088–4100, Dec. 2024.'),
        ('[6]', 'Y.-J. Choe, H. Nam, and J.-D. Park, "A low-dropout regulator with PSRR enhancement through feed-forward ripple cancellation technique in 65 nm CMOS process," Electronics, vol. 9, no. 1, p. 146, Jan. 2020.'),
    ]
    ry = Inches(1.26)
    for num_r, cit in refs:
        add_textbox(sl21, Inches(0.55), ry, Inches(0.52), Inches(0.68), num_r, size=10.5, bold=True, color=C_PINE)
        add_textbox(sl21, Inches(1.08), ry, Inches(11.70), Inches(0.68), cit, size=10.3, color=C_INK)
        ry += Inches(0.78)

    add_takeaway(sl21, 'Thank You — Questions & Deep-Dive:',
                 'Backup slides immediately following cover CN mismatch sensitivity (B1), full Bode / PM / line-step closure (B2), and the 29-MOSFET 1.71-V saturation audit + Iq budget (B3).')
    add_notes(sl21, "END OF CORE TALK — Open the floor for deep-dive discussion and jump to B1, B2, or B3 as questions arise!")

    # =========================================================================
    # TRAP-DOOR BACKUPS (B1 - B3)
    # =========================================================================
    make_visual_slide(
        prs,
        title='Backup B1: CN Mismatch Sensitivity (±15%) & Balancing Cgd(VSD) Across Line Voltage',
        kicker='BACKUP B1',
        page_num='B1',
        img_path=ABL / 'backup1_cn_sensitivity.png',
        take_label='Q&A Answer:',
        take_body='Because Mpass Cgd decreases at higher VSD (1.89 V vs 1.71 V), CN = 0.62 pF sits at the exact saddle-point optimum; ±10% mismatch stays ≤ −36 dB, motivating a 3-bit (30 fF LSB) MIM trim cap.',
        notes="JUMP HERE IF ASKED: 'How sensitive is neutralization to capacitor mismatch or Cgd voltage dependence?'"
    )

    make_visual_slide(
        prs,
        title='Backup B2: Full Open-Loop Bode (0–10 mA), Phase Margin Across Load & 10-ns Line Step',
        kicker='BACKUP B2',
        page_num='B2',
        img_path=ABL / 'backup3_bode_pm_line.png',
        take_label='Q&A Answer:',
        take_body='Output-pole-dominant compensation with Rz/Cz lag-lead and Cff maintains 75–120 dB DC gain, PM ≥ 49.0° from 0 to 10 mA at both line extremes, and −0.36 / +0.51 mV 10-ns line-step response.',
        notes="JUMP HERE IF ASKED: 'Show me the full Bode plot, light-load phase margin, or line-step transient.'"
    )

    # Backup B3: 29-MOSFET 1.71-V Saturation Audit & Branch Iq Budget
    sl_b3 = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg_white(sl_b3)
    add_header_footer(sl_b3, 'Backup B3: Worst-Case 1.71-V Saturation Audit (29/29 Active MOSFETs) & Iq Budget',
                      'BACKUP B3', 'B3')

    sat_hdr = ['Device Group', 'W / L (µm)', 'Id (1.71 V)', '|VDS| (mV)', 'Sat Margin', 'Status']
    sat_rows = [
        ('Mpass / Mref (95:1)',    '599 / 0.18 · 6.31 / 0.18', '10.17 mA · 107 µA', '310 · 314', '+40 · +44 mV',   'SAT'),
        ('Mc (mirror cascode)',    '50 / 0.18',                '106.6 µA',          '436',       '+359 mV',        'SAT'),
        ('Mdrv / Mcn (driver)',    '24 / 1.0 · 20 / 0.54',     '127.5 µA',          '305 · 655', '+111 · +403 mV', 'SAT'),
        ('Mtail / Mtailc (EA)',    '72 / 0.54 · 100 / 0.54',   '47.7 µA',           '164 · 172', '+104 · +112 mV', 'SAT'),
        ('Mpi1,2 / Mnl1,2 (EA)',   '20 / 0.54 · 3 / 0.54',     '23.9 µA (each)',    '431 · 634', '+346 · +443 mV', 'SAT'),
        ('M1,2 / Ml1,2 (Track)',   '22 / 0.18 · 6 / 0.18',     '48.0 µA (each)',    '522 · 561', '+404 · +391 mV', 'SAT'),
        ('Mfo,fr / Mbo,br (Flw)',  '8 / 0.18 · 4.2 / 0.54',    '4.7 µA (each)',     '615 · 781', '+440 · +721 mV', 'SAT'),
        ('Mbta (Track tail)',      '104 / 0.54',               '95.9 µA',           '227',       '+167 mV',        'SAT'),
        ('Mbp0,c,2 / Mbn1,2c',     '0.8–8 / 0.54',             '2.6–2.8 µA (3 br)', '185–670',   '+125 to +480 mV','SAT'),
        ('Mku / Mku2 (Start-up)',  '4 / 1.0 · 4 / 1.0',        '< 0.6 pA',          '1076 · 713','Vgs < −0.4 V',   'OFF'),
    ]
    t1 = sl_b3.shapes.add_table(len(sat_rows) + 1, 6, Inches(0.55), Inches(1.20), Inches(8.15), Inches(4.80)).table
    for j, cw in enumerate([Inches(1.85), Inches(1.80), Inches(1.45), Inches(1.00), Inches(1.25), Inches(0.80)]):
        t1.columns[j].width = cw
    for j, h in enumerate(sat_hdr):
        style_cell(t1.cell(0, j), h, size=9.0, bold=True, color=C_WHITE,
                   align=PP_ALIGN.LEFT if j < 2 else PP_ALIGN.CENTER, fill=C_PINE)
    for i, rdata in enumerate(sat_rows, start=1):
        bg = C_STONE if i % 2 == 1 else C_WHITE
        for j, val in enumerate(rdata):
            style_cell(t1.cell(i, j), val, size=8.7, bold=(j == 5),
                       color=C_PINE if j == 5 else (C_INK if j == 0 else C_SUB),
                       align=PP_ALIGN.LEFT if j < 2 else PP_ALIGN.CENTER, fill=bg)

    iq_hdr = ['Current Branch (1.8 V, 10 mA)', 'Iq (µA)']
    iq_rows = [
        ('Mirror reference (Mref = ID/95)', '106.5'),
        ('Tracking diff-pair tail (Mbta)',  '99.7'),
        ('Error-amp cascoded tail (Mtail)', '47.7'),
        ('Gate pull-up resistor (Rg 36k)',  '20.7'),
        ('Tracking followers (Mbo + Mbr)',  '9.3'),
        ('Cascoded bias branches (3×)',     '8.2'),
        ('Feedback divider (Rtop + Rbot)',  '5.0'),
        ('Start-up detector (Msp/Mku)',     '0.0'),
        ('Total Simulated (Vin − Iload)',   '297.2'),
    ]
    t2 = sl_b3.shapes.add_table(len(iq_rows) + 1, 2, Inches(8.98), Inches(1.20), Inches(3.80), Inches(4.35)).table
    t2.columns[0].width = Inches(2.85); t2.columns[1].width = Inches(0.95)
    for j, h in enumerate(iq_hdr):
        style_cell(t2.cell(0, j), h, size=9.0, bold=True, color=C_WHITE,
                   align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT, fill=C_PINE)
    for i, (br, cur) in enumerate(iq_rows, start=1):
        is_tot = (i == len(iq_rows))
        bg = C_STONE if (i % 2 == 1 or is_tot) else C_WHITE
        style_cell(t2.cell(i, 0), br, size=8.8, bold=is_tot, color=C_PINE if is_tot else C_INK, align=PP_ALIGN.LEFT, fill=bg)
        style_cell(t2.cell(i, 1), cur, size=8.8, bold=is_tot, color=C_PINE if is_tot else C_INK, align=PP_ALIGN.RIGHT, fill=bg)

    add_textbox(sl_b3, Inches(8.98), Inches(5.68), Inches(3.80), Inches(0.45),
                'LTspice schematic NCM_LDO.asc: 51 elements, 0 mismatches, 0 split nets, 0 NC pins.',
                size=8.6, color=C_SUB)
    add_takeaway(sl_b3, 'Q&A Answer:',
                 'Every non-pass active transistor maintains ≥ +104 mV saturation margin at 1.71 V, 10 mA; Mpass/Mref retain +40/+44 mV margin while delivering 10 mA.')
    add_notes(sl_b3, "JUMP HERE IF ASKED: 'Are all transistors actually in saturation at 1.71 V? Where does every microamp go?'")

    try:
        prs.save(str(OUT_PPTX))
        print(f'Saved {OUT_PPTX} ({len(prs.slides)} slides)')
    except PermissionError:
        alt = OUT_DIR / 'Cgd_Neutralized_Current_Mirror_LDO_Final.pptx'
        prs.save(str(alt))
        print(f'Main PPTX locked in PowerPoint — saved fresh copy to {alt} ({len(prs.slides)} slides)')


if __name__ == '__main__':
    build_deck()
