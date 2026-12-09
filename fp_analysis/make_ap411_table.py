"""AP4-11 binding table (all runs) as Excel. usage: python3 make_ap411_table.py OUT.xlsx
Shifts are computed from the raw Tecan files (common G 1.062, VLP-only blank, free aptamer of the same plate/buffer); % bound = shift / window x 100 (live formula)."""
import sys, numpy as np, xlsxwriter
from compare_runs_core import *
G = 1.062; WIN = 223.1
def mp(p, q, cells, bp, bq): return np.array([1000 * (G * (p[x] - bp) - (q[x] - bq)) / (G * (p[x] - bp) + (q[x] - bq)) for x in cells])
def shift(s, f): return s.mean() - f.mean(), np.sqrt(s.var(ddof=1) / len(s) + f.var(ddof=1) / len(f))
rows = []; free_groups = []
P = [x for x in PLATES if x['id'] == 'AP4-11 19 Nov'][0]; wl = load(P); process(wl, G)
fr = np.array([w['mP'] for w in wl if w['role'] == 'A' and w['use']]); free_groups.append(fr)
for c in sorted({w['conc'] for w in wl if w['role'] == 'S'}):
    s = np.array([w['mP'] for w in wl if w['role'] == 'S' and w['conc'] == c and w['use']]); sh, se = shift(s, fr)
    rows.append((c, '19 Nov full titration', '5 nM aptamer', len(s), sh, se))
def plate(f): return read_raw(UP + f)
def grp(vlp, exp, cond, p, q, sw, fw, bl):
    bp = np.mean([p[x] for x in bl]); bq = np.mean([q[x] for x in bl]); s = mp(p, q, sw, bp, bq); f = mp(p, q, fw, bp, bq)
    free_groups.append(f); sh, se = shift(s, f); rows.append((vlp, exp, cond, len(s), sh, se))
p, q = plate('bb5ebb33-Method_set_up_AP4-11_20261123_135822.xlsx')
for apt, c0 in ((5, 0), (10, 3), (20, 6)): grp(4, '23 Nov set-up test', f'{apt} nM aptamer', p, q, [(4, c) for c in range(c0, c0 + 3)], [(5, c) for c in range(c0, c0 + 3)], [(4, 9), (4, 10)])
p, q = plate('04cbdb58-Method_set_up_AP_and_SMV_20261123_201242.xlsx')
for b, c0 in ((1, 0), (2, 3), (3, 6)): grp(2, '23 Nov (evening) set-up test', f'buffer {b}, 5 nM', p, q, [(4, c) for c in range(c0, c0 + 3)], [(5, c) for c in range(c0, c0 + 3)], [(6, c) for c in (6, 7, 8)])
p, q = plate('256c8490-Method_set_up_AP4-11_and_SMV_second_time_20261124_172709.xlsx')
for b, c0 in ((1, 0), (2, 3), (3, 6)): grp(28, '24 Nov set-up test', f'buffer {b}, 5 nM', p, q, [(0, c) for c in range(c0, c0 + 3)], [(1, c) for c in range(c0, c0 + 3)], [(3, c) for c in (6, 7, 8)])
p, q = plate('61e21a59-Method_set_up_beier_and_ap4-11_20261126_170604.xlsx')
bp = np.median([p[(4, c)] for c in range(5)]); bq = np.median([q[(4, c)] for c in range(5)])
f_cells = [(5, 3), (5, 4), (5, 5)]; s_cells = [(6, 2), (6, 3)]
s70 = mp(p, q, s_cells, bp, bq); f70 = mp(p, q, f_cells, bp, bq); free_groups.append(f70); sh70, se70 = shift(s70, f70)
rows.append((70, '26 Nov pre-test (separate experiment)', '5 nM aptamer; method set to GRE96ft, no lid', 2, sh70, se70))
df = sum(len(g) - 1 for g in free_groups); sd_pool = np.sqrt(sum(g.var(ddof=1) * (len(g) - 1) for g in free_groups) / df); NOISE = 2 * sd_pool
rows.sort(key=lambda r: (r[0], r[1]))
def assess(r):
    v, sh, se = r[0], r[4], r[5]; z = sh / se
    if v == 70: return 'Weak binding (clear)'
    if sh > NOISE: return 'Borderline (not reproduced in other buffers)'
    if z >= 2.5 and sh >= 10: return 'Suggestive, inside noise'
    return 'No binding detected'
wb = xlsxwriter.workbook.Workbook(sys.argv[1])
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **k})
h = F(bold=True, bg_color='1F4E79', font_color='FFFFFF', border=1, text_wrap=True, align='center'); t = F(bold=True, font_size=14, font_color='1F4E79')
c0f = F(border=1); c1 = F(border=1, num_format='0.0'); c2 = F(border=1, num_format='0.0'); cp = F(border=1, num_format='0.0'); inp = F(border=1, font_color='0000FF', bg_color='FFF2CC', num_format='0.0')
hi = F(border=1, bold=True, bg_color='FBE5D6'); hn = F(border=1, bold=True, bg_color='FBE5D6', num_format='0.0'); hp = F(border=1, bold=True, bg_color='FBE5D6', num_format='0.0'); note = F(italic=True, font_size=9, font_color='404040', text_wrap=True, valign='top'); bl = F(border=1, font_color='0000FF', num_format='0.0')
ws = wb.add_worksheet('AP4-11 binding'); ws.hide_gridlines(2)
ws.write('A1', 'AP4-11 binding to GII.4 VLPs: every measurement, shift and % bound', t)
ws.write('A3', 'Window (mP) used for % bound', F(bold=True)); ws.write('D3', WIN, inp); ws.merge_range('E3:L3', 'Full rise from free to fully bound aptamer. Assumed = Buf-2 (16 Nov). Change it and every % bound updates.', note)
ws.write('A4', 'Noise zone (mP) = 2 SD of free aptamer', F(bold=True)); ws.write('D4', round(NOISE, 1), inp); ws.merge_range('E4:L4', 'Pooled SD of free AP4-11 wells (single wells) x 2. A shift inside this zone cannot be told from scatter.', note)
hd = ['VLP (µg/mL)', 'VLP (nM VP1)', 'Experiment', 'Condition', 'Wells with VLP', 'Shift above free aptamer (mP)', 'SE of shift (mP)', 'Shift ÷ SE', '% bound (estimate)', '± SE (% bound)', 'Beyond noise zone?', 'Assessment']
ws.set_row(5, 44)
for j, x in enumerate(hd): ws.write(5, j, x, h)
ws.set_column('A:B', 11); ws.set_column('C:C', 36); ws.set_column('D:D', 30); ws.set_column('E:K', 13); ws.set_column('L:L', 40)
for i, r in enumerate(rows):
    R = 7 + i; x = 6 + i; key = r[0] == 70
    ws.write(x, 0, r[0], hn if key else bl); ws.write_formula(x, 1, f'=A{R}*17.14', hn if key else c1); ws.write(x, 2, r[1], hi if key else c0f); ws.write(x, 3, r[2], hi if key else c0f)
    ws.write(x, 4, r[3], hi if key else c0f); ws.write(x, 5, round(r[4], 2), hn if key else bl); ws.write(x, 6, round(r[5], 2), hn if key else bl)
    ws.write_formula(x, 7, f'=F{R}/G{R}', hn if key else c1); ws.write_formula(x, 8, f'=F{R}/$D$3*100', hp if key else cp); ws.write_formula(x, 9, f'=G{R}/$D$3*100', hp if key else cp)
    ws.write_formula(x, 10, f'=IF(F{R}>$D$4,"yes","no")', hi if key else c0f); ws.write(x, 11, assess(r), hi if key else c0f)
L = 7 + len(rows)
ws.merge_range(L + 1, 0, L + 1, 11, 'Notes: shift = mean polarization of the wells with VLP minus the free aptamer on the same plate (same buffer), at one common G (1.062) with raw intensities blank-subtracted. '
               '% bound = shift ÷ window × 100 is an ESTIMATE: it assumes AP4-11 bound to a VLP polarizes like Buf-2 bound. Negative values are scatter around zero. Blue = values from the Tecan files; black = formulas. '
               'The 70 µg/mL point is one pre-test (2 VLP wells; the method file lists plate GRE96ft and no lid, unlike all other runs) and needs repeating.', note); ws.set_row(L + 1, 52)
w2 = wb.add_worksheet('Wells at 70 ug per mL'); w2.set_column('A:A', 30); w2.set_column('B:F', 14)
w2.write('A1', 'AP4-11 at 70 µg/mL VLP, 26 Nov: individual wells', t)
for j, x in enumerate(['Sample', 'Well', 'Polarization (mP)']): w2.write(2, j, x, h)
r = 3
for lab, cells, vals in (('AP4-11 alone, 5 nM', f_cells, f70), ('AP4-11 + 70 µg/mL VLP, 5 nM', s_cells, s70)):
    for (rr, cc), v in zip(cells, vals): w2.write(r, 0, lab, c0f); w2.write(r, 1, f'{LET[rr]}{cc + 1}', c0f); w2.write(r, 2, round(float(v), 1), bl); r += 1
w2.write(r + 1, 0, 'Mean free aptamer (mP)', F(bold=True)); w2.write_formula(r + 1, 2, '=AVERAGE(C4:C6)', c1)
w2.write(r + 2, 0, 'Mean with VLP (mP)', F(bold=True)); w2.write_formula(r + 2, 2, '=AVERAGE(C7:C8)', c1)
w2.write(r + 3, 0, 'Shift (mP)', F(bold=True)); w2.write_formula(r + 3, 2, f'=C{r + 3}-C{r + 2}', c1)
w2.write(r + 4, 0, '% bound (window from sheet 1)', F(bold=True)); w2.write_formula(r + 4, 2, f"=C{r + 4}/'AP4-11 binding'!D3*100", c1)
wb.close()
for x in rows: print(x[0], x[1][:14], x[2][:16], round(x[4], 1), round(x[5], 1), assess(x))
