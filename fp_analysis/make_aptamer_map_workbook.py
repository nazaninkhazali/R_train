#!/usr/bin/env python3
"""Build the aptamer binding workbook: one sheet per aptamer (plate map + live
calculations from the raw Spark counts) and a final sheet that accumulates every
aptamer and draws the binding curves.

Everything downstream of the two raw-count grids is a formula, so changing the G
factor, the window or the aptamer concentration updates every number and the chart.

Usage:  python3 make_aptamer_map_workbook.py [out.xlsx]
"""
import sys, re, openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.chart.marker import Marker
from openpyxl.chart.legend import LegendEntry

OUT = sys.argv[1] if len(sys.argv) > 1 else "results/comparison/Aptamer_binding_maps_and_curves.xlsx"
UP  = "/root/.claude/uploads/91b504f5-2674-5852-a1ef-8e73b2c457e3/"
CMP = "results/comparison/FP_comparison_all_plates.xlsx"

SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]   # ug/mL, 3 wells each, A1->C12
BLANK_D = [28, 28, 14, 14, 7, 7, 5.5, 5.5, 4.5, 4.5, 3.5, 3.5]
BLANK_E = [3, 3, 2.3, 2.3, 1.7, 1.7, 0.8, 0.8, 0.4, 0.4, 0.2, 0.2]

# ---------------------------------------------------------------- read the plates
def read_plate(fname):
    """Return (grids, header) from a Spark export; grids['par'|'perp'][row] = 12 values."""
    rows = [list(r) for r in openpyxl.load_workbook(fname, data_only=True).worksheets[0].iter_rows(values_only=True)]
    g, hdr = {}, {}
    for i, r in enumerate(rows):
        if r[0] in ("Rawdata (parallel)", "Rawdata (perpendicular)"):
            t = {}
            for rr in rows[i + 1:i + 10]:
                if rr[0] in list("ABCDEFGH"):
                    t[rr[0]] = [rr[c] if isinstance(rr[c], (int, float)) else None for c in range(1, 13)]
            g["par" if "parallel" in r[0] else "perp"] = t
        if r[0] and isinstance(r[0], str):
            for pat, lab in (("^Gain", "gain"), ("^Mirror", "mirror"), ("^G Factor", "G"),
                             ("^Temperature", "temp"), ("^Date:", "date"), ("^Lid lifter", "lid")):
                if re.search(pat, r[0]) and lab not in hdr:
                    v = [x for x in r[1:] if x not in (None, "")]
                    if v: hdr[lab] = v[0]
    return g, hdr

FULL = [("Buf-2",          "558f9c74-Method_Buf-2_full_series_with_20nM_aptamer_20261216_205252.xlsx", 20),
        ("SMV25 full",     "5f0dd456-Method_smv_full_and_full_series_20261214_195116.xlsx",            20),
        ("SMV25 variable", "5d75f51e-Method_set_up_smv_variable_full_series_20261214_215648.xlsx",     20),
        ("M6-2 full",      "261f42ba-Method_M6-2_full_and_full_series_20261215_175839.xlsx",           20),
        ("M6-2 variable",  "15adff15-Method_M6-2_variable_full_series_20261215_180613.xlsx",           20),
        ("AP4-11",         "3c3d1301-Method_AP4-11_20261216_211834.xlsx",                              20),
        ("AP17-4",         "aab7e9b0-Method_AP17-4_20261216_211140.xlsx",                               20)]
plates = {n: read_plate(UP + f) + (nM, f) for n, f, nM in FULL}

hi_sm = read_plate(UP + "5fd8c761-Method_SMV_and_M6-2_20261218_194826.xlsx")
hi_ap = read_plate(UP + "9d8d7f8a-Method_AP_and_Buf_20261218_195441.xlsx")

# Beier 1 Dec: raw counts kept in the comparison workbook's Data sheet
_ws = openpyxl.load_workbook(CMP, data_only=True)["Data"]
beier_wells = {r[1]: (r[4], r[5]) for r in _ws.iter_rows(min_row=2, values_only=True) if r[0] == "Beier 1 Dec"}

# ---------------------------------------------------------------- styling
AR   = "Arial"
def F(**k): return Font(name=AR, **k)
TITLE   = F(bold=True, size=14, color="1F4E79")
H2      = F(bold=True, size=11, color="1F4E79")
HEAD    = F(bold=True, size=9, color="FFFFFF")
BODY    = F(size=10)
SMALL   = F(size=9, color="505050")
NOTE    = Font(name=AR, size=9, italic=True, color="505050")
INPUTF  = F(size=10, color="0000FF", bold=True)
HFILL   = PatternFill("solid", fgColor="1F4E79")
INFILL  = PatternFill("solid", fgColor="FFF2CC")
MAPFILL = {"S": "DDEBF7", "B": "F2F2F2", "A": "FCE4D6", "F": "E2EFDA",
           "FB": "EDEDED", "AB": "EDEDED", "VB": "EDEDED", "": "FFFFFF"}
THIN    = Side(style="thin", color="BFBFBF")
BOX     = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def put(ws, cell, val, font=BODY, fmt=None, fill=None, align=None, border=None):
    c = ws[cell]; c.value = val; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if align: c.alignment = Alignment(horizontal=align, vertical="center")
    if border: c.border = border
    return c

APT_COLOR = {"Buf-2": "257DE0", "SMV25 full": "F47230", "SMV25 variable": "F47230",
             "M6-2 full": "00B894", "M6-2 variable": "00B894", "Beier": "F2A600",
             "AP4-11": "EE7FAC", "AP17-4": "008A17"}

# One-site fits, shift = Window x VLP / (Kd + VLP), by least squares on this workbook's own
# numbers (scipy curve_fit). Buf-2 reaches a plateau so BOTH its window and Kd are fitted; for
# every other aptamer the window is held at the Buf-2 value because its own plateau is unknown.
#   style "solid"  = Kd inside or near the measured range, the fit is a measurement
#   style "dashed" = Kd far beyond the highest VLP tested, the curve is an extrapolation
#   style None     = no fit drawn (see the reason on the sheet)
FIT = {
 "Buf-2":          dict(kd=34.0,  win=276.3, lo=26.7,  hi=44.6,   r2=0.992, style="solid",
                        note="Both the window and Kd are fitted: this series reaches 84 % bound, so the plateau is in the data."),
 "SMV25 full":     dict(kd=85.9,  win=217.2, lo=70.1, hi=106.9,  r2=0.944, style="solid",
                        note="Window held at the Buf-2 value. Kd is above the highest VLP tested (70 µg/mL), so treat it as an order of magnitude, not a measured constant."),
 "M6-2 full":      dict(kd=230.1, win=217.2, lo=192.8, hi=281.2, r2=0.932, style="dashed",
                        note="Window held at the Buf-2 value. Kd is roughly 3x beyond the highest VLP tested, so the curve above 70 µg/mL is extrapolation."),
 "SMV25 variable": dict(kd=724.4, win=217.2, lo=583.4, hi=944.1, r2=0.860, style="dashed",
                        note="Window held at the Buf-2 value. Kd is about 10x beyond the highest VLP tested; the fit mostly reflects the single 70 µg/mL point."),
 "Beier":          dict(kd=361.4, win=223.12, lo=189.4, hi=533.3, r2=0.603, style="dashed",
                        note="Window held at the OLD Buf-2 value of 223.12 mP: the 1 December Beier plate was not re-analysed when the blank rule changed, because its raw file is no longer to hand. Every other row on this sheet uses the 217.2 mP window. This plate also ran at 10 nM aptamer, and R2 is 0.60 on data that barely leaves the noise, so the curve is indicative only."),
 "M6-2 variable":  dict(kd=None, win=None, lo=None, hi=None, r2=-2.242, style=None,
                        note="No curve drawn. A one-site fit scores R2 = -2.2 here, i.e. worse than a flat line through the mean: the 70 µg/mL point sits below the 14 and 28 µg/mL points, which no binding curve can reproduce."),
 "AP4-11":         dict(kd=1140.2, win=217.2, lo=845.3, hi=1725.8, r2=0.720, style="dashed",
                        note="Window held at the Buf-2 value. The series from 0.2 to 28 µg/mL reads as no binding; the whole curve is "
                             "carried by the single 70 µg/mL point (+12.7 mP, p = 0.04). Kd is about 16x beyond the highest VLP measured."),
 "AP17-4":         dict(kd=None, win=None, lo=None, hi=None, r2=-0.012, style=None,
                        note="No curve drawn. No VLP amount gives a shift significantly above the free aptamer, the 70 µg/mL point included "
                             "(+7.6 ± 4.3 mP, p = 0.18), and the fitted Kd spans 79-4245 µg/mL. Drawing a binding curve would imply binding the data do not show."),
}
FITX = [round(0.2 * (100/0.2) ** (i/59), 4) for i in range(60)]   # 60 log-spaced VLP values
FITCELL = {}   # aptamer -> (sheet name, Kd cell, Window cell), so the last sheet can reuse the fit

def fit_block(ws, name, top, xcol="AL", ycol="AM"):
    """Fit parameters (editable) plus the dense curve the chart draws. Returns (hdr,last) or None."""
    f = FIT.get(name)
    put(ws, f"W{top}", "One-site fit", H2)
    if not f or f["style"] is None:
        put(ws, f"W{top+1}", f["note"] if f else "No fit.", NOTE)
        return None
    put(ws, f"W{top+1}", "Kd (µg/mL)", F(bold=True, size=9))
    put(ws, f"X{top+1}", f["kd"], INPUTF, fmt="0.0", fill=INFILL, align="center", border=BOX)
    put(ws, f"W{top+2}", "Window (mP)", F(bold=True, size=9))
    put(ws, f"X{top+2}", f["win"], INPUTF, fmt="0.0", fill=INFILL, align="center", border=BOX)
    put(ws, f"W{top+3}", "95 % CI on Kd", F(bold=True, size=9))
    put(ws, f"X{top+3}", f"{f['lo']:.0f} – {f['hi']:.0f}", F(size=9), align="center", border=BOX)
    put(ws, f"W{top+4}", "R²", F(bold=True, size=9))
    put(ws, f"X{top+4}", f["r2"], F(size=9), fmt="0.000", align="center", border=BOX)
    put(ws, f"W{top+5}", "shift = Window × VLP / (Kd + VLP). Change Kd or Window above and the fitted curve moves.", NOTE)
    put(ws, f"W{top+6}", f["note"], NOTE)
    kd, win = f"$X${top+1}", f"$X${top+2}"
    FITCELL[name] = (ws.title, f"$X${top+1}", f"$X${top+2}")
    put(ws, f"{xcol}{top}", "VLP", HEAD, fill=HFILL, align="center", border=BOX)
    put(ws, f"{ycol}{top}", "fitted shift", HEAD, fill=HFILL, align="center", border=BOX)
    for i, x in enumerate(FITX):
        r = top + 1 + i
        put(ws, f"{xcol}{r}", x, F(size=8), fmt="0.00")
        put(ws, f"{ycol}{r}", f"={win}*{xcol}{r}/({kd}+{xcol}{r})", F(size=8), fmt="0.0")
    return top, top + len(FITX)

def curve_chart(ws, name, hdr_row, last_row, anchor, logx=True, xmax=100, fit=None,
                xcol=38, ycol=39):
    """Line chart of the sheet's own shift-against-VLP helper block (cols W and X)."""
    ch = ScatterChart()
    ch.title = f"{name} — shift above free aptamer"
    ch.style = 2
    ch.x_axis.title = "VLP (µg/mL)"
    ch.y_axis.title = "Shift above free aptamer (mP)"
    if logx:
        ch.x_axis.scaling.logBase = 10
        ch.x_axis.scaling.min = 0.15
        ch.x_axis.scaling.max = xmax
    else:
        ch.x_axis.scaling.min = 0
        ch.x_axis.scaling.max = xmax
    ch.height, ch.width = 9.5, 17
    ch.roundedCorners = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    col = APT_COLOR.get(name, "257DE0")
    xref = Reference(ws, min_col=23, min_row=hdr_row + 1, max_row=last_row)
    yref = Reference(ws, min_col=24, min_row=hdr_row,     max_row=last_row)
    s = Series(yref, xref, title_from_data=True)
    s.marker = Marker(symbol="triangle" if "variable" in name else "circle", size=7)
    s.marker.graphicalProperties.solidFill = col
    s.marker.graphicalProperties.line.solidFill = col
    s.graphicalProperties.line.noFill = True          # measured points only
    s.smooth = False
    ch.series.append(s)
    if fit:
        fh, fl = fit
        fx = Reference(ws, min_col=xcol, min_row=fh + 1, max_row=fl)
        fy = Reference(ws, min_col=ycol, min_row=fh + 1, max_row=fl)
        fs = Series(fy, fx, title=f"{name} fit")
        fs.marker = Marker(symbol="none")
        fs.graphicalProperties.line.solidFill = col
        fs.graphicalProperties.line.width = 20000
        if FIT[name]["style"] == "dashed":
            fs.graphicalProperties.line.dashStyle = "dash"
        fs.smooth = True
        ch.series.append(fs)
    for t in (ch.title, ch.x_axis.title, ch.y_axis.title):
        if t is not None: t.overlay = False
    ch.legend = None
    ws.add_chart(ch, anchor)

def chart_data_block(ws, top, pairs):
    """Contiguous VLP / shift helper block in columns W and X. pairs = [(vlp, formula)]."""
    put(ws, f"W{top}", "Chart data", H2)
    put(ws, f"W{top+1}", "VLP (µg/mL)", HEAD, fill=HFILL, align="center", border=BOX)
    put(ws, f"X{top+1}", "shift (mP)",  HEAD, fill=HFILL, align="center", border=BOX)
    for n, (x, f) in enumerate(pairs):
        r = top + 2 + n
        put(ws, f"W{r}", x, F(size=9), fmt="0.0", align="center", border=BOX)
        put(ws, f"X{r}", f, F(size=9), fmt="0.0", border=BOX)
    put(ws, f"W{top+2+len(pairs)}", "Feeds the chart; pulled from the result table.", NOTE)
    return top + 1, top + 1 + len(pairs)      # header row, last row

def grid_block(ws, top, title, data, fmt="0", fill_by=None):
    """8x12 plate grid starting at `top` (col A = row letters, cols B..M = 1..12)."""
    put(ws, f"A{top}", title, H2)
    for j in range(12):
        put(ws, f"{CL(2+j)}{top+1}", j + 1, HEAD, fill=HFILL, align="center", border=BOX)
    put(ws, f"A{top+1}", "", HEAD, fill=HFILL, border=BOX)
    for i, R in enumerate("ABCDEFGH"):
        put(ws, f"A{top+2+i}", R, F(bold=True, size=9), align="center", border=BOX)
        for j in range(12):
            v = data.get(R, [None]*12)[j]
            f = PatternFill("solid", fgColor=fill_by[R][j]) if fill_by else None
            put(ws, f"{CL(2+j)}{top+2+i}", v, F(size=9), fmt=fmt, fill=f, align="center", border=BOX)
    return top + 10          # first free row after the block

wb = Workbook(); wb.remove(wb.active)

# ================================================================= Read me
rm = wb.create_sheet("Read me")
rm.sheet_view.showGridLines = False
rm.column_dimensions["A"].width = 34
rm.column_dimensions["B"].width = 14
for c in "CDEFGHIJ": rm.column_dimensions[c].width = 11
put(rm, "A1", "Aptamer binding to GII.4 VLP — plate maps and calculations", TITLE)
put(rm, "A2", "One sheet per aptamer: the plate map, the raw Spark counts, and every step of the calculation as a live formula. "
              "The last sheet collects all of them and draws the binding curves.", NOTE)

put(rm, "A4", "Constants — change these and the whole workbook follows", H2)
consts = [("G factor", 1.052, "Gfac", "Instrument correction between the parallel and perpendicular channels. Measured from a 24-well fluorescein calibration (12 fluorescein + 12 NaOH wells, mirror Dichroic 510)."),
          ("Full window (mP)", 223.12, "Window", "Polarization rise from fully free to fully bound aptamer. Measured on Buf-2 (plateau +186 mP at 5 nM; +187 mP at 70 ug/mL at 20 nM). Applied to every aptamer to convert a shift into % bound."),
          ("nM VP1 per ug/mL VLP", 17.14, "VP1perUg", "1 ug/mL of VLP protein = 17.14 nM VP1 monomer (VP1 = 58.3 kDa)."),
          ("Outlier tolerance", 0.25, "OutlierTol", "A well is suspect when its total intensity sits more than this fraction from its replicate median. Noted, not auto-removed.")]
r = 5
for lab, val, name, why in consts:
    put(rm, f"A{r}", lab, F(bold=True, size=10))
    c = put(rm, f"B{r}", val, INPUTF, fmt="0.000", fill=INFILL, align="center", border=BOX)
    put(rm, f"C{r}", why, NOTE)
    wb.defined_names.add(openpyxl.workbook.defined_name.DefinedName(name, attr_text=f"'Read me'!$B${r}"))
    r += 1

r += 1
put(rm, f"A{r}", "How every number on an aptamer sheet is built", H2); r += 1
steps = [("1. Blank", "Median of all VLP-only wells, per channel, on raw counts. Blanks are subtracted from counts, never from mP."),
         ("2. Net counts", "Net = raw count − blank, separately for the parallel and perpendicular channel. The blank is the VLP-only wells at that same VLP amount; the free-aptamer wells use the aptamer-buffer wells, which hold no VLP."),
         ("3. Polarization", "mP = 1000 × (G×Net∥ − Net⊥) / (G×Net∥ + Net⊥)"),
         ("4. Group mean", "Mean and SD of the three replicate wells at each VLP concentration."),
         ("5. Shift", "Mean mP at that VLP − mean mP of the free-aptamer wells on the SAME plate. This is the quantity to compare between aptamers; it barely depends on G."),
         ("6. % bound", "Shift ÷ full window × 100. Carries the window assumption above."),
         ("7. Single-point Kd", "Only where a plateau is reached. Where it is not, the sheet reports the shift and leaves Kd blank on purpose.")]
for a, b in steps:
    put(rm, f"A{r}", a, F(bold=True, size=10)); put(rm, f"C{r}", b, NOTE); r += 1

r += 1
put(rm, f"A{r}", "Well roles used in the plate maps", H2); r += 1
for code, lab in [("S", "aptamer + VLP (the titration)"), ("B", "VLP only, no aptamer — the blank"),
                  ("A", "free aptamer, no VLP — the baseline every shift is measured from"),
                  ("F", "fluorescein 1 nM (instrument check only, not used in any calculation)"),
                  ("FB", "fluorescein buffer (10 mM NaOH)"), ("AB", "aptamer buffer"), ("VB", "VLP buffer")]:
    put(rm, f"A{r}", code, F(bold=True, size=10), fill=PatternFill("solid", fgColor=MAPFILL.get(code, "FFFFFF")), align="center", border=BOX)
    put(rm, f"C{r}", lab, NOTE); r += 1

r += 2
put(rm, f"A{r}", "Blue bold on a yellow fill = a value you may change. Everything else is a formula.", NOTE)

# ================================================================= per-aptamer sheets
def series_sheet(name, grids, hdr, apt_nM, fname, note=None, extra=None):
    """A full 12-point titration on the standard map."""
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 24
    for c in "BCDEFGHIJKLM": ws.column_dimensions[c].width = 9.5
    for c in "OPQRSTUV": ws.column_dimensions[c].width = 11
    for c in "WX": ws.column_dimensions[c].width = 12

    put(ws, "A1", f"{name} — binding to GII.4 VLP", TITLE)
    if note: put(ws, "A2", note, NOTE)

    info = [("Source file", fname), ("Date", hdr.get("date", "")), ("Aptamer in well (nM)", apt_nM),
            ("Gain (Optimal)", hdr.get("gain", "")), ("Mirror", hdr.get("mirror", "")),
            ("Temperature (°C)", hdr.get("temp", "")), ("Lid", hdr.get("lid", "")), ("G factor used", "=Gfac")]
    put(ws, "A4", "Run", H2)
    for i, (k, v) in enumerate(info):
        put(ws, f"A{5+i}", k, F(bold=True, size=9))
        fnt = INPUTF if k == "Aptamer in well (nM)" else BODY
        fl  = INFILL if k == "Aptamer in well (nM)" else None
        put(ws, f"B{5+i}", v, fnt, fill=fl, border=BOX if fl else None,
            fmt="0.000" if k == "G factor used" else None)

    # ---- plate map
    roles, fills = {}, {}
    for i, R in enumerate("ABCDEFGH"):
        rr, ff = [], []
        for j in range(12):
            if R in "ABC":   code, txt = "S", f"VLP {SERIES[(i*12+j)//3]}"
            elif R == "D":   code, txt = "B", f"blank {BLANK_D[j]}"
            elif R == "E":   code, txt = "B", f"blank {BLANK_E[j]}"
            elif R == "F":   code, txt = (["F","F","F","FB","FB","FB","AB","AB","AB","A","A","A"][j],
                                          ["fluor","fluor","fluor","NaOH","NaOH","NaOH","apt buf","apt buf","apt buf","free apt","free apt","free apt"][j])
            elif R == "G" and j < 3: code, txt = "VB", "VLP buf"
            else:            code, txt = "", ""
            rr.append(txt); ff.append(MAPFILL.get(code, "FFFFFF"))
        roles[R], fills[R] = rr, ff
    top = 14
    nxt = grid_block(ws, top, "Plate map — what is in each well", roles, fmt="General", fill_by=fills)
    put(ws, f"A{top+11}", "Blue = aptamer + VLP · grey = VLP-only blank · orange = free aptamer · green = fluorescein check", NOTE)

    pr_top = top + 13
    nxt = grid_block(ws, pr_top, "Raw parallel counts (from the Spark export)", grids["par"])
    pp_top = pr_top + 13
    nxt = grid_block(ws, pp_top, "Raw perpendicular counts (from the Spark export)", grids["perp"])

    def cell(ch, well):
        R, j = well[0], int(well[1:]) - 1
        base = pr_top if ch == "par" else pp_top
        return f"{CL(2+j)}{base + 2 + 'ABCDEFGH'.index(R)}"

    # ---- blank
    br = pp_top + 13
    put(ws, f"A{br}", "Blank — matched to each VLP amount. The free-aptamer wells take the aptamer-buffer "
                      "wells F7-F9 instead, because they hold no VLP.", H2)
    for j, h in enumerate(["VLP (µg/mL)", "blank wells", "blank ∥", "blank ⊥"]):
        put(ws, f"{CL(1+j)}{br+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
    blank_row, levels = {}, sorted(set(SERIES), reverse=True)
    for n, v in enumerate(levels):
        rw = br + 2 + n
        bw = [f"D{j+1}" for j, x in enumerate(BLANK_D) if x == v] + \
             [f"E{j+1}" for j, x in enumerate(BLANK_E) if x == v]
        put(ws, f"A{rw}", v, F(size=9), fmt="0.0", align="center", border=BOX)
        put(ws, f"B{rw}", ", ".join(bw), F(size=9), align="center", border=BOX)
        put(ws, f"C{rw}", "=AVERAGE(" + ",".join(cell("par", w) for w in bw) + ")", F(size=9), fmt="0", border=BOX)
        put(ws, f"D{rw}", "=AVERAGE(" + ",".join(cell("perp", w) for w in bw) + ")", F(size=9), fmt="0", border=BOX)
        blank_row[v] = rw
    abr = br + 2 + len(levels)
    put(ws, f"A{abr}", "no VLP", F(size=9, bold=True), align="center", border=BOX)
    put(ws, f"B{abr}", "F7, F8, F9", F(size=9), align="center", border=BOX)
    put(ws, f"C{abr}", "=AVERAGE(" + ",".join(cell("par", f"F{j}") for j in (7, 8, 9)) + ")", F(size=9), fmt="0", border=BOX)
    put(ws, f"D{abr}", "=AVERAGE(" + ",".join(cell("perp", f"F{j}") for j in (7, 8, 9)) + ")", F(size=9), fmt="0", border=BOX)

    # ---- well-by-well
    wr = abr + 2
    put(ws, f"A{wr}", "Well-by-well calculation", H2)
    cols = ["Well", "Role", "VLP (µg/mL)", "Raw ∥", "Raw ⊥", "Net ∥", "Net ⊥", "mP"]
    for j, h in enumerate(cols):
        put(ws, f"{CL(1+j)}{wr+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
    wells = [(f"{R}{j+1}", "S", SERIES[(i*12+j)//3]) for i, R in enumerate("ABC") for j in range(12)]
    wells += [(f"F{j}", "A", None) for j in (10, 11, 12)]
    r0 = wr + 2
    for k, (w, role, conc) in enumerate(wells):
        rw = r0 + k
        put(ws, f"A{rw}", w, F(size=9), align="center", border=BOX)
        put(ws, f"B{rw}", role, F(size=9), align="center", border=BOX,
            fill=PatternFill("solid", fgColor=MAPFILL[role]))
        put(ws, f"C{rw}", conc if conc is not None else "—", F(size=9), fmt="0.0" if conc else "General", align="center", border=BOX)
        put(ws, f"D{rw}", f"={cell('par', w)}",  F(size=9), fmt="0", border=BOX)
        put(ws, f"E{rw}", f"={cell('perp', w)}", F(size=9), fmt="0", border=BOX)
        brw = blank_row[conc] if conc is not None else abr
        put(ws, f"F{rw}", f"=D{rw}-$C${brw}", F(size=9), fmt="0", border=BOX)
        put(ws, f"G{rw}", f"=E{rw}-$D${brw}", F(size=9), fmt="0", border=BOX)
        put(ws, f"H{rw}", f"=1000*(Gfac*F{rw}-G{rw})/(Gfac*F{rw}+G{rw})", F(size=9), fmt="0.0", border=BOX)
    r_end = r0 + len(wells) - 1
    free_rng = f"$H${r_end-2}:$H${r_end}"

    # ---- summary (to the right)
    sr = wr
    put(ws, f"O{sr}", "Result — mean of each triplicate", H2)
    sh = ["VLP (µg/mL)", "VLP (nM VP1)", "n", "mean mP", "SD", "shift (mP)", "% bound"]
    for j, h in enumerate(sh):
        put(ws, f"{CL(15+j)}{sr+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
    put(ws, f"O{sr+2}", "free aptamer", F(bold=True, size=9), border=BOX, fill=PatternFill("solid", fgColor=MAPFILL["A"]))
    put(ws, f"P{sr+2}", 0, F(size=9), fmt="0", align="center", border=BOX)
    put(ws, f"Q{sr+2}", 3, F(size=9), align="center", border=BOX)
    put(ws, f"R{sr+2}", f"=AVERAGE({free_rng})", F(bold=True, size=9), fmt="0.0", border=BOX)
    put(ws, f"S{sr+2}", f"=STDEV({free_rng})", F(size=9), fmt="0.0", border=BOX)
    put(ws, f"T{sr+2}", 0, F(size=9), fmt="0.0", align="center", border=BOX)
    put(ws, f"U{sr+2}", 0, F(size=9), fmt="0", align="center", border=BOX)
    order = sorted(range(12), key=lambda i: SERIES[i])
    srows = {}
    for n, i in enumerate(order):
        rw = sr + 3 + n
        a = r0 + i*3; b = a + 2
        put(ws, f"O{rw}", SERIES[i], F(size=9), fmt="0.0", align="center", border=BOX)
        put(ws, f"P{rw}", f"=O{rw}*VP1perUg", F(size=9), fmt="0.0", border=BOX)
        put(ws, f"Q{rw}", f"=COUNT(H{a}:H{b})", F(size=9), align="center", border=BOX)
        put(ws, f"R{rw}", f"=AVERAGE(H{a}:H{b})", F(size=9), fmt="0.0", border=BOX)
        put(ws, f"S{rw}", f"=STDEV(H{a}:H{b})", F(size=9), fmt="0.0", border=BOX)
        put(ws, f"T{rw}", f"=R{rw}-$R${sr+2}", F(bold=True, size=9), fmt="0.0", border=BOX)
        put(ws, f"U{rw}", f"=T{rw}/Window*100", F(size=9), fmt="0", border=BOX)
        srows[SERIES[i]] = rw
    last = sr + 3 + 11
    put(ws, f"O{last+2}", "Shift = mean mP at that VLP minus the free-aptamer mean of this plate.", NOTE)
    put(ws, f"O{last+3}", "% bound uses the full window on the Read me sheet.", NOTE)

    # optional extra single-point block (Buf-2 at 56 and 70)
    if extra:
        er = last + 5
        put(ws, f"O{er}", extra["title"], H2)
        for j, h in enumerate(["VLP (µg/mL)", "", "n", "mean mP", "SD", "shift (mP)", "% bound"]):
            put(ws, f"{CL(15+j)}{er+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
        for n, (ug, mp, sd, shift) in enumerate(extra["rows"]):
            rw = er + 2 + n
            put(ws, f"O{rw}", ug, F(size=9), fmt="0", align="center", border=BOX)
            put(ws, f"Q{rw}", 3, F(size=9), align="center", border=BOX)
            put(ws, f"R{rw}", mp, F(size=9), fmt="0.0", border=BOX)
            put(ws, f"S{rw}", sd, F(size=9), fmt="0.0", border=BOX)
            put(ws, f"T{rw}", shift, F(bold=True, size=9), fmt="0.0", border=BOX)
            put(ws, f"U{rw}", f"=T{rw}/Window*100", F(size=9), fmt="0", border=BOX)
            srows[ug] = rw
        put(ws, f"O{er+2+len(extra['rows'])}", extra["note"], NOTE)

    cd_h, cd_l = chart_data_block(ws, sr, [(x, f"=T{srows[x]}") for x in sorted(srows)])
    fit = fit_block(ws, name, cd_l + 3)
    curve_chart(ws, name, cd_h, cd_l, f"Z{sr}", logx=True, xmax=100, fit=fit)
    return srows

# --- the five 20 nM titrations
HI70 = ("From Method_SMV_and_M6-2_20261218 (same 20 nM aptamer, same pipeline): blanked with that "
        "plate's VLP-only wells. Adding it anchors the top of the curve.")
HIAP = ("From Method_AP_and_Buf_20261218 (same 20 nM aptamer, same pipeline): blanked with that plate's "
        "VLP-only wells in the AP binding buffer.")
EXTRAS = {
 "Buf-2":          {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(56, 218.7, 9.3, 169.3), (70, 236.0, 9.0, 186.6)],
                    "note": "From Method_AP_and_Buf_20261218: blanked with the VLP-only wells at the matching VLP amount. "
                            "The AP4-11 and AP17-4 wells of that same plate are on their own sheets."},
 "SMV25 full":     {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 184.2, 13.5, 110.4)], "note": HI70},
 "SMV25 variable": {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 73.1, 3.8, 19.4)],    "note": HI70},
 "M6-2 full":      {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 118.0, 4.9, 48.0)],   "note": HI70},
 "M6-2 variable":  {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 62.8, 3.8, 10.6)],    "note": HI70},
 "AP4-11":         {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 61.1, 0.5, 12.7)],    "note": HIAP},
 "AP17-4":         {"title": "Same aptamer at 20 nM, separate plate of 18 December",
                    "rows": [(70, 63.6, 6.7, 7.6)],     "note": HIAP},
}
shift_rows = {}
for name, fname, apt_nM in FULL:
    g, hdr = plates[name][0], plates[name][1]
    extra = EXTRAS.get(name)
    shift_rows[name] = series_sheet(name, g, hdr, apt_nM, fname, extra=extra)

# --- Beier (1 Dec, 10 nM) rebuilt from the stored raw counts
bg = {"par": {}, "perp": {}}
for R in "ABCDEFGH":
    bg["par"][R]  = [beier_wells.get(f"{R}{j+1}", (None, None))[0] for j in range(12)]
    bg["perp"][R] = [beier_wells.get(f"{R}{j+1}", (None, None))[1] for j in range(12)]
shift_rows["Beier"] = series_sheet(
    "Beier", bg, {"date": "2026-12-01", "gain": 176, "mirror": "Dichroic 510", "temp": "", "lid": "Lid"},
    10, "Method ... Beier 1 Dec 2026",
    note="Run at 10 nM aptamer, not 20 nM — compare its shifts with care. Raw counts recovered from the comparison workbook; rows G and H were not used on this plate.")

# ================================================================= single-point sheets
def _unused_point_sheet(name, grids, hdr, apt_nM, fname, blocks, mapspec, note, vlp_ug=70):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 24
    for c in "BCDEFGHIJKLM": ws.column_dimensions[c].width = 9.5
    for c in "OPQRSTUV": ws.column_dimensions[c].width = 11
    for c in "WX": ws.column_dimensions[c].width = 12
    put(ws, "A1", f"{name} — single high-VLP test", TITLE)
    put(ws, "A2", note, NOTE)
    for i, (k, v) in enumerate([("Source file", fname), ("Date", hdr.get("date", "")),
                                ("Aptamer in well (nM)", apt_nM), ("Gain (Optimal)", hdr.get("gain", "")),
                                ("Mirror", hdr.get("mirror", "")), ("Temperature (°C)", hdr.get("temp", "")),
                                ("Lid", hdr.get("lid", "")), ("G factor used", "=Gfac")]):
        put(ws, f"A{5+i}", k, F(bold=True, size=9))
        fnt = INPUTF if k == "Aptamer in well (nM)" else BODY
        put(ws, f"B{5+i}", v, fnt, fill=INFILL if fnt is INPUTF else None,
            border=BOX if fnt is INPUTF else None, fmt="0.000" if k == "G factor used" else None)
    roles, fills = {}, {}
    for R in "ABCDEFGH":
        roles[R] = [mapspec.get(f"{R}{j+1}", ("", ""))[1] for j in range(12)]
        fills[R] = [MAPFILL.get(mapspec.get(f"{R}{j+1}", ("", ""))[0], "FFFFFF") for j in range(12)]
    top = 14
    grid_block(ws, top, "Plate map — what is in each well", roles, fmt="General", fill_by=fills)
    pr_top, pp_top = top + 13, top + 26
    grid_block(ws, pr_top, "Raw parallel counts", grids["par"])
    grid_block(ws, pp_top, "Raw perpendicular counts", grids["perp"])
    def cell(ch, w):
        R, j = w[0], int(w[1:]) - 1
        return f"{CL(2+j)}{(pr_top if ch=='par' else pp_top) + 2 + 'ABCDEFGH'.index(R)}"
    wr = pp_top + 13
    put(ws, f"A{wr}", "Well-by-well calculation", H2)
    for j, h in enumerate(["Well", "What", "Blank used", "Raw ∥", "Raw ⊥", "Net ∥", "Net ⊥", "mP"]):
        put(ws, f"{CL(1+j)}{wr+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
    rw = wr + 2; group_rows = {}
    for label, wells, bwells in blocks:
        bp = "AVERAGE(" + ",".join(cell("par", w) for w in bwells) + ")"
        bq = "AVERAGE(" + ",".join(cell("perp", w) for w in bwells) + ")"
        first = rw
        for w in wells:
            put(ws, f"A{rw}", w, F(size=9), align="center", border=BOX)
            put(ws, f"B{rw}", label, F(size=9), border=BOX)
            put(ws, f"C{rw}", ", ".join(bwells), F(size=8, color="505050"), border=BOX)
            put(ws, f"D{rw}", f"={cell('par', w)}", F(size=9), fmt="0", border=BOX)
            put(ws, f"E{rw}", f"={cell('perp', w)}", F(size=9), fmt="0", border=BOX)
            put(ws, f"F{rw}", f"=D{rw}-{bp}", F(size=9), fmt="0", border=BOX)
            put(ws, f"G{rw}", f"=E{rw}-{bq}", F(size=9), fmt="0", border=BOX)
            put(ws, f"H{rw}", f"=1000*(Gfac*F{rw}-G{rw})/(Gfac*F{rw}+G{rw})", F(size=9), fmt="0.0", border=BOX)
            rw += 1
        group_rows[label] = (first, rw - 1)
    sr = wr
    put(ws, f"O{sr}", "Result", H2)
    for j, h in enumerate(["Condition", "n", "mean mP", "SD", "shift (mP)", "% bound"]):
        put(ws, f"{CL(15+j)}{sr+1}", h, HEAD, fill=HFILL, align="center", border=BOX)
    labels = list(group_rows)
    fa, fb = group_rows[labels[0]]
    out = {}
    for n, lab in enumerate(labels):
        a, b = group_rows[lab]; rr = sr + 2 + n
        put(ws, f"O{rr}", lab, F(size=9), border=BOX)
        put(ws, f"P{rr}", f"=COUNT(H{a}:H{b})", F(size=9), align="center", border=BOX)
        put(ws, f"Q{rr}", f"=AVERAGE(H{a}:H{b})", F(size=9), fmt="0.0", border=BOX)
        put(ws, f"R{rr}", f"=STDEV(H{a}:H{b})", F(size=9), fmt="0.0", border=BOX)
        if n == 0:
            put(ws, f"S{rr}", 0, F(size=9), fmt="0.0", align="center", border=BOX)
            put(ws, f"T{rr}", 0, F(size=9), fmt="0", align="center", border=BOX)
        else:
            put(ws, f"S{rr}", f"=Q{rr}-$Q${sr+2}", F(bold=True, size=9), fmt="0.0", border=BOX)
            put(ws, f"T{rr}", f"=S{rr}/Window*100", F(size=9), fmt="0", border=BOX)
            out[lab] = rr
    put(ws, f"O{sr+3+len(labels)}", "Each + VLP group is blanked with the VLP-only wells of the same buffer; "
        "the aptamer-alone group with the matching VLP-buffer wells.", NOTE)

    vlp_row = list(out.values())[0]
    cd_h, cd_l = chart_data_block(ws, sr, [(0, 0), (vlp_ug, f"=S{vlp_row}")])
    curve_chart(ws, name, cd_h, cd_l, f"Z{sr}", logx=False, xmax=80)
    fit_block(ws, name, cd_l + 3)
    return out

# ================================================================= All aptamers + chart
al = wb.create_sheet("All aptamers")
al.sheet_view.showGridLines = False
al.column_dimensions["A"].width = 16
for c in "BCDEFGHI": al.column_dimensions[c].width = 15
put(al, "A1", "All aptamers at 20 nM — shift above free aptamer against VLP", TITLE)
put(al, "A2", "Every value is pulled live from the aptamer sheet named in its column header. "
              "Comparing shifts rather than absolute mP removes the G factor and each aptamer's own label brightness.", NOTE)
put(al, "A3", "All seven are at 20 nM aptamer over 0.2–70 µg/mL VLP. Beier is left out: it was run at 10 nM and only to 28 µg/mL, "
              "so it is not comparable with these. Its data are on its own sheet.", NOTE)

COLS = [("Buf-2", "Buf-2", 20), ("SMV25 full", "SMV25 full", 20), ("SMV25 variable", "SMV25 variable", 20),
        ("M6-2 full", "M6-2 full", 20), ("M6-2 variable", "M6-2 variable", 20),
        ("AP4-11", "AP4-11", 20), ("AP17-4", "AP17-4", 20)]
XV = sorted(set(SERIES)) + [56, 70]
hdr_row = 5
put(al, f"A{hdr_row}", "VLP (µg/mL)", HEAD, fill=HFILL, align="center", border=BOX)
for j, (lab, sheet, nM) in enumerate(COLS):
    put(al, f"{CL(2+j)}{hdr_row}", f"{lab} ({nM} nM)", HEAD, fill=HFILL, align="center", border=BOX)

for i, x in enumerate(XV):
    rw = hdr_row + 1 + i
    put(al, f"A{rw}", x, F(size=9), fmt="0.0", align="center", border=BOX)
    for j, (lab, sheet, nM) in enumerate(COLS):
        src = shift_rows[sheet].get(x)
        v = f"='{sheet}'!T{src}" if src else None
        put(al, f"{CL(2+j)}{rw}", v, F(size=9), fmt="0.0", border=BOX)
last_row = hdr_row + len(XV)

# fit parameters, beside the data table
put(al, "K4", "One-site fit — shift = Window × VLP / (Kd + VLP)", H2)
for j, h in enumerate(["Aptamer", "Kd (µg/mL)", "95 % CI", "Window (mP)", "R²", "Curve"]):
    put(al, f"{CL(11+j)}{hdr_row}", h, HEAD, fill=HFILL, align="center", border=BOX)
fit_order = ["Buf-2", "SMV25 full", "M6-2 full", "SMV25 variable", "AP4-11", "M6-2 variable", "AP17-4"]
for n, nm in enumerate(fit_order):
    f = FIT[nm]; rw = hdr_row + 1 + n
    put(al, f"K{rw}", nm, F(size=9), border=BOX)
    put(al, f"L{rw}", f["kd"] if f["kd"] else "—", F(size=9), fmt="0.0" if f["kd"] else "General", align="center", border=BOX)
    put(al, f"M{rw}", f"{f['lo']:.0f} – {f['hi']:.0f}" if f["lo"] else "—", F(size=9), align="center", border=BOX)
    put(al, f"N{rw}", f["win"] if f["win"] else "—", F(size=9), fmt="0.0" if f["win"] else "General", align="center", border=BOX)
    put(al, f"O{rw}", f["r2"] if f["r2"] is not None else "—", F(size=9), fmt="0.000" if f["r2"] is not None else "General", align="center", border=BOX)
    put(al, f"P{rw}", {"solid": "measured", "dashed": "extrapolated", None: "none"}[f["style"]], F(size=9), align="center", border=BOX)
put(al, f"K{hdr_row+len(fit_order)+2}", "Fitted by least squares on this workbook's own shifts. Only Buf-2 reaches a plateau, so only its "
    "window is fitted; the rest are held at the Buf-2 window of 223 mP, which makes their Kd an order of magnitude, not a constant.", NOTE)
put(al, f"K{hdr_row+len(fit_order)+3}", "\"extrapolated\" = the fitted Kd lies beyond the highest VLP measured, so that curve is drawn dashed.", NOTE)

# dense fitted curves, pulled live from each aptamer sheet's own Kd and Window cells
FITTED = [nm for nm in ["Buf-2", "SMV25 full", "M6-2 full", "SMV25 variable", "AP4-11"] if nm in FITCELL]
fg = 4
put(al, f"AA{fg}", "Fitted curves (feed the chart)", H2)
put(al, f"AA{fg+1}", "VLP", HEAD, fill=HFILL, align="center", border=BOX)
for j, nm in enumerate(FITTED):
    put(al, f"{CL(28+j)}{fg+1}", nm, HEAD, fill=HFILL, align="center", border=BOX)
for i, x in enumerate(FITX):
    rw = fg + 2 + i
    put(al, f"AA{rw}", x, F(size=8), fmt="0.00")
    for j, nm in enumerate(FITTED):
        sh, kd, win = FITCELL[nm]
        put(al, f"{CL(28+j)}{rw}", f"='{sh}'!{win}*$AA{rw}/('{sh}'!{kd}+$AA{rw})", F(size=8), fmt="0.0")
fg_last = fg + 1 + len(FITX)

put(al, f"A{last_row+2}", "Every aptamer on one pair of axes — the chart below:", H2)

ch = ScatterChart()
ch.title = "GII.4 VLP binding of all aptamers at 20 nM — measured points with one-site fits"
ch.style = 2
ch.x_axis.title = "VLP (µg/mL)"
ch.y_axis.title = "Shift above free aptamer (mP)"
ch.x_axis.scaling.logBase = 10
ch.x_axis.scaling.min = 0.15
ch.x_axis.scaling.max = 100
ch.y_axis.scaling.min = -20
ch.height, ch.width = 15, 29
ch.roundedCorners = False
ch.x_axis.delete = False
ch.y_axis.delete = False
xref = Reference(al, min_col=1, min_row=hdr_row + 1, max_row=last_row)
PAL = ["257DE0", "F47230", "F47230", "00B894", "00B894", "EE7FAC", "008A17"]
DATA_NAMES = [c[0] for c in COLS]
for j in range(len(COLS)):
    yref = Reference(al, min_col=2 + j, min_row=hdr_row, max_row=last_row)
    sd = Series(yref, xref, title_from_data=True)
    sd.marker = Marker(symbol="triangle" if j in (2, 4) else "circle", size=7)
    sd.marker.graphicalProperties.solidFill = PAL[j]
    sd.marker.graphicalProperties.line.solidFill = PAL[j]
    sd.graphicalProperties.line.noFill = True        # measured points only
    sd.smooth = False
    ch.series.append(sd)
hide = []
for j, nm in enumerate(FITTED):
    fx = Reference(al, min_col=27, min_row=fg + 2, max_row=fg_last)
    fy = Reference(al, min_col=28 + j, min_row=fg + 2, max_row=fg_last)
    fs = Series(fy, fx, title=f"{nm} fit")
    fs.marker = Marker(symbol="none")
    fs.graphicalProperties.line.solidFill = PAL[DATA_NAMES.index(nm)]
    fs.graphicalProperties.line.width = 20000
    if FIT[nm]["style"] == "dashed":
        fs.graphicalProperties.line.dashStyle = "dash"
    fs.smooth = True
    ch.series.append(fs)
    hide.append(len(ch.series) - 1)
for t in (ch.title, ch.x_axis.title, ch.y_axis.title):
    if t is not None: t.overlay = False
ch.legend.position = "r"
ch.legend.overlay = False
ch.legend.legendEntry = [LegendEntry(idx=i, delete=True) for i in hide]   # fits share their aptamer's colour
al.add_chart(ch, f"A{last_row+3}")

fn = last_row + 34
put(al, f"A{fn}",   "Markers are measured means; lines are the one-site fits in the table above. A dashed line means the fitted "
                    "Kd lies beyond the highest VLP measured, so that part of the curve is extrapolation.", NOTE)
put(al, f"A{fn+1}", "M6-2 variable and AP17-4 are drawn as points with no curve: see the Curve column above for why.", NOTE)
put(al, f"A{fn+2}", "Blank cells in the table mean that VLP amount was not measured for that aptamer, not that the shift was zero. "
                    "Beier was run at 10 nM aptamer and only to 28 µg/mL; every other aptamer at 20 nM, 0.2 to 70 µg/mL.", NOTE)
al.freeze_panes = "A6"

wb.save(OUT)
print("saved", OUT, "| sheets:", wb.sheetnames)
