#!/usr/bin/env python3
"""Simple one-plate FP analysis template (fixed map), every step a visible formula.

  python3 -I make_plate_template.py OUT.xlsx [--raw TECAN.xlsx] [--g 1.062] [--apt-nM 5] [--window 236]
                                    [--label Buf-2] [--series 28,14,7,...]

Sheets: How_to_use, Settings, Paste_Raw, Plate_Map, Calc, Results (with chart), Fit.
Then run the xlsx skill's scripts/recalc.py TWICE so the formula values are stored.
"""
import argparse, sys
from pathlib import Path
import numpy as np, xlsxwriter
from openpyxl import load_workbook
from xlsxwriter.utility import xl_col_to_name as cn

LET = "ABCDEFGH"
DEFAULT_SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]   # plate order: A1-A3 first


def read_raw(path):
    rows = [list(r) for r in load_workbook(path, data_only=True).worksheets[0].iter_rows(values_only=True)]
    out = {}
    for name in ("Rawdata (parallel)", "Rawdata (perpendicular)"):
        t = {}
        for i, r in enumerate(rows):
            if r and r[0] == name:
                for rr in rows[i + 2:i + 10]:
                    for j in range(12):
                        if isinstance(rr[1 + j], (int, float)): t[(LET.index(rr[0]), j)] = rr[1 + j]
                break
        out[name] = t
    return out["Rawdata (parallel)"], out["Rawdata (perpendicular)"]


def default_role(r, c):          # r 0..7, c 0..11
    if r <= 2: return "S"
    if r in (3, 4): return "B"
    if r == 5:
        return "F" if c < 3 else "FB" if c < 6 else "AB" if c < 9 else "A"
    if r == 6:
        return "VB" if c < 3 else "U" if c < 6 else "-"
    return "-"


def strip_cached_values(path):
    """xlsxwriter stores 0 as the cached value of every formula; LibreOffice then keeps stale errors.
    Remove the cached <v> of formula cells so a single recalc.py run computes everything cleanly."""
    import re, zipfile, shutil, tempfile, os
    tmp = tempfile.mktemp(suffix=".xlsx")
    pat = re.compile(r'(<c r="[A-Z]+\d+"[^>]*?)( t="(?:str|e|b)")?([^>]*>)(<f[^>]*>.*?</f>|<f[^>]*/>)<v>[^<]*</v>')
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename.startswith("xl/worksheets/sheet"):
                data = pat.sub(lambda m: m.group(1) + m.group(3) + m.group(4), data.decode("utf-8")).encode("utf-8")
            zo.writestr(it, data)
    shutil.move(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--raw", default=None)
    ap.add_argument("--g", type=float, default=1.062); ap.add_argument("--apt-nM", type=float, default=5.0)
    ap.add_argument("--window", type=float, default=None); ap.add_argument("--label", default="Buf-2 (example plate)")
    ap.add_argument("--series", default=None)
    a = ap.parse_args()
    series = [float(x) for x in a.series.split(",")] if a.series else DEFAULT_SERIES
    PAR, PERP = read_raw(a.raw) if a.raw else ({}, {})

    wb = xlsxwriter.Workbook(a.out, {"default_format_properties": {"font_name": "Arial", "font_size": 10}})
    F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, **k})
    DARK = "#1F4E79"
    f_title = F(bold=True, font_size=15, font_color=DARK); f_sub = F(bold=True, font_color=DARK, font_size=11)
    f_h = F(bold=True, font_color="white", bg_color="#2E75B6", text_wrap=True, valign="vcenter", align="center", border=1)
    f_txt = F(text_wrap=True, valign="top"); f_note = F(italic=True, font_color="#555555", text_wrap=True, valign="top")
    f_in = F(font_color="#0000FF", bg_color="#FFF2CC", border=1); f_in3 = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, num_format="0.000")
    f_inum = F(font_color="#0000FF", bg_color="#FFF2CC", border=1, num_format="0.0##")
    f_data0 = F(font_color="#0000FF", num_format="#,##0"); f_bold = F(bold=True)
    n0, n1, n2, n3, n4 = (F(num_format=x) for x in ("#,##0", "0.0", "0.00", "0.000", "0.0000"))
    key2 = F(bold=True, font_color=DARK, num_format="0.00", bg_color="#DDEBF7", border=1)
    key1 = F(bold=True, font_color=DARK, num_format="0.0", bg_color="#DDEBF7", border=1)
    f_pass = F(bold=True, font_color="#006100", bg_color="#C6EFCE"); f_warn = F(bold=True, font_color="#9C5700", bg_color="#FFEB9C")
    f_fail = F(bold=True, font_color="#9C0006", bg_color="#FFC7CE")
    f_note1 = F(italic=True, font_color="#555555")
    f_ctr = F(align="center", border=1, bg_color="#F2F2F2")
    roles = {"S": "#DDEBF7", "B": "#FCE4D6", "A": "#E2EFDA", "F": "#FFF2CC", "FB": "#FFF9E5", "AB": "#EDEDED", "VB": "#EDEDED", "U": "#FFFFFF", "-": "#FFFFFF"}
    f_role = {k: F(bg_color=v, align="center", border=1, font_color="#0000FF", bold=True) for k, v in roles.items()}

    names = ["How_to_use", "Settings", "Paste_Raw", "Plate_Map", "Calc", "Results", "Fit"]
    S = {n: wb.add_worksheet(n) for n in names}
    for w in S.values(): w.hide_gridlines(2)
    S["How_to_use"].set_tab_color(DARK); S["Results"].set_tab_color("#00B050")

    # ================= Settings =================
    st = S["Settings"]; st.set_column("A:A", 3); st.set_column("B:B", 46); st.set_column("C:C", 18); st.set_column("D:D", 80)
    st.write("B1", "Settings (yellow cells are the only things you type here)", f_title)
    st.write_row("B3", ["Setting", "Value", "What it does"], f_h)
    rows = [("G factor used", a.g, f_in3, "G_USED", "Use the fixed, calibrated G. It is applied once, to the RAW parallel counts. It shifts absolute mP, not shifts or K_d."),
            ("Blank method (1 or 2)", 1, f_in, "BLANK_METHOD", "1 = one pooled blank: the median of all VLP-only wells (role B), per channel. 2 = the VLP-only wells at the matching concentration."),
            ("Outlier tolerance (fraction)", 0.25, f_in, "TOL", "A well is flagged when its gross total intensity is further than this fraction from its replicates' median."),
            ("Aptamer concentration in the well (nM)", a.apt_nM, f_in, "APT_NM", "FAM concentration of the labelled aptamer in the well. Used by the depletion-aware fit."),
            ("nM VP1 per ug/mL of VLP", 17.14, f_in, "NM_PER_UG", "1 ug/mL VLP protein = 17.14 nM VP1 (VP1 about 58.3 kDa)."),
            ("Fixed window (mP), leave empty to fit it", a.window if a.window else None, f_inum, "WINDOW_FIXED",
             "Window = plateau minus baseline. Leave empty when the curve reaches a plateau. For curves that do not saturate, type the window from a saturating aptamer (e.g. Buf-2 about 236); K_d is then an estimate, state this.")]
    for i, (lab, val, fm, nm, note) in enumerate(rows):
        r = 4 + i
        st.write(r, 1, lab, f_txt)
        st.write_blank(r, 2, None, fm) if val is None else st.write_number(r, 2, val, fm)
        st.write(r, 3, note, f_note); st.set_row(r, 38)
        wb.define_name(nm, f"=Settings!$C${r + 1}")
    st.write("B13", "Plate record (for your own notes; not used in any formula)", f_sub)
    rec = ["Date", "Tecan file name", "Operator", "Aptamer (name, FAM concentration source)", "Binding buffer (batch, measured pH)", "VLP lot and concentration",
           "Gain (fixed value)", "Temperature (C)", "Notes / deviations"]
    for i, k in enumerate(rec):
        st.write(13 + i, 1, k, f_txt); st.merge_range(13 + i, 2, 13 + i, 3, a.label if i == 3 else "", f_in)
    st.write("B24", "VLP series, in plate order (A1-A3 and D1-D2 get group 1, then group 2, ...), ug/mL", f_sub)
    for i, v in enumerate(series):
        st.write(24 + i, 1, f"Group {i + 1}", f_txt); st.write_number(24 + i, 2, v, f_in)
    st.write("D25", "Order matters: the map assigns group 1 to A1-A3 and D1-D2, group 2 to A4-A6 and D3-D4, and so on, ending with group 12 at C10-C12 and E11-E12.", f_note)
    wb.define_name("SERIES", "=Settings!$C$25:$C$36")

    # ================= Paste_Raw =================
    pr = S["Paste_Raw"]; pr.set_column("A:A", 8); pr.set_column("B:M", 10)
    pr.write("A1", "Paste the raw Tecan counts here (numbers only, 8 rows x 12 columns)", f_title)
    pr.write("A2", "Use the tables 'Rawdata (parallel)' and 'Rawdata (perpendicular)' of the export. NOT the Intensity, Total Intensity, mP or Anisotropy tables: those are already multiplied by G and contain the background.", f_note)
    for base, title, T in ((3, "Rawdata (parallel)", PAR), (16, "Rawdata (perpendicular)", PERP)):
        pr.write(base - 1 + 0, 0, title, f_sub); pr.write_blank(base, 0, None, f_h)
        for j in range(12): pr.write_number(base, 1 + j, j + 1, f_h)
        for i in range(8):
            pr.write(base + 1 + i, 0, LET[i], f_h)
            for j in range(12):
                if (i, j) in T: pr.write_number(base + 1 + i, 1 + j, T[(i, j)], f_data0)
                else: pr.write_blank(base + 1 + i, 1 + j, None, f_data0)
    # parallel grid occupies B5:M12, perpendicular B18:M25

    # ================= Plate_Map =================
    pm = S["Plate_Map"]; pm.set_column("A:A", 3); pm.set_column("B:B", 6); pm.set_column("C:N", 7); pm.set_column("P:P", 60)
    pm.write("B1", "Plate map: role of every well (edit a role if your plate differs)", f_title)
    pm.write("B2", "Role codes are typed in blue. Concentrations below are filled automatically from the VLP series in Settings.", f_note)
    pm.write_blank("B4", None, f_h)
    for j in range(12): pm.write_number(3, 2 + j, j + 1, f_h)
    for i in range(8):
        pm.write(4 + i, 1, LET[i], f_h)
        for j in range(12):
            rl = default_role(i, j); pm.write(4 + i, 2 + j, rl, f_role.get(rl, f_role["-"]))
    pm.write("B14", "VLP concentration of each well, ug/mL (formulas)", f_sub)
    pm.write_blank("B16", None, f_h)
    for j in range(12): pm.write_number(15, 2 + j, j + 1, f_h)
    for i in range(8):
        pm.write(16 + i, 1, LET[i], f_h)
        for j in range(12):
            role = f"{cn(2 + j)}{5 + i}"
            ks = f"({i}*4+INT({j}/3)+1)"; kb = f"(({i}-3)*6+INT({j}/2)+1)"
            fml = f'=IF({role}="S",IFERROR(INDEX(SERIES,{ks}),""),IF({role}="B",IFERROR(INDEX(SERIES,{kb}),""),IF({role}="A",0,"")))'
            pm.write_formula(16 + i, 2 + j, fml, F(num_format="0.0##", border=1, align="center"))
    legend = [("S", "aptamer + VLP (the titration)"), ("B", "VLP only, no aptamer (the blank)"), ("A", "aptamer alone (free baseline)"),
              ("F", "fluorescein (G check)"), ("FB", "fluorescein buffer = 10 mM NaOH (blank for F)"), ("AB", "aptamer buffer only (comparison)"),
              ("VB", "VLP buffer only (comparison)"), ("U", "contents unspecified, not used"), ("-", "empty well")]
    pm.write("P4", "Role codes", f_sub)
    for i, (k, v) in enumerate(legend): pm.write(4 + i, 15, f"{k}  =  {v}", f_txt)

    # ================= Calc =================
    cl = S["Calc"]
    widths = [6, 5, 5, 6, 10, 10, 10, 10, 10, 10, 10, 10, 9, 10, 12, 14, 12, 13, 8, 9, 9, 9, 9, 9, 9, 9]
    for i, w in enumerate(widths): cl.set_column(i, i, w)
    cl.write("A1", "Calc: one row per well, one formula per column (copy a row to see how every number is made)", f_title)
    cl.write("E2", "Pooled blank = median of role-B wells (par., perp.)", f_txt); cl.write("H2", "Fluorescein buffer = mean of role-FB wells (par., perp.)", f_txt)
    R0, R1 = 5, 100
    rng = lambda c: f"${c}${R0}:${c}${R1}"
    cl.write_array_formula("E3:E3", f'{{=MEDIAN(IF({rng("D")}="B",{rng("F")}))}}', n1)
    cl.write_array_formula("F3:F3", f'{{=MEDIAN(IF({rng("D")}="B",{rng("G")}))}}', n1)
    cl.write_formula("H3", f'=AVERAGEIF({rng("D")},"FB",{rng("F")})', n1); cl.write_formula("I3", f'=AVERAGEIF({rng("D")},"FB",{rng("G")})', n1)
    wb.define_name("POOL_PAR", "=Calc!$E$3"); wb.define_name("POOL_PERP", "=Calc!$F$3"); wb.define_name("FB_PAR", "=Calc!$H$3"); wb.define_name("FB_PERP", "=Calc!$I$3")
    heads = ["Well", "Row", "Col", "Role", "VLP ug/mL", "Raw parallel", "Raw perp.", "Blank par.", "Blank perp.", "Net parallel", "Net perp.", "G x net par.", "mP", "Net total (brightness)",
             "Gross total (before blank)", "Group", "Replicate median of gross total", "Flag", "Manual exclude (x)", "Weight", "Anisotropy r", "G per fluorescein well", "log10 VLP",
             "mP (number)", "Net total (number)", "VLP nM VP1"]
    # header row 4 (Excel row 4 is index 3): E4/F4/H4/I4 hold constants, so headers go to row index 3 only for other columns -> use row 4? keep headers on row 4 would collide.
    # Put headers on Excel row 4 is used by constants; shift: headers in Excel row 4 not possible. Use row index 3 for constants (Excel 4) and headers are Excel row 4 too -> avoid by writing headers in Excel row 4 only where free.
    for c, h in enumerate(heads):
        cl.write(3, c, h, f_h)
    cl.set_row(3, 40)
    # because E,F,H,I of Excel row 4 hold constants, their column headers sit in row 3 (labels above) -- written above as notes
    wells = [(r, c) for r in range(8) for c in range(12)]
    for k, (r, c) in enumerate(wells):
        e = R0 + k
        D = f"$D{e}"
        cl.write(e - 1, 0, f"{LET[r]}{c + 1}", f_bold); cl.write_number(e - 1, 1, r + 1); cl.write_number(e - 1, 2, c + 1)
        cl.write_formula(e - 1, 3, f"=INDEX(Plate_Map!$C$5:$N$12,B{e},C{e})", f_ctr)
        cl.write_formula(e - 1, 4, f"=INDEX(Plate_Map!$C$17:$N$24,B{e},C{e})", n2)
        cl.write_formula(e - 1, 5, f'=IF({D}="-","",INDEX(Paste_Raw!$B$5:$M$12,B{e},C{e}))', n0)
        cl.write_formula(e - 1, 6, f'=IF({D}="-","",INDEX(Paste_Raw!$B$18:$M$25,B{e},C{e}))', n0)
        cl.write_formula(e - 1, 7, f'=IF({D}="-","",IF({D}="F",FB_PAR,IF(AND(BLANK_METHOD=2,{D}="S"),AVERAGEIFS({rng("F")},{rng("D")},"B",{rng("E")},E{e}),POOL_PAR)))', n0)
        cl.write_formula(e - 1, 8, f'=IF({D}="-","",IF({D}="F",FB_PERP,IF(AND(BLANK_METHOD=2,{D}="S"),AVERAGEIFS({rng("G")},{rng("D")},"B",{rng("E")},E{e}),POOL_PERP)))', n0)
        cl.write_formula(e - 1, 9, f'=IF({D}="-","",F{e}-H{e})', n0); cl.write_formula(e - 1, 10, f'=IF({D}="-","",G{e}-I{e})', n0)
        cl.write_formula(e - 1, 11, f'=IF({D}="-","",G_USED*J{e})', n0)
        cl.write_formula(e - 1, 12, f'=IF(OR({D}="S",{D}="A",{D}="F"),IFERROR(1000*(L{e}-K{e})/(L{e}+K{e}),""),"")', n1)
        cl.write_formula(e - 1, 13, f'=IF({D}="-","",L{e}+2*K{e})', n0)
        cl.write_formula(e - 1, 14, f'=IF({D}="-","",G_USED*F{e}+2*G{e})', n0)
        cl.write_formula(e - 1, 15, f'=IF({D}="-","",{D}&"|"&E{e})', F())
        cl.write_array_formula(e - 1, 16, e - 1, 16, f'{{=IF({D}="-","",MEDIAN(IF({rng("P")}=P{e},{rng("O")})))}}', n0)
        cl.write_formula(e - 1, 17, f'=IF(OR({D}="S",{D}="A"),IF(ABS(O{e}-Q{e})>TOL*Q{e},"flag","ok"),"")', F(align="center"))
        cl.write_blank(e - 1, 18, None, f_in)
        cl.write_formula(e - 1, 19, f'=IF(OR({D}="S",{D}="A"),IF(AND(R{e}="ok",S{e}=""),1,0),0)', F(align="center"))
        cl.write_formula(e - 1, 20, f'=IF(OR({D}="S",{D}="A"),IFERROR((L{e}-K{e})/(L{e}+2*K{e}),""),"")', n3)
        cl.write_formula(e - 1, 21, f'=IF({D}="F",IFERROR(1.0408*K{e}/J{e},""),"")', n3)
        cl.write_formula(e - 1, 22, f'=IF(ISNUMBER(E{e}),IF(E{e}>0,LOG10(E{e}),""),"")', n3)
        cl.write_formula(e - 1, 23, f'=IF(ISNUMBER(M{e}),M{e},0)', n1)
        cl.write_formula(e - 1, 24, f'=IF(ISNUMBER(N{e}),N{e},0)', n0)
        cl.write_formula(e - 1, 25, f'=IF(ISNUMBER(E{e}),E{e}*NM_PER_UG,0)', n1)
    cl.freeze_panes(4, 1)

    # ================= Fit =================
    ft = S["Fit"]; ft.set_column("A:A", 30); ft.set_column("B:I", 14); ft.set_column("K:K", 40); ft.set_column("L:P", 14)
    ft.write("A1", "Fit: finds the K_d by least squares, with every step as a formula", f_title)
    ft.merge_range("A2:I3", "Model: mP = baseline + window x f, where f is the fraction of aptamer bound, from the exact (depletion-aware) binding equation "
                   "f = 2S / [ (A + S + K) + sqrt( (A + S + K)^2 - 4 A S ) ], with S = VLP in nM VP1, A = aptamer in nM, K = K_d in nM VP1. "
                   "For every trial K the best baseline and window have a closed form, so no Solver is needed: the K with the smallest sum of squared residuals (SSE) wins. "
                   "The 95% interval is every K whose SSE is below SSE_min x (1 + F/df).", f_note)
    ft.set_row(1, 36); ft.set_row(2, 36)
    ft.write("A5", "Scan: first log10 K (nM VP1)", f_txt); ft.write_number("D5", 0, f_in); wb.define_name("SCAN_START", "=Fit!$D$5")
    ft.write("A6", "Scan: step (log10 units)", f_txt); ft.write_number("D6", 0.02, f_in); wb.define_name("SCAN_STEP", "=Fit!$D$6")
    ft.write("A7", "Scan covers K from 1 nM to 100,000 nM VP1 (0.06 to 5,800 ug/mL) in 251 steps.", f_note)
    W0, W1 = 5, 100
    Tw, Xn, Zn = f"Calc!$T${W0}:$T${W1}", f"Calc!$X${W0}:$X${W1}", f"Calc!$Z${W0}:$Z${W1}"
    ft.write("A9", "Wells used in the fit (n)", f_txt); ft.write_formula("D9", f"=SUM({Tw})", n0); wb.define_name("FIT_N", "=Fit!$D$9")
    ft.write("A10", "Sy = sum of mP", f_txt); ft.write_formula("D10", f"=SUMPRODUCT({Tw},{Xn})", n1); wb.define_name("FIT_SY", "=Fit!$D$10")
    ft.write("A11", "Syy = sum of mP squared", f_txt); ft.write_formula("D11", f"=SUMPRODUCT({Tw},{Xn},{Xn})", n0); wb.define_name("FIT_SYY", "=Fit!$D$11")
    ft.write("A12", "Degrees of freedom", f_txt); ft.write_formula("D12", '=IF(WINDOW_FIXED="",FIT_N-3,FIT_N-2)', n0); wb.define_name("FIT_DF", "=Fit!$D$12")
    ft.write("A13", "Window mode", f_txt); ft.write_formula("D13", '=IF(WINDOW_FIXED="","window fitted freely","window fixed at "&TEXT(WINDOW_FIXED,"0")&" mP (estimate)")', F())
    SC0, NSC = 24, 251
    SC1 = SC0 + NSC - 1
    ft.write("A22", "Trial values of K_d (scan table)", f_sub)
    ft.write_row(22, 0, ["log10 K", "K (nM VP1)", "Sf", "Sff", "Sfy", "Window", "Baseline", "SSE", "K inside 95% interval"], f_h); ft.set_row(22, 36)
    ft.write("F9", "Smallest SSE", f_bold); ft.write_formula("I9", f"=MIN($H${SC0}:$H${SC1})", n1)
    ft.write("F10", "SSE threshold (95% interval)", f_bold); ft.write_formula("I10", '=I9*(1+I11/FIT_DF)', n1)
    ft.write("F11", "F value, 95% (1, df)", f_bold); ft.write_formula("I11", '=FINV(0.05,1,FIT_DF)', n2)
    for i in range(NSC):
        e = SC0 + i
        ft.write_formula(e - 1, 0, "=SCAN_START" if i == 0 else f"=A{e - 1}+SCAN_STEP", n3)
        ft.write_formula(e - 1, 1, f"=10^A{e}", n2)
        expr = f"(2*{Zn}/(((APT_NM+{Zn}+$B{e})+SQRT((APT_NM+{Zn}+$B{e})^2-4*APT_NM*{Zn}))))"
        ft.write_formula(e - 1, 2, f"=SUMPRODUCT({Tw}*{expr})", n3)
        ft.write_formula(e - 1, 3, f"=SUMPRODUCT({Tw}*{expr}^2)", n3)
        ft.write_formula(e - 1, 4, f"=SUMPRODUCT({Tw}*{expr}*{Xn})", n2)
        ft.write_formula(e - 1, 5, f'=IF(WINDOW_FIXED="",IFERROR((E{e}-C{e}*FIT_SY/FIT_N)/(D{e}-C{e}^2/FIT_N),0),WINDOW_FIXED)', n1)
        ft.write_formula(e - 1, 6, f"=(FIT_SY-F{e}*C{e})/FIT_N", n1)
        ft.write_formula(e - 1, 7, f'=IF(WINDOW_FIXED="",(FIT_SYY-FIT_SY^2/FIT_N)-F{e}*(E{e}-C{e}*FIT_SY/FIT_N),(FIT_SYY-2*WINDOW_FIXED*E{e}+WINDOW_FIXED^2*D{e})-(FIT_SY-WINDOW_FIXED*C{e})^2/FIT_N)', n1)
        ft.write_formula(e - 1, 8, f'=IF(H{e}<=$I$10,B{e},"")', n2)
    HB, KB = f"$H${SC0}:$H${SC1}", f"$B${SC0}:$B${SC1}"
    ft.write("A15", "Best K_d (nM VP1)", f_bold); ft.write_formula("D15", f"=INDEX({KB},MATCH($I$9,{HB},0))", key2)
    ft.write("A16", "Baseline (mP)", f_txt); ft.write_formula("D16", f"=INDEX($G${SC0}:$G${SC1},MATCH($I$9,{HB},0))", n1)
    ft.write("A17", "Window (mP)", f_txt); ft.write_formula("D17", f"=INDEX($F${SC0}:$F${SC1},MATCH($I$9,{HB},0))", n1)
    ft.write("A18", "95% interval, low (nM VP1)", f_txt); ft.write_formula("D18", f"=MIN($I${SC0}:$I${SC1})", n1)
    ft.write("A19", "95% interval, high (nM VP1)", f_txt); ft.write_formula("D19", f"=MAX($I${SC0}:$I${SC1})", n1)
    ft.write("A20", "Residual SD (mP)", f_txt); ft.write_formula("D20", "=SQRT(I9/FIT_DF)", n1)
    ft.write("F15", "Scan range check", f_txt)
    ft.write_formula("H15", f'=IF(AND(D18>MIN({KB})*1.05,D19<MAX({KB})/1.05),"OK: interval inside the scan","Interval touches the edge of the scan: the curve does not define K_d (report a limit)")', f_bold)
    for nm, cell in (("K_NM", "D15"), ("BASE", "D16"), ("WINDOW", "D17"), ("K_LO", "D18"), ("K_HI", "D19"), ("RESID_SD", "D20")):
        wb.define_name(nm, f"=Fit!${cell[0]}${cell[1:]}")
    # curve grid for the chart
    ft.write_row(22, 10, ["Chart data: VLP ug/mL", "Fitted mP", "K_d line x", "K_d line y"], f_h)
    xs = np.geomspace(0.1, 1000, 61)
    for i, x in enumerate(xs):
        e = 24 + i
        ft.write_number(e - 1, 10, float(x), n3)
        ft.write_formula(e - 1, 11, f"=BASE+WINDOW*2*(K{e}*NM_PER_UG)/(((APT_NM+K{e}*NM_PER_UG+K_NM)+SQRT((APT_NM+K{e}*NM_PER_UG+K_NM)^2-4*APT_NM*K{e}*NM_PER_UG)))", n1)
    ft.write_formula("M24", "=K_NM/NM_PER_UG", n2); ft.write_number("N24", 0, n0); ft.write_formula("M25", "=K_NM/NM_PER_UG", n2); ft.write_number("N25", 400, n0)

    # ================= Results =================
    rs = S["Results"]
    rs.set_column("A:A", 3); rs.set_column("B:B", 44); rs.set_column("C:K", 13)
    rs.set_landscape(); rs.fit_to_pages(1, 0)
    rs.write("B1", "Results", f_title)
    rs.write_formula("B2", '="Plate: "&Settings!$C$17&"   |   G used: "&TEXT(G_USED,"0.000")&"   |   blank method: "&BLANK_METHOD&"   |   aptamer "&TEXT(APT_NM,"0.0")&" nM"', f_note1)
    CD = lambda c: f"Calc!${c}${R0}:${c}${R1}"
    # --- headline
    rs.write("B4", "K_d (ug/mL VLP)", f_bold); rs.write_formula("C4", "=K_NM/NM_PER_UG", key2); rs.write_formula("D4", '="95% interval "&TEXT(K_LO/NM_PER_UG,"0.00")&" to "&TEXT(K_HI/NM_PER_UG,"0.00")&" ug/mL"', f_note1)
    rs.write("B5", "K_d (nM VP1)", f_bold); rs.write_formula("C5", "=K_NM", key1); rs.write_formula("D5", '="interval "&TEXT(K_LO,"0")&" to "&TEXT(K_HI,"0")&" nM VP1; "&Fit!$D$13&"; "&Fit!$H$15', f_note1)
    rs.write("B6", "Baseline / window of the fit (mP)", f_txt); rs.write_formula("C6", "=BASE", n1); rs.write_formula("D6", "=WINDOW", n1)

    # --- G check and blank
    rs.write("B8", "1. Instrument check: fluorescein wells (role F)", f_sub)
    rs.write("B9", "mean G the fluorescein wells require (for 20 mP)", f_txt); rs.write_formula("C9", f"=AVERAGE({CD('V')})", n3)
    rs.write("B10", "SD of G across the fluorescein wells", f_txt); rs.write_formula("C10", f"=IFERROR(STDEV({CD('V')}),\"\")", n3)
    rs.write("B11", "their mP at the G used (should be 20 +- 5)", f_txt); rs.write_formula("C11", f'=AVERAGEIF({CD("D")},"F",{CD("M")})', n1)
    rs.write_formula("D11", '=IF(ISNUMBER(C11),IF(ABS(C11-20)<=5,"Pass",IF(ABS(C11-20)<=10,"Caution","Fail")),"")', f_bold)
    rs.write("B12", "This does not change G. If it fails, check the NaOH, the dye and the settings (see the calibration SOP).", f_note1)

    rs.write("B14", "2. Blank (role B wells: VLP only)", f_sub)
    rs.write("B15", "pooled blank, parallel / perpendicular (counts)", f_txt); rs.write_formula("C15", "=POOL_PAR", n0); rs.write_formula("D15", "=POOL_PERP", n0)
    rs.write("B16", "blank total (G x par + 2 x perp)", f_txt); rs.write_formula("C16", "=G_USED*POOL_PAR+2*POOL_PERP", n0)
    # blank wells D1:E12 are Calc rows 41..64
    rs.write("B17", "trend of blank with VLP (slope, % of median per decade)", f_txt)
    rs.write_formula("C17", f"=SLOPE(Calc!$F$41:$F$64,Calc!$W$41:$W$64)/POOL_PAR*100", n1)
    rs.write_formula("D17", '=IF(ABS(C17)<5,"Pass: no VLP scatter","Fail: use blank method 2")', f_bold)
    rs.write("B18", "Assumes the blank wells are D1-E12, as in the standard map.", f_note1)

    # --- group table
    rs.write("B20", "3. Averages per VLP concentration (wells with weight 1)", f_sub)
    gh = ["VLP ug/mL", "VLP nM VP1", "n", "mean mP", "SD", "shift vs free", "brightness vs free", "fraction bound (fit)", "fitted mP"]
    rs.write_row(20, 1, gh, f_h); rs.set_row(20, 40)
    G0 = 22
    frow = G0 + 12
    for j in range(12):
        e = G0 + j
        rs.write_formula(e - 1, 1, f"=SMALL(SERIES,{j + 1})", n2)
        rs.write_formula(e - 1, 2, f"=B{e}*NM_PER_UG", n1)
        cond = f'({CD("D")}="S")*({CD("E")}=B{e})*{CD("T")}'
        rs.write_formula(e - 1, 3, f"=SUMPRODUCT({cond})", n0)
        rs.write_formula(e - 1, 4, f'=IF(D{e}>0,SUMPRODUCT({cond}*{CD("X")})/D{e},"")', n1)
        rs.write_formula(e - 1, 5, f'=IF(D{e}>1,SQRT(MAX(SUMPRODUCT({cond}*{CD("X")}^2)-D{e}*E{e}^2,0)/(D{e}-1)),"")', n1)
        rs.write_formula(e - 1, 6, f'=IF(ISNUMBER(E{e}),E{e}-$E${frow},"")', n1)
        rs.write_formula(e - 1, 7, f'=IF(D{e}>0,SUMPRODUCT({cond}*{CD("Y")})/D{e}/$H${frow},"")', n2)
        rs.write_formula(e - 1, 8, f'=IF(ISNUMBER(E{e}),(E{e}-BASE)/WINDOW,"")', n2)
        rs.write_formula(e - 1, 9, f"=BASE+WINDOW*2*C{e}/(((APT_NM+C{e}+K_NM)+SQRT((APT_NM+C{e}+K_NM)^2-4*APT_NM*C{e})))", n1)
    e = frow
    rs.write(e - 1, 1, "aptamer alone", f_bold); rs.write_number(e - 1, 2, 0, n1)
    condA = f'({CD("D")}="A")*{CD("T")}'
    rs.write_formula(e - 1, 3, f"=SUMPRODUCT({condA})", n0)
    rs.write_formula(e - 1, 4, f'=IF(D{e}>0,SUMPRODUCT({condA}*{CD("X")})/D{e},"")', n1)
    rs.write_formula(e - 1, 5, f'=IF(D{e}>1,SQRT(MAX(SUMPRODUCT({condA}*{CD("X")}^2)-D{e}*E{e}^2,0)/(D{e}-1)),"")', n1)
    rs.write_formula(e - 1, 7, f'=IF(D{e}>0,SUMPRODUCT({condA}*{CD("Y")})/D{e},"")', n0)
    rs.write("I" + str(e), "free brightness (counts)", f_note1)
    # fix: H of free row holds brightness in counts (used as the denominator above)

    # --- QC
    q0 = frow + 3
    rs.write(q0 - 2, 1, "4. Quality checks", f_sub)
    rs.write_row(q0 - 1, 1, ["Check", "Value", "Verdict", "Criterion"], f_h)
    top1, top2 = G0 + 11, G0 + 10
    qc = [("Signal over blank (aptamer-alone net total / blank total)", f"=H{frow}/C16", "0.0", '=IF({v}>=2,"Pass",IF({v}>=1.5,"Caution","Fail"))', ">= 2 (blank-limited)"),
          ("SD of the aptamer-alone wells (mP)", f"=F{frow}", "0.0", '=IF({v}<=8,"Pass",IF({v}<=12,"Caution","Fail"))', "<= 8 mP"),
          ("Typical replicate SD of the titration (median, mP)", f"=MEDIAN(F{G0}:F{G0 + 11})", "0.0", '=IF({v}<=10,"Pass",IF({v}<=15,"Caution","Fail"))', "<= 10 mP"),
          ("Blank trend with VLP (% per decade)", "=C17", "0.0", '=IF(ABS({v})<5,"Pass","Fail")', "< 5 %"),
          ("Wells flagged or excluded", f'=COUNTIF({CD("R")},"flag")+COUNTIF({CD("S")},"x")', "0", '=IF({v}=0,"Pass","Caution")', "list them in the report"),
          ("Plateau: change between the two highest VLP (%)", f"=IFERROR((E{top1}-E{top2})/E{top1}*100,\"\")", "0.0", '=IF(ISNUMBER({v}),IF({v}<5,"Pass",IF({v}<10,"Caution","Fail")),"")', "< 5 %"),
          ("Fraction bound at the highest VLP (fitted curve, %)", f"=IFERROR((J{top1}-BASE)/WINDOW*100,\"\")", "0", '=IF(ISNUMBER({v}),IF({v}>=90,"Pass",IF({v}>=80,"Caution","Fail")),"")', ">= 90 % (else K_d is an estimate or limit)"),
          ("Brightness at the highest VLP vs free", f"=H{top1}", "0.00", '=IF(ISNUMBER({v}),IF({v}>=0.8,"Pass","Caution"),"")', ">= 0.8 (lower: the mP midpoint can overestimate K_d, up to 1/ratio)"),
          ("Fluorescein check (mP at the G used)", "=C11", "0.0", '=IF(ISNUMBER({v}),IF(ABS({v}-20)<=5,"Pass",IF(ABS({v}-20)<=10,"Caution","Fail")),"")', "20 +- 5 mP")]
    for i, (lab, fml, nf, ver, crit) in enumerate(qc):
        r = q0 + 1 + i
        rs.write(r - 1, 1, lab, f_txt); rs.write_formula(r - 1, 2, fml, F(num_format=nf)); rs.write_formula(r - 1, 3, ver.format(v=f"C{r}"), f_bold); rs.write(r - 1, 4, crit, f_note1); rs.set_row(r - 1, 15)
    qa, qb = q0 + 1, q0 + len(qc)
    for txt, fm in (("Pass", f_pass), ("Caution", f_warn)):
        rs.conditional_format(f"D{qa}:D{qb}", {"type": "text", "criteria": "begins with", "value": txt, "format": fm})
    rs.conditional_format(f"D{qa}:D{qb}", {"type": "text", "criteria": "begins with", "value": "Fail", "format": f_fail})
    for rr in (11, 17):
        rs.conditional_format(f"D{rr}", {"type": "text", "criteria": "begins with", "value": "Pass", "format": f_pass})
        rs.conditional_format(f"D{rr}", {"type": "text", "criteria": "begins with", "value": "Caution", "format": f_warn})
        rs.conditional_format(f"D{rr}", {"type": "text", "criteria": "begins with", "value": "Fail", "format": f_fail})

    # --- chart
    ch = wb.add_chart({"type": "scatter", "subtype": "straight_with_markers"})
    ch.add_series({"name": "single wells", "categories": f"=Calc!$E$5:$E$40", "values": f"=Calc!$X$5:$X$40", "line": {"none": True},
                   "marker": {"type": "circle", "size": 5, "fill": {"color": "#BFBFBF"}, "border": {"color": "#7F7F7F"}}})
    ch.add_series({"name": "mean +/- SD", "categories": f"=Results!$B${G0}:$B${G0 + 11}", "values": f"=Results!$E${G0}:$E${G0 + 11}",
                   "line": {"color": DARK, "width": 2.0}, "marker": {"type": "circle", "size": 7, "fill": {"color": DARK}, "border": {"color": DARK}},
                   "y_error_bars": {"type": "custom", "plus_values": f"=Results!$F${G0}:$F${G0 + 11}", "minus_values": f"=Results!$F${G0}:$F${G0 + 11}", "line": {"color": DARK}}})
    ch.add_series({"name": "fit", "categories": "=Fit!$K$24:$K$84", "values": "=Fit!$L$24:$L$84", "line": {"color": "#C00000", "width": 2.0, "dash_type": "dash"}, "marker": {"type": "none"}})
    ch.add_series({"name": "K_d", "categories": "=Fit!$M$24:$M$25", "values": "=Fit!$N$24:$N$25", "line": {"color": "#C00000", "width": 1.0, "dash_type": "round_dot"}, "marker": {"type": "none"}})
    ch.set_x_axis({"name": "VLP concentration (ug/mL)", "log_base": 10, "min": 0.1, "max": 1000, "num_format": "0.#", "major_gridlines": {"visible": True, "line": {"color": "#E7E6E6"}}})
    ch.set_y_axis({"name": "Polarization (mP)", "min": 0, "major_gridlines": {"visible": True, "line": {"color": "#E7E6E6"}}})
    ch.set_title({"name": "Binding curve", "name_font": {"size": 12}}); ch.set_legend({"position": "bottom"}); ch.set_size({"width": 760, "height": 380})
    rs.insert_chart(f"B{qb + 3}", ch)

    # ================= How_to_use =================
    hu = S["How_to_use"]; hu.set_column("A:A", 3); hu.set_column("B:B", 24); hu.set_column("C:C", 110)
    hu.write("B1", "FP plate analysis template (one plate per file, standard map)", f_title)
    steps = [("1. Settings", "Enter the fixed G, the aptamer concentration in the well, and the 12 VLP concentrations in plate order. Leave 'Fixed window' empty if the curve reaches a plateau."),
             ("2. Paste_Raw", "Paste the two raw tables of the Tecan export (parallel and perpendicular), numbers only, 8 x 12 each. Not the Intensity, mP or Anisotropy tables."),
             ("3. Plate_Map", "Check the role of every well. The standard map is pre-filled. Edit a role if your plate differs."),
             ("4. Calc", "Nothing to do. Read it left to right: raw, blank, net, mP, brightness, outlier flag. Type x in 'Manual exclude' to drop a well."),
             ("5. Results", "Read the checks first (fluorescein, blank, QC). Only trust the K_d if the checks pass. The chart shows wells, means, fit and K_d."),
             ("6. Fit", "Nothing to do. It shows how the K_d is found, step by step.")]
    for i, (k, v) in enumerate(steps):
        hu.write(2 + i, 1, k, f_bold); hu.write(2 + i, 2, v, f_txt); hu.set_row(2 + i, 30)
    hu.write("B10", "Colours", f_sub)
    hu.write("B11", "blue on yellow", f_in); hu.write("C11", "you type here", f_txt)
    hu.write("B12", "blue text", F(font_color="#0000FF")); hu.write("C12", "data you pasted or role codes", f_txt)
    hu.write("B13", "black text", f_txt); hu.write("C13", "formulas, do not type over them", f_txt)
    hu.write("B15", "What the file does in order", f_sub)
    order = ["Fluorescein wells minus fluorescein buffer, per channel, give the G those wells require (a check, G is not changed).",
             "The VLP-only wells give the blank: the median per channel (or the matching concentration with method 2).",
             "Blank is subtracted from the COUNTS of every aptamer well, per channel. Never from mP.",
             "mP = 1000 x (G x net parallel - net perpendicular) / (G x net parallel + net perpendicular).",
             "Wells whose gross total differs from their replicates' median by more than the tolerance are flagged and get weight 0.",
             "Replicates are averaged per VLP concentration; the shift is measured against the aptamer-alone wells.",
             "The Fit sheet finds the K_d that makes the exact binding curve closest to all the wells."]
    for i, t in enumerate(order): hu.write(15 + i, 1, f"{i + 1}.", f_txt); hu.write(15 + i, 2, t, f_txt)
    hu.write("B24", "Limits", f_sub)
    lim = ["The exact fit assumes one binding site per VP1 and one aptamer per site. It reports an apparent K_d.",
           "A curve that does not reach a plateau gives only an estimate or a limit; the check table says so. A fixed window makes it an estimate, state this in the report.",
           "G changes absolute mP but not shifts or K_d; keep the same G for every plate you want to compare.",
           "The blank-trend check assumes the blank wells are D1-E12. The example data in this file is the 19 Nov Buf-2 plate."]
    for i, t in enumerate(lim): hu.write(24 + i, 2, t, f_txt)

    S["How_to_use"].activate()
    wb.close()
    strip_cached_values(a.out)
    print("written", a.out)


if __name__ == "__main__":
    main()
