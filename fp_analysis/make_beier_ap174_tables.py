"""Binding tables for Beier and AP17-4 (shift and % bound per VLP amount). usage: python3 make_beier_ap174_tables.py OUT.xlsx
Same pipeline as the AP4-11 table: common G 1.062, VLP-only blank, free aptamer of the same plate; % bound = shift / window x 100 (window assumed = Buf-2, 223.1 mP)."""
import sys, numpy as np, xlsxwriter
from compare_runs_core import *
G = 1.062; WIN = 223.1
def mp(p, q, cells, bp, bq): return np.array([1000 * (G * (p[x] - bp) - (q[x] - bq)) / (G * (p[x] - bp) + (q[x] - bq)) for x in cells])
def shift(s, f): return s.mean() - f.mean(), np.sqrt(s.var(ddof=1) / len(s) + f.var(ddof=1) / len(f))
def series(pid):
    P = [x for x in PLATES if x['id'] == pid][0]; wl = load(P); process(wl, G)
    fr = np.array([w['mP'] for w in wl if w['role'] == 'A' and w['use']]); rows = []
    for c in sorted({w['conc'] for w in wl if w['role'] == 'S'}):
        s = np.array([w['mP'] for w in wl if w['role'] == 'S' and w['conc'] == c and w['use']]); sh, se = shift(s, fr)
        rows.append([c, P['id'].split(' ', 1)[1] + ' full titration', f"{P['apt_nM']} nM aptamer", len(s), sh, se])
    return rows, [fr], fr.mean()
data = {}
# Beier: 1 Dec full series + 26 Nov pre-test (5.5 ug/mL, wells G1-G2; free F1-F3; VLP-only blank E1-E5)
rb, fg, fm = series('Beier 1 Dec'); rb = [[r[0], '1 Dec full titration', '10 nM aptamer'] + r[3:] for r in rb]
p, q = read_raw(UP + '61e21a59-Method_set_up_beier_and_ap4-11_20261126_170604.xlsx')
bp = np.median([p[(4, c)] for c in range(5)]); bq = np.median([q[(4, c)] for c in range(5)])
s = mp(p, q, [(6, 0), (6, 1)], bp, bq); f = mp(p, q, [(5, 0), (5, 1), (5, 2)], bp, bq); fg.append(f); sh, se = shift(s, f)
rb.append([5.5, '26 Nov pre-test (separate experiment)', '5 nM aptamer; method set to GRE96ft, no lid', 2, sh, se])
data['Beier'] = (rb, fg)
ra, fa, _ = series('AP17-4 19 Nov'); ra = [[r[0], '19 Nov full titration', '5 nM aptamer (assumed)'] + r[3:] for r in ra]
data['AP17-4'] = (ra, fa)
wb = xlsxwriter.workbook.Workbook(sys.argv[1])
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **k})
h = F(bold=True, bg_color='1F4E79', font_color='FFFFFF', border=1, text_wrap=True, align='center'); t = F(bold=True, font_size=14, font_color='1F4E79')
c0f = F(border=1); c1 = F(border=1, num_format='0.0'); inp = F(border=1, font_color='0000FF', bg_color='FFF2CC', num_format='0.0'); bl = F(border=1, font_color='0000FF', num_format='0.0')
note = F(italic=True, font_size=9, font_color='404040', text_wrap=True, valign='top')
out = {}
for name, (rows, fgs) in data.items():
    df = sum(len(g) - 1 for g in fgs); NOISE = 2 * np.sqrt(sum(g.var(ddof=1) * (len(g) - 1) for g in fgs) / df)
    rows.sort(key=lambda r: (r[0], r[1]))
    def assess(r):
        sh, se = r[4], r[5]; z = sh / se
        if sh > NOISE and z >= 3: return 'Binding (clear)'
        if z >= 2 and sh >= 10: return 'Suggestive, inside noise'
        return 'No binding detected'
    ws = wb.add_worksheet(name); ws.hide_gridlines(2)
    ws.write('A1', f'{name} binding to GII.4 VLPs: every measurement, shift and % bound', t)
    ws.write('A3', 'Window (mP) used for % bound', F(bold=True)); ws.write('D3', WIN, inp); ws.merge_range('E3:L3', 'Full rise from free to fully bound aptamer. Assumed = Buf-2 (16 Nov). Change it and every % bound updates.', note)
    ws.write('A4', 'Noise zone (mP) = 2 SD of free aptamer', F(bold=True)); ws.write('D4', round(NOISE, 1), inp); ws.merge_range('E4:L4', f'Pooled SD of free {name} wells (single wells) x 2. A shift inside this zone cannot be told from scatter.', note)
    hd = ['VLP (µg/mL)', 'VLP (nM VP1)', 'Experiment', 'Condition', 'Wells with VLP', 'Shift above free aptamer (mP)', 'SE of shift (mP)', 'Shift ÷ SE', '% bound (estimate)', '± SE (% bound)', 'Beyond noise zone?', 'Assessment']
    ws.set_row(5, 44)
    for j, x in enumerate(hd): ws.write(5, j, x, h)
    ws.set_column('A:B', 11); ws.set_column('C:C', 36); ws.set_column('D:D', 30); ws.set_column('E:K', 13); ws.set_column('L:L', 28)
    for i, r in enumerate(rows):
        R = 7 + i; x = 6 + i
        ws.write(x, 0, r[0], bl); ws.write_formula(x, 1, f'=A{R}*17.14', c1); ws.write(x, 2, r[1], c0f); ws.write(x, 3, r[2], c0f); ws.write(x, 4, r[3], c0f)
        ws.write(x, 5, round(r[4], 2), bl); ws.write(x, 6, round(r[5], 2), bl); ws.write_formula(x, 7, f'=F{R}/G{R}', c1)
        ws.write_formula(x, 8, f'=F{R}/$D$3*100', c1); ws.write_formula(x, 9, f'=G{R}/$D$3*100', c1)
        ws.write_formula(x, 10, f'=IF(F{R}>$D$4,"yes","no")', c0f); ws.write(x, 11, assess(r), c0f)
    L = 7 + len(rows); extra = ' Beier free aptamer reads about 94 mP on 1 Dec (normal free FAM-aptamer is about 50), which may leave a smaller true window than Buf-2; % bound would then be underestimated. This sheet contains no pH 6 plate: the only Beier full series available is the 1 Dec plate.' if name == 'Beier' else ' The aptamer concentration of this plate (5 nM) is assumed, and its free-aptamer wells scatter widely (SD about 15 mP), so the noise zone is wide.'
    ws.merge_range(L + 1, 0, L + 1, 11, 'Notes: shift = mean polarization of the wells with VLP minus the free aptamer on the same plate, at one common G (1.062) with raw intensities blank-subtracted. % bound = shift ÷ window × 100 is an ESTIMATE: it assumes the aptamer bound to a VLP polarizes like Buf-2 bound. Negative values are scatter around zero. Blue = values from the Tecan files; black = formulas.' + extra, note); ws.set_row(L + 1, 66)
    out[name] = (rows, NOISE, [assess(r) for r in rows])
wb.close()
for n, (rows, NOISE, a) in out.items():
    print(n, 'noise', round(NOISE, 1))
    for r, x in zip(rows, a): print('  ', r[0], r[1][:12], round(r[4], 1), round(r[5], 1), round(r[4] / r[5], 1), f'{100*r[4]/WIN:+.1f}%', x)
