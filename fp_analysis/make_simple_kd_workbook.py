"""Very simple one-sheet workbook: type mP vs VLP, run Solver, read Kd, see the curve.
Example data: Buf-2 19 Nov plate (39 wells). usage: python3 make_simple_kd_workbook.py out.xlsx"""
from chart_helpers import add_conc_labels
import sys, openpyxl, numpy as np, xlsxwriter
from scipy.optimize import least_squares
from make_plate_template import strip_cached_values

ws0 = openpyxl.load_workbook('templates/FP_plate_template_example_Buf-2_19Nov.xlsx', data_only=True)['Calc']
data = [(float(ws0.cell(r, 5).value), float(ws0.cell(r, 13).value)) for r in range(5, 101) if ws0.cell(r, 4).value in ('S', 'A')]
assert len(data) == 39
APT, CONV = 5.0, 17.14
x = np.array([d[0] for d in data]) * CONV; y = np.array([d[1] for d in data])
def fb(K, S):
    a = APT + S + K; return 2 * S / (a + np.sqrt(a * a - 4 * APT * S))
base, rise, K = least_squares(lambda p: p[0] + p[1] * fb(p[2], x) - y, [52, 210, 30], bounds=([-np.inf, -np.inf, 1e-6], np.inf)).x

NROW = 60; R0 = 5; R1 = R0 + NROW - 1          # data rows 5..64
out = sys.argv[1]
wb = xlsxwriter.Workbook(out)
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **k})
title = F(bold=True, font_size=15, font_color='1F4E79'); sub = F(font_color='5A6B73', text_wrap=True, valign='top')
hd = lambda c: F(bold=True, bg_color=c, border=1, text_wrap=True, align='center')
ex = F(italic=True, font_size=9, text_wrap=True, valign='top', font_color='404040', border=1)
inp = F(font_color='0000FF', num_format='0.00', border=1); inp_t = F(font_color='0000FF', border=1)
calc = F(num_format='0.0', border=1, font_color='000000'); calc3 = F(num_format='0.000', border=1)
box_h = lambda c: F(bold=True, font_size=11, bg_color=c, font_color='FFFFFF' if c in ('1F4E79', 'C00000') else '000000')
txt = F(text_wrap=True, valign='top'); lab = F(text_wrap=True, border=1)
solv = F(bold=True, font_color='0000FF', bg_color='FFF2CC', border=1, num_format='0.00')
res = F(bold=True, font_size=12, bg_color='E2EFDA', border=1, num_format='0.00')

ws = wb.add_worksheet('Kd_curve'); ws.hide_gridlines(2)
ws.set_column('A:B', 13); ws.set_column('C:F', 15); ws.set_column('G:G', 3); ws.set_column('H:H', 58); ws.set_column('I:I', 13); ws.set_column('J:J', 3); ws.set_column('K:M', 14)
ws.write('A1', 'Find the Kd of an aptamer and draw the binding curve (one sheet)', title)
ws.merge_range('A2:M2', 'Blue numbers are typed by you. Black numbers are calculated by Excel. The example is the Buf-2 plate of 19 Nov: replace the blue numbers with your own. Work from left to right: STEP 1 (data), STEP 2 (start numbers), STEP 3 (formulas, already in the sheet), STEP 4 (Solver), STEP 5 (chart).', sub)
ws.set_row(1, 30)

# ---- STEP 1 + 3: data and formulas
ws.merge_range('A3:F3', 'STEP 1: type data in blue A and B.  STEP 3: C to F are formulas', box_h('1F4E79'))
ws.write_row('A4', ['A: VLP in the well (µg/mL)\n[type]', 'B: measured mP\n[type]', 'C: VLP in nM VP1\n[formula]', 'D: share of aptamer stuck to VLP\n[formula]', 'E: mP the curve predicts\n[formula]', 'F: mistake of the curve\n[formula]'], hd('DDEBF7'))
ws.set_row(3, 54)
for i, (a, b) in enumerate(data):
    r = R0 - 1 + i; ws.write(r, 0, a, inp); ws.write(r, 1, b, inp)
for r in range(R0, R1 + 1):
    ws.write_formula(f'C{r}', f'=IF(A{r}="","",A{r}*$I$6)', calc)
    ws.write_formula(f'D{r}', f'=IF(A{r}="","",2*C{r}/($I$5+C{r}+$I$9+SQRT(($I$5+C{r}+$I$9)^2-4*$I$5*C{r})))', calc3)
    ws.write_formula(f'E{r}', f'=IF(A{r}="","",$I$7+$I$8*D{r})', calc)
    ws.write_formula(f'F{r}', f'=IF(A{r}="","",(B{r}-E{r})^2)', calc)
# explanation under the headers? put them to the right panel instead (row notes)
ws.write('A66', 'What the formula columns mean:', F(bold=True))
notes = ['C: converts µg/mL to nM VP1 (A × 17.14), because the binding equation needs nM.',
         'D: the binding equation. 0 means no aptamer is bound, 1 means all of it is bound. It depends on the aptamer amount (I5) and on Kd (I9).',
         'E: the mP the curve predicts for this well = lowest mP + rise × D.',
         'F: (measured mP − predicted mP)², the "mistake" of the curve for this well. Squared so that + and − mistakes do not cancel.']
for i, n in enumerate(notes): ws.merge_range(66 + i, 0, 66 + i, 5, n, txt); pass

# ---- STEP 2: start numbers
ws.merge_range('H3:I3', 'STEP 2: the numbers the curve needs', box_h('FFE699'))
rows = [('Aptamer amount in the well (nM). Type your own.', APT, inp),
        ('nM VP1 in 1 µg/mL VLP (fixed, do not change)', CONV, inp),
        ('Curve level with no VLP (mP). Start with 52', base, solv),
        ('How much the curve rises (mP). Start with 210', rise, solv),
        ('Kd in nM VP1. Start with 30', K, solv)]
for i, (t, v, f) in enumerate(rows): ws.write(4 + i, 7, t, lab); ws.write(4 + i, 8, v, f)
ws.write('H4', 'Yellow = changed by Solver (step 4). Now they hold the answer for the example.', F(italic=True, font_size=9, font_color='404040', valign='top'))
ws.write('H10', 'Blue = typed by you.', F(italic=True, font_size=9, font_color='404040'))

# ---- STEP 4: solver
ws.merge_range('H12:I12', 'STEP 4: let Excel find the best Kd (Solver)', box_h('C5E0B4'))
steps = ['Idea: Excel changes the 3 yellow cells until the total mistake is small.',
         '1. Data > Solver (missing? File > Options > Add-ins > Go > Solver).',
         '2. Set Objective: click cell I22.   To: Min.',
         '3. By Changing Variable Cells: type I7:I9.',
         '4. Add constraint:  I9 >= 0.000001  (Kd cannot be negative).',
         '5. Method: GRG Nonlinear. Click Solve, then Keep Solver Solution.',
         '6. Read your Kd in the green boxes below.']
for i, s in enumerate(steps): ws.merge_range(12 + i, 7, 12 + i, 8, s, txt); pass
# row 13..19 (0-based 12..18) -> excel rows 13..19. Result block follows at rows 20+
ws.merge_range('H21:I21', 'RESULT', box_h('C00000'))
ws.write('H22', 'Total mistake of the curve (Solver makes this small)', lab); ws.write_formula('I22', f'=SUM(F{R0}:F{R1})', F(bold=True, num_format='0.0', border=1))
ws.write('H23', 'Kd in nM VP1', F(bold=True, border=1)); ws.write_formula('I23', '=I9', res)
ws.write('H24', 'Kd in µg/mL VLP  (= Kd in nM ÷ 17.14)', F(bold=True, border=1)); ws.write_formula('I24', '=I9/I6', res)
ws.write('H25', 'Number of wells used', lab); ws.write_formula('I25', f'=COUNT(A{R0}:A{R1})', F(border=1))
ws.write('H26', 'Kd = the VLP amount at which half of the aptamer is bound.', F(italic=True, font_size=9, text_wrap=True, valign='top', font_color='404040'))

# ---- STEP 5: chart table + chart
ws.merge_range('K3:M3', 'STEP 5: chart table', box_h('F8CBAD'))
ws.write_row('K4', ['K: each VLP amount once (µg/mL)\n[type, skip 0]', 'L: average measured mP\n[formula]', 'M: average predicted mP\n[formula]'], hd('FCE4D6'))
pos = sorted({a for a, _ in data if a > 0}); NC = 12; assert len(pos) == NC
for i in range(NC):
    r = 5 + i
    ws.write(r - 1, 10, pos[i], inp)
    ws.write_formula(f'L{r}', f'=IF(K{r}="","",AVERAGEIF($A${R0}:$A${R1},K{r},$B${R0}:$B${R1}))', calc)
    ws.write_formula(f'M{r}', f'=IF(K{r}="","",AVERAGEIF($A${R0}:$A${R1},K{r},$E${R0}:$E${R1}))', calc)
ws.merge_range('K17:M20', 'Write each different VLP amount once in column K (smallest first, not 0: a log axis cannot show 0). Columns L and M then give the dots (measured) and the line (curve).', F(italic=True, font_size=9, text_wrap=True, valign='top', font_color='404040'))
ws.write('N4', 'helper:\nlabel text\n(leave)', hd('EDEDED')); ws.write('O4', 'helper:\nx-axis line\n(leave)', hd('EDEDED'))
for i in range(NC):
    ws.write_formula(4 + i, 13, f'=IF(K{5 + i}="","",TEXT(K{5 + i},"General"))', F(font_color='808080', align='right')); ws.write(4 + i, 14, 0, F(font_color='808080', num_format='0'))
ws.set_column('N:O', 11)
ch = wb.add_chart({'type': 'scatter'})
ch.add_series({'name': 'measured (average of wells)', 'categories': ['Kd_curve', 4, 10, 4 + NC - 1, 10], 'values': ['Kd_curve', 4, 11, 4 + NC - 1, 11],
               'marker': {'type': 'circle', 'size': 7, 'fill': {'color': '1F4E79'}, 'border': {'color': '1F4E79'}}, 'line': {'none': True}})
ch.add_series({'name': 'curve (binding equation)', 'categories': ['Kd_curve', 4, 10, 4 + NC - 1, 10], 'values': ['Kd_curve', 4, 12, 4 + NC - 1, 12],
               'marker': {'type': 'none'}, 'line': {'color': 'C00000', 'width': 2.25}, 'smooth': True})
_del = add_conc_labels(ch, 'Kd_curve', 4, NC, 10, 13, 14, 2)
ch.set_x_axis({'name': 'VLP concentration (µg/mL): every amount measured is printed under the axis', 'label_position': 'none', 'name_layout': {'x': 0.17, 'y': 0.82}, 'log_base': 10, 'min': 0.1, 'max': 100, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
ch.set_y_axis({'name': 'Fluorescence polarization (mP)', 'min': 0, 'max': 300, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
ch.set_plotarea({'layout': {'x': 0.12, 'y': 0.12, 'width': 0.84, 'height': 0.60}}); ch.set_title({'name': 'Binding curve', 'name_font': {'size': 12}}); ch.set_legend({'position': 'bottom', 'delete_series': _del}); ch.set_size({'width': 640, 'height': 400})
ws.insert_chart('H28', ch)
ws.write('H27', 'Dots = measured. Line = curve with the Kd from Solver.', F(italic=True, font_size=9, font_color='404040'))
ws.freeze_panes(4, 0); ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 0)
wb.close(); strip_cached_values(out)
