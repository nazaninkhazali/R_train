# Aptamer sequence analysis

Structural scans used to test hypotheses about why some aptamers bind norovirus
VLPs in solution (FP) and others do not.

## Scripts

- `motif_scan.py` — scans each aptamer for canonical intramolecular **i-motif**
  (4 x C-tract of >=3 C, loops 1-7 nt) and **G-quadruplex** (4 x G-tract of >=3 G)
  signatures, plus a G4Hunter score (Bedrat, Lacroix & Mergny, NAR 2016).
- `fold_dna.py` — folds each sequence with ViennaRNA using the DNA Mathews2004
  parameters at 25 and 37 C, and reports whether the 5' base (where the FAM sits)
  is paired.

Both are standalone: `python3 -I motif_scan.py`, `python3 -I fold_dna.py`.

## Findings so far

- **Buf-2 is a canonical G-quadruplex** (4 x GGG, 2-3 nt loops, G4Hunter 1.40).
  This reproduces the CD result of Schilling-Loeffler et al. 2021
  (doi:10.3390/ijms22168868), who found Buf-2 alone gave a parallel/antiparallel
  G-quadruplex hybrid spectrum while the other aptamers were B-DNA. The scan
  agreeing with the published experiment is the validation for the rest.
- **Beier cannot form an intramolecular i-motif**: it has only one C-tract of
  >=3 C (CCCC at position 28), where four are required. This rejects the
  hypothesis that its high free mP at pH 6 comes from an i-motif fold.
  It could form a weaker two-tetrad G4 (GGG-N1-GG-N2-GG-N3-GGGG), which would be
  K+ dependent but pH independent.
- **5' tether length tracks the free mP.** Buf-2's G4 core starts at position 7,
  leaving a 6-nt flexible 5' tail, and its free mP is ~52. Beier's hairpin closes
  at positions 3-4, leaving ~2 nt of tether, and its free mP is ~94 at pH 7.6.
- The further rise at pH 6 (~148 mP) together with ~2x more quenching than FAM's
  pKa alone predicts is better explained by **protonated FAM stacking on the DNA**
  than by any change in the DNA fold.

Sequences are taken from the primary papers; see the project notes for sources.
