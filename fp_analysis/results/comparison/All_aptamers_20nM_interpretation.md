# All aptamers, 20 nM, 0.2 to 28 ug/mL GII.4 VLP: what the template says

Source: `All_aptamers_20nM_template.xlsx` (one sheet per plate, Start here and Compare). Seven plates, 14 to 16 Dec 2026,
all at 20 nM aptamer, G 1.052, matched blanks, 217.2 mP reference window (taken from Buf-2). The shifts equal the R pipeline
output at every one of the 84 points (difference 0.000 mP), so the two routes agree.

| Aptamer | Shift at 28 ug/mL (mP) | % bound at 28 (of 217 mP) | Detection floor (mP) | VLP amounts above floor | Verdict |
|---|---|---|---|---|---|
| Buf-2 | +128.7 | 59 % | 10.5 | 9 of 12 | **Binds**, clear dose-response |
| SMV25 full | +49.6 | 23 % | 9.3 | 3 of 12 | **Binds**, weaker; only 28 and 14 ug/mL are convincing |
| M6-2 full | +26.4 | 12 % | 6.1 | 3 of 12 | **Binds, weakly** (28 and 14 ug/mL clear, 7 ug/mL marginal) |
| M6-2 variable | +17.0 | 8 % | 8.7 | 7 of 12 | **Unclear**: shifts of 12 to 19 mP but not monotonic, 1 of 12 significant |
| SMV25 variable | +8.7 | 4 % | 7.2 | 1 of 12 | No binding detected |
| AP4-11 | +3.4 | 2 % | 3.9 | 1 of 12 | No binding detected |
| AP17-4 | -3.3 | -2 % | 6.9 | 0 of 12 | No binding detected |

## Reading it

1. **Ranking by shift at the top VLP amount: Buf-2 >> SMV25 full > M6-2 full > M6-2 variable > SMV25 variable > AP4-11 ~ AP17-4.**
   The full-length constructs bind and their variable regions alone do not (SMV25) or not convincingly (M6-2).
2. **K_d.** None of the seven curves reaches a plateau by 28 ug/mL. The template therefore withholds K_d everywhere
   ("not pinned down"), and no K_d should be quoted from this file. Buf-2's K_d of 2.84 ug/mL (95 % 1.84 to 4.38) comes
   from the separate 5 nM plate, not from this one. At 20 nM Buf-2 reaches only 59 % of the reference window at 28 ug/mL.
3. **% bound is a rank, not a measurement.** All seven use Buf-2's 217 mP window. Another aptamer's true window may be
   smaller or larger, so its % bound can be off by a factor.
4. **Shifts, not raw mP, are comparable across plates** because the gain differs (154 to 172) between plates.
5. **Brightness is not a binding signature.** Total intensity at 28 ug/mL is 70 to 84 % of the free aptamer for every
   aptamer, including the two non-binders, so the loss of light is something the VLP does to any sample
   (scattering or absorption), not evidence of binding.
6. **Highest amount tested here is 28 ug/mL.** The 70 ug/mL data (Buf-2, SMV25, M6-2) come from separate plates and are
   not in this file.

## What this does not show

- It does not show that AP4-11, AP17-4 or the SMV25 variable region cannot bind: only that no shift above the noise appears
  up to 28 ug/mL at 20 nM aptamer in this buffer.
- It cannot tell a weak binder from a non-binder where the shift is within about twice the floor (M6-2 variable).
- It was verified by recalculation in LibreOffice and by reading the file's XML, not in Excel.
