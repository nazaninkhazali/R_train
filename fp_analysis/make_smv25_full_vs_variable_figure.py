#!/usr/bin/env python3
"""SMV25 full length vs variable region, 14 Dec 2026 (Buf-2 map, common pipeline: G 1.062, pooled VLP-only blank).
usage: python3 make_smv25_full_vs_variable_figure.py OUT.png"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import compare_runs_core as C
FILES = [('SMV25 full length (~80 nt)', '5f0dd456-Method_smv_full_and_full_series_20261214_195116.xlsx', '#C0392B'),
         ('SMV25 variable region', '5d75f51e-Method_set_up_smv_variable_full_series_20261214_215648.xlsx', '#1F4E79')]
fig, axs = plt.subplots(1, 2, figsize=(11, 4.6), dpi=200, sharey=False)
for ax, (name, f, col) in zip(axs, FILES):
    wl = C.load(dict(file=f)); C.process(wl, 1.062); d = C.descr(wl); lev = sorted({w['conc'] for w in wl if w['role'] == 'S'})
    ax.axhspan(d['free'] - 2 * d['free_sd'], d['free'] + 2 * d['free_sd'], color='#9AA5AB', alpha=.35, lw=0)
    for i, c in enumerate(lev):
        v = [w['mP'] for w in wl if w['role'] == 'S' and w['conc'] == c]; ax.scatter([i] * len(v), v, s=22, color=col, alpha=.45, zorder=3)
    ax.plot(range(len(lev)), [d['mean'][c] for c in lev], '-o', color=col, lw=2, ms=5, zorder=4)
    ax.set_xticks(range(len(lev))); ax.set_xticklabels([f'{c:g}' for c in lev], rotation=45); ax.set_xlabel('VLP (µg/mL)')
    ax.set_title(f"{name}\nshift at 14 + 28 µg/mL = {d['shift']:+.0f} ± {d['se']:.0f} mP", fontsize=10); ax.set_ylim(50, 140)
    ax.spines[['top', 'right']].set_visible(False)
axs[0].set_ylabel('mP (G 1.062, VLP-only blank subtracted)')
fig.text(.5, .005, 'Grey band: free aptamer ± 2 SD (noise zone). Dots: single wells; line: mean of 3.', ha='center', fontsize=8, color='#5A6B73')
fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(sys.argv[1])
