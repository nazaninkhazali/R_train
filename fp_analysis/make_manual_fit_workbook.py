"""Workbook that follows, cell by cell, the 'make the binding curve in Excel yourself' protocol.
Data: the 39 wells (36 titration + 3 aptamer-alone = 0 ug/mL) of the Buf-2 19 Nov example plate.
Solver cannot run here, so J2:J4 hold the least-squares solution computed with scipy (what Solver converges to).
usage: python3 make_manual_fit_workbook.py out.xlsx   (then strip cached values + recalc, see bottom)"""
from chart_helpers import add_conc_labels
import sys, openpyxl, numpy as np, xlsxwriter
from scipy.optimize import least_squares
sys.path.insert(0, '.')
from make_plate_template import strip_cached_values

SRC = 'templates/FP_plate_template_example_Buf-2_19Nov.xlsx'
ws0 = openpyxl.load_workbook(SRC, data_only=True)['Calc']
data = [(ws0.cell(r, 5).value, ws0.cell(r, 13).value) for r in range(5, 101) if ws0.cell(r, 4).value in ('S', 'A')]
data = [(float(a), float(b)) for a, b in data]
assert len(data) == 39
APT, CONV = 5.0, 17.14
x = np.array([d[0] for d in data]) * CONV; y = np.array([d[1] for d in data])
def f(K, S):
    a = APT + S + K; return 2 * S / (a + np.sqrt(a * a - 4 * APT * S))
res = least_squares(lambda p: p[0] + p[1] * f(p[2], x) - y, [52, 210, 30], bounds=([-np.inf, -np.inf, 1e-6], np.inf))
base, win, K = res.x; print('solver-equivalent solution', res.x, 'SSE', (res.fun ** 2).sum(), 'Kd ug/mL', K / CONV)

out = sys.argv[1]
wb = xlsxwriter.Workbook(out)
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, **k})
f_txt, f_b = F(), F(bold=True)
f_in = F(font_color='0000FF'); f_in2 = F(font_color='0000FF', num_format='0.00')
f_num = F(num_format='0.000'); f_num2 = F(num_format='0.00'); f_num1 = F(num_format='0.0')
f_wrap = F(text_wrap=True, valign='top')
HC = {1: '9DC3E6', 2: 'FFE699', 3: 'C5E0B4', 5: 'F8CBAD'}
fh = {k: F(bold=True, bg_color=v, border=1, text_wrap=True, valign='vcenter') for k, v in HC.items()}
f_solver = F(bold=True, font_color='0000FF', bg_color='FFF2CC', border=1, num_format='0.00')
f_fixed = F(font_color='0000FF', border=1, num_format='0.00')
f_title = F(bold=True, font_size=14, font_color='1F4E79')
f_sub = F(bold=True, font_size=11, font_color='1F4E79')

# ------------------------------------------------------------ Steps sheet
R45 = [i + 2 for i, d in enumerate(data) if d[0] == 4.5][0]; R0 = [i + 2 for i, d in enumerate(data) if d[0] == 0][0]
st = wb.add_worksheet('Steps'); st.hide_gridlines(2); st.set_column('A:A', 4); st.set_column('B:B', 34); st.set_column('C:C', 95)
st.write('A1', 'Binding curve in Excel, step by step (sheet Manual_fit)', f_title)
st.write('A2', 'Buf-2, 19 Nov example plate, 5 nM aptamer. Two separate jobs: Excel finds K_d (steps 1-4); the chart only shows the result (step 5).', f_txt)
rows = [
 ('1', 'Enter the measurements', 'Manual_fit A1:B40 (blue header). A = final VLP concentration (ug/mL), B = corrected mP, one row per well, 39 wells: 36 titration wells and the 3 aptamer-alone wells (VLP = 0). Blanks and fluorescein are NOT in the fit. Example rows from the instruction: 4.5 -> 223.49 and 221.47 (rows %d-%d), 0 -> 53.84 (row %d).' % (R45 + 1, R45 + 2, R0)),
 ('2', 'Give Excel three numbers to start with', 'Manual_fit I1:K6 (yellow = changed by Solver, white = fixed). Column K shows what you type before Solver (52, 210, 30, 5, 17.14). Column J shows the values after Solver (J2:J4 are the solution; I computed them with the same least-squares fit, because Solver cannot run in my environment).'),
 ('3', 'Paste the formulas', 'Manual_fit C2:F2, copied down to row 40 (green header). C = nM VP1; D = fraction of aptamer bound (depletion-aware equation); E = predicted mP; F = squared difference. J7 = SUM(F2:F40) is the total error. Quick check: on a 0 VLP row, D = 0 and E = J2 (rows 38-40).'),
 ('4', 'Run Solver and read K_d', 'In desktop Excel: Data > Solver. Set Objective $J$7, To Min, By Changing $J$2:$J$4, Constraint $J$4 >= 0.000001, Method GRG Nonlinear, Solve, Keep Solver Solution. To try it: type the start values from column K into J2:J4 (J7 becomes large), then run Solver and it returns to the values now in J2:J4. J4 = K_d in nM VP1; J8 = J4/J6 = K_d in ug/mL. K9:K10 compare the start and the solution.'),
 ('5', 'Draw the chart: dots first, then the line', 'Manual_fit L1:N13 (orange header) and the chart. L = each positive VLP concentration once (0 left out because a log axis cannot show 0), M = AVERAGEIF of measured mP, N = AVERAGEIF of predicted mP. Chart: scatter with markers only for L,M (dots); second series X = L, Y = N, line with no markers (fit). X axis logarithmic. Axis titles: VLP concentration (ug/mL) and Fluorescence polarization (mP).'),
 ('', 'Cross-check', 'The plate-analysis template reached the same K_d in a different way (it scans K and solves baseline and window in closed form, no Solver): 1.76 ug/mL = 30.2 nM VP1, baseline 41.6 mP, window 232.3 mP. Solver finds the exact minimum (30.5 nM VP1 = 1.78 ug/mL, the 251-step scan of the template has a resolution of about 5%), so the two agree within 1%; the 95% interval is 1.34 to 2.32 ug/mL. Cell J11 shows the difference.'),
]
st.write('B4', 'Step', f_sub); st.write('C4', 'What is in the workbook', f_sub)
for i, (n, a, b) in enumerate(rows):
    r = 4 + i
    st.write(r, 0, n, F(bold=True, valign='top')); st.write(r, 1, a, F(bold=True, text_wrap=True, valign='top')); st.write(r, 2, b, f_wrap); st.set_row(r, 62)
st.write('B12', 'Colours', f_sub)
st.write('B13', 'Blue text', f_in); st.write('C13', 'typed input (measurements, starting values)', f_txt)
st.write('B14', 'Black text', f_txt); st.write('C14', 'formula', f_txt)
st.write('B15', 'Yellow cell', F(bg_color='FFF2CC', bold=True, font_color='0000FF')); st.write('C15', 'cell that Solver changes (J2:J4)', f_txt)

# ------------------------------------------------------------ Manual_fit sheet
ws = wb.add_worksheet('Manual_fit'); ws.activate()
ws.set_column('A:B', 14); ws.set_column('C:F', 14); ws.set_column('G:H', 3); ws.set_column('I:I', 44); ws.set_column('J:K', 14); ws.set_column('L:N', 15)
ws.set_row(0, 42)
heads = {0: ('VLP (ug/mL)  [step 1]', 1), 1: ('Measured mP  [step 1]', 1), 2: ('Target in nM VP1  [step 3]', 3), 3: ('Fraction bound (model)  [step 3]', 3),
         4: ('Predicted mP  [step 3]', 3), 5: ('Squared difference  [step 3]', 3), 11: ('VLP (ug/mL)  [step 5]', 5), 12: ('Average measured mP  [step 5]', 5), 13: ('Average predicted mP  [step 5]', 5)}
for c, (t, k) in heads.items(): ws.write(0, c, t, fh[k])
ws.write(0, 8, 'Cell meaning  [step 2]', fh[2]); ws.write(0, 9, 'Value now (after Solver)', fh[2]); ws.write(0, 10, 'Typed before Solver', fh[2])
for i, (a, b) in enumerate(data):
    r = i + 1; R = r + 1
    ws.write(r, 0, a, f_in2); ws.write(r, 1, b, f_in2)
    ws.write_formula(r, 2, f'=A{R}*$J$6', f_num1)
    ws.write_formula(r, 3, f'=2*C{R}/($J$5+C{R}+$J$4+SQRT(($J$5+C{R}+$J$4)^2-4*$J$5*C{R}))', f_num)
    ws.write_formula(r, 4, f'=$J$2+$J$3*D{R}', f_num1)
    ws.write_formula(r, 5, f'=(B{R}-E{R})^2', f_num1)
lab = [('Starting level of the curve, in mP', base, 52, f_solver), ('How much the curve rises, in mP', win, 210, f_solver),
       ('First guess for K_d, in nM VP1 equivalents', K, 30, f_solver), ('Aptamer concentration, in nM', APT, 5, f_fixed), ('Conversion: nM VP1 per ug/mL VLP', CONV, 17.14, f_fixed)]
for i, (t, v, s, fm) in enumerate(lab):
    ws.write(1 + i, 8, t, f_txt); ws.write(1 + i, 9, v, fm); ws.write(1 + i, 10, s, f_in2)
ws.write(6, 8, 'Total squared error (Solver minimises this)', f_b); ws.write_formula(6, 9, '=SUM(F2:F40)', F(bold=True, num_format='0.0', border=1))
ws.write(7, 8, 'K_d in ug/mL VLP', f_b); ws.write_formula(7, 9, '=J4/J6', F(bold=True, num_format='0.00', border=1))
ws.write(8, 8, 'Total squared error at the starting guess (K2:K4)', f_txt)
ws.write_formula(8, 9, '=SUMPRODUCT((B2:B40-(K2+K3*(2*C2:C40/(K5+C2:C40+K4+SQRT((K5+C2:C40+K4)^2-4*K5*C2:C40)))))^2)', F(num_format='0.0'))
ws.write(9, 8, 'Quick check: fraction bound on a 0 VLP row (D40)', f_txt); ws.write_formula(9, 9, '=D40', f_num)
ws.write(10, 8, 'Template (scan, no Solver): K_d = 30.2 nM VP1; difference here', f_txt); ws.write_formula(10, 9, '=J4-30.2', f_num2)
ws.write(11, 8, 'Wells in the fit', f_txt); ws.write_formula(11, 9, '=COUNT(A2:A40)', f_txt)
pos = sorted({a for a, _ in data if a > 0})
for i, v in enumerate(pos):
    R = i + 2
    ws.write(i + 1, 11, v, f_in2)
    ws.write_formula(i + 1, 12, f'=AVERAGEIF($A$2:$A$40,L{R},$B$2:$B$40)', f_num1)
    ws.write_formula(i + 1, 13, f'=AVERAGEIF($A$2:$A$40,L{R},$E$2:$E$40)', f_num1)
n = len(pos); assert n == 12
ws.write(0, 14, 'x-axis label text (helper)', f_num1); ws.write(0, 15, 'x-axis line (helper)', f_num1)
for i in range(n):
    ws.write_formula(i + 1, 14, f'=TEXT(L{i + 2},"General")', f_num1); ws.write(i + 1, 15, 0, f_num1)
ch = wb.add_chart({'type': 'scatter'})
ch.add_series({'name': 'measured (mean of wells)', 'categories': ['Manual_fit', 1, 11, n, 11], 'values': ['Manual_fit', 1, 12, n, 12],
               'marker': {'type': 'circle', 'size': 7, 'fill': {'color': '1F4E79'}, 'border': {'color': '1F4E79'}}, 'line': {'none': True}})
ch.add_series({'name': 'fit (one-site, depletion-aware)', 'categories': ['Manual_fit', 1, 11, n, 11], 'values': ['Manual_fit', 1, 13, n, 13],
               'marker': {'type': 'none'}, 'line': {'color': 'C00000', 'width': 2.25}, 'smooth': True})
_del = add_conc_labels(ch, 'Manual_fit', 1, n, 11, 14, 15, 2)
ch.set_x_axis({'name': 'VLP concentration (ug/mL): every amount measured is printed under the axis', 'label_position': 'none', 'name_layout': {'x': 0.17, 'y': 0.82}, 'log_base': 10, 'min': 0.1, 'max': 100, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
ch.set_y_axis({'name': 'Fluorescence polarization (mP)', 'min': 0, 'max': 300, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
ch.set_title({'name': 'Buf-2 binding curve (manual fit)', 'name_font': {'size': 12}})
ch.set_legend({'position': 'bottom', 'delete_series': _del}); ch.set_size({'width': 640, 'height': 420})
ch.set_plotarea({'layout': {'x': 0.12, 'y': 0.12, 'width': 0.84, 'height': 0.60}})
ws.insert_chart('I15', ch)
ws.freeze_panes(1, 0)
wb.close()
strip_cached_values(out)
