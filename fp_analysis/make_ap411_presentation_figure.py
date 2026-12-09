"""Presentation figure: AP4-11 binding vs VLP amount, all AP4-11 measurements on one scale (shift above the free aptamer of the same plate/buffer).
usage: python3 make_ap411_presentation_figure.py OUT.png   (reads the raw Tecan files; one common G and matched/pooled VLP-only blank, as in FP_comparison_all_plates.xlsx)"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from compare_runs_core import *
G = 1.062; WIN = 223.1
def mp(p, q, cells, bp, bq):
    return np.array([1000 * (G * (p[x] - bp) - (q[x] - bq)) / (G * (p[x] - bp) + (q[x] - bq)) for x in cells])
def shift(s, f):
    sh = s.mean() - f.mean(); se = np.sqrt(s.var(ddof=1) / len(s) + f.var(ddof=1) / len(f)) if len(s) > 1 else np.nan
    return sh, se
free_groups = []; rows = []   # rows: (experiment, vlp, shift, se)
# --- full series 19 Nov (same pipeline as the workbook: pooled VLP-only blank, 25 % outlier flag)
P = [x for x in PLATES if x['id'] == 'AP4-11 19 Nov'][0]; wl = load(P); process(wl, G)
fr = np.array([w['mP'] for w in wl if w['role'] == 'A' and w['use']]); free_groups.append(fr)
for c in sorted({w['conc'] for w in wl if w['role'] == 'S'}):
    s = np.array([w['mP'] for w in wl if w['role'] == 'S' and w['conc'] == c and w['use']]); sh, se = shift(s, fr); rows.append(('19 Nov series', c, sh, se))
# --- set-up tests (matched VLP-only blank on each plate)
def plate(f): return read_raw(UP + f)
def grp(exp, vlp, p, q, sw, fw, bl, label):
    bp = np.mean([p[x] for x in bl]); bq = np.mean([q[x] for x in bl]); s = mp(p, q, sw, bp, bq); f = mp(p, q, fw, bp, bq)
    free_groups.append(f); sh, se = shift(s, f); rows.append((exp, vlp, sh, se, label))
p, q = plate('bb5ebb33-Method_set_up_AP4-11_20261123_135822.xlsx')
for apt, c0 in ((5, 0), (10, 3), (20, 6)): grp('23 Nov test', 4, p, q, [(4, c) for c in range(c0, c0 + 3)], [(5, c) for c in range(c0, c0 + 3)], [(4, 9), (4, 10)], f'{apt} nM')
p, q = plate('04cbdb58-Method_set_up_AP_and_SMV_20261123_201242.xlsx')
for b, c0 in ((1, 0), (2, 3), (3, 6)): grp('23 Nov pm test', 2, p, q, [(4, c) for c in range(c0, c0 + 3)], [(5, c) for c in range(c0, c0 + 3)], [(6, c) for c in (6, 7, 8)], f'buffer {b}')
p, q = plate('256c8490-Method_set_up_AP4-11_and_SMV_second_time_20261124_172709.xlsx')
for b, c0 in ((1, 0), (2, 3), (3, 6)): grp('24 Nov test', 28, p, q, [(0, c) for c in range(c0, c0 + 3)], [(1, c) for c in range(c0, c0 + 3)], [(3, c) for c in (6, 7, 8)], f'buffer {b}')
# --- 26 Nov, 70 ug/mL
p, q = plate('61e21a59-Method_set_up_beier_and_ap4-11_20261126_170604.xlsx')
bp = np.median([p[(4, c)] for c in range(5)]); bq = np.median([q[(4, c)] for c in range(5)])
s70 = mp(p, q, [(6, 2), (6, 3)], bp, bq); f70 = mp(p, q, [(5, 3), (5, 4), (5, 5)], bp, bq); free_groups.append(f70); sh70, se70 = shift(s70, f70)
# noise band: pooled SD of free-aptamer wells over all AP4-11 groups
df = sum(len(g) - 1 for g in free_groups); sd_pool = np.sqrt(sum(g.var(ddof=1) * (len(g) - 1) for g in free_groups) / df); band = 2 * sd_pool
print('pooled SD of free wells', round(sd_pool, 1), 'band', round(band, 1), '| 70 ug/mL shift', round(sh70, 1), round(se70, 1))
for r in rows: print(r)

INK, MUTE, GRID = '#222222', '#6B6B6B', '#E6E6E6'
BLUE, ORANGE, GREY = '#0072B2', '#D55E00', '#8A8A8A'
fig = plt.figure(figsize=(12.8, 7.2), dpi=150)
gs = fig.add_gridspec(1, 2, width_ratios=[1.9, 1], left=0.07, right=0.97, top=0.80, bottom=0.17, wspace=0.16)
ax = fig.add_subplot(gs[0]); bx = fig.add_subplot(gs[1])
# left panel
ax.axhspan(-band, band, color='#EDEDED', zorder=0)
ax.axhline(0, color='#999999', lw=1, zorder=1)
ax.text(0.14, band - 1.5, 'noise zone (±2 SD of free aptamer)', fontsize=8.5, color=MUTE, va='top')
xs = np.logspace(-1, np.log10(120), 200); Kug = 480.0
ax.plot(xs, WIN * xs / (xs + Kug), ls=(0, (4, 3)), color=ORANGE, lw=1.4, alpha=.75, zorder=2)
ax.text(38, -1.5, 'illustrative curve,\nK$_d$ ≈ 480 µg/mL\n(from the 70 µg/mL point)', fontsize=8.3, color=ORANGE, va='top', ha='left')
a = [r for r in rows if r[0] == '19 Nov series']
ax.errorbar([r[1] for r in a], [r[2] for r in a], yerr=[r[3] for r in a], fmt='o', ms=6.5, color=BLUE, mec='white', mew=1.2, ecolor=BLUE, elinewidth=1, capsize=2.5, zorder=4)
mk = {'23 Nov test': 's', '23 Nov pm test': '^', '24 Nov test': 'D'}
for e, m in mk.items():
    b = [r for r in rows if r[0] == e]; jit = [0.93, 1.0, 1.08]
    ax.errorbar([r[1] * j for r, j in zip(b, jit)], [r[2] for r in b], yerr=[r[3] for r in b], fmt=m, ms=6.5, color=GREY, mec='white', mew=1.1, ecolor=GREY, elinewidth=1, capsize=2.5, zorder=3)
ax.errorbar([70], [sh70], yerr=[se70], fmt='D', ms=13, color=ORANGE, mec='white', mew=1.8, ecolor=ORANGE, elinewidth=2, capsize=5, zorder=6)
ax.annotate(f'70 µg/mL\n+{sh70:.0f} ± {se70:.0f} mP', (70, sh70), xytext=(-8, 20), textcoords='offset points', ha='right', fontsize=11.5, fontweight='bold', color=ORANGE, arrowprops=dict(arrowstyle='-', color=ORANGE, lw=1))
ax.set_xscale('log'); ax.set_xlim(0.12, 130); ax.set_ylim(-20, 46)
ax.set_xticks([0.2, 1, 5, 10, 28, 70, 100]); ax.set_xticklabels(['0.2', '1', '5', '10', '28', '70', '100'])
ax.minorticks_off(); ax.grid(axis='y', color=GRID, lw=.8); ax.set_axisbelow(True)
ax.set_xlabel('VLP concentration (µg/mL, GII.4)   ·   1 µg/mL ≈ 17 nM VP1', fontsize=10, color=INK)
ax.set_ylabel('Polarization shift above free AP4-11 (mP)', fontsize=10, color=INK)
ax.set_title('Shift of 5 nM FAM-AP4-11 as VLP increases', fontsize=11.5, color=INK, loc='left', pad=8)
leg = [Line2D([], [], marker='o', ls='', color=BLUE, mec='white', ms=8, label='full titration, 19 Nov (3 wells per point)'),
       Line2D([], [], marker='s', ls='', color=GREY, mec='white', ms=8, label='set-up tests, 23–24 Nov (other buffers or aptamer amounts, 3 wells each)'),
       Line2D([], [], marker='D', ls='', color=ORANGE, mec='white', ms=9, label='separate experiment, 26 Nov: 70 µg/mL (2 wells)')]
ax.legend(handles=leg, loc='upper left', fontsize=8.3, frameon=False, bbox_to_anchor=(0.0, 1.0))
for s in ('top', 'right'): ax.spines[s].set_visible(False)
for s in ('left', 'bottom'): ax.spines[s].set_color('#999999')
ax.tick_params(colors=MUTE, labelsize=9)
# right panel: the wells at 70 ug/mL
for i, (lab, y, col) in enumerate((('AP4-11\nalone', f70, GREY), ('AP4-11 +\n70 µg/mL VLP', s70, ORANGE))):
    xo = np.linspace(-0.08, 0.08, len(y)) if len(y) > 1 else [0]
    bx.scatter(i + np.array(xo), y, s=95, color=col, edgecolor='white', linewidth=1.6, zorder=3)
    bx.plot([i + .18, i + .34], [y.mean()] * 2, color=INK, lw=2.2)
    bx.errorbar(i + .26, y.mean(), yerr=y.std(ddof=1), fmt='none', ecolor=INK, elinewidth=1.2, capsize=4)
    bx.annotate(f'{y.mean():.0f} mP', (i + .36, y.mean()), xytext=(3, 0), textcoords='offset points', va='center', fontsize=10, color=INK)
bx.annotate('', xy=(0.80, s70.mean()), xytext=(0.80, f70.mean()), arrowprops=dict(arrowstyle='->', color=INK, lw=1.3))
bx.text(0.74, (s70.mean() + f70.mean()) / 2, f'+{sh70:.0f} mP', ha='right', va='center', fontsize=11.5, fontweight='bold', color=INK)
bx.set_xticks([0, 1]); bx.set_xticklabels(['AP4-11\nalone\n(3 wells)', 'AP4-11 +\n70 µg/mL VLP\n(2 wells)'], fontsize=9.5, color=INK)
bx.set_xlim(-0.45, 1.65); bx.set_ylim(0, 100); bx.set_ylabel('Polarization (mP)', fontsize=10, color=INK)
bx.grid(axis='y', color=GRID, lw=.8); bx.set_axisbelow(True)
bx.set_title('Individual wells at 70 µg/mL', fontsize=11.5, color=INK, loc='left', pad=8)
for s in ('top', 'right'): bx.spines[s].set_visible(False)
for s in ('left', 'bottom'): bx.spines[s].set_color('#999999')
bx.tick_params(colors=MUTE, labelsize=9)
fig.text(0.07, 0.935, 'AP4-11 binds GII.4 VLPs only weakly: a clear shift appears at 70 µg/mL', fontsize=17, fontweight='bold', color=INK)
fig.text(0.07, 0.885, f'Up to 28 µg/mL the shifts stay mostly inside the noise zone; at 70 µg/mL it rises to +{sh70:.0f} ± {se70:.0f} mP, about {sh70/se70:.0f} standard errors above the free aptamer.', fontsize=10.5, color=MUTE)
fig.text(0.07, 0.02, 'Every point = mean ± SE of replicate wells minus the free aptamer measured on the same plate (same buffer). Same G (1.062) and blank-subtracted raw intensities for every plate.\nThe set-up tests are single, noisy runs (3 wells, different buffers); the 70 µg/mL experiment is a single pre-test\n(its method file lists plate GRE96ft and no lid, unlike the other runs) and needs repeating. Curve = weak-binding illustration with an assumed 223 mP window, not a fit.', fontsize=7.8, color=MUTE, va='bottom')
fig.savefig(sys.argv[1], facecolor='white')
