// Word tutorial: find Kd with Excel Solver. usage: node make_chart_tutorial_docx.js out.docx images_dir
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
const dir = process.argv[3]; const HPX = { '1': 400, '2': 360, '3': 610, '3b': 260, '4': 500, '5': 490, '6': 450, '7': 430 };
const pic = (n, alt) => new Paragraph({ alignment: AlignmentType.CENTER, keepLines: true, keepNext: true, spacing: { before: 80, after: 60 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(`${dir}/sv${n}.png`),
  transformation: { width: 640, height: Math.round(640 * HPX[n] / 1000) }, altText: { title: `Solver step ${n}`, description: alt, name: `sv${n}` } })] });
const cap = t => para(t, { size: 18, italics: true, color: GREY, after: 200, align: AlignmentType.CENTER });
const C = [];
C.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'How to find the Kd with Excel Solver', font: FONT })] }));
C.push(para('Step-by-step tutorial for the one-sheet workbook (FP_Kd_simple_one_sheet.xlsx). Example: Buf-2, 19 Nov plate.', { size: 22, color: GREY, after: 200 }));
C.push(H1('What you will do'));
C.push(para('You have measured the mP of wells with different amounts of VLP. A binding curve has a shape that depends on one number, the **K**_{d} (the VLP amount at which half of the aptamer is bound). Excel cannot see the K_{d} directly. Instead you let **Solver** try values of K_{d} again and again until the curve fits your measurements as closely as possible. It takes about 10 minutes the first time.'));
C.push(box('The idea in four sentences', [
  'The sheet calculates, for every well, the mP the curve **predicts** with a certain K_{d}.',
  'It compares the predicted mP with the **measured** mP and adds up the squared differences: the **total mistake**.',
  'Solver changes three numbers (lowest mP, rise of mP, K_{d}) until the total mistake is as small as possible.',
  'The K_{d} it ends with is the K_{d} of your binding curve.']));
C.push(para('', { after: 40 }));
C.push(box('Two notes', [
  'The first Buf-2 result in the plate template (K_{d} = 30.2 nM VP1, 1.76 µg/mL) was found by trying 251 values of K_{d} one after the other, without Solver. Solver finds the exact minimum: 30.5 nM VP1, 1.78 µg/mL. The two agree within 1%.',
  'I could not run Excel Solver in my environment, so the “after Solver” numbers in the pictures come from the same least-squares fit calculated in Python. Excel should give the same numbers (to about 2 decimals). The pictures are drawings of Excel for Windows (Microsoft 365).'], '2E7D32', 'E8F5E9'));
C.push(para('', { after: 40 }));

const steps = [
  ['1', 'Type your data', 'Open FP_Kd_simple_one_sheet.xlsx. In column A type the VLP amount of every well (µg/mL) and in column B the corrected mP of that well, one row per well. Wells with no VLP (aptamer alone) are typed with **0** and stay in the list. Do not include blanks or fluorescein wells.', 'Columns A and B: one row per well.', 'Tip: the corrected mP is the mP after subtracting the blank for each channel and applying G (see the SOP, Section 8).'],
  ['2', 'Type the numbers the curve needs', 'In the right panel type the **aptamer amount** (I5, in nM) and keep the conversion 17.14 (I6). In the three yellow cells type your first guesses: the lowest mP (I7: about the mP of the aptamer alone, here 52), how much the mP rises (I8: highest minus lowest, here about 210) and K_{d} (I9: here 30). These are only starting points; Solver will change them.', 'The five numbers in I5 to I9.', null],
  ['3', 'Check the formulas in columns C to F', 'These formulas are already in the file. If you start from a blank sheet, type them in row 5 and copy them down. C = VLP amount in nM. D = share of aptamer bound, from the binding equation. E = predicted mP = lowest mP + rise × share bound. F = (measured − predicted) squared. Quick check: on a row with 0 VLP, D is 0 and E equals I7.', 'The four formulas, shown with the start guesses.', 'Tip: to copy a formula down, select C5:F5 and drag the small square in the corner of F5 down to the last data row.'],
  ['4', 'Look at the total mistake', 'Cell I22 adds up column F: **=SUM(F5:F64)**. This is the number Solver will make small. With the start guesses it is about 9782.', 'The total mistake before Solver.', null],
  ['5', 'Switch Solver on (once)', 'Click File → Options → Add-ins. At the bottom choose Manage: Excel Add-ins, click Go…, tick **Solver Add-in** and click OK. A **Solver** button now appears at the far right of the **Data** tab. (Excel for Mac: Tools → Excel Add-ins → tick Solver Add-in.)', 'Enabling the Solver add-in.', null],
  ['6', 'Fill in the Solver window', 'Click Data → **Solver**. Set Objective: **I22**. To: **Min**. By Changing Variable Cells: **I7:I9**. Click Add and enter the constraint **I9 >= 0.000001** (K_{d} cannot be zero or negative). **Untick** “Make Unconstrained Variables Non-Negative”. Solving Method: **GRG Nonlinear**. Click **Solve**.', 'The Solver Parameters window.', 'Tip: instead of typing the cell names you can click the small box and select the cells with the mouse.'],
  ['7', 'Keep the solution', 'After a moment Solver says “Solver found a solution”. Choose **Keep Solver Solution** and click **OK**. The three yellow cells now hold the answer.', 'The Solver Results window.', null],
  ['8', 'Read the result', 'Compare before and after: the total mistake in I22 is smaller (9782 → 8037) and I9 now holds the K_{d}: **30.49 nM VP1**. In µg/mL VLP it is 30.49 ÷ 17.14 = **1.78**. Look at the chart in the workbook: the red line should follow the dots.', 'Before and after Solver, and the result.', null],
];
const picKey = { '1': '1', '2': '2', '3': '3', '4': '3b', '5': '4', '6': '5', '7': '6', '8': '7' };
steps.forEach(([n, title, text, alt, tip]) => {
  C.push(new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, children: [new TextRun({ text: `Step ${n}. ${title}`, font: FONT })] }));
  C.push(para(text, { keepNext: !!tip || true }));
  if (tip) { C.push(box('', [tip], '2E7D32', 'E8F5E9')); C.push(para('', { after: 40, keepNext: true })); }
  C.push(pic(picKey[n], alt)); C.push(cap(`Figure ${n}. ${alt}`));
});
C.push(H1('How do I know it worked?'));
[
  'The total mistake (I22) is **smaller** than before Solver.',
  'The red line goes **through or close to** the dots on the chart.',
  'Solver said “found a solution”, not “could not converge”.',
  'Run Solver again from **different start values**, for example K_{d} = 5, 30 and 300. You should reach the same K_{d}. In my check of the same fit, starting values from 1 to 30,000 nM all ended at 30.49. If the answers differ, keep the one with the smallest total mistake.',
].forEach(t => C.push(bullet(t)));
C.push(H1('If Solver does not work'));
C.push(table([3000, 3300, 3338], ['What you see', 'Likely reason', 'What to do'], [
  ['No Solver button on the Data tab', 'The add-in is not switched on', 'Step 5: File → Options → Add-ins → Go… → tick Solver Add-in'],
  ['“Solver could not find a feasible solution” or “could not converge”', 'Start values very far from the data, or an error in a formula', 'Check that columns C to F show numbers (no #VALUE!); choose start values closer to your data; run Solver again'],
  ['The total mistake did not become smaller', 'Max chosen instead of Min, or the wrong cell as objective', 'Set Objective: I22 and To: Min'],
  ['K_{d} ends at 0.000001 or at a huge number (for example 1,000,000)', 'The data show no binding curve in this range (flat mP, or no plateau)', 'Look at the chart; report “no binding up to the highest VLP” or K_{d} as a limit or estimate'],
  ['The lowest mP or the rise is negative', 'Wrong data: the aptamer-alone wells are not typed as 0, or mP values are mixed up', 'Check columns A and B'],
  ['Different start values give different answers', 'Solver stopped at a poor fit', 'Take the answer with the smallest total mistake in I22'],
]));
C.push(H1('Use it with your own plate'));
[
  'Replace the blue numbers in columns A and B with your own wells and clear the rest of the old rows (the formulas in C to F can stay).',
  'Type your own aptamer amount in I5 (nM) and type start guesses in I7 to I9.',
  'Run Solver (Steps 6 and 7) and read the K_{d} in the green boxes.',
  'Update the chart table in columns K to M with your own VLP amounts (see the tutorial “How to draw the K_{d} curve in Excel”).',
  'Write the result in the plate record of the SOP: K_{d} in µg/mL and in nM VP1, aptamer amount, G and gain.',
].forEach(t => C.push(bullet(t)));
C.push(para('Solver gives one best K_{d} but not its uncertainty. The plate-analysis template also gives the 95% interval (for Buf-2: 1.34 to 2.32 µg/mL).', { before: 100 }));
const doc = new Document({ creator: 'FP lab', title: 'How to find the Kd with Excel Solver',
  styles: { default: { document: { run: { font: FONT, size: 21 } } }, paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 40, bold: true, color: DARK }, paragraph: { spacing: { after: 80 }, keepNext: true } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: DARK }, paragraph: { spacing: { before: 300, after: 110 }, keepNext: true, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 25, bold: true, color: DARK }, paragraph: { spacing: { before: 260, after: 90 }, keepNext: true, outlineLevel: 1 } }] },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run('How to find the Kd with Excel Solver'.replace('K_d', 'Kd'), { size: 16, color: GREY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Page ', { size: 16, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY })] })] }) }, children: C }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('ok', b.length); });
