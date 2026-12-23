#!/usr/bin/env python3
"""
Generate the nf-core/seqsubmit metro map (docs/images/seqsubmit_schema.svg).

Usage:
    python3 docs/images/make_metromap.py [--font MavenPro.ttf] \
        [--logo docs/images/nf-core-seqsubmit_logo_light.png] \
        [--out docs/images/seqsubmit_schema.svg]

If --font is given, the font is embedded in the SVG (base64) so the image renders
identically everywhere (GitHub, browsers). Maven Pro is the font recommended by the
nf-core brand guidelines: https://fonts.google.com/specimen/Maven+Pro

The pipeline logo (bottom left) is embedded from --logo as a base64 PNG.

Render the PNG with a headless browser, e.g.:
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless \
        --screenshot=docs/images/seqsubmit_schema.png --window-size=2137,900 \
        --hide-scrollbars docs/images/seqsubmit_schema.svg
"""

import argparse
import base64
from pathlib import Path

W, H = 2137, 900

FONT = "'Maven Pro', 'Helvetica Neue', Arial, sans-serif"
LABEL_SIZE = 19      # tool names, descriptions, legend
TITLE_SIZE = 23      # stage titles
LINE_STEP = 24       # distance between text lines
TITLE_STEP = 28      # distance between stage-title lines
TITLE_COLOR = "#5F5E5A"

LW = 10              # metro line width
R = 14               # station radius
R_FORK = 13.3        # station radius inside the BAT/CheckM2 fork
STROKE = 3           # station outline
DOT = 6              # radius of the "mandatory" dot

# ---------------------------------------------------------------------------
# Lines
# ---------------------------------------------------------------------------
LINES = {
    "reads":    {"color": "#EB7AEB", "label": ["Raw reads submission", "workflow"]},
    "assembly": {"color": "#F4CF2A", "label": ["Metagenomic assembly", "submission workflow"]},
    "mags":     {"color": "#3D95FD", "label": ["Bin/MAG submission", "workflow"]},
    "euk":      {"color": "#F18046", "label": ["Eukaryotic bin/MAG", "processing"]},
    "prok":     {"color": "#24B064", "label": ["Prokaryotic bin/MAG", "processing"]},
}

# y of each track
Y_READS, Y_ASSEMBLY, Y_MAGS = 296, 306, 316   # shared trunk
Y_TOP = 157                                    # raw-reads detour
Y_LOW = 455                                    # bin/MAG detour
Y_EUK, Y_PROK = 428, 482                       # eukaryotic / prokaryotic fork

X_START, X_END = 118, 2011

# Waypoints; a change of y between two points is drawn as a smooth S-curve.
ROUTES = [
    ("mags", [(X_START, Y_MAGS), (399, Y_MAGS), (488, Y_LOW)]),
    ("mags", [(730, Y_LOW), (910, Y_LOW), (999, Y_MAGS), (1108, Y_MAGS),
              (1197, Y_LOW), (1625, Y_LOW), (1714, Y_MAGS), (X_END, Y_MAGS)]),
    ("euk",  [(482, Y_LOW), (525, Y_EUK), (688, Y_EUK), (732, Y_LOW)]),
    ("prok", [(482, Y_LOW), (525, Y_PROK), (688, Y_PROK), (732, Y_LOW)]),
    ("assembly", [(X_START, Y_ASSEMBLY), (X_END, Y_ASSEMBLY)]),
    ("reads", [(X_START, Y_READS), (130, Y_READS), (218, Y_TOP), (910, Y_TOP),
               (999, Y_READS), (1110, Y_READS), (1199, Y_TOP), (1625, Y_TOP),
               (1714, Y_READS), (2006, Y_READS)]),
]

# ---------------------------------------------------------------------------
# Stages (grey boxes): x, y, width, height, title x, title lines
# ---------------------------------------------------------------------------
STAGES = [
    (136, 23, 159, 595, 156, ["Data", "validation"]),
    (311, 23, 646, 596, 335, ["Calculation of the characteristics", "necessary for submission"]),
    (973, 24, 854, 596, 996, ["Submission to ENA"]),
    (1843, 23, 148, 595, 1864, ["Run", "summary"]),
]
TITLE_BASELINE = 64

# ---------------------------------------------------------------------------
# Stations
#   (x, y, kind, name lines, name baseline, description lines, description baseline)
#   kind: "mandatory" (dot) | "optional" (empty, executed if required)
#         | "fork" (smaller empty circle in the BAT/CheckM2 fork)
#         | "pill" (two alternative tools on one station)
#   Baselines are for the first line; text is centred on x.
# ---------------------------------------------------------------------------
STATIONS = [
    # Data validation
    (216, 310, "mandatory", [], None, ["FASTA", "validator"], 354),
    # Calculation of the characteristics necessary for submission
    (367, 311, "optional", ["coverM"], 284, ["Coverage", "calculation"], 354),
    (538.5, 427.5, "fork", ["BAT"], 387, [], None),
    (537.5, 481.6, "pill", [], None, [], None),
    (674.5, 427.7, "pill", ["BUSCO /", "EukCC"], 363, [], None),
    (674.5, 481, "fork", [], None, [], None),
    (779.5, 455, "optional", ["barrnap"], 429, ["rRNA", "detection"], 499),
    (882.3, 455, "optional", ["tRNAScan"], 429, ["tRNA", "detection"], 499),
    # Submission to ENA
    (1053.3, 305, "optional", [], None, ["Register", "ENA Study for", "submission"], 351),
    (1223.3, 305, "mandatory", [], None, ["Prepare CSV", "metadata"], 343),
    (1223.3, 455.5, "mandatory", [], None, ["Prepare TSV", "metadata"], 501),
    (1390.2, 305.7, "optional", [], None, ["Submit virtual", "sample for", "co-assemblies"], 341),
    (1565.3, 157, "mandatory", [], None, ["Create reads", "manifests"], 194),
    (1565.3, 305, "mandatory", ["assembly_uploader"], 281, ["Create assembly", "manifests"], 343),
    (1565.3, 455, "mandatory", ["genome_uploader"], 429,
     ["Create genome", "manifests and submit", "genome BioSamples"], 501),
    (1766.3, 305, "mandatory", ["ENA", "webin-cli"], 254, ["Submit", "to ENA"], 355),
    (1917.3, 305, "mandatory", ["MultiQC"], 277, [], None),
]
# labels of the fork stations below the lines: (x, name lines, name baseline, desc, desc baseline)
FORK_LABELS = [
    (541, ["BAT / GTDB-Tk"], 529, ["Taxonomic", "classification"], 564),
    (675, ["CheckM2"], 530, ["Quality", "assesment"], 564),
]

# ---------------------------------------------------------------------------
# Inputs / outputs
# ---------------------------------------------------------------------------
INPUT_ICON = (20, 257, "CSV", [])
OUTPUT_ICON = (2039, 256, "TSV", ["ENA", "accessions"])

# ---------------------------------------------------------------------------
# Logo and legend
# ---------------------------------------------------------------------------
LOGO_BOX = (97, 670, 532, 191)   # x, y, width, height

LEGEND_LINES = [          # line key, swatch x, swatch y, text x
    ("reads",    799, 688, 896),
    ("assembly", 799, 768, 896),
    ("mags",     799, 845, 896),
    ("euk",      1182, 768, 1280),
    ("prok",     1182, 845, 1280),
]
LEGEND_SWATCH = 54
LEGEND_STATIONS = [       # kind, centre x, centre y, label
    ("mandatory",   1590.5, 685,   "Mandatory"),
    ("development", 1590.5, 766,   "In development"),
    ("optional",    1590.5, 846,   "Executed if required"),
]
LEGEND_TEXT_X = 1624


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=LABEL_SIZE, weight=400, anchor="middle", fill="#000"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{esc(s)}</text>')


def text_block(x, y, lines, weight=400, anchor="middle", size=LABEL_SIZE, step=LINE_STEP, fill="#000"):
    return [text(x, y + i * step, ln, size, weight, anchor, fill) for i, ln in enumerate(lines)]


def path_through(points):
    """Polyline through waypoints; y changes are drawn as smooth S-curves."""
    d = f"M{points[0][0]},{points[0][1]}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if y0 == y1:
            d += f" L{x1},{y1}"
        else:
            # two cubic segments, steep in the middle (same shape as the original drawing)
            dx, dy = x1 - x0, y1 - y0
            pt = lambda fx, fy: f"{x0 + fx * dx:.2f},{y0 + fy * dy:.2f}"
            d += (f" C{pt(0.298, 0)} {pt(0.503, 0.187)} {pt(0.597, 0.5)}"
                  f" C{pt(0.691, 0.813)} {pt(0.843, 0.989)} {x1},{y1}")
    return d


def circle(cx, cy, r=R, dot=False, dashed=False):
    dash = ' stroke-dasharray="3 4.5"' if dashed else ""
    s = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#000" stroke-width="{STROKE}"{dash}/>']
    if dot:
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{DOT}" fill="#000"/>')
    return s


def pill(cx, cy, r=13.5, gap=26.5, neck=8.6):
    """Two circles joined by a narrow neck: a station with two alternative tools."""
    t, b = cy - gap / 2, cy + gap / 2
    nh = 2.8   # half height of the neck
    d = (f"M{cx - neck},{cy - nh} A{r},{r} 0 1 1 {cx + neck},{cy - nh} "
         f"V{cy + nh} A{r},{r} 0 1 1 {cx - neck},{cy + nh} Z")
    # the arcs above are centred on (cx, t) and (cx, b) because the neck end points
    # lie on both circles: check with r^2 = neck^2 + (gap/2 - nh)^2
    return [f'<path d="{d}" fill="#fff" stroke="#000" stroke-width="{STROKE}" stroke-linejoin="round"/>']


def station(x, y, kind, name, name_y, desc, desc_y):
    if kind == "pill":
        s = pill(x, y)
    elif kind == "fork":
        s = circle(x, y, R_FORK)
    else:
        s = circle(x, y, R, dot=(kind == "mandatory"))
    if name:
        s += text_block(x, name_y, name, 700)
    if desc:
        s += text_block(x, desc_y, desc)
    return "\n".join(s)


def file_icon(x, y, label, caption):
    """nf-core style document icon; (x, y) = top-left corner of the outline."""
    w, h, fold = 70, 90, 22
    x0, y0, x1, y1 = x + 2.5, y + 2.5, x + w - 2.5, y + h - 2.5
    p = f"M{x0},{y0} H{x1 - fold} L{x1},{y0 + fold} V{y1} H{x0} Z"
    s = [f'<path d="{p}" fill="#fff" stroke="#000" stroke-width="5" stroke-linejoin="round"/>',
         f'<path d="M{x1 - fold},{y0} V{y0 + fold} H{x1}" fill="none" stroke="#000" '
         f'stroke-width="5" stroke-linejoin="round"/>',
         f'<rect x="{x - 5}" y="{y + 35}" width="{w + 10}" height="30" rx="5" fill="#000"/>',
         text(x + w / 2, y + 57, label, 20, 700, fill="#fff")]
    s += text_block(x + w / 2, y + 117, caption)
    return "\n".join(s)


def build(font_b64=None, logo_b64=None):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    if font_b64:
        o.append("<defs><style>@font-face{font-family:'Maven Pro';font-weight:400 900;"
                 f"src:url(data:font/ttf;base64,{font_b64}) format('truetype');}}</style></defs>")
    o.append(f'<rect width="{W}" height="{H}" fill="#fff"/>')

    # stage boxes
    for x, y, w, h, tx, title in STAGES:
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="#E9E9E9"/>')
        o += text_block(tx, TITLE_BASELINE, title, 700, "start", TITLE_SIZE, TITLE_STEP, TITLE_COLOR)

    # metro lines
    for key, pts in ROUTES:
        o.append(f'<path d="{path_through(pts)}" fill="none" stroke="{LINES[key]["color"]}" '
                 f'stroke-width="{LW}" stroke-linejoin="round"/>')

    # input terminus (triangle) and output terminus (bar)
    ty0, ty1 = Y_READS - 5, Y_MAGS + 5
    o.append(f'<path d="M111,{ty0} V{ty1} H121 L136,{(ty0 + ty1) / 2} L121,{ty0} Z" fill="#000"/>')
    o.append(f'<rect x="{X_END - LW / 2}" y="{ty0}" width="{LW}" height="{ty1 - ty0}" fill="#000"/>')

    # stations
    for st in STATIONS:
        o.append(station(*st))
    for x, name, name_y, desc, desc_y in FORK_LABELS:
        o += text_block(x, name_y, name, 700)
        o += text_block(x, desc_y, desc)

    # inputs / outputs
    o.append(file_icon(*INPUT_ICON))
    o.append(file_icon(*OUTPUT_ICON))

    # ---------------- bottom: logo + legend ----------------
    if logo_b64:
        x, y, w, h = LOGO_BOX
        o.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" '
                 f'href="data:image/png;base64,{logo_b64}"/>')

    for key, sx, sy, tx in LEGEND_LINES:
        o.append(f'<line x1="{sx}" y1="{sy}" x2="{sx + LEGEND_SWATCH}" y2="{sy}" '
                 f'stroke="{LINES[key]["color"]}" stroke-width="{LW}"/>')
        o += text_block(tx, sy - 7, LINES[key]["label"], anchor="start")

    for kind, cx, cy, label in LEGEND_STATIONS:
        o += circle(cx, cy, R, dot=(kind == "mandatory"), dashed=(kind == "development"))
        o.append(text(LEGEND_TEXT_X, cy + 6.5, label, anchor="start"))

    o.append("</svg>")
    return "\n".join(o)


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", type=Path, help="TTF to embed (Maven Pro)")
    ap.add_argument("--logo", type=Path, default=here / "nf-core-seqsubmit_logo_light.png",
                    help="PNG logo to embed bottom left")
    ap.add_argument("--out", type=Path, default=here / "seqsubmit_schema.svg")
    a = ap.parse_args()
    font = base64.b64encode(a.font.read_bytes()).decode() if a.font else None
    logo = base64.b64encode(a.logo.read_bytes()).decode() if a.logo and a.logo.exists() else None
    a.out.write_text(build(font, logo))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
