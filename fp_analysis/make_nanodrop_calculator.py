#!/usr/bin/env python3
"""NanoDrop + FAM dilution calculator (live Excel formulas).
usage: python3 make_nanodrop_calculator.py OUT.xlsx   then run the xlsx skill's recalc.py on OUT.xlsx
Sheets: Read_me, Constants, Aptamers, Readings, Stock, Dilutions
"""
import sys, xlsxwriter
from make_plate_template import strip_cached_values

out = sys.argv[1] if len(sys.argv) > 1 else "FP_NanoDrop_dilution_calculator.xlsx"

APT = [  # name, sequence (5'->3', FAM on 5'), own binding buffer note
    ("Buf-2",  "GAAATTGGGTTCGGGTTTGGGTTGGGATTACTTAGCGATG", "Buf-2 binding buffer (no BSA/Tween for the intermediate)"),
    ("Beier",  "GTCTGTAGTAGGGAGGATGGTCCGGGGCCCCGAGACGACGTTATCAGGC", "Beier binding buffer"),
    ("AP4-11", "AACACGACCCACGTACCTGTGCGAGACACAGACCACCAAGGTGGGC", "buffer used for AP4-11 plates"),
    ("AP17-4", "GGAACACGACCCGTCTGTGGCCATCACAGTACAGCATCGTCGTG", "buffer used for AP17-4 plates"),
    ("SMV25",  "CATCTGTGTGAAGACTATATGGCGCTCACATATTTCTTTC", "buffer used for SMV25 plates (check the sequence with your TDS)"),
]
NN = {'AA': 27.4, 'AC': 21.2, 'AG': 25.0, 'AT': 22.8, 'CA': 21.2, 'CC': 14.6, 'CG': 18.0, 'CT': 15.2,
      'GA': 25.2, 'GC': 17.6, 'GG': 21.6, 'GT': 20.0, 'TA': 23.7, 'TC': 16.2, 'TG': 19.0, 'TT': 16.8}
MONO = {'A': 15.4, 'C': 7.4, 'G': 11.5, 'T': 8.7}
MW = {'A': 313.21, 'C': 289.18, 'G': 329.21, 'T': 304.20}

wb = xlsxwriter.Workbook(out)
F = "Arial"
def fmt(**k):
    d = {"font_name": F, "font_size": 10, "valign": "vcenter"}; d.update(k); return wb.add_format(d)
title = fmt(bold=True, font_size=14, font_color="#1F4E79")
h = fmt(bold=True, font_color="#FFFFFF", bg_color="#1F4E79", border=1, text_wrap=True, align="center")
txt = fmt(text_wrap=True, valign="top")
bold = fmt(bold=True)
lab = fmt(border=1, bg_color="#F2F2F2")
inp = fmt(border=1, font_color="#0000FF", bg_color="#FFFFCC")             # type here
inp_t = fmt(border=1, font_color="#0000FF", bg_color="#FFFFCC", text_wrap=True)
inp_n2 = fmt(border=1, font_color="#0000FF", bg_color="#FFFFCC", num_format="0.00")
inp_n0 = fmt(border=1, font_color="#0000FF", bg_color="#FFFFCC", num_format="#,##0")
inp_n3 = fmt(border=1, font_color="#0000FF", bg_color="#FFFFCC", num_format="0.000")
calc = fmt(border=1)
c0 = fmt(border=1, num_format="#,##0")
c1 = fmt(border=1, num_format="0.0")
c2 = fmt(border=1, num_format="0.00")
c3 = fmt(border=1, num_format="0.000")
cp = fmt(border=1, num_format="0.0%")
ctxt = fmt(border=1, text_wrap=True)
note = fmt(italic=True, font_color="#5A6B73", text_wrap=True, valign="top")
ok = fmt(border=1, bold=True, font_color="#2E7D32")
good = wb.add_format({"font_color": "#2E7D32", "bold": True})
bad = wb.add_format({"font_color": "#C00000", "bold": True})

# ------------------------------------------------------------------ Read_me
rm = wb.add_worksheet("Read_me"); rm.hide_gridlines(2); rm.set_column("A:A", 3); rm.set_column("B:B", 110)
rm.write("B1", "NanoDrop + FAM dilution calculator for the FAM-aptamers", title)
lines = [
    ("What it does", "Turns your NanoDrop readings into (1) the DNA and the FAM concentration of each stock, (2) a purity/label check, and (3) the exact volumes for the 1 µM intermediate and the 2x working solution, so that every aptamer has the same FAM concentration in the well. It follows the step-by-step guide (FP_NanoDrop_FAM_dilution_guide)."),
    ("Colour code", "Blue text on yellow = you type. Black = formula, do not overwrite. Green / red text = pass / check."),
    ("1. Constants", "Check ε494 and the FAM correction once. Choose the dilution basis (FAM or DNA) and the plate numbers (well volume, wells per aptamer)."),
    ("2. Aptamers", "Sequences are filled in. The DNA extinction coefficient ε260 is calculated by the nearest-neighbour method. If your supplier's technical data sheet (TDS) gives ε260, type it in the yellow column: it is then used instead (a TDS value that includes the FAM must be marked 'with FAM')."),
    ("3. Readings", "One row per NanoDrop reading (3 readings of each stock, each from a fresh 2 µL). Type the dilution factor and the absorbances A230, A260, A280, A340 and A494 exactly as the NanoDrop shows them in 10 mm units. Row 1 of Buf-2 holds an EXAMPLE; overwrite it."),
    ("4. Stock", "Averages the readings, gives the stock concentration, labelling, purity and a pass/check flag per aptamer."),
    ("5. Dilutions", "Gives the volumes of stock and buffer for the intermediate and for the working solution, and warns if a pipetting volume is below 2 µL."),
    ("Not measured here", "Folded aptamer (do not use the NanoDrop after folding), the VLP, BSA or Tween. Measure the stock in 10 mM Tris pH 9 so that FAM absorbs fully."),
    ("Assumptions", "ε494 of FAM at pH 9 = 75,000 M⁻¹cm⁻¹ and the FAM contribution at 260 nm = 20,960 M⁻¹cm⁻¹ are typical vendor values (ε260 total of Buf-2 from Eurogentec, 411,400, minus the nearest-neighbour value 391,000 gives 20,400, in line with it). Replace them if your supplier states other values. Absorbances must be in 10 mm units."),
]
r = 2
for a, b in lines:
    rm.write(r, 1, f"{a}: {b}", txt); rm.set_row(r, 44 if len(b) > 190 else 32); r += 1

# ------------------------------------------------------------------ Constants
cs = wb.add_worksheet("Constants"); cs.set_column("A:A", 44); cs.set_column("B:B", 14); cs.set_column("C:C", 70)
cs.write("A1", "Constants and plate plan", title)
rows = [
    ("ε494 of FAM at pH 9 (M⁻¹cm⁻¹)", 75000, inp_n0, "Typical for fluorescein/FAM in base; FAM absorbance drops below pH ~7 (pKa 6.4). Measure in 10 mM Tris pH 9."),
    ("ε260 of the FAM label (M⁻¹cm⁻¹)", 20960, inp_n0, "Vendor value for 6-FAM at 260 nm. Used to remove the dye's own absorbance at 260."),
    ("FAM correction at 260 nm, A260/A494 of the dye", "=B4/B3", c3, "Calculated. A260,DNA = A260 − this × A494."),
    ("Dilution basis ('FAM' or 'DNA')", "FAM", inp, "FAM = equal FAM concentration for every aptamer (recommended, the light comes from FAM). DNA = equal oligo concentration."),
    ("Final aptamer concentration in the well (nM)", 5, inp_n2, "Recommended starting value; 5–10 nM if the signal is weak."),
    ("Well volume (µL)", 60, inp_n0, "Aptamer + VLP."),
    ("Aptamer volume per well (µL)", 30, inp_n0, "Half of the well. The working solution is therefore 2x the final concentration."),
    ("Working solution concentration (nM)", "=B7*B8/B9", c2, "Calculated: final × well volume ÷ aptamer volume."),
    ("Intermediate concentration (µM)", 1, inp_n2, "FAM (or DNA) concentration of the folded intermediate."),
    ("Dilution intermediate → working (fold)", "=B11*1000/B10", c0, "Calculated."),
    ("Overage on the working solution (fraction)", 0.15, inp_n2, "Extra volume for pipetting loss."),
    ("Smallest volume you pipette (µL)", 2, inp_n2, "Below this the pipetting error is too large; the sheet then asks for a pre-dilution."),
    ("Wavelengths to record (nm)", "230, 260, 280, 340, 494", inp, "340 = baseline/turbidity; subtract A340 from all values."),
]
for i, (a, v, f_, n) in enumerate(rows):
    cs.write(2 + i, 0, a, lab)
    if isinstance(v, str) and v.startswith("="): cs.write_formula(2 + i, 1, v, f_)
    else: cs.write(2 + i, 1, v, f_)
    cs.write(2 + i, 2, n, note)
cs.data_validation("B6", {"validate": "list", "source": ["FAM", "DNA"]})
# named cells
for nm, ref in [("Eps_494", "Constants!$B$3"), ("eps260FAM", "Constants!$B$4"), ("CorrFAM260", "Constants!$B$5"), ("Basis", "Constants!$B$6"),
                ("FinalNM", "Constants!$B$7"), ("WellVol", "Constants!$B$8"), ("AptVol", "Constants!$B$9"), ("WorkNM", "Constants!$B$10"),
                ("IntUM", "Constants!$B$11"), ("FoldIW", "Constants!$B$12"), ("Overage", "Constants!$B$13"), ("MinPip", "Constants!$B$14")]:
    wb.define_name(nm, "=" + ref)
# NN table
cs.write("A18", "Nearest-neighbour table for ε260 of single-stranded DNA (10³ M⁻¹cm⁻¹; Cavaluzzi & Borer 2004 / IDT convention)", bold)
cs.write_row("A19", ["Dinucleotide", "ε"], h)
for i, (k, v) in enumerate(NN.items()):
    cs.write(19 + i, 0, k, lab); cs.write(19 + i, 1, v, inp_n2)
cs.write("A37", "Single base (internal bases are subtracted)", bold)
cs.write_row("A38", ["Base", "ε"], h)
for i, (k, v) in enumerate(MONO.items()):
    cs.write(38 + i, 0, k, lab); cs.write(38 + i, 1, v, inp_n2)
cs.write("A44", "ε260 = Σ ε(each neighbouring pair) − Σ ε(each internal base).  Helper numbers 1–80 for the formulas:", note)
for i in range(80): cs.write(44 + i, 0, i + 1, calc)
# named ranges
wb.define_name("NN_pair", "=Constants!$A$20:$A$35"); wb.define_name("NN_val", "=Constants!$B$20:$B$35")
wb.define_name("Mono_b", "=Constants!$A$39:$A$42"); wb.define_name("Mono_v", "=Constants!$B$39:$B$42")
wb.define_name("Pos", "=Constants!$A$45:$A$124")

# ------------------------------------------------------------------ Aptamers
ap = wb.add_worksheet("Aptamers"); ap.freeze_panes(3, 1)
ap.write("A1", "Aptamers: sequence and extinction coefficient", title)
hd = ["Aptamer", "Sequence 5'→3' (5' FAM)", "Length (nt)", "ε260 DNA, nearest neighbour (M⁻¹cm⁻¹)", "ε260 from TDS (optional)", "TDS value includes FAM? (yes/no)",
      "ε260 used for DNA only (M⁻¹cm⁻¹)", "ε260 of the labelled oligo (M⁻¹cm⁻¹)", "Expected A494/A260", "MW of oligo without dye (g/mol)", "Buffer for the intermediate"]
ap.write_row(2, 0, hd, h); ap.set_row(2, 56)
ap.set_column("A:A", 10); ap.set_column("B:B", 52); ap.set_column("C:C", 8); ap.set_column("D:J", 17); ap.set_column("K:K", 44)
for i, (n, s, b) in enumerate(APT):
    r = 3 + i; R = r + 1
    ap.write(r, 0, n, bold); ap.write(r, 1, s, inp_t)
    ap.write_formula(r, 2, f"=LEN(B{R})", calc)
    # explicit sum over the 16 pairs: SUMPRODUCT of counts x values
    cnt = "+".join(f'SUMPRODUCT(--(MID($B{R},Pos,2)=Constants!$A${20+j}))*Constants!$B${20+j}' for j in range(16))
    mono = "+".join(f'(LEN(MID($B{R},2,LEN($B{R})-2))-LEN(SUBSTITUTE(MID($B{R},2,LEN($B{R})-2),Constants!$A${39+j},"")))*Constants!$B${39+j}' for j in range(4))
    ap.write_formula(r, 3, f"=ROUND(({cnt}-({mono}))*1000,-2)", c0)
    ap.write(r, 4, "", inp_n0); ap.write(r, 5, "", inp)
    ap.data_validation(r, 5, r, 5, {"validate": "list", "source": ["yes", "no"]})
    ap.write_formula(r, 6, f'=IF(E{R}="",D{R},IF(F{R}="yes",E{R}-eps260FAM,E{R}))', c0)
    ap.write_formula(r, 7, f"=G{R}+eps260FAM", c0)
    ap.write_formula(r, 8, f"=Eps_494/H{R}", c3)
    mw = "+".join(f'(LEN($B{R})-LEN(SUBSTITUTE($B{R},"{b_}","")))*{MW[b_]}' for b_ in "ACGT")
    ap.write_formula(r, 9, f"=ROUND({mw}-61.96,1)", c1)
    ap.write(r, 10, b, inp_t)
ap.merge_range(9, 0, 11, 10, "Notes: the nearest-neighbour value is for the unlabelled single strand; the FAM adds its own absorbance (column H). For Buf-2 the supplier's total of 411,400 minus the nearest-neighbour value (391,000) is 20,400, close to the FAM value of 20,960. Type your own TDS value in column E when you have one and say in column F whether it includes the FAM. SMV25: please confirm the sequence against your order sheet.", note)

# ------------------------------------------------------------------ Readings
rd = wb.add_worksheet("Readings"); rd.freeze_panes(3, 2)
rd.write("A1", "NanoDrop readings (10 mm units, in 10 mM Tris pH 9)", title)
hd = ["Aptamer", "Reading #", "Dilution factor (stock → measured)", "A230", "A260", "A280", "A340 (baseline)", "A494",
      "A260 corr.", "A280 corr.", "A230 corr.", "A494 corr.", "A260 of DNA only (FAM removed)", "DNA in cuvette (µM)", "FAM in cuvette (µM)",
      "DNA in stock (µM)", "FAM in stock (µM)", "Labelling (FAM per DNA)", "A260/A280", "A260/A230", "A494/A260"]
rd.write_row(2, 0, hd, h); rd.set_row(2, 70)
rd.set_column("A:A", 10); rd.set_column("B:C", 10); rd.set_column("D:H", 9); rd.set_column("I:U", 12)
EX = {0: (10, 2.10, 4.35, 2.42, 0.010, 0.78)}   # example reading for Buf-2, row 1 only (clearly labelled)
n = 0
for ai, (name, _, _) in enumerate(APT):
    for k in range(3):
        r = 3 + n; R = r + 1; n += 1
        rd.write(r, 0, name, bold); rd.write(r, 1, k + 1, calc)
        if ai == 0 and k == 0:
            df, a230, a260, a280, a340, a494 = EX[0]
            rd.write(r, 2, df, inp_n0)
            for c, v in zip(range(3, 8), (a230, a260, a280, a340, a494)): rd.write(r, c, v, inp_n3)
        else:
            rd.write(r, 2, 10 if True else "", inp_n0)
            for c in range(3, 8): rd.write(r, c, "", inp_n3)
        g = f'IF(OR($E{R}="",$H{R}=""),"",'
        rd.write_formula(r, 8, f'=IF(E{R}="","",E{R}-G{R})', c3)
        rd.write_formula(r, 9, f'=IF(F{R}="","",F{R}-G{R})', c3)
        rd.write_formula(r, 10, f'=IF(D{R}="","",D{R}-G{R})', c3)
        rd.write_formula(r, 11, f'=IF(H{R}="","",H{R}-G{R})', c3)
        rd.write_formula(r, 12, f'=IF(OR(I{R}="",L{R}=""),"",I{R}-CorrFAM260*L{R})', c3)
        rd.write_formula(r, 13, f'=IF(M{R}="","",M{R}/INDEX(Aptamers!$G$4:$G$8,MATCH(A{R},Aptamers!$A$4:$A$8,0))*1000000)', c2)
        rd.write_formula(r, 14, f'=IF(L{R}="","",L{R}/Eps_494*1000000)', c2)
        rd.write_formula(r, 15, f'=IF(N{R}="","",N{R}*C{R})', c1)
        rd.write_formula(r, 16, f'=IF(O{R}="","",O{R}*C{R})', c1)
        rd.write_formula(r, 17, f'=IF(OR(N{R}="",O{R}=""),"",O{R}/N{R})', c2)
        rd.write_formula(r, 18, f'=IF(OR(I{R}="",J{R}=""),"",I{R}/J{R})', c2)
        rd.write_formula(r, 19, f'=IF(OR(I{R}="",K{R}=""),"",I{R}/K{R})', c2)
        rd.write_formula(r, 20, f'=IF(OR(I{R}="",L{R}=""),"",L{R}/I{R})', c3)
rd.merge_range(19, 0, 20, 20, "The Buf-2 reading #1 is an EXAMPLE (stock diluted 1:10): overwrite it with your numbers. Readings: use a fresh 2 µL for each one and wipe the pedestal in between. Keep the 'dilution factor' equal to (total volume ÷ stock volume), e.g. 5 µL + 45 µL = 10.", note)
rd.conditional_format("S4:S18", {"type": "cell", "criteria": "not between", "minimum": 1.6, "maximum": 2.1, "format": bad})
rd.conditional_format("S4:S18", {"type": "cell", "criteria": "between", "minimum": 1.6, "maximum": 2.1, "format": good})
rd.conditional_format("T4:T18", {"type": "cell", "criteria": "<", "value": 1.8, "format": bad})
rd.conditional_format("T4:T18", {"type": "cell", "criteria": ">=", "value": 1.8, "format": good})

# ------------------------------------------------------------------ Stock
st = wb.add_worksheet("Stock"); st.freeze_panes(3, 1)
st.write("A1", "Stock concentration and quality check (mean of the readings)", title)
hd = ["Aptamer", "Readings used", "DNA stock (µM)", "CV of DNA (%)", "FAM stock (µM)", "CV of FAM (%)", "Labelling (FAM per DNA)",
      "Mean A260/A280", "Mean A260/A230", "Mean A494/A260", "Expected A494/A260", "Mean A340 (baseline)", "Concentration used for dilution (µM)", "Basis", "Verdict"]
st.write_row(2, 0, hd, h); st.set_row(2, 56)
st.set_column("A:A", 10); st.set_column("B:N", 13); st.set_column("O:O", 70)
for i, (name, _, _) in enumerate(APT):
    r = 3 + i; R = r + 1
    rng = lambda col: f"Readings!${col}$4:${col}$18"
    st.write(r, 0, name, bold)
    st.write_formula(r, 1, f'=SUMPRODUCT(({rng("A")}=A{R})*({rng("N")}<>""))', c0)
    st.write_formula(r, 2, f'=IF(B{R}=0,"",AVERAGEIFS({rng("P")},{rng("A")},A{R}))', c1)
    # CV via SUMPRODUCT-free route: use array of the three readings of this aptamer (rows fixed)
    r0 = 4 + 3 * i
    st.write_formula(r, 3, f'=IF(B{R}<2,"",STDEV(Readings!P{r0}:P{r0+2})/AVERAGE(Readings!P{r0}:P{r0+2})*100)', c1)
    st.write_formula(r, 4, f'=IF(B{R}=0,"",AVERAGEIFS({rng("Q")},{rng("A")},A{R}))', c1)
    st.write_formula(r, 5, f'=IF(B{R}<2,"",STDEV(Readings!Q{r0}:Q{r0+2})/AVERAGE(Readings!Q{r0}:Q{r0+2})*100)', c1)
    st.write_formula(r, 6, f'=IF(B{R}=0,"",E{R}/C{R})', c2)
    st.write_formula(r, 7, f'=IF(B{R}=0,"",AVERAGEIFS({rng("S")},{rng("A")},A{R}))', c2)
    st.write_formula(r, 8, f'=IF(B{R}=0,"",AVERAGEIFS({rng("T")},{rng("A")},A{R}))', c2)
    st.write_formula(r, 9, f'=IF(B{R}=0,"",AVERAGEIFS({rng("U")},{rng("A")},A{R}))', c3)
    st.write_formula(r, 10, f'=INDEX(Aptamers!$I$4:$I$8,MATCH(A{R},Aptamers!$A$4:$A$8,0))', c3)
    st.write_formula(r, 11, f'=IF(B{R}=0,"",AVERAGEIFS({rng("G")},{rng("A")},A{R}))', c3)
    st.write_formula(r, 12, f'=IF(B{R}=0,"",IF(Basis="FAM",E{R},C{R}))', c1)
    st.write_formula(r, 13, '=Basis', calc)
    st.write_formula(r, 14, f'=IF(B{R}=0,"no readings yet",IF(B{R}<3,"use 3 readings; ","")&IF(AND(D{R}<>"",D{R}>5),"DNA readings differ >5 % (pipetting?); ","")'
                            f'&IF(G{R}<0.6,"labelling below 60 % (FAM missing, degraded or wrong pH?); ",IF(G{R}>1.3,"FAM per DNA above 1.3 (check A494, pH, free dye?); ",""))'
                            f'&IF(OR(H{R}<1.6,H{R}>2.1),"A260/A280 outside 1.6–2.1; ","")&IF(I{R}<1.8,"A260/A230 below 1.8 (salt/phenol?); ","")'
                            f'&IF(L{R}>0.02,"A340 above 0.02 (bubble, dust, turbid?); ","")&IF(AND(B{R}>=3,D{R}<=5,G{R}>=0.6,G{R}<=1.3,H{R}>=1.6,H{R}<=2.1,I{R}>=1.8,L{R}<=0.02),"PASS",""))', ctxt)
st.conditional_format("O4:O8", {"type": "text", "criteria": "containing", "value": "PASS", "format": good})
st.merge_range(9, 0, 10, 14, "Verdict rules (a guide, not a law): ≥3 readings, CV ≤5 %, labelling 0.6–1.3 FAM per DNA, A260/A280 1.6–2.1, A260/A230 ≥1.8, A340 ≤0.02. If the verdict is not PASS, repeat the dilution in fresh Tris pH 9 before using the concentration.", note)

# ------------------------------------------------------------------ Dilutions
dl = wb.add_worksheet("Dilutions"); dl.freeze_panes(4, 1)
dl.write("A1", "Dilution plan per aptamer (stock → 1 µM intermediate → 2x working solution)", title)
dl.write("A2", "Plan: fold the intermediate (95 °C 5 min, ice ≥10 min, room temperature 20 min), then dilute it into the complete binding buffer on the day. Mix 30 µL working solution + 30 µL VLP/buffer per well.", note)
hd = ["Aptamer", "Wells per aptamer", "Stock used (µM)", "Working solution needed (µL)", "Intermediate to prepare (µL)",
      "Stock volume for the intermediate (µL)", "Buffer for the intermediate (µL)", "Intermediate volume used for the working solution (µL)",
      "Buffer for the working solution (µL)", "Check: pipetting ≥ min. volume", "Pre-dilution advice", "nmol of aptamer used from stock", "Recipe (text)"]
dl.write_row(3, 0, hd, h); dl.set_row(3, 70)
dl.set_column("A:A", 10); dl.set_column("B:L", 14); dl.set_column("M:M", 110)
for i, (name, _, _) in enumerate(APT):
    r = 4 + i; R = r + 1; SR = 4 + i
    dl.write(r, 0, name, bold)
    dl.write(r, 1, 40, inp_n0)
    dl.write_formula(r, 2, f'=IF(Stock!M{SR}="","",Stock!M{SR})', c1)
    dl.write_formula(r, 3, f'=B{R}*AptVol*(1+Overage)', c0)
    dl.write(r, 4, 300, inp_n0)
    dl.write_formula(r, 5, f'=IF(C{R}="","",E{R}*IntUM/C{R})', c2)
    dl.write_formula(r, 6, f'=IF(C{R}="","",E{R}-F{R})', c1)
    dl.write_formula(r, 7, f'=D{R}/FoldIW', c2)
    dl.write_formula(r, 8, f'=D{R}-H{R}', c0)
    dl.write_formula(r, 9, f'=IF(C{R}="","enter readings first",IF(AND(F{R}>=MinPip,H{R}>=MinPip,H{R}<=E{R}),"OK",IF(F{R}<MinPip,"stock volume below minimum",IF(H{R}<MinPip,"working-solution step below minimum","intermediate volume too small"))))', ctxt)
    dl.write_formula(r, 10, f'=IF(C{R}="","",IF(F{R}<MinPip,"Make a 10x pre-dilution of the stock first (1 + 9 in Tris pH 9) and use it as the stock here; or raise the intermediate volume to "&ROUNDUP(MinPip*C{R}/IntUM,0)&" µL.",IF(H{R}>E{R},"Raise the intermediate volume to at least "&ROUNDUP(H{R}*1.2,0)&" µL.","none needed")))', ctxt)
    dl.write_formula(r, 11, f'=IF(C{R}="","",F{R}*C{R}/1000)', c3)
    dl.write_formula(r, 12, f'=IF(C{R}="","",'
                            f'"1) Intermediate "&TEXT(IntUM,"0.##")&" µM: "&TEXT(F{R},"0.00")&" µL stock + "&TEXT(G{R},"0.0")&" µL buffer = "&TEXT(E{R},"0")&" µL; fold. '
                            f'2) Working "&TEXT(WorkNM,"0.##")&" nM: "&TEXT(H{R},"0.00")&" µL intermediate + "&TEXT(I{R},"0")&" µL complete binding buffer = "&TEXT(D{R},"0")&" µL (use "&TEXT(AptVol,"0")&" µL per well)")', ctxt)
    dl.set_row(r, 32)
dl.merge_range(10, 0, 12, 12, "Why two steps: pipetting 2 µL of a 100 µM stock straight into the working volume is too inexact. The 1 µM intermediate (in the buffer without BSA and Tween) is folded once and used for the whole plate. Keep the intermediate in the dark; make the working solution fresh, in LoBind tubes, within 1 hour of use. If you choose the basis 'FAM' on the Constants sheet, every aptamer gets the same FAM concentration even if the labelling differs. Wells per aptamer are an example (40): change them.", note)

wb.close()
strip_cached_values(out)
print("written", out)
