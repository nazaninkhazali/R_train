// Word guide: NanoDrop quantification and FAM-based dilution of the FAM-aptamers.
// usage: NODE_PATH=$(npm root -g) node make_nanodrop_dilution_docx.js out.docx
const fs = require('fs'); const D = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, Header, Footer, AlignmentType, LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, VerticalAlign, PageNumber, TabStopType } = D;
const FONT = 'Arial', DARK = '1F4E79', GREY = '5A6B73', CW = 9638;
const thin = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' }; const borders = { top: thin, bottom: thin, left: thin, right: thin };
const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 21, bold: o.bold, italics: o.italics, color: o.color, subScript: o.sub, superScript: o.sup });
function rt(s, o = {}) { return s.split(/(\*\*[^*]+\*\*|_\{[^}]*\}|\^\{[^}]*\})/).filter(x => x).map(p => p.startsWith('**') ? run(p.slice(2, -2), { ...o, bold: true }) : p.startsWith('_{') ? run(p.slice(2, -1), { ...o, sub: true }) : p.startsWith('^{') ? run(p.slice(2, -1), { ...o, sup: true }) : run(p, o)); }
const para = (t, o = {}) => new Paragraph({ spacing: { before: o.before ?? 0, after: o.after ?? 110 }, keepNext: o.keepNext, alignment: o.align, children: rt(t, o) });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, keepNext: true, children: [new TextRun({ text: t, font: FONT })] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, children: [new TextRun({ text: t, font: FONT })] });
const bullet = t => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 70 }, children: rt(t) });
const num = (ref, t) => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 100 }, children: rt(t) });
const gap = n => para('', { after: n ?? 60 });
const cell = (t, w, o = {}) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
  shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined, margins: { top: 55, bottom: 55, left: 85, right: 85 },
  children: [new Paragraph({ alignment: o.align, children: rt(t, { size: o.size || 18, bold: o.bold, color: o.color }) })] });
const table = (w, head, rows, o = {}) => new Table({ width: { size: w.reduce((a, b) => a + b), type: WidthType.DXA }, columnWidths: w, rows: [
  new TableRow({ tableHeader: true, cantSplit: true, children: head.map((h, i) => cell(h, w[i], { fill: DARK, color: 'FFFFFF', bold: true, size: o.size })) }),
  ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, w[i], { fill: i === 0 && o.firstFill ? 'F2F2F2' : undefined, bold: i === 0 && o.firstBold, size: o.size })) }))] });
function box(title, lines, color = 'C9A227', fill = 'FFF8E1') {
  const b = sz => ({ style: BorderStyle.SINGLE, size: sz, color });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW], rows: [new TableRow({ cantSplit: true, children: [new TableCell({ width: { size: CW, type: WidthType.DXA },
    borders: { top: b(4), bottom: b(4), left: b(24), right: b(4) }, shading: { fill, type: ShadingType.CLEAR, color: 'auto' }, margins: { top: 100, bottom: 100, left: 160, right: 160 },
    children: [para(title, { bold: true, after: 60, size: 20 }), ...lines.map(l => new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 50 }, children: rt(l, { size: 19 }) }))] })] })] });
}
// ---- equations (native Word)
const mr = t => new D.MathRun(t);
const msub = (b, s) => new D.MathSubScript({ children: [mr(b)], subScript: [mr(s)] });
const frac = (n, d) => new D.MathFraction({ numerator: n, denominator: d });
let eqN = 0;
const eq = kids => new Paragraph({ tabStops: [{ type: TabStopType.CENTER, position: 4819 }, { type: TabStopType.RIGHT, position: 9638 }], spacing: { before: 100, after: 120 }, keepLines: true,
  children: [new TextRun({ text: '\t', font: FONT }), new D.Math({ children: kids }), new TextRun({ text: `\t(${++eqN})`, font: FONT, size: 20 })] });

const B = [];
B.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'NanoDrop and FAM-based dilution of the aptamers', font: FONT })] }));
B.push(para('Step-by-step guide for Buf-2, Beier, AP4-11, AP17-4 and SMV25 (5′ FAM aptamers) before the fluorescence-polarization (FP) assay. Companion file: FP_NanoDrop_dilution_calculator.xlsx.', { size: 22, color: GREY, after: 200 }));

B.push(H1('1. What you will do'));
B.push(para('You will measure each aptamer stock on the NanoDrop, calculate how much **FAM** (the fluorescent label) and how much DNA it contains, and then dilute every aptamer so that all wells get the **same FAM concentration (5 nM in the well)**. The light you measure in FP comes from FAM, so equal FAM, not equal DNA, makes the aptamers comparable.'));
B.push(box('The whole procedure in six lines', [
  '**Measure** the stock (diluted 1:10 in 10 mM Tris pH 9), 3 readings from two tubes, and write down A230, A260, A280, A340 and A494.',
  '**Calculate** the FAM concentration from A494 and the DNA concentration from A260 (after removing the FAM’s own absorbance at 260 nm).',
  '**Check** the numbers: labelling about 1 FAM per DNA, A260/A280 1.6–2.1, A260/A230 ≥ 1.8.',
  '**Intermediate:** dilute the stock to **1 µM FAM** in binding buffer without BSA and Tween, fold it (95 °C, ice, room temperature).',
  '**Working solution:** dilute the intermediate 1:100 into complete binding buffer = **10 nM**, on the day of the experiment.',
  '**Plate:** 30 µL working solution + 30 µL VLP (or buffer) per well gives **5 nM FAM-aptamer** in 60 µL.']));
B.push(gap(80));
B.push(para('Scheme (volumes shown for one full plate series of 40 wells per aptamer):', { bold: true, keepNext: true }));
B.push(table([2000, 2400, 2400, 2838], ['Stock', 'Intermediate', 'Working solution (2x)', 'In the well'],
  [['about 100 µM FAM (measured on the NanoDrop)', '1 µM FAM, 300 µL: about 3 µL stock + 297 µL buffer; folded', '10 nM FAM, 1,380 µL: 13.8 µL intermediate + 1,366.2 µL complete buffer', '30 µL working + 30 µL VLP = 60 µL at 5 nM FAM']]));
B.push(gap(60));
B.push(para('Dilution steps: stock → intermediate 1:100 → working solution 1:100 → well 1:2 (the VLP half). The numbers in the scheme come from the worked example in Section 7; your own volumes come from your measured concentrations (Section 6 and the Excel calculator).', { size: 19, italics: true, color: GREY }));

B.push(H1('2. What you need'));
B.push(table([3000, 6638], ['Item', 'Detail'], [
  ['Aptamer stocks', 'Buf-2, Beier, AP4-11, AP17-4, SMV25, each 5′ 6-FAM; stored at −20 °C in the dark. Thaw on ice, spin briefly, mix gently.'],
  ['Measuring buffer', '**10 mM Tris-HCl pH 9.0**, filtered. Used as diluent **and** as the blank. Do not use water (pH 5–6): FAM is partly colourless there and A494 reads 5–10 times too low.'],
  ['Binding buffer, no BSA/Tween', 'The buffer of each aptamer (for Buf-2: buffer D–F) for the intermediate and for the folding.'],
  ['Complete binding buffer', 'Binding buffer **with** BSA and Tween (for Buf-2: buffer D) for the working solution. Never measure on the NanoDrop in this buffer: BSA absorbs at 280 nm, Tween scatters and absorbs in the UV.'],
  ['Tubes and tips', 'LoBind tubes (aptamer sticks to normal plastic at low nM), filter tips, a P2/P10 pipette for 1–10 µL volumes.'],
  ['NanoDrop', 'Application **UV-Vis** (not “Nucleic Acid”: it stops at 350 nm and cannot read 494 nm). Lint-free wipes, water to clean the pedestal.'],
  ['Calculator', 'FP_NanoDrop_dilution_calculator.xlsx (type the readings, the volumes appear). A calculator or this guide’s formulas also work.'],
], { firstFill: true, firstBold: true }));

B.push(H1('3. The calculations'));
B.push(para('The NanoDrop shows the absorbance **A** at a wavelength. Beer–Lambert law: A = ε · c · l, with ε the extinction coefficient (M^{−1}cm^{−1}), c the concentration (M) and l the path length. In this guide A is always the **10 mm value** (l = 1 cm), which is what the NanoDrop displays in UV-Vis mode.'));
B.push(para('**Step 1. Baseline.** Subtract the reading at 340 nm (where nothing absorbs) from every wavelength; it removes turbidity, bubbles and dust:', { keepNext: true }));
B.push(eq([msub('A', 'λ,corr'), mr(' = '), msub('A', 'λ'), mr(' − '), msub('A', '340')]));
B.push(para('**Step 2. FAM concentration** from the absorbance at 494 nm (ε_{494} = 75,000 M^{−1}cm^{−1} at pH 9):', { keepNext: true }));
B.push(eq([msub('c', 'FAM'), mr(' = '), frac([msub('A', '494,corr')], [msub('ε', '494')])]));
B.push(para('**Step 3. DNA concentration.** FAM also absorbs a little at 260 nm (ε_{260,FAM} = 20,960 M^{−1}cm^{−1}). Remove it with the factor f = 20,960 ÷ 75,000 = 0.28, then divide by the extinction coefficient of the unlabelled DNA (Section 5):', { keepNext: true }));
B.push(eq([msub('c', 'DNA'), mr(' = '), frac([msub('A', '260,corr'), mr(' − f · '), msub('A', '494,corr')], [msub('ε', '260,DNA')])]));
B.push(para('**Step 4. Labelling** (how many DNA strands carry a FAM) and the **stock** concentration (multiply by the dilution factor, e.g. 10):', { keepNext: true }));
B.push(eq([mr('labelling = '), frac([msub('c', 'FAM')], [msub('c', 'DNA')])]));
B.push(para('**Step 5. Dilution volumes** (C_{1}V_{1} = C_{2}V_{2}). For a wanted concentration C_{2} and final volume V_{2}:', { keepNext: true }));
B.push(eq([msub('V', 'stock'), mr(' = '), frac([msub('C', '2'), mr(' · '), msub('V', '2')], [msub('C', 'stock')]), mr(',   '), msub('V', 'buffer'), mr(' = '), msub('V', '2'), mr(' − '), msub('V', 'stock')]));
B.push(box('Why FAM, not DNA, sets the dilution', [
  'Only FAM-carrying strands fluoresce. If one stock is 90 % labelled and another 100 %, equal **DNA** gives different light; equal **FAM** gives the same light.',
  'This relies on A494 and on ε_{494}, which depends on pH (FAM pKa about 6.4). Measuring at pH 9 makes it reliable. The verification plate (Section 8) checks it with the instrument itself.',
  'An earlier version of this advice subtracted 0.2 × A494 and used the supplier’s ε_{260} of 411,400. That supplier value already contains the FAM, so the subtraction counted it twice (error about 1–2 %). This guide uses the DNA-only ε_{260} with the 0.28 factor instead.'], '2E7D32', 'E8F5E9'));

B.push(H1('4. Wavelengths to record'));
B.push(para('Record all five numbers for every reading, together with the dilution factor. If your NanoDrop software allows only a few wavelengths, read the others from the spectrum (cursor on the plot).'));
B.push(table([900, 1900, 3400, 3438], ['nm', 'What it shows', 'What you want (10 mm values)', 'If it is off'],
  [['230', 'Salts, phenol, guanidine, buffer', 'A260/A230 ≥ 1.8 (ideally > 2.0)', 'Ratio low: contamination from synthesis or buffer. Re-dilute in clean Tris.'],
   ['260', 'DNA bases (and a little FAM)', '0.5–10. About 4–5 at 10 µM', 'Below 0.1 or above 15: change the dilution so A260 is 1–8.'],
   ['280', 'Protein, phenol; also DNA', 'A260/A280 1.6–2.1', 'Above 2.1 or below 1.6: contamination or wrong pH; repeat.'],
   ['340', 'Baseline: nothing absorbs', '≤ 0.02, ideally ~0', 'Higher: bubble, dust or a smeared pedestal. Clean and repeat.'],
   ['494 (peak 490–497)', 'FAM (fluorescein) in its coloured, basic form', 'About 0.75 at 10 µM FAM; A494/A260 ≈ 0.15–0.19 (see table in Section 5)', 'Much lower: pH too low, label missing or degraded. Peak near 450–470 nm = protonated FAM: use pH 9.']],
  { firstFill: true, firstBold: true }));
B.push(gap(60));
B.push(para('Spectrum check: you should see one peak near 260 nm and a second, smaller peak at 490–497 nm and nothing important between 300 and 400 nm. Save or export the spectrum of every reading.', { size: 19 }));

B.push(H1('5. The aptamers'));
B.push(para('ε_{260,DNA} was calculated for the single-stranded sequence with the nearest-neighbour method (the calculator does this for you). If your supplier’s data sheet states ε_{260}, use it, but check whether it contains the FAM: the Buf-2 value of 411,400 does (391,000 for the DNA + about 20,400 for FAM).'));
B.push(table([1000, 700, 1350, 1350, 1250, 3988], ['Aptamer', 'nt', 'ε_{260,DNA}', 'ε_{260}, with FAM', 'A494/A260 expected', 'Remarks'],
  [['Buf-2', '40', '391,000', '411,960', '0.18', 'G-quadruplex (4 × GGG). Folding needs K^{+}. Supplier: 100 µM, 281 µL, ε_{260} = 411,400 (with FAM).'],
   ['Beier', '49', '478,900', '499,860', '0.15', 'Own binding buffer (pH 7.6 by the recipe). Free mP is high and the signal dim: this aptamer profits most from a FAM-based check.'],
   ['AP4-11', '46', '447,500', '468,460', '0.16', 'Sequence from your records. Earlier plates assumed 5 nM; the stock was never quantified on the NanoDrop.'],
   ['AP17-4', '44', '419,300', '440,260', '0.17', 'As AP4-11.'],
   ['SMV25', '40', '376,100', '397,060', '0.19', 'Please check the sequence against your order sheet; it is not recorded in the project files.']],
  { firstFill: true, firstBold: true, size: 17 }));
B.push(gap(60));
B.push(para('A494/A260 expected = 75,000 ÷ ε_{260, with FAM}. A measured value 15–25 % below this means partial labelling or the wrong pH.', { size: 19, italics: true, color: GREY }));

B.push(H1('6. Step by step'));
B.push(H2('A. Measure the stock'));
let n = 0;
const stepA = [
  '**Prepare the measuring dilution.** For a stock of about 100 µM mix **5 µL stock + 45 µL 10 mM Tris pH 9** (1:10, about 10 µM) in a LoBind tube. Pipette slowly, mix by pipetting 5 times, spin briefly. Make **two independent dilutions** (tube 1 and tube 2). If the stock is much weaker (< 30 µM) use 1:5 or no dilution; aim for A260 between 1 and 8. Protect from light.',
  '**Set up the NanoDrop.** Choose the application **UV-Vis**. Select 230, 260, 280, 340 and 494 nm if the software lets you pick wavelengths; otherwise read them from the spectrum. Confirm that the absorbance is shown as the **10 mm** value (on some instruments there is a “Normalize to 10 mm” option: keep it **on**, and note it on the record sheet).',
  '**Blank.** Clean the pedestal with water and a lint-free wipe. Pipette **2 µL of 10 mM Tris pH 9**, lower the arm and press Blank. Then measure 2 µL of the same buffer as a sample: all values should be within ±0.02. If not, clean and repeat.',
  '**Measure.** Pipette 2 µL of diluted aptamer onto the clean pedestal, measure, write down A230, A260, A280, A340 and A494. Wipe both surfaces. Take **three readings per aptamer**, each with a fresh 2 µL: reading 1 and 3 from tube 1, reading 2 from tube 2.',
  '**Re-blank** after every 3–4 samples and clean between different aptamers. Leave tubes in the dark.',
  '**Type the readings** into the sheet “Readings” of the calculator (three rows per aptamer, with the dilution factor). The calculator shows the spread of the three readings; tube 1 and tube 2 should agree within 5 %.'];
stepA.forEach(t => B.push(num('stepsA', t)));
B.push(H2('B. Calculate and check'));
const stepB = [
  'Subtract A340 from every value (equation 1).',
  'Calculate c_{FAM} (equation 2) and c_{DNA} (equation 3) for the measuring dilution, then multiply both by the dilution factor to get the **stock** concentrations.',
  'Calculate the labelling (equation 4) and the ratios A260/A280, A260/A230 and A494/A260.',
  'Compare with the acceptance table below. If a criterion fails, repeat the dilution with fresh Tris pH 9 before using the numbers.'];
stepB.forEach(t => B.push(num('stepsB', t)));
B.push(gap(40));
B.push(table([2500, 2600, 4538], ['Criterion', 'Accept', 'If not'], [
  ['Replicate CV of c_{DNA} and c_{FAM}', '≤ 5 %', 'Pipetting or a smear on the pedestal; repeat.'],
  ['Labelling c_{FAM} / c_{DNA}', '0.6 – 1.3', 'Below 0.6: unlabelled strands, degraded dye or wrong pH. Above 1.3: free dye or pH/ε problem. Tell me before spending VLP.'],
  ['A260/A280', '1.6 – 2.1', 'Contamination; repeat in fresh buffer.'],
  ['A260/A230', '≥ 1.8', 'Salt/phenol carry-over; consider desalting.'],
  ['A340', '≤ 0.02', 'Bubble or dust; clean and repeat.']], { firstFill: true, firstBold: true }));
B.push(gap(80));
B.push(H2('C. Make the 1 µM intermediate'));
const stepC = [
  '**Decide the volume** (default 300 µL, enough for several plates). Use equation 5 with C_{2} = 1 µM FAM and C_{stock} = the stock **FAM** concentration (use the DNA concentration instead only if you choose the DNA basis).',
  'If the stock volume is **less than 2 µL**, make a 1 + 9 pre-dilution of the stock in Tris pH 9 first, or make a larger volume of the intermediate.',
  'Pipette the buffer (binding buffer without BSA/Tween) first, then the stock into the buffer, rinse the tip by pipetting up and down, and mix. Label the tube: aptamer, concentration, date.',
  '**Fold** (once, on the day): 95 °C for 5 min in a heat block, then on ice for at least 10 min, then room temperature for 20 min. Do not heat anything that contains BSA.',
  'Do **not** measure the folded intermediate on the NanoDrop: at 1 µM A260 is only about 0.4, near the noise, and folding changes A260 (G-quadruplexes can lower it by up to about 10 %).'];
stepC.forEach(t => B.push(num('stepsC', t)));
B.push(H2('D. Make the 10 nM working solution (2x) for the plate'));
const stepD = [
  '**Volume needed** = wells × 30 µL × 1.15 (15 % extra). Example: 40 wells = 1,380 µL.',
  '**Intermediate volume** = volume needed ÷ 100 (1 µM → 10 nM). Example: 13.8 µL. Smaller than 2 µL? Prepare more working solution or use a 10x pre-dilution.',
  'In a LoBind tube pipette the **complete binding buffer** (with BSA and Tween) first, then the folded intermediate, and mix gently by pipetting. Make this **within 1 hour** of use and keep it in the dark.',
  'Plate: 30 µL working solution into each well, then 30 µL VLP dilution or buffer. Final concentration 5 nM FAM-aptamer in 60 µL.'];
stepD.forEach(t => B.push(num('stepsD', t)));
B.push(box('If the signal is too weak', [
  'Change one thing at a time: first raise the final concentration to 10 nM (set “Final aptamer concentration” to 10 in the calculator; the working solution becomes 20 nM), keeping the same gain and G for all plates.',
  'Keep the same aptamer concentration within a comparison. If you change it, repeat the free-aptamer wells at the new concentration.']));

B.push(H1('7. Worked example (Buf-2, example numbers, not your data)'));
B.push(para('Stock diluted 1:10 in Tris pH 9; reading displayed in 10 mm units: A230 2.10, A260 4.35, A280 2.42, A340 0.010, A494 0.78.'));
B.push(table([4300, 5338], ['Calculation', 'Result'], [
  ['Baseline-corrected: A260, A280, A230, A494', '4.340, 2.410, 2.090, 0.770'],
  ['c_{FAM} (cuvette) = 0.770 ÷ 75,000', '10.27 µM → stock **102.7 µM**'],
  ['A260,DNA = 4.340 − 0.28 × 0.770', '4.125'],
  ['c_{DNA} (cuvette) = 4.125 ÷ 391,000', '10.55 µM → stock **105.5 µM**'],
  ['Labelling = 10.27 ÷ 10.55', '0.97 FAM per DNA (accept)'],
  ['A260/A280, A260/A230, A494/A260', '1.80, 2.08, 0.177 (expected 0.182): accept'],
  ['Intermediate (1 µM FAM, 300 µL)', 'V_{stock} = 1 × 300 ÷ 102.7 = **2.92 µL** stock + **297.08 µL** buffer'],
  ['Working solution (10 nM, 40 wells = 1,380 µL)', 'V_{int} = 1,380 ÷ 100 = **13.8 µL** intermediate + **1,366.2 µL** complete buffer'],
  ['In the well', '30 µL working + 30 µL VLP: 5 nM FAM, 60 µL'],
], { firstFill: true }));
B.push(gap(80));
B.push(H2('Per-aptamer worksheet'));
B.push(para('Fill in one row per aptamer with the values from your stock (or let the Excel calculator do it). The three volumes in the last columns assume the plan above (1 µM, 300 µL intermediate; 40 wells).', { size: 19 }));
const wk = ['Buf-2', 'Beier', 'AP4-11', 'AP17-4', 'SMV25'].map(a => [a, '', '', '', '300 × 1 ÷ C = ____ µL', '300 − ____ = ____ µL', '13.8 µL / 1,366.2 µL']);
B.push(table([1000, 1300, 1300, 1100, 1700, 1600, 1638], ['Aptamer', 'Stock c_{DNA} (µM)', 'Stock c_{FAM} (µM)', 'Labelling', 'Stock for intermediate', 'Buffer for intermediate', 'Intermediate / complete buffer (working)'], wk, { firstFill: true, firstBold: true, size: 17 }));

B.push(H1('8. Check that the aptamers really are equal (one plate, no VLP)'));
B.push(para('Absorbance tells you the FAM amount, but the fluorescence of FAM also depends on its surroundings (guanines near the dye quench it; Beier and AP4-11 could differ). One short plate shows the actual brightness of each aptamer.'));
['Fill 8 wells per aptamer with the 5 nM working preparation (30 µL working solution + 30 µL binding buffer) and 8 wells with buffer only (blank), all on the **same plate**.',
  'Use the same settings for every plate: no lid, 60 µL, gain **Manual** (take the Optimal value from the brightest well once, then keep it), the same G, the same Z.',
  'Compare the blank-subtracted total intensity (G · I_{∥} + 2 · I_{⊥}) of the aptamers. A difference below about 20 % is expected; a larger difference means either a concentration error or real quenching.',
  'Free-aptamer mP should be reproducible (SD ≤ 3 mP between wells). Write down the mP of each free aptamer; it is the lower baseline for the VLP series.']
  .forEach(t => B.push(num('stepsE', t)));

B.push(H1('9. Troubleshooting'));
B.push(table([3000, 3300, 3338], ['Observation', 'Likely cause', 'What to do'], [
  ['A494 near zero but A260 normal', 'Measured in water or acidic buffer; or no FAM on the oligo', 'Re-dilute in 10 mM Tris pH 9. Still zero: not labelled, contact the supplier.'],
  ['Broad band at 450–470 nm instead of a peak at 494', 'FAM protonated (pH < 7)', 'pH 9 buffer; check the pH of the Tris.'],
  ['Two tubes differ by > 5 %', 'Pipetting of 2 µL volumes, bubble, smear', 'Remake; use a P2; wipe and re-blank.'],
  ['A230, A260, A280 almost equal and high (> 15)', 'Saturated reading of the undiluted stock', 'Dilute 1:10 and read again.'],
  ['A260/A230 below 1.8', 'Salt, phenol or buffer carry-over', 'Re-measure in fresh Tris; consider desalting.'],
  ['Stock volume for intermediate < 2 µL', 'Stock too concentrated for a small intermediate', 'Pre-dilute 1 + 9 or prepare a larger intermediate.'],
  ['Labelling clearly > 1.3', 'Free dye, wrong ε494, pH', 'Check the pH; ask the supplier for the HPLC trace; test by the verification plate.'],
  ['Labelling < 0.6', 'Mostly unlabelled strands or degraded dye', 'Use the FAM basis; if signal is too low, order a new batch.'],
], { firstFill: true, size: 17 }));

B.push(H1('10. Record sheet (print and fill in)'));
B.push(table([1500, 1100, 1100, 1100, 1100, 1100, 1100, 1538], ['Aptamer / tube / reading', 'A230', 'A260', 'A280', 'A340', 'A494', 'Dilution factor', 'Date, initials, NanoDrop mode (10 mm?)'],
  Array.from({ length: 12 }, () => ['', '', '', '', '', '', '', '']), { size: 17 }));
B.push(gap(80));
B.push(box('Assumptions and open points', [
  'ε_{494} = 75,000 and ε_{260,FAM} = 20,960 M^{−1}cm^{−1} are typical supplier values for 6-FAM at pH 9; replace them if your data sheets say otherwise (cells in the calculator, sheet Constants).',
  'The path-length setting of your NanoDrop has not been confirmed (your earlier readings were shown in “mm”). Check once: measure the same diluted sample with “Normalize to 10 mm” on and off; the two A260 values differ by a factor of 10. Use the 10 mm value in all calculations.',
  'Beier and SMV25 supplier data sheets were not available; the ε_{260} comes from the sequence. Please type the data-sheet value into the calculator when you have it.',
  'Binding-buffer names (“D”, “D–F”) follow my earlier messages for Buf-2. For the other aptamers use their own buffer with and without BSA/Tween.',
  'The 5 nM final concentration and the 40 wells per aptamer are defaults; both can be changed in the calculator.'], 'C9A227', 'FFF8E1'));

const hdr = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run('NanoDrop and FAM-based dilution of FAM-aptamers', { size: 16, color: GREY })] })] });
const ftr = new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: CW }], children: [
  run('Version 1.0, 9 Dec 2026', { size: 16, color: GREY }), run('\tPage ', { size: 16, color: GREY }),
  new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GREY })] })] });
const numCfg = ref => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } }, run: { font: FONT, bold: true, color: DARK } } }] });
const doc = new Document({
  creator: 'FP assay', title: 'NanoDrop and FAM-based dilution of FAM-aptamers',
  styles: { default: { document: { run: { font: FONT, size: 21 } } }, paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { size: 40, bold: true, font: FONT, color: DARK }, paragraph: { spacing: { after: 80 } } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { size: 29, bold: true, font: FONT, color: DARK }, paragraph: { spacing: { before: 300, after: 120 }, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { size: 24, bold: true, font: FONT, color: GREY }, paragraph: { spacing: { before: 200, after: 90 }, outlineLevel: 1 } }] },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    numCfg('stepsA'), numCfg('stepsB'), numCfg('stepsC'), numCfg('stepsD'), numCfg('stepsE')] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } }, headers: { default: hdr }, footers: { default: ftr }, children: B }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log('written', process.argv[2]); });
