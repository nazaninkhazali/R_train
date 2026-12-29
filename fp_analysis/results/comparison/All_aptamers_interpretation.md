# All aptamers: 20 nM series with the 70 ug/mL wells on one sheet each, plus Buf-2 at 5 nM

Source: `All_aptamers_template.xlsx` (seven 20 nM aptamer sheets, an eighth sheet for Buf-2 at 5 nM, Start here, Compare). Each sheet holds the aptamer's own
series plate (14 to 16 Dec, run 1) and the 70 ug/mL wells of the 18 Dec plate copied in as run 2. All at 20 nM aptamer,
G 1.052, matched blanks, 217.2 mP reference window (taken from Buf-2). One curve is fitted per aptamer through all amounts.

## How the two days were combined

The free aptamer does not read the same on every day. Free-aptamer mP, series day vs 18 Dec:

| Aptamer | Series day | 18 Dec | Difference |
|---|---|---|---|
| Buf-2 | 42.1 | 51.2 | **+9.1** |
| M6-2 variable | 39.6 | 51.9 | **+12.3** |
| SMV25 full / variable, M6-2 full, AP4-11, AP17-4 | | | -1.7 to 0 |

So every VLP amount is measured against the free aptamer of **its own day** (and blanked with its own day's blank wells),
then the curve is fitted through all amounts. Measuring the 70 ug/mL wells against the series-day free aptamer instead would have given
M6-2 variable +22.6 mP rather than +10.9, and Buf-2 +193.9 rather than +184.8: partly a day-to-day offset, not binding.
The 28 ug/mL and lower results are unchanged from the earlier analysis (the 84 series shifts still equal the R pipeline to 0.000 mP);
the 70 ug/mL shifts are within 0.5 mP of the earlier separate 18 Dec sheets.

## Result

| Aptamer | Shift at 28 (mP) | Shift at 70 (mP) | % bound at 70 | p at 70 | Floor (mP) | Template verdict at 70 |
|---|---|---|---|---|---|---|
| Buf-2 | +128.7 | **+184.8** (+167.6 at 56) | 85 % | 0.0001 | 11.3 | **Binds** |
| SMV25 full | +49.6 | **+110.0** | 51 % | 0.006 | 10.0 | **Binds**, still rising |
| M6-2 full | +26.4 | **+48.1** | 22 % | 0.0006 | 6.1 | **Binds**, weaker |
| SMV25 variable | +8.7 | **+19.1** | 9 % | 0.010 | 7.3 | **Weak**: appears only at 70 |
| AP4-11 | +3.4 | +12.3 | 6 % | 0.042 | 3.8 | Weak, **borderline**: one p<0.05 among 13 amounts |
| M6-2 variable | +17.0 | +10.9 | 5 % | 0.089 | 8.2 | No binding detected |
| AP17-4 | -3.3 | +6.6 | 3 % | 0.27 | 7.4 | No binding detected |

## Reading it

1. **Ranking: Buf-2 >> SMV25 full > M6-2 full > SMV25 variable > AP4-11 > M6-2 variable ~ AP17-4.** It is the same at 28 and at 70 ug/mL.
   Between 28 and 70 ug/mL the shift keeps rising for the three binders (Buf-2 +44 %, SMV25 full +122 %, M6-2 full +82 %): none has plateaued.
2. **K_d.** The template quotes a K_d only where the top two amounts agree, which none do, so Start here and Compare show
   "not pinned down" for all seven. The sheets do hold fitted estimates: Buf-2 at 20 nM gives about 36 ug/mL (95 % 28 to 45)
   with a fitted window of 276 mP, above the 217 mP reference, and the curve is still climbing at 70. Treat that as an estimate,
   not a measurement. It also sits far from the 2.84 ug/mL (1.84 to 4.38) of the 5 nM plate, which is a separate experiment.
3. **% bound is a rank, not a measurement.** Every aptamer uses Buf-2's 217 mP window. Buf-2 at 70 ug/mL (236 mP absolute) is
   already above it.
4. **Full length beats variable region for both SMV25 and M6-2**, at both VLP amounts.
5. **AP4-11 is the one call that moved on merging**: its 70 ug/mL shift is the same (12.3 mP), but the detection floor is now the
   median replicate SD of its own sheet (3.8 mP) instead of the 18 Dec plate (13.2 mP), so the template calls it weak. One
   p-value of 0.04 out of 13 amounts is what chance alone gives about half the time; do not quote AP4-11 as a binder.

## Does any aptamer reach a plateau?

Charts are in real mP (Compare has a switch for the shift view). A dash-dot line at the fitted maximum is drawn only where the
two highest VLP amounts agree within 5 %; otherwise the sheet says how far up its own curve the top amount sits.

| Dataset | Top amount | Share of fitted maximum there | Status |
|---|---|---|---|
| Buf-2, 5 nM (16 Nov, eighth sheet) | 28 ug/mL | 91 % | **plateau reached** (shift 180 at 14, 178 at 28; fitted maximum 269 mP; K_d 2.84, 1.84 to 4.38) |
| Buf-2, 20 nM | 70 ug/mL | 66 % | not reached; the fitted curve needs roughly 320 ug/mL for 90 % |
| M6-2 full, 20 nM | 70 ug/mL | 62 % | not reached; roughly 380 ug/mL for 90 % |
| SMV25 full, 20 nM | 70 ug/mL | 27 % | not reached; K_d range runs off the scan, so the data do not say where it flattens |
| SMV25 variable, AP4-11 | 70 ug/mL | 27 % | not reached, same reason (weak shifts) |
| M6-2 variable, AP17-4 | 70 ug/mL | - | no binding detected, so nothing to plateau |

The percentages come from the fitted curve, so for the 20 nM datasets they are model-dependent estimates (the window is
assumed, the plateau is not measured). Only Buf-2 at 5 nM has a measured plateau. The 5 nM plate ends at 28 ug/mL and the 20 nM runs at 70 ug/mL, and the two are different aptamer concentrations, so the 5 nM plateau says nothing about where the 20 nM curves will flatten. To see a plateau for the other aptamers, either lower the aptamer concentration (5 nM, as for
Buf-2) or push VLP into the hundreds of ug/mL.

## What this does not show

- It does not show that AP4-11, AP17-4 or M6-2 variable cannot bind: only that no shift above the noise appears up to
  70 ug/mL at 20 nM aptamer in this buffer.
- It does not rank affinities: apart from Buf-2 at 5 nM, no aptamer has a K_d measured from a plateau here.
- The 70 ug/mL wells come from one plate per aptamer (and 56 ug/mL for Buf-2). Day-to-day variation is handled for the free aptamer
  only; there is no replicate of the 70 ug/mL result on another day.
- Recalculated in LibreOffice and checked by reading the file's XML; not opened in Excel.
