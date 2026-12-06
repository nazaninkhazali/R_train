#!/usr/bin/env python3
"""Editable PowerPoint version of the plate-map illustration (native shapes, nothing is a picture)."""
import sys
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE

OUT = sys.argv[1] if len(sys.argv) > 1 else "plate_map_editable.pptx"
SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]
LET = "ABCDEFGH"
S = 12192000 / 1800.0            # EMU per design pixel
W, H = 1800, 1170
FS = 0.56                        # design px -> pt
px = lambda v: Emu(int(round(v * S)))
rgb = lambda h: RGBColor.from_string(h.lstrip("#").upper())
fmtc = lambda v: "%g" % v

COL = {"S": "2f6fb5", "B": "f0a05a", "A": "7fbf6a", "AB": "e4e4e4", "VB": "b5b5b5", "F": "f4d03f", "FB": "fbeea0", "-": "ffffff"}
TXT = {"S": "ffffff", "B": "3a2410", "A": "1d3d12", "AB": "333333", "VB": "222222", "F": "4a3d00", "FB": "5a4d00", "-": "999999"}
NAME = {"S": "Titration well", "B": "VLP-only control", "A": "Aptamer alone", "AB": "Aptamer-buffer blank",
        "VB": "VLP-buffer blank", "F": "Fluorescein", "FB": "NaOH blank (for fluorescein)"}

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(12192000), px(H)
slide = prs.slides.add_slide(prs.slide_layouts[6])
sh = slide.shapes

def style_text(tf, txt, size, bold=False, color="16242b", align=PP_ALIGN.LEFT, italic=False, anchor=MSO_ANCHOR.MIDDLE):
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True; tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = txt
    f = r.font; f.size = Pt(max(6.5, size * FS)); f.bold = bold; f.italic = italic; f.name = "Arial"; f.color.rgb = rgb(color)

def box(parent, x, y, w, h, fill=None, line="c9d4d8", lw=1.6, radius=None, shape=None, dash=False, name=None, alpha_line=False):
    kind = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    s = parent.add_shape(kind, px(x), px(y), px(w), px(h))
    if radius and kind == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw * 0.5)
    else: s.line.fill.background()
    if dash: s.line.dash_style = MSO_LINE.DASH
    s.shadow.inherit = False
    if name: s.name = name
    return s

def label(parent, x, ybase, txt, size, bold=False, color="16242b", align="l", italic=False, w=520, name=None):
    h = size * 1.35; top = ybase - size * 1.0
    left = x if align == "l" else x - w / 2 if align == "c" else x - w
    tb = parent.add_textbox(px(left), px(top), px(w), px(h))
    style_text(tb.text_frame, txt, size, bold, color, {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align], italic)
    if name: tb.name = name
    return tb

def shape_text(s, txt, size, bold=True, color="16242b"):
    style_text(s.text_frame, txt, size, bold, color, PP_ALIGN.CENTER)
    s.text_frame.word_wrap = False

role = lambda r, c: "S" if r <= 2 else "B" if r <= 4 else ("F" if c < 3 else "FB" if c < 6 else "AB" if c < 9 else "A") if r == 5 else ("VB" if (r == 6 and c < 3) else "-")
conc = lambda r, c: SERIES[r * 4 + c // 3] if r <= 2 else SERIES[(r - 3) * 6 + c // 2] if r <= 4 else None

# background
bg = box(sh, 0, 0, W, H, fill="f7f9fa", line=None, name="Background")
label(sh, 50, 62, "Standard FP plate map: what is pipetted into each well", 38, True, w=1300, name="Title")
label(sh, 50, 98, "Every well ends at 60 µL. Numbers inside the blue and orange wells are the final VLP concentration in µg/mL.", 22, color="5a6b73", w=1500, name="Subtitle")

# ---- plate
PX, PY, P = 120, 190, 57
plate = sh.add_group_shape(); plate.name = "Plate"
box(plate.shapes, PX - 62, PY - 62, 12 * P + 78, 8 * P + 78, fill="ffffff", radius=26, lw=2, name="Plate body")
for c in range(12): label(plate.shapes, PX + c * P, PY - 33, str(c + 1), 19, True, "5a6b73", "c", w=50, name=f"Col {c+1}")
for r in range(8): label(plate.shapes, PX - 40, PY + r * P + 7, LET[r], 19, True, "5a6b73", "c", w=40, name=f"Row {LET[r]}")
labmap = {"A": "Apt", "AB": "Buf", "VB": "VLP buf", "F": "FL", "FB": "NaOH"}
for r in range(8):
    for c in range(12):
        k = role(r, c); x, y = PX + c * P, PY + r * P
        if k == "-":
            box(plate.shapes, x - 23, y - 23, 46, 46, fill="ffffff", line="c9d4d8", lw=1.6, shape=MSO_SHAPE.OVAL, dash=True, name=f"Well {LET[r]}{c+1} (unused)")
            continue
        o = box(plate.shapes, x - 24, y - 24, 48, 48, fill=COL[k], line="9aa3a7", lw=1.4, shape=MSO_SHAPE.OVAL, name=f"Well {LET[r]}{c+1}")
        t = fmtc(conc(r, c)) if k in ("S", "B") else labmap[k]
        shape_text(o, t, 15 if k in ("S", "B") else 13 if k != "VB" else 10.5, True, TXT[k])
reps = sh.add_group_shape(); reps.name = "Replicate outlines"
for g in range(12):
    r, c0 = g // 4, (g % 4) * 3
    box(reps.shapes, PX + c0 * P - 27, PY + r * P - 27, 3 * P - 3, P - 3, fill=None, line="9db8d9", lw=2, radius=14, name=f"Titration group {g+1}")
for k in range(12):
    r, c0 = 3 + k // 6, (k % 6) * 2
    box(reps.shapes, PX + c0 * P - 27, PY + r * P - 27, 2 * P - 3, P - 3, fill=None, line="f3c39a", lw=2, radius=14, name=f"VLP-only group {k+1}")
for n, t in enumerate(["Outlines mark replicates: triplicate titration wells (blue), duplicate VLP-only controls (orange).", "G4–G12 and row H are not used in this protocol."]):
    label(sh, PX - 62, PY + 8 * P + 50 + n * 24, t, 17, color="5a6b73", w=900, name=f"Plate note {n+1}")
foot = ["Assumptions", "• The 12 concentrations are final in-well values, so the tubes hold 2×:", "  equal volumes of 2× VLP and 2× aptamer give the final values.",
        "• The protocol says 20 µL VLP per titration well. Drawn as 30 µL so that", "  30 µL VLP + 30 µL aptamer (equal volumes) = 60 µL.",
        "• Fluorescein as written: 1 nM in 20 mM NaOH (calibration SOP: 5 nM in 10 mM)."]
for n, t in enumerate(foot):
    label(sh, PX - 62, PY + 8 * P + 100 + n * 24, t, 19 if n == 0 else 16, n == 0, "16242b" if n == 0 else "5a6b73", w=900, name=f"Assumption {n}")

# ---- cards
CX, CW, CH_ = 910, 840, 98
cards = [("S", "A1–C12  ·  36 wells (12 groups × 3)", [("30 µL VLP", "c9d4d8"), ("30 µL aptamer", "7fbf6a")], "Aptamer + VLP: gives the binding curve.", "VLP and aptamer both at 2×"),
         ("B", "D1–E12  ·  24 wells (12 groups × 2)", [("30 µL VLP", "c9d4d8"), ("30 µL VLP buffer", "e4e4e4")], "Blank: VLP scatter and background.", "VLP from the same tube as above"),
         ("A", "F10–F12  ·  3 wells", [("30 µL aptamer", "7fbf6a"), ("30 µL binding buffer", "e4e4e4")], "Free aptamer: baseline of the curve.", "aptamer at 2×, folded"),
         ("AB", "F7–F9  ·  3 wells", [("60 µL aptamer binding buffer", "e4e4e4")], "Background for the aptamer-alone wells.", "no aptamer"),
         ("VB", "G1–G3  ·  3 wells", [("60 µL VLP buffer", "b5b5b5")], "Background for the VLP-only controls.", "buffer with BSA + Tween"),
         ("F", "F1–F3  ·  3 wells", [("60 µL fluorescein", "f4d03f")], "G check: must read 20 ± 5 mP.", "1 nM in 20 mM NaOH"),
         ("FB", "F4–F6  ·  3 wells", [("60 µL NaOH", "fbeea0")], "Background for the fluorescein wells.", "20 mM, same bottle")]
y = 128
for k, wells, parts, purpose, note in cards:
    g = sh.add_group_shape(); g.name = f"Card: {NAME[k]}"; gs = g.shapes
    box(gs, CX, y, CW, CH_ - 10, fill="ffffff", radius=14, name="Card")
    box(gs, CX + 15, y + 25, 38, 38, fill=COL[k], line="9aa3a7", lw=1.4, shape=MSO_SHAPE.OVAL, name="Swatch")
    label(gs, CX + 64, y + 30, NAME[k], 21, True, w=400); label(gs, CX + 64, y + 53, wells, 16, color="5a6b73", w=400)
    label(gs, CX + 64, y + 76, purpose, 16, color="16242b", italic=True, w=400)
    bx, by, bw, bh = CX + 470, y + 14, 350, 38; x0 = bx
    for lab, colr in parts:
        v = int(lab.split(" µL")[0]); w = bw * v / 60
        b = box(gs, x0, by, w, bh, fill=colr, line="7a8185", lw=1.4, name=lab); shape_text(b, lab, 14, True, "16242b"); x0 += w
    label(gs, bx + bw / 2, by + bh + 22, "= 60 µL per well  ·  " + note, 14, color="5a6b73", align="c", w=360, name="Note")
    y += CH_

# ---- tubes
TY = 915
label(sh, 50, TY, "VLP tubes: one per concentration, about 160 µL each (3 × 30 + 2 × 30 = 150 µL used)", 26, True, w=1500, name="Tubes title")
rng = lambda r, c0, n: f"{LET[r]}{c0+1}–{LET[r]}{c0+n}" if n > 1 else f"{LET[r]}{c0+1}"
chipW, chipH, cx0, cy0 = 277, 84, 50, TY + 22
for gi in range(12):
    col, row = gi % 6, gi // 6
    x, yy = cx0 + col * (chipW + 7), cy0 + row * (chipH + 10)
    sr, sc = gi // 4, (gi % 4) * 3; br, bc = 3 + gi // 6, (gi % 6) * 2; v = SERIES[gi]
    g = sh.add_group_shape(); g.name = f"Tube {gi+1}"; gs = g.shapes
    box(gs, x, yy, chipW, chipH, fill="ffffff", radius=12, name="Chip")
    box(gs, x, yy, 8, chipH, fill="2f6fb5", line=None, name="Accent")
    label(gs, x + 22, yy + 27, f"Tube {gi+1}: {fmtc(v*2)} µg/mL (final {fmtc(v)})", 17, True, w=330)
    label(gs, x + 22, yy + 52, f"titration {rng(sr, sc, 3)}", 16, True, "2f6fb5", w=250)
    label(gs, x + 22, yy + 73, f"VLP-only control {rng(br, bc, 2)}", 16, True, "b0652a", w=250)

# drop the theme style references (they add shadows); every shape carries explicit fill and line
from lxml import etree
for el in list(slide._element.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}style")):
    el.getparent().remove(el)
prs.save(OUT); print("wrote", OUT)
