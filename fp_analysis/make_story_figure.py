#!/usr/bin/env python3
"""The one-condition comparison figure: every aptamer at 20 nM with 70 ug/mL VLP.

All seven measurements come from the two complementary plates of 18 Dec, analysed
with the same pipeline (G 1.052, each aptamer blanked with its own VLP-only wells
and compared with the same aptamer alone in the same buffer).
Bar = shift above the aptamer's own free value; the right axis is the same number
read as % of aptamer bound, which needs the assumed window (217 mP).
Run from fp_analysis/:  python3 make_story_figure.py
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W = 217.2                                       # assumed window (mP), Buf-2 16 Nov with matched blanks
BLUE, GREY, INK, MUTED, GRID = "#257de0", "#9aa3b2", "#191919", "#666666", "#e3e3e3"

rows = []
for f, keep in (("results/High_VLP_AP_Buf2/high_VLP_summary.csv", {"Buf-2 + 70": "Buf-2",
                                                                   "AP4-11 + 70": "AP4-11",
                                                                   "AP17-4 + 70": "AP17-4"}),
                ("results/High_VLP_70/high_VLP_summary.csv", {"SMV25 full": "SMV25 full length",
                                                              "SMV25 variable": "SMV25 variable region",
                                                              "M6-2 full": "M6-2 full length",
                                                              "M6-2 variable": "M6-2 variable region"})):
    for r in csv.DictReader(open(f)):
        if r["aptamer"] in keep:
            rows.append(dict(name=keep[r["aptamer"]], shift=float(r["shift"]),
                             se=float(r["shift_SE"]), p=float(r["p_value"])))
rows.sort(key=lambda r: r["shift"])

fig, ax = plt.subplots(figsize=(9.2, 5.4), dpi=200)
fig.patch.set_facecolor("white"); ax.set_facecolor("white")
y = range(len(rows))
for i, r in enumerate(rows):
    sig = r["p"] < 0.05
    ax.barh(i, r["shift"], height=0.62, color=BLUE if sig else GREY, zorder=3)
    ax.errorbar(r["shift"], i, xerr=r["se"], color=INK, lw=1, capsize=3, zorder=4, ls="none")
    stars = "***" if r["p"] < 0.001 else "**" if r["p"] < 0.01 else "*" if r["p"] < 0.05 else "n.s."
    ax.text(r["shift"] + r["se"] + 4, i, f"+{r['shift']:.0f} mP   {r['shift']/W*100:.0f} %  {stars}",
            va="center", fontsize=9.5, color=INK)

ax.axvspan(0, 10, color="#f3f5f8", zorder=1)
ax.text(5, len(rows) - 0.35, "noise", ha="center", fontsize=8, color=MUTED, zorder=2)
ax.set_yticks(list(y)); ax.set_yticklabels([r["name"] for r in rows], fontsize=10.5, color=INK)
ax.set_xlim(0, 245); ax.set_ylim(-0.7, len(rows) - 0.25)
ax.set_xlabel("Shift above the free aptamer (mP)", color=INK)
ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.tick_params(axis="x", colors=MUTED)
for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color("#bbbbbb")
ax.set_title("Every aptamer under one condition: 20 nM aptamer, 70 µg/mL GII.4 VLP",
             loc="left", fontsize=13, color=INK, pad=14)
fig.text(0.012, 0.015,
         "Mean ± SE of 3 wells; blue = shift significant (Welch t-test vs the same aptamer alone), grey = not significant. "
         "* p<0.05, ** p<0.01, *** p<0.001.\nThe percentage is the fraction of aptamer bound, assuming the full "
         "free-to-bound window of 217 mP measured for Buf-2. Beier was not included in this experiment.",
         fontsize=7.8, color=MUTED, va="bottom")
fig.subplots_adjust(left=0.22, right=0.97, top=0.88, bottom=0.21)
fig.savefig("results/comparison/Story_all_aptamers_70ugmL.png")
print("saved results/comparison/Story_all_aptamers_70ugmL.png")
for r in reversed(rows): print(f"  {r['name']:24s} +{r['shift']:6.1f} ± {r['se']:4.1f}  {r['shift']/W*100:4.0f} %  p={r['p']:.4f}")
