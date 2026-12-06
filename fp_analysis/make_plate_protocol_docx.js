const fs = require('fs');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer, AlignmentType, PageOrientation,
  LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, VerticalAlign, PageNumber, SectionType } = D;

const FONT = 'Arial', DARK = '1F4E79', GREY = '5A6B73';
const SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2];
const NM = 17.14;
const LET = 'ABCDEFGH';
const g = v => (+v.toFixed(2)).toString();
const nm = v => (v * NM >= 100 ? (v * NM).toFixed(0) : (v * NM).toFixed(1));

const COL = { S: '9DC3E6', B: 'F8CBAD', A: 'C5E0B4', AB: 'E7E6E6', VB: 'BFBFBF', F: 'FFE699', FB: 'FFF2CC', '-': 'FFFFFF' };
const role = (r, c) => r <= 2 ? 'S' : r <= 4 ? 'B' : r === 5 ? (c < 3 ? 'F' : c < 6 ? 'FB' : c < 9 ? 'AB' : 'A') : (r === 6 && c < 3 ? 'VB' : '-');
const conc = (r, c) => r <= 2 ? SERIES[r * 4 + Math.floor(c / 3)] : r <= 4 ? SERIES[(r - 3) * 6 + Math.floor(c / 2)] : null;
const rng = (r, c0, n) => n > 1 ? `${LET[r]}${c0 + 1}–${LET[r]}${c0 + n}` : `${LET[r]}${c0 + 1}`;

// ---------- small builders
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 20, bold: o.bold, italics: o.italics, color: o.color });
const para = (t, o = {}) => new Paragraph({
  alignment: o.align, spacing: { before: o.before ?? 0, after: o.after ?? 100, line: o.line }, keepNext: o.keepNext,
  children: Array.isArray(t) ? t : [run(t, o)],
});
function cell(content, w, o = {}) {
  const kids = (Array.isArray(content) ? content : [content]).map(c => typeof c === 'string'
    ? para(c, { size: o.size || 18, bold: o.bold, color: o.color, align: o.align, after: 0 }) : c);
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: o.mt ?? 60, bottom: o.mt ?? 60, left: 90, right: 90 }, children: kids,
  });
}
function table(widths, header, rows, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const hr = new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, widths[i], { fill: DARK, color: 'FFFFFF', bold: true, align: AlignmentType.LEFT, size: o.hsize || 18 })) });
  const body = rows.map(r => new TableRow({ cantSplit: true, children: r.map((v, i) => {
    const spec = (v && typeof v === 'object' && !Array.isArray(v) && v.t !== undefined) ? v : { t: v };
    return cell(spec.t, widths[i], { fill: spec.fill, bold: spec.bold, align: spec.align, size: o.size || 18, color: spec.color });
  }) }));
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: [hr, ...body] });
}
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const caption = t => para(t, { size: 18, italics: true, color: GREY, before: 80, after: 200 });
const bullet = (t, ref = 'bul') => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 80 }, children: Array.isArray(t) ? t : [run(t)] });
const step = (parts) => new Paragraph({ numbering: { reference: 'steps', level: 0 }, spacing: { after: 120 }, children: parts });
const callout = (title, lines, w) => new Table({
  width: { size: w, type: WidthType.DXA }, columnWidths: [w],
  rows: [new TableRow({ children: [new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: { top: { style: BorderStyle.SINGLE, size: 4, color: 'C9A227' }, bottom: { style: BorderStyle.SINGLE, size: 4, color: 'C9A227' },
      left: { style: BorderStyle.SINGLE, size: 24, color: 'C9A227' }, right: { style: BorderStyle.SINGLE, size: 4, color: 'C9A227' } },
    shading: { fill: 'FFF8E1', type: ShadingType.CLEAR, color: 'auto' }, margins: { top: 100, bottom: 100, left: 160, right: 160 },
    children: [para(title, { bold: true, size: 20, after: 60 }), ...lines.map(l => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 50 }, children: [run(l, { size: 19 })] }))],
  })] })],
});

// ---------- page geometry (A4)
const PORT = { w: 11906, h: 16838, m: 1134 };       // content width 9638
const CW_P = PORT.w - 2 * PORT.m;                     // 9638
const CW_L = PORT.h - 2 * PORT.m;                     // 14570
const hdr = t => new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run(t, { size: 16, color: GREY })] })] });
const ftr = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [run('Page ', { size: 16, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY })] })] });
const HEADER_TXT = 'FP binding assay: plate set-up';

// =============== SECTION 1 (portrait): protocol
const s1 = [];
s1.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'FP binding assay: plate set-up protocol', font: FONT })] }));
s1.push(para('Aptamer titration against VLPs, fluorescence polarization on the Tecan Spark 20M, 60 µL per well', { size: 22, color: GREY, after: 240 }));

s1.push(H1('1. Purpose'));
s1.push(para('This document describes how one plate is prepared: what goes into every well, in what volume, and why. The same standard map is used for every aptamer, so all plates are analysed in the same way. Each titration is run in triplicate, with a VLP-only control, an aptamer-alone control, a fluorescein G-factor check, and a buffer blank for every group of controls.', { after: 160 }));

s1.push(H1('2. Protocol'));
s1.push(step([run('Aptamer quality and concentration. ', { bold: true }), run('Measure the aptamers on the NanoDrop to check their quality and concentration, and the FAM tag concentration (A260 and A494). Work from the FAM concentration.')]));
s1.push(step([run('VLP serial dilution. ', { bold: true }), run('Prepare the dilution series in LoBind protein tubes, in the same buffer used to fold the aptamers, with BSA and Tween 20 to avoid aggregation. Make about 160 µL of each concentration, at twice the final concentration (2×): 3 wells × 30 µL for incubation with the aptamer, and 2 wells × 30 µL as controls. To the control wells add 30 µL of VLP buffer to reach 60 µL.')]));
s1.push(step([run('Aptamer working solution. ', { bold: true }), run('Prepare each aptamer in its own binding buffer at 2× the final concentration. Heat it to 90 °C, then let it rest at room temperature for at least 20 minutes.')]));
s1.push(step([run('Titration wells. ', { bold: true }), run('Add 30 µL of the 2× aptamer to 30 µL of each VLP concentration, in triplicate (equal volumes, 60 µL total).')]));
s1.push(step([run('Control wells (each in triplicate, 60 µL):', { bold: true })]));
['Fluorescein: 1 nM fluorescein in 20 mM NaOH (G-factor check).',
 'NaOH: 20 mM NaOH alone, the background for the fluorescein wells.',
 'Aptamer alone: 30 µL of the 2× aptamer (same concentration as in the titration) plus 30 µL aptamer binding buffer.',
 'Aptamer binding buffer alone: background for the aptamer-alone wells.',
 'VLP buffer alone: background for the VLP-only control wells.'].forEach(t => s1.push(new Paragraph({ numbering: { reference: 'sub', level: 0 }, spacing: { after: 60 }, children: [run(t)] })));
s1.push(step([run('Incubate and read. ', { bold: true }), run('Incubate and read with the fixed manual gain and the fixed G factor of the method file (incubation time and temperature: ________; gain: ________; G: ________).')]));

s1.push(para('', { after: 60 }));
s1.push(callout('Points to check before you start', [
  'Step 2 of the original text says 20 µL of VLP per titration well. This document uses 30 µL, because 30 µL VLP + 30 µL aptamer = 60 µL. With 3 × 30 + 2 × 30 = 150 µL, the 160 µL per tube is enough.',
  'The 12 concentrations in this document are final in-well values. The tubes therefore hold twice these values (Table 5).',
  'Fluorescein is listed as written (1 nM in 20 mM NaOH). The calibration SOP uses 5 nM in 10 mM NaOH, which gives a stronger signal over the blank and a less noisy G.',
], CW_P));

s1.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun({ text: '3. What to prepare', font: FONT })] }));
s1.push(para('Volumes used by one plate, and a suggested amount to prepare (about 20–30% extra, rounded).', { after: 100 }));
const budget = [
  ['VLP dilutions (12 tubes)', '2× final concentration, in folding buffer with BSA + Tween 20', '150 µL per tube', '160 µL per tube'],
  ['Aptamer, 2×', '36 titration + 3 aptamer-alone wells × 30 µL = 39 × 30 µL', '1170 µL', '1400 µL'],
  ['VLP buffer', '24 VLP-only control wells × 30 µL + 3 blank wells × 60 µL', '900 µL', '1100 µL (plus the diluent for the series)'],
  ['Aptamer binding buffer', '3 aptamer-alone wells × 30 µL + 3 blank wells × 60 µL', '270 µL', '350 µL'],
  ['Fluorescein, 1 nM in 20 mM NaOH', '3 wells × 60 µL', '180 µL', '250 µL'],
  ['20 mM NaOH', '3 wells × 60 µL (and the fluorescein dilution)', '180 µL', '500 µL'],
];
s1.push(table([2300, 3938, 1500, 1900], ['Reagent', 'Used for', 'Needed', 'Prepare'], budget));
s1.push(caption('Table 1. Reagent budget for one plate (96-well, 60 µL per well).'));

s1.push(H2('Aptamer concentration'));
s1.push(table([1700, 1500, 2000, 4438], ['Aptamer', 'Final in well', 'Working solution (2×)', 'Note'], [
  ['Buf-2', '5 nM', '10 nM', 'Used for the 19 Nov plate. Concentration refers to FAM, not DNA.'],
  ['Beier', '10 nM', '20 nM', 'Used for the 1 Dec plate. Concentration refers to FAM, not DNA.'],
  ['Any aptamer', '—', '2 × final', 'Set the working solution by the FAM concentration measured on the NanoDrop (A494). The final aptamer concentration should be no more than about K_d / 10 and give a signal at least 2× the blank.'],
]));
s1.push(caption('Table 2. Aptamer working solutions.'));

// =============== SECTION 2 (landscape): tables and map
const s2 = [];
s2.push(H1('4. Well types'));
const types = [
  [{ t: 'Titration', fill: COL.S, bold: true }, 'A1–C12', '36', '30 µL VLP (2×) + 30 µL aptamer (2×)', 'Aptamer + VLP: gives the binding curve', 'VLP-only controls (pooled or matching concentration)'],
  [{ t: 'VLP-only control', fill: COL.B, bold: true }, 'D1–E12', '24', '30 µL VLP (2×) + 30 µL VLP buffer', 'Blank for the titration: VLP scatter and background', 'VLP-buffer wells (comparison)'],
  [{ t: 'Aptamer alone', fill: COL.A, bold: true }, 'F10–F12', '3', '30 µL aptamer (2×) + 30 µL aptamer binding buffer', 'Free aptamer: baseline of the curve', 'Aptamer-buffer wells (comparison)'],
  [{ t: 'Aptamer-buffer blank', fill: COL.AB, bold: true }, 'F7–F9', '3', '60 µL aptamer binding buffer', 'Background for the aptamer-alone wells', '—'],
  [{ t: 'VLP-buffer blank', fill: COL.VB, bold: true }, 'G1–G3', '3', '60 µL VLP buffer', 'Background check for the VLP-only controls', '—'],
  [{ t: 'Fluorescein', fill: COL.F, bold: true }, 'F1–F3', '3', '60 µL fluorescein, 1 nM in 20 mM NaOH', 'G-factor check: free fluorescein must read 20 ± 5 mP', 'NaOH wells'],
  [{ t: 'NaOH blank', fill: COL.FB, bold: true }, 'F4–F6', '3', '60 µL 20 mM NaOH', 'Background for the fluorescein wells', '—'],
];
s2.push(table([2100, 1300, 700, 4300, 3800, 2370], ['Well type', 'Wells', 'n', 'Contents (60 µL)', 'Purpose', 'Compared with'], types, { size: 18 }));
s2.push(caption('Table 3. What is in each type of well. Wells G4–G12 and row H are not used.'));

s2.push(new Paragraph({ children: [D.PageBreak ? new D.PageBreak() : new TextRun('')] }));
s2.push(H1('5. Plate map'));
s2.push(para('Numbers in the blue and orange wells are the final VLP concentration in the well (µg/mL). Wells that share a colour and a number are replicates: three blue wells per group, two orange wells per group.', { after: 120 }));
{
  const lw = 560, cw = 1170;
  const widths = [lw, ...Array(12).fill(cw)];
  const hdrRow = new TableRow({ children: [cell('', lw, { fill: 'FFFFFF' }), ...Array.from({ length: 12 }, (_, i) => cell(String(i + 1), cw, { fill: DARK, color: 'FFFFFF', bold: true, align: AlignmentType.CENTER, size: 20 }))] });
  const rows = [hdrRow];
  const lab = { A: 'Apt', AB: 'Buf', VB: 'VLP buf', F: 'FL', FB: 'NaOH' };
  for (let r = 0; r < 8; r++) {
    const cells = [cell(LET[r], lw, { fill: DARK, color: 'FFFFFF', bold: true, align: AlignmentType.CENTER, size: 20 })];
    for (let c = 0; c < 12; c++) {
      const k = role(r, c);
      const txt = (k === 'S' || k === 'B') ? g(conc(r, c)) : (lab[k] || '');
      cells.push(cell(txt, cw, { fill: COL[k], bold: true, align: AlignmentType.CENTER, size: 20, mt: 110 }));
    }
    rows.push(new TableRow({ cantSplit: true, children: cells }));
  }
  s2.push(new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows }));
}
s2.push(caption('Table 4. Plate map (final VLP concentration in µg/mL). Colours as in Table 3.'));
{
  const items = [['S', 'Titration'], ['B', 'VLP-only'], ['A', 'Aptamer alone'], ['AB', 'Aptamer buffer'], ['VB', 'VLP buffer'], ['F', 'Fluorescein (FL)'], ['FB', 'NaOH']];
  const w = Math.floor(CW_L / 7);
  const widths = Array(7).fill(w); widths[6] += CW_L - w * 7;
  s2.push(new Table({ width: { size: CW_L, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ children: items.map(([k, t], i) => cell(t, widths[i], { fill: COL[k], bold: true, align: AlignmentType.CENTER, size: 18 })) })] }));
}

s2.push(new Paragraph({ children: [new D.PageBreak()] }));
s2.push(H1('6. Illustration of the wells'));
s2.push(para('The same map drawn well by well, with the volumes that go into each type of well and the tube feeding each group.', { after: 100 }));
{
  const buf = fs.readFileSync('/home/user/R_train/fp_analysis/results/plate_map/plate_map_what_goes_in_each_well.png');
  const wpx = 700; const hpx = Math.round(wpx * 1170 / 1800);
  s2.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: 'png', data: buf, transformation: { width: wpx, height: hpx },
    altText: { title: 'Plate map', description: 'Plate map and volumes for each well type', name: 'plate-map' } })] }));
}
s2.push(caption('Figure 1. What is pipetted into each well.'));

s2.push(new Paragraph({ children: [new D.PageBreak()] }));
s2.push(H1('7. VLP tubes'));
s2.push(para('One tube per concentration. Each tube feeds one group of three titration wells and one group of two VLP-only control wells. Concentrations in nM VP1 assume 1 µg/mL = 17.14 nM VP1 (VP1 about 58.3 kDa).', { after: 100 }));
{
  const rows = SERIES.map((v, i) => {
    const sr = Math.floor(i / 4), sc = (i % 4) * 3, br = 3 + Math.floor(i / 6), bc = (i % 6) * 2;
    return [{ t: String(i + 1), bold: true, align: AlignmentType.CENTER }, { t: g(v * 2), fill: 'DDEBF7' }, nm(v * 2), g(v), nm(v), rng(sr, sc, 3), rng(br, bc, 2), '160 µL (150 used)'];
  });
  s2.push(table([800, 1900, 1900, 1700, 1700, 2000, 2000, 2570], ['Tube', 'In the tube, 2× (µg/mL)', 'In the tube, 2× (nM VP1)', 'Final in well (µg/mL)', 'Final in well (nM VP1)', 'Titration wells (3 × 30 µL)', 'VLP-only wells (2 × 30 µL)', 'Volume to make'], rows, { size: 18 }));
  s2.push(caption('Table 5. VLP dilution tubes.'));
}


// =============== SECTION 3 (portrait): expected output
const s3 = [];
s3.push(H1('8. What the plate gives you'));
s3.push(para('The titration wells give the binding curve; the controls give the blanks and the checks that decide whether the curve can be trusted. Figure 2 shows the result for the 19 Nov Buf-2 plate (5 nM aptamer), analysed with the plate-analysis template: net counts after subtracting the VLP-only blank in each channel, mP calculated with the fixed G, and a one-site fit.', { after: 120 }));
{
  const buf = fs.readFileSync('/tmp/claude-0/-home-user-R-train/91b504f5-2674-5852-a1ef-8e73b2c457e3/scratchpad/word/binding_example.png');
  s3.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: 'png', data: buf, transformation: { width: 560, height: Math.round(560 * 4.2 / 7.2) },
    altText: { title: 'Binding curve', description: 'Buf-2 binding curve with fit and K_d', name: 'binding-curve' } })] }));
}
s3.push(caption('Figure 2. Example result: Buf-2 on 19 Nov 2026. K_d ≈ 1.76 µg/mL (95% interval 1.34–2.32), about 30 nM VP1. Free aptamer ≈ 52 mP.'));
s3.push(H2('Quality checks'));
s3.push(table([4000, 2000, 3638], ['Check', 'Pass', 'Wells used'], [
  ['Fluorescein, mP at the fixed G', '20 ± 5 mP', 'F1–F6'],
  ['Signal over blank (aptamer-alone net total / blank total)', '≥ 2', 'F10–F12, D1–E12'],
  ['SD of the aptamer-alone wells', '≤ 8 mP', 'F10–F12'],
  ['Typical replicate SD of the titration', '≤ 10 mP', 'A1–C12'],
  ['Blank trend with VLP', '< 5 % per decade', 'D1–E12'],
  ['Plateau: change between the two highest VLP', '< 5 %', 'A1–A6'],
  ['Fraction bound at the highest VLP (fitted)', '≥ 90 %', 'A1–C12'],
  ['Brightness at the highest VLP relative to free aptamer', '≥ 0.8', 'A1–A3, F10–F12'],
]));
s3.push(caption('Table 6. Checks reported by the plate-analysis template. A curve that does not reach a plateau gives only an estimate or a lower limit for K_d.'));

// =============== document
const styles = {
  default: { document: { run: { font: FONT, size: 20 } } },
  paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 44, bold: true, color: DARK }, paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 30, bold: true, color: DARK }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 24, bold: true, color: DARK }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
  ],
};
const numbering = { config: [
  { reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] },
  { reference: 'sub', levels: [{ level: 0, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1000, hanging: 280 } } } }] },
  { reference: 'steps', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 400 } } } }] },
] };
const sec = (children, landscape, type) => ({
  properties: { type,
    page: { size: { width: PORT.w, height: PORT.h, orientation: landscape ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT }, margin: { top: PORT.m, bottom: PORT.m, left: PORT.m, right: PORT.m } } },
  headers: { default: hdr(HEADER_TXT) }, footers: { default: ftr() }, children,
});
const doc = new Document({ creator: 'Claude Code', title: 'FP binding assay: plate set-up protocol', styles, numbering,
  sections: [sec(s1, false, SectionType.NEXT_PAGE), sec(s2, true, SectionType.NEXT_PAGE), sec(s3, false, SectionType.NEXT_PAGE)] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('ok', b.length); });
