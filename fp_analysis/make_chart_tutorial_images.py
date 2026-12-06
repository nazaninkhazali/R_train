"""Illustrated Excel mock-ups (HTML -> PNG) for the 'draw the Kd chart in Excel' tutorial.
usage: python3 make_chart_tutorial_images.py WORKDIR   (then: node shots.js WORKDIR)"""
import sys, os, openpyxl, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.interpolate import PchipInterpolator

W = sys.argv[1]; os.makedirs(W, exist_ok=True)
ws = openpyxl.load_workbook('/home/user/R_train/fp_analysis/templates/FP_Kd_simple_one_sheet.xlsx', data_only=True)['Kd_curve']
K = [ws.cell(r, 11).value for r in range(5, 17)]; L = [ws.cell(r, 12).value for r in range(5, 17)]; M = [ws.cell(r, 13).value for r in range(5, 17)]

# ------------------------------------------------------------ charts (what Excel would show)
def chart(name, line=False, log=False, titles=False, final=False, size=(5.2, 3.3)):
    fig, ax = plt.subplots(figsize=size, dpi=140)
    ax.grid(color='#D9D9D9', lw=.8); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#BFBFBF')
    ax.tick_params(colors='#595959', labelsize=8)
    if line:
        xs = np.logspace(np.log10(K[0]), np.log10(K[-1]), 200); ys = PchipInterpolator(np.log10(K), M)(np.log10(xs))
        ax.plot(xs, ys, color='#C00000', lw=2, label='curve (predicted)', zorder=2)
    ax.plot(K, L, 'o', color='#1F4E79' if final else '#4472C4', ms=6, label='measured (average)', zorder=3)
    if log: ax.set_xscale('log'); ax.set_xlim(.1, 100)
    else: ax.set_xlim(0, 30)
    ax.set_ylim(0, 300)
    if log:
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f'{v:g}'))
    if titles:
        ax.set_xlabel('VLP concentration (µg/mL)', fontsize=9, color='#404040'); ax.set_ylabel('Fluorescence polarization (mP)', fontsize=9, color='#404040')
    ax.set_title('Chart Title' if not final else 'Binding curve', fontsize=11, color='#404040')
    if final or line: ax.legend(loc='lower center', bbox_to_anchor=(.5, -.42 if titles else -.3), ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(f'{W}/{name}.png'); plt.close(fig)
chart('c_dots'); chart('c_line', line=True); chart('c_log', line=True, log=True); chart('c_titles', line=True, log=True, titles=True)
chart('c_final', line=True, log=True, titles=True, final=True)

# ------------------------------------------------------------ HTML helpers
CSS = """*{box-sizing:border-box}body{margin:0;font-family:Segoe UI,Arial,sans-serif;font-size:13px;background:#fff}
.screen{position:relative;background:#F3F3F3;overflow:hidden}
.tabs{position:absolute;left:0;top:0;right:0;height:30px;background:#217346;color:#fff;display:flex;gap:2px;padding:4px 8px}
.tab{padding:3px 12px;border-radius:3px 3px 0 0;color:#fff}.tab.on{background:#F3F3F3;color:#217346;font-weight:600}.tab.cd{background:#BFE0C9;color:#217346}
.ribbon{position:absolute;left:0;top:30px;right:0;height:78px;background:#F3F3F3;border-bottom:1px solid #D0D0D0}
.grp{white-space:nowrap;position:absolute;top:6px;height:66px;border-right:1px solid #D0D0D0;padding:2px 10px;color:#444}
.grp b{position:absolute;bottom:2px;left:0;right:0;text-align:center;font-weight:400;font-size:11px;color:#666}
.btn{display:inline-block;width:62px;height:42px;vertical-align:top;white-space:normal;line-height:1.15;border:1px solid #CFCFCF;background:#fff;border-radius:3px;text-align:center;font-size:11px;padding-top:4px;margin-right:4px;color:#333}
.hl{outline:3px solid #C00000;outline-offset:1px}
.c{position:absolute;width:26px;height:26px;border-radius:50%;background:#C00000;color:#fff;font:bold 15px Arial;text-align:center;line-height:26px;box-shadow:0 1px 3px rgba(0,0,0,.4);z-index:50}
.cell{position:absolute;border-right:1px solid #D4D4D4;border-bottom:1px solid #D4D4D4;background:#fff;padding:3px 6px;font-size:13px;white-space:nowrap;overflow:hidden;height:24px;color:#000}
.hdr{background:#E6E6E6;text-align:center;color:#444;font-weight:600}.sel{background:#E2F0E6}
.menu{position:absolute;background:#fff;border:1px solid #AAA;box-shadow:2px 3px 8px rgba(0,0,0,.3);z-index:40;font-size:13px}
.mi{padding:5px 14px;white-space:nowrap}.mi.on{background:#FDE9E7;outline:2px solid #C00000;outline-offset:-2px}
.dlg{position:absolute;background:#F0F0F0;border:1px solid #888;box-shadow:3px 4px 12px rgba(0,0,0,.35);z-index:30}
.dlg h4{margin:0;padding:6px 10px;background:#fff;font-weight:600;font-size:13px;border-bottom:1px solid #CCC}
.inp{border:1px solid #777;background:#fff;padding:3px 6px;height:24px;font-size:13px;white-space:nowrap;overflow:hidden}
.pane{position:absolute;background:#fff;border-left:1px solid #BBB;z-index:20;font-size:13px;padding:10px 14px 10px 50px}
.pane h4{margin:0 0 8px;font-size:14px}.pane .row{margin:7px 0;color:#222}.chk{display:inline-block;width:14px;height:14px;border:1px solid #555;margin-right:6px;vertical-align:-2px;text-align:center;line-height:12px;font-size:12px;background:#fff}
.note{position:absolute;color:#C00000;font-weight:600;font-size:13px;z-index:50}
"""
def page(w, h, inner, name):
    open(f'{W}/{name}.html', 'w').write(f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="screen" style="width:{w}px;height:{h}px">{inner}</div></body></html>')
def circ(n, x, y): return f'<div class="c" style="left:{x}px;top:{y}px">{n}</div>'
def box(x, y, w, h, extra='', cls='', txt=''): return f'<div class="{cls}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{extra}">{txt}</div>'
def tabs(active, extra=()):
    t = ''.join(f'<div class="tab {"on" if n == active else ""}">{n}</div>' for n in ['File', 'Home', 'Insert', 'Page Layout', 'Formulas', 'Data', 'Review', 'View'])
    t += ''.join(f'<div class="tab cd {"on" if n == active else ""}" style="{"background:#F3F3F3" if n == active else ""}">{n}</div>' for n in extra)
    return f'<div class="tabs">{t}</div>'
def cellxy(x, y, w, txt, cls='', extra=''): return f'<div class="cell {cls}" style="left:{x}px;top:{y}px;width:{w}px;{extra}">{txt}</div>'
def grid(x0, y0, cols, rows, sel=None, letters=None, rownums=None, hdrrow=None, widths=None):
    """cols: list of widths; rows: list of lists of text. sel=(r0,r1,c0,c1) inclusive rows/cols of body to shade"""
    out = ''; rh = 24
    cx = [x0 + 46 + sum(cols[:i]) for i in range(len(cols))]
    out += cellxy(x0, y0, 46, '', 'hdr')
    for i, l in enumerate(letters): out += cellxy(cx[i], y0, cols[i], l, 'hdr')
    for r, row in enumerate(rows):
        y = y0 + rh * (r + 1)
        out += cellxy(x0, y, 46, str(rownums[r]), 'hdr')
        for c, v in enumerate(row):
            s = sel and sel[0] <= r <= sel[1] and sel[2] <= c <= sel[3]
            bold = 'font-weight:600;background:#DDEBF7;' if (hdrrow is not None and r == hdrrow) else ''
            al = 'text-align:right;' if isinstance(v, (int, float)) else ''
            vv = (f'{v:g}' if isinstance(v, float) and v == int(v) else (f'{v:.1f}' if isinstance(v, float) and v > 30 else v))
            out += cellxy(cx[c], y, cols[c], vv, 'sel' if s else '', bold + al)
    if sel:
        r0, r1, c0, c1 = sel
        out += box(cx[c0] - 1, y0 + rh * (r0 + 1) - 1, sum(cols[c0:c1 + 1]) + 2, rh * (r1 - r0 + 1) + 2, 'border:2.5px solid #217346;z-index:10;pointer-events:none')
    return out, cx
def img(name, x, y, w): return f'<img src="{name}.png" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;border:1px solid #CCC;background:#fff">'

LET = ['J', 'K', 'L', 'M']
hdrs = ['', 'K: each VLP amount (µg/mL)', 'L: average measured mP', 'M: average predicted mP']
rows = [['Step 5: chart table', '', '', ''], [hdrs[0], 'VLP (µg/mL)', 'Measured mP', 'Predicted mP']]
data_rows = [['', K[i], L[i], M[i]] for i in range(12)]
# ------------------------------------------------------------ S1: the table
g, cx = grid(20, 60, [30, 140, 160, 160], [['', 'VLP (µg/mL)', 'Measured mP', 'Predicted mP']] + data_rows, letters=['J', 'K', 'L', 'M'], rownums=list(range(4, 17)), hdrrow=0)
s1 = ('<div style="position:absolute;left:0;top:0;right:0;height:46px;background:#fff;border-bottom:1px solid #CCC"></div>'
      '<div style="position:absolute;left:10px;top:10px;border:1px solid #AAA;padding:3px 10px;background:#fff;width:70px">L5</div>'
      '<div style="position:absolute;left:96px;top:10px;font:italic 15px Cambria,serif;color:#444">fx</div>'
      '<div class="inp" style="position:absolute;left:130px;top:9px;width:600px;font-family:Consolas,monospace">=AVERAGEIF($A$5:$A$64,K5,$B$5:$B$64)</div>' + g)
s1 += circ(1, 205, 85) + circ(2, 365, 85) + circ(3, 525, 85)
s1 += box(560, 90, 420, 250, 'background:#FFF8E1;border:1px solid #C9A227;padding:10px 14px;font-size:13px;line-height:1.5',
          txt='<b>What is in the table</b><br><b style="color:#C00000">1</b> Column K: each different VLP amount, written once (smallest first, no 0).<br><br>'
              '<b style="color:#C00000">2</b> Column L: the average measured mP of all wells with that VLP amount:<br><span style="font-family:Consolas,monospace;font-size:12px">=AVERAGEIF($A$5:$A$64,K5,$B$5:$B$64)</span><br><br>'
              '<b style="color:#C00000">3</b> Column M: the average mP the curve predicts:<br><span style="font-family:Consolas,monospace;font-size:12px">=AVERAGEIF($A$5:$A$64,K5,$E$5:$E$64)</span><br><br>Copy L and M down to row 16.')
page(1000, 400, s1, 'st1')

# ------------------------------------------------------------ S2: select + insert scatter
def ribbon_insert():
    return ('<div class="ribbon">' + box(10, 6, 150, 66, '', 'grp', '<span class="btn">Table</span><span class="btn">Pictures</span><b>Tables / Illustrations</b>') +
            box(170, 6, 470, 66, '', 'grp', '<span class="btn" style="width:92px">Recommended Charts</span><span class="btn">Column</span><span class="btn">Line</span><span class="btn">Pie</span><span class="btn hl" style="width:120px">Scatter (X, Y) or Bubble ▾</span><b>Charts</b>') + '</div>')
g, cx = grid(20, 130, [30, 140, 160, 160], [['', 'VLP (µg/mL)', 'Measured mP', 'Predicted mP']] + data_rows, letters=['J', 'K', 'L', 'M'], rownums=list(range(4, 17)), hdrrow=0, sel=(0, 12, 1, 2))
s2 = tabs('Insert') + ribbon_insert() + g
menu = ('<div class="menu" style="left:540px;top:112px;width:330px"><div style="padding:4px 10px;font-weight:600;color:#555">Scatter</div>'
        '<div class="mi on">● Scatter  (dots only: "Scatter with only Markers")</div><div class="mi">Scatter with Smooth Lines and Markers</div><div class="mi">Scatter with Smooth Lines</div>'
        '<div class="mi">Scatter with Straight Lines and Markers</div><div class="mi">Scatter with Straight Lines</div></div>')
s2 += menu + circ(1, 100, 200) + circ(2, 162, 62) + circ(3, 640, 36) + circ(4, 878, 150)
s2 += box(420, 330, 560, 150, 'background:#FFF8E1;border:1px solid #C9A227;padding:10px 14px;line-height:1.5', txt='<b style="color:#C00000">1</b> Select the cells <b>K4 to L16</b> (the green box): click K4, hold the mouse button, drag to L16.<br><b style="color:#C00000">2</b> Click the <b>Insert</b> tab.<br><b style="color:#C00000">3</b> Click the <b>Scatter (X, Y)</b> icon in the Charts group.<br><b style="color:#C00000">4</b> Choose the first one: dots only, no lines.')
page(1000, 520, s2, 'st2')

# ------------------------------------------------------------ S3: right-click -> Select Data
s3 = img('c_dots', 40, 30, 520) + '<div style="position:absolute;left:600px;top:26px;font-weight:600">Excel draws the dots. Now add the line:</div>'
s3 += ('<div class="menu" style="left:300px;top:150px;width:260px"><div class="mi">Delete</div><div class="mi">Reset to Match Style</div><div class="mi">Change Series Chart Type…</div>'
       '<div class="mi on">Select Data…</div><div class="mi">3-D Rotation…</div><div class="mi">Add Data Labels</div><div class="mi">Format Data Series…</div></div>')
s3 += circ(1, 210, 118) + circ(2, 570, 195)
s3 += box(600, 70, 380, 200, 'background:#FFF8E1;border:1px solid #C9A227;padding:10px 14px;line-height:1.5', txt='<b style="color:#C00000">1</b> Right-click <b>on one of the dots</b>.<br><br><b style="color:#C00000">2</b> In the menu click <b>Select Data…</b><br><br><span style="color:#555">Alternative: click the chart, then <b>Chart Design → Select Data</b>.</span>')
page(1000, 380, s3, 'st3')

# ------------------------------------------------------------ S4: dialogs
s4 = ('<div class="dlg" style="left:20px;top:20px;width:430px;height:330px"><h4>Select Data Source</h4>'
      '<div style="padding:10px 14px"><div style="font-weight:600;margin-bottom:6px">Legend Entries (Series)</div>'
      '<div style="display:flex;gap:6px;margin-bottom:6px"><div class="inp hl" style="width:70px;text-align:center;background:#EEE">＋ Add</div><div class="inp" style="width:70px;text-align:center;background:#EEE">Edit</div><div class="inp" style="width:80px;text-align:center;background:#EEE">Remove</div></div>'
      '<div style="border:1px solid #888;background:#fff;height:130px;padding:6px"><span class="chk">✓</span> Measured mP</div>'
      '<div style="margin-top:14px;color:#555">Horizontal (Category) Axis Labels …</div></div>'
      '<div style="position:absolute;right:14px;bottom:10px;display:flex;gap:8px"><div class="inp" style="width:70px;text-align:center">OK</div><div class="inp" style="width:70px;text-align:center">Cancel</div></div></div>'
      '<div class="dlg" style="left:490px;top:70px;width:490px;height:270px"><h4>Edit Series</h4><div style="padding:12px 16px">'
      '<div style="margin-bottom:4px">Series name:</div><div class="inp" style="margin-bottom:12px">curve (predicted)</div>'
      '<div style="margin-bottom:4px">Series X values:</div><div class="inp hl" style="margin-bottom:12px;font-family:Consolas,monospace">=Kd_curve!$K$5:$K$16</div>'
      '<div style="margin-bottom:4px">Series Y values:</div><div class="inp hl" style="font-family:Consolas,monospace">=Kd_curve!$M$5:$M$16</div></div>'
      '<div style="position:absolute;right:14px;bottom:10px;display:flex;gap:8px"><div class="inp hl" style="width:70px;text-align:center">OK</div><div class="inp" style="width:70px;text-align:center">Cancel</div></div></div>')
s4 += circ(1, 22, 100) + circ(2, 740, 76 + 8) + circ(3, 462, 125) + circ(4, 462, 183) + circ(5, 955, 335)
s4 += box(20, 370, 960, 110, 'background:#FFF8E1;border:1px solid #C9A227;padding:10px 14px;line-height:1.55', txt='<b style="color:#C00000">1</b> Click <b>Add</b>.  The small “Edit Series” window opens.<br><b style="color:#C00000">2</b> Series name: type any name, for example <i>curve (predicted)</i>.<br><b style="color:#C00000">3</b> Series X values: click the box, then select <b>K5 to K16</b> with the mouse (the VLP amounts).<br><b style="color:#C00000">4</b> Series Y values: delete what is there, click the box, then select <b>M5 to M16</b> (the predicted mP).<br><b style="color:#C00000">5</b> Click <b>OK</b>, and <b>OK</b> again in the first window.')
page(1000, 500, s4, 'st4')

# ------------------------------------------------------------ S5: format the new series as line
s5 = img('c_line', 20, 30, 480)
s5 += ('<div class="pane" style="left:520px;top:0;width:480px;height:430px"><h4>Format Data Series</h4><div style="color:#555;margin-bottom:6px">Series Options ▾ &nbsp; (paint-can icon: Fill &amp; Line)</div>'
       '<div class="row" style="font-weight:600">▾ Line</div><div class="row">&nbsp; ○ No line &nbsp; ● <b>Solid line</b></div><div class="row">&nbsp; Color: <span style="display:inline-block;width:40px;height:14px;background:#C00000;vertical-align:-2px"></span> &nbsp; Width: 2.25 pt</div>'
       '<div class="row">&nbsp; <span class="chk">✓</span> <b>Smoothed line</b></div>'
       '<div class="row" style="font-weight:600;margin-top:16px">▾ Marker</div><div class="row">&nbsp; Marker Options: <span style="outline:3px solid #C00000;padding:1px 8px">● <b>None</b></span></div></div>')
s5 += circ(1, 250, 70) + circ(2, 524, 70) + circ(3, 524, 160) + circ(4, 524, 118)
s5 += box(20, 360, 480, 100, 'background:#FFF8E1;border:1px solid #C9A227;padding:8px 12px;line-height:1.5;font-size:12.5px', txt='<b style="color:#C00000">1</b> Right-click the new series (the dots of <i>curve</i>) → <b>Format Data Series…</b><br><b style="color:#C00000">2</b> Fill &amp; Line → <b>Line</b> → Solid line, colour, width.<br><b style="color:#C00000">3</b> <b>Marker → None</b> (so only the line is left).<br><b style="color:#C00000">4</b> Tick <b>Smoothed line</b>.')
page(1000, 470, s5, 'st5')

# ------------------------------------------------------------ S6: log axis
s6 = img('c_log', 20, 30, 480)
s6 += ('<div class="pane" style="left:520px;top:0;width:480px;height:430px"><h4>Format Axis</h4><div style="color:#555;margin-bottom:6px">Axis Options (bar-chart icon)</div>'
       '<div class="row" style="font-weight:600">▾ Bounds</div><div class="row">&nbsp; Minimum &nbsp; <span class="inp" style="display:inline-block;width:80px">0.1</span> &nbsp; Maximum &nbsp; <span class="inp" style="display:inline-block;width:80px">100</span></div>'
       '<div class="row" style="font-weight:600;margin-top:12px">▾ Units</div>'
       '<div class="row"><span class="chk" style="outline:3px solid #C00000;outline-offset:2px">✓</span> <b>Logarithmic scale</b> &nbsp; Base <span class="inp" style="display:inline-block;width:50px">10</span></div></div>')
s6 += circ(1, 440, 282) + circ(2, 524, 70) + circ(3, 524, 122)
s6 += box(20, 360, 480, 100, 'background:#FFF8E1;border:1px solid #C9A227;padding:8px 12px;line-height:1.5;font-size:12.5px', txt='<b style="color:#C00000">1</b> Right-click the <b>numbers on the horizontal axis</b> → <b>Format Axis…</b><br><b style="color:#C00000">2</b> Bounds: Minimum <b>0.1</b>, Maximum <b>100</b>.<br><b style="color:#C00000">3</b> Tick <b>Logarithmic scale</b> (base 10).')
page(1000, 470, s6, 'st6')

# ------------------------------------------------------------ S7: axis titles
rib = ('<div class="ribbon">' + box(10, 6, 260, 66, '', 'grp', '<span class="btn hl" style="width:110px">Add Chart Element ▾</span><span class="btn" style="margin-left:10px">Quick Layout</span><b>Chart Layouts</b>') + '</div>')
s7 = tabs('Chart Design', ('Chart Design', 'Format')).replace('tab cd on', 'tab cd on') + rib
s7 += ('<div class="menu" style="left:16px;top:112px;width:240px"><div class="mi">Axes</div><div class="mi on">Axis Titles ▸</div><div class="mi">Chart Title</div><div class="mi">Data Labels</div><div class="mi">Error Bars</div><div class="mi">Gridlines</div><div class="mi">Legend</div></div>'
       '<div class="menu" style="left:262px;top:140px;width:230px"><div class="mi on">Primary Horizontal</div><div class="mi on">Primary Vertical</div></div>')
s7 += img('c_titles', 515, 120, 470) + circ(1, 60, 84) + circ(2, 228, 142) + circ(3, 496, 142)
s7 += box(16, 330, 480, 150, 'background:#FFF8E1;border:1px solid #C9A227;padding:8px 12px;line-height:1.5;font-size:12.5px', txt='<b style="color:#C00000">1</b> Click the chart. A <b>Chart Design</b> tab appears. Click <b>Add Chart Element</b>.<br><b style="color:#C00000">2</b> <b>Axis Titles</b>.<br><b style="color:#C00000">3</b> Tick <b>Primary Horizontal</b> and <b>Primary Vertical</b>.<br>Click each title and type: <i>VLP concentration (µg/mL)</i> and <i>Fluorescence polarization (mP)</i>.')
page(1000, 520, s7, 'st7')

# ------------------------------------------------------------ S8: final
s8 = img('c_final', 40, 20, 600)
s8 += box(660, 40, 320, 270, 'background:#E8F5E9;border:1px solid #2E7D32;padding:12px 16px;line-height:1.6', txt='<b>The finished chart</b><br>● Dots: average measured mP of each VLP amount<br>━ Line: the curve with the Kd found by Solver<br>X axis: logarithmic, 0.1 to 100 µg/mL<br>Y axis: 0 to 300 mP<br><br><b>Check:</b> the line should go through or close to the dots.')
page(1000, 410, s8, 'st8')
print('html written')
