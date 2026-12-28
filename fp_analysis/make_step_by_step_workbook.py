#!/usr/bin/env python3
"""Build a step-by-step Excel workbook for ONE Tecan FP titration plate (standard Buf-2 plate map).

Every number after the raw data is a live Excel formula, so the sheets can be rebuilt by hand and compared.
usage: python3 make_step_by_step_workbook.py TECAN_EXPORT.xlsx OUT.xlsx [G]

Plate map (final VLP, ug/mL): A1-C12 titration (3 wells per VLP), D1-E12 VLP-only blanks (2 wells per VLP),
F1-F3 fluorescein, F4-F6 NaOH, F7-F9 aptamer buffer, F10-F12 free aptamer, G1-G3 VLP buffer.
"""
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.formatting.rule import FormulaRule
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.chart.error_bar import ErrorBars
from openpyxl.chart.data_source import NumDataSource, NumRef
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties

SRC = sys.argv[1]
OUT = sys.argv[2]
G_DEFAULT = float(sys.argv[3]) if len(sys.argv) > 3 else None

SER = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]   # tube order on the plate
ASC = sorted(SER)

# ---------------------------------------------------------------- read the Tecan export
src = openpyxl.load_workbook(SRC, data_only=True)["Result sheet"]
rows = list(src.iter_rows(values_only=True))

def block(title):
    for i, r in enumerate(rows):
        if r[0] == title:
            return [[rows[i + 2 + a][1 + b] for b in range(12)] for a in range(8)]
    raise SystemExit(f"block not found: {title}")

PAR = block("Rawdata (parallel)")
PERP = block("Rawdata (perpendicular)")
TEC = block("Label 1 [mP]")
g_file = next(r[4] for r in rows if r[0] == "G Factor Calibrated")
date = next(r[4] for r in rows if r[0] == "Date:")
G = G_DEFAULT or g_file

# ---------------------------------------------------------------- styles
FN = "Arial"
f_norm = Font(name=FN, size=10)
f_bold = Font(name=FN, size=10, bold=True)
f_title = Font(name=FN, size=14, bold=True)
f_sub = Font(name=FN, size=10, color="4A5568")
f_in = Font(name=FN, size=10, color="0000FF")            # typed / copied numbers
f_note = Font(name=FN, size=9, italic=True, color="4A5568")
f_warn = Font(name=FN, size=10, bold=True, color="B5540E")
fill_hdr = PatternFill("solid", start_color="E4ECF7")
fill_in = PatternFill("solid", start_color="FFF2CC")
fill_key = PatternFill("solid", start_color="E6F2E6")
thin = Side(style="thin", color="C8D0DC")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
ctr = Alignment(horizontal="center", vertical="center", wrap_text=True)

wb = openpyxl.Workbook()
wb.remove(wb.active)
S0 = wb.create_sheet("Start here")
S1 = wb.create_sheet("1 Raw data")
S2 = wb.create_sheet("2 Blank")
S3 = wb.create_sheet("3 Wells")
S4 = wb.create_sheet("4 By VLP")
S5 = wb.create_sheet("5 Fit")
S6 = wb.create_sheet("6 K scan")
for s in wb:
    s.sheet_view.showGridLines = False

def put(ws, ref, v, font=f_norm, fmt=None, fill=None, align=None, border=False):
    c = ws[ref]
    c.value = v
    c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if align: c.alignment = align
    if border: c.border = box
    return c

def header(ws, row, labels, col0=1, height=42):
    for i, t in enumerate(labels):
        put(ws, f"{L(col0 + i)}{row}", t, f_bold, fill=fill_hdr, align=ctr, border=True)
    ws.row_dimensions[row].height = height

def name(nm, ref):
    wb.defined_names[nm] = DefinedName(nm, attr_text=ref)

# ================================================================= 1 Raw data
ws = S1
put(ws, "A1", "Step 1 - Raw data from the Tecan", f_title)
put(ws, "A2", f"Plate read {date}. Numbers in blue are copied from the Tecan file; nothing is calculated on this sheet.", f_sub)
put(ws, "A3", "G factor", f_bold)
put(ws, "E3", G, Font(name=FN, size=10, color="0000FF", bold=True), "0.000", fill_in, border=True)
put(ws, "F3", f"Tecan file header says {g_file}. Change it to see how little mP moves (the report uses 1.052 for every plate).", f_note)
put(ws, "A4", "Bad-well tolerance", f_bold)
put(ws, "E4", 0.25, Font(name=FN, size=10, color="0000FF", bold=True), "0%", fill_in, border=True)
put(ws, "F4", "A well is left out if its total intensity is more than this far from the median of its group.", f_note)
name("Gfactor", "'1 Raw data'!$E$3")
name("Tol", "'1 Raw data'!$E$4")

def plate_block(top, title, data, fmt="#,##0"):
    put(ws, f"A{top}", title, f_bold)
    put(ws, f"A{top + 1}", "", f_bold, fill=fill_hdr, border=True)
    for c in range(12):
        put(ws, f"{L(2 + c)}{top + 1}", c + 1, f_bold, fill=fill_hdr, align=ctr, border=True)
    for r in range(8):
        put(ws, f"A{top + 2 + r}", "ABCDEFGH"[r], f_bold, fill=fill_hdr, align=ctr, border=True)
        for c in range(12):
            v = data[r][c]
            put(ws, f"{L(2 + c)}{top + 2 + r}", v, f_in, fmt, border=True)

plate_block(6, "Raw intensity, PARALLEL channel (Tecan 'Rawdata (parallel)')", PAR)
plate_block(18, "Raw intensity, PERPENDICULAR channel (Tecan 'Rawdata (perpendicular)')", PERP)
plate_block(30, "Tecan's own mP (Tecan 'Label 1 [mP]') - used only to check our formula on sheet 3", TEC, "0")
PAR0, PERP0, TEC0, MAP0 = 8, 20, 32, 44     # first data row (row A) of each block

# plate map
put(ws, "A42", "What is in each well (final VLP in ug/mL for the numbers)", f_bold)
put(ws, "A43", "", f_bold, fill=fill_hdr, border=True)
for c in range(12):
    put(ws, f"{L(2 + c)}43", c + 1, f_bold, fill=fill_hdr, align=ctr, border=True)
FILL = dict(T="DCEBFA", V="FCE5D0", A="E3F4E8", B="EEEEEE", C="F5E6F5", F="FFF7CC", N="F3F3F3")
def cell_kind(r, c):
    if r < 3: return "T", SER[r * 4 + c // 3]
    if r == 3: return "V", SER[c // 2]
    if r == 4: return "V", SER[6 + c // 2]
    if r == 5: return ("F", "FL") if c < 3 else ("N", "NaOH") if c < 6 else ("B", "Buf") if c < 9 else ("A", "Apt")
    if r == 6 and c < 3: return "C", "VLP buf"
    return None, None
for r in range(8):
    put(ws, f"A{MAP0 + r}", "ABCDEFGH"[r], f_bold, fill=fill_hdr, align=ctr, border=True)
    for c in range(12):
        k, v = cell_kind(r, c)
        cl = put(ws, f"{L(2 + c)}{MAP0 + r}", v, f_norm, align=ctr, border=True)
        if k: cl.fill = PatternFill("solid", start_color=FILL[k])
leg = [("T", "Aptamer + VLP (titration, 3 wells per VLP)"), ("V", "VLP only (blank, 2 wells per VLP)"),
       ("A", "Apt = free aptamer"), ("B", "Buf = aptamer buffer"), ("C", "VLP buffer"),
       ("F", "FL = fluorescein"), ("N", "NaOH")]
for i, (k, t) in enumerate(leg):
    put(ws, f"A{54 + i}", "", fill=PatternFill("solid", start_color=FILL[k]), border=True)
    put(ws, f"B{54 + i}", t)
ws.column_dimensions["A"].width = 6
for c in range(2, 14): ws.column_dimensions[L(c)].width = 9.5
ws.freeze_panes = "B6"

# ================================================================= 2 Blank
ws = S2
put(ws, "A1", "Step 2 - The blank (background to subtract)", f_title)
put(ws, "A2", "Wells with everything except the aptamer. Whatever they read is not binding, so it is subtracted from each channel BEFORE mP is calculated.", f_sub)
put(ws, "A4", "2a. Pooled blank = median of the 24 VLP-only wells (D1:E12)", f_bold)
header(ws, 5, ["", "Parallel", "Perpendicular"], height=20)
vo = lambda ch0: f"'1 Raw data'!$B${ch0 + 3}:$M${ch0 + 4}"        # D1:E12 in a block
stats = [("Median  (the value we subtract)", "MEDIAN({})", "#,##0"), ("Mean", "AVERAGE({})", "#,##0"),
         ("Standard deviation", "STDEV({})", "#,##0"), ("Lowest well", "MIN({})", "#,##0"),
         ("Highest well", "MAX({})", "#,##0")]
for i, (lab, fm, nf) in enumerate(stats):
    r = 6 + i
    put(ws, f"A{r}", lab, f_bold if i == 0 else f_norm)
    put(ws, f"B{r}", "=" + fm.format(vo(PAR0)), f_bold if i == 0 else f_norm, nf, fill_key if i == 0 else None, border=True)
    put(ws, f"C{r}", "=" + fm.format(vo(PERP0)), f_bold if i == 0 else f_norm, nf, fill_key if i == 0 else None, border=True)
put(ws, "A11", "Spread (SD / mean)", f_norm)
put(ws, "B11", "=B8/B7", f_norm, "0.0%", border=True)
put(ws, "C11", "=C8/C7", f_norm, "0.0%", border=True)
put(ws, "A12", "Why the median? One odd well cannot move it. Every well on the plate is blanked with these two numbers.", f_note)
name("Blank_par", "'2 Blank'!$B$6")
name("Blank_perp", "'2 Blank'!$C$6")

put(ws, "A14", "2b. Does the blank change with the amount of VLP?  (It should not - then one pooled blank is fair.)", f_bold)
header(ws, 15, ["VLP (ug/mL)", "Mean parallel of its 2 wells", "Mean perpendicular of its 2 wells",
                "Total intensity (G x par + 2 x perp)", "log10 (VLP)"])
for i, v in enumerate(ASC):
    k = SER.index(v)
    rowL, c0 = ("D", 2 * k) if k < 6 else ("E", 2 * (k - 6))
    rr = 16 + i
    for ch0, col in ((PAR0, "B"), (PERP0, "C")):
        rn = ch0 + (3 if rowL == "D" else 4)
        put(ws, f"{col}{rr}", f"=AVERAGE('1 Raw data'!{L(2 + c0)}{rn}:{L(3 + c0)}{rn})", f_norm, "#,##0", border=True)
    put(ws, f"A{rr}", v, f_in, "0.0", border=True)
    put(ws, f"D{rr}", f"=Gfactor*B{rr}+2*C{rr}", f_norm, "#,##0", border=True)
    put(ws, f"E{rr}", f"=LOG10(A{rr})", f_norm, "0.00", border=True)
put(ws, "A28", "Change in blank per tenfold more VLP", f_bold)
put(ws, "D28", "=SLOPE(D16:D27,E16:E27)/AVERAGE(D16:D27)", f_bold, "0.0%", fill_key, border=True)
put(ws, "E28", "plate-protocol limit: under 5 %", f_note)

put(ws, "A30", "2c. Check: VLP-buffer wells G1:G3 (buffer only, no VLP)", f_bold)
header(ws, 31, ["", "Parallel", "Perpendicular"], height=20)
put(ws, "A32", "Mean of G1:G3")
put(ws, "B32", f"=AVERAGE('1 Raw data'!B{PAR0 + 6}:D{PAR0 + 6})", f_norm, "#,##0", border=True)
put(ws, "C32", f"=AVERAGE('1 Raw data'!B{PERP0 + 6}:D{PERP0 + 6})", f_norm, "#,##0", border=True)
put(ws, "A33", "Difference from the pooled blank")
put(ws, "B33", "=B32/B6-1", f_norm, "0.0%", border=True)
put(ws, "C33", "=C32/C6-1", f_norm, "0.0%", border=True)
put(ws, "A35", "Use ONE blank, not two.", f_warn)
put(ws, "A36", "The VLP-only wells already contain the buffer and the plate. G1:G3 reads the same as them, so subtracting 'VLP alone' AND 'VLP buffer' removes the same background twice and leaves too little signal.", f_note)
ws.column_dimensions["A"].width = 38
for col in "BCDE": ws.column_dimensions[col].width = 20

# ================================================================= 3 Wells
ws = S3
put(ws, "A1", "Step 3 - Every well on its own: subtract the blank, then mP and intensity", f_title)
put(ws, "A2", "mP = 1000 x (G x parallel - perpendicular) / (G x parallel + perpendicular), after the blank has been taken off each channel. Red rows are left out.", f_sub)
header(ws, 4, ["Well", "Type", "VLP (ug/mL)", "Raw parallel", "Raw perpendicular", "Net parallel (raw - blank)",
               "Net perpendicular (raw - blank)", "mP", "Net total intensity (G x par + 2 x perp)",
               "Raw total intensity (for the bad-well test)", "Median of its 3 wells", "Off by", "Use? (1 = yes)",
               "", "Tecan mP (no blank)", "Our mP (no blank)", "Difference"], height=58)
W0 = 5
wells = []     # (well, type, vlp, r, c)
for k, v in enumerate(SER):
    r, c0 = k // 4, 3 * (k % 4)
    for j in range(3): wells.append((f"{'ABC'[r]}{c0 + j + 1}", "Titration", v, r, c0 + j))
for j in range(3): wells.append((f"F{10 + j}", "Free aptamer", 0, 5, 9 + j))
for i, (wn, ty, v, r, c) in enumerate(wells):
    rr = W0 + i
    g0 = W0 + 3 * (i // 3)
    put(ws, f"A{rr}", wn, f_bold, border=True)
    put(ws, f"B{rr}", ty, f_norm, border=True)
    put(ws, f"C{rr}", v, f_in, "0.0", border=True)
    put(ws, f"D{rr}", f"='1 Raw data'!{L(2 + c)}{PAR0 + r}", f_norm, "#,##0", border=True)
    put(ws, f"E{rr}", f"='1 Raw data'!{L(2 + c)}{PERP0 + r}", f_norm, "#,##0", border=True)
    put(ws, f"F{rr}", f"=D{rr}-Blank_par", f_norm, "#,##0", border=True)
    put(ws, f"G{rr}", f"=E{rr}-Blank_perp", f_norm, "#,##0", border=True)
    put(ws, f"H{rr}", f"=1000*(Gfactor*F{rr}-G{rr})/(Gfactor*F{rr}+G{rr})", f_bold, "0.0", fill_key, border=True)
    put(ws, f"I{rr}", f"=Gfactor*F{rr}+2*G{rr}", f_norm, "#,##0", border=True)
    put(ws, f"J{rr}", f"=Gfactor*D{rr}+2*E{rr}", f_norm, "#,##0", border=True)
    put(ws, f"K{rr}", f"=MEDIAN(J{g0}:J{g0 + 2})", f_norm, "#,##0", border=True)
    put(ws, f"L{rr}", f"=ABS(J{rr}-K{rr})/K{rr}", f_norm, "0%", border=True)
    put(ws, f"M{rr}", f"=IF(L{rr}<=Tol,1,0)", f_bold, "0", border=True, align=Alignment(horizontal="center"))
    put(ws, f"O{rr}", f"='1 Raw data'!{L(2 + c)}{TEC0 + r}", f_norm, "0", border=True)
    put(ws, f"P{rr}", f"=1000*(Gfactor*D{rr}-E{rr})/(Gfactor*D{rr}+E{rr})", f_norm, "0.0", border=True)
    put(ws, f"Q{rr}", f"=P{rr}-O{rr}", f_norm, "0.0", border=True)
WN = W0 + len(wells) - 1                        # last well row
ws.conditional_formatting.add(f"A{W0}:M{WN}", FormulaRule(formula=[f"$M{W0}=0"], fill=PatternFill("solid", start_color="F8D7D2", end_color="F8D7D2")))
put(ws, "O2", "Largest gap to Tecan's own mP:", f_note)
put(ws, "Q2", f"=MAX(MAX(Q{W0}:Q{WN}),-MIN(Q{W0}:Q{WN}))", f_bold, "0.00", fill_key, border=True)
put(ws, f"A{WN + 2}", "Right-hand block: with NO blank subtracted, our formula should land on the Tecan's mP (it only rounds to whole numbers). That proves the formula and G are right before the blank is added.", f_note)
widths = dict(A=7, B=12, C=10, D=11, E=13, F=13, G=14, H=9, I=17, J=17, K=12, L=8, M=9, N=3, O=12, P=12, Q=11)
for k_, w_ in widths.items(): ws.column_dimensions[k_].width = w_
ws.freeze_panes = "D5"

# ================================================================= 4 By VLP
ws = S4
put(ws, "A1", "Step 4 - Average the wells of each VLP amount", f_title)
put(ws, "A2", "Only wells marked Use = 1 on sheet 3 are averaged. Two ways to the same mP: left = average the counts first (your method); right = average the per-well mP (gives the SD).", f_sub)
header(ws, 5, ["VLP (ug/mL)", "Wells used", "Mean raw parallel", "Mean raw perpendicular", "Net parallel", "Net perpendicular",
               "mP of the averaged counts", "Net total intensity", "Intensity vs free aptamer",
               "mP well 1", "mP well 2", "mP well 3", "Mean mP", "SD", "SEM", "Shift above free aptamer",
               "Method gap (left - right)"], height=58)
put(ws, "A4", "Averaging the counts (steps 1-3 of your plan)", f_bold)
put(ws, "J4", "Averaging the mP of each well", f_bold)
W3 = "'3 Wells'!"
def wells_rows(v):
    if v == 0: return [W0 + 36 + j for j in range(3)]
    k = SER.index(v)
    return [W0 + 3 * k + j for j in range(3)]
by_rows = [0] + ASC
for i, v in enumerate(by_rows):
    rr = 6 + i
    put(ws, f"A{rr}", "free aptamer" if v == 0 else v, f_in if v else f_bold, "0.0", border=True)
    crit = f"{W3}$C${W0}:$C${WN},{ 0 if v == 0 else f'$A{rr}' },{W3}$M${W0}:$M${WN},1"
    put(ws, f"B{rr}", f"=COUNTIFS({crit})", f_norm, "0", border=True)
    put(ws, f"C{rr}", f"=AVERAGEIFS({W3}$D${W0}:$D${WN},{crit})", f_norm, "#,##0", border=True)
    put(ws, f"D{rr}", f"=AVERAGEIFS({W3}$E${W0}:$E${WN},{crit})", f_norm, "#,##0", border=True)
    put(ws, f"E{rr}", f"=C{rr}-Blank_par", f_norm, "#,##0", border=True)
    put(ws, f"F{rr}", f"=D{rr}-Blank_perp", f_norm, "#,##0", border=True)
    put(ws, f"G{rr}", f"=1000*(Gfactor*E{rr}-F{rr})/(Gfactor*E{rr}+F{rr})", f_norm, "0.0", border=True)
    put(ws, f"H{rr}", f"=Gfactor*E{rr}+2*F{rr}", f_norm, "#,##0", border=True)
    put(ws, f"I{rr}", f"=H{rr}/$H$6", f_norm, "0.00", border=True)
    for j, wr in enumerate(wells_rows(v)):
        put(ws, f"{L(10 + j)}{rr}", f'=IF({W3}M{wr}=1,{W3}H{wr},"")', f_norm, "0.0", border=True)
    put(ws, f"M{rr}", f"=AVERAGE(J{rr}:L{rr})", f_bold, "0.0", fill_key, border=True)
    put(ws, f"N{rr}", f'=IF(COUNT(J{rr}:L{rr})>1,STDEV(J{rr}:L{rr}),"")', f_norm, "0.0", border=True)
    put(ws, f"O{rr}", f'=IF(COUNT(J{rr}:L{rr})>1,N{rr}/SQRT(B{rr}),"")', f_norm, "0.0", border=True)
    if v:
        put(ws, f"P{rr}", f"=M{rr}-$M$6", f_bold, "0.0", fill_key, border=True)
    else:
        put(ws, f"P{rr}", 0, f_norm, "0.0", border=True)
    put(ws, f"Q{rr}", f"=G{rr}-M{rr}", f_norm, "0.0", border=True)
BY_FIRST, BY_LAST = 7, 18
put(ws, "A20", "How to read this", f_bold)
notes = ["Shift = mean mP of aptamer + VLP minus mean mP of free aptamer (row 6). It is the binding signal; it is what is plotted and fitted.",
         "SD: how far one well typically sits from its group average. SEM = SD / sqrt(wells): how well the average itself is known.",
         "Intensity vs free aptamer: 1.00 = as bright as free aptamer. A fall as VLP rises means the dye is partly quenched on binding.",
         "Method gap: averaging counts first and averaging mP first agree to about 1 mP, so either order is fine."]
for i, t in enumerate(notes): put(ws, f"A{21 + i}", t, f_note)
ws.column_dimensions["A"].width = 13
for c in range(2, 18): ws.column_dimensions[L(c)].width = 12.5
ws.freeze_panes = "B6"

# ================================================================= 5 Fit
ws = S5
put(ws, "A1", "Step 5 - Fit the binding curve and measure how good it is", f_title)
put(ws, "A2", "Model (one-site binding):   shift = W x VLP / (K + VLP).   W = the most shift possible, K = VLP amount giving half of W.", f_sub)
put(ws, "A4", "Best-fit values  (found on sheet 6, no Solver needed)", f_bold)
put(ws, "A5", "K  (ug/mL VLP at half-maximum)")
put(ws, "B5", "='6 K scan'!B6", f_bold, "0.00", fill_key, border=True)
put(ws, "A6", "W  (window, mP)")
put(ws, "B6", "='6 K scan'!B7", f_bold, "0.0", fill_key, border=True)
put(ws, "A7", "95 % range for K")
put(ws, "B7", "='6 K scan'!B11", f_norm, "0.00", border=True)
put(ws, "C7", "='6 K scan'!B12", f_norm, "0.00", border=True)
put(ws, "A9", "Try your own values (type in the yellow cells; the dashed curve and the SSE below follow)", f_bold)
put(ws, "A10", "Trial K")
put(ws, "B10", 6, f_in, "0.00", fill_in, border=True)
put(ws, "A11", "Trial W")
put(ws, "B11", 200, f_in, "0.0", fill_in, border=True)

header(ws, 15, ["VLP (ug/mL)", "Measured shift (mean)", "SD of its wells", "Curve (best fit)", "Residual",
                "Residual squared", "(Measured - average)^2", "Curve (trial)", "Trial residual squared"], height=72)
F0 = 16
for i in range(12):
    rr = F0 + i
    br = BY_FIRST + i
    put(ws, f"A{rr}", f"='4 By VLP'!A{br}", f_norm, "0.0", border=True)
    put(ws, f"B{rr}", f"='4 By VLP'!P{br}", f_norm, "0.0", border=True)
    put(ws, f"C{rr}", f"='4 By VLP'!N{br}", f_norm, "0.0", border=True)
    put(ws, f"D{rr}", f"=$B$6*A{rr}/($B$5+A{rr})", f_norm, "0.0", border=True)
    put(ws, f"E{rr}", f"=B{rr}-D{rr}", f_norm, "0.0", border=True)
    put(ws, f"F{rr}", f"=E{rr}^2", f_norm, "0.0", border=True)
    put(ws, f"G{rr}", f"=(B{rr}-AVERAGE($B${F0}:$B${F0 + 11}))^2", f_norm, "0.0", border=True)
    put(ws, f"H{rr}", f"=$B$11*A{rr}/($B$10+A{rr})", f_norm, "0.0", border=True)
    put(ws, f"I{rr}", f"=(B{rr}-H{rr})^2", f_norm, "0.0", border=True)
FL = F0 + 11
put(ws, f"A{FL + 1}", "Sum", f_bold, border=True)
for col in "FGI":
    put(ws, f"{col}{FL + 1}", f"=SUM({col}{F0}:{col}{FL})", f_bold, "#,##0.0", fill_key, border=True)
put(ws, f"A{FL + 3}", "How good is the curve?", f_bold)
st = [("n  (points fitted)", f"=COUNT(B{F0}:B{FL})", "0"),
      ("Parameters fitted (K and W)", 2, "0"),
      ("Degrees of freedom  (n - 2)", f"=B{FL + 4}-B{FL + 5}", "0"),
      ("SSE  = sum of squared residuals", f"=F{FL + 1}", "#,##0.0"),
      ("SST  = total sum of squares", f"=DEVSQ(B{F0}:B{FL})", "#,##0.0"),
      ("R squared  = 1 - SSE / SST", f"=1-B{FL + 7}/B{FL + 8}", "0.000"),
      ("Typical miss, in mP  = sqrt(SSE / df)", f"=SQRT(B{FL + 7}/B{FL + 6})", "0.0"),
      ("Trial SSE  (yours)", f"=I{FL + 1}", "#,##0.0"),
      ("Trial R squared", f"=1-B{FL + 11}/B{FL + 8}", "0.000")]
for i, (lab, fm, nf) in enumerate(st):
    put(ws, f"A{FL + 4 + i}", lab)
    put(ws, f"B{FL + 4 + i}", fm, f_in if isinstance(fm, int) else f_bold, nf, fill_key if lab.startswith(("R sq", "SSE")) else None, border=True)
# stats block cell addresses for the glossary / start sheet
R2_CELL = f"'5 Fit'!B{FL + 9}"
SSE_CELL = f"'5 Fit'!B{FL + 7}"
RSE_CELL = f"'5 Fit'!B{FL + 10}"

# dense curves for the chart (log-spaced)
put(ws, "K14", "Curve for the chart", f_bold)
header(ws, 15, ["VLP", "Best fit", "Trial"], col0=11, height=20)
NP = 60
lo, hi = 0.1, 100
import math
for i in range(NP):
    rr = 16 + i
    put(ws, f"K{rr}", f"=10^(LOG10({lo})+{i}*(LOG10({hi})-LOG10({lo}))/{NP - 1})", f_norm, "0.000")
    put(ws, f"L{rr}", f"=$B$6*K{rr}/($B$5+K{rr})", f_norm, "0.0")
    put(ws, f"M{rr}", f"=$B$11*K{rr}/($B$10+K{rr})", f_norm, "0.0")

ch = ScatterChart()
ch.style = 2
ch.roundedCorners = False
ch.title = "Binding curve: shift above free aptamer"
ch.x_axis.title = "VLP (ug/mL, log scale)"
ch.y_axis.title = "Shift (mP)"
ch.x_axis.scaling.logBase = 10
ch.x_axis.scaling.min = 0.1
ch.x_axis.scaling.max = 100
ch.y_axis.scaling.min = -50
ch.y_axis.scaling.max = 250
ch.y_axis.majorUnit = 50
ch.x_axis.crosses = 'min'
ch.y_axis.crosses = 'min'
ch.x_axis.tickLblPos = 'low'
ch.x_axis.delete = False
ch.y_axis.delete = False
ch.x_axis.number_format = "General"
ch.legend.position = "b"
ch.legend.overlay = False
ch.title.overlay = False
ch.x_axis.title.overlay = False
ch.y_axis.title.overlay = False
ch.height, ch.width = 10.5, 19

xs = Reference(ws, min_col=1, min_row=F0, max_row=FL)
ys = Reference(ws, min_col=2, min_row=F0, max_row=FL)
s_pts = Series(ys, xs, title="Measured (mean +/- SD)")
s_pts.marker.symbol = "circle"
s_pts.marker.size = 8
s_pts.marker.graphicalProperties = GraphicalProperties(solidFill="257DE0")
s_pts.marker.graphicalProperties.line.solidFill = "257DE0"
s_pts.graphicalProperties = GraphicalProperties()
s_pts.graphicalProperties.line.noFill = True
sd_ref = f"'5 Fit'!$C${F0}:$C${FL}"
s_pts.errBars = ErrorBars(errDir="y", errBarType="both", errValType="cust", noEndCap=False,
                          plus=NumDataSource(numRef=NumRef(f=sd_ref)), minus=NumDataSource(numRef=NumRef(f=sd_ref)))
s_pts.errBars.spPr = GraphicalProperties(ln=LineProperties(solidFill="257DE0", w=12700))
s_fit = Series(Reference(ws, min_col=12, min_row=16, max_row=15 + NP), Reference(ws, min_col=11, min_row=16, max_row=15 + NP),
               title="Best fit")
s_fit.marker.symbol = "none"
s_fit.smooth = True
s_fit.graphicalProperties = GraphicalProperties()
s_fit.graphicalProperties.line.solidFill = "14181E"
s_fit.graphicalProperties.line.width = 25400
s_try = Series(Reference(ws, min_col=13, min_row=16, max_row=15 + NP), Reference(ws, min_col=11, min_row=16, max_row=15 + NP),
               title="Your trial values")
s_try.marker.symbol = "none"
s_try.smooth = True
s_try.graphicalProperties = GraphicalProperties()
s_try.graphicalProperties.line.solidFill = "B5540E"
s_try.graphicalProperties.line.dashStyle = "dash"
s_try.graphicalProperties.line.width = 19050
ch.series.extend([s_pts, s_fit, s_try])
ws.add_chart(ch, f"D{FL + 3}")
ws.column_dimensions["A"].width = 38
for col in "BCDEFGHI": ws.column_dimensions[col].width = 15
for col in "KLM": ws.column_dimensions[col].width = 10

# ================================================================= 6 K scan
ws = S6
put(ws, "A1", "Step 6 - Let Excel find the best K without Solver", f_title)
put(ws, "A2", "For any trial K the best W has a closed form (least squares), so the SSE depends on K alone. Try 401 values of K and keep the one with the smallest SSE.", f_sub)
put(ws, "A3", "This gives the same answer as Data > Solver (minimise SSE by changing K and W), but you can see every step.", f_sub)
put(ws, "A5", "Result", f_bold)
X = f"'5 Fit'!$A${F0}:$A${FL}"
Y = f"'5 Fit'!$B${F0}:$B${FL}"
T0, TN = 17, 17 + 400
res = [("Smallest SSE", f"=MIN(F{T0}:F{TN})", "#,##0.00"),
       ("Best K (ug/mL)", f"=INDEX(B{T0}:B{TN},MATCH(B5+0*0,F{T0}:F{TN},0))", "0.00"),
       ("W at that K (mP)", f"=INDEX(E{T0}:E{TN},MATCH(B5,F{T0}:F{TN},0))", "0.0"),
       ("Degrees of freedom", f"='5 Fit'!B{FL + 6}", "0"),
       ("F critical (95 %, 1, df)", "=FINV(0.05,1,B8)", "0.00"),
       ("SSE limit for the 95 % range", "=B5*(1+B9/B8)", "#,##0.00"),
       ("K, low end of 95 % range", f"=MIN(G{T0}:G{TN})", "0.00"),
       ("K, high end of 95 % range", f"=MAX(G{T0}:G{TN})", "0.00")]
for i, (lab, fm, nf) in enumerate(res):
    r = 5 + i
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", fm.replace("B5+0*0", "B5"), f_bold, nf, fill_key if i in (1, 2) else None, border=True)
put(ws, "A13", "K values whose SSE stays under the limit are 'not significantly worse' than the best one: that is the 95 % range. Grid step is 2 % in K.", f_note)
header(ws, 16, ["log10 K", "K (ug/mL)", "Sum of y x f", "Sum of f x f", "Best W for this K", "SSE for this K", "K if inside 95 % range"], height=44)
for i in range(401):
    rr = T0 + i
    put(ws, f"A{rr}", round(-1 + 0.01 * i, 2), f_in, "0.00")
    put(ws, f"B{rr}", f"=10^A{rr}", f_norm, "0.000")
    put(ws, f"C{rr}", f"=SUMPRODUCT({Y},{X}/(B{rr}+{X}))", f_norm, "#,##0.0")
    put(ws, f"D{rr}", f"=SUMPRODUCT(({X}/(B{rr}+{X}))^2)", f_norm, "0.000")
    put(ws, f"E{rr}", f"=C{rr}/D{rr}", f_norm, "0.0")
    put(ws, f"F{rr}", f"=SUMSQ({Y})-C{rr}^2/D{rr}", f_norm, "#,##0.0")
    put(ws, f"G{rr}", f'=IF(F{rr}<=$B$5*(1+$B$9/$B$8),B{rr},"")', f_norm, "0.000")
put(ws, "I16", "f = VLP / (K + VLP) at each of the 12 VLP amounts.", f_note)
put(ws, "I17", "Best W for this K = (sum of y x f) / (sum of f x f).", f_note)
put(ws, "I18", "SSE = (sum of y squared) - (sum of y x f) squared / (sum of f x f).", f_note)
ws.column_dimensions["A"].width = 30
for col in "BCDEFG": ws.column_dimensions[col].width = 15
ws.freeze_panes = "A17"

# ================================================================= Start here
ws = S0
put(ws, "A1", "Buf-2 binding plate: step-by-step workbook", f_title)
put(ws, "A2", f"Plate read {date}, Tecan Spark 20M. Every calculated cell is a live formula: click it to see how it is made, then rebuild it in your own sheet.", f_sub)
put(ws, "A4", "The steps", f_bold)
steps = [("1 Raw data", "Copy the two raw channels and set G. Nothing is calculated."),
         ("2 Blank", "Work out the background and check it does not depend on VLP."),
         ("3 Wells", "Per well: subtract the blank, calculate mP and intensity, flag any bad well."),
         ("4 By VLP", "Average the wells of each VLP amount; SD, SEM and the shift above free aptamer."),
         ("5 Fit", "Fit the one-site curve; residuals, SSE, SST, R squared; the chart."),
         ("6 K scan", "How the best K is found, with its 95 % range.")]
for i, (a, b) in enumerate(steps):
    put(ws, f"A{5 + i}", a, f_bold)
    put(ws, f"B{5 + i}", b)
put(ws, "A12", "Colours", f_bold)
put(ws, "A13", "Blue", f_in); put(ws, "B13", "number copied from the Tecan or typed by you")
put(ws, "A14", "Black", f_norm); put(ws, "B14", "formula")
put(ws, "A15", "Yellow fill", f_norm, fill=fill_in); put(ws, "B15", "a value you may change")
put(ws, "A16", "Green fill", f_norm, fill=fill_key); put(ws, "B16", "a result you will quote")

put(ws, "A18", "Results at a glance", f_bold)
res = [("Pooled blank, parallel / perpendicular", "='2 Blank'!B6", "#,##0", "='2 Blank'!C6", "#,##0"),
       ("Free aptamer mP  (wells used)", "='4 By VLP'!M6", "0.0", "='4 By VLP'!B6", '0" wells"'),
       ("Shift at 28 ug/mL VLP, mP", "='4 By VLP'!P18", "0.0", "='4 By VLP'!N18", '"SD "0.0'),
       ("K, ug/mL  (95 % range)", "='5 Fit'!B5", "0.00", "='5 Fit'!B7", '"from "0.00'),
       ("W, window in mP", "='5 Fit'!B6", "0.0", None, None),
       ("R squared", f"={R2_CELL}", "0.000", None, None),
       ("Typical miss of the curve, mP", f"={RSE_CELL}", "0.0", None, None),
       ("Wells left out", f"=COUNTIF('3 Wells'!M{W0}:M{WN},0)", "0", None, None),
       ("Largest gap to the Tecan's own mP", "='3 Wells'!Q2", "0.00", None, None)]
for i, (lab, f1, n1, f2, n2) in enumerate(res):
    r = 19 + i
    put(ws, f"A{r}", lab)
    put(ws, f"B{r}", f1, f_bold, n1, fill_key, align=Alignment(horizontal='left'), border=True)
    if f2: put(ws, f"C{r}", f2, f_norm, n2, align=Alignment(horizontal='left'), border=True)
put(ws, "D22", "='5 Fit'!C7", f_norm, '"to "0.00', align=Alignment(horizontal='left'), border=True)

put(ws, "A29", "The words you need", f_bold)
header(ws, 30, ["Term", "In plain words", "Excel", "Used on"], height=22)
gl = [("Mean", "Add the wells, divide by how many there are.", "AVERAGE(range)", "4"),
      ("Median", "The middle value. One odd well cannot move it, so it is used for the blank and to spot bad wells.", "MEDIAN(range)", "2, 3"),
      ("Blank", "Signal that is there without binding (buffer, plate, VLP scatter). Subtracted from each channel before mP.", "raw - blank", "2, 3"),
      ("G factor", "Instrument correction that makes the parallel and perpendicular channels equally sensitive.", "typed once, named Gfactor", "1"),
      ("mP", "Polarization x 1000. Free aptamer tumbles fast (low mP); bound to a VLP it tumbles slowly (high mP).", "1000*(G*par-perp)/(G*par+perp)", "3"),
      ("Total intensity", "How much light the well gives in all. A fall on binding can mean the dye is partly quenched.", "G*par + 2*perp", "3, 4"),
      ("Shift", "mP of aptamer + VLP minus mP of free aptamer. The binding signal.", "mean mP - free mP", "4"),
      ("Standard deviation (SD)", "How far one well typically sits from its group average. Small = the wells agree. Used as the error bar.", "STDEV(range)", "4"),
      ("SEM", "How well the average itself is known: SD divided by the square root of the number of wells.", "SD/SQRT(n)", "4"),
      ("K", "VLP amount that gives half the maximum shift. Smaller = tighter binding (here an apparent value).", "found on sheet 6", "5, 6"),
      ("W (window)", "The largest shift possible, when every aptamer is bound.", "found on sheet 6", "5, 6"),
      ("Residual", "Measured shift minus the curve at one VLP amount. How far the curve misses that point.", "measured - curve", "5"),
      ("SSE", "Sum of squared residuals. Squaring stops misses above and below cancelling. The best curve has the smallest SSE.", "SUM(residual^2)", "5"),
      ("SST", "Total sum of squares: how much the measured shifts vary around their own average. The yardstick for SSE.", "DEVSQ(range)", "5"),
      ("R squared", "1 - SSE/SST. The share of the variation in the data that the curve explains. 1 = perfect; 0 = no better than a flat line.", "1-SSE/SST", "5"),
      ("Degrees of freedom", "Points minus fitted parameters (12 - 2). Fewer free points means a less certain fit.", "n - 2", "5, 6"),
      ("Typical miss", "A point sits about this many mP from the curve: sqrt(SSE/df).", "SQRT(SSE/df)", "5"),
      ("95 % range for K", "The K values whose SSE is not significantly worse than the best. Wide range = K is poorly pinned down.", "F test on SSE", "6")]
for i, (a, b, c, d) in enumerate(gl):
    r = 31 + i
    put(ws, f"A{r}", a, f_bold, align=wrap, border=True)
    put(ws, f"B{r}", b, f_norm, align=wrap, border=True)
    put(ws, f"C{r}", c, f_norm, align=wrap, border=True)
    put(ws, f"D{r}", d, f_norm, align=Alignment(horizontal="center", vertical="top"), border=True)
    ws.row_dimensions[r].height = 30 if len(b) > 70 else 18
ws.column_dimensions["A"].width = 38
ws.column_dimensions["B"].width = 66
ws.column_dimensions["C"].width = 30
ws.column_dimensions["D"].width = 10

wb.active = 0
wb.save(OUT)
print("saved", OUT, "| G =", G)
