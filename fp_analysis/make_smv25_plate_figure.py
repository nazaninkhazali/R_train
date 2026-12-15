#!/usr/bin/env python3
"""SMV25 full length, 14 Dec 2026 plate (Buf-2 map): mP vs VLP with the common pipeline (G 1.062, pooled VLP-only blank).
usage: python3 make_smv25_plate_figure.py OUT.png"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import compare_runs_core as C
P = dict(file='5f0dd456-Method_smv_full_and_full_series_20261214_195116.xlsx', apt_nM=5)
wl = C.load(P); C.process(wl, 1.062); d = C.descr(wl)
lev = sorted({w['conc'] for w in wl if w['role'] == 'S'})
fig, ax = plt.subplots(figsize=(9, 5), dpi=200)
ax.axhspan(d['free'] - 2 * d['free_sd'], d['free'] + 2 * d['free_sd'], color='#9AA5AB', alpha=.35, lw=0, label=f"free aptamer {d['free']:.0f} ± 2 SD (noise zone)")
x = np.arange(len(lev))
for i, c in enumerate(lev):
    v = [w['mP'] for w in wl if w['role'] == 'S' and w['conc'] == c]
    ax.scatter([i] * len(v), v, s=26, color='#1F4E79', alpha=.55, zorder=3)
ax.plot(x, [d['mean'][c] for c in lev], '-o', color='#C0392B', lw=2, ms=6, zorder=4, label='mean of 3 wells')
ax.set_xticks(x); ax.set_xticklabels([f'{c:g}' for c in lev], rotation=45); ax.set_xlabel('VLP (µg/mL)')
ax.set_ylabel('mP (G 1.062, VLP-only blank subtracted)'); ax.set_title(f"SMV25 full length, 14 Dec: shift at 14 + 28 µg/mL = +{d['shift']:.0f} ± {d['se']:.0f} mP")
ax.legend(frameon=False, loc='upper left'); ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig(sys.argv[1])
