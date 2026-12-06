#!/usr/bin/env python3
"""Illustration of what is pipetted into each well of the standard FP plate map -> SVG (+PNG via playwright)."""
import sys
from xml.sax.saxutils import escape as esc
OUT = sys.argv[1] if len(sys.argv) > 1 else "plate_map.svg"
SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]   # final in-well ug/mL, plate order
LET = "ABCDEFGH"
fmtc = lambda v: ("%g" % v)
COL = {"S": "#2f6fb5", "B": "#f0a05a", "A": "#7fbf6a", "AB": "#e4e4e4", "VB": "#b5b5b5", "F": "#f4d03f", "FB": "#fbeea0", "-": "#ffffff"}
TXT = {"S": "#ffffff", "B": "#3a2410", "A": "#1d3d12", "AB": "#333", "VB": "#222", "F": "#4a3d00", "FB": "#5a4d00", "-": "#999"}
NAME = {"S": "Titration well", "B": "VLP-only control", "A": "Aptamer alone", "AB": "Aptamer-buffer blank",
        "VB": "VLP-buffer blank", "F": "Fluorescein", "FB": "NaOH blank (for fluorescein)"}

def role(r, c):
    if r <= 2: return "S"
    if r in (3, 4): return "B"
    if r == 5: return "F" if c < 3 else "FB" if c < 6 else "AB" if c < 9 else "A"
    if r == 6 and c < 3: return "VB"
    return "-"
def conc(r, c):
    if r <= 2: return SERIES[r * 4 + c // 3]
    if r in (3, 4): return SERIES[(r - 3) * 6 + c // 2]
    return None

W, H = 1800, 1170
o = []
a = o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter,Helvetica,Arial,\'DejaVu Sans\',sans-serif">')
a(f'<rect width="{W}" height="{H}" fill="#f7f9fa"/>')
a('<text x="50" y="62" font-size="38" font-weight="700" fill="#16242b">Standard FP plate map: what is pipetted into each well</text>')
a('<text x="50" y="98" font-size="22" fill="#5a6b73">Every well ends at 60 µL. Numbers inside the blue and orange wells are the final VLP concentration in µg/mL.</text>')

# ---- plate
PX, PY, P = 120, 190, 57
a(f'<rect x="{PX-62}" y="{PY-62}" width="{12*P+78}" height="{8*P+78}" rx="26" fill="#ffffff" stroke="#c9d4d8" stroke-width="2"/>')
for c in range(12):
    a(f'<text x="{PX+c*P}" y="{PY-30}" font-size="19" fill="#5a6b73" text-anchor="middle" font-weight="600">{c+1}</text>')
for r in range(8):
    a(f'<text x="{PX-40}" y="{PY+r*P+7}" font-size="19" fill="#5a6b73" text-anchor="middle" font-weight="600">{LET[r]}</text>')
    for c in range(12):
        k = role(r, c); x, y = PX + c * P, PY + r * P
        if k == "-":
            a(f'<circle cx="{x}" cy="{y}" r="23" fill="#fff" stroke="#c9d4d8" stroke-width="1.6" stroke-dasharray="4 4"/>')
            continue
        a(f'<circle cx="{x}" cy="{y}" r="24" fill="{COL[k]}" stroke="#16242b" stroke-opacity=".35" stroke-width="1.4"/>')
        lab = {"S": fmtc(conc(r, c)) if conc(r, c) is not None else "", "B": fmtc(conc(r, c)) if conc(r, c) is not None else "",
               "A": "Apt", "AB": "Buf", "VB": "VLP buf", "F": "FL", "FB": "NaOH"}[k]
        fs = 15 if k in ("S", "B") else 13 if k != "VB" else 10.5
        a(f'<text x="{x}" y="{y+5}" font-size="{fs}" font-weight="700" fill="{TXT[k]}" text-anchor="middle">{esc(lab)}</text>')
# group brackets: show group boundaries lightly (titration rows)
for g in range(12):
    r, c0 = g // 4, (g % 4) * 3
    x0 = PX + c0 * P - 27; y0 = PY + r * P - 27
    a(f'<rect x="{x0}" y="{y0}" width="{3*P-3}" height="{P-3}" rx="14" fill="none" stroke="#2f6fb5" stroke-opacity=".35" stroke-width="2"/>')
for k in range(12):
    r, c0 = 3 + k // 6, (k % 6) * 2
    x0 = PX + c0 * P - 27; y0 = PY + r * P - 27
    a(f'<rect x="{x0}" y="{y0}" width="{2*P-3}" height="{P-3}" rx="14" fill="none" stroke="#f0a05a" stroke-opacity=".6" stroke-width="2"/>')
for n, t in enumerate(["Outlines mark replicates: triplicate titration wells (blue), duplicate VLP-only controls (orange).",
                        "G4–G12 and row H are not used in this protocol."]):
    a(f'<text x="{PX-62}" y="{PY+8*P+50+n*24}" font-size="17" fill="#5a6b73">{esc(t)}</text>')
foot = ["Assumptions",
        "• The 12 concentrations are final in-well values, so the tubes hold 2×:",
        "  equal volumes of 2× VLP and 2× aptamer give the final values.",
        "• The protocol says 20 µL VLP per titration well. Drawn as 30 µL so that",
        "  30 µL VLP + 30 µL aptamer (equal volumes) = 60 µL.",
        "• Fluorescein as written: 1 nM in 20 mM NaOH (calibration SOP: 5 nM in 10 mM)."]
for n, t in enumerate(foot):
    a(f'<text x="{PX-62}" y="{PY+8*P+100+n*24}" font-size="{19 if n==0 else 16}" font-weight="{700 if n==0 else 400}" fill="{"#16242b" if n==0 else "#5a6b73"}">{esc(t)}</text>')

# ---- recipe cards (right)
CX, CW, CH_ = 910, 840, 118
cards = [
 ("S", "A1–C12  ·  36 wells (12 groups × 3)", [("30 µL VLP", "#c9d4d8"), ("30 µL aptamer", "#7fbf6a")],
  "Aptamer + VLP: gives the binding curve.", "VLP and aptamer both at 2×"),
 ("B", "D1–E12  ·  24 wells (12 groups × 2)", [("30 µL VLP", "#c9d4d8"), ("30 µL VLP buffer", "#e4e4e4")],
  "Blank: VLP scatter and background.", "VLP from the same tube as above"),
 ("A", "F10–F12  ·  3 wells", [("30 µL aptamer", "#7fbf6a"), ("30 µL binding buffer", "#e4e4e4")],
  "Free aptamer: baseline of the curve.", "aptamer at 2×, folded"),
 ("AB", "F7–F9  ·  3 wells", [("60 µL aptamer binding buffer", "#e4e4e4")],
  "Background for the aptamer-alone wells.", "no aptamer"),
 ("VB", "G1–G3  ·  3 wells", [("60 µL VLP buffer", "#b5b5b5")],
  "Background for the VLP-only controls.", "buffer with BSA + Tween"),
 ("F", "F1–F3  ·  3 wells", [("60 µL fluorescein", "#f4d03f")],
  "G check: must read 20 ± 5 mP.", "1 nM in 20 mM NaOH"),
 ("FB", "F4–F6  ·  3 wells", [("60 µL NaOH", "#fbeea0")],
  "Background for the fluorescein wells.", "20 mM, same bottle"),
]
y = 128
CH_ = 98
for k, wells, parts, purpose, note in cards:
    a(f'<rect x="{CX}" y="{y}" width="{CW}" height="{CH_-10}" rx="14" fill="#ffffff" stroke="#c9d4d8" stroke-width="1.6"/>')
    a(f'<circle cx="{CX+34}" cy="{y+44}" r="19" fill="{COL[k]}" stroke="#16242b" stroke-opacity=".35" stroke-width="1.4"/>')
    a(f'<text x="{CX+64}" y="{y+30}" font-size="21" font-weight="700" fill="#16242b">{esc(NAME[k])}</text>')
    a(f'<text x="{CX+64}" y="{y+53}" font-size="16" fill="#5a6b73">{esc(wells)}</text>')
    a(f'<text x="{CX+64}" y="{y+76}" font-size="16" fill="#16242b" font-style="italic">{esc(purpose)}</text>')
    bx, by, bw, bh = CX + 470, y + 14, 350, 38
    x0 = bx
    for lab, colr in parts:
        v = int(lab.split(" µL")[0]); w = bw * v / 60
        a(f'<rect x="{x0}" y="{by}" width="{w}" height="{bh}" fill="{colr}" stroke="#16242b" stroke-opacity=".45" stroke-width="1.4"/>')
        a(f'<text x="{x0+w/2}" y="{by+24}" font-size="14" font-weight="700" fill="#16242b" text-anchor="middle">{esc(lab)}</text>')
        x0 += w
    a(f'<text x="{bx+bw/2}" y="{by+bh+22}" font-size="14" fill="#5a6b73" text-anchor="middle">{esc("= 60 µL per well  ·  " + note)}</text>')
    y += CH_

# ---- group chips (bottom)
TY = 915
a(f'<text x="50" y="{TY}" font-size="26" font-weight="700" fill="#16242b">VLP tubes: one per concentration, about 160 µL each (3 × 30 + 2 × 30 = 150 µL used)</text>')
def rng(r, c0, n): return f"{LET[r]}{c0+1}–{LET[r]}{c0+n}" if n > 1 else f"{LET[r]}{c0+1}"
chipW, chipH = 277, 84
cx0, cy0 = 50, TY + 22
for g in range(12):
    col, row = g % 6, g // 6
    x, yy = cx0 + col * (chipW + 7), cy0 + row * (chipH + 10)
    sr, sc = g // 4, (g % 4) * 3
    br, bc = 3 + g // 6, (g % 6) * 2
    v = SERIES[g]
    a(f'<rect x="{x}" y="{yy}" width="{chipW}" height="{chipH}" rx="12" fill="#fff" stroke="#c9d4d8" stroke-width="1.6"/>')
    a(f'<rect x="{x}" y="{yy}" width="8" height="{chipH}" rx="4" fill="#2f6fb5"/>')
    a(f'<text x="{x+22}" y="{yy+27}" font-size="18" font-weight="700" fill="#16242b">Tube {g+1}: {fmtc(v*2)} µg/mL (final {fmtc(v)})</text>')
    a(f'<text x="{x+22}" y="{yy+52}" font-size="16" fill="#2f6fb5" font-weight="600">titration {rng(sr, sc, 3)}</text>')
    a(f'<text x="{x+22}" y="{yy+73}" font-size="16" fill="#b0652a" font-weight="600">VLP-only control {rng(br, bc, 2)}</text>')
a('</svg>')
open(OUT, "w", encoding="utf-8").write("\n".join(o))
print("wrote", OUT)
