// Builds the short FP results story for the thesis committee (Word, A4, Arial).
// Source of truth: report/FP_story_for_CET.md — keep the two in step.
// usage: NODE_PATH=$(npm root -g) node make_cet_story_docx.js out.docx
const fs = require('fs');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, Header, Footer, AlignmentType,
  LevelFormat, BorderStyle, WidthType, ShadingType, VerticalAlign, PageNumber, TabStopType } = D;

const FONT = 'Arial', DARK = '1F4E79', GREY = '5A6B73';
const PORT = { w: 11906, h: 16838, m: 1134 }; const CW = PORT.w - 2 * PORT.m;   // 9638
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const borders = { top: thin, bottom: thin, left: thin, right: thin };

const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 20, bold: o.bold,
  italics: o.italics, color: o.color, subScript: o.sub, superScript: o.sup });
const rt = (s, o = {}) => s.split(/(\*\*[^*]+\*\*|_\{[^}]*\}|\^\{[^}]*\}|_[^_\s][^_]*_)/).filter(x => x !== '').map(p => {
  if (p.startsWith('**')) return run(p.slice(2, -2), { ...o, bold: true });
  if (p.startsWith('_{')) return run(p.slice(2, -1), { ...o, sub: true });
  if (p.startsWith('^{')) return run(p.slice(2, -1), { ...o, sup: true });
  if (p.startsWith('_')) return run(p.slice(1, -1), { ...o, italics: true });
  return run(p, o);
});
const para = (t, o = {}) => new Paragraph({ alignment: o.align, style: o.style,
  spacing: { before: o.before ?? 0, after: o.after ?? 100, line: o.line ?? 264 },
  keepNext: o.keepNext, keepLines: o.keepLines, numbering: o.numbering, indent: o.indent,
  border: o.border, shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
  children: Array.isArray(t) ? t : rt(t, o) });
const h1 = t => new Paragraph({ style: 'Heading1', children: rt(t) });
const bullet = t => para(t, { numbering: { reference: 'bul', level: 0 }, after: 60 });
const numitem = t => para(t, { numbering: { reference: 'num', level: 0 }, after: 60 });

function cell(txt, w, o = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    children: [para(txt, { size: o.size || 19, bold: o.bold, color: o.color, align: o.align, after: 0, line: 240 })] });
}
const W = [2900, 2250, 1400, 3088];                       // sums to 9638
function resultsTable() {
  const head = ['Aptamer', 'Shift at 70 µg/mL', 'p', 'Verdict'];
  const rows = [
    ['Buf-2', '+184.8 mP', '0.0001', 'binds'],
    ['SMV25 full length', '+110.0 mP', '0.0055', 'binds'],
    ['M6-2 full length', '+48.1 mP', '0.0006', 'binds'],
    ['SMV25 variable region', '+19.1 mP', '0.0104', 'weak'],
    ['AP4-11', '+12.3 mP', '0.0418', 'weak, borderline'],
    ['M6-2 variable region', '+10.9 mP', '0.0888', 'no binding detected'],
    ['AP17-4', '+6.6 mP', '0.2655', 'no binding detected'],
  ];
  return new Table({ columnWidths: W, width: { size: CW, type: WidthType.DXA },
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t, i) =>
        cell(t, W[i], { bold: true, color: 'FFFFFF', fill: DARK, align: i ? AlignmentType.CENTER : undefined })) }),
      ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((t, i) =>
        cell(t, W[i], { fill: ri % 2 ? 'F2F6FA' : undefined, align: i ? AlignmentType.CENTER : undefined })) })),
    ] });
}

const PW = [1600, 2800, 2700, 2538];                      // sums to 9638
function phTable() {
  const head = ['pH', 'Free aptamer (mP)', 'Shift (mP)', 'p'];
  const rows = [
    ['6.0', '130.8', '\u221210.2 \u00b1 9.9', '0.37'],
    ['6.5', '117.6', '+16.2 \u00b1 7.1', '0.11'],
    ['7.0', '101.9', '+6.3 \u00b1 10.8', '0.59'],
    ['7.5', '108.6', '\u22120.3 \u00b1 5.5', '0.95'],
  ];
  return new Table({ columnWidths: PW, width: { size: CW, type: WidthType.DXA },
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t, i) =>
        cell(t, PW[i], { bold: true, color: 'FFFFFF', fill: DARK, align: AlignmentType.CENTER })) }),
      ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((t, i) =>
        cell(t, PW[i], { fill: ri % 2 ? 'F2F6FA' : undefined, align: AlignmentType.CENTER })) })),
    ] });
}

const B = [];
B.push(new Paragraph({ style: 'Title', children: rt('Measuring aptamer binding to norovirus VLPs by fluorescence polarisation') }));
B.push(para('A short account of the method and what it has shown so far.', { italics: true, color: GREY, after: 220 }));

B.push(h1('The problem'));
B.push(para('We have seven candidate DNA aptamer constructs said to bind norovirus GII.4. An eighth, Beier, was run separately under different conditions and has a section of its own below. We need to know which of them actually bind the virus-like particle in solution, and how tightly. Surface methods immobilise the particle, which can create binding that does not exist in solution and hide binding that does. We wanted to watch the aptamer and the VLP meet while both are free in buffer.'));

B.push(h1('How fluorescence polarisation works'));
B.push(para("Each aptamer carries a fluorescein (FAM) tag on its 5' end. We illuminate the well with polarised light and measure the emitted light through two filters: one parallel to the excitation, one perpendicular. The ratio of the two tells us how much the molecule rotated during the few nanoseconds between absorbing and re-emitting a photon."));
B.push(para('A free aptamer tumbles quickly and scrambles the polarisation, so the two channels read almost the same and the reading is low. Bound to a VLP, it is part of a particle ten million times heavier that barely moves on that timescale, so the light stays polarised and the reading rises. The quantity we report is'));
B.push(para([run('mP = 1000 × ', { size: 21 }), run('(G·I', { size: 21 }), run('∥', { size: 21 }), run(' − I', { size: 21 }), run('⊥', { size: 21 }), run(') / (G·I', { size: 21 }), run('∥', { size: 21 }), run(' + I', { size: 21 }), run('⊥', { size: 21 }), run(')', { size: 21 })],
  { align: AlignmentType.CENTER, before: 80, after: 140, fill: 'F2F6FA' }));
B.push(para('where G is an instrument correction measured from a free fluorescein standard (G = 1.052 on these plates). **Nothing is washed away and nothing is immobilised.** The number simply reports how freely the labelled aptamer is moving, so a rise in mP is direct evidence of a complex forming in solution.'));

B.push(h1('How a plate is run'));
B.push(para('The aptamer is held at a fixed concentration and the VLP is titrated across it: thirteen amounts from 0.2 to 70 µg/mL, read in triplicate. One µg/mL of VLP is about 17 nM of its VP1 coat protein.'));
B.push(para('Three controls run on every plate, and they matter:', { after: 80 }));
B.push(bullet('**VLP-only wells at every VLP amount.** VLPs scatter light, and the scatter grows with concentration. Each sample well is corrected against a blank at its own VLP amount, not a single pooled blank, so the rise we report is binding, not scatter.'));
B.push(bullet('**Free aptamer wells.** Every shift is measured against the free aptamer read on the same plate, on the same day.'));
B.push(bullet('**Fluorescein and buffer wells**, to check the instrument and the blanks.'));
B.push(para('The analysis is deliberately conservative: a shift counts as real only if it clears a detection floor of twice the median scatter between replicates on that plate, _and_ survives a Welch t-test. Either alone would be too easy to pass.', { before: 100 }));

B.push(h1('What we found'));
B.push(para('Seven aptamers at 20 nM, each titrated to 70 µg/mL of VLP:', { after: 70, keepNext: true }));
B.push(resultsTable());
B.push(para('', { after: 140 }));
B.push(para('**Buf-2 is clearly the best binder.** It gives a shift of 185 mP, sixteen times the detection floor of its plate, and it clears that floor at eleven of its fourteen VLP amounts. It is also the only construct we have driven to saturation: on a separate plate at 5 nM aptamer the curve genuinely flattens between 14 and 28 µg/mL, giving a dissociation constant of **2.8 µg/mL (95 % confidence 1.8–4.4)**.'));
B.push(para('**The full-length constructs beat their variable regions.** For both SMV25 and M6-2 the variable region alone binds far more weakly than the full-length sequence. The flanking constant regions are therefore not inert spacers; they are part of what makes these aptamers work. That is worth knowing before anyone truncates them for a sensor.'));
B.push(para('**Two aptamers show nothing.** AP17-4 and the M6-2 variable region give shifts below their detection floors. AP4-11 is the awkward case: it clears its floor at two of thirteen VLP amounts and shows no trend across the titration, which is close to what chance alone produces. We record it as weak but would not present it as a binder.'));

B.push(h1('Beier: the informative negative'));
B.push(para('Beier carries the tightest reported affinity of any aptamer in this panel, and in our hands it produces no measurable shift. We tested it at 20 nM against 5.5 µg/mL of VLP at four pH values:', { after: 70, keepNext: true }));
B.push(phTable());
B.push(para('', { after: 40 }));
B.push(para('**This is not yet a firm negative, and I would not present it as one.** Every other aptamer was judged at 70 µg/mL of VLP. Beier has only ever been run at 5.5 µg/mL, and at that concentration even Buf-2 — our best binder — shifts just +37 mP. A weak binder would be invisible there whatever the pH. The honest statement is that Beier has not yet been tested at a concentration where a negative result would mean anything.'));
B.push(para('Two features are worth noting in their own right. Its free polarisation is anomalously high, 95–131 mP against 42–75 mP for every other construct of similar length, so something is restricting its label — and a restricted label raises the baseline and compresses the window that any binding signal has to work in. Separately, its FAM brightness falls steeply below pH 7, retaining only 16 % of the pH 7.5 signal at pH 6, which makes the two low-pH rows the least reliable of the four.'));
B.push(para('If the negative does hold at 70 µg/mL, the most likely explanation is the assay format. The reported affinities come from surface-based assays, where immobilised target permits avidity effects that solution-phase FP deliberately excludes. An aptamer that performs well on a plate surface need not bind a freely diffusing particle. That would be a result worth reporting in itself, but we cannot claim it yet.'));

B.push(h1('What we can and cannot claim'));
B.push(para('I want to be plain about the limits, because they bear directly on how the numbers should be read.'));
B.push(para('**Only one curve reaches a plateau.** At 20 nM aptamer, none of the seven saturates by 70 µg/mL — Buf-2 is at roughly two-thirds of its projected maximum there and would need several hundred µg/mL to flatten. Without a plateau the binding model has a free parameter it cannot pin down, so **we quote no dissociation constant for any of the 20 nM datasets.** The one K_{d} above comes from the 5 nM Buf-2 plate, which does plateau. The analysis workbook marks every curve as plateau reached or not reached and withholds K_{d} accordingly, rather than reporting a number the data do not support.'));
B.push(para('**A negative result is not proof of no binding.** It means no shift above the noise at up to 70 µg/mL of VLP, at 20 nM aptamer, in this buffer.'));
B.push(para('**The label limits the signal.** Putting our measured values through the Perrin equation shows the FAM tag is spinning on its linker roughly ten times faster than the aptamer itself tumbles. That caps how large a shift any of these constructs can give, and it is a property of where the dye sits rather than of the binding. It explains why the weak binders give small numbers, and it means the assay window could probably be improved.'));
B.push(para('Each result also rests on a single plate per aptamer at the top VLP amount; replicates on other days are still to come.'));

B.push(h1('Next steps'));
B.push(numitem('Push Buf-2 and SMV25 beyond 70 µg/mL, or drop the aptamer concentration, to reach a plateau and measure real affinities for the 20 nM series.'));
B.push(numitem('Beier at 20 nM with 70 µg/mL of VLP, on the same plate as a Buf-2 positive control. This is what turns the Beier result from suggestive into firm, in either direction.'));
B.push(numitem("Compare 5'-FAM against 3'-FAM on Buf-2 — a single 24-well plate — to test whether the label position is costing us assay window."));
B.push(numitem('Repeat the 70 µg/mL points on a second day.'));
B.push(numitem('A nuclease digest of the free aptamers, to confirm that the baseline readings behave as labelled DNA should.'));
B.push(para('All plates are analysed in one Excel workbook that recalculates from the raw instrument export, so every number above can be traced back to the wells it came from.', { before: 160, italics: true, color: GREY }));

const styles = {
  default: { document: { run: { font: FONT, size: 20 } } },
  paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 36, bold: true, color: DARK }, paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 26, bold: true, color: DARK }, paragraph: { spacing: { before: 260, after: 100 }, keepNext: true, outlineLevel: 0 } },
  ],
};
const numbering = { config: [
  { reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 400, hanging: 240 } }, run: { font: FONT, size: 20 } } }] },
  { reference: 'num', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 400, hanging: 240 } }, run: { font: FONT, size: 20 } } }] },
] };
const hdr = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
  children: [run('FP binding assay — results summary', { size: 16, color: GREY })] })] });
const ftr = new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: CW }],
  children: [run('', { size: 16, color: GREY }), run('\t', { size: 16 }),
    new TextRun({ children: ['Page ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES], font: FONT, size: 16, color: GREY })] })] });

const doc = new Document({ creator: 'FP lab', title: 'Measuring aptamer binding to norovirus VLPs by fluorescence polarisation',
  styles, numbering,
  sections: [{ properties: { page: { size: { width: PORT.w, height: PORT.h },
    margin: { top: PORT.m, bottom: PORT.m, left: PORT.m, right: PORT.m } } },
    headers: { default: hdr }, footers: { default: ftr }, children: B }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('ok', b.length, 'bytes'); });
