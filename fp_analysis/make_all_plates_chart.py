#!/usr/bin/env python3
"""One chart for every plate run so far: shift above each plate's own free aptamer vs VLP.

Sources (nothing is re-fitted, no K_d is shown):
  - results/comparison/FP_comparison_all_plates.xlsx, sheet Means  (Nov/1 Dec plates, common G 1.06)
  - results/compare_20nM/*_by_VLP.csv                              (14-16 Dec plates, 20 nM, G 1.052)
  - results/Beier_pH/*_summary.csv                                 (16 Dec pH plate, one VLP amount)
Shift is insensitive to G, so the two G values do not matter.
Run from fp_analysis/:  python3 make_all_plates_chart.py
"""
import csv, glob
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# categorical slots 1-6 of the reference palette (light mode, validated)
COL = {"Buf-2": "#257de0", "SMV25": "#f47230", "M6-2": "#00b894",
       "Beier": "#f2a600", "AP4-11": "#ee7fac", "AP17-4": "#008a17"}
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
LS = {5: (0, (4, 2)), 10: (0, (1, 1.5)), 20: "-"}          # line style = aptamer nM

series = []   # dict(label, apt, nM, hollow, x, y, e)

# ---- Nov / 1 Dec plates from the comparison workbook (sheet Means) ----
wb = openpyxl.load_workbook("results/comparison/FP_comparison_all_plates.xlsx", data_only=True)
ws = wb["Means"]
hdr = None
rows = []
for r in ws.iter_rows(values_only=True):
    if r[0] == "VLP (µg/mL)":
        hdr = r
    elif hdr and isinstance(r[0], (int, float)):
        rows.append(r)
def col(name, field):
    return hdr.index(f"{name}: {field}")
for name, apt, nM, lab in [("Buf-2 16 Nov", "Buf-2", 5, "Buf-2, 5 nM (16 Nov)"),
                           ("AP4-11 19 Nov", "AP4-11", 5, "AP4-11, 5 nM (19 Nov)"),
                           ("AP17-4 19 Nov", "AP17-4", 5, "AP17-4, 5 nM (19 Nov)"),
                           ("Beier 1 Dec", "Beier", 10, "Beier, 10 nM (1 Dec)")]:
    ci, cs, ce = col(name, "shift from free (mP)"), None, col(name, "SD")
    x, y, e = [], [], []
    for r in rows:
        if r[0] > 0 and r[ci] is not None and r[0] <= 28:
            x.append(r[0]); y.append(r[ci]); e.append(r[ce])
    series.append(dict(label=lab, apt=apt, nM=nM, hollow=False, x=x, y=y, e=e))
# AP4-11 26 Nov: one VLP amount (70 ug/mL), 2 wells, shift +-SE
ap70 = [r for r in rows if r[0] == 70][0]
c70 = col("AP4-11 26 Nov, 70 µg/mL", "shift from free (mP)")
sd70 = col("AP4-11 26 Nov, 70 µg/mL", "SD")
point70 = (70.0, ap70[c70], ap70[sd70])

# ---- 14-16 Dec plates (20 nM) ----
for key, apt, hollow, lab in [("Buf-2_20nM", "Buf-2", False, "Buf-2, 20 nM (16 Dec)"),
                              ("SMV25_full", "SMV25", False, "SMV25 full, 20 nM (14 Dec)"),
                              ("SMV25_variable", "SMV25", True, "SMV25 variable, 20 nM (14 Dec)"),
                              ("M6-2_full", "M6-2", False, "M6-2 full, 20 nM (15 Dec)"),
                              ("M6-2_variable", "M6-2", True, "M6-2 variable, 20 nM (15 Dec)")]:
    f = glob.glob(f"results/compare_20nM/{key}_*_by_VLP.csv")[0]
    d = sorted(csv.DictReader(open(f)), key=lambda r: float(r["VLP_ug_mL"]))
    series.append(dict(label=lab, apt=apt, nM=20, hollow=hollow,
                       x=[float(r["VLP_ug_mL"]) for r in d],
                       y=[float(r["shift"]) for r in d],
                       e=[float(r["SD"]) for r in d]))

# ---- 18 Dec complementary test: the same four aptamers with 70 ug/mL VLP (20 nM) -> extend the curves
hi = {r["aptamer"]: r for r in csv.DictReader(open("results/High_VLP_70/high_VLP_summary.csv"))}
name_map = {"SMV25 full, 20 nM (14 Dec)": "SMV25 full", "SMV25 variable, 20 nM (14 Dec)": "SMV25 variable",
            "M6-2 full, 20 nM (15 Dec)": "M6-2 full", "M6-2 variable, 20 nM (15 Dec)": "M6-2 variable"}
for s_ in series:
    if s_["label"] in name_map:
        r = hi[name_map[s_["label"]]]
        s_["x"].append(70.0); s_["y"].append(float(r["shift"])); s_["e"].append(float(r["with_VLP_SD"]))

# ---- 18 Dec "AP and Buf-2" plate: Buf-2 20 nM at 56 and 70 ug/mL (extends the curve), AP4-11 / AP17-4 20 nM at 70 ug/mL
ap2 = {r["aptamer"]: r for r in csv.DictReader(open("results/High_VLP_AP_Buf2/high_VLP_summary.csv"))}
for s_ in series:
    if s_["label"] == "Buf-2, 20 nM (16 Dec)":
        for key, xv in (("Buf-2 + 56", 56.0), ("Buf-2 + 70", 70.0)):
            s_["x"].append(xv); s_["y"].append(float(ap2[key]["shift"])); s_["e"].append(float(ap2[key]["with_VLP_SD"]))
single20 = [("AP4-11", "AP4-11 + 70", "AP4-11, 20 nM, one VLP amount (18 Dec)"),
            ("AP17-4", "AP17-4 + 70", "AP17-4, 20 nM, one VLP amount (18 Dec)")]

# ---- Beier pH plate (one VLP amount, 5.5 ug/mL, 20 nM) ----
ph = list(csv.DictReader(open(glob.glob("results/Beier_pH/*_summary.csv")[0])))

# ---- draw: top = full range, bottom = zoom on the weak binders (same data) ----
fig, (ax, az) = plt.subplots(2, 1, figsize=(11.5, 8.6), dpi=200, sharex=True,
                             gridspec_kw={"height_ratios": [2.1, 1.5], "hspace": 0.07})
fig.patch.set_facecolor("white")
order = sorted(series, key=lambda s: -max(s["y"]))
xs = {"6": 4.9, "6.5": 5.3, "7": 5.7, "7.5": 6.1}
legend = []
for a in (ax, az):
    a.set_facecolor("white"); a.axhline(0, color=INK, lw=0.8, zorder=1)
    for s in order:
        c = COL[s["apt"]]
        a.errorbar(s["x"], s["y"], yerr=s["e"], color=c, lw=2, ls=LS[s["nM"]], marker="o", ms=6.5,
                   mfc="white" if s["hollow"] else c, mec=c, mew=1.6, ecolor=c, elinewidth=1,
                   capsize=2, alpha=0.95, zorder=3)
    a.errorbar([point70[0]], [point70[1]], yerr=[point70[2]], color=COL["AP4-11"], marker="s", ms=8,
               mfc=COL["AP4-11"], mec="white", capsize=2, zorder=4, ls="none")
    for apt_, key_, _lab in single20:
        a.errorbar([70.0 * (1.06 if apt_ == "AP17-4" else 1.0)], [float(ap2[key_]["shift"])], yerr=[float(ap2[key_]["shift_SE"])], color=COL[apt_], marker="^", ms=8,
                   mfc=COL[apt_], mec="white", capsize=2, zorder=4, ls="none")
    for r in ph:
        a.errorbar([xs[r["pH"]]], [float(r["shift"])], yerr=[float(r["shift_SE"])], color=COL["Beier"], marker="D",
                   ms=7, mfc="white", mec=COL["Beier"], mew=1.6, capsize=2, ls="none", zorder=4)
    a.yaxis.grid(True, color=GRID, lw=0.8); a.set_axisbelow(True)
    a.tick_params(axis="y", colors=MUTED)
    for sp in ("top", "right"): a.spines[sp].set_visible(False)
    for sp in ("left", "bottom"): a.spines[sp].set_color("#bbbbbb")
for s in order:
    c = COL[s["apt"]]
    legend.append(Line2D([0], [0], color=c, lw=2, ls=LS[s["nM"]], marker="o", ms=6.5,
                         mfc="white" if s["hollow"] else c, mec=c, mew=1.6, label=s["label"]))
legend.append(Line2D([0], [0], color=COL["AP4-11"], marker="s", ms=8, ls="none",
                     label="AP4-11, 5 nM, one VLP amount (26 Nov)"))
for apt_, key_, lab_ in single20:
    legend.append(Line2D([0], [0], color=COL[apt_], marker="^", ms=8, ls="none", label=lab_))
legend.append(Line2D([0], [0], color=COL["Beier"], marker="D", ms=7, mfc="white", mew=1.6, ls="none",
                     label="Beier, 20 nM, 5.5 µg/mL, pH 6 / 6.5 / 7 / 7.5\n(16 Dec, left to right)"))
vlps = [0.2, 0.4, 0.8, 1.7, 2.3, 3, 3.5, 4.5, 5.5, 7, 14, 28, 70]
ax.set_xscale("log"); ax.set_xlim(0.16, 95); ax.minorticks_off()
az.set_xticks(vlps); az.set_xticklabels([str(v) for v in vlps], fontsize=8, color=MUTED)
az.set_ylim(-32, 62); ax.set_ylim(-35, 215)
az.set_xlabel("VLP (µg/mL)", color=INK)
fig.text(0.015, 0.5, "Shift above the plate's own free aptamer (mP)", rotation=90, va="center", color=INK)
az.text(90, -29, "Zoom on the weak binders (same data)", fontsize=9, color=MUTED, va="bottom", ha="right")
ax.set_title("All plates so far: shift above free aptamer vs VLP", loc="left", fontsize=13, color=INK, pad=12)
ax.legend(handles=legend, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8.5,
          labelcolor=INK, handlelength=3.2)
fig.text(0.012, 0.008,
         "Colour = aptamer. Dashed = 5 nM aptamer, dotted = 10 nM, solid = 20 nM. Hollow markers = variable region only.\n"
         "Bars = SD of the replicate wells (26 Nov point: SD of 2 wells; pH diamonds: SE of the shift). The 56 and 70 µg/mL points are the 18 Dec tests (single-VLP points: SE).\n"
         "Each plate is measured from its own free aptamer; G does not change shifts. Plates are not strictly equal: aptamer concentration, gain, temperature and lid differ.\n"
         "No K_d shown: most curves do not reach a plateau, and Buf-2 at 5 nM and 20 nM disagree.",
         fontsize=7.5, color=MUTED, va="bottom")
fig.subplots_adjust(left=0.08, right=0.70, top=0.94, bottom=0.14)
out = "results/comparison/All_plates_shift_vs_VLP.png"
fig.savefig(out)
print("saved", out)
