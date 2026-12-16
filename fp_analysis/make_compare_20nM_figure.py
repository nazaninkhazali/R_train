"""Shift above free aptamer vs VLP for all plates run with 20 nM aptamer (common G 1.052).
Reads the *_by_VLP.csv written by fp_plate_analysis.R. No K_d is shown."""
import csv, glob, sys, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = sys.argv[1] if len(sys.argv) > 1 else "results/compare_20nM"
plates = [("Buf-2", "Buf-2_20nM", "#1f3a5f", "o"),
          ("SMV25 full", "SMV25_full", "#c0392b", "s"),
          ("M6-2 full", "M6-2_full", "#2e8b57", "^"),
          ("M6-2 variable", "M6-2_variable", "#8e7cc3", "v"),
          ("SMV25 variable", "SMV25_variable", "#999999", "D")]
fig, ax = plt.subplots(figsize=(8, 5.2), dpi=160)
rows = []
for label, key, col, mk in plates:
    f = glob.glob(f"{d}/{key}_*_by_VLP.csv")[0]
    r = sorted(csv.DictReader(open(f)), key=lambda x: float(x["VLP_ug_mL"]))
    x = [float(a["VLP_ug_mL"]) for a in r]; y = [float(a["shift"]) for a in r]; e = [float(a["SD"]) for a in r]
    ax.errorbar(x, y, yerr=e, color=col, marker=mk, ms=5, lw=1.2, capsize=2, label=label)
    top = {a: b for a, b in zip(x, y)}
    rows.append((label, top[14.0], top[28.0]))
ax.axhline(0, color="k", lw=0.6)
ax.set_xscale("log"); ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 28]); ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "28"])
ax.set_xlabel("VLP (µg/mL)"); ax.set_ylabel("Shift above own free aptamer (mP)")
ax.set_title("Binding at 20 nM aptamer: shift vs VLP (G 1.052, mean ± SD of 3 wells)", fontsize=10)
ax.legend(frameon=False, fontsize=9); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(f"{d}/compare_20nM_shift.png")
print("label, shift at 14, shift at 28")
for r in rows: print(f"{r[0]:15s} {r[1]:7.1f} {r[2]:7.1f}")
