"""One workbook that compares the FP plates (Buf-2 16 Nov, AP4-11, AP17-4, Beier full series; AP4-11 26 Nov single-point test at 70 ug/mL) on the same footing.
usage: python3 make_comparison_workbook.py OUT.xlsx   (then recalc.py)
Per-well data are live formulas (blank, G, mP, outlier flag). K_d fits are computed by compare_runs_core.py (same model/fit for every plate)
and entered as values; the curves, residuals and SSE check are live formulas driven by those parameters."""
import sys, numpy as np, xlsxwriter
from compare_runs_core import *
from chart_helpers import add_conc_labels
from make_plate_template import strip_cached_values

G0 = 1.062
PLATES = [P for P in PLATES if P['id'] != 'Buf-2 19 Nov']          # user asked to keep only one Buf-2 run
PT_ID = 'AP4-11 26 Nov, 70 µg/mL'
PLATES.append(dict(id=PT_ID, apt='AP4-11', date='2026-11-26', file='61e21a59-Method_set_up_beier_and_ap4-11_20261126_170604.xlsx', apt_nM=5, gain=182, g_file=1.033, temp=23.3,
                   apt_src='Stated by the user (5 nM); pre-test; method file lists plate GRE96ft (Flat Transparent) and no lid, unlike all other runs; only G3-G4 (n = 2) at 70 µg/mL VLP', kind='point'))
def loadp(P):
    if P.get('kind') != 'point': return load(P)
    p, q = read_raw(UP + P['file'])
    def mk(r, c, role, conc): return dict(well=f'{LET[r]}{c + 1}', r=r, c=c, role=role, conc=conc, par=p[(r, c)], perp=q[(r, c)])
    return ([mk(4, c, 'B', 5.5 if c < 3 else 70.0) for c in range(5)] + [mk(6, c, 'S', 70.0) for c in (2, 3)] + [mk(5, c, 'A', 0.0) for c in (3, 4, 5)]
            + [mk(6, c, 'F', None) for c in (6, 7, 8)] + [mk(6, c, 'FB', None) for c in (9, 10, 11)])
# ------------------------------------------------------------------ analysis (reference values)
wl_all = []; fits = {}
for P in PLATES:
    wl = loadp(P); process(wl, G0); wl_all.append(wl)
win_free = []
for P, wl in zip(PLATES, wl_all):
    if P['apt'] == 'Buf-2':
        r = scan_fit(wl, P['apt_nM']); fits[P['id']] = ('free', r); win_free.append(r['win'])
WIN = float(np.mean(win_free))
for P, wl in zip(PLATES, wl_all):
    if P.get('kind') == 'point': fits[P['id']] = ('point', None); continue
    if P['apt'] != 'Buf-2':
        d = descr(wl); z = d['shift'] / d['se']
        r = scan_fit(wl, P['apt_nM'], window=WIN)
        fits[P['id']] = ('fixed' if (d['shift'] >= 10 and z >= 2) else 'none', r)
print({k: (v[0], round(v[1]['K'] / NM_PER_UG, 2), round(v[1]['lo'] / NM_PER_UG, 2), round(v[1]['hi'] / NM_PER_UG, 2)) for k, v in fits.items() if v[1]}, WIN)

def kpoint(shift, A, Snm, win):
    C = A * shift / win
    return (A - C) * (Snm - C) / C if 0 < C < A else float('nan')
PTW = wl_all[[P['id'] for P in PLATES].index(PT_ID)]; PTD = descr(PTW); PTS = 70 * NM_PER_UG
PTK = {k: kpoint(PTD['shift'] + z * PTD['se'], 5, PTS, WIN) / NM_PER_UG for k, z in (('K', 0), ('lo', 1.96), ('hi', -1.96))}
print('point plate', PTD['shift'], PTD['se'], PTK)
rows = [(P['id'], w) for P, wl in zip(PLATES, wl_all) for w in wl]
N = len(rows); LAST = N + 1
NP = len(PLATES)
PC = {'Buf-2 16 Nov': '56B4E9', 'AP4-11 19 Nov': 'E69F00', PT_ID: 'D55E00', 'AP17-4 19 Nov': '009E73', 'Beier 1 Dec': 'CC79A7'}

wb = xlsxwriter.Workbook(sys.argv[1])
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **k})
f_t = F(bold=True, font_size=15, font_color='1F4E79'); f_h = F(bold=True, bg_color='1F4E79', font_color='FFFFFF', border=1, text_wrap=True, align='center')
f_n = F(); f_w = F(text_wrap=True, valign='top'); f_b = F(bold=True); f_i = F(font_color='0000FF', border=1); f_in = F(font_color='0000FF', bg_color='FFF2CC', border=1)
f1 = F(num_format='0.0', border=1); f2 = F(num_format='0.00', border=1); f3 = F(num_format='0.000', border=1); f0 = F(num_format='0', border=1); ft = F(border=1, text_wrap=True)
f_note = F(italic=True, font_size=9, font_color='404040', text_wrap=True, valign='top'); f_sec = F(bold=True, font_size=11, font_color='1F4E79')
f_good = F(border=1, bold=True)
D = lambda col: f'Data!${col}$2:${col}${LAST}'
NMU = 'Settings!$B$7'

# ------------------------------------------------------------------ sheets (order)
rd = wb.add_worksheet('Read_me'); sm = wb.add_worksheet('Summary'); ch = wb.add_worksheet('Charts'); mn = wb.add_worksheet('Means'); cv = wb.add_worksheet('Curves')
ft_ = wb.add_worksheet('Fit'); st = wb.add_worksheet('Settings'); da = wb.add_worksheet('Data'); se = wb.add_worksheet('Sensitivity')
for w_ in (rd, sm, ch): w_.hide_gridlines(2)
for w_ in (rd, sm, ch, mn, cv, ft_, st, se): w_.set_landscape(); w_.set_paper(9); w_.fit_to_pages(1, 0)
da.set_landscape(); da.set_paper(9); da.fit_to_pages(1, 0); da.repeat_rows(0)

# ------------------------------------------------------------------ Settings
st.set_column('A:A', 44); st.set_column('B:B', 14); st.set_column('C:C', 12); st.set_column('D:D', 36); st.set_column('E:J', 12); st.set_column('K:N', 12); st.set_column('O:O', 60)
st.write('A1', 'Settings: the only things that make plates comparable (yellow = you can change)', f_t)
st.write('A3', 'Setting', f_h); st.write('B3', 'Value', f_h); st.merge_range('C3:O3', 'What it does', f_h)
srows = [('Common G (used when G mode = 1)', G0, 'One fixed G for every plate. G shifts absolute mP, but not the shift above free aptamer and not K_d (see sheet Sensitivity).'),
         ('G mode: 1 = one common G, 2 = each plate\'s own G from its fluorescein wells', 1, 'Mode 1 is recommended: the fluorescein wells are noisy (SD of G between wells 0.005 to 0.03). If you switch to 2, the fitted curves in sheet Fit no longer match: refit with Solver (SSE cell in sheet Fit).'),
         ('Outlier tolerance (fraction)', 0.25, 'A well is flagged when its gross total intensity is further than this fraction from the median of its replicates. Flagged wells are not used in means or fits.'),
         ('nM VP1 per µg/mL of VLP', NM_PER_UG, '1 µg/mL VLP protein = 17.14 nM VP1 (VP1 about 58.3 kDa). Used for the depletion-aware model and for the nM scale.')]
for i, (a, v, c) in enumerate(srows):
    st.write(3 + i, 0, a, ft); st.write(3 + i, 1, v, f_in); st.merge_range(3 + i, 2, 3 + i, 14, c, f_note)
st.write('A8', 'Assumed full window for weak binders (mP) = window fitted on Buf-2 16 Nov', ft); st.write_formula('B8', '=Fit!$E$5', f1)
st.merge_range('C8:O8', 'Beier, AP4-11 and AP17-4 do not reach a plateau, so their window cannot be fitted. The same assumed window (what the fitted Buf-2 curve shows) is used for all of them, so the K_d values are on the same footing.', f_note)
hdr = ['Plate', 'Aptamer', 'Date', 'Tecan file', 'Aptamer in well (nM)', 'Gain (Optimal, file)', 'G in file header', 'Temp (°C)', 'G from fluorescein wells', 'G used', 'Pooled blank ∥', 'Pooled blank ⊥', 'Fluor. buffer ∥', 'Fluor. buffer ⊥', 'Source of the aptamer concentration']
st.set_row(11, 42)
for j, h in enumerate(hdr): st.write(11, j, h, f_h)
for i, P in enumerate(PLATES):
    r = 12 + i; R = r + 1
    st.write(r, 0, P['id'], ft); st.write(r, 1, P['apt'], ft); st.write(r, 2, P['date'], ft); st.write(r, 3, P['file'][9:], F(border=1, font_size=8))
    st.write(r, 4, P['apt_nM'], f_in); st.write(r, 5, P['gain'], f_i); st.write(r, 6, P['g_file'], F(font_color='0000FF', border=1, num_format='0.000')); st.write(r, 7, P['temp'], f_i)
    st.write_formula(r, 8, f'=AVERAGEIFS({D("U")},{D("A")},A{R})', f3)
    st.write_formula(r, 9, f'=IF($B$5=1,$B$4,I{R})', f3)
    st.write_array_formula(r, 10, r, 10, f'{{=MEDIAN(IF(({D("A")}=A{R})*({D("C")}="B"),{D("E")}))}}', f0)
    st.write_array_formula(r, 11, r, 11, f'{{=MEDIAN(IF(({D("A")}=A{R})*({D("C")}="B"),{D("F")}))}}', f0)
    st.write_formula(r, 12, f'=AVERAGEIFS({D("E")},{D("A")},A{R},{D("C")},"FB")', f0)
    st.write_formula(r, 13, f'=AVERAGEIFS({D("F")},{D("A")},A{R},{D("C")},"FB")', f0)
    st.write(r, 14, P['apt_src'], F(border=1, text_wrap=True, font_color='C00000' if 'ASSUMED' in P['apt_src'] else '000000'))
st.write('A19', 'Why one G: the Spark calibrated a different G on each plate (1.033 to 1.062 in the file headers), and the fluorescein wells suggest even larger differences. A different G on each plate would shift absolute mP between plates by 10 to 30 mP without any change in binding.', f_note)
st.set_row(18, 30)

# ------------------------------------------------------------------ Data
cols = ['Plate', 'Well', 'Role', 'VLP (µg/mL)', 'Raw parallel', 'Raw perp.', 'Blank par.', 'Blank perp.', 'Net par.', 'Net perp.', 'G used', 'mP', 'Net total', 'Gross total', 'Median gross of replicates', 'Flag', 'Use (1/0)', 'VLP (nM VP1)', 'Model mP (sheet Fit)', 'Residual²', 'G per fluorescein well', 'Plate no.']
da.set_row(0, 32); da.freeze_panes(1, 3)
for j, h in enumerate(cols): da.write(0, j, h, f_h)
da.set_column('A:A', 15); da.set_column('B:C', 7); da.set_column('D:V', 12)
fv = F(num_format='0.0'); fv3 = F(num_format='0.000'); f0n = F(num_format='0')
for i, (pid, w) in enumerate(rows):
    r = i + 1; R = r + 1
    da.write(r, 0, pid); da.write(r, 1, w['well']); da.write(r, 2, w['role'])
    if w['conc'] is not None: da.write(r, 3, w['conc'], F(font_color='0000FF'))
    da.write(r, 4, w['par'], F(font_color='0000FF', num_format='0')); da.write(r, 5, w['perp'], F(font_color='0000FF', num_format='0'))
    da.write_formula(r, 21, f'=MATCH(A{R},Settings!$A$13:$A$17,0)', f0n)
    da.write_formula(r, 6, f'=IF(C{R}="F",INDEX(Settings!$M$13:$M$17,V{R}),INDEX(Settings!$K$13:$K$17,V{R}))', f0n)
    da.write_formula(r, 7, f'=IF(C{R}="F",INDEX(Settings!$N$13:$N$17,V{R}),INDEX(Settings!$L$13:$L$17,V{R}))', f0n)
    da.write_formula(r, 8, f'=E{R}-G{R}', f0n); da.write_formula(r, 9, f'=F{R}-H{R}', f0n)
    da.write_formula(r, 10, f'=INDEX(Settings!$J$13:$J$17,V{R})', fv3)
    da.write_formula(r, 11, f'=IF(OR(C{R}="S",C{R}="A",C{R}="F"),1000*(K{R}*I{R}-J{R})/(K{R}*I{R}+J{R}),"")', fv)
    da.write_formula(r, 12, f'=K{R}*I{R}+2*J{R}', f0n); da.write_formula(r, 13, f'=K{R}*E{R}+2*F{R}', f0n)
    da.write_array_formula(r, 14, r, 14, f'{{=IF(OR(C{R}="S",C{R}="A"),MEDIAN(IF(({D("A")}=A{R})*({D("C")}=C{R})*({D("D")}=D{R}),{D("N")})),"")}}', f0n)
    da.write_formula(r, 15, f'=IF(O{R}="","",IF(ABS(N{R}-O{R})>Settings!$B$6*O{R},"flag","ok"))', F())
    da.write_formula(r, 16, f'=IF(OR(C{R}="S",C{R}="A"),IF(P{R}="ok",1,0),0)', f0n)
    da.write_formula(r, 17, f'=IF(ISNUMBER(D{R}),D{R}*{NMU},"")', fv)
    da.write_formula(r, 18, f'=IF(AND(OR(C{R}="S",C{R}="A"),INDEX(Fit!$B$5:$B$9,V{R})<>"none",INDEX(Fit!$B$5:$B$9,V{R})<>"point"),INDEX(Fit!$D$5:$D$9,V{R})+INDEX(Fit!$E$5:$E$9,V{R})*2*R{R}/((INDEX(Fit!$C$5:$C$9,V{R})+R{R}+INDEX(Fit!$F$5:$F$9,V{R}))+SQRT((INDEX(Fit!$C$5:$C$9,V{R})+R{R}+INDEX(Fit!$F$5:$F$9,V{R}))^2-4*INDEX(Fit!$C$5:$C$9,V{R})*R{R})),"")', fv)
    da.write_formula(r, 19, f'=IF(AND(Q{R}=1,ISNUMBER(S{R})),(L{R}-S{R})^2,"")', fv)
    da.write_formula(r, 20, f'=IF(C{R}="F",1.0408*J{R}/I{R},"")', fv3)
da.autofilter(0, 0, N, 21)

# ------------------------------------------------------------------ Fit
ft_.set_column('A:A', 16); ft_.set_column('B:B', 9); ft_.set_column('C:I', 13); ft_.set_column('J:J', 44); ft_.set_column('K:P', 13)
ft_.write('A1', 'Fit: the same model and the same fit for every plate', f_t)
ft_.merge_range('A2:P2', 'Model: mP = baseline + window × f, f = fraction of aptamer bound (depletion-aware one-site equation, aptamer amount from sheet Settings). For every K_d tried, baseline (and window, if free) are solved exactly; the K_d with the smallest sum of squared residuals is kept. The 95% interval contains every K_d whose SSE ≤ SSE_min × (1 + F/df). Model "free": window fitted (curve reaches a plateau). "fixed": window fixed at the assumed value in Settings (weak binding, no plateau: an estimate). "none": no binding detected; only a lower limit for K_d (with the same assumed window) is given.', f_note)
ft_.set_row(1, 52); ft_.set_row(3, 44)
fh = ['Plate', 'Model', 'Aptamer (nM)', 'Baseline (mP)', 'Window (mP)', 'K_d (nM VP1)', 'K_d (µg/mL)', '95% low (µg/mL)', '95% high (µg/mL)', 'Result', 'SSE (live check)', 'Wells in fit', 'Fit made at G', 'Status', 'Error bar + (µg/mL)', 'Error bar − (µg/mL)']
for j, h in enumerate(fh): ft_.write(3, j, h, f_h)
for i, P in enumerate(PLATES):
    r = 4 + i; R = r + 1; kind, rr = fits[P['id']]
    ft_.write(r, 0, P['id'], ft); ft_.write(r, 1, kind, f_in); ft_.write_formula(r, 2, f'=Settings!E{13 + i}', f1)
    if kind == 'none':
        for c in (3, 4, 5, 6, 8, 14, 15): ft_.write(r, c, '', ft)
        ft_.write(r, 7, rr['lo'] / NM_PER_UG, F(font_color='0000FF', border=1, num_format='0.0'))
        ft_.write_formula(r, 9, f'="> "&TEXT(H{R},"0")&" µg/mL ( > "&TEXT(H{R}*{NMU},"0")&" nM VP1); lower limit, no binding detected"', ft)
    elif kind == 'point':
        def Kf(sh): C_ = f'(C{R}*({sh})/E{R})'; return f'(C{R}-{C_})*(W{R}-{C_})/{C_}'
        ft_.write_formula(r, 3, f'=Summary!H{R}', f1); ft_.write_formula(r, 4, '=Settings!$B$8', f1)
        ft_.write_formula(r, 5, f'=IF(AND(X{R}>0,X{R}<E{R}),{Kf(f"X{R}")},"")', f1)
        ft_.write_formula(r, 6, f'=IF(F{R}="","",F{R}/{NMU})', f2)
        ft_.write_formula(r, 7, f'=IF(OR(X{R}+1.96*Y{R}>=E{R},X{R}+1.96*Y{R}<=0),"",{Kf(f"X{R}+1.96*Y{R}")}/{NMU})', f2)
        ft_.write_formula(r, 8, f'=IF(X{R}-1.96*Y{R}<=0,"",{Kf(f"X{R}-1.96*Y{R}")}/{NMU})', f2)
        ft_.write_formula(r, 9, f'=IF(G{R}="","no estimate",TEXT(G{R},"0")&" µg/mL ("&TEXT(F{R},"0")&" nM VP1), 95% "&TEXT(H{R},"0")&" to "&IF(I{R}="","no upper limit",TEXT(I{R},"0"))&"; estimate from ONE VLP amount (assumed window)")', ft)
        ft_.write_formula(r, 14, f'=IF(OR(I{R}="",G{R}=""),"",I{R}-G{R})', f2); ft_.write_formula(r, 15, f'=IF(OR(H{R}="",G{R}=""),"",G{R}-H{R})', f2)
        ft_.write_formula(r, 22, f'=AVERAGEIFS({D("D")},{D("A")},A{R},{D("C")},"S")*{NMU}', f1)
        ft_.write_formula(r, 23, f'=Summary!K{R}', f1); ft_.write_formula(r, 24, f'=Summary!L{R}', f1)
    else:
        ft_.write(r, 3, rr['base'], F(font_color='0000FF', border=1, num_format='0.0'))
        if kind == 'free': ft_.write(r, 4, rr['win'], F(font_color='0000FF', border=1, num_format='0.0'))
        else: ft_.write_formula(r, 4, '=Settings!$B$8', f1)
        ft_.write(r, 5, rr['K'], F(font_color='0000FF', border=1, num_format='0.0'))
        ft_.write_formula(r, 6, f'=F{R}/{NMU}', f2)
        ft_.write(r, 7, rr['lo'] / NM_PER_UG, F(font_color='0000FF', border=1, num_format='0.00')); ft_.write(r, 8, rr['hi'] / NM_PER_UG, F(font_color='0000FF', border=1, num_format='0.00'))
        txt = '"" ' if False else ''
        ft_.write_formula(r, 9, f'=TEXT(G{R},"0.00")&" µg/mL ("&TEXT(F{R},"0")&" nM VP1), 95% "&TEXT(H{R},"0.00")&" to "&TEXT(I{R},"0.00")&IF(B{R}="fixed","; estimate (assumed window)","")', ft)
        ft_.write_formula(r, 14, f'=I{R}-G{R}', f2); ft_.write_formula(r, 15, f'=G{R}-H{R}', f2)
    ft_.write_formula(r, 10, f'=IF(OR(B{R}="none",B{R}="point"),"",SUMIFS({D("T")},{D("A")},A{R}))', f1)
    ft_.write_formula(r, 11, f'=COUNTIFS({D("A")},A{R},{D("Q")},1)', f0)
    ft_.write(r, 12, G0, F(border=1, num_format='0.000'))
    ft_.write_formula(r, 13, f'=IF(AND(Settings!$B$5=1,ABS(Settings!$B$4-M{R})<0.00005),"ok","G changed: refit with Solver")', ft)
ft_.merge_range('A11:P11', 'To refit a plate with Solver: Data > Solver, set the objective to its SSE cell (column K), Min, change its Baseline, (Window if model = free) and K_d cells (D, E, F), constraint K_d >= 0.000001, GRG Nonlinear. The curves, residuals and charts follow.', f_note)
ft_.set_row(10, 30)
ft_.set_column('W:Y', 14)
for j, h in enumerate(['Single-point helper: VLP (nM VP1)', 'Single-point helper: shift (mP)', 'Single-point helper: SE of shift (mP)']): ft_.write(3, 22 + j, h, f_h)
ft_.merge_range('A12:P12', 'Model "point" (AP4-11 26 Nov): only one VLP amount was measured, so no curve can be fitted. K_d is solved directly from the shift: bound aptamer = aptamer × shift / window; K_d = (aptamer − bound) × (VLP − bound) / bound. The 95% interval uses shift ± 1.96 SE. Window = the assumed window (Settings B8).', f_note)
ft_.set_row(11, 42)

# ------------------------------------------------------------------ Means
levels = [0.0] + sorted(SERIES) + [70.0]
LV70 = 4 + len(levels) - 1
mn.set_column('A:A', 12); mn.set_column('B:W', 9)
mn.write('A1', 'Means: group mean and SD of mP at each VLP amount (flagged wells excluded); this sheet feeds the charts', f_t)
mn.set_row(3, 44)
mn.write(3, 0, 'VLP (µg/mL)', f_h)
for i, P in enumerate(PLATES):
    for j, h in enumerate(['n', 'mean mP', 'SD', 'shift from free (mP)']): mn.write(3, 1 + 4 * i + j, f'{P["id"]}: {h}', f_h)
mn.set_column('B:U', 11)
for k, lv in enumerate(levels):
    r = 4 + k; R = r + 1
    mn.write(r, 0, lv, F(font_color='0000FF', num_format='0.0', border=1))
    role = '"A"' if lv == 0 else '"S"'
    for i, P in enumerate(PLATES):
        c0 = 1 + 4 * i; pc = xlsxwriter.utility.xl_col_to_name
        crit = f'{D("A")},"{P["id"]}",{D("C")},{role},{D("D")},$A{R},{D("Q")},1'
        mn.write_formula(r, c0, f'=COUNTIFS({crit})', f0)
        mn.write_formula(r, c0 + 1, f'=IFERROR(AVERAGEIFS({D("L")},{crit}),"")', f1)
        mn.write_array_formula(r, c0 + 2, r, c0 + 2, f'{{=IFERROR(STDEV(IF(({D("A")}="{P["id"]}")*({D("C")}={role})*({D("D")}=$A{R})*({D("Q")}=1),{D("L")})),"")}}', f1)
        mn.write_formula(r, c0 + 3, f'=IF({pc(c0 + 1)}{R}="","",{pc(c0 + 1)}{R}-{pc(c0 + 1)}$5)', f1)
mn.write(3, 22, 'x-axis label text (helper)', f_h); mn.write(3, 23, 'x-axis line y = 0 (helper)', f_h); mn.write(3, 24, 'x-axis line y = -50 (helper)', f_h); mn.set_column('W:Y', 14)
for k in range(1, len(levels)):
    R = 5 + k; mn.write_formula(4 + k, 22, f'=TEXT(A{R},"General")', f1); mn.write(4 + k, 23, 0, f0); mn.write(4 + k, 24, -50, f0)
mn.write('A19', 'Row 5 (VLP = 0) is the aptamer alone (free aptamer): every shift is measured from it.', f_note)

# ------------------------------------------------------------------ Curves
cv.set_column('A:K', 13)
cv.write('A1', 'Curves: fitted curves drawn on a fine grid (live formulas from sheet Fit)', f_t)
heads = ['VLP (µg/mL)'] + [f'{P["id"]}: curve (mP)' for P in PLATES] + [f'{P["id"]}: curve shift from free (mP)' for P in PLATES]
cv.set_row(2, 44)
for j, h in enumerate(heads): cv.write(2, j, h, f_h)
GRID = 61
for k in range(GRID):
    r = 3 + k; R = r + 1
    cv.write_formula(r, 0, f'=10^(-1+{k}/20)', F(num_format='0.000'))
    for i in range(NP):
        fr = 5 + i
        S = f'($A{R}*{NMU})'; A_ = f'Fit!$C${fr}'; K_ = f'Fit!$F${fr}'
        fb = f'2*{S}/(({A_}+{S}+{K_})+SQRT(({A_}+{S}+{K_})^2-4*{A_}*{S}))'
        cv.write_formula(r, 1 + i, f'=IF(OR(Fit!$B${fr}="none",Fit!$B${fr}="point"),"",Fit!$D${fr}+Fit!$E${fr}*{fb})', f1)
        cv.write_formula(r, 1 + NP + i, f'=IF(OR(Fit!$B${fr}="none",Fit!$B${fr}="point"),"",Fit!$E${fr}*{fb})', f1)
GR0, GR1 = 3, 3 + GRID - 1

# ------------------------------------------------------------------ Summary
sm.set_column('A:A', 15); sm.set_column('B:B', 9); sm.set_column('C:C', 11); sm.set_column('D:O', 10); sm.set_column('P:P', 22); sm.set_column('Q:Q', 52); sm.set_column('R:V', 11)
sm.write('A1', 'Summary: all plates on the same footing', f_t)
sm.merge_range('A2:V2', f'One G for all plates (Settings), one blank rule (pooled VLP-only wells, per channel), one outlier rule, one model and fit. Compare K_d and the shift above free aptamer; do not compare absolute mP between plates (it depends on G and on the aptamer).', f_note)
sm.set_row(3, 56)
sh = ['Plate', 'Aptamer', 'Date', 'Aptamer (nM)', 'Gain', 'G used', 'Fluorescein mP (20 ± 5)', 'Free aptamer mP', 'SD free', 'Mean mP, 14 and 28 µg/mL', 'Shift above free (mP)', 'SE of shift', 'Shift / SE', 'Brightness 14+28 / free', 'Signal / blank', 'Class', 'K_d (95% interval)', 'K_d (µg/mL)', '95% low (µg/mL)', '95% high (µg/mL)', 'K_d (nM VP1)', 'Fit']
for j, h in enumerate(sh): sm.write(3, j, h, f_h)
for i, P in enumerate(PLATES):
    r = 4 + i; R = r + 1; sr = 13 + i; fr = 5 + i
    p = f'A{R}'
    sm.write_formula(r, 0, f'=Settings!A{sr}', f_good); sm.write_formula(r, 1, f'=Settings!B{sr}', ft); sm.write_formula(r, 2, f'=Settings!C{sr}', ft)
    sm.write_formula(r, 3, f'=Settings!E{sr}', f1); sm.write_formula(r, 4, f'=Settings!F{sr}', f0); sm.write_formula(r, 5, f'=Settings!J{sr}', f3)
    sm.write_formula(r, 6, f'=AVERAGEIFS({D("L")},{D("A")},{p},{D("C")},"F")', f1)
    sm.write_formula(r, 7, f'=AVERAGEIFS({D("L")},{D("A")},{p},{D("C")},"A",{D("Q")},1)', f1)
    sm.write_array_formula(r, 8, r, 8, f'{{=STDEV(IF(({D("A")}={p})*({D("C")}="A")*({D("Q")}=1),{D("L")}))}}', f1)
    sm.write_formula(r, 9, f'=AVERAGEIFS({D("L")},{D("A")},{p},{D("C")},"S",{D("D")},">=14",{D("Q")},1)', f1)
    sm.write_formula(r, 10, f'=J{R}-H{R}', f1)
    sm.write_array_formula(r, 11, r, 11, f'{{=SQRT(STDEV(IF(({D("A")}={p})*({D("C")}="S")*({D("D")}>=14)*({D("Q")}=1),{D("L")}))^2/COUNTIFS({D("A")},{p},{D("C")},"S",{D("D")},">=14",{D("Q")},1)+I{R}^2/COUNTIFS({D("A")},{p},{D("C")},"A",{D("Q")},1))}}', f1)
    sm.write_formula(r, 12, f'=K{R}/L{R}', f1)
    sm.write_formula(r, 13, f'=AVERAGEIFS({D("M")},{D("A")},{p},{D("C")},"S",{D("D")},">=14",{D("Q")},1)/AVERAGEIFS({D("M")},{D("A")},{p},{D("C")},"A",{D("Q")},1)', f2)
    sm.write_formula(r, 14, f'=AVERAGEIFS({D("N")},{D("A")},{p},{D("C")},"A",{D("Q")},1)/(F{R}*Settings!K{sr}+2*Settings!L{sr})', f1)
    sm.write_formula(r, 15, f'=IF(K{R}>100,"Binds, full curve",IF(AND(K{R}>=10,M{R}>=2),"Weak binding, no plateau","No binding detected"))', f_good)
    sm.write_formula(r, 16, f'=Fit!J{fr}', ft)
    sm.write_formula(r, 17, f'=IF(Fit!G{fr}="","",Fit!G{fr})', f2); sm.write_formula(r, 18, f'=Fit!H{fr}', f2); sm.write_formula(r, 19, f'=IF(Fit!I{fr}="","no upper limit",Fit!I{fr})', f2)
    sm.write_formula(r, 20, f'=IF(Fit!F{fr}="","",Fit!F{fr})', f0)
    sm.write_formula(r, 21, f'=Fit!B{fr}', ft)
    sm.set_row(r, 32)
nr = 10
notes = ['How to read it',
 '1. Class is decided by the shift of the two highest VLP amounts above the free aptamer of the same plate (>100 mP: binds, full curve; at least 10 mP and at least 2 SE: weak binding without plateau; otherwise no binding detected).',
 '2. K_d for "Binds": fitted with a free window. For "Weak" and "No binding": the window is assumed (the window fitted on Buf-2 16 Nov, Settings B8), so the value is an estimate or a lower limit, not a measurement.',
 '3. Fluorescein mP is the instrument check. It should read 20 ± 5 mP at the G used. Values outside that range (Buf-2 16 Nov, AP4-11, AP17-4, Beier) mean that plate\'s true G differs from the common G; this moves its absolute mP but not its shift or K_d.',
 '4. Free-aptamer mP differs between aptamers (about 52 to 94 mP) for reasons that are not the instrument (label, folding, aptamer length). Use the shift, not the absolute mP.',
 '5. The aptamer concentration of AP4-11 and AP17-4 (19 Nov) is assumed to be 5 nM, like the Buf-2 plate of the same day: please confirm in the Settings sheet (it only matters for the depletion correction, which is negligible when no binding is seen).',
 '6. AP4-11 26 Nov, 70 µg/mL is a separate pre-test (method file: plate GRE96ft, no lid, unlike all other runs): one VLP amount, 2 wells. Its K_d is an estimate solved from that single shift (sheet Fit), not a fitted curve; treat it as an order of magnitude.']
for i, t in enumerate(notes): sm.merge_range(nr + i, 0, nr + i, 21, t, f_b if i == 0 else f_w); sm.set_row(nr + i, 30 if i else 18)

# ------------------------------------------------------------------ Charts
pc = xlsxwriter.utility.xl_col_to_name
def chart_main(delta):
    c = wb.add_chart({'type': 'scatter'})
    for i, P in enumerate(PLATES):
        col = PC[P['id']]; c0 = 1 + 4 * i
        yc = c0 + 3 if delta else c0 + 1
        pt = fits[P['id']][0] == 'point'; a, b = (LV70, LV70) if pt else (5, 16)
        c.add_series({'name': P['id'] + (' (separate experiment)' if pt else ''), 'categories': ['Means', a, 0, b, 0], 'values': ['Means', a, yc, b, yc],
                      'marker': {'type': 'diamond' if pt else 'circle', 'size': 11 if pt else 7, 'fill': {'color': col}, 'border': {'color': '000000' if pt else col}}, 'line': {'none': True},
                      'y_error_bars': {'type': 'custom', 'plus_values': ['Means', a, c0 + 2, b, c0 + 2], 'minus_values': ['Means', a, c0 + 2, b, c0 + 2], 'line': {'color': col, 'width': 1.25 if pt else 0.75}, 'end_style': 1}})
    for i, P in enumerate(PLATES):
        if fits[P['id']][0] in ('none', 'point'): continue
        col = PC[P['id']]; yc = (1 + NP + i) if delta else (1 + i)
        c.add_series({'name': P['id'] + (' fit' if fits[P['id']][0] == 'free' else ' (estimate)'), 'categories': ['Curves', GR0, 0, GR1, 0], 'values': ['Curves', GR0, yc, GR1, yc],
                      'marker': {'type': 'none'}, 'line': {'color': col, 'width': 2, 'dash_type': 'solid' if fits[P['id']][0] == 'free' else 'dash'}, 'smooth': False})
    nser = len(PLATES) + sum(1 for P in PLATES if fits[P['id']][0] not in ('none', 'point'))
    _del = add_conc_labels(c, 'Means', 5, len(levels) - 1, 0, 22, 24 if delta else 23, nser)
    c.set_plotarea({'layout': {'x': 0.09, 'y': 0.10, 'width': 0.88, 'height': 0.56}})
    c.set_x_axis({'name': 'VLP concentration (µg/mL): every amount measured is printed under the axis', 'label_position': 'none', 'name_layout': {'x': 0.2, 'y': 0.74}, 'log_base': 10, 'min': 0.1, 'max': 100, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
    c.set_y_axis({'name': 'Shift of polarization above free aptamer (mP)' if delta else 'Polarization at the common G (mP)', 'min': -50 if delta else 0, 'max': 250 if delta else 300, 'major_unit': 50, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
    c.set_title({'name': 'Shift above free aptamer, all plates (mean ± SD)' if delta else 'Polarization, all plates (mean ± SD)', 'name_font': {'size': 12}})
    c.set_legend({'position': 'bottom', 'delete_series': _del}); c.set_size({'width': 900, 'height': 520}); return c
ch.set_column('A:A', 2)
ch.write('B1', 'Charts: same G, same blank, same model for every plate', f_t)
ch.insert_chart('B4', chart_main(False)); ch.insert_chart('B32', chart_main(True))
ch.merge_range('B2:P2', 'Dots = mean of the replicate wells, bars = SD; solid line = fitted curve (window fitted); dashed line = estimate with the assumed window (Beier). AP4-11 and AP17-4 (19 Nov) have no curve because no binding was detected. Diamond = AP4-11 in a separate experiment (26 Nov) at 70 µg/mL VLP, 2 wells; a single VLP amount cannot be fitted with a curve.', f_note); ch.set_row(1, 30)
ch.merge_range('B31:P31', 'Chart 2 removes the plate-to-plate differences of the free aptamer (G, label, folding): every curve starts at 0. This is the fair comparison of binding.', f_note)
# K_d chart
ch.merge_range('B60:P60', 'Chart 3: K_d per plate (µg/mL VLP, log scale). Full circle with bars = fitted K_d with 95% interval; triangle = lower limit only (no binding detected); light-blue circle or orange diamond = estimate with the assumed window (diamond: one VLP amount only).', f_note); ch.set_row(59, 30)
# helper table for chart 3 (x position, y values, bars)
ft_.set_column('Q:V', 12)
ft_.write(3, 16, 'Chart x', f_h); ft_.write(3, 17, 'Fitted K_d (µg/mL)', f_h); ft_.write(3, 18, 'Estimate K_d (µg/mL)', f_h); ft_.write(3, 19, 'Lower limit (µg/mL)', f_h); ft_.write(3, 20, 'Arrow length', f_h)
for i, P in enumerate(PLATES):
    r = 4 + i; R = r + 1; kind = fits[P['id']][0]
    ft_.write(r, 16, i + 1, f0)
    if kind == 'free': ft_.write_formula(r, 17, f'=G{R}', f2)
    elif kind in ('fixed', 'point'): ft_.write_formula(r, 18, f'=G{R}', f2)
    else: ft_.write_formula(r, 19, f'=H{R}', f2); ft_.write_formula(r, 20, f'=10000-H{R}', f1)
kc = wb.add_chart({'type': 'scatter'})
for i, P in enumerate(PLATES):
    kind = fits[P['id']][0]; r = 4 + i
    ycol = {'free': 17, 'fixed': 18, 'point': 18, 'none': 19}[kind]
    fill = {'free': '1F4E79', 'fixed': '9DC3E6', 'point': 'F4B183', 'none': 'E69F00'}[kind]; mk = 'triangle' if kind == 'none' else 'diamond' if kind == 'point' else 'circle'
    d = {'name': ['Fit', r, 0], 'categories': ['Fit', r, 16, r, 16], 'values': ['Fit', r, ycol, r, ycol], 'line': {'none': True},
         'marker': {'type': mk, 'size': 11, 'fill': {'color': fill}, 'border': {'color': '1F4E79'}},
         'data_labels': {'series_name': True, 'value': False, 'position': 'right', 'font': {'size': 9}}}
    if kind == 'none': d['y_error_bars'] = {'type': 'custom', 'plus_values': ['Fit', r, 20, r, 20], 'minus_values': ['Fit', r, 20, r, 20], 'direction': 'plus', 'end_style': 0, 'line': {'color': '7F7F7F', 'width': 1.25, 'dash_type': 'dash'}}
    else: d['y_error_bars'] = {'type': 'custom', 'plus_values': ['Fit', r, 14, r, 14], 'minus_values': ['Fit', r, 15, r, 15], 'end_style': 1, 'line': {'color': '1F4E79', 'width': 1.25}}
    kc.add_series(d)
kc.set_x_axis({'min': 0, 'max': 7, 'visible': False, 'major_gridlines': {'visible': False}})
kc.set_y_axis({'name': 'K_d (µg/mL VLP)', 'log_base': 10, 'min': 0.1, 'max': 10000, 'major_gridlines': {'visible': True, 'line': {'color': 'E0E0E0'}}})
kc.set_title({'name': 'K_d of every plate (µg/mL VLP, log scale)', 'name_font': {'size': 12}}); kc.set_legend({'none': True}); kc.set_size({'width': 900, 'height': 460})
ch.insert_chart('B61', kc)

# ------------------------------------------------------------------ Sensitivity (values, from compare_runs_core)
se.set_column('A:A', 18); se.set_column('B:Z', 12)
se.write('A1', 'Sensitivity: how much do the results depend on G?', f_t)
se.merge_range('A2:N2', 'Each plate was reanalysed with a different common G (all other rules unchanged). Values, calculated with compare_runs_core.py. K_d is practically independent of G; absolute free mP moves by about 5 mP per 0.01 of G. This is why plates are compared by K_d and by the shift above free aptamer.', f_note)
se.set_row(1, 44)
Gs = [1.033, 1.047, 1.062, 1.077, 1.100]
se.write(3, 0, 'G', f_h)
for i, P in enumerate(PLATES):
    se.write(3, 1 + 3 * i, f'{P["id"]}: free mP', f_h); se.write(3, 2 + 3 * i, f'{P["id"]}: shift (mP)', f_h); se.write(3, 3 + 3 * i, f'{P["id"]}: K_d (µg/mL)', f_h)
se.set_row(3, 56)
for k, Gv in enumerate(Gs):
    r = 4 + k; se.write(r, 0, Gv, F(num_format='0.000', border=1, bold=True))
    for i, P in enumerate(PLATES):
        wl = loadp(P); process(wl, Gv); d = descr(wl)
        kind = fits[P['id']][0]
        if kind == 'point': kv = kpoint(d['shift'], P['apt_nM'], PTS, WIN) / NM_PER_UG
        elif kind == 'free': rr = scan_fit(wl, P['apt_nM']); kv = rr['K'] / NM_PER_UG
        elif kind == 'fixed': rr = scan_fit(wl, P['apt_nM'], window=WIN); kv = rr['K'] / NM_PER_UG
        else: rr = scan_fit(wl, P['apt_nM'], window=WIN); kv = -rr['lo'] / NM_PER_UG
        se.write(r, 1 + 3 * i, d['free'], f1); se.write(r, 2 + 3 * i, d['shift'], f1)
        se.write(r, 3 + 3 * i, abs(kv), F(num_format='0.00' if abs(kv) < 50 else '0', border=1))
se.write('A11', 'For AP4-11 and AP17-4 (19 Nov) the K_d column is the lower limit (K_d is larger than this value).', f_note)

# ------------------------------------------------------------------ Read_me
rd.set_column('A:A', 3); rd.set_column('B:B', 28); rd.set_column('C:C', 110)
rd.write('B1', 'FP binding assay: all plates in one workbook, on the same footing', f_t)
ug = lambda k, key='K': fits[k][1][key] / NM_PER_UG
B2, B1, A4, A17 = 'Buf-2 16 Nov', 'Beier 1 Dec', 'AP4-11 19 Nov', 'AP17-4 19 Nov'
rows_rd = [
 ('Plates included', f'Buf-2 16 Nov, AP4-11 19 Nov, AP17-4 19 Nov and Beier 1 Dec: full titrations on the standard 96-well map (A–C titration, D–E VLP-only, F1–F3 fluorescein, F4–F6 fluorescein buffer, F7–F9 aptamer buffer, F10–F12 aptamer alone, G1–G3 VLP buffer). Plus AP4-11 26 Nov: a separate pre-test with 70 µg/mL VLP (wells G3–G4), 5 nM aptamer, free aptamer F4–F6, VLP-only blanks E1–E5, fluorescein G7–G9 and its buffer G10–G12, with the plate set to GRE96ft (Flat Transparent) and no lid in the method file, unlike all other runs. Only Buf-2 16 Nov is kept from the two Buf-2 runs. Other set-up plates (23, 24 Nov, SMV) are not included.'),
 ('What makes them comparable', '1. One G for every plate (Settings B4). The Spark calibrated a different G on every plate (1.033 to 1.062), which alone moves absolute mP by 10–30 mP.\n2. One blank rule: the median of all VLP-only wells, per channel (parallel and perpendicular), subtracted from raw counts, never from mP.\n3. One outlier rule: a well is excluded when its total intensity is more than 25% from its replicates\' median.\n4. One model and one fit (depletion-aware one-site binding, 95% interval from the F criterion), with the plate\'s own aptamer concentration.\n5. For curves without a plateau (Beier, AP4-11, AP17-4) the same assumed window (the window fitted on Buf-2 16 Nov) is used for every plate, so K_d estimates and lower limits are on the same scale.\n6. Comparison by the shift above each plate\'s own free aptamer (chart 2) and by K_d (chart 3), not by absolute mP.'),
 ('What this workbook shows', f'Buf-2 binds: K_d {ug(B2):.1f} µg/mL ({fits[B2][1]["K"]:.0f} nM VP1), 95% {ug(B2, "lo"):.1f} to {ug(B2, "hi"):.1f}. Beier shows a small rise at the top of the series only: weak binding, K_d about {ug(B1):.0f} µg/mL (estimate). AP4-11 shows no binding up to 28 µg/mL (19 Nov, K_d > {ug(A4, "lo"):.0f} µg/mL), but in the separate 26 Nov experiment at 70 µg/mL the polarization is {PTD["shift"]:.0f} ± {PTD["se"]:.0f} mP above the free aptamer: weak binding, K_d about {PTK["K"]:.0f} µg/mL (95% {PTK["lo"]:.0f} to {PTK["hi"]:.0f}) if the window is like Buf-2. That is consistent with the 19 Nov series, where 28 µg/mL was too low to see it. AP17-4 shows no binding up to 28 µg/mL (K_d > {ug(A17, "lo"):.0f} µg/mL).'),
 ('Differences that remain', 'Gain was set by "Optimal" on every plate (176 to 189), so it is not identical. Beier was run with 10 nM aptamer (the others 5 nM). The aptamer concentration of the AP4-11 and AP17-4 19 Nov plates is assumed. The fluorescein check reads outside 20 ± 5 mP at the common G on several plates (Summary G). Buffers differ between aptamers. The 26 Nov pre-test file lists a different plate definition (GRE96ft) and no lid compared with all other runs, which should be checked against what was actually used; it has only 2 wells at 70 µg/mL, and its fluorescein wells scatter widely (3 to 35 mP): its K_d is an order of magnitude only. These are listed so that nobody over-reads small differences.'),
 ('Sheets', 'Summary: table and class of every plate. Charts: curves and K_d chart. Means, Curves: numbers behind the charts. Fit: model and parameters of every plate (editable; refit with Solver). Settings: common G and the plate table. Data: every well of every plate with live formulas. Sensitivity: results at five values of G.'),
 ('Change the 70 µg/mL', 'If the VLP in the 26 Nov wells was 78 µg/mL instead of 70: in sheet Data change column D of the two S wells (G3, G4) and of E4, E5 to 78, and the VLP amount (70) in column A of sheet Means (last row). The shift does not change; only K_d (it scales about with the VLP amount) and the position on the x-axis do.'),
 ('Add a new plate', '1. Copy the rows of a plate in the Data sheet (columns A to F values, the other columns are formulas; fill them down) and give the new rows a new plate name. 2. Add a row in the plate table (Settings rows 13–17) and in Fit (rows 5–9). 3. Widen the ranges ($17, $9, rows of Data) or ask for the builder script (make_comparison_workbook.py).'),
]
for i, (a, b) in enumerate(rows_rd):
    rd.write(2 + i, 1, a, F(bold=True, valign='top', text_wrap=True)); rd.write(2 + i, 2, b, f_w); rd.set_row(2 + i, 18 * (b.count('\n') + 1 + len(b) // 150))
wb.close(); strip_cached_values(sys.argv[1])
import json; json.dump({k: dict(kind=v[0], K=v[1]['K'], lo=v[1]['lo'], hi=v[1]['hi'], base=v[1]['base'], win=v[1]['win'], sse=v[1]['sse']) for k, v in fits.items() if v[1]}, open('/tmp/fits_ref.json', 'w'))
print('built', N, 'data rows')
