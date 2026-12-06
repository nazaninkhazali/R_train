// Word tutorial: how to draw the Kd chart in Excel. usage: node make_chart_tutorial_docx.js out.docx images_dir
const fs = require('fs'); const D = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer, AlignmentType, LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, VerticalAlign, PageNumber } = D;
const FONT = 'Arial', DARK = '1F4E79', GREY = '5A6B73', CW = 9638;
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' }; const borders = { top: thin, bottom: thin, left: thin, right: thin };
const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 21, bold: o.bold, italics: o.italics, color: o.color, subScript: o.sub });
function rt(s, o = {}) { return s.split(/(\*\*[^*]+\*\*|_\{[^}]*\})/).filter(x => x).map(p => p.startsWith('**') ? run(p.slice(2, -2), { ...o, bold: true }) : p.startsWith('_{') ? run(p.slice(2, -1), { ...o, sub: true }) : run(p, o)); }
const para = (t, o = {}) => new Paragraph({ spacing: { before: o.before ?? 0, after: o.after ?? 110 }, keepNext: o.keepNext, alignment: o.align, children: rt(t, o) });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const bullet = t => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 70 }, children: rt(t) });
const cell = (t, w, o = {}) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
  shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined, margins: { top: 60, bottom: 60, left: 90, right: 90 },
  children: [new Paragraph({ children: rt(t, { size: 19, bold: o.bold, color: o.color }) })] });
const table = (w, head, rows) => new Table({ width: { size: w.reduce((a, b) => a + b), type: WidthType.DXA }, columnWidths: w, rows: [
  new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, w[i], { fill: DARK, color: 'FFFFFF', bold: true })) }),
  ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, w[i])) }))] });
function box(title, lines, color = 'C9A227', fill = 'FFF8E1') {
  const b = sz => ({ style: BorderStyle.SINGLE, size: sz, color });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW], rows: [new TableRow({ cantSplit: true, children: [new TableCell({ width: { size: CW, type: WidthType.DXA },
    borders: { top: b(4), bottom: b(4), left: b(24), right: b(4) }, shading: { fill, type: ShadingType.CLEAR, color: 'auto' }, margins: { top: 100, bottom: 100, left: 160, right: 160 },
    children: [para(title, { bold: true, after: 60 }), ...lines.map(l => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 50 }, children: rt(l, { size: 20 }) }))] })] })] });
}
const dir = process.argv[3]; const HPX = [400, 520, 380, 500, 470, 470, 520, 410];
const pic = (n, alt) => new Paragraph({ alignment: AlignmentType.CENTER, keepLines: true, spacing: { before: 80, after: 60 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(`${dir}/st${n}.png`),
  transformation: { width: 640, height: Math.round(640 * HPX[n - 1] / 1000) }, altText: { title: `Step ${n}`, description: alt, name: `step${n}` } })] });
const cap = t => para(t, { size: 18, italics: true, color: GREY, after: 200, align: AlignmentType.CENTER });
const C = [];
C.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'How to draw the Kd curve in Excel', font: FONT })] }));
C.push(para('Step-by-step tutorial for the one-sheet workbook (FP_Kd_simple_one_sheet.xlsx)', { size: 22, color: GREY, after: 200 }));
C.push(H1('What you will make'));
C.push(para('A chart with **dots** (the average mP you measured at each VLP amount) and a **red line** (the curve the binding equation predicts, using the K_{d} found by Solver), on a logarithmic x-axis. It takes about 5 minutes.'));
C.push(box('Before you start, you need', [
  'The workbook with your data in columns A and B, and **Solver already run** (the green K_{d} boxes show your answer).',
  'The chart table in columns K, L and M: K = each VLP amount once, L = average measured mP, M = average predicted mP. In the example file these are already filled.',
  'The pictures in this tutorial are drawings of Excel for Windows (Microsoft 365). Excel on Mac and older versions look slightly different, but the menu names are the same or very close.']));
C.push(para('', { after: 60 }));

const steps = [
  ['Check the chart table', 'The chart is drawn from three small columns, not from the 60 data rows. Column K lists each different VLP amount once (smallest first, **without 0**: a log axis cannot show 0). Column L averages the measured mP of all wells with that amount, and column M averages the mP the curve predicts. Copy the formulas of L and M down to row 16.',
    'Table for the chart.', 'Tip: if you use your own data, type your own VLP amounts into column K (blue). L and M then fill themselves.'],
  ['Draw the dots', 'Select the cells **K4 to L16**: click K4, hold the mouse button and drag to L16. Open the **Insert** tab, click the **Scatter (X, Y)** icon in the Charts group and choose the **first** option, the dots only (older Excel calls it "Scatter with only Markers"). Excel draws a chart with the measured dots.',
    'Select K4:L16, Insert, Scatter, first option.', 'Tip: choose a scatter chart, not a line chart. A line chart spaces the VLP amounts evenly and the curve would look wrong.'],
  ['Open "Select Data"', 'Right-click on one of the dots and choose **Select Data…** from the menu. (Another way: click the chart, then **Chart Design → Select Data**.)',
    'The dots, and the Select Data… command.', null],
  ['Add the curve as a second series', 'In the "Select Data Source" window click **Add**. In the small window that opens, type a name (for example “curve (predicted)”). Click in **Series X values** and select cells **K5 to K16** with the mouse. Click in **Series Y values**, delete what is there, then select **M5 to M16**. Click **OK**, then **OK** again.',
    'Add a series with X = column K and Y = column M.', 'Tip: X is always the VLP amount (column K), for both series. Only Y changes: L for the dots, M for the curve.'],
  ['Turn the second series into a line', 'The new series appears as dots too. Right-click the new series and choose **Format Data Series…**. In the pane on the right open Fill & Line (the paint-can icon). Under **Line** choose Solid line, pick a colour (red) and a width of 2.25 pt. Tick **Smoothed line**. Under **Marker** choose **None**, so that only the line is left.',
    'Format Data Series: line, smoothed, no marker.', null],
  ['Make the x-axis logarithmic', 'Right-click the numbers under the horizontal axis and choose **Format Axis…**. Under **Bounds** type Minimum **0.1** and Maximum **100**. Under **Units** tick **Logarithmic scale** (base 10). The low VLP amounts are now spread out and the curve looks like an S.',
    'Format Axis: bounds 0.1 to 100 and logarithmic scale.', 'Tip: if Excel says it cannot draw the log scale, a cell in column K is 0 or empty. Take the 0 out of column K.'],
  ['Add the axis titles', 'Click the chart. A **Chart Design** tab appears. Click **Add Chart Element → Axis Titles** and tick **Primary Horizontal** and **Primary Vertical**. Click each title and type **VLP concentration (µg/mL)** and **Fluorescence polarization (mP)**. You can also give the chart a title and put the legend at the bottom with the same menu.',
    'Chart Design: Add Chart Element, Axis Titles.', null],
  ['Check the result', 'The finished chart has the dots (measured) and the red line (curve), a log x-axis from 0.1 to 100 and a y-axis from 0 to 300 mP. The line should pass through or close to the dots. If it does not, the K_{d} is not the best one: run Solver again (Step 4 of the workbook) and the line moves.',
    'The finished chart.', null],
];
steps.forEach(([title, text, alt, tip], i) => {
  C.push(new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, children: [new TextRun({ text: `Step ${i + 1}. ${title}`, font: FONT })] }));
  C.push(para(text, { keepNext: true }));
  C.push(pic(i + 1, alt)); C.push(cap(`Figure ${i + 1}. ${alt}`));
  if (tip) C.push(box('', [tip], '2E7D32', 'E8F5E9'));
});
C.push(H1('Optional: error bars (SD)'));
C.push(para('The curve and K_{d} do not need the SD. If you still want error bars: calculate the SD of the wells of each VLP amount in a new column N (for example with STDEV of the matching wells), then click the dots → **Chart Design → Add Chart Element → Error Bars → More Error Bars Options → Custom → Specify Value**, and select column N for both the positive and the negative value.'));
C.push(H1('If something looks wrong'));
C.push(table([3100, 3300, 3238], ['What you see', 'Likely reason', 'What to do'], [
  ['The dots are in the wrong place or the chart is empty', 'X and Y values swapped, or wrong cells selected', 'Select Data → Edit the series: X = column K, Y = L (dots) or M (curve)'],
  ['The line has corners', 'Smoothed line not ticked, or only a few points', 'Format Data Series → tick Smoothed line'],
  ['The line does not touch the dots', 'Solver has not been run, or the wrong starting values', 'Run Solver (Data → Solver) and check that the total mistake becomes smaller'],
  ['Excel cannot draw the log axis', 'A zero or empty cell in column K', 'Remove the 0 from column K (0 stays in the data in A and B)'],
  ['There are two sets of dots', 'The second series still has markers', 'Format Data Series → Marker → None'],
  ['The axis shows 0.1, 1, 10, 100 but the chart is empty', 'Axis bounds do not fit the data', 'Set the minimum to 0.1 and the maximum to 100 (or to your data range)'],
]));
const doc = new Document({ creator: 'FP lab', title: 'How to draw the Kd curve in Excel',
  styles: { default: { document: { run: { font: FONT, size: 21 } } }, paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 40, bold: true, color: DARK }, paragraph: { spacing: { after: 80 }, keepNext: true } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: DARK }, paragraph: { spacing: { before: 300, after: 110 }, keepNext: true, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 25, bold: true, color: DARK }, paragraph: { spacing: { before: 260, after: 90 }, keepNext: true, outlineLevel: 1 } }] },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run('How to draw the K_d curve in Excel'.replace('K_d', 'Kd'), { size: 16, color: GREY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Page ', { size: 16, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY })] })] }) }, children: C }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('ok', b.length); });
