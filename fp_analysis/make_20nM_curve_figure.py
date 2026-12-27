#!/usr/bin/env python3
"""All 20 nM aptamers on one binding-curve figure, in the style of the single-plate charts:
measured means with SD error bars, plus the one-site fit.

Only 20 nM runs are plotted. Beier (10 nM) and the 5 nM AP4-11 / AP17-4 series are excluded.
Run from fp_analysis/:  python3 make_20nM_curve_figure.py
"""
import csv, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

INK, MUTED, GRID, BAND = "#191919", "#666666", "#e3e3e3", "#eef0f3"

# ---- data: the 20 nM titration series, plus the 18 Dec high-VLP points
def series(key):
    f = glob.glob(f"results/compare_20nM/{key}_*_by_VLP.csv")[0]
    rows = sorted(csv.DictReader(open(f)), key=lambda r: float(r["VLP_ug_mL"]))
    return ([float(r["VLP_ug_mL"]) for r in rows],
            [float(r["shift"]) for r in rows],
            [float(r["SD"]) for r in rows])

hi70 = {r["aptamer"]: r for r in csv.DictReader(open("results/High_VLP_70/high_VLP_summary.csv"))}
hiap = {r["aptamer"]: r for r in csv.DictReader(open("results/High_VLP_AP_Buf2/high_VLP_summary.csv"))}

APT = [
    # label,             csv key,          colour,    filled, Kd,    window,  extra high-VLP points
    ("Buf-2",            "Buf-2_20nM",     "#257de0", True,   34.0,  275.8,
     [(56, float(hiap["Buf-2 + 56"]["shift"]), float(hiap["Buf-2 + 56"]["with_VLP_SD"])),
      (70, float(hiap["Buf-2 + 70"]["shift"]), float(hiap["Buf-2 + 70"]["with_VLP_SD"]))]),
    ("SMV25 full",       "SMV25_full",     "#f47230", True,   89.1,  223.12,
     [(70, float(hi70["SMV25 full"]["shift"]), float(hi70["SMV25 full"]["with_VLP_SD"]))]),
    ("M6-2 full",        "M6-2_full",      "#00b894", True,   239.9, 223.12,
     [(70, float(hi70["M6-2 full"]["shift"]), float(hi70["M6-2 full"]["with_VLP_SD"]))]),
    ("SMV25 variable",   "SMV25_variable", "#f47230", False,  731.8, 223.12,
     [(70, float(hi70["SMV25 variable"]["shift"]), float(hi70["SMV25 variable"]["with_VLP_SD"]))]),
    ("M6-2 variable",    "M6-2_variable",  "#00b894", False,  None,  None,
     [(70, float(hi70["M6-2 variable"]["shift"]), float(hi70["M6-2 variable"]["with_VLP_SD"]))]),
]
SINGLE = [("AP4-11", "#ee7fac", float(hiap["AP4-11 + 70"]["shift"]), float(hiap["AP4-11 + 70"]["with_VLP_SD"])),
          ("AP17-4", "#008a17", float(hiap["AP17-4 + 70"]["shift"]), float(hiap["AP17-4 + 70"]["with_VLP_SD"]))]

DATA = []
for lab, key, col, filled, kd, win, extra in APT:
    x, y, e = series(key)
    for ex, ey, ee in extra:
        x.append(ex); y.append(ey); e.append(ee)
    DATA.append(dict(lab=lab, x=np.array(x), y=np.array(y), e=np.array(e),
                     col=col, filled=filled, kd=kd, win=win))

NOISE = 8.6            # 2 x the mean free-aptamer SD across the five 20 nM plates
XMAX  = 110

def draw(ax, zoom=False):
    ax.axhspan(-NOISE, NOISE, color=BAND, zorder=1)
    ax.axhline(0, color="#b9bfc8", lw=1, zorder=2)
    for d in DATA:
        mk = dict(marker="o" if d["filled"] else "^", ms=6.5, mew=1.6,
                  color=d["col"], mfc=d["col"] if d["filled"] else "white", mec=d["col"])
        ax.errorbar(d["x"], d["y"], yerr=d["e"], ls="none", elinewidth=1.1,
                    capsize=2.5, ecolor=d["col"], alpha=.9, zorder=4, **mk)
        if d["kd"]:
            xin = np.logspace(np.log10(0.2), np.log10(70), 200)
            xout = np.logspace(np.log10(70), np.log10(XMAX), 40)
            ax.plot(xin, d["win"] * xin / (d["kd"] + xin), color=d["col"], lw=2, zorder=3)
            ax.plot(xout, d["win"] * xout / (d["kd"] + xout), color=d["col"], lw=2, ls=(0, (4, 3)), zorder=3)
    for lab, col, y, e in SINGLE:
        ax.errorbar([70], [y], yerr=[e], ls="none", marker="D", ms=6, color=col,
                    mfc=col, mec=col, elinewidth=1.1, capsize=2.5, ecolor=col, zorder=5)
    ax.set_xscale("log")
    ax.set_xlim(0.15, XMAX)
    ax.grid(True, which="major", color=GRID, lw=.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#c3c8d0")
    ax.tick_params(colors=MUTED)

fig, ax = plt.subplots(figsize=(13.2, 7.8), dpi=200)
fig.patch.set_facecolor("white"); ax.set_facecolor("white")
draw(ax)
ticks = [0.2, 0.5, 1, 2, 5, 10, 20, 50, 100]
ax.set_xticks(ticks); ax.set_xticklabels([str(t) for t in ticks])
ax.set_ylim(-25, 210)
ax.set_xlabel("VLP (µg/mL)", color=INK, fontsize=11.5)
ax.set_ylabel("Shift above the free aptamer (mP)", color=INK, fontsize=11.5)
ax.set_title("GII.4 VLP binding of all aptamers at 20 nM", loc="left",
             fontsize=15.5, color=INK, pad=22)
ax.text(0, 1.015, "Measured means ± SD of 3 wells, with one-site fits. 20 nM aptamer throughout.",
        transform=ax.transAxes, fontsize=10.5, color=MUTED)

# zoom inset on the weak binders
ins = ax.inset_axes([0.055, 0.565, 0.375, 0.375])
ins.set_facecolor("#fcfcfd")
draw(ins, zoom=True)
ins.set_ylim(-18, 58); ins.set_xticks([0.2, 1, 10, 100]); ins.set_xticklabels(["0.2", "1", "10", "100"])
ins.tick_params(labelsize=8)
ins.set_title("same data, rescaled", fontsize=8.5, color=MUTED, pad=4)
for s in ("top", "right"): ins.spines[s].set_visible(True); ins.spines[s].set_color("#dfe3e9")

leg = []
for d in DATA:
    star = "" if d["kd"] is None else ("" if d["kd"] <= 70 else " *")
    kd = "no fit" if d["kd"] is None else f"K$_d$ {d['kd']:.0f}{star}"
    leg.append(Line2D([], [], color=d["col"], lw=2, marker="o" if d["filled"] else "^",
                      ms=6.5, mfc=d["col"] if d["filled"] else "white", mec=d["col"],
                      label=f"{d['lab']}  ({kd})"))
for lab, col, y, e in SINGLE:
    leg.append(Line2D([], [], color=col, lw=0, marker="D", ms=6, mfc=col, mec=col,
                      label=f"{lab}  (one VLP amount)"))
lg = ax.legend(handles=leg, loc="upper left", frameon=True, fontsize=9.8, labelspacing=.5,
               handlelength=2.4, bbox_to_anchor=(0.045, 0.515), borderpad=0.7)
lg.get_frame().set_facecolor("white"); lg.get_frame().set_edgecolor("#e3e3e3")
lg.get_frame().set_linewidth(.8); lg.get_frame().set_alpha(.95)

fig.text(0.012, 0.028,
 "Circles = full-length aptamer · triangles = variable region only · diamonds = measured at one VLP amount only. "
 "Grey band = ±2 SD of the free aptamer, the level below which a shift is noise.\n"
 "Fits are shift = window × VLP/(K$_d$ + VLP), K$_d$ in µg/mL. Solid over the measured range, dashed beyond 70 µg/mL. "
 "Only Buf-2 reaches a plateau, so only its window is fitted (276 mP); the rest are held at Buf-2's 223 mP, which makes their\n"
 "K$_d$ an order of magnitude rather than a constant. * = fitted K$_d$ lies beyond the highest VLP measured. "
 "M6-2 variable gets no curve: a one-site fit scores R² = −2.2 there, worse than a flat line.\n"
 "AP4-11 and AP17-4 were run at 20 nM at 70 µg/mL only — their full titrations were at 5 nM and are not shown here.",
 fontsize=8.2, color=MUTED, va="bottom", linespacing=1.5)

fig.subplots_adjust(left=0.075, right=0.985, top=0.885, bottom=0.215)
fig.savefig("results/comparison/All_20nM_binding_curves.png")
print("saved results/comparison/All_20nM_binding_curves.png")
for d in DATA: print(f"  {d['lab']:16s} {len(d['x']):2d} pts  {d['x'].min():.1f}-{d['x'].max():.0f} ug/mL  top shift {d['y'][-1]:+.1f}")
for lab, col, y, e in SINGLE: print(f"  {lab:16s}  1 pt   70 ug/mL only            top shift {y:+.1f}")
