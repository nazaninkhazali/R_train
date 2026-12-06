// Builds the revised FP binding-assay SOP (Word, A4, Arial, native Word equations).
// usage: NODE_PATH=$(npm root -g) node make_sop_docx.js out.docx [binding_example.png]
const fs = require('fs');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer, AlignmentType,
  LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, VerticalAlign, PageNumber, TabStopType } = D;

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

// ---------- text helpers (mini markup: **bold**, _{sub}, ^{sup})
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 20, bold: o.bold, italics: o.italics, color: o.color,
  subScript: o.sub, superScript: o.sup });
function rt(s, o = {}) {
  return s.split(/(\*\*[^*]+\*\*|_\{[^}]*\}|\^\{[^}]*\})/).filter(x => x !== '').map(p => {
    if (p.startsWith('**')) return run(p.slice(2, -2), { ...o, bold: true });
    if (p.startsWith('_{')) return run(p.slice(2, -1), { ...o, sub: true });
    if (p.startsWith('^{')) return run(p.slice(2, -1), { ...o, sup: true });
    return run(p, o);
  });
}
const para = (t, o = {}) => new Paragraph({
  alignment: o.align, spacing: { before: o.before ?? 0, after: o.after ?? 100, line: o.line }, keepNext: o.keepNext, keepLines: o.keepLines,
  children: Array.isArray(t) ? t : rt(t, o),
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
  const trs = [];
  if (header) trs.push(new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, widths[i], { fill: DARK, color: 'FFFFFF', bold: true, size: o.hsize || o.size || 18 })) }));
  rows.forEach(r => trs.push(new TableRow({ cantSplit: true, children: r.map((v, i) => {
    const spec = (v && typeof v === 'object' && !Array.isArray(v) && v.t !== undefined) ? v : { t: v };
    return cell(spec.t, widths[i], { fill: spec.fill, bold: spec.bold, align: spec.align, size: o.size || 18, color: spec.color, mt: o.mt });
  }) })));
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}
const H1 = (t, pb) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: !!pb, children: rt(t, { size: 28, bold: true, color: DARK }) });
const H2 = (t, pb) => new Paragraph({ heading: HeadingLevel.HEADING_2, pageBreakBefore: !!pb, children: rt(t, { size: 23, bold: true, color: DARK }) });
let tabN = 0, figN = 0;
const tcap = t => para(`Table ${++tabN}. ${t}`, { size: 18, italics: true, color: GREY, before: 80, after: 200 });
const fcap = t => para(`Figure ${++figN}. ${t}`, { size: 18, italics: true, color: GREY, before: 80, after: 200 });
const bullet = (t, ref = 'bul') => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 80 }, children: Array.isArray(t) ? t : rt(t) });
const step = (ref, t) => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 120 }, children: rt(t) });
const gap = n => para('', { after: n ?? 60 });
function callout(title, lines, w, color = 'C9A227', fill = 'FFF8E1') {
  const b = (sz) => ({ style: BorderStyle.SINGLE, size: sz, color });
  return new Table({ width: { size: w, type: WidthType.DXA }, columnWidths: [w], rows: [new TableRow({ cantSplit: true, children: [new TableCell({
    width: { size: w, type: WidthType.DXA }, borders: { top: b(4), bottom: b(4), left: b(24), right: b(4) },
    shading: { fill, type: ShadingType.CLEAR, color: 'auto' }, margins: { top: 100, bottom: 100, left: 160, right: 160 },
    children: [para(title, { bold: true, size: 20, after: 60 }), ...lines.map(l => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 50 }, children: rt(l, { size: 19 }) }))],
  })] })] });
}

// ---------- equations (native Word / OMML)
const mr = t => new D.MathRun(t);
const msub = (b, s) => new D.MathSubScript({ children: [mr(b)], subScript: [mr(s)] });
const msup = (b, s) => new D.MathSuperScript({ children: Array.isArray(b) ? b : [mr(b)], superScript: [mr(s)] });
const frac = (n, d) => new D.MathFraction({ numerator: n, denominator: d });
const paren = k => new D.MathRoundBrackets({ children: k });
const sqb = k => new D.MathSquareBrackets({ children: k });
const rad = k => new D.MathRadical({ children: k });
let eqN = 0;
function eq(kids) {
  return new Paragraph({
    tabStops: [{ type: TabStopType.CENTER, position: 4819 }, { type: TabStopType.RIGHT, position: 9638 }],
    spacing: { before: 120, after: 140 }, keepLines: true,
    children: [new TextRun({ text: '\t', font: FONT }), new D.Math({ children: kids }), new TextRun({ text: `\t(${++eqN})`, font: FONT, size: 20 })],
  });
}
const Ipar = msub('I', '∥'), Iperp = msub('I', '⊥');
const GIpar = [mr('G·'), Ipar];

// ---------- page furniture
const PORT = { w: 11906, h: 16838, m: 1134 }; const CW = PORT.w - 2 * PORT.m; // 9638
const hdr = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run('SOP: FP binding assay on the Tecan Spark', { size: 16, color: GREY })] })] });
const ftr = new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: CW }], children: [
  run('Version 1.1, 6 Dec 2026', { size: 16, color: GREY }), run('\tPage ', { size: 16, color: GREY }),
  new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY }), run(' of ', { size: 16, color: GREY }),
  new TextRun({ children: [PageNumber.TOTAL_PAGES], font: FONT, size: 16, color: GREY })] })] });

const B = [];   // body
// =============================================== title + document control
B.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'SOP: Fluorescence Polarization (FP) Binding Assay on the Tecan Spark', font: FONT })] }));
B.push(para('Apparent K_{d} of FAM-labelled aptamers against norovirus GII.4 VLPs', { size: 22, color: GREY, after: 200 }));
B.push(table([1500, 3319, 1500, 3319], null, [
  [{ t: 'SOP number', bold: true, fill: 'DDEBF7' }, '________', { t: 'Version', bold: true, fill: 'DDEBF7' }, '1.1 (see Section 14)'],
  [{ t: 'Author', bold: true, fill: 'DDEBF7' }, '________', { t: 'Date', bold: true, fill: 'DDEBF7' }, '6 Dec 2026'],
  [{ t: 'Instrument', bold: true, fill: 'DDEBF7' }, 'Tecan Spark 20M, SparkControl V3.2', { t: 'Next review', bold: true, fill: 'DDEBF7' }, '________'],
]));
B.push(gap(120));

// =============================================== 1 Purpose
B.push(H1('1. Purpose and scope'));
B.push(para('This SOP describes how to measure the apparent dissociation constant (K_{d}) of a FAM-labelled DNA aptamer binding to norovirus virus-like particles (VLPs) by fluorescence polarization (FP) on the Tecan Spark.'));
B.push(para('It covers aptamer quality control, buffer and reagent preparation, instrument calibration, plate design, the titration, data processing, K_{d} fitting and acceptance criteria. Every plate uses the same standard map, so that plates of different aptamers and different days are analysed in the same way and can be compared.'));
B.push(para('It does not cover aptamer selection, VLP production or the interpretation of binding in a biological context.', { after: 60 }));

// =============================================== 2 Principle
B.push(H1('2. Principle'));
B.push(para('A small FAM-aptamer (about 13 kDa) tumbles fast and reads low polarization. Bound to a VLP (about 10 MDa) it tumbles slowly and reads high polarization. Titrating VLP into a fixed aptamer concentration therefore gives a binding curve without immobilization, washing or labelling of the target.'));
B.push(H2('2.1 Polarization'));
B.push(para('The instrument reads the parallel (∥) and the perpendicular (⊥) emission. Polarization in millipolarization units (mP) is:', { keepNext: true }));
B.push(eq([mr('mP = 1000 ·'), frac([...GIpar, mr(' − '), Iperp], [...GIpar, mr(' + '), Iperp])]));
B.push(para('where I_{∥} and I_{⊥} are the blank-subtracted counts of the two channels and G is the G factor. On the Spark, G multiplies the parallel channel. G is specific to the instrument, gain, plate and lid setting (Section 5.5). The same data can be expressed as anisotropy and as total intensity:', { keepNext: true }));
B.push(eq([mr('r = '), frac([...GIpar, mr(' − '), Iperp], [...GIpar, mr(' + 2·'), Iperp])]));
B.push(eq([msub('F', 'total'), mr(' = '), ...GIpar, mr(' + 2·'), Iperp]));
B.push(para('F_{total} is proportional to the number of fluorophores in the well and is used to check that the aptamer does not change brightness on binding. **The blank is always subtracted from each channel separately, never from mP.** The Spark export has two kinds of table: "Intensity" tables are already multiplied by G; use the raw counts (Rawdata) and apply G yourself.'));
B.push(H2('2.2 Binding model'));
B.push(para('The curve is fitted with a one-site model:', { keepNext: true }));
B.push(eq([mr('mP = '), msub('mP', 'free'), mr(' + ('), msub('mP', 'bound'), mr(' − '), msub('mP', 'free'), mr(') · '),
  frac([sqb([mr('VLP')])], [msub('K', 'd'), mr(' + '), sqb([mr('VLP')])])]));
B.push(para('where mP_{free} is the polarization of the free aptamer, mP_{bound} the polarization when all aptamer is bound, [VLP] the VLP concentration in the well and K_{d} the VLP concentration at which half of the aptamer is bound.'));
B.push(para('Because one VLP carries many binding sites (180 VP1 per particle), the result is an **apparent** K_{d}. Report it in µg/mL of VLP and in nM VP1. With VP1 ≈ 58.3 kDa:', { keepNext: true }));
B.push(eq([msub('c', 'VP1'), mr(' (nM) = 17.14 · '), msub('c', 'VLP'), mr(' (µg/mL)')]));
B.push(H2('2.3 Aptamer depletion'));
B.push(para('The one-site form assumes that binding does not noticeably reduce the free VLP, which holds when the aptamer concentration is no more than about K_{d}/10. If K_{d} is not far above the aptamer concentration, use the tight-binding (quadratic) form. With A the total aptamer and S the total VLP (nM VP1) in the well, the fraction of aptamer bound is:', { keepNext: true }));
B.push(eq([mr('f = '), frac([mr('2S')], [paren([mr('A + S + '), msub('K', 'd')]), mr(' + '),
  rad([msup([paren([mr('A + S + '), msub('K', 'd')])], '2'), mr(' − 4AS')])])]));
B.push(para('and the curve is mP = mP_{free} + (mP_{bound} − mP_{free}) · f. For S ≫ A this reduces to the one-site model.', { after: 60 }));

// =============================================== 3 Responsibilities and safety
B.push(H1('3. Responsibilities and safety'));
B.push(para('**Responsibility.** The operator who runs the plate prepares the reagents, calibrates the instrument, records the plate record (Section 11) and checks the result against the acceptance criteria (Section 10) before any K_{d} is reported.'));
[
  '**VLPs and viruses:** handle under the laboratory’s biosafety level.',
  '**Lid:** if the plate must stay covered for biosafety, keep it covered during incubation and use the same lid setting in every run and every calibration. Reading without the lid roughly doubled the signal over blank in the validation test.',
  '**Sodium hydroxide (fluorescein reference):** wear gloves and eye protection.',
  '**FAM and fluorescein:** light-sensitive; keep tubes in foil and plates covered and dark.',
  '**Tween-20 and BSA:** both foam easily, so mix by gentle pipetting; BSA must never be heated. Tween-20 stocks age (peroxides), so remake the buffer if the buffer blank rises.',
  '**Heater block (90 °C):** hot surface; use tube racks or tongs.',
  '**Waste:** dispose of VLP-containing material according to the biosafety rules, and NaOH solutions according to the local chemical-waste rules.',
].forEach(t => B.push(bullet(t)));

// =============================================== 4 Equipment
B.push(H1('4. Equipment and consumables'));
B.push(table([2300, 3300, 4038], ['Item', 'Specification', 'Note'], [
  ['Plate reader', 'Tecan Spark 20M, SparkControl V3.2', 'Fluorescence polarization module, monochromators, Dichroic 510 mirror'],
  ['Microplate', 'Greiner 96 flat black (GRE96fb_chimney)', 'Same plate type for blank, calibration and samples'],
  ['Lid', 'Lid compatible with the FP method', 'For biosafety and to avoid evaporation'],
  ['Spectrophotometer', 'NanoDrop 2000 (UV-Vis module)', 'Aptamer concentration and labelling check'],
  ['Heater block', 'Set to 90 °C', 'Folding of the aptamers'],
  ['Tubes', 'LoBind protein tubes and LoBind DNA tubes', 'VLP dilutions in protein tubes, aptamers in DNA tubes; both stick to ordinary plastic at low nM'],
  ['Tips and pipettes', 'Filter tips; P2/P10, P20, P200', 'Use a P20 or smaller for volumes under 20 µL'],
  ['Filters and syringe', '0.2 µm', 'Buffers; discard the first 1–2 mL'],
  ['Foil', 'Aluminium foil', 'Light protection'],
]));
B.push(tcap('Equipment and consumables.'));
B.push(table([2300, 3300, 4038], ['Reagent', 'Specification', 'Note'], [
  ['FAM-labelled aptamers', 'Buf-2, Beier, AP4-11, AP17-4, SMV', 'Record sequence name, lot and FAM concentration in the plate record'],
  ['VLPs or viruses', 'Norovirus GII.4 VLPs (VP1 ≈ 58.3 kDa)', 'Record lot and stock concentration in the plate record'],
  ['Folding buffer and aptamer binding buffer', 'Specific to each aptamer', 'The VLP series is made in the same buffer used to fold the aptamer'],
  ['VLP buffer', 'Folding buffer with BSA and Tween-20', 'Prevents aggregation and loss to the tube wall'],
  ['Fluorescein', '1 nM in 20 mM NaOH', 'G-factor reference; make fresh from a stock, keep in the dark'],
  ['Sodium hydroxide', '20 mM', 'Diluent and blank for fluorescein'],
]));
B.push(tcap('Reagents.'));

// =============================================== 5 Instrument
B.push(H1('5. Instrument setup and calibration'));
B.push(H2('5.1 Principle'));
B.push(para('Lock gain, Z-position and G as Manual values before the titration. Calibrate under exactly the conditions of the measurement: same plate, volume, lid setting, wavelengths, mirror and gain. Recalibrate only if one of these changes, after service, or if the fluorescein check drifts by more than 10–15 mP.'));
B.push(H2('5.2 Method settings'));
B.push(table([3000, 6638], ['Setting', 'Value'], [
  ['Measurement mode', 'Fluorescence polarization'],
  ['Excitation', 'Monochromator, 485 nm, bandwidth 20 nm'],
  ['Emission', 'Monochromator, 535 nm, bandwidth 20 nm'],
  ['Mirror', 'Dichroic 510 (set explicitly, not Automatic)'],
  ['Flashes / integration / lag', '30 / 40 µs / 0 µs'],
  ['Settle time', '300 ms'],
  ['Plate', 'Greiner 96 flat black, same volume (60 µL) in every well'],
  ['Z-position, gain, G factor', 'Manual (Sections 5.3 to 5.5)'],
  ['Lid lifter', 'Lid or No lid, identical for calibration and samples'],
  ['Measurement blank', 'Not defined (the blank is subtracted offline, per channel)'],
  ['Temperature', 'Record the value; use the same for every plate'],
]));
B.push(tcap('Method settings (Fluorescence polarization).'));
B.push(H2('5.3 Z-position'));
B.push(para('Scan Z on a fluorescein well at the working volume (Z from well). Enter the result as Manual.'));
B.push(H2('5.4 Gain'));
B.push(para('Read the plate once with Optimal gain, note the value, and set Manual. Size the gain on the brightest well (the highest VLP concentration or the fluorescein well) and check that no well overflows. Gain is the voltage of the photomultiplier: while both channels are in the linear range, gain cancels in mP, but if the brighter channel is clipped, mP collapses. If the signal is too weak, add flashes rather than gain. If the gain is changed, G must be checked again.'));
B.push(H2('5.5 G factor'));
B.push(para('Use at least 8 fluorescein wells (1 nM in 20 mM NaOH) and 8 NaOH blanks, in the same plate type, volume, lid setting and gain as the titration. For each well, with blank-subtracted channels, the G that makes free fluorescein read a reference polarization P_{ref} = 0.020 (20 mP) is:', { keepNext: true }));
B.push(eq([mr('G = '), frac([mr('1 + '), msub('P', 'ref')], [mr('1 − '), msub('P', 'ref')]), mr(' · '), frac([msub('I', '⊥,net')], [msub('I', '∥,net')]), mr(' = 1.0408 · '),
  frac([msub('I', '⊥,net')], [msub('I', '∥,net')])]));
B.push(para('Average the wells, set G to Manual, and put 3 fluorescein wells and 3 NaOH blanks on every plate to log their mP. The calibration is accepted when the signal over blank is at least 5, the SD of G between wells is below 0.01, and the G values of the repeat days agree within ±0.015. If the signal over blank is below 5, use a higher fluorescein concentration (for example 5 nM) for the calibration only.'));
B.push(para('Do not recalibrate on every run: a different G in each run adds 10–15 mP of offset between plates (about 5 mP per 0.01 of G). K_{d} is not affected by G, absolute mP is. Until the multi-day calibration is complete, analyse all plates with one common G and state it in the report.', { after: 60 }));

// =============================================== 6 Protocol
B.push(H1('6. Protocol'));
B.push(para('Prepare everything for one plate (Table 4 gives the volumes) and keep all fluorescent solutions in the dark.', { keepNext: true }));
B.push(step('steps', '**Aptamer quality and concentration.** Measure the aptamers on the NanoDrop to check their quality and concentration, and the FAM tag concentration (A_{260} and A_{494}). Work from the FAM concentration.'));
B.push(step('steps', '**VLP serial dilution.** Prepare the dilution series in LoBind protein tubes, in the same buffer used to fold the aptamers, with BSA and Tween-20 to avoid aggregation. Make about 160 µL of each concentration, at twice the final concentration (2×): 3 wells × 30 µL for incubation with the aptamer, and 2 wells × 30 µL as controls. To the control wells add 30 µL of VLP buffer to reach 60 µL.'));
B.push(step('steps', '**Aptamer working solution.** Prepare each aptamer in its own binding buffer at twice the final concentration (c_{2×} = 2 · c_{final}). Heat it to 90 °C (hold time: ______ min), then let it rest at room temperature for at least 20 minutes.'));
B.push(step('steps', '**Titration wells.** Add 30 µL of the 2× aptamer to 30 µL of each VLP concentration, in triplicate (equal volumes, 60 µL total).'));
B.push(step('steps', '**Control wells (each in triplicate, 60 µL):**'));
[
  '**Fluorescein:** 1 nM fluorescein in 20 mM NaOH (G-factor check).',
  '**NaOH:** 20 mM NaOH alone, the background for the fluorescein wells.',
  '**Aptamer alone:** 30 µL of the 2× aptamer (same concentration as in the titration) plus 30 µL aptamer binding buffer.',
  '**Aptamer binding buffer alone:** background for the aptamer-alone wells.',
  '**VLP buffer alone:** background for the VLP-only control wells.',
].forEach(t => B.push(bullet(t, 'sub')));
B.push(step('steps', '**Incubate and read.** Incubate in the dark (time: ______ min; temperature: ______ °C), then read with the fixed manual gain and the fixed G factor of the method file.'));
B.push(step('steps', '**Export and record.** Export the raw data (Rawdata, parallel and perpendicular counts), save it with the plate record (Section 11), and analyse it as described in Sections 8 and 9.'));
B.push(gap(80));

B.push(H2('6.1 Reagent budget'));
B.push(para('Volumes used by one plate, and a suggested amount to prepare (about 20–30% extra, rounded).', { keepNext: true }));
B.push(table([2300, 3938, 1500, 1900], ['Reagent', 'Used for', 'Needed', 'Prepare'], [
  ['VLP dilutions (12 tubes)', '2× final concentration, in folding buffer with BSA + Tween-20', '150 µL per tube', '160 µL per tube'],
  ['Aptamer, 2×', '36 titration + 3 aptamer-alone wells × 30 µL = 39 × 30 µL', '1170 µL', '1400 µL'],
  ['VLP buffer', '24 VLP-only control wells × 30 µL + 3 blank wells × 60 µL', '900 µL', '1100 µL (plus the diluent for the series)'],
  ['Aptamer binding buffer', '3 aptamer-alone wells × 30 µL + 3 blank wells × 60 µL', '270 µL', '350 µL'],
  ['Fluorescein, 1 nM in 20 mM NaOH', '3 wells × 60 µL', '180 µL', '250 µL'],
  ['20 mM NaOH', '3 wells × 60 µL (and the fluorescein dilution)', '180 µL', '500 µL'],
]));
B.push(tcap('Reagent budget for one plate (96-well, 60 µL per well).'));
B.push(H2('6.2 Aptamer working solutions'));
B.push(table([1700, 1500, 2000, 4438], ['Aptamer', 'Final in well', 'Working solution (2×)', 'Note'], [
  ['Buf-2', '5 nM', '10 nM', 'Used for the 19 Nov plate. Concentration refers to FAM, not DNA.'],
  ['Beier', '10 nM', '20 nM', 'Used for the 1 Dec plate. Concentration refers to FAM, not DNA.'],
  ['Any aptamer', '—', '2 × final', 'Set the working solution by the FAM concentration measured on the NanoDrop (A_{494}). The final aptamer concentration should be no more than about K_{d}/10 and give a signal at least 2× the blank.'],
]));
B.push(tcap('Aptamer working solutions.'));

// =============================================== 8 Plate layout (numbered 7)
B.push(H1('7. Plate layout'));
B.push(H2('7.1 Well types'));
B.push(table([1700, 1000, 500, 2700, 2338, 1400], ['Well type', 'Wells', 'n', 'Contents (60 µL)', 'Purpose', 'Compared with'], [
  [{ t: 'Titration', fill: COL.S, bold: true }, 'A1–C12', '36', '30 µL VLP (2×) + 30 µL aptamer (2×)', 'Aptamer + VLP: gives the binding curve', 'VLP-only controls'],
  [{ t: 'VLP-only control', fill: COL.B, bold: true }, 'D1–E12', '24', '30 µL VLP (2×) + 30 µL VLP buffer', 'Blank for the titration: VLP scatter and background', 'VLP-buffer wells'],
  [{ t: 'Aptamer alone', fill: COL.A, bold: true }, 'F10–F12', '3', '30 µL aptamer (2×) + 30 µL aptamer binding buffer', 'Free aptamer: baseline of the curve', 'Aptamer-buffer wells'],
  [{ t: 'Aptamer-buffer blank', fill: COL.AB, bold: true }, 'F7–F9', '3', '60 µL aptamer binding buffer', 'Background for the aptamer-alone wells', '—'],
  [{ t: 'VLP-buffer blank', fill: COL.VB, bold: true }, 'G1–G3', '3', '60 µL VLP buffer', 'Background check for the VLP-only controls', '—'],
  [{ t: 'Fluorescein', fill: COL.F, bold: true }, 'F1–F3', '3', '60 µL fluorescein, 1 nM in 20 mM NaOH', 'G-factor check: free fluorescein must read 20 ± 5 mP', 'NaOH wells'],
  [{ t: 'NaOH blank', fill: COL.FB, bold: true }, 'F4–F6', '3', '60 µL 20 mM NaOH', 'Background for the fluorescein wells', '—'],
], { size: 17 }));
B.push(tcap('What is in each type of well. Wells G4–G12 and row H are not used.'));

B.push(H2('7.2 VLP dilution tubes'));
B.push(para('One tube per concentration. Each tube feeds one group of three titration wells and one group of two VLP-only control wells. Concentrations in nM VP1 use 1 µg/mL = 17.14 nM VP1.', { keepNext: true }));
B.push(table([650, 1250, 1250, 1250, 1250, 1500, 1500, 988], ['Tube', 'In tube, 2× (µg/mL)', 'In tube, 2× (nM VP1)', 'Final in well (µg/mL)', 'Final in well (nM VP1)', 'Titration wells (3 × 30 µL)', 'VLP-only wells (2 × 30 µL)', 'Volume'],
  SERIES.map((v, i) => {
    const sr = Math.floor(i / 4), sc = (i % 4) * 3, br = 3 + Math.floor(i / 6), bc = (i % 6) * 2;
    return [{ t: String(i + 1), bold: true, align: AlignmentType.CENTER }, { t: g(v * 2), fill: 'DDEBF7' }, nm(v * 2), g(v), nm(v), rng(sr, sc, 3), rng(br, bc, 2), '160 µL'];
  }), { size: 17, mt: 30 }));
B.push(tcap('VLP dilution tubes (150 µL is used from each).'));

B.push(H2('7.3 Plate map', true));
B.push(para('Numbers in the blue and orange wells are the final VLP concentration in the well (µg/mL). Wells that share a colour and a number are replicates: three blue wells per group, two orange wells per group.', { keepNext: true }));
{
  const items = [['S', 'Titration'], ['B', 'VLP-only'], ['A', 'Aptamer alone'], ['AB', 'Aptamer buffer'], ['VB', 'VLP buffer'], ['F', 'Fluorescein (FL)'], ['FB', 'NaOH']];
  const w = Math.floor(CW / 7); const widths = Array(7).fill(w); widths[6] += CW - w * 7;
  B.push(new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ children: items.map(([k, t], i) => cell(t, widths[i], { fill: COL[k], bold: true, align: AlignmentType.CENTER, size: 16 })) })] }));
  B.push(gap(80));
  const lw = 530, cw = 759; const widths2 = [lw, ...Array(12).fill(cw)];
  const lab = { A: 'Apt', AB: 'Buf', VB: 'VLP buf', F: 'FL', FB: 'NaOH' };
  const rows = [new TableRow({ children: [cell('', lw, { fill: 'FFFFFF' }), ...Array.from({ length: 12 }, (_, i) => cell(String(i + 1), cw, { fill: DARK, color: 'FFFFFF', bold: true, align: AlignmentType.CENTER, size: 18 }))] })];
  for (let r = 0; r < 8; r++) {
    const cells = [cell(LET[r], lw, { fill: DARK, color: 'FFFFFF', bold: true, align: AlignmentType.CENTER, size: 18 })];
    for (let c = 0; c < 12; c++) {
      const k = role(r, c); const txt = (k === 'S' || k === 'B') ? g(conc(r, c)) : (lab[k] || '');
      cells.push(cell(txt, cw, { fill: COL[k], bold: true, align: AlignmentType.CENTER, size: k === 'VB' ? 14 : 17, mt: 110 }));
    }
    rows.push(new TableRow({ cantSplit: true, children: cells }));
  }
  B.push(new Table({ width: { size: widths2.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths2, rows }));
}
B.push(tcap('Plate map (final VLP concentration in µg/mL). Colours as in the legend above.'));

// =============================================== 8 Data processing
B.push(H1('8. Data processing'));
B.push(para('Use the plate-analysis template (one plate per file; the same map every time). The steps below are what the template does, so that the result can also be checked by hand.'));
B.push(step('proc', '**Export.** Paste the raw parallel and perpendicular counts of the plate (Rawdata) into the sheet Paste_Raw. Do not use the "Intensity" tables, which are already multiplied by G.'));
B.push(step('proc', '**Blank subtraction, per channel.** For every channel (∥ and ⊥) subtract the mean counts of the matching blank wells:'));
B.push(eq([msub('I', 'net'), mr(' = '), msub('I', 'well'), mr(' − '), msub('Ī', 'blank')]));
B.push(para('The blank of a titration well is the mean of the two VLP-only control wells of the same VLP concentration (this removes VLP scatter and background). The blank of the aptamer-alone wells is the aptamer-buffer wells (F7–F9); the blank of the fluorescein wells is the NaOH wells (F4–F6). The VLP-buffer wells (G1–G3) are only compared with the VLP-only controls.'));
B.push(step('proc', '**Polarization.** Calculate mP of every well from the net counts and the fixed G with Equation 1.'));
B.push(step('proc', '**Replicates.** Report the mean and the SD of the three titration wells of each concentration, and of the three aptamer-alone and fluorescein wells.'));
B.push(step('proc', '**Total intensity.** Calculate F_{total} (Equation 3) of the titration wells and divide it by that of the aptamer-alone wells, to check that the aptamer does not change brightness on binding.'));
B.push(step('proc', '**Checks.** Compare the results with the acceptance criteria (Section 10), then fit (Section 9).'));
B.push(gap(40));

// =============================================== 9 Fitting
B.push(H1('9. Fitting K_{d}'));
B.push(H2('9.1 Choice of model'));
B.push(para('Use the one-site model (Equation 4). Use the tight-binding form (Equation 6) when the aptamer concentration is above about K_{d}/10. Use a Hill model only if there is a documented reason (for example a clearly steeper or shallower curve). Do not use the built-in Excel trendlines: they cannot fit this model.'));
B.push(H2('9.2 Fit procedure'));
B.push(step('fit', 'Plot mP (y) against the final VLP concentration (x, logarithmic axis) with the mean of the replicates.'));
B.push(step('fit', 'Enter starting values: mP_{free} = mean of the aptamer-alone wells, mP_{bound} = mean of the highest VLP concentrations, K_{d} = the concentration at half of the rise.'));
B.push(step('fit', 'Calculate the model value for every titration well from Equation 4 and the sum of squared residuals:'));
B.push(eq([mr('SSE = Σ '), msup([paren([msub('mP', 'obs'), mr(' − '), msub('mP', 'model')])], '2')]));
B.push(step('fit', 'Minimise SSE with Excel Solver (GRG Nonlinear) by changing mP_{free}, mP_{bound} and K_{d}, with K_{d} > 0. Fit all titration wells, not only the means.'));
B.push(step('fit', 'If the curve does not reach a plateau, fix mP_{bound} or fit a fixed concentration window and report K_{d} as an estimate or lower limit, not as a precise value.'));
B.push(H2('9.3 Uncertainty'));
B.push(para('Report the 95% interval of K_{d}: it contains all K_{d} values (the other parameters re-optimised) for which', { keepNext: true }));
B.push(eq([mr('SSE('), msub('K', 'd'), mr(') ≤ '), msub('SSE', 'min'), mr(' · '), paren([mr('1 + '), frac([msub('F', '0.05;1,df')], [mr('df')])])]));
B.push(para('where df = n − 3 (n wells, three fitted parameters) and F_{0.05;1,df} = FINV(0.05, 1, df) in Excel.'));
B.push(H2('9.4 Reporting'));
B.push(para('Report K_{d} in µg/mL of VLP and in nM VP1 (Equation 5), with the 95% interval, mP_{free}, mP_{bound}, the aptamer concentration, G, gain and the number of wells. Figure 1 shows an example.'));
{
  const pf = process.argv[3];
  if (pf && fs.existsSync(pf)) {
    B.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, children: [new ImageRun({ type: 'png', data: fs.readFileSync(pf), transformation: { width: 520, height: Math.round(520 * 4.2 / 7.2) },
      altText: { title: 'Binding curve', description: 'Buf-2 binding curve with one-site fit', name: 'binding-curve' } })] }));
    B.push(fcap('Example: Buf-2 on 19 Nov 2026 (5 nM aptamer). K_{d} ≈ 1.76 µg/mL (95% interval 1.34–2.32), about 30 nM VP1. Free aptamer ≈ 52 mP.'));
  }
}

// =============================================== 10 Acceptance
B.push(H1('10. Acceptance criteria'));
B.push(para('A plate is reported only if the checks below pass. If a check fails, apply the action in the last column and, if the problem is not solved, repeat the plate.', { keepNext: true }));
B.push(table([3300, 1300, 1700, 3338], ['Check', 'Pass', 'Wells used', 'If it fails'], [
  ['Fluorescein, mP at the fixed G', '20 ± 5 mP', 'F1–F6', 'Check gain, lid and G (Section 5)'],
  ['Signal over blank (aptamer-alone total / blank total)', '≥ 2', 'F10–F12, F7–F9', 'Increase the aptamer concentration or flashes'],
  ['SD of the aptamer-alone wells', '≤ 8 mP', 'F10–F12', 'Check pipetting, bubbles and foam'],
  ['Typical replicate SD of the titration', '≤ 10 mP', 'A1–C12', 'Check pipetting, mixing and aggregation'],
  ['Blank trend with VLP (VLP-only wells)', '< 5% per decade', 'D1–E12', 'VLP scatter: use the VLP-only blank per channel'],
  ['Plateau: change between the two highest VLP', '< 5%', 'A1–A6', 'Report K_{d} as an estimate or lower limit'],
  ['Fraction bound at the highest VLP (fitted)', '≥ 90%', 'A1–C12', 'Extend the series to higher VLP, or report a limit'],
  ['Brightness at the highest VLP relative to free aptamer', '≥ 0.8', 'A1–A3, F10–F12', 'Quenching or precipitation: do not interpret mP quantitatively'],
  ['Aptamer concentration', '≤ K_{d}/10', 'Plate record', 'Use the tight-binding form (Equation 6)'],
  ['No overflow in any well', 'None', 'All wells', 'Lower the gain, recalibrate G'],
], { size: 17 }));
B.push(tcap('Acceptance criteria. A curve that does not reach a plateau gives only an estimate or a lower limit for K_{d}.'));

// =============================================== 11 Records
B.push(H1('11. Reporting and records'));
B.push(para('Fill in one plate record for each plate and keep it with the raw data file and the analysis file.', { keepNext: true }));
B.push(table([2300, 2519, 2300, 2519], null, [
  ['Date', '', 'Operator', ''],
  ['Aptamer and lot', '', 'FAM concentration (NanoDrop)', ''],
  ['Final aptamer concentration', '', 'VLP lot and stock concentration', ''],
  ['Folding and binding buffer', '', 'VLP buffer (BSA, Tween-20)', ''],
  ['Gain (manual)', '', 'G factor (manual)', ''],
  ['Z-position', '', 'Lid (yes / no)', ''],
  ['Temperature', '', 'Incubation time', ''],
  ['Fluorescein mP', '', 'Raw data file name', ''],
  ['Analysis file name', '', 'K_{d} (µg/mL; nM VP1; 95% interval)', ''],
].map(r => r.map((v, i) => i % 2 === 0 ? { t: v, bold: true, fill: 'DDEBF7' } : v)), { size: 17 }));
B.push(tcap('Plate record.'));

// =============================================== 12 Troubleshooting
B.push(H1('12. Troubleshooting'));
B.push(table([2600, 3500, 3538], ['Observation', 'Likely cause', 'Action'], [
  ['Fluorescein outside 20 ± 5 mP', 'G changed, wrong lid or gain setting, fluorescein or NaOH too old', 'Check the method file settings; make fresh fluorescein; recalibrate G if the conditions changed'],
  ['mP drops at the highest VLP', 'Clipping of the brighter channel, or scatter from the VLP', 'Check for overflow; lower the gain; use the VLP-only blank per channel'],
  ['No plateau at the highest VLP', 'Highest VLP concentration too low for the K_{d}', 'Add higher concentrations; report K_{d} as an estimate'],
  ['Large SD between replicates', 'Pipetting error, bubbles, foam from Tween-20, aggregation', 'Mix gently, pipette slowly, use LoBind tubes, centrifuge the plate briefly'],
  ['Blank rises with VLP', 'VLP scatter', 'Expected; blank per channel from the VLP-only wells'],
  ['Buffer blank is high or rising', 'Aged Tween-20, contaminated buffer', 'Remake the buffer from fresh stock; filter 0.2 µm'],
  ['Low signal over blank', 'Aptamer concentration too low, lid on or off', 'Check NanoDrop concentration; same lid setting as the calibration'],
  ['Curve shifted between plates', 'Different G, aptamer folding or buffer', 'Use one common G; fold with the same protocol; compare K_{d}, not absolute mP'],
], { size: 17 }));
B.push(tcap('Troubleshooting.'));

// =============================================== 13 Symbols + 14 revision + references
B.push(H1('13. Symbols and abbreviations'));
B.push(table([2200, 7438], ['Symbol', 'Meaning'], [
  ['I_{∥}, I_{⊥}', 'Counts of the parallel and perpendicular emission channel (blank-subtracted)'],
  ['G', 'G factor: correction of the instrument for the different sensitivity of the two channels'],
  ['mP', 'Millipolarization unit; 1000 × polarization'],
  ['r', 'Anisotropy'],
  ['F_{total}', 'Total intensity, G·I_{∥} + 2·I_{⊥}'],
  ['K_{d}', 'Apparent dissociation constant (VLP concentration at half-maximal binding)'],
  ['A, S', 'Total aptamer and total VLP concentration (nM VP1) in the well'],
  ['SSE', 'Sum of squared residuals of the fit'],
  ['FAM', '6-carboxyfluorescein label'],
  ['VLP, VP1', 'Virus-like particle; major capsid protein (180 copies per particle, about 58.3 kDa)'],
]));
B.push(tcap('Symbols and abbreviations.'));

B.push(H1('14. Revision history'));
B.push(table([900, 1400, 5338, 2000], ['Version', 'Date', 'Change', 'Author'], [
  ['1.0', '—', 'First version of the SOP', '________'],
  ['1.1', '6 Dec 2026', 'Unified format; equations written as Word equations; completed the equipment tables; added data processing, fitting, acceptance criteria, records, troubleshooting and symbols', '________'],
]));
B.push(tcap('Revision history.'));
B.push(para('**References**', { before: 120, after: 60 }));
B.push(para('Jameson DM, Ross JA. Fluorescence polarization/anisotropy in diagnostics and imaging. Chem Rev 2010;110:2685–2708.', { size: 18, after: 40 }));
B.push(para('Lea WA, Simeonov A. Fluorescence polarization assays in small molecule screening. Expert Opin Drug Discov 2011;6:17–32.', { size: 18, after: 40 }));
B.push(para('Tecan Spark user manual (fluorescence polarization module).', { size: 18, after: 40 }));

// =============================================== document
const styles = {
  default: { document: { run: { font: FONT, size: 20 } } },
  paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 40, bold: true, color: DARK }, paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: DARK }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 23, bold: true, color: DARK }, paragraph: { spacing: { before: 220, after: 90 }, keepNext: true, outlineLevel: 1 } },
  ],
};
const dec = ref => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 400 } } } }] });
const numbering = { config: [
  { reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] },
  { reference: 'sub', levels: [{ level: 0, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1000, hanging: 280 } } } }] },
  dec('steps'), dec('proc'), dec('fit'),
] };
const doc = new Document({ creator: 'FP lab', title: 'SOP: Fluorescence Polarization (FP) Binding Assay on the Tecan Spark', styles, numbering,
  sections: [{ properties: { page: { size: { width: PORT.w, height: PORT.h }, margin: { top: PORT.m, bottom: PORT.m, left: PORT.m, right: PORT.m } } },
    headers: { default: hdr }, footers: { default: ftr }, children: B }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('ok', b.length, 'tables', tabN, 'eqs', eqN); });
