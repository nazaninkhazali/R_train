"""Dot chart: AP4-11 alone vs AP4-11 + 70 ug/mL VLP (26 Nov pre-test), same pipeline as the comparison workbook.
usage: python3 make_ap411_70_dot_chart.py OUT.png"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from compare_runs_core import *
p, q = read_raw(UP + '61e21a59-Method_set_up_beier_and_ap4-11_20261126_170604.xlsx')
def mk(r, c, role, conc): return dict(well=f'{LET[r]}{c+1}', r=r, c=c, role=role, conc=conc, par=p[(r, c)], perp=q[(r, c)])
W = [mk(4, c, 'B', None) for c in range(5)] + [mk(6, c, 'S', 70.0) for c in (2, 3)] + [mk(5, c, 'A', 0.0) for c in (3, 4, 5)] \
    + [mk(6, c, 'F', None) for c in (6, 7, 8)] + [mk(6, c, 'FB', None) for c in (9, 10, 11)]
process(W, 1.062)
grp = [('AP4-11 alone\n(5 nM, wells F4–F6)', [w for w in W if w['role'] == 'A'], '#7F7F7F'),
       ('AP4-11 + 70 µg/mL VLP\n(5 nM, wells G3–G4)', [w for w in W if w['role'] == 'S'], '#D55E00')]
INK, MUTE = '#222222', '#666666'
fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=200)
off = {3: [-0.07, 0, 0.07], 2: [-0.06, 0.06]}
means = []
for i, (lab, ws, col) in enumerate(grp):
    y = np.array([w['mP'] for w in ws]); m = y.mean(); sd = y.std(ddof=1); means.append((m, sd, len(y)))
    xs = [i + o for o in off[len(y)]]
    ax.errorbar(i + 0.22, m, yerr=sd, fmt='none', ecolor=INK, elinewidth=1.2, capsize=5)
    ax.plot([i + 0.14, i + 0.30], [m, m], color=INK, lw=2)
    ax.scatter(xs, y, s=70, color=col, edgecolor='white', linewidth=1.5, zorder=3)
    for x, w, v in zip(xs, ws, y):
        ax.annotate(w['well'], (x, v), xytext=(0, -13), textcoords='offset points', ha='center', va='center', fontsize=7.5, color=MUTE)
    ax.annotate(f'{m:.1f} ± {sd:.1f} mP\n(n = {len(y)})', (i + 0.31, m), xytext=(4, 0), textcoords='offset points', va='center', fontsize=9, color=INK)
sh = means[1][0] - means[0][0]; se = np.sqrt(means[1][1] ** 2 / means[1][2] + means[0][1] ** 2 / means[0][2])
ax.annotate('', xy=(0.80, means[1][0]), xytext=(0.80, means[0][0]), arrowprops=dict(arrowstyle='->', color=INK, lw=1.2))
ax.text(0.83, means[0][0] + 4, f'shift\n+{sh:.1f} ± {se:.1f} mP', fontsize=9.5, color=INK, va='bottom', fontweight='bold')
ax.set_xticks([0, 1]); ax.set_xticklabels([g[0] for g in grp], fontsize=9, color=INK); ax.set_xlim(-0.45, 1.75)
ax.set_ylim(0, 110); ax.set_ylabel('Polarization (mP), G = 1.062, blank subtracted', fontsize=9, color=INK)
ax.grid(axis='y', color='#E6E6E6', lw=0.8); ax.set_axisbelow(True)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
for s in ('left', 'bottom'): ax.spines[s].set_color('#999999')
ax.tick_params(colors=MUTE, labelsize=8.5)
ax.set_title('AP4-11 with and without 70 µg/mL GII.4 VLP (26 Nov pre-test)', fontsize=11, color=INK, loc='left', pad=12)
fig.text(0.01, 0.005, 'Dots = single wells; bar = mean ± SD; shift ± SE. Method file: plate GRE96ft, no lid, gain Optimal 182; mP recalculated from raw counts\nwith the common G and the pooled VLP-only blank (E1–E5), as in FP_comparison_all_plates.xlsx.', fontsize=6.6, color=MUTE)
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(sys.argv[1], facecolor='white')
print([(w['well'], round(w['mP'], 1)) for g in grp for w in g[1]], round(sh, 1), round(se, 1))
