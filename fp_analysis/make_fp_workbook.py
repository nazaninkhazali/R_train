#!/usr/bin/env python3
"""Reusable FP analysis workbook: any plate, any map, several experiments in one file.

  python3 -I make_fp_workbook.py OUT.xlsx [--plates 6] [--scan 321] [--levels 24]

One sheet per experiment. On each sheet you paste the two raw 8x12 tables, type the
settings, and mark the map (role / VLP / dataset). Everything else is a live formula:
background, mP, means, SEM, a verdict for every dataset, and K_d where there is a
titration. The Compare sheet puts up to 8 datasets on one chart.

Written for 96-well (8x12) plates with a single FP label.
"""
import argparse

import xlsxwriter

LET = "ABCDEFGH"
NLAB = 4                       # dataset slots per plate sheet
NLEV = 24                      # VLP levels per plate sheet (set by set_levels; --levels on the command line)
PALETTE = ["#257DE0", "#F47230", "#00B894", "#F2A600", "#EE7FAC", "#008A17", "#7A5AF8", "#B5540E"]

# ---------------------------------------------------------------- sheet geometry (0-indexed rows)
R_SET = 3
R_PAR_H, R_PAR = 18, 19
R_PERP_H, R_PERP = 29, 30
R_ROLE_H, R_ROLE = 41, 42
R_VLP_H, R_VLP = 52, 53
R_LAB_H, R_LAB = 63, 64
R_RUN_H, R_RUN = 74, 75          # optional Run grid (second plate or day on the same sheet)
R_W_H, R_W = 86, 87            # 96-well table
R_G_H, R_G = 185, 186          # group table
R_K_H, R_K = 230, 231          # per-dataset fit summary      (these four move with the number of levels)
R_CHK = 240
R_CHART = 256
C_SCAN = 30                    # K scan tables, 10 columns apart
R_SCAN_H, R_SCAN = 3, 4
C_CURVE = 74
NSAFE = 15                     # chart-data columns per dataset: dots x,y,sd | tested range lo,hi | fit over the tested range x,y |
                               #   fit below it x,y | fit above it x,y | free-aptamer line x,y | fitted plateau line x,y
C_SAFE = C_CURVE + 3 * NLAB + 1      # chart-safe numeric copy of dots, fit and free line
NCURVE = 61
C_LEV = C_SAFE + NSAFE * NLAB + 1   # the list of VLP levels read from the map (one cell per level)
FITCHK = 8                     # position of the 'Fit calculated' check in the Step 10 list (after Map complete = 0)
PARK = 1E-9                    # unused chart points are parked here, off the log axis (min 0.1)

NW = 96
NGRP = NLAB * (NLEV + 1)       # every dataset x (its levels + its free aptamer)


def set_levels(n):
    """Size the sheet for n VLP levels: the group table grows, so everything below it moves down."""
    global NLEV, NGRP, R_K_H, R_K, R_CHK, R_CHART
    NLEV = int(n)
    NGRP = NLAB * (NLEV + 1)
    R_K_H = R_G + NGRP + 3
    R_K = R_K_H + 1
    R_CHK = R_K + NLAB + 5
    R_CHART = R_CHK + 16


set_levels(NLEV)


def col(i):
    """0-indexed column number -> Excel letters."""
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def build(out, nplates, nscan, fills=None, nlev=None, compare_vlp=28):
    """fills[i], when given, pre-fills plate sheet i. Keys: name, date, g, gain, apt_nM,
    window, basemode, tol, datasets (4 names), levels (up to NLEV), par, perp (8x12 grids
    of numbers or None), role, vlp, label (8x12 grids of strings/numbers or None), run (optional 8x12 grid: empty =
    run 1, 2 = wells of a second plate or day on the same sheet), run_note (text shown under the Run grid)."""
    if nlev:
        set_levels(nlev)
    fills = list(fills or [])
    fills += [None] * (nplates - len(fills))
    wb = xlsxwriter.Workbook(out, {"default_format_properties": {"font_name": "Arial", "font_size": 10}})
    F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, **k})
    DARK, MUTE = "#1F4E79", "#555555"

    f_title = F(bold=True, font_size=15, font_color=DARK)
    f_band = F(bold=True, font_size=12, font_color="white", bg_color=DARK, align="left", indent=1)
    f_sub = F(bold=True, font_color=DARK, font_size=11)
    f_h = F(bold=True, font_color="white", bg_color="#2E75B6", text_wrap=True, valign="vcenter", align="center", border=1)
    f_txt = F(text_wrap=True, valign="top")
    f_note = F(italic=True, font_color=MUTE, text_wrap=True, valign="top")
    f_note1 = F(italic=True, font_color=MUTE)
    f_bold = F(bold=True)
    f_in = F(font_color="#0000FF", bg_color="#FFF2CC", border=1)
    f_in2 = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, num_format="0.00")
    f_in3 = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, num_format="0.000")
    f_innum = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, num_format="0.0##")
    f_inctr = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, align="center", bold=True)
    f_data = F(font_color="#0000FF", num_format="#,##0", border=1)
    n0, n1, n2, n3 = (F(num_format=x, border=1) for x in ("#,##0", "0.0", "0.00", "0.000"))
    n_gen = F(num_format="General", border=1)
    n0p, n1p, n2p = (F(num_format=x) for x in ("#,##0", "0.0", "0.00"))
    pct0 = F(num_format="0%", border=1)
    key2 = F(bold=True, font_color=DARK, num_format="0.00", bg_color="#DDEBF7", border=1)
    keyt = F(bold=True, font_color=DARK, bg_color="#DDEBF7", border=1)
    f_ctr = F(align="center", border=1, bg_color="#F2F2F2")
    f_ctrnum = F(align="center", border=1, bg_color="#F2F2F2", num_format='+0.0;-0.0;0.0')
    f_wrapb = F(border=1, text_wrap=True, valign="top")
    f_pass = F(bold=True, font_color="#006100", bg_color="#C6EFCE", border=1)
    f_warn = F(bold=True, font_color="#9C5700", bg_color="#FFEB9C", border=1)
    f_fail = F(bold=True, font_color="#9C0006", bg_color="#FFC7CE", border=1)
    ROLE_FILL = {"S": "#DDEBF7", "B": "#FCE4D6", "A": "#E2EFDA", "F": "#FFF2CC",
                 "FB": "#FFF9E5", "AB": "#EDEDED", "VB": "#EDEDED"}

    plates = [f"Plate {i + 1}" for i in range(nplates)]
    S = {"Start here": wb.add_worksheet("Start here")}
    for p in plates:
        S[p] = wb.add_worksheet(p)
    S["Compare"] = wb.add_worksheet("Compare")
    S["Glossary"] = wb.add_worksheet("Glossary")
    for w in S.values():
        w.hide_gridlines(2)
    S["Start here"].set_tab_color(DARK)
    S["Compare"].set_tab_color("#00B050")

    # ============================================================ one plate sheet
    def plate_sheet(ws, idx):
        P = f"'{plates[idx]}'"
        D = fills[idx] or {}

        def inp(r, c, fmt, val):
            """Write a pre-filled input value, or leave the cell empty."""
            if val is None or val == "":
                ws.write_blank(r, c, None, fmt)
            else:
                ws.write(r, c, val, fmt)
        ws.set_column("A:A", 24)
        ws.set_column("B:N", 10)
        ws.set_column("O:X", 11)
        ws.set_column("P:P", 21)
        ws.set_column("E:E", 11)
        ws.set_column(C_SCAN - 1, C_SCAN + 10 * NLAB, 11)
        ws.set_column(C_CURVE, C_LEV, 11)
        ws.write(0, 0, f"{plates[idx]} — one experiment, calculated step by step", f_title)
        ws.write(1, 0, "Yellow cells are the only ones you type in. Work down the sheet: settings, paste, map, then everything else, including the dataset and VLP lists in the settings, fills itself in.", f_note1)

        # ---------------- settings
        ws.merge_range(R_SET - 1, 0, R_SET - 1, 3, "SETTINGS", f_band)
        ws.set_row(R_SET - 1, 20)
        sets = [("Experiment name", "", f_in, "Whatever you call this plate. Shown on the Compare sheet."),
                ("Date", "", f_in, "For your record only."),
                ("G factor", 1.052, f_in3, "The calibrated G. Applied to the RAW parallel counts. Moves absolute mP, barely moves a shift or K_d."),
                ("Gain", "", f_in, "For your record. Plates read at different gains still compare as shifts."),
                ("Aptamer in the well (nM)", 20.0, f_innum, "FAM concentration, not DNA. Used by the depletion-aware fit."),
                ("nM VP1 per ug/mL VLP", 17.14, f_innum, "1 ug/mL = 17.14 nM VP1 (VP1 about 58.3 kDa)."),
                ("Window if it cannot be fitted (mP)", 217.2, f_innum, "Used for % bound when the curve has no plateau. 217 mP is Buf-2's window, fitted on the 16 Nov plate with matched blanks."),
                ("Baseline: 1 = fitted, 2 = free aptamer", 1, f_inctr, "1 = let the curve find its own starting level (the model the report uses). 2 = force it to start at the measured free aptamer."),
                ("Free-aptamer blank: 1 = VLP wells, 2 = aptamer buffer", 2, f_inctr,
                 "Which background comes off the aptamer-alone wells. 2 (the default) = the aptamer-buffer wells (role AB), which hold the same buffer and no VLP, so it matches those wells the way the VLP blank matches the titration wells. 1 = the same pooled VLP blank as the titration wells, which is what the earlier R analysis used; it leaves a false shift of about 12 mP at the lowest VLP. If the plate has no AB wells the file falls back to 1 on its own."),
                ("Outlier tolerance", 0.25, f_in2, "A well is dropped when its total intensity is this far from its replicates' median."),
                ("Chart: 1 = actual mP, 2 = shift", 1, f_inctr, "What the Step 9 dots show. 1 = the measured mP at each VLP amount, with the free aptamer as a dashed line (works even without free-aptamer wells). 2 = the shift above the free aptamer, which needs those wells.")]
        names = ["EXPNAME", "EXPDATE", "GF", "GAIN", "APTNM", "NMPERUG", "WINFIX", "BASEMODE", "ABMODE", "TOL", "CHARTMODE"]
        keys = ["name", "date", "g", "gain", "apt_nM", "nm_per_ug", "window", "basemode", "abmode", "tol", "chartmode"]
        for i, ((lab, val, fmt, note), nm, ky) in enumerate(zip(sets, names, keys)):
            r = R_SET + i
            ws.write(r, 0, lab, f_txt)
            inp(r, 2, fmt, D.get(ky, val))
            ws.write(r, 11, note, f_note1)
            wb.define_name(f"{nm}_{idx}", f"={P}!$C${r + 1}")

        # Both lists are READ FROM THE MAP below, so nothing is typed twice. Steps 6-10, the
        # chart, Compare and Start here all key on these cells; type over one to override it.
        ws.write(R_SET - 1, 5, "Datasets on this plate", f_sub)
        ws.write(R_SET, 5, "read from the map", f_note1)
        dsets = list(D.get("datasets") or [])
        for k in range(NLAB):
            ws.write(R_SET + 1 + k, 5, f"Dataset {k + 1}", f_note1)
            if k < len(dsets):                                   # an explicit override
                ws.write(R_SET + 1 + k, 6, dsets[k], f_in)
            else:
                ws.write_formula(R_SET + 1 + k, 6,
                                 f'=IFERROR(INDEX($Z${R_W + 1}:$Z${R_W + NW},'
                                 f'MATCH({k + 1},$Y${R_W + 1}:$Y${R_W + NW},0)),"")', F(border=1))
        ws.write(R_SET - 1, 8, "VLP levels on this plate (ug/mL)", f_sub)
        ws.write(R_SET, 8, f"read from the map ({NLEV} at most)", f_note1)
        ws.write(R_SET + 1, 8, f"The list is in column {col(C_LEV)},", f_note1)
        ws.write(R_SET + 2, 8, f"rows {R_SCAN + 1} to {R_SCAN + NLEV}.", f_note1)
        levs = list(D.get("levels") or [])
        vgrid = f"$B${R_VLP + 1}:$M${R_VLP + 8}"
        ws.write(R_SCAN_H, C_LEV, "VLP levels read from the map (ug/mL)", f_h)
        for k in range(NLEV):
            if k < len(levs):                                    # an explicit override
                ws.write(R_SCAN + k, C_LEV, levs[k], f_innum)
            elif k == 0:
                ws.write_formula(R_SCAN, C_LEV, f'=IFERROR(LARGE({vgrid},1),"")', n2)
            else:
                pv = f"${col(C_LEV)}${R_SCAN + k}"               # the level above this one
                ws.write_formula(R_SCAN + k, C_LEV,
                                 f'=IF({pv}="","",IFERROR(LARGE({vgrid},COUNTIF({vgrid},">="&{pv})+1),""))', n2)
        ws.set_column("L:L", 14)
        ws.set_column("F:F", 13)
        ws.set_column("G:G", 21)

        # ---------------- step 1: paste
        ws.merge_range(R_PAR_H - 2, 0, R_PAR_H - 2, 7, "STEP 1 — PASTE THE RAW DATA", f_band)
        ws.set_row(R_PAR_H - 2, 20)
        ws.write(R_PAR_H - 1, 0, "From the Tecan export take 'Rawdata (parallel)' and 'Rawdata (perpendicular)' only — not Intensity, Total Intensity, mP or Anisotropy, which already have G and the background inside them.", f_note1)
        for rh, rd, title, ky in ((R_PAR_H, R_PAR, "Raw parallel (counts)", "par"),
                                  (R_PERP_H, R_PERP, "Raw perpendicular (counts)", "perp")):
            grid = D.get(ky)
            ws.write(rh - 1, 0, title, f_sub)
            ws.write_blank(rh, 0, None, f_h)
            for j in range(12):
                ws.write_number(rh, 1 + j, j + 1, f_h)
            for i in range(8):
                ws.write(rd + i, 0, LET[i], f_h)
                for j in range(12):
                    inp(rd + i, 1 + j, f_data, grid[i][j] if grid else None)

        # ---------------- step 2: map
        ws.merge_range(R_ROLE_H - 2, 0, R_ROLE_H - 2, 7, "STEP 2 — MARK THE MAP", f_band)
        ws.set_row(R_ROLE_H - 2, 20)
        ws.write(R_ROLE_H - 1, 0, "Role of every well.  S = aptamer + VLP   B = VLP only (the blank)   A = aptamer alone   AB = aptamer buffer   F = fluorescein   FB = NaOH   VB = VLP buffer.  Leave a well empty if it was not used.", f_note1)
        for rh, rd, title, fmt, ky in ((R_ROLE_H, R_ROLE, None, f_inctr, "role"),
                                       (R_VLP_H, R_VLP, "VLP in the well (ug/mL) — leave empty where there is no VLP", f_innum, "vlp"),
                                       (R_LAB_H, R_LAB, "Dataset — which aptamer or condition the well belongs to", f_in, "label")):
            grid = D.get(ky)
            if title:
                ws.write(rh - 1, 0, title, f_sub)
            ws.write_blank(rh, 0, None, f_h)
            for j in range(12):
                ws.write_number(rh, 1 + j, j + 1, f_h)
            for i in range(8):
                ws.write(rd + i, 0, LET[i], f_h)
                for j in range(12):
                    inp(rd + i, 1 + j, fmt, grid[i][j] if grid else None)
        # optional Run grid: wells of a second plate or day. Each run is measured against its OWN free aptamer, and
        # blanked with its OWN blank wells (gain differs between plates). Empty = run 1.
        ws.write(R_RUN_H - 1, 0, "Run (optional) — leave empty for the main plate; type 2 for wells copied from a second plate or day", f_sub)
        ws.write_blank(R_RUN_H, 0, None, f_h)
        for j in range(12):
            ws.write_number(R_RUN_H, 1 + j, j + 1, f_h)
        rgrid = D.get("run")
        for i in range(8):
            ws.write(R_RUN + i, 0, LET[i], f_h)
            for j in range(12):
                inp(R_RUN + i, 1 + j, f_inctr, rgrid[i][j] if rgrid else None)
        ws.conditional_format(R_RUN, 1, R_RUN + 7, 12, {"type": "cell", "criteria": ">", "value": 1,
                                                       "format": wb.add_format({"bg_color": "#E4DFEC"})})
        ws.write(R_RUN + 8, 0, D.get("run_note") or "Each run is compared with the free-aptamer wells of its own run, so a run needs its own aptamer-alone (A) wells and its own blank wells (B, and AB if the blank setting is 2). VLP amounts must differ between runs: a shared amount would pool the wells.", f_note1)
        for rcode, fill in ROLE_FILL.items():
            ws.conditional_format(R_ROLE, 1, R_ROLE + 7, 12, {
                "type": "cell", "criteria": "==", "value": f'"{rcode}"',
                "format": wb.add_format({"bg_color": fill, "border": 1, "align": "center",
                                         "bold": True, "font_color": "#0000FF"})})

        # ---------------- steps 3-5: the 96-well table
        ws.merge_range(R_W_H - 2, 0, R_W_H - 2, 7, "STEP 3, 4 and 5 — ARRANGE THE WELLS, SUBTRACT THE BACKGROUND, WORK OUT mP", f_band)
        ws.set_row(R_W_H - 2, 20)
        ws.write(R_W_H - 1, 0, "One row per well. The background is matched to each VLP amount: first the blank wells of the same dataset at that VLP (tier 1), then any blank well at that VLP (tier 2), and only if neither exists the median of every blank well (tier 3). Fluorescein wells use the NaOH wells instead. Aptamer-alone wells have no VLP, so they take the tier-3 blank — the same rule the report used.", f_note1)
        heads = ["Well", "Row", "Col", "Role", "VLP ug/mL", "Dataset", "Raw parallel", "Raw perp.",
                 "Blank parallel", "Blank perp.", "Blank tier", "Net parallel", "Net perp.", "mP",
                 "Total intensity", "Gross total", "Median of its replicates", "Off by",
                 "Exclude by hand (x)", "Use? 1 = yes", "VLP nM VP1", "mP if used", "par of blanks", "perp of blanks",
                 "Dataset number (helper)", "Dataset as typed (helper)"]
        heads += ["", "", "", "Run (helper)"]
        for c, h in enumerate(heads):
            if h:
                ws.write(R_W_H, c, h, f_h)
        ws.set_row(R_W_H, 46)
        W0, W1 = R_W + 1, R_W + NW
        RR = lambda c: f"${c}${W0}:${c}${W1}"
        RRY = f"$Y${W0}:$Y${W1}"
        ws.write(R_W_H - 1, 25, "pooled blank par / perp", f_note1)
        ws.write_formula(R_W_H - 1, 27, f'=IFERROR(MEDIAN({RR("W")}),"")', n0p)
        ws.write_formula(R_W_H - 1, 28, f'=IFERROR(MEDIAN({RR("X")}),"")', n0p)
        wb.define_name(f"POOLPAR_{idx}", f"={P}!$AB${R_W_H}")
        wb.define_name(f"POOLPERP_{idx}", f"={P}!$AC${R_W_H}")

        for k in range(NW):
            r, c = divmod(k, 12)
            e = W0 + k
            i0 = R_W + k
            mc = col(1 + c)
            ws.write(i0, 0, f"{LET[r]}{c + 1}", f_bold)
            ws.write_number(i0, 1, r + 1, n0)
            ws.write_number(i0, 2, c + 1, n0)
            ws.write_formula(i0, 3, f'=IF({mc}${R_ROLE + 1 + r}="","-",{mc}${R_ROLE + 1 + r})', f_ctr)
            ws.write_formula(i0, 4, f'=IF({mc}${R_VLP + 1 + r}="","",{mc}${R_VLP + 1 + r})', n2)
            # raw label as typed; the label used everywhere else (col F) adds one rule: an aptamer-alone or
            # aptamer-buffer well with no name joins the dataset when the plate holds exactly one
            ws.write_formula(i0, 25, f'=IF({mc}${R_LAB + 1 + r}="","",TRIM({mc}${R_LAB + 1 + r}))', F(border=1))
            ws.write_formula(i0, 5,
                             f'=IF($Z{e}<>"",$Z{e},IF(AND(OR($D{e}="A",$D{e}="AB"),MAX({RRY})=1),$G${R_SET + 2},""))',
                             F(border=1))
            ws.write_formula(i0, 24,
                             f'=IF(OR($Z{e}="",AND($D{e}<>"S",$D{e}<>"A")),"",'
                             f'IF(COUNTIFS($Z${W0}:$Z{e},$Z{e},$D${W0}:$D{e},"S")'
                             f'+COUNTIFS($Z${W0}:$Z{e},$Z{e},$D${W0}:$D{e},"A")>1,"",'
                             f'MAX($Y${R_W_H + 1}:$Y{e - 1})+1))', n0)
            ws.write_formula(i0, 6, f'=IF({mc}${R_PAR + 1 + r}="","",{mc}${R_PAR + 1 + r})', n0)
            ws.write_formula(i0, 7, f'=IF({mc}${R_PERP + 1 + r}="","",{mc}${R_PERP + 1 + r})', n0)
            t1 = f'COUNTIFS({RR("D")},"B",{RR("E")},$E{e},{RR("F")},$F{e})'
            t2 = f'COUNTIFS({RR("D")},"B",{RR("E")},$E{e})'
            ab_n = f'COUNTIFS({RR("D")},"AB",{RR("F")},$F{e},{RR("AD")},$AD{e})'
            ab_run = f'COUNTIFS({RR("D")},"AB",{RR("AD")},$AD{e})'
            is_ab = f'AND($D{e}="A",ABMODE_{idx}=2,COUNTIF({RR("D")},"AB")>0)'
            for cc, ch, pool in ((8, "G", f"POOLPAR_{idx}"), (9, "H", f"POOLPERP_{idx}")):
                fb = f'AVERAGEIF({RR("D")},"FB",{RR(ch)})'
                ab = (f'IF({ab_n}>0,AVERAGEIFS({RR(ch)},{RR("D")},"AB",{RR("F")},$F{e},{RR("AD")},$AD{e}),'
                      f'IF({ab_run}>0,AVERAGEIFS({RR(ch)},{RR("D")},"AB",{RR("AD")},$AD{e}),'
                      f'AVERAGEIF({RR("D")},"AB",{RR(ch)})))')
                m1 = f'AVERAGEIFS({RR(ch)},{RR("D")},"B",{RR("E")},$E{e},{RR("F")},$F{e})'
                m2 = f'AVERAGEIFS({RR(ch)},{RR("D")},"B",{RR("E")},$E{e})'
                ws.write_formula(i0, cc, f'=IFERROR(IF($D{e}="F",{fb},IF({is_ab},{ab},'
                                         f'IF({t1}>0,{m1},IF({t2}>0,{m2},{pool})))),"")', n0)
            ws.write_formula(i0, 10, f'=IF($D{e}="-","",IF($D{e}="F","NaOH",IF({is_ab},"AB",'
                                     f'IF({t1}>0,1,IF({t2}>0,2,3)))))', f_ctr)
            ws.write_formula(i0, 11, f'=IFERROR($G{e}-$I{e},"")', n0)
            ws.write_formula(i0, 12, f'=IFERROR($H{e}-$J{e},"")', n0)
            ws.write_formula(i0, 13, f'=IFERROR(IF(OR($D{e}="S",$D{e}="A",$D{e}="F"),1000*(GF_{idx}*$L{e}-$M{e})/(GF_{idx}*$L{e}+$M{e}),""),"")', n1)
            ws.write_formula(i0, 14, f'=IFERROR(GF_{idx}*$L{e}+2*$M{e},"")', n0)
            ws.write_formula(i0, 15, f'=IFERROR(GF_{idx}*$G{e}+2*$H{e},"")', n0)
            # median of the replicate group (same role, VLP and dataset) - an array formula
            sel_med = f'({RR("D")}=$D{e})*({RR("E")}=$E{e})*({RR("F")}=$F{e})*({RR("AD")}=$AD{e})'
            ws.write_array_formula(i0, 16, i0, 16,
                                   f'{{=IFERROR(IF($P{e}="","",MEDIAN(IF({sel_med},{RR("P")}))),"")}}', n0)
            ws.write_formula(i0, 17, f'=IFERROR(ABS($P{e}-$Q{e})/$Q{e},"")', pct0)
            ws.write_blank(i0, 18, None, f_in)
            ws.write_formula(i0, 19, f'=IF(AND(OR($D{e}="S",$D{e}="A"),ISNUMBER($N{e}),$S{e}<>"x",IFERROR($R{e},1)<=TOL_{idx}),1,0)', f_ctr)
            ws.write_formula(i0, 20, f'=IFERROR($E{e}*NMPERUG_{idx},"")', n1)
            ws.write_formula(i0, 21, f'=IF($T{e}=1,$N{e},0)', n1)
            ws.write_formula(i0, 22, f'=IF($D{e}="B",$G{e},"")', n0)
            ws.write_formula(i0, 23, f'=IF($D{e}="B",$H{e},"")', n0)
            ws.write_formula(i0, 29, f'=IF({mc}${R_RUN + 1 + r}="",1,{mc}${R_RUN + 1 + r})', n0)
        ws.conditional_format(R_W, 0, R_W + NW - 1, 23, {
            "type": "formula", "criteria": f'AND(OR($D{W0}="S",$D{W0}="A"),$T{W0}=0)',
            "format": wb.add_format({"bg_color": "#F8D7D2"})})

        # ---------------- steps 6-7: group table
        ws.merge_range(R_G_H - 2, 0, R_G_H - 2, 7, "STEP 6 and 7 — MEAN, SD, SEM, AND IS IT BOUND?", f_band)
        ws.set_row(R_G_H - 2, 20)
        ws.write(R_G_H - 1, 0, "One row per dataset and VLP amount. Each shift is measured against that dataset's OWN free-aptamer wells. The t-test is Welch's, which does not assume the two groups scatter equally. Rows with no wells stay empty.", f_note1)
        gh = ["Dataset", "VLP ug/mL", "n wells", "Mean mP", "SD", "SEM", "Sum of mP", "Sum of mP squared",
              "Free aptamer mP", "Shift", "SE of the shift", "t", "p (Welch)", "Window used", "% bound",
              "Verdict", "VLP nM VP1", "Brightness vs free", "VLP if measured", "n", "VLP nM", "sum y", "sum y2",
              "Run of this level", "n free (own run)", "Free aptamer mP (own run)", "SEM free (own run)", "Offset to run 1 (mP)"]
        for c, h in enumerate(gh):
            ws.write(R_G_H, c, h, f_h)
        ws.set_row(R_G_H, 46)
        G0 = R_G + 1
        for k in range(NGRP):
            li, vi = divmod(k, NLEV + 1)
            i0, e = R_G + k, G0 + k
            free_e = G0 + li * (NLEV + 1) + NLEV
            lab_ref = f"$G${R_SET + 2 + li}"
            ws.write_formula(i0, 0, f'=IF({lab_ref}="","",{lab_ref})', F(border=1))
            if vi == NLEV:
                ws.write_formula(i0, 1, f'=IF({lab_ref}="","","free aptamer")', f_ctr)
                cond = f'{RR("D")},"A",{RR("F")},$A{e},{RR("AD")},1'
                sel = f'({RR("D")}="A")*({RR("F")}=$A{e})*({RR("AD")}=1)*({RR("T")}=1)'
            else:
                ws.write_formula(i0, 1, f'=IF(OR({lab_ref}="",${col(C_LEV)}${R_SCAN + 1 + vi}=""),"",${col(C_LEV)}${R_SCAN + 1 + vi})', n2)
                cond = f'{RR("D")},"S",{RR("F")},$A{e},{RR("E")},$B{e}'
                sel = f'({RR("D")}="S")*({RR("F")}=$A{e})*({RR("T")}=1)*({RR("E")}=$B{e})'
            use = f'{RR("T")},1'
            ws.write_formula(i0, 2, f'=IF(OR($A{e}="",$B{e}=""),"",COUNTIFS({cond},{use}))', n0)
            ws.write_formula(i0, 6, f'=IF($C{e}="","",SUMPRODUCT({sel}*{RR("V")}))', n1)
            ws.write_formula(i0, 7, f'=IF($C{e}="","",SUMPRODUCT({sel}*{RR("V")}^2))', n1)
            ws.write_formula(i0, 3, f'=IF(OR($C{e}="",$C{e}=0),"",$G{e}/$C{e})', n1)
            ws.write_formula(i0, 4, f'=IF(OR($C{e}="",$C{e}<2),"",SQRT(MAX(0,($H{e}-$G{e}^2/$C{e})/($C{e}-1))))', n1)
            ws.write_formula(i0, 5, f'=IF($E{e}="","",$E{e}/SQRT($C{e}))', n1)
            # run of this level, and the free aptamer of THAT run (the free row itself is run 1)
            if vi == NLEV:
                ws.write_formula(i0, 23, f'=IF($A{e}="","",1)', n0)
            else:
                ws.write_formula(i0, 23, f'=IF($C{e}="","",IFERROR(AVERAGEIFS({RR("AD")},{RR("D")},"S",{RR("F")},$A{e},{RR("E")},$B{e}),1))', n0)
            ws.write_formula(i0, 24, f'=IF($X{e}="",0,COUNTIFS({RR("D")},"A",{RR("F")},$A{e},{RR("AD")},$X{e},{RR("T")},1))', n0)
            selr = f'({RR("D")}="A")*({RR("F")}=$A{e})*({RR("AD")}=$X{e})*({RR("T")}=1)'
            ws.write_formula(i0, 25, f'=IF(OR($X{e}="",$Y{e}=0),"",SUMPRODUCT({selr}*{RR("V")})/$Y{e})', n1)
            ws.write_formula(i0, 26, f'=IF(OR($X{e}="",$Y{e}<2),"",SQRT(MAX(0,(SUMPRODUCT({selr}*{RR("V")}^2)'
                                     f'-SUMPRODUCT({selr}*{RR("V")})^2/$Y{e})/($Y{e}-1)))/SQRT($Y{e}))', n2)
            ws.write_formula(i0, 27, f'=IF(AND(ISNUMBER($Z{e}),ISNUMBER($D${free_e})),$D${free_e}-$Z{e},0)', n2)
            ws.write_formula(i0, 8, f'=IF(OR($A{e}="",$Z{e}=""),"",$Z{e})', n1)
            if vi == NLEV:
                for cc in (9, 10, 11, 12, 14):
                    ws.write_blank(i0, cc, None, n1)
                ws.write_blank(i0, 13, None, n1)
                ws.write_blank(i0, 15, None, F(border=1))
            else:
                ws.write_formula(i0, 9, f'=IF(OR($D{e}="",$I{e}=""),"",$D{e}-$I{e})', n1)
                ws.write_formula(i0, 10, f'=IF(OR($F{e}="",$AA{e}=""),"",SQRT($F{e}^2+$AA{e}^2))', n1)
                ws.write_formula(i0, 11, f'=IF(OR($K{e}="",$K{e}=0,$J{e}=""),"",$J{e}/$K{e})', n2)
                dfw = (f'(($F{e}^2+$AA{e}^2)^2)/'
                       f'(IF($C{e}<2,1E+99,$F{e}^4/($C{e}-1))+IF($Y{e}<2,1E+99,$AA{e}^4/($Y{e}-1)))')
                ws.write_formula(i0, 12, f'=IFERROR(IF($L{e}="","",TDIST(ABS($L{e}),MAX(1,{dfw}),2)),"")', n3)
                ws.write_formula(i0, 13, f'=IF($C{e}="","",$C${R_K + 1 + li})', n1)
                ws.write_formula(i0, 14, f'=IFERROR(IF(OR($J{e}="",$N{e}=""),"",$J{e}/$N{e}),"")', pct0)
                ws.write_formula(i0, 15, f'=IF(OR($J{e}="",$M{e}=""),"",IF(OR($M{e}>=0.05,ABS($J{e})<FLOOR_{idx}),"no binding detected",'
                                         f'IF(IFERROR($O{e},0)>=0.1,"binds","weak")))', keyt)
            ws.write_formula(i0, 16, f'=IFERROR(IF($B{e}="free aptamer",0,$B{e}*NMPERUG_{idx}),"")', n1)
            ws.write_formula(i0, 17, f'=IFERROR(IF(OR($C{e}="",$C{e}=0),"",(SUMIFS({RR("O")},{cond},{use})/$C{e})'
                                     f'/(SUMIFS({RR("O")},{RR("D")},"A",{RR("F")},$A{e},{RR("AD")},$X{e},{use})/$Y{e})),"")', n2)
            # numeric helpers: blanks would break the scan's SUMPRODUCTs
            ws.write_formula(i0, 18, f'=IF(OR($C{e}="",$C{e}=0,$B{e}="free aptamer"),"",$B{e})', n2)
            ws.write_formula(i0, 19, f'=IF(ISNUMBER($C{e}),$C{e},0)', n0)
            ws.write_formula(i0, 20, f'=IF(ISNUMBER($Q{e}),$Q{e},0)', n1)
            # the fit works on mP moved onto the run-1 baseline: add (free run 1 - free own run) to every well
            ws.write_formula(i0, 21, f'=IF(ISNUMBER($G{e}),$G{e}+$C{e}*$AB{e},0)', n1)
            ws.write_formula(i0, 22, f'=IF(ISNUMBER($H{e}),$H{e}+2*$AB{e}*$G{e}+$C{e}*$AB{e}^2,0)', n1)
        G1 = G0 + NGRP - 1
        GR = lambda c: f"${c}${G0}:${c}${G1}"
        ws.write(R_G_H - 1, 25, "detection floor (2 x median replicate SD)", f_note1)
        ws.write_formula(R_G_H - 1, 28, f'=IFERROR(2*MEDIAN({GR("E")}),0)', n1p)
        wb.define_name(f"FLOOR_{idx}", f"={P}!$AC${R_G_H}")

        # ---------------- step 8: fit summary
        ws.merge_range(R_K_H - 2, 0, R_K_H - 2, 7, "STEP 8 — K_d (only where there is a titration)", f_band)
        ws.set_row(R_K_H - 2, 20)
        ws.write(R_K_H - 1, 0, "A K_d needs at least 4 different VLP amounts. The model is one-site binding with ligand depletion. The window is the mP distance between free and fully bound aptamer. The trial-and-error working (the K scan) is to the right of the sheet from column AE.", f_note1)
        kh = ["Dataset", "VLP amounts", "Window used (mP)", "K_d (ug/mL)", "95% from", "95% to",
              "Window fitted (mP)", "Baseline (mP)", "SSE", "R squared", "df", "Plateau?",
              "What this fit means"]
        for c, h in enumerate(kh):
            ws.write(R_K_H, c, h, f_h)
        ws.merge_range(R_K_H, 12, R_K_H, 22, "What this fit means", f_h)
        for c_, h_ in ((23, "Top amount, share of fitted maximum"), (24, "Plateau?"), (25, "Plateau status")):
            ws.write(R_K_H, c_, h_, f_h)
        ws.set_row(R_K_H, 46)
        for li in range(NLAB):
            i0, e = R_K + li, R_K + li + 1
            lab_ref = f"$G${R_SET + 2 + li}"
            g_lo = G0 + li * (NLEV + 1)
            g_hi = g_lo + NLEV - 1                      # last level row (the free row is g_hi + 1)
            c0 = C_SCAN + 10 * li
            base_r = R_SCAN + nscan                      # first summary row under the scan
            sv = lambda n: f"{col(c0)}${base_r + n}"     # scan summary value
            SC1 = f"${col(c0 + 1)}${R_SCAN + 1}:${col(c0 + 1)}${R_SCAN + nscan}"
            ws.write_formula(i0, 0, f'=IF({lab_ref}="","",{lab_ref})', F(border=1))
            ws.write_formula(i0, 1, f'=IF({lab_ref}="","",COUNT($S${g_lo}:$S${g_hi}))', n0)
            ws.write_formula(i0, 2, f'=IF({lab_ref}="","",IF($L{e}="measured",$G{e},WINFIX_{idx}))', n1)
            ws.write_formula(i0, 3, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(3)}/NMPERUG_{idx})', key2)
            ws.write_formula(i0, 4, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(6)}/NMPERUG_{idx})', n2)
            ws.write_formula(i0, 5, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(7)}/NMPERUG_{idx})', n2)
            ws.write_formula(i0, 6, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(4)})', n1)
            ws.write_formula(i0, 7, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(5)})', n1)
            ws.write_formula(i0, 8, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(1)})', n1)
            ws.write_formula(i0, 9, f'=IF(OR($B{e}=\"\",$B{e}<4),"",IFERROR(1-$I{e}/{sv(9)},""))', n3)
            ws.write_formula(i0, 10, f'=IF(OR($B{e}=\"\",$B{e}<4),"",{sv(8)})', n0)
            # plateau: do the two highest VLP amounts give the same shift?
            top = lambda n: f'INDEX($J${g_lo}:$J${g_hi},MATCH(LARGE($S${g_lo}:$S${g_hi},{n}),$S${g_lo}:$S${g_hi},0))'
            ws.write_formula(i0, 11, f'=IF(OR($B{e}=\"\",$B{e}<4),"",IFERROR(IF(ABS({top(1)}-{top(2)})/MAX(1,ABS({top(1)}))<0.05,"measured","assumed"),"assumed"))', f_ctr)
            # plateau status: how far up its own curve the highest tested amount sits, and a plain verdict
            S_ = f"$S${g_lo}:$S${g_hi}"
            Zt = f"(LARGE({S_},1)*NMPERUG_{idx})"
            Kn = f"($D{e}*NMPERUG_{idx})"
            At = f"APTNM_{idx}"
            ws.write_formula(i0, 23, f'=IF(OR($B{e}="",N($B{e})<4,NOT(ISNUMBER($D{e}))),"",IFERROR(2*{Zt}/(({At}+{Zt}+{Kn})'
                                     f'+SQRT(({At}+{Zt}+{Kn})^2-4*{At}*{Zt})),""))', pct0)
            vtop = f'IFERROR(INDEX($P${g_lo}:$P${g_hi},MATCH(LARGE({S_},1),{S_},0)),"")'
            edge = f'OR($E{e}<=MIN({SC1})/NMPERUG_{idx}*1.05,$F{e}>=MAX({SC1})/NMPERUG_{idx}/1.05)'
            ws.write_formula(i0, 24, f'=IF(OR({lab_ref}="",N($B{e})<4),"",IF({vtop}="no binding detected","no binding detected",'
                                     f'IF($L{e}="measured","reached","not reached")))', f_ctr)
            ws.write_formula(i0, 25, f'=IF($Y{e}="","",IF($Y{e}="no binding detected","no binding detected: nothing to plateau",'
                                     f'IF($Y{e}="reached","reached: the top amount is "&TEXT($X{e},"0%")&" of the fitted maximum",'
                                     f'IF({edge},"not reached; the K_d range runs off the scan, so the data do not say where it flattens",'
                                     f'"not reached: the top amount is "&TEXT($X{e},"0%")&" of the fitted maximum"))))', f_note1)
            ws.merge_range(i0, 12, i0, 22, "", f_wrapb)
            ws.write_formula(i0, 12, f'=IF({lab_ref}="","",IF(OR($B{e}=\"\",$B{e}<4),"No titration on this plate — read the verdict in step 7 instead",'
                                     f'IF(BASEMODE_{idx}=2,"Baseline fixed at the free aptamer","Baseline fitted")'
                                     f'&", window "&IF($L{e}="measured","measured from the plateau","assumed at "&TEXT(WINFIX_{idx},"0")&" mP")&". "&'
                                     f'IF(OR($E{e}<=MIN({SC1})/NMPERUG_{idx}*1.05,$F{e}>=MAX({SC1})/NMPERUG_{idx}/1.05),'
                                     f'"The 95% range runs off the end of the scan, so these data do not pin K_d down.",'
                                     f'IF($L{e}="measured","The curve reaches a plateau, so the window is measured and K_d can be quoted.",'
                                     f'"No plateau, so window and K_d trade off against each other: quote K_d as an estimate. % bound uses the assumed window."))))', f_wrapb)
            ws.set_row(i0, 30)

        # ---------------- the K scan, far to the right
        ws.write(R_SCAN_H - 2, C_SCAN, "K scan = the working behind Step 8. For each of 321 trial K_d values the file works out the best window and "
                 "baseline and the sum of squared errors (SSE); the smallest SSE is the best fit, and the trials within the F-test limit give the 95% range. "
                 "One block per dataset slot (1 to 4); unused slots stay empty. Nothing to type.", f_note1)
        KW = {}                                   # K and window cells of each dataset, for the chart curves
        for li in range(NLAB):
            c0 = C_SCAN + 10 * li
            g_lo = G0 + li * (NLEV + 1)
            g_hi2 = g_lo + NLEV                           # includes the free-aptamer row
            NG, ZG = f"$T${g_lo}:$T${g_hi2}", f"$U${g_lo}:$U${g_hi2}"
            YG, QG = f"$V${g_lo}:$V${g_hi2}", f"$W${g_lo}:$W${g_hi2}"
            b0 = f"$D${g_hi2}"
            ws.write(R_SCAN_H - 1, c0, f"K scan — dataset {li + 1}", f_sub)
            for c, h in enumerate(["log10 K", "K (nM VP1)", "Sf", "Sff", "Sfy", "Window", "Baseline", "SSE", "K if inside 95%"]):
                ws.write(R_SCAN_H, c0 + c, h, f_h)
            ws.set_row(R_SCAN_H, 30)
            n_t, Sy, Syy = f"SUM({NG})", f"SUM({YG})", f"SUM({QG})"
            for i in range(nscan):
                r0, e = R_SCAN + i, R_SCAN + i + 1
                ws.write_number(r0, c0 + 0, round(-0.5 + 4.0 * i / (nscan - 1), 4), n3)
                ws.write_formula(r0, c0 + 1, f"=10^{col(c0)}{e}", n2)
                K = f"${col(c0 + 1)}{e}"
                f_ex = f"(2*{ZG}/((APTNM_{idx}+{ZG}+{K})+SQRT((APTNM_{idx}+{ZG}+{K})^2-4*APTNM_{idx}*{ZG})))"
                # No IF / IFERROR inside SUMPRODUCT: Excel only array-evaluates plain arithmetic there, and
                # returns 0 for the rest (LibreOffice evaluates both, which hid this). The terms cannot error:
                # the helper columns are numeric, K > 0, and (A+Z+K)^2 - 4AZ = (A-Z)^2 + K(2A+2Z+K) > 0.
                ws.write_formula(r0, c0 + 2, f"=SUMPRODUCT({NG}*{f_ex})", n3)
                ws.write_formula(r0, c0 + 3, f"=SUMPRODUCT({NG}*{f_ex}^2)", n3)
                ws.write_formula(r0, c0 + 4, f"=SUMPRODUCT({YG}*{f_ex})", n2)
                Sf, Sff, Sfy = f"${col(c0 + 2)}{e}", f"${col(c0 + 3)}{e}", f"${col(c0 + 4)}{e}"
                w_free = f"IFERROR(({Sfy}-{Sf}*{Sy}/{n_t})/({Sff}-{Sf}^2/{n_t}),0)"
                w_fix = f"IFERROR(({Sfy}-{b0}*{Sf})/{Sff},0)"
                ws.write_formula(r0, c0 + 5, f"=IF({n_t}=0,0,IF(BASEMODE_{idx}=2,{w_fix},{w_free}))", n1)
                W = f"${col(c0 + 5)}{e}"
                ws.write_formula(r0, c0 + 6, f"=IF({n_t}=0,0,IF(BASEMODE_{idx}=2,{b0},IFERROR(({Sy}-{W}*{Sf})/{n_t},0)))", n1)
                sse_free = f"({Syy}-{Sy}^2/{n_t})-{W}*({Sfy}-{Sf}*{Sy}/{n_t})"
                sse_fix = f"({Syy}-2*{b0}*{Sy}+{n_t}*{b0}^2)-({Sfy}-{b0}*{Sf})^2/{Sff}"
                ws.write_formula(r0, c0 + 7, f'=IF({n_t}=0,"",IFERROR(IF(BASEMODE_{idx}=2,{sse_fix},{sse_free}),""))', n2)
                ws.write_formula(r0, c0 + 8, f'=IFERROR(IF(${col(c0 + 7)}{e}<={col(c0)}${R_SCAN + nscan + 2},${col(c0 + 1)}{e},""),"")', n2)
            SCOL = lambda c: f"${col(c0 + c)}${R_SCAN + 1}:${col(c0 + c)}${R_SCAN + nscan}"
            base_r = R_SCAN + nscan
            mi = f"MATCH({col(c0)}${base_r + 1},{SCOL(7)},0)"
            rows = [("Smallest SSE", f'=IFERROR(MIN({SCOL(7)}),"")', n2),
                    ("SSE limit, 95%", f'=IFERROR({col(c0)}${base_r + 1}*(1+FINV(0.05,1,{col(c0)}${base_r + 8})/{col(c0)}${base_r + 8}),"")', n2),
                    ("Best K (nM VP1)", f'=IFERROR(INDEX({SCOL(1)},{mi}),"")', n2),
                    ("Window there", f'=IFERROR(INDEX({SCOL(5)},{mi}),"")', n1),
                    ("Baseline there", f'=IFERROR(INDEX({SCOL(6)},{mi}),"")', n1),
                    ("95% low (nM)", f'=IFERROR(MIN({SCOL(8)}),"")', n2),
                    ("95% high (nM)", f'=IFERROR(MAX({SCOL(8)}),"")', n2),
                    ("df", f"=MAX(1,{n_t}-IF(BASEMODE_{idx}=2,2,3))", n0),
                    ("Total sum of squares", f'=IFERROR({Syy}-{Sy}^2/{n_t},"")', n2)]
            for i, (lab, fml, fmt) in enumerate(rows):
                ws.write(base_r + i, c0 - 1, lab, f_note1)
                ws.write_formula(base_r + i, c0, fml, fmt)

            # fitted curve for the charts
            cv = C_CURVE + 3 * li
            ws.write(R_SCAN_H, cv, f"curve {li + 1}: VLP", f_h)
            ws.write(R_SCAN_H, cv + 1, "shift", f_h)
            Kb, Wb = f"{col(c0)}${base_r + 3}", f"{col(c0)}${base_r + 4}"
            KW[li] = (Kb, Wb)
            for i in range(NCURVE):
                r0, e = R_SCAN + i, R_SCAN + i + 1
                ws.write_number(r0, cv, round(0.1 * (1000 ** (i / (NCURVE - 1))), 4), n3)
                Z = f"(${col(cv)}{e}*NMPERUG_{idx})"
                ws.write_formula(r0, cv + 1,
                                 f'=IF(OR($B${R_K + 1 + li}=\"\",$B${R_K + 1 + li}<4),"",IFERROR({Wb}*2*{Z}/((APTNM_{idx}+{Z}+{Kb})'
                                 f'+SQRT((APTNM_{idx}+{Z}+{Kb})^2-4*APTNM_{idx}*{Z})),""))', n1)

        # ---------------- step 9: chart
        ws.merge_range(R_CHART - 2, 0, R_CHART - 2, 7, "STEP 9 — THE BINDING CURVE", f_band)
        ws.set_row(R_CHART - 2, 20)
        # Every chart series reads PLAIN NUMBERS. Excel treats a cell that returns "" as text: a text
        # X range turns into 1, 2, 3 ... and text Y values plot as 0. So a row with nothing to show is
        # parked at x = 1E-9, which is off the log axis (min 0.1) and is clipped, never drawn.
        ws.write(R_SCAN_H - 1, C_SAFE, "Chart data — plain numbers behind the Step 9 chart. Nothing to type. Unused rows are parked off the chart at x = 0.000000001.", f_sub)
        CM = f"CHARTMODE_{idx}"
        for li in range(NLAB):
            g_lo = G0 + li * (NLEV + 1)
            free_e = g_lo + NLEV
            cv = C_CURVE + 3 * li
            sc = C_SAFE + NSAFE * li
            k_e = R_K + 1 + li
            for c, h in enumerate([f"dataset {li + 1}: VLP", "y (mP or shift)", "SD", "tested from", "tested to",
                                   "fit, tested range: VLP", "fit, tested range: y", "fit below: VLP", "fit below: y",
                                   "fit above: VLP", "fit above: y", "free line: VLP", "free line: mP",
                                   "plateau line: VLP", "plateau line: y"]):
                ws.write(R_SCAN_H, sc + c, h, f_h)
            for k in range(NLEV):
                e = g_lo + k
                ok = f"AND(ISNUMBER($S{e}),IF({CM}=1,ISNUMBER($D{e}),ISNUMBER($J{e})))"
                # actual mP: free aptamer of run 1 + the shift, so a second run's dots sit on the same baseline
                ymp = f"IF(AND(ISNUMBER($J{e}),ISNUMBER($D${free_e})),$D${free_e}+$J{e},$D{e})"
                ws.write_formula(R_SCAN + k, sc, f"=IF({ok},$S{e},{PARK})", n_gen)
                ws.write_formula(R_SCAN + k, sc + 1, f"=IF({ok},IF({CM}=1,{ymp},$J{e}),0)", n2)
                ws.write_formula(R_SCAN + k, sc + 2, f"=IF({ok},IF(ISNUMBER($E{e}),$E{e},0),0)", n2)
            # The tested range is the lowest to the highest VLP amount that has a dot. The curve is drawn solid
            # inside it and dotted below and above it (an extrapolation, not data). Each piece has its own
            # log-spaced x grid that starts and ends exactly on the boundary, so the pieces join.
            XD = f"${col(sc)}${R_SCAN + 1}:${col(sc)}${R_SCAN + NLEV}"
            LO, HI = f"${col(sc + 3)}${R_SCAN + 1}", f"${col(sc + 4)}${R_SCAN + 1}"
            ws.write_formula(R_SCAN, sc + 3, f'=IFERROR(SMALL({XD},COUNTIF({XD},"<0.000001")+1),"")', n_gen)
            ws.write_formula(R_SCAN, sc + 4, f'=IF({LO}="","",MAX({XD}))', n_gen)
            Kb, Wb = KW[li]
            lift = f"IF(AND({CM}=1,ISNUMBER($H${k_e})),$H${k_e},0)"
            valid = f"AND(ISNUMBER({LO}),ISNUMBER({HI}),N($B${k_e})>=4,ISNUMBER({Kb}),ISNUMBER({Wb}))"
            pieces = ((5, LO, HI, "TRUE"), (7, "0.1", LO, f"{LO}>0.1"), (9, HI, "100", f"{HI}<100"))
            for k in range(NCURVE):
                for off, a, b, cond in pieces:
                    xc = f"${col(sc + off)}{R_SCAN + 1 + k}"
                    Z = f"({xc}*NMPERUG_{idx})"
                    ws.write_formula(R_SCAN + k, sc + off,
                                     f"=IF(AND({valid},{cond}),{a}*({b}/{a})^({k}/{NCURVE - 1}),{PARK})", n3)
                    ws.write_formula(R_SCAN + k, sc + off + 1,
                                     f"=IF(AND({valid},{cond}),IFERROR({Wb}*2*{Z}/((APTNM_{idx}+{Z}+{Kb})"
                                     f"+SQRT((APTNM_{idx}+{Z}+{Kb})^2-4*APTNM_{idx}*{Z}))+{lift},0),0)", n2)
            fv = f"AND({CM}=1,ISNUMBER($D${free_e}))"
            for k, xv in enumerate((0.1, 100)):
                ws.write_formula(R_SCAN + k, sc + 11, f"=IF({fv},{xv},{PARK})", n3)
                ws.write_formula(R_SCAN + k, sc + 12, f"=IF({fv},$D${free_e},0)", n2)
            # the fitted plateau (baseline + window), drawn only where the data actually reach one
            pl = f'$Y${k_e}="reached"'
            for k, xv in enumerate((0.1, 100)):
                ws.write_formula(R_SCAN + k, sc + 13, f"=IF({pl},{xv},{PARK})", n3)
                ws.write_formula(R_SCAN + k, sc + 14, f"=IF({pl},IF({CM}=1,N($H${k_e})+N($G${k_e}),N($G${k_e})),0)", n2)
        # caption: says what the dots are, and shouts when none can be drawn
        none_ok = "+".join(f'COUNTIF(${col(C_SAFE + NSAFE * li)}${R_SCAN + 1}:${col(C_SAFE + NSAFE * li)}${R_SCAN + NLEV},">0.01")'
                           for li in range(NLAB))
        ws.write_formula(R_CHART - 1, 0,
                         f'="Dots = mean of the wells at each VLP amount ("&IF({CM}=1,"actual mP","shift above the free aptamer")&"), bars = SD, solid line = best fit over the VLP amounts tested, dotted line = the same curve extended below and above them (a trend we assume, not measured)'
                         f'"&IF({CM}=1,", dashed line = free aptamer","")&". A dash-dot line = the fitted plateau, drawn only where the data reach one (status under the chart). Unused datasets are not drawn."'
                         f'&IF(({none_ok})=0,"   NO DOTS CAN BE DRAWN: "&IF({CM}=1,"the VLP amounts or the wells are missing from the map","the free-aptamer wells have no dataset name in the map")&" - see STEP 10.","")',
                         f_note1)
        ws.write_formula(0, 8,
                         f'=IF(N($C${R_CHK + 2})>0,"WARNING: "&$C${R_CHK + 2}&" problem(s) in the map - see STEP 10 at the bottom of this sheet",'
                         f'IF(N($C${R_CHK + 2 + FITCHK})>0,"WARNING: the K_d fit did not calculate - press Ctrl+Alt+F9, see STEP 10",""))',
                         F(bold=True, font_color="#C00000", font_size=11))
        ch = wb.add_chart({"type": "scatter"})
        for li in range(NLAB):            # legend names: blank, not "Column I", when a slot is unused
            ws.write_formula(R_CHART - 1, 25 + li,
                             f'=IF($G${R_SET + 2 + li}="",REPT(" ",{li + 1}),$G${R_SET + 2 + li})', f_note1)
        ws.write_formula(R_CHART - 1, 25 + NLAB, f'=IF({CM}=1,"mP (blank-subtracted)","Shift above free aptamer (mP)")', f_note1)
        for li in range(NLAB):
            sc = C_SAFE + NSAFE * li
            sd = f"={P}!${col(sc + 2)}${R_SCAN + 1}:${col(sc + 2)}${R_SCAN + NLEV}"
            ch.add_series({"name": [plates[idx], R_CHART - 1, 25 + li],
                           "categories": [plates[idx], R_SCAN, sc, R_SCAN + NLEV - 1, sc],
                           "values": [plates[idx], R_SCAN, sc + 1, R_SCAN + NLEV - 1, sc + 1],
                           "marker": {"type": "circle", "size": 8,
                                      "fill": {"color": PALETTE[li]}, "border": {"color": "#FFFFFF", "width": 1}},
                           "line": {"none": True},
                           # "X value" label: the VLP amount of each dot (Excel's name for it is showCatName).
                           # The x cells are formatted General, so 5.5 reads 5.5 and 28 reads 28.
                           "data_labels": {"value": False, "category": True, "position": "below",
                                           "font": {"size": 8, "color": "#555555", "rotation": -90}},
                           "y_error_bars": {"type": "custom", "plus_values": sd, "minus_values": sd,
                                            "line": {"color": PALETTE[li], "width": 1.25}}})
            for off, nm_, dash in ((5, "fit, tested range", None), (7, "fit, below tested range", "round_dot"),
                                   (9, "fit, above tested range", "round_dot")):
                ln = {"color": PALETTE[li], "width": 2.0}
                if dash:
                    ln["dash_type"] = dash
                ch.add_series({"name": f"{nm_} {li + 1}",
                               "categories": [plates[idx], R_SCAN, sc + off, R_SCAN + NCURVE - 1, sc + off],
                               "values": [plates[idx], R_SCAN, sc + off + 1, R_SCAN + NCURVE - 1, sc + off + 1],
                               "marker": {"type": "none"}, "smooth": True, "line": ln})
            ch.add_series({"name": f"free aptamer {li + 1}",
                           "categories": [plates[idx], R_SCAN, sc + 11, R_SCAN + 1, sc + 11],
                           "values": [plates[idx], R_SCAN, sc + 12, R_SCAN + 1, sc + 12],
                           "marker": {"type": "none"},
                           "line": {"color": PALETTE[li], "width": 1.25, "dash_type": "dash"}})
            ch.add_series({"name": f"fitted plateau {li + 1}",
                           "categories": [plates[idx], R_SCAN, sc + 13, R_SCAN + 1, sc + 13],
                           "values": [plates[idx], R_SCAN, sc + 14, R_SCAN + 1, sc + 14],
                           "marker": {"type": "none"},
                           "line": {"color": PALETTE[li], "width": 1.25, "dash_type": "long_dash_dot"}})
        ch.set_x_axis({"name": "VLP (ug/mL, log scale)", "log_base": 10, "min": 0.1, "max": 100,
                       "major_gridlines": {"visible": False}})
        ch.set_y_axis({"name": [plates[idx], R_CHART - 1, 25 + NLAB], "major_gridlines": {"visible": True}})
        ch.set_title({"name": "Binding on this plate"})
        ch.set_size({"width": 780, "height": 450})
        ch.set_legend({"position": "bottom", "delete_series": [6 * i + o for i in range(NLAB) for o in (1, 2, 3, 4, 5)]})
        ws.insert_chart(R_CHART, 0, ch)
        ws.write(R_CHART + 24, 0, "Plateau status", f_sub)
        for li in range(NLAB):
            nm_c = f"$G${R_SET + 2 + li}"
            ws.write_formula(R_CHART + 25 + li, 0,
                             f'=IF({nm_c}="","",{nm_c}&": "&IF($Z${R_K + 1 + li}="","only one or a few VLP amounts, no curve fitted",$Z${R_K + 1 + li}))', f_bold)

        # ---------------- step 10: checks
        ws.merge_range(R_CHK - 2, 0, R_CHK - 2, 7, "STEP 10 — QUALITY CHECKS", f_band)
        ws.set_row(R_CHK - 2, 20)
        for c, h in zip((0, 2, 3, 4), ("Check", "Value", "Verdict", "What it means")):
            ws.write(R_CHK, c, h, f_h)
        ws.set_row(R_CHK, 30)
        free_sds = ",".join(f"$E${G0 + li * (NLEV + 1) + NLEV}" for li in range(NLAB))
        nS = f'COUNTIF({RR("D")},"S")+COUNTIF({RR("D")},"A")'
        vg = f"$B${R_VLP + 1}:$M${R_VLP + 8}"
        # a second run needs its own free-aptamer wells (one per level) and its own blank wells
        run_prob = (f'SUMPRODUCT(ISNUMBER({GR("X")})*({GR("X")}>1)*({GR("Y")}=0))'
                    f'+SUMPRODUCT((({RR("D")}="S")+({RR("D")}="A"))*({RR("AD")}>1)'
                    f'*(COUNTIFS({RR("D")},"B",{RR("AD")},{RR("AD")})+COUNTIFS({RR("D")},"AB",{RR("AD")},{RR("AD")})=0))')
        too_many_lv = f'IFERROR(IF(ISNUMBER(LARGE({vg},COUNTIF({vg},">="&${col(C_LEV)}${R_SCAN + NLEV})+1)),1,0),0)'
        fit_empty = "=" + "+".join(
            f'IF(AND(N($B${R_K + 1 + li})>=4,MAX(${col(C_SCAN + 10 * li + 3)}${R_SCAN + 1}:${col(C_SCAN + 10 * li + 3)}${R_SCAN + nscan})<=0),1,0)'
            for li in range(NLAB))
        checks = [
            ("Map complete (problems found)",
             f'=IF({nS}=0,"",SUMPRODUCT(({RR("D")}="S")*({RR("E")}=""))'
             f'+SUMPRODUCT((({RR("D")}="S")+({RR("D")}="A"))*({RR("F")}=""))'
             f'+MAX(0,MAX({RR("Y")})-{NLAB})+IF(${col(C_LEV)}${R_SCAN + NLEV}="",0,{too_many_lv})+{run_prob})',
             '=IF(C{r}="","",IF(C{r}=0,"Pass","Fail"))',
             f"Counts aptamer + VLP wells with no VLP amount, aptamer wells with no dataset name, datasets beyond the {NLAB} a plate sheet holds, and VLP levels beyond the {NLEV} this file was built for (ask for a file with more levels). For a second run (Run grid) it also counts levels with no free-aptamer wells of their own run, and run wells with no blank wells of their own run. Anything above 0 means part of the plate is being ignored or measured against the wrong reference."),
            ("Fluorescein wells (mP)", f'=IFERROR(AVERAGEIFS({RR("N")},{RR("D")},"F"),"")',
             '=IF(C{r}="","no fluorescein wells",C{r}-20)',
             "Free fluorescein should read about 20 mP at the right G. The number on the right is how far this plate sits from 20 "
             "(negative = below). It is reported, not graded: the reading depends on the G factor and on the dye and NaOH stock, "
             "so a large gap is a reason to check those, not a reason to reject the plate.", "num"),
            ("Free aptamer SD (mP)", f'=IFERROR(MEDIAN({free_sds}),"")',
             '=IF(C{r}="","",IF(C{r}<=8,"Pass",IF(C{r}<=15,"Caution","Fail")))',
             "The baseline every shift is measured from. Above about 8 mP the small shifts cannot be trusted."),
            ("Median replicate SD (mP)", f'=IFERROR(MEDIAN({GR("E")}),"")',
             '=IF(C{r}="","",IF(C{r}<=10,"Pass",IF(C{r}<=20,"Caution","Fail")))',
             "How much the wells of a group disagree. Twice this is the detection floor the verdict uses."),
            ("Detection floor (mP)", f"=FLOOR_{idx}", '=""',
             "A shift smaller than this is not called real on this plate, however small the p value."),
            ("Wells dropped", f'=COUNTIFS({RR("D")},"S",{RR("T")},0)+COUNTIFS({RR("D")},"A",{RR("T")},0)',
             '=IF(C{r}=0,"Pass",IF(C{r}<=3,"Caution","Fail"))',
             "Wells whose intensity sits far from their replicates, plus any you marked with x."),
            ("Wells on a tier 2 or 3 blank", f'=COUNTIF({RR("K")},">1")',
             '=IF(C{r}=0,"Pass","Caution")',
             "Wells with no blank at their own VLP amount, so a more general blank was used. Normal on a pre-test."),
            ("Signal over blank", f'=IFERROR(AVERAGEIFS({RR("O")},{RR("D")},"A",{RR("T")},1)'
                                  f'/(GF_{idx}*POOLPAR_{idx}+2*POOLPERP_{idx}),"")',
             '=IF(C{r}="","",IF(C{r}>=2,"Pass",IF(C{r}>=1.5,"Caution","Fail")))',
             "How bright the free aptamer is against the background. Below 2 the plate is underpowered."),
            ("Fit calculated (datasets with an empty K scan)", fit_empty,
             '=IF(C{r}="","",IF(C{r}=0,"Pass","Fail"))',
             "Counts datasets that have a titration but whose K scan summed to nothing, which means the program did not calculate the fit. Press Ctrl+Alt+F9; if it stays above 0, the K_d and the curve on this sheet cannot be trusted."),
            ("Blank changes with VLP", f'=IFERROR(SLOPE($I${G0}:$I${G0 + NLEV - 1},$B${G0}:$B${G0 + NLEV - 1}),"")',
             '=""',
             "For information: if the background climbs steeply with VLP, the matched blank is doing real work."),
        ]
        for i, chk in enumerate(checks):
            lab, val, verd, note = chk[:4]
            vfmt = f_ctrnum if (len(chk) > 4 and chk[4] == "num") else f_ctr
            r0, e = R_CHK + 1 + i, R_CHK + 2 + i
            ws.write(r0, 0, lab, f_txt)
            ws.write_formula(r0, 2, val, n2)
            ws.write_formula(r0, 3, verd.format(r=e), vfmt)
            ws.merge_range(r0, 4, r0, 10, note, f_note)
            ws.set_row(r0, 26)
        for fmt, word in ((f_pass, "Pass"), (f_warn, "Caution"), (f_fail, "Fail")):
            ws.conditional_format(R_CHK + 1, 3, R_CHK + len(checks), 3,
                                  {"type": "cell", "criteria": "==", "value": f'"{word}"', "format": fmt})

    for i, p in enumerate(plates):
        plate_sheet(S[p], i)

    # ============================================================ Compare
    cs = S["Compare"]
    cs.set_column("A:A", 22)
    cs.set_column("B:B", 16)
    cs.set_column("C:I", 13)
    cs.set_column("J:J", 21)
    cs.set_column("K:K", 38)
    cs.set_column("L:L", 18)
    cs.write(0, 0, "Compare the experiments", f_title)
    cs.write(1, 0, "Every dataset from every plate sheet. Empty rows are unused slots. The chart below shows eight of them — it picks the first eight by itself, and you can type a different dataset name over any of the yellow cells in row 1, far to the right, to swap one in.", f_note1)
    cs.write(2, 6, "Compare at this VLP (ug/mL):", f_note1)
    cs.write(2, 9, compare_vlp, f_innum)
    wb.define_name("CMPVLP", "=Compare!$J$3")
    cs.write(2, 0, "Chart y-axis: 1 = actual mP, 2 = shift above the free aptamer", f_note1)
    cs.write(2, 4, 1, f_inctr)
    wb.define_name("CMPMODE", "=Compare!$E$3")
    for c, h in enumerate(["Dataset", "Experiment", "K_d (ug/mL)", "95% from", "95% to", "Window (mP)",
                           "VLP amounts", "Shift there", "% bound there", "Verdict there", "What this fit means", "Plateau?"]):
        cs.write(3, c, h, f_h)
    cs.set_row(3, 46)
    rowi, slots = 4, []
    for pi in range(nplates):
        P = f"'{plates[pi]}'"
        for li in range(NLAB):
            e = rowi + 1
            g_lo = R_G + 1 + li * (NLEV + 1)
            g_hi = g_lo + NLEV - 1
            k_e = R_K + 1 + li
            cs.write_formula(rowi, 0, f'=IF({P}!$G${R_SET + 2 + li}="","",{P}!$G${R_SET + 2 + li})', F(border=1))
            cs.write_formula(rowi, 1, f'=IF($A{e}="","",{P}!$C${R_SET + 1})', F(border=1))
            # K_d is shown only where the curve has a plateau, as on Start here; without one the number is
            # just wherever the fit happened to stop (often the edge of the scan) and gets misquoted
            cs.write_formula(rowi, 2, f'=IF($A{e}="","",IF({P}!$L${k_e}="measured",{P}!$D${k_e},'
                                      f'IF(N({P}!$B${k_e})>=4,"not pinned down","")))', n2)
            for c, src in ((3, "E"), (4, "F")):           # the 95% range follows K_d: shown only where K_d is
                cs.write_formula(rowi, c, f'=IF($A{e}="","",IF({P}!$L${k_e}="measured",{P}!${src}${k_e},'
                                          f'IF(N({P}!$B${k_e})>=4,"—","")))', n2)
            for c, src, fmt in ((5, "C", n1), (6, "B", n0)):
                cs.write_formula(rowi, c, f'=IF($A{e}="","",{P}!${src}${k_e})', fmt)
            look = f'MATCH(CMPVLP,{P}!$B${g_lo}:$B${g_hi},0)'
            for c, src, fmt in ((7, "J", n1), (8, "O", pct0), (9, "P", F(border=1))):
                cs.write_formula(rowi, c, f'=IF($A{e}="","",IFERROR(INDEX({P}!${src}${g_lo}:${src}${g_hi},{look}),"—"))', fmt)
            cs.write_formula(rowi, 10, f'=IF($A{e}="","",{P}!$M${k_e})', f_wrapb)
            cs.write_formula(rowi, 11, f'=IF($A{e}="","",{P}!$Y${k_e})', f_wrapb)
            cs.set_row(rowi, 40)
            slots.append((plates[pi], li, rowi))
            rowi += 1
    cs.write(rowi + 1, 0, "A dash means that VLP amount was not used on that plate.", f_note1)

    # ---- behind the chart: every dataset of every plate gathered onto this sheet, so the
    #      combined chart can show any eight of them without volatile INDIRECT references
    NSLOT = nplates * NLAB
    C_SN = 20                              # slot names, then a 1..n counter for the used ones
    C_CX = C_SN + 3                        # (C_SN + 2 holds each slot's fitted baseline in mP)
    #                                        curve pieces, one column per slot: x then y for each of the three pieces
    #                                        (tested range, below it, above it), then the plateau line x, y
    C_GN = C_CX + 8 * NSLOT                # stacked group rows: name, VLP, shift, SE, actual mP
    C_PK = C_GN + 6                        # eight chart slots, eleven columns each: dots x,y,sd + three curve pieces + plateau line
    PKW = 11
    cs.write(0, C_SN, "Behind the chart — nothing to type here. The yellow cells to the right pick what the chart shows.", f_note1)
    for s_i, (pname, li, _r) in enumerate(slots):
        Q = f"'{pname}'"
        g = f"{Q}!$G${R_SET + 2 + li}"
        nm = f'=IF({g}="","",{g})'   # an empty dataset cell reads back as 0, not blank
        cs.write_formula(1 + s_i, C_SN, nm, f_note1)
        cs.write_formula(1 + s_i, C_SN + 1,
                         f'=IF(${col(C_SN)}${2 + s_i}="","",'
                         f'SUMPRODUCT((LEN(${col(C_SN)}$2:${col(C_SN)}${2 + s_i})>0)*1))', n0)
        sc_ = C_SAFE + NSAFE * li
        cs.write_formula(1 + s_i, C_SN + 2, f'=IF(ISNUMBER({Q}!$H${R_K + 1 + li}),{Q}!$H${R_K + 1 + li},0)', n2)
        for k in range(NCURVE):
            for q_ in range(6):
                src_ = f"{Q}!${col(sc_ + 5 + q_)}${R_SCAN + 1 + k}"
                if q_ % 2 == 0:
                    cs.write_formula(1 + k, C_CX + q_ * NSLOT + s_i, f"={src_}", n3)
                else:
                    # this chart plots the shift above the free aptamer, but the plate chart may be in actual mP:
                    # take the baseline lift back off (only for rows that are really drawn, x above the parking value)
                    lift_ = f"IF(AND(CHARTMODE_{s_i // NLAB}=1,ISNUMBER({Q}!$H${R_K + 1 + li})),{Q}!$H${R_K + 1 + li},0)"
                    cs.write_formula(1 + k, C_CX + q_ * NSLOT + s_i,
                                     f"=IF({Q}!${col(sc_ + 4 + q_)}${R_SCAN + 1 + k}>0.01,{src_}-{lift_},0)", n2)
        for k in range(2):                                   # the plateau line has two points
            lift_ = f"IF(AND(CHARTMODE_{s_i // NLAB}=1,ISNUMBER({Q}!$H${R_K + 1 + li})),{Q}!$H${R_K + 1 + li},0)"
            cs.write_formula(1 + k, C_CX + 6 * NSLOT + s_i, f"={Q}!${col(sc_ + 13)}${R_SCAN + 1 + k}", n3)
            cs.write_formula(1 + k, C_CX + 7 * NSLOT + s_i,
                             f"=IF({Q}!${col(sc_ + 13)}${R_SCAN + 1 + k}>0.01,{Q}!${col(sc_ + 14)}${R_SCAN + 1 + k}-{lift_},0)", n2)
        g_lo = R_G + 1 + li * (NLEV + 1)
        for k in range(NLEV):
            r = 1 + s_i * NLEV + k
            cs.write_formula(r, C_GN, nm, f_note1)
            for cc_, src in ((1, "B"), (2, "J"), (3, "E")):
                cs.write_formula(r, C_GN + cc_, f"={Q}!${src}${g_lo + k}", n2)
            # actual mP of the level: the run-1 free aptamer plus the shift
            cs.write_formula(r, C_GN + 4, f'=IFERROR(IF(ISNUMBER({Q}!$J${g_lo + k}),{Q}!$D${g_lo + NLEV}+{Q}!$J${g_lo + k},""),"")', n2)

    RSN = f"${col(C_SN)}$2:${col(C_SN)}${1 + NSLOT}"
    RCNT = f"${col(C_SN + 1)}$2:${col(C_SN + 1)}${1 + NSLOT}"
    RGN = f"${col(C_GN)}$2:${col(C_GN)}${1 + NSLOT * NLEV}"
    RCP = lambda q_: f"${col(C_CX + q_ * NSLOT)}$2:${col(C_CX + (q_ + 1) * NSLOT - 1)}${1 + NCURVE}"
    GV = lambda o: f"${col(C_GN + o)}$2:${col(C_GN + o)}${1 + NSLOT * NLEV}"
    RBASE = f"${col(C_SN + 2)}$2:${col(C_SN + 2)}${1 + NSLOT}"

    cc = wb.add_chart({"type": "scatter"})
    for j in range(8):
        c0 = C_PK + PKW * j
        pk = f"${col(c0)}$1"
        cs.write_formula(0, c0, f'=IFERROR(INDEX({RSN},MATCH({j + 1},{RCNT},0)),"")', f_in)
        cs.write_formula(0, c0 + 1, f'=IF({pk}="",REPT(" ",{j + 1}),{pk})', f_note1)
        mrow, mcol = f"MATCH({pk},{RGN},0)", f"MATCH({pk},{RSN},0)"
        # plain numbers only: a row with nothing to show is parked off the chart (see Step 9)
        for k in range(NLEV):
            vx, vy, vs = (f"INDEX({GV(o)},{mrow}+{k})" for o in (1, 2, 3))
            vy = f"IF(CMPMODE=1,INDEX({GV(4)},{mrow}+{k}),{vy})"
            ok = f"AND(ISNUMBER({vx}),ISNUMBER({vy}))"
            cs.write_formula(1 + k, c0, f"=IFERROR(IF({ok},{vx},{PARK}),{PARK})", n3)
            cs.write_formula(1 + k, c0 + 1, f"=IFERROR(IF({ok},{vy},0),0)", n2)
            cs.write_formula(1 + k, c0 + 2, f"=IFERROR(IF({ok},IF(ISNUMBER({vs}),{vs},0),0),0)", n2)
        for k in range(NCURVE):
            for q_ in range(3):
                fx = f"INDEX({RCP(2 * q_)},{k + 1},{mcol})"
                fy = f"INDEX({RCP(2 * q_ + 1)},{k + 1},{mcol})+IF(CMPMODE=1,INDEX({RBASE},{mcol}),0)"
                ok = f"AND(ISNUMBER({fx}),ISNUMBER({fy}))"
                cs.write_formula(1 + k, c0 + 3 + 2 * q_, f"=IFERROR(IF({ok},{fx},{PARK}),{PARK})", n3)
                cs.write_formula(1 + k, c0 + 4 + 2 * q_, f"=IFERROR(IF({ok},{fy},0),0)", n2)
        for k in range(2):                                   # plateau line: only datasets that reach one have x above the parking value
            fx = f"INDEX({RCP(6)},{k + 1},{mcol})"
            fy = f"INDEX({RCP(7)},{k + 1},{mcol})+IF(CMPMODE=1,INDEX({RBASE},{mcol}),0)"
            ok = f"AND(ISNUMBER({fx}),ISNUMBER({fy}))"
            cs.write_formula(1 + k, c0 + 9, f"=IFERROR(IF({ok},{fx},{PARK}),{PARK})", n3)
            cs.write_formula(1 + k, c0 + 10, f"=IFERROR(IF({ok},{fy},0),0)", n2)
        clr = PALETTE[j % len(PALETTE)]
        cn = "Compare"
        cc.add_series({"name": [cn, 0, c0 + 1],
                       "categories": [cn, 1, c0, NLEV, c0],
                       "values": [cn, 1, c0 + 1, NLEV, c0 + 1],
                       "marker": {"type": "circle", "size": 8, "fill": {"color": clr}, "border": {"color": "#FFFFFF", "width": 1}},
                       "line": {"none": True},
                       "y_error_bars": {"type": "custom",
                                        "plus_values": f"=Compare!${col(c0 + 2)}$2:${col(c0 + 2)}${1 + NLEV}",
                                        "minus_values": f"=Compare!${col(c0 + 2)}$2:${col(c0 + 2)}${1 + NLEV}",
                                        "line": {"color": clr}}})
        for q_, dash in enumerate((None, "round_dot", "round_dot")):
            ln = {"color": clr, "width": 2.0}
            if dash:
                ln["dash_type"] = dash
            cc.add_series({"name": f"fit {j + 1}.{q_ + 1}",
                           "categories": [cn, 1, c0 + 3 + 2 * q_, NCURVE, c0 + 3 + 2 * q_],
                           "values": [cn, 1, c0 + 4 + 2 * q_, NCURVE, c0 + 4 + 2 * q_],
                           "marker": {"type": "none"}, "smooth": True, "line": ln})
        cc.add_series({"name": f"fitted plateau {j + 1}",
                       "categories": [cn, 1, c0 + 9, 2, c0 + 9],
                       "values": [cn, 1, c0 + 10, 2, c0 + 10],
                       "marker": {"type": "none"}, "line": {"color": clr, "width": 1.25, "dash_type": "long_dash_dot"}})
    cs.write(0, C_PK - 1, "Chart picks:", f_sub)
    cs.write_formula(1, C_PK - 1, '=IF(CMPMODE=1,"mP (blank-subtracted)","Shift above free aptamer (mP)")', f_note1)
    cc.set_x_axis({"name": "VLP (ug/mL, log scale)", "log_base": 10, "min": 0.1, "max": 100,
                   "major_gridlines": {"visible": False}})
    cc.set_y_axis({"name": [cn, 1, C_PK - 1], "major_gridlines": {"visible": True}})
    cc.set_title({"name": "All experiments on one scale"})
    cc.set_size({"width": 920, "height": 540})
    cc.set_legend({"position": "bottom", "delete_series": [5 * i + o for i in range(8) for o in (1, 2, 3, 4)]})
    cs.insert_chart(rowi + 3, 0, cc)

    # ============================================================ Start here
    sh = S["Start here"]
    sh.set_column("A:A", 30)
    sh.set_column("B:B", 76)
    sh.set_column("C:C", 14)
    sh.set_column("D:D", 21)
    sh.set_column("E:F", 14)
    sh.set_column("G:G", 18)
    sh.set_column("H:H", 20)
    sh.write(0, 0, "FP analysis workbook", f_title)
    sh.write(1, 0, "One sheet per experiment. Fill a plate sheet in from the top; everything below looks after itself.", f_note1)
    sh.write(3, 0, "What to do", f_sub)
    for i, (a, b) in enumerate([
            ("1. Settings", "Name the experiment and type the G factor and the aptamer concentration. Dataset names and VLP amounts are read from the map in step 3, so there is nothing to type for them."),
            ("2. Paste", "Paste the two raw 8x12 tables from the Tecan export: parallel first, then perpendicular."),
            ("3. Map", "Mark every well: its role, its VLP amount, and which dataset it belongs to. The dataset names and VLP levels in the settings fill themselves in from this. Wells copied from a second plate or day get 2 in the Run grid: each run is compared with its own free aptamer."),
            ("4. Read it off", "Step 7 says whether each dataset binds and by how much. Step 8 gives K_d wherever there is a titration."),
            ("5. Compare", "The Compare sheet puts every dataset into one table and one chart.")]):
        sh.write(4 + i, 0, a, f_bold)
        sh.write(4 + i, 1, b, f_txt)
        sh.set_row(4 + i, 26)
    sh.write(10, 0, "Colours", f_sub)
    for i, (a, b, fm) in enumerate([("Yellow", "you type it", f_in), ("Blue text", "a number you typed or pasted", F(font_color="#0000FF")),
                                    ("Black", "a formula", F()), ("Red row", "a well left out of the averages", F(bg_color="#F8D7D2")),
                                    ("Blue fill", "a result worth quoting", F(bg_color="#DDEBF7"))]):
        sh.write(11 + i, 0, a, fm)
        sh.write(11 + i, 1, b, f_txt)
    sh.write(17, 0, "Every dataset in this file", f_sub)
    for c, h in enumerate(["Dataset", "Experiment", "At VLP (ug/mL)", "Binds?", "Shift (mP)", "% bound", "K_d (ug/mL)", "Plateau reached?"]):
        sh.write(18, c, h, f_h)
    sh.set_row(18, 30)
    for i, (pn, li, crow) in enumerate(slots):
        r0, e, ce = 19 + i, 20 + i, crow + 1
        Q = f"'{pn}'"
        g_lo = R_G + 1 + li * (NLEV + 1)
        g_hi = g_lo + NLEV - 1
        SS = f"{Q}!$S${g_lo}:$S${g_hi}"            # VLP, but only where it was measured
        top = f"LARGE({SS},1)"
        at = lambda c_: f'IFERROR(INDEX({Q}!${c_}${g_lo}:${c_}${g_hi},MATCH({top},{SS},0)),"")'
        sh.write_formula(r0, 0, f'=IF(Compare!$A{ce}="","",Compare!$A{ce})', F(border=1))
        sh.write_formula(r0, 1, f'=IF($A{e}="","",Compare!$B{ce})', F(border=1))
        sh.write_formula(r0, 2, f'=IF($A{e}="","",IFERROR({top},""))', n1)
        sh.write_formula(r0, 3, f'=IF($A{e}="","",{at("P")})', keyt)
        sh.write_formula(r0, 4, f'=IF($A{e}="","",{at("J")})', n1)
        sh.write_formula(r0, 5, f'=IF($A{e}="","",{at("O")})', pct0)
        sh.write_formula(r0, 7, f'=IF($A{e}="","",Compare!$L{ce})', f_ctr)
        k_e = R_K + 1 + li          # only quote K_d where the curve actually pins it down
        sh.write_formula(r0, 6, f'=IF($A{e}="","",IF({Q}!$L${k_e}="measured",Compare!$C{ce},'
                                f'IF(N({Q}!$B${k_e})>=4,"not pinned down","")))', n2)
    sh.write(19 + len(slots) + 1, 0,
             "Each dataset is read at the highest VLP amount it was actually measured at, which is the "
             "strongest evidence that plate holds. K_d is blank unless that dataset had a titration. "
             "To compare every dataset at one common VLP amount instead, use the Compare sheet.", f_note1)

    # ============================================================ Glossary
    gl = S["Glossary"]
    gl.set_column("A:A", 28)
    gl.set_column("B:B", 88)
    gl.set_column("C:C", 18)
    gl.write(0, 0, "The words this file uses", f_title)
    for c, h in enumerate(["Term", "In plain words", "Where"]):
        gl.write(2, c, h, f_h)
    terms = [
        ("Role", "What a well holds: S = aptamer + VLP, B = VLP only, A = aptamer alone, AB = aptamer buffer, F = fluorescein, FB = NaOH, VB = VLP buffer.", "Step 2"),
        ("Dataset", "One aptamer or condition. A plate can carry several; each gets its own free aptamer, verdict and curve.", "Step 2"),
        ("Background", "What a well reads with no aptamer in it: buffer, plate and VLP scatter. Taken off each channel separately, before mP.", "Step 4"),
        ("Matched blank", "A blank taken from wells at the same VLP amount rather than one average for the whole plate. VLP scatters light, so the background grows with it.", "Step 4"),
        ("Blank tier", "1 = blank wells of the same dataset at that VLP. 2 = any blank well at that VLP. 3 = the median of every blank well, used only if neither exists. AB = the aptamer-buffer wells, used for the aptamer-alone wells when that setting is 2.", "Step 4"),
        ("G factor", "Instrument correction that makes the two channels equally sensitive. Applied to the raw parallel counts.", "Settings"),
        ("mP", "Polarization x 1000. A free aptamer tumbles fast and reads low; bound to a VLP it tumbles slowly and reads high.", "Step 5"),
        ("Total intensity", "All the light from a well: G x parallel + 2 x perpendicular. A drop on binding means the dye is partly quenched.", "Step 5"),
        ("Shift", "Mean mP of aptamer + VLP minus the mean mP of that dataset's own free aptamer. This is the binding signal.", "Step 6"),
        ("SD", "How far one well typically sits from its group's average.", "Step 6"),
        ("SEM", "How well the average itself is known: SD divided by the square root of the number of wells. Always smaller than SD.", "Step 6"),
        ("Welch t-test", "Asks whether a shift could be chance. It does not assume the two groups scatter equally, which matters because free-aptamer wells are usually tighter.", "Step 7"),
        ("p", "The chance of a shift this big if there were no binding at all. Below 0.05 is the usual line.", "Step 7"),
        ("Detection floor", "Twice the median replicate SD of the plate. A shift below it is not called real even when p is small, because the plate cannot resolve it.", "Step 7"),
        ("Verdict", "no binding detected = the shift could be chance (p 0.05 or more) or is smaller than the detection floor. weak = real but under 10 % bound. binds = real and 10 % bound or more.", "Step 7"),
        ("K scan", "The working behind K_d. The file tries 321 trial K_d values; for each it finds the best window and baseline and adds up the squared gaps between the dots and the curve (SSE). The smallest SSE is the best fit; trials within the F-test limit give the 95% range. One block per dataset, from column AE on each plate sheet. Nothing to type.", "Step 8"),
        ("SSE", "Sum of squared errors: how far the dots sit from a trial curve, squared and added up. Smaller is a better fit.", "Step 8"),
        ("Window", "The mP distance between free aptamer and fully bound aptamer. % bound = shift divided by the window.", "Steps 7, 8"),
        ("Run", "One plate or one day. Wells copied from a second plate onto the same sheet get 2 in the Run grid. Each run is compared with the free-aptamer wells of its own run and blanked with its own blank wells, because the free aptamer and the counts can differ from day to day. The curve is then fitted through all runs together.", "Step 2"),
        ("Plateau", "The curve flattening at high VLP, so the shift stops growing. Without it the window can only be assumed, and K_d becomes an estimate. The file calls a plateau reached only when the two highest VLP amounts give the same shift (within 5 %); the chart then draws a dash-dot line at the fitted maximum. Otherwise it says how far up its own curve the top amount sits.", "Step 8, Step 9"),
        ("K_d", "The VLP amount at which half the aptamer is bound. Smaller means tighter. It is an apparent value here, because a VLP carries many sites.", "Step 8"),
        ("Ligand depletion", "A tight aptamer uses up a real share of the sites, so free VLP is less than the amount added. The fit allows for this.", "Step 8"),
        ("Baseline", "Where the fitted curve starts: fitted, or forced to the measured free aptamer. The choice can move K_d, so the file always says which was used.", "Step 8"),
        ("SSE", "Sum of squared residuals: how far the curve misses the points in total. The best curve has the smallest.", "Step 8"),
        ("R squared", "The share of the variation in the data the curve explains. 1 is perfect, 0 is no better than a flat line.", "Step 8"),
        ("95% range", "The K_d values that fit nearly as well as the best one. A wide range means K_d is not pinned down.", "Step 8"),
    ]
    for i, (a, b, c) in enumerate(terms):
        gl.write(3 + i, 0, a, f_bold)
        gl.write(3 + i, 1, b, f_txt)
        gl.write(3 + i, 2, c, f_note1)
        gl.set_row(3 + i, 28)

    wb.close()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--plates", type=int, default=6)
    ap.add_argument("--scan", type=int, default=321)
    ap.add_argument("--levels", type=int, default=24, help="most VLP levels one plate sheet can hold")
    a = ap.parse_args()
    print("wrote", build(a.out, a.plates, a.scan, nlev=a.levels))
