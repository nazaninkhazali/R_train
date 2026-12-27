const fs = require('fs'), path = require('path');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
        WidthType, ShadingType, BorderStyle, AlignmentType, HeadingLevel, PageBreak } = D;

const FIGDIR = '/home/user/R_train/fp_analysis/report/fig';
const blocks = JSON.parse(fs.readFileSync('content.json', 'utf8'));

const FONT = 'Arial';
const INK = '14181E', INK2 = '4A5568', RULE = 'DCE1E8';
const BLUE = '1D6FD0', BLUESOFT = 'EAF1FB', RUST = '8A5A10', RUSTSOFT = 'FBF4E6';
const CONTENT_DXA = 9360;              // 8.5in letter minus 1in margins
const CONTENT_PX  = 624;               // same width in px at 96 dpi

function pngSize(file) {                // width/height from the IHDR chunk
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function rs(runs, opts = {}) {          // JSON runs -> TextRun[]
  const { size = 21, color = INK, font = FONT, italics = false } = opts;
  return (runs || []).map(r => new TextRun({
    text: r.text, bold: r.b, italics: italics || r.i,
    subScript: r.sub, superScript: r.sup, size, color, font,
  }));
}
const txt = runs => (runs || []).map(r => r.text).join('');

function cellPara(runs, { bold = false, align, size = 18, color = INK } = {}) {
  const children = (runs && runs.length)
    ? rs(runs, { size, color }).map(t => bold ? new TextRun({ ...t, bold: true }) : t)
    : [new TextRun({ text: '', size, font: FONT })];
  return new Paragraph({
    children: (runs || []).map(r => new TextRun({
      text: r.text.replace(/ ± /g, '\u00A0±\u00A0'), bold: bold || r.b, italics: r.i, subScript: r.sub,
      superScript: r.sup, size, color, font: FONT })),
    alignment: align, spacing: { before: 40, after: 40 },
  });
}

function buildTable(b) {
  const ncols = Math.max(b.head.length, ...b.rows.map(r => r.length));
  const wide = ncols >= 7;
  const body = wide ? 16 : 18, headSize = wide ? 15 : 17;
  const first = ncols <= 3 ? 3400 : ncols <= 5 ? 2800 : wide ? 2150 : 2400;
  const rest = Math.floor((CONTENT_DXA - first) / (ncols - 1));
  const widths = [first, ...Array(ncols - 1).fill(rest)];
  widths[ncols - 1] += CONTENT_DXA - widths.reduce((a, c) => a + c, 0);

  const edge = { style: BorderStyle.SINGLE, size: 2, color: RULE };
  const head = { style: BorderStyle.SINGLE, size: 8, color: INK2 };
  const mk = (runs, i, isHead, shade) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: shade, color: 'auto' } : undefined,
    borders: { top: isHead ? edge : edge, bottom: isHead ? head : edge, left: edge, right: edge },
    margins: { top: 60, bottom: 60, left: wide ? 70 : 90, right: wide ? 70 : 90 },
    children: [cellPara(runs, {
      bold: isHead, size: isHead ? headSize : body,
      color: isHead ? INK2 : INK,
      align: i === 0 ? AlignmentType.LEFT : AlignmentType.RIGHT })],
  });

  const rows = [];
  if (b.head.length) rows.push(new TableRow({
    tableHeader: true,
    children: b.head.map((c, i) => mk(c, i, true)),
  }));
  b.rows.forEach((r, ri) => rows.push(new TableRow({
    children: r.map((c, i) => mk(c, i, false, ri % 2 ? 'FAFBFC' : undefined)),
  })));
  return new Table({
    columnWidths: widths,
    width: { size: CONTENT_DXA, type: WidthType.DXA },
    rows,
  });
}

function noteBox(b) {
  const fill = b.caution ? RUSTSOFT : BLUESOFT;
  const bar  = b.caution ? RUST : BLUE;
  const kids = [];
  if (b.label) kids.push(new Paragraph({
    children: [new TextRun({ text: b.label.toUpperCase(), bold: true, size: 16,
                             color: bar, font: FONT, characterSpacing: 20 })],
    spacing: { before: 20, after: 80 },
  }));
  kids.push(new Paragraph({ children: rs(b.runs, { size: 20 }), spacing: { before: 0, after: 20 } }));
  return new Table({
    columnWidths: [CONTENT_DXA],
    width: { size: CONTENT_DXA, type: WidthType.DXA },
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CONTENT_DXA, type: WidthType.DXA },
      shading: { type: ShadingType.CLEAR, fill, color: 'auto' },
      borders: {
        top:    { style: BorderStyle.NONE, size: 0, color: fill },
        bottom: { style: BorderStyle.NONE, size: 0, color: fill },
        right:  { style: BorderStyle.NONE, size: 0, color: fill },
        left:   { style: BorderStyle.SINGLE, size: 18, color: bar },
      },
      margins: { top: 140, bottom: 140, left: 200, right: 200 },
      children: kids,
    })] })],
  });
}

const out = [];
let figNo = 0;
let olNo = -1;
const OL_COUNT = blocks.filter(b => b.t === 'list' && b.ordered).length;
for (const b of blocks) {
  switch (b.t) {
    case 'title':
      out.push(new Paragraph({
        children: [new TextRun({ text: 'FLUORESCENCE POLARIZATION · RESULTS', size: 16,
                                 bold: true, color: BLUE, font: FONT, characterSpacing: 30 })],
        spacing: { after: 160 } }));
      out.push(new Paragraph({
        children: [new TextRun({ text: b.text, bold: true, size: 40, color: INK, font: FONT })],
        spacing: { after: 140 } }));
      break;
    case 'standfirst':
      out.push(new Paragraph({
        children: [new TextRun({ text: b.text, size: 24, color: INK2, font: FONT })],
        spacing: { after: 120 } }));
      break;
    case 'meta':
      out.push(new Paragraph({
        children: [new TextRun({ text: b.text, size: 18, color: INK2, font: FONT })],
        border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: RULE, space: 10 } },
        spacing: { after: 320 } }));
      break;
    case 'h2':
      out.push(new Paragraph({
        heading: HeadingLevel.HEADING_1,
        children: [
          ...(b.num ? [new TextRun({ text: b.num + '  ', bold: true, size: 26, color: BLUE, font: FONT })] : []),
          new TextRun({ text: b.text, bold: true, size: 26, color: INK, font: FONT }),
        ],
        spacing: { before: 360, after: 140 }, keepNext: true }));
      break;
    case 'h3':
      out.push(new Paragraph({
        heading: HeadingLevel.HEADING_2,
        children: [new TextRun({ text: b.text, bold: true, size: 22, color: INK, font: FONT })],
        spacing: { before: 240, after: 100 }, keepNext: true }));
      break;
    case 'lede':
      out.push(new Paragraph({ children: rs(b.runs, { size: 21, color: INK2 }),
        spacing: { before: 0, after: 160, line: 290 } }));
      break;
    case 'p':
      out.push(new Paragraph({ children: rs(b.runs, { size: 21 }),
        spacing: { before: 0, after: 160, line: 290 } }));
      break;
    case 'eq':
      out.push(new Paragraph({
        children: rs(b.runs, { size: 22 }), alignment: AlignmentType.CENTER,
        spacing: { before: 120, after: 200 } }));
      break;
    case 'fig': {
      figNo += 1;
      const file = path.join(FIGDIR, path.basename(b.src));
      const { w, h } = pngSize(file);
      const width = CONTENT_PX, height = Math.round(CONTENT_PX * h / w);
      out.push(new Paragraph({
        children: [new ImageRun({ type: 'png', data: fs.readFileSync(file),
                                  transformation: { width, height },
                                  altText: { title: `Figure ${figNo}`, description: b.alt, name: `Figure ${figNo}` } })],
        alignment: AlignmentType.CENTER, spacing: { before: 120, after: 80 }, keepNext: true }));
      out.push(new Paragraph({
        children: rs(b.cap, { size: 17, color: INK2 }),
        spacing: { before: 0, after: 240 }, alignment: AlignmentType.LEFT }));
      break;
    }
    case 'table':
      out.push(buildTable(b));
      break;
    case 'tcap':
      out.push(new Paragraph({
        children: rs(b.runs, { size: 17, color: INK2 }),
        spacing: { before: 80, after: 240 } }));
      break;
    case 'note':
      out.push(noteBox(b));
      out.push(new Paragraph({ children: [new TextRun({ text: '', size: 8 })], spacing: { after: 160 } }));
      break;
    case 'list':
      if (b.ordered) olNo += 1;
      b.items.forEach(it => out.push(new Paragraph({
        children: rs(it, { size: 21 }),
        bullet: b.ordered ? undefined : { level: 0 },
        numbering: b.ordered ? { reference: `num${olNo}`, level: 0 } : undefined,
        spacing: { before: 0, after: 120, line: 290 },
        indent: { left: 360, hanging: 240 } })));
      break;
  }
}

const doc = new Document({
  creator: 'FP analysis', title: 'Do the published GII.4 aptamers bind VLPs in solution?',
  description: 'Fluorescence polarization results for seven GII.4 aptamer constructs.',
  numbering: { config: Array.from({ length: OL_COUNT }, (_, i) => ({
    reference: `num${i}`,
    levels: [{ level: 0, format: D.LevelFormat.DECIMAL, text: '%1.',
      alignment: AlignmentType.START,
      style: { paragraph: { indent: { left: 400, hanging: 280 } } } }] })) },
  styles: { default: {
    document:  { run: { font: FONT, size: 21, color: INK } },
    heading1:  { run: { font: FONT, size: 26, bold: true, color: INK },
                 paragraph: { spacing: { before: 360, after: 140 }, keepNext: true } },
    heading2:  { run: { font: FONT, size: 22, bold: true, color: INK },
                 paragraph: { spacing: { before: 240, after: 100 }, keepNext: true } },
  } },
  sections: [{
    properties: { page: {
      size: { width: 12240, height: 15840 },
      margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } } },
    children: out,
  }],
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync('Aptamer_binding_results.docx', b);
  console.log('wrote', b.length, 'bytes;', figNo, 'figures');
});
