"""Generate visual preview images of actual project deliverables for Slide 20:
- ablation/journey/deliv_report_p1.png    (real rendered Page 1 of report/report.pdf)
- ablation/journey/deliv_report_p3.png    (real rendered Page 3 of report/report.pdf)
- ablation/journey/deliv_ltspice_asc.png  (exact vector render of design/NCM_LDO.asc from LTspice .asy symbols)
- ablation/journey/deliv_xlsx_preview.png (live snapshot of design_sheet/NCM_LDO_Design.xlsx)
- ablation/journey/deliv_github.png       (clean crop of the live GitHub repository page)
"""
import os
import subprocess
from collections import Counter
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

import xlcheck

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'ablation' / 'journey'
OUT.mkdir(parents=True, exist_ok=True)


def render_report_pages():
    pdf = ROOT / 'report' / 'report.pdf'
    for pg, name in [(1, 'deliv_report_p1.png'), (3, 'deliv_report_p3.png')]:
        stem = OUT / f'_tmp_p{pg}'
        subprocess.run(
            ['pdftoppm', '-png', '-singlefile', '-r', '220', '-f', str(pg), '-l', str(pg), str(pdf), str(stem)],
            check=True,
        )
        raw = OUT / f'_tmp_p{pg}.png'  # -singlefile: no page-number suffix
        with Image.open(raw) as im:
            im = im.convert('RGB')
            w, h = im.size
            crop = im.crop((int(w * 0.045), int(h * 0.040), int(w * 0.955), int(h * 0.955)))
            crop.save(OUT / name, dpi=(220, 220))
        raw.unlink(missing_ok=True)
        print(f'Saved {OUT / name}')


def _xform(x, y, orient):
    if orient == 'R0':   return (x, y)
    if orient == 'R90':  return (-y, x)
    if orient == 'R180': return (-x, -y)
    if orient == 'R270': return (y, -x)
    if orient == 'M0':   return (-x, y)
    if orient == 'M90':  return (-y, -x)
    if orient == 'M180': return (x, -y)
    if orient == 'M270': return (y, x)
    return (x, y)


def _load_asy(sym_name):
    sym_dir = Path(os.environ.get('LOCALAPPDATA', '')) / 'LTspice' / 'lib' / 'sym'
    p = sym_dir / f'{sym_name}.asy'
    lines, circles, rects = [], [], []
    if p.exists():
        for raw in p.read_text(encoding='utf-8', errors='ignore').splitlines():
            parts = raw.split()
            if not parts:
                continue
            if parts[0] == 'LINE' and len(parts) >= 6:
                lines.append(tuple(int(v) for v in parts[2:6]))
            elif parts[0] == 'CIRCLE' and len(parts) >= 6:
                circles.append(tuple(int(v) for v in parts[2:6]))
            elif parts[0] == 'RECTANGLE' and len(parts) >= 6:
                rects.append(tuple(int(v) for v in parts[2:6]))
    return lines, circles, rects


def render_ltspice_asc():
    asc_path = ROOT / 'design' / 'NCM_LDO.asc'
    wires, flags, symbols, texts, rects = [], [], [], [], []
    cur_sym = None
    for raw in asc_path.read_text(encoding='utf-8', errors='ignore').splitlines():
        parts = raw.split()
        if not parts:
            continue
        if parts[0] == 'WIRE' and len(parts) >= 5:
            wires.append(tuple(int(v) for v in parts[1:5]))
        elif parts[0] == 'RECTANGLE' and len(parts) >= 6:
            rects.append(tuple(int(v) for v in parts[2:6]))
        elif parts[0] == 'FLAG' and len(parts) >= 4:
            flags.append((int(parts[1]), int(parts[2]), parts[3]))
        elif parts[0] == 'SYMBOL' and len(parts) >= 5:
            cur_sym = {
                'type': parts[1], 'x': int(parts[2]), 'y': int(parts[3]),
                'orient': parts[4], 'name': '', 'val': '', 'sl': '', 'win': {},
            }
            symbols.append(cur_sym)
        elif parts[0] == 'WINDOW' and cur_sym is not None and len(parts) >= 6:
            wid = int(parts[1])
            cur_sym['win'][wid] = (int(parts[2]), int(parts[3]), parts[4], int(parts[5]))
        elif parts[0] == 'SYMATTR' and cur_sym is not None and len(parts) >= 3:
            if parts[1] == 'InstName':
                cur_sym['name'] = parts[2]
            elif parts[1] == 'Value':
                cur_sym['val'] = ' '.join(parts[2:])
            elif parts[1] == 'SpiceLine':
                cur_sym['sl'] = ' '.join(parts[2:])
        elif parts[0] == 'TEXT' and len(parts) >= 6:
            tx, ty, align, fsz = int(parts[1]), int(parts[2]), parts[3], int(parts[4])
            body = ' '.join(parts[5:])
            texts.append((tx, ty, align, fsz, body))

    # Bounding box from the schematic frames (excluding bottom directive strip for Slide 20 crop,
    # while saving a full-sheet audit image too!)
    sym_cache = {t: _load_asy(t) for t in {s['type'] for s in symbols}}

    def _draw_sheet(out_path, ymax_cut, figsize, dpi):
        xmin, xmax, ymin, ymax = 16, 3808, -24, ymax_cut
        fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
        fig.patch.set_facecolor('#FAFAF7')
        ax.set_facecolor('#FAFAF7')

        # Subtle LTspice dot grid
        gx = range(64, 3808, 128)
        gy = range(0, ymax, 128)
        ax.scatter([x for x in gx for _ in gy], [y for _ in gx for y in gy],
                   s=0.4, color='#DAD8D0', zorder=0)

        C_WIRE = '#12468A'
        C_BODY = '#8C2318'
        C_FLAG = '#1B4D3E'

        # Native LTspice section frames
        for x1, y1, x2, y2 in rects:
            if y1 >= ymax_cut:
                continue
            ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1,
                                   facecolor='none', edgecolor='#B5B2A8',
                                   linestyle='--', linewidth=0.85, zorder=1))

        end_counts = Counter()
        for x1, y1, x2, y2 in wires:
            if y1 >= ymax_cut and y2 >= ymax_cut:
                continue
            ax.plot([x1, x2], [y1, y2], color=C_WIRE, linewidth=1.05, solid_capstyle='round', zorder=2)
            end_counts[(x1, y1)] += 1
            end_counts[(x2, y2)] += 1

        jpts = [pt for pt, c in end_counts.items() if c >= 3]
        if jpts:
            ax.scatter([p[0] for p in jpts], [p[1] for p in jpts], s=8.0, color=C_WIRE, zorder=4)

        for s in symbols:
            lines_s, circles_s, _ = sym_cache[s['type']]
            sx, sy, ori = s['x'], s['y'], s['orient']
            for x1, y1, x2, y2 in lines_s:
                rx1, ry1 = _xform(x1, y1, ori)
                rx2, ry2 = _xform(x2, y2, ori)
                ax.plot([sx + rx1, sx + rx2], [sy + ry1, sy + ry2],
                        color=C_BODY, linewidth=1.15, solid_capstyle='round', zorder=3)
            for x1, y1, x2, y2 in circles_s:
                rx1, ry1 = _xform(x1, y1, ori)
                rx2, ry2 = _xform(x2, y2, ori)
                cx, cy = sx + (rx1 + rx2) / 2, sy + (ry1 + ry2) / 2
                rad = abs(rx2 - rx1) / 2
                ax.add_patch(Circle((cx, cy), rad, facecolor='#FFFDF5', edgecolor=C_BODY, linewidth=1.15, zorder=2.5))

            flip_x = ori in ('M0', 'R180')
            ha_win = 'right' if flip_x else 'left'
            # Exact WINDOW 0 (InstName)
            if 0 in s['win'] and s['name']:
                wx, wy, walign, wfs = s['win'][0]
                if walign != 'Invisible':
                    rx, ry = _xform(wx, wy, ori)
                    ax.text(sx + rx, sy + ry, s['name'], fontsize=5.1, color='#18181B',
                            fontweight='bold', ha=ha_win, va='center', family='Arial', zorder=6)
            # Exact WINDOW 3 (Value for R/C/V)
            if 3 in s['win'] and s['val']:
                wx, wy, walign, wfs = s['win'][3]
                if walign != 'Invisible':
                    rx, ry = _xform(wx, wy, ori)
                    ax.text(sx + rx, sy + ry, s['val'], fontsize=4.6, color='#3F3F46',
                            ha=ha_win, va='center', family='Arial', zorder=6)
            # Exact WINDOW 39 (W/L SpiceLine for MOSFETs)
            if 39 in s['win'] and s['sl']:
                wx, wy, walign, wfs = s['win'][39]
                if walign != 'Invisible':
                    rx, ry = _xform(wx, wy, ori)
                    ax.text(sx + rx, sy + ry, s['sl'], fontsize=4.4, color='#3F3F46',
                            ha=ha_win, va='center', family='Arial', zorder=6)

        for fx, fy, name in flags:
            if fy >= ymax_cut:
                continue
            if name == '0':
                ax.plot([fx - 16, fx + 16, fx, fx - 16], [fy, fy, fy + 20, fy],
                        color=C_WIRE, linewidth=0.95, zorder=4)
            else:
                ax.text(fx, fy - 10, name, fontsize=5.0, color=C_FLAG, fontweight='bold',
                        ha='center', va='bottom', family='Arial', zorder=7,
                        bbox=dict(boxstyle='square,pad=0.06', fc='#FAFAF7', ec='none', alpha=0.82))

        for tx, ty, align, fsz, body in texts:
            if ty >= ymax_cut:
                continue
            is_cmd = body.startswith('!')
            is_hdr = (fsz >= 2)
            txt_clean = body[1:] if body and body[0] in ';!' else body
            ha = 'right' if align == 'Right' else 'left'
            col = '#1B4D3E' if is_hdr else ('#18181B' if is_cmd else '#52525B')
            fs = 7.4 if is_hdr else (4.6 if is_cmd else 4.3)
            ax.text(tx, ty, txt_clean, fontsize=fs, color=col,
                    fontweight='bold' if (is_hdr or is_cmd) else 'normal',
                    ha=ha, va='center', family='Arial', zorder=7)

        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymax, ymin)
        ax.set_aspect('equal', adjustable='box')
        ax.axis('off')
        plt.subplots_adjust(left=0.004, right=0.996, top=0.994, bottom=0.006)
        fig.savefig(out_path, dpi=dpi)
        plt.close(fig)
        print(f'Saved {out_path}')

    # Full-sheet LTspice faithful render (with all 5 blocks + directive strip)
    _draw_sheet(OUT / 'deliv_ltspice_asc.png', ymax_cut=1992, figsize=(11.6, 6.2), dpi=260)


def render_xlsx_preview():
    rows_all = xlcheck.table()
    pick_nums = {27, 29, 32, 36, 38, 39, 42, 45, 46, 49, 51, 58}
    picked = [t for t in rows_all if t[0] in pick_nums]

    n_rows = len(picked)
    row_h = 1.0
    hdr_h = 0.95
    bar_h = 1.05
    total_h = n_rows * row_h + hdr_h + bar_h

    fig, ax = plt.subplots(figsize=(6.4, 3.65), dpi=240)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, total_h)
    ax.axis('off')

    xs = [0, 6.5, 52.5, 66.5, 75.5, 89.0, 100.0]
    cols = ['', 'B · Parameter (gm/Id Flow)', 'C · Hand', 'D', 'E · SPICE', 'G · Err']
    y_top = total_h - bar_h

    ax.add_patch(Rectangle((0, y_top), 100, bar_h, facecolor='#1B4D3E', edgecolor='none'))
    ax.text(2.0, y_top + bar_h / 2, 'NCM_LDO_Design.xlsx  —  Sheet: Design flow  (live evaluated)',
            color='#FFFFFF', fontsize=8.0, fontweight='bold', va='center', family='Arial')

    y_hdr = y_top - hdr_h
    ax.add_patch(Rectangle((0, y_hdr), 100, hdr_h, facecolor='#E9EEEB', edgecolor='#CBD5D0', linewidth=0.6))
    for i, cname in enumerate(cols):
        ax.plot([xs[i], xs[i]], [0, y_top], color='#E4E2DC', linewidth=0.5, zorder=2)
        ha = 'center' if i in (0, 3) else ('left' if i == 1 else 'right')
        tx = (xs[i] + xs[i + 1]) / 2 if ha == 'center' else (xs[i] + 1.2 if ha == 'left' else xs[i + 1] - 1.2)
        ax.text(tx, y_hdr + hdr_h / 2, cname, color='#18181B', fontsize=7.0, fontweight='bold',
                va='center', ha=ha, family='Arial')

    def fmt(v):
        if v is None:
            return ''
        if isinstance(v, (int, float)):
            if 1e-3 <= abs(v) < 1e4:
                return f'{v:.4g}'
            return f'{v:.3g}'
        return str(v)

    for idx, (rnum, label, hval, unit, sval, err) in enumerate(picked):
        y = y_hdr - (idx + 1) * row_h
        is_sec = (hval is None and sval is None)
        bg = '#F2F6F4' if is_sec else ('#FFFFFF' if idx % 2 == 0 else '#FAF9F6')
        ax.add_patch(Rectangle((0, y), 100, row_h, facecolor=bg, edgecolor='#E4E2DC', linewidth=0.45))
        ax.text(xs[0] + 3.25, y + row_h / 2, str(rnum), color='#8A8A8E', fontsize=6.6,
                va='center', ha='center', family='Arial')
        lbl_txt = label if len(label) <= 44 else label[:42] + '…'
        ax.text(xs[1] + 1.2, y + row_h / 2, lbl_txt,
                color='#1B4D3E' if is_sec else '#18181B',
                fontsize=6.9 if is_sec else 6.8,
                fontweight='bold' if is_sec else 'normal',
                va='center', ha='left', family='Arial')
        if not is_sec:
            ax.text(xs[3] - 1.2, y + row_h / 2, fmt(hval), color='#3F3F46', fontsize=6.8,
                    va='center', ha='right', family='Arial')
            ax.text((xs[3] + xs[4]) / 2, y + row_h / 2, str(unit or ''), color='#71717A', fontsize=6.5,
                    va='center', ha='center', family='Arial')
            ax.text(xs[5] - 1.2, y + row_h / 2, fmt(sval), color='#18181B', fontsize=6.8,
                    fontweight='bold', va='center', ha='right', family='Arial')
            if isinstance(err, float):
                ec = '#1B4D3E' if abs(err) < 0.15 else '#A63A2B'
                ax.text(xs[6] - 1.2, y + row_h / 2, f'{err*100:+.1f}%', color=ec, fontsize=6.7,
                        fontweight='bold', va='center', ha='right', family='Arial')

    ax.add_patch(Rectangle((0.1, 0.05), 99.8, total_h - 0.1, facecolor='none',
                           edgecolor='#C8C5BC', linewidth=0.9, zorder=5))

    out_path = OUT / 'deliv_xlsx_preview.png'
    plt.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.005)
    fig.savefig(out_path, dpi=240)
    plt.close(fig)
    print(f'Saved {out_path}')


def prepare_github_shot(src_path=None):
    dst = OUT / 'deliv_github.png'
    if src_path and Path(src_path).exists():
        with Image.open(src_path) as im:
            im = im.convert('RGB')
            w, h = im.size
            # Clean crop around repo title + full folder tree (ends cleanly right after Pin / Code)
            crop = im.crop((int(w * 0.066), int(h * 0.140), int(w * 0.706), int(h * 0.995)))
            crop.save(dst)
        print(f'Saved {dst}')


if __name__ == '__main__':
    render_report_pages()
    render_ltspice_asc()
    render_xlsx_preview()
    src = Path(r'C:\Users\Karthikeya\.gemini\antigravity\brain\429156a0-138f-4675-97d3-eb486e38066a\.user_uploaded\media_1797027380462_30a4f425.png')
    prepare_github_shot(src)
