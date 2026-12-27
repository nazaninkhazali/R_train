"""Three figures for the aptamer-concentration rationale.

  Conc_1_control.png   AP4-11 / AP17-4 measured at 5 and 20 nM: shift unchanged, precision improved.
  Conc_2_buf2.png      Buf-2 at 5 and 20 nM: the 5 nM curve plateaus, the 20 nM curve does not.
  Conc_3_cost.png      SMV25 full length against the two detection floors.

Run:  python3 make_concentration_figures.py
"""
import csv, glob, collections, statistics as st
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import openpyxl

HERE = "/home/user/R_train/fp_analysis"
OUT  = f"{HERE}/results/concentration"
G, WINDOW = 1.052, 223.12
C_BUF, C_SMV, C_AP4, C_AP17 = "#257de0", "#f47230", "#ee7fac", "#008a17"
C_GREY, C_INK, C_SOFT = "#8a93a0", "#14181e", "#dce1e8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.edgecolor": "#b9c0ca", "axes.labelcolor": C_INK,
                     "xtick.color": C_INK, "ytick.color": C_INK,
                     "axes.spines.top": False, "axes.spines.right": False})

# ---------------------------------------------------------------- 5 nM plates
def mp(p, q): return 1000 * (G * p - q) / (G * p + q)

ws = openpyxl.load_workbook(f"{HERE}/results/comparison/FP_comparison_all_plates.xlsx",
                            data_only=True)["Data"]
raw = collections.defaultdict(list)
for r in ws.iter_rows(min_row=2, values_only=True):
    if r[0]: raw[r[0]].append(r)

def plate5(name):
    """Return (free mean, {VLP: [mP, ...]}) for a 5 nM plate, recomputed at the common G."""
    d = raw[name]
    bp = st.median([r[4] for r in d if r[2] == "B"])
    bq = st.median([r[5] for r in d if r[2] == "B"])
    free = [mp(r[4] - bp, r[5] - bq) for r in d if r[2] == "A"]
    g = collections.defaultdict(list)
    for r in d:
        if r[2] == "S": g[r[3]].append(mp(r[4] - bp, r[5] - bq))
    return st.mean(free), g

# ---------------------------------------------------------------- 20 nM plates
def series20(key):
    f = glob.glob(f"{HERE}/results/compare_20nM/{key}_*_by_VLP.csv")[0]
    rows = list(csv.DictReader(open(f)))
    return {float(r["VLP_ug_mL"]): (float(r["shift"]), float(r["SD"])) for r in rows}

def wells20(key):
    f = glob.glob(f"{HERE}/results/compare_20nM/{key}_*_wells.csv")[0]
    return [r for r in csv.DictReader(open(f))]

hi_ap = {r["aptamer"]: (float(r["shift"]), float(r["shift_SE"]))
         for r in csv.DictReader(open(f"{HERE}/results/High_VLP_AP_Buf2/high_VLP_summary.csv"))}

# =================================================================== FIGURE 1
def figure_control():
    """Full 5 nM and 20 nM series for the two aptamers measured at both concentrations."""
    specs = [("AP4-11", "AP4-11 19 Nov", "AP4-11_20nM", C_AP4),
             ("AP17-4", "AP17-4 19 Nov", "AP17-4_20nM", C_AP17)]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.5), sharey=True)
    sd5, sd20 = [], []
    for ax, (nice, p5, k20, col) in zip(axes, specs):
        free, g = plate5(p5)
        v5 = sorted(g)
        s5 = [st.mean(g[v]) - free for v in v5]
        d5 = [st.stdev(g[v]) for v in v5]
        tw = series20(k20)
        v20 = sorted(tw); s20 = [tw[v][0] for v in v20]; d20 = [tw[v][1] for v in v20]
        m5, m20 = st.median(d5), st.median(d20)
        sd5.append(m5); sd20.append(m20)

        ax.axhspan(-2 * m5, 2 * m5, color="#f2a600", alpha=.13, zorder=0)
        ax.axhspan(-2 * m20, 2 * m20, color=col, alpha=.17, zorder=0)
        ax.axhline(0, color=C_SOFT, lw=1, zorder=1)
        ax.errorbar(v5, s5, yerr=d5, fmt="o", ms=6, color="white", mec=C_GREY, mew=1.5,
                    lw=0, elinewidth=1, ecolor=C_GREY, capsize=2.5, zorder=3,
                    label="5 nM aptamer (19 Nov)")
        ax.errorbar(v20, s20, yerr=d20, fmt="o", ms=6, color=col, mec="white", mew=1.1,
                    lw=0, elinewidth=1, ecolor=col, capsize=2.5, zorder=4,
                    label="20 nM aptamer (16 Dec)")
        ax.set_xscale("log"); ax.set_xlim(.15, 45); ax.set_ylim(-34, 40)
        ax.set_xticks([.2, .5, 1, 2, 5, 10, 20])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_xlabel("VLP (µg/mL)")
        ax.set_title(nice, fontsize=11, weight="bold", loc="left", color=col)
        ax.text(.985, .045, f"median replicate SD   {m5:.1f} mP at 5 nM  ·  {m20:.1f} mP at 20 nM",
                transform=ax.transAxes, fontsize=8.0, color="#5a6474", ha="right", va="bottom")
        ax.legend(frameon=False, fontsize=8.4, loc="upper left")
    axes[0].set_ylabel("Shift above the free aptamer (mP)")

    fig.suptitle("The two aptamers measured at both concentrations give the same answer — "
                 "with very different precision",
                 fontsize=11.5, weight="bold", x=.012, ha="left", y=.985)
    fig.text(.012, .022,
             "Every point is the shift above that plate's own free aptamer, mean ± SD of 3 wells. Shaded bands "
             "are ± 2 × the median replicate SD of each\nplate: the level below which a shift cannot be called "
             "real. Neither aptamer leaves its band at either concentration, so both read \"no binding\n"
             "detected\" either way. The 5 nM band is 2–4 × wider, and that is the whole difference.",
             fontsize=7.6, color="#5a6474", va="bottom")
    fig.tight_layout(rect=[0, .13, 1, .95])
    fig.savefig(f"{OUT}/Conc_1_control.png", dpi=200)
    plt.close(fig)
    return sd5, sd20

# =================================================================== FIGURE 2
def figure_buf2():
    free5, g5 = plate5("Buf-2 16 Nov")
    v5 = sorted(g5)
    sh5 = [st.mean(g5[v]) - free5 for v in v5]
    sd5 = [st.stdev(g5[v]) for v in v5]
    tw = series20("Buf-2_20nM")
    v20 = sorted(tw)
    sh20 = [tw[v][0] for v in v20]; sd20 = [tw[v][1] for v in v20]
    for lab, vlp in (("Buf-2 + 56", 56), ("Buf-2 + 70", 70)):
        s, se = hi_ap[lab]; v20.append(vlp); sh20.append(s); sd20.append(se * 3 ** .5)

    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    xs = np.logspace(np.log10(.15), np.log10(120), 300)
    ax.plot(xs, 223.12 * xs / (2.75 + xs), color=C_BUF, lw=1.6, alpha=.45, zorder=1)
    ax.plot(xs, 275.8 * xs / (34.0 + xs), color=C_INK, lw=1.6, alpha=.45, ls=(0, (5, 2)), zorder=1)
    ax.errorbar(v5, sh5, yerr=sd5, fmt="o", ms=6.5, color=C_BUF, mec="white", mew=1.1,
                lw=0, elinewidth=1, ecolor=C_BUF, capsize=2.5, zorder=3, label="5 nM aptamer")
    ax.errorbar(v20, sh20, yerr=sd20, fmt="s", ms=6, color="white", mec=C_INK, mew=1.5,
                lw=0, elinewidth=1, ecolor=C_INK, capsize=2.5, zorder=3, label="20 nM aptamer")
    ax.set_xscale("log"); ax.set_xlim(.15, 120); ax.set_ylim(-18, 235)
    ax.set_xticks([.2, .5, 1, 2, 5, 10, 20, 50, 100])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("VLP (µg/mL)"); ax.set_ylabel("Shift above the free aptamer (mP)")
    ax.axhline(0, color=C_SOFT, lw=1, zorder=0)

    ax.annotate("", xy=(13.5, 196), xytext=(29, 196),
                arrowprops=dict(arrowstyle="<->", color=C_BUF, lw=1.3))
    ax.text(19, 204, "flat: the plateau is in the data", ha="center", fontsize=8.8,
            color=C_BUF, weight="bold")
    ax.annotate("still rising at the highest\nVLP that can be reached",
                xy=(70, 186), xytext=(23, 108), fontsize=8.8, color=C_INK, weight="bold",
                ha="center", arrowprops=dict(arrowstyle="->", color=C_INK, lw=1.2,
                                             connectionstyle="arc3,rad=-0.25"))
    ax.axvline(2.75, color=C_BUF, lw=1, ls=":", zorder=0)
    ax.axvline(34.0, color=C_INK, lw=1, ls=":", zorder=0)
    ax.text(2.75, -13, "  Kd 2.8", fontsize=8.5, color=C_BUF, weight="bold")
    ax.text(34.0, -13, "  Kd 34", fontsize=8.5, color=C_INK, weight="bold")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.set_title("Buf-2: only the 5 nM curve reaches a plateau",
                 fontsize=12, weight="bold", loc="left", pad=16)
    ax.text(0, 1.012, "A Kd read from a saturating curve is measured; one read from a rising curve is "
            "extrapolated to an asymptote never observed.",
            transform=ax.transAxes, fontsize=8.6, color="#5a6474")
    fig.text(.012, .022,
             "Mean ± SD of 3 wells. Curves are one-site fits: 5 nM with both window and Kd free (window 223 mP); "
             "20 nM with both free (window\n276 mP, so 70 µg/mL reaches only about 68 % of it). The 56 and 70 µg/mL "
             "points come from the complementary plate of 18\nDecember. The two titrations were run a month apart, "
             "so a day-to-day difference between them is not excluded.",
             fontsize=7.6, color="#5a6474", va="bottom")
    fig.tight_layout(rect=[0, .145, 1, 1])
    fig.savefig(f"{OUT}/Conc_2_buf2.png", dpi=200)
    plt.close(fig)

# =================================================================== FIGURE 3
def figure_cost(floor5, floor20):
    tw = series20("SMV25_full")
    v = sorted(tw); sh = [tw[x][0] for x in v]; sd = [tw[x][1] for x in v]
    hi = {r["aptamer"]: float(r["shift"]) for r in
          csv.DictReader(open(f"{HERE}/results/High_VLP_70/high_VLP_summary.csv"))}
    v.append(70); sh.append(hi["SMV25 full"]); sd.append(13.5)

    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    ax.axhspan(-20, floor5,  color="#f2a600", alpha=.13, zorder=0)
    ax.axhspan(-20, floor20, color=C_GREY,    alpha=.22, zorder=0)
    ax.axhline(floor5,  color="#b07c00", lw=1.2, ls="--", zorder=1)
    ax.axhline(floor20, color=C_INK,     lw=1.2, ls="--", zorder=1)
    ax.text(.17, floor5 + 2.2,  f"detection floor at 5 nM  ({floor5:.0f} mP)",
            fontsize=8.8, color="#8a5a10", weight="bold")
    ax.text(.17, floor20 + 2.2, f"detection floor at 20 nM  ({floor20:.0f} mP)",
            fontsize=8.8, color=C_INK, weight="bold")

    for xi, yi, si in zip(v, sh, sd):
        seen = yi > floor20
        ax.errorbar([xi], [yi], yerr=[si], fmt="o", ms=7.5 if seen else 6,
                    color=C_SMV if seen else "white", mec=C_SMV, mew=1.6,
                    lw=0, elinewidth=1, ecolor=C_SMV, capsize=2.5, zorder=3)
    xs = np.logspace(np.log10(.15), np.log10(110), 300)
    ax.plot(xs, 223.12 * xs / (89.1 + xs), color=C_SMV, lw=1.5, alpha=.5, zorder=2)
    ax.set_xscale("log"); ax.set_xlim(.15, 110); ax.set_ylim(-20, 130)
    ax.set_xticks([.2, .5, 1, 2, 5, 10, 20, 50, 100])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("VLP (µg/mL)"); ax.set_ylabel("Shift above the free aptamer (mP)")

    n5  = sum(1 for y in sh if y > floor5)
    n20 = sum(1 for y in sh if y > floor20)
    ax.set_title("What 5 nM would have cost: SMV25 full length",
                 fontsize=12, weight="bold", loc="left", pad=16)
    ax.text(0, 1.012,
            f"At 20 nM, {n20} points clear the floor and define a curve. At 5 nM only {n5} would — "
            "both at the extreme top, with no shape to fit.",
            transform=ax.transAxes, fontsize=8.6, color="#5a6474")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=7.5, color=C_SMV, mec=C_SMV,
                              label="resolved at 20 nM"),
                       Line2D([], [], marker="o", ls="", ms=6, color="white", mec=C_SMV, mew=1.6,
                              label="inside the noise")],
              frameon=False, fontsize=8.8, loc="upper left", bbox_to_anchor=(0, .88))
    fig.text(.012, .022,
             "Measured SMV25 full-length series at 20 nM aptamer, mean ± SD of 3 wells; the curve is the one-site "
             "fit (Kd 89 µg/mL, window held\nat 223 mP). Floors are 2 × the median replicate SD measured on the "
             "plates of each concentration (15.0 mP at 5 nM, 3.5 mP at\n20 nM). The same arithmetic removes M6-2 "
             "full length, a genuine binder, from the result entirely.",
             fontsize=7.6, color="#5a6474", va="bottom")
    fig.tight_layout(rect=[0, .145, 1, 1])
    fig.savefig(f"{OUT}/Conc_3_cost.png", dpi=200)
    plt.close(fig)

sd5, sd20 = figure_control()
figure_buf2()
figure_cost(30.0, 7.0)
print("5 nM median replicate SD :", [round(x, 1) for x in sd5])
print("20 nM median replicate SD:", [round(x, 1) for x in sd20])
print("wrote Conc_1_control.png, Conc_2_buf2.png, Conc_3_cost.png")
