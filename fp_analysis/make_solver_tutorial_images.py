"""Illustrated mock-ups (HTML -> PNG) for the 'find Kd with Solver' tutorial. usage: python3 make_solver_tutorial_images.py WORKDIR"""
import sys, os, openpyxl, numpy as np
W = sys.argv[1]; os.makedirs(W, exist_ok=True)
src = open('make_chart_tutorial_images.py').read()
a = src.index('# ------------------------------------------------------------ HTML helpers'); b = src.index("LET = ['J'")
exec(src[a:b])          # CSS, page(), circ(), box(), tabs(), cellxy(), grid(), img()
ws = openpyxl.load_workbook('templates/FP_Kd_simple_one_sheet.xlsx', data_only=True)['Kd_curve']
data = [(ws.cell(r, 1).value, ws.cell(r, 2).value) for r in range(5, 44)]
APT, CONV = 5.0, 17.14; B0, R0, K0 = 52.0, 210.0, 30.0
def row_vals(a, b, base, rise, K):
    C = a * CONV; D = 2 * C / (APT + C + K + np.sqrt((APT + C + K) ** 2 - 4 * APT * C)); E = base + rise * D; return C, D, E, (b - E) ** 2
NOTE = 'background:#FFF8E1;border:1px solid #C9A227;padding:10px 14px;line-height:1.55'
def sel_idx(vals): return [i for i, (a_, b_) in enumerate(data) if a_ in vals]

# ---- S1 data
g, cx = grid(20, 20, [100, 130], [['VLP in the well (µg/mL)', 'Measured mP']] + [[a_, b_] for a_, b_ in data[:9]] + [['…', '…']] + [[a_, b_] for a_, b_ in data[-3:]],
             letters=['A', 'B'], rownums=[4] + list(range(5, 14)) + ['…', 42, 43, 44], hdrrow=0)
s = g + circ(1, 100, 24) + circ(2, 230, 24) + circ(3, 20 + 46 + 230 + 14, 20 + 24 * 11) + box(340, 24, 640, 330, NOTE, '', txt=
    '<b>What goes in columns A and B</b><br><br><b style="color:#C00000">1</b> Column A: the VLP amount in each well, in µg/mL (the final amount in the well). Type the same amount in every replicate well.<br><br>'
    '<b style="color:#C00000">2</b> Column B: the corrected mP of that well (blank subtracted for each channel, G applied). One row per well.<br><br>'
    '<b style="color:#C00000">3</b> The wells with <b>no VLP</b> (aptamer alone) are typed with <b>0</b>. They are part of the fit: they fix the bottom of the curve.<br><br>'
    '<b>Do not include</b> the blank wells (buffer, VLP-only controls) or the fluorescein wells. The example has 39 rows: 36 titration wells and 3 aptamer-alone wells.<br><br>Type your numbers in blue; leave C to F empty, they are formulas.')
page(1000, 400, s, 'sv1')

# ---- S2 start numbers
s = box(20, 16, 560, 24, 'font-weight:600;background:#FFE699;padding:3px 10px', txt='STEP 2: the numbers the curve needs')
rows2 = [('Aptamer amount in the well (nM). Type your own.', 5.00, 'plain'), ('nM VP1 in 1 µg/mL VLP (fixed, do not change)', 17.14, 'plain'),
         ('Curve level with no VLP (mP). Start with 52', 52.00, 'yellow'), ('How much the curve rises (mP). Start with 210', 210.00, 'yellow'), ('Kd in nM VP1. Start with 30', 30.00, 'yellow')]
for i, (t, v, k) in enumerate(rows2):
    y = 44 + i * 26
    s += cellxy(20, y, 46, str(5 + i), 'hdr') + cellxy(66, y, 440, t) + cellxy(506, y, 90, f'{v:.2f}', '', 'text-align:right;font-weight:600;color:#0000FF;' + ('background:#FFF2CC;' if k == 'yellow' else ''))
s += cellxy(20, 14 + 24, 0, '') + box(20, 44 - 28 + 0, 0, 0)
s += box(500, 196, 96, 0, '')
s = s.replace('', '')
s += circ(1, 604, 44) + circ(2, 604, 96) + circ(3, 604, 122) + circ(4, 604, 148)
s += box(20, 190, 960, 150, NOTE, '', txt='<b style="color:#C00000">1</b> <b>I5 aptamer amount:</b> the aptamer concentration in the well, in nM (from the NanoDrop FAM concentration). Example: 5 nM.<br>'
    '<b style="color:#C00000">2</b> <b>I6 conversion:</b> 17.14 nM VP1 in 1 µg/mL VLP. Do not change it.<br>'
    '<b style="color:#C00000">3</b> <b>I7 and I8, the yellow cells:</b> your first guess of the lowest mP (the aptamer-alone level, about 52) and of how much the mP rises (about 210). Guess from the data: look at the lowest and the highest mP.<br>'
    '<b style="color:#C00000">4</b> <b>I9, the yellow cell:</b> your first guess of K<sub>d</sub> in nM VP1. A guess of 30 is fine: Solver finds the right value from many starting points.')
page(1000, 360, s, 'sv2')

# ---- S3 formulas
hd = ['VLP (µg/mL)', 'Measured mP', 'VLP in nM VP1', 'Share bound', 'Predicted mP', 'Mistake²']
rows = [hd]
for a_, b_ in data[:8] + data[-2:]:
    C, D, E, F_ = row_vals(a_, b_, B0, R0, K0); rows.append([a_, b_, f'{C:.1f}', f'{D:.3f}', f'{E:.1f}', f'{F_:.1f}'])
rows.insert(9, ['…', '…', '…', '…', '…', '…'])
g, cx = grid(20, 52, [110, 110, 120, 110, 120, 110], rows, letters=list('ABCDEF'), rownums=[4] + list(range(5, 13)) + ['…', 43, 44], hdrrow=0, sel=(1, 1, 3, 3))
s = ('<div style="position:absolute;left:0;top:0;right:0;height:42px;background:#fff;border-bottom:1px solid #CCC"></div>'
     '<div style="position:absolute;left:10px;top:9px;border:1px solid #AAA;padding:3px 10px;background:#fff;width:70px">D5</div><div style="position:absolute;left:96px;top:10px;font:italic 15px Cambria,serif;color:#444">fx</div>'
     '<div class="inp" style="position:absolute;left:130px;top:8px;width:760px;font-family:Consolas,monospace">=2*C5/($I$5+C5+$I$9+SQRT(($I$5+C5+$I$9)^2-4*$I$5*C5))</div>') + g
s += circ(1, 106, 56) + circ(2, 336, 56) + circ(3, 566, 56) + circ(4, 686, 56)
s += box(20, 372, 960, 220, NOTE, '', txt='<b>The four formulas (typed once in row 5, then copied down the column)</b><br>'
    '<b style="color:#C00000">C</b> <span style="font-family:Consolas">=A5*$I$6</span> : VLP amount in nM VP1.<br>'
    '<b style="color:#C00000">D</b> <span style="font-family:Consolas">=2*C5/($I$5+C5+$I$9+SQRT(($I$5+C5+$I$9)^2-4*$I$5*C5))</span> : share of the aptamer stuck to VLP, from the binding equation (0 = none, 1 = all). It uses your aptamer amount (I5) and the Kd guess (I9).<br>'
    '<b style="color:#C00000">E</b> <span style="font-family:Consolas">=$I$7+$I$8*D5</span> : predicted mP = lowest mP + rise × share bound.<br>'
    '<b style="color:#C00000">F</b> <span style="font-family:Consolas">=(B5-E5)^2</span> : the “mistake” of the curve: measured minus predicted, squared.<br><br>'
    '<b>Quick check:</b> on a row with 0 VLP, C = 0, D = 0 and E = I7. The numbers above use the start guesses (52, 210, 30), so many mistakes are still big.<br>Select C5:F5, then drag the small square at the corner of F5 down to the last row of data.')
page(1000, 610, s, 'sv3')

# ---- S3b total
tot = sum(row_vals(a_, b_, B0, R0, K0)[3] for a_, b_ in data)
s = cellxy(20, 20, 46, '22', 'hdr') + cellxy(66, 20, 520, 'Total mistake of the curve (Solver makes this small)') + cellxy(586, 20, 110, f'{tot:.1f}', '', 'text-align:right;font-weight:700')
s += ('<div style="position:absolute;left:0;top:70px;right:0;height:40px;background:#fff;border-top:1px solid #CCC;border-bottom:1px solid #CCC"></div>'
      '<div style="position:absolute;left:10px;top:78px;border:1px solid #AAA;padding:3px 10px;background:#fff;width:70px">I22</div><div style="position:absolute;left:96px;top:80px;font:italic 15px Cambria,serif;color:#444">fx</div>'
      '<div class="inp" style="position:absolute;left:130px;top:77px;width:300px;font-family:Consolas,monospace">=SUM(F5:F64)</div>')
s += circ(1, 704, 20) + box(20, 130, 960, 110, NOTE, '', txt='<b style="color:#C00000">1</b> <b>I22</b> adds up the “mistakes” of all wells: <span style="font-family:Consolas">=SUM(F5:F64)</span>. It is the one number Solver tries to make as small as possible. With the start guesses it is about 9782; after Solver it is about 8037.<br><br>A small total means the curve follows the measured mP. A big total means the curve is far from the data.')
page(1000, 260, s, 'sv3b')

# ---- S4 enable Solver
rib = ('<div class="ribbon">' + box(10, 6, 200, 66, '', 'grp', '<span class="btn">Get Data</span><span class="btn">Refresh All</span><b>Get &amp; Transform</b>') + box(220, 6, 220, 66, '', 'grp', '<span class="btn">Sort</span><span class="btn">Filter</span><b>Sort &amp; Filter</b>') +
       box(450, 6, 190, 66, '', 'grp', '<span class="btn">Data Analysis</span><span class="btn hl">Solver</span><b>Analyze</b>') + '</div>')
s = tabs('Data') + rib
s += ('<div class="dlg" style="left:20px;top:130px;width:520px;height:300px"><h4>Excel Options</h4><div style="position:absolute;left:0;top:34px;width:178px;bottom:0;background:#fff;border-right:1px solid #CCC;padding:8px 12px;line-height:1.9;color:#333">General<br>Formulas<br>Data<br>Proofing<br>Save<br>Advanced<br>Customize Ribbon<br>Quick Access Toolbar<br><span style="background:#FDE9E7;outline:2px solid #C00000;padding:0 4px">Add-ins</span></div>'
      '<div style="position:absolute;left:196px;top:50px;right:14px"><b>View and manage Microsoft Office Add-ins.</b><div style="margin-top:80px">Manage: <span class="inp" style="display:inline-block;width:150px">Excel Add-ins ▾</span> <span class="inp hl" style="display:inline-block;width:60px;text-align:center;background:#EEE">Go…</span></div></div></div>'
      '<div class="dlg" style="left:580px;top:150px;width:390px;height:250px"><h4>Add-ins</h4><div style="padding:12px 16px;line-height:2"><div style="font-weight:600">Add-ins available:</div><div style="background:#fff;border:1px solid #888;padding:6px 10px;height:110px">'
      '<span class="chk">&nbsp;</span> Analysis ToolPak<br><span class="chk hl" style="outline:3px solid #C00000">✓</span> <b>Solver Add-in</b><br><span class="chk">&nbsp;</span> Euro Currency Tools</div></div>'
      '<div style="position:absolute;right:14px;bottom:10px;display:flex;gap:8px"><div class="inp hl" style="width:70px;text-align:center">OK</div><div class="inp" style="width:70px;text-align:center">Cancel</div></div></div>')
s += circ(1, 50, 2) + circ(2, 190, 392) + circ(3, 480, 270) + circ(4, 1022 - 60, 280) + circ(5, 580, 100) + circ(6, 662, 36)
s += '<div class="note" style="left:20px;top:445px;color:#333;font-weight:400;width:960px;line-height:1.5">' \
     '<b style="color:#C00000">1</b> File → <b>Options</b>. <b style="color:#C00000">2</b> Click <b>Add-ins</b>. <b style="color:#C00000">3</b> At the bottom: Manage <b>Excel Add-ins</b> → <b>Go…</b> <b style="color:#C00000">4</b> Tick <b>Solver Add-in</b> → OK. ' \
     '<b style="color:#C00000">5</b> Now a <b>Solver</b> button appears on the <b>Data</b> tab, at the far right (Analyze group). You only do this once.</div>'
s = s.replace(circ(4, 1022 - 60, 280), circ(4, 886, 280)).replace(circ(5, 580, 100), '').replace(circ(6, 662, 36), circ(5, 668, 36))
page(1000, 500, s, 'sv4')

# ---- S5 Solver parameters
s = ('<div class="dlg" style="left:20px;top:10px;width:700px;height:470px"><h4>Solver Parameters</h4><div style="padding:14px 18px;line-height:1.3">'
     '<div style="display:flex;align-items:center;gap:10px"><div style="width:190px">Set Objective:</div><div class="inp hl" style="width:200px;font-family:Consolas,monospace">$I$22</div></div>'
     '<div style="display:flex;align-items:center;gap:14px;margin:14px 0">To: <span>○ Max</span> <span style="outline:3px solid #C00000;padding:1px 8px">◉ <b>Min</b></span> <span>○ Value Of:</span><span class="inp" style="width:60px">0</span></div>'
     '<div style="display:flex;align-items:center;gap:10px"><div style="width:190px">By Changing Variable Cells:</div><div class="inp hl" style="width:300px;font-family:Consolas,monospace">$I$7:$I$9</div></div>'
     '<div style="margin:16px 0 4px">Subject to the Constraints:</div><div style="display:flex;gap:10px"><div style="background:#fff;border:1px solid #888;width:460px;height:80px;padding:6px;font-family:Consolas,monospace"><span style="outline:3px solid #C00000">$I$9 &gt;= 0.000001</span></div>'
     '<div style="display:flex;flex-direction:column;gap:5px"><div class="inp" style="width:90px;text-align:center;background:#EEE">Add</div><div class="inp" style="width:90px;text-align:center;background:#EEE">Change</div><div class="inp" style="width:90px;text-align:center;background:#EEE">Delete</div></div></div>'
     '<div style="margin:14px 0"><span class="chk" style="outline:3px solid #C00000;outline-offset:2px">&nbsp;</span> Make Unconstrained Variables Non-Negative <span style="color:#C00000;font-weight:600">(leave this unticked)</span></div>'
     '<div style="display:flex;align-items:center;gap:10px;margin-top:6px"><div style="width:190px">Select a Solving Method:</div><div class="inp hl" style="width:200px">GRG Nonlinear ▾</div></div></div>'
     '<div style="position:absolute;right:16px;bottom:12px;display:flex;gap:8px"><div class="inp" style="width:70px;text-align:center">Help</div><div class="inp" style="width:70px;text-align:center">Close</div><div class="inp hl" style="width:80px;text-align:center;font-weight:700">Solve</div></div></div>')
s += circ(1, 330, 24) + circ(2, 262, 66 + 4) + circ(3, 580, 118) + circ(4, 20 + 18 + 460 + 8, 168) + circ(5, 540, 292) + circ(6, 560, 326) + circ(7, 700, 440)
s += box(740, 20, 250, 450, NOTE + ';font-size:12.5px', '', txt='<b>Fill in the window</b><br><br><b style="color:#C00000">1</b> Set Objective: click cell <b>I22</b> (the total mistake).<br><br><b style="color:#C00000">2</b> To: choose <b>Min</b>.<br><br><b style="color:#C00000">3</b> By Changing Variable Cells: select <b>I7:I9</b> (the three yellow cells).<br><br><b style="color:#C00000">4</b> Constraint: click <b>Add</b>, Cell Reference <b>I9</b>, <b>&gt;=</b>, Constraint <b>0.000001</b>, OK. (K<sub>d</sub> cannot be zero or negative.)<br><br><b style="color:#C00000">5</b> <b>Untick</b> “Make Unconstrained Variables Non-Negative”.<br><br><b style="color:#C00000">6</b> Method: <b>GRG Nonlinear</b>.<br><br><b style="color:#C00000">7</b> Click <b>Solve</b>.')
page(1000, 490, s, 'sv5')

# ---- S6 solver results
s = ('<div class="dlg" style="left:140px;top:20px;width:700px;height:300px"><h4>Solver Results</h4><div style="padding:16px 22px;line-height:1.6">'
     '<div>Solver found a solution. All Constraints and optimality conditions are satisfied.</div>'
     '<div style="margin-top:16px;display:flex;gap:40px"><div><span style="outline:3px solid #C00000;padding:1px 6px">◉ <b>Keep Solver Solution</b></span><br>○ Restore Original Values</div>'
     '<div style="background:#fff;border:1px solid #888;padding:6px 14px;width:200px;line-height:1.8">Reports<br>Answer<br>Sensitivity<br>Limits</div></div>'
     '<div style="margin-top:16px;color:#555">☐ Return to Solver Parameters Dialog &nbsp;&nbsp; ☐ Outline Reports</div></div>'
     '<div style="position:absolute;right:16px;bottom:12px;display:flex;gap:8px"><div class="inp hl" style="width:70px;text-align:center;font-weight:700">OK</div><div class="inp" style="width:70px;text-align:center">Cancel</div></div></div>')
s += circ(1, 336, 100) + circ(2, 700, 262)
s += box(140, 340, 700, 90, NOTE, '', txt='<b style="color:#C00000">1</b> Wait a second. Solver changes I7, I8 and I9 until the total mistake cannot get smaller. Choose <b>Keep Solver Solution</b>.<br><b style="color:#C00000">2</b> Click <b>OK</b>. The three yellow cells now hold the answer.<br><span style="color:#555">If the message says something else, see “If Solver does not work” below.</span>')
page(1000, 450, s, 'sv6')

# ---- S7 result before / after
s = (box(20, 16, 960, 28, 'font-weight:600;background:#1F4E79;color:#fff;padding:5px 10px', txt='Before and after Solver (example: Buf-2, 19 Nov)'))
head = ['', 'Before (your start guess)', 'After Solver']
rows7 = [['I7  lowest mP', '52.00', '41.85'], ['I8  rise of mP', '210.00', '232.50'], ['I9  Kd (nM VP1)', '30.00', '30.49'], ['I22  total mistake', '9782.3', '8036.9']]
xs = [20, 300, 600]; ws_ = [280, 300, 380]
for j, h in enumerate(head): s += cellxy(xs[j], 52, ws_[j], h, 'hdr')
for i, r in enumerate(rows7):
    for j, v in enumerate(r): s += cellxy(xs[j], 76 + 24 * i, ws_[j], v, '', 'font-weight:600;' + ('background:#FFF2CC;' if j == 2 and i < 3 else '') + ('text-align:right;' if j else ''))
s += box(20, 190, 960, 56, 'background:#E8F5E9;border:1px solid #2E7D32;padding:10px 16px;line-height:1.6;font-size:14px', txt='<b>RESULT</b> &nbsp; Kd in nM VP1: <b>30.49</b> &nbsp;&nbsp;|&nbsp;&nbsp; Kd in µg/mL VLP (= Kd ÷ 17.14): <b>1.78</b> &nbsp;&nbsp;|&nbsp;&nbsp; wells used: 39')
s += circ(1, 940, 50) + circ(2, 940, 196)
s += box(20, 270, 960, 120, NOTE, '', txt='<b style="color:#C00000">1</b> Compare the numbers: the total mistake becomes smaller (9782 → 8037), so the curve is closer to the data. If it did not become smaller, Solver did not work.<br><b style="color:#C00000">2</b> Read the result in the green boxes: <b>K<sub>d</sub> = 30.5 nM VP1 = 1.78 µg/mL VLP</b>. This is the VLP amount at which half of the aptamer is bound (apparent K<sub>d</sub>, per VP1 or per µg/mL).')
page(1000, 430, s, 'sv7')
print('ok')
