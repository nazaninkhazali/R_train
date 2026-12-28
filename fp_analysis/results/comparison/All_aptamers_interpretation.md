# All aptamers, 20 nM, GII.4 VLP: 0.2 to 28 ug/mL series plus 70 ug/mL plates

Source: `All_aptamers_template.xlsx` (nine plate sheets, Start here and Compare). Seven plates are the full series
(14 to 16 Dec, 0.2 to 28 ug/mL); two are the 18 Dec plates at 70 ug/mL. All at 20 nM aptamer, G 1.052, matched blanks,
217.2 mP reference window (taken from Buf-2). The 20 nM series shifts equal the R pipeline output at all 84 points
(0.000 mP). The 70 ug/mL shifts are within 2 mP of the R results (SMV25 full 110.0 vs 110.4, SMV25 variable 19.3 vs 19.4,
M6-2 full 48.1 vs 48.0, M6-2 variable 10.3 vs 10.6, AP4-11 12.3 vs 12.7, AP17-4 6.8 vs 7.6, Buf-2 at 56 and 70
167.6 vs 169.3 and 184.8 vs 186.6), because the template blanks the aptamer-alone wells with the aptamer-buffer wells and
the R script used the VLP-buffer wells.

| Aptamer | Shift at 28 ug/mL (mP) | Shift at 70 ug/mL (mP) | % bound at 70 | Floor at 70 (mP) | Verdict |
|---|---|---|---|---|---|
| Buf-2 | +128.7 | **+184.8** (+167.6 at 56) | 85 % | 13.2 | **Binds**, clear dose-response |
| SMV25 full | +49.6 | **+110.0** | 51 % | 8.4 | **Binds**, still rising at 70 |
| M6-2 full | +26.4 | **+48.1** | 22 % | 8.4 | **Binds, weakly** |
| SMV25 variable | +8.7 | **+19.3** | 9 % | 8.4 | **Weak**: appears only at 70 (p 0.01); not seen at 28 |
| M6-2 variable | +17.0 | +10.3 | 5 % | 8.4 | No binding detected (p 0.10); shift is not larger at 70 than at 28 |
| AP4-11 | +3.4 | +12.3 | 6 % | 13.2 | **Borderline**: p 0.04 but below this plate's floor |
| AP17-4 | -3.3 | +6.8 | 3 % | 13.2 | No binding detected (p 0.25) |

The two columns come from different plates on different days (gain 154 to 172), so compare shifts, not raw mP.

## Reading it

1. **Ranking is the same at both amounts: Buf-2 >> SMV25 full > M6-2 full > SMV25 variable, M6-2 variable > AP4-11, AP17-4.**
   Going from 28 to 70 ug/mL raises the shift of the three binders (Buf-2 +44 %, SMV25 full +122 %, M6-2 full +82 %),
   so none has plateaued. SMV25 full at 51 % of the window is the one that would most reward a higher VLP amount.
2. **What 70 ug/mL changes.** SMV25 variable moves from undetected to weak. M6-2 variable does not (its 28 ug/mL shift was
   larger than its 70 ug/mL shift, which looks like noise, not binding). AP4-11 stays at the edge of detection; a shift of
   12 mP against a 13 mP floor should not be called binding.
3. **K_d.** Nothing here has a plateau, so the template gives no K_d for any of them (Start here shows "not pinned down" for
   the series and blank for the single-amount plates). Buf-2's K_d of 2.84 ug/mL (95 % 1.84 to 4.38) comes from the
   separate 5 nM plate. The 70 ug/mL plates have one amount per aptamer (two for Buf-2), too few to fit.
4. **% bound is a rank, not a measurement.** Every aptamer uses Buf-2's 217 mP window, and another aptamer's true window
   may be smaller or larger. Buf-2 at 70 ug/mL (236 mP absolute) sits above that window, which is a reminder that the
   window itself is an assumption.
5. **Full length beats variable region for both SMV25 and M6-2.** At 70 ug/mL the full and variable constructs share one
   plate and one blank, and the same order holds in the separate 28 ug/mL plates. It is a statement about these two
   constructs, not about why.
6. **Brightness is not a binding signature.** At 28 ug/mL total intensity is 70 to 84 % of the free aptamer for every
   aptamer, including AP4-11 and AP17-4.

## What this does not show

- It does not show that AP4-11, AP17-4 or M6-2 variable cannot bind: only that no shift above the noise appears up to
  70 ug/mL at 20 nM aptamer in this buffer.
- It does not rank affinities. Only Buf-2 has a measured K_d, and it is at a different aptamer concentration (5 nM).
- Recalculated in LibreOffice and checked by reading the file's XML; not opened in Excel.
