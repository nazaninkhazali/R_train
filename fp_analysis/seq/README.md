# Aptamer sequence analysis

Structural scans used to test hypotheses about why some aptamers bind norovirus
VLPs in solution (FP) and others do not.

## Scripts

- `motif_scan.py` — scans each aptamer for canonical intramolecular **i-motif**
  (4 x C-tract of >=3 C, loops 1-7 nt) and **G-quadruplex** (4 x G-tract of >=3 G)
  signatures, plus a G4Hunter score (Bedrat, Lacroix & Mergny, NAR 2016).
- `label_sites.py` — triages the 5' and 3' end of each aptamer as a FAM attachment
  site (G-quenching risk, overlap with the folded core, predicted terminal pairing)
  and converts the measured free mP into a local correlation time. Companion note:
  `FAM_placement.md`.
- `fold_dna.py` — folds each sequence with ViennaRNA using the DNA Mathews2004
  parameters at 25 and 37 C, and reports whether the 5' base (where the FAM sits)
  is paired. Its result for Buf-2 is meaningless - nearest-neighbour folding cannot
  represent a G-quadruplex. See the trust table in `FAM_placement.md`.

All three are standalone: `python3 -I motif_scan.py`, `python3 -I fold_dna.py`,
`python3 -I label_sites.py`.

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
- **5' tether length does NOT track the free mP.** An earlier version of this file
  claimed it did, on the strength of two aptamers (Buf-2, 6-nt tail, free mP ~52;
  Beier, ~2 nt, ~95). With all four aptamers that have both a sequence here and a
  measured free mP, the correlation is r = -0.24 - and it flips to r = +0.34 if the
  tether is taken from the ViennaRNA MFE fold instead of from the G4 core. A claim
  whose sign depends on which definition you pick, over four points, is not a finding.
  What the free mP does say is that the dye is spinning on its linker in every
  construct; see `FAM_placement.md`.
- The further rise at pH 6 (~148 mP) together with ~2x more quenching than FAM's
  pKa alone predicts is better explained by **protonated FAM stacking on the DNA**
  than by any change in the DNA fold.

Sequences are taken from the primary papers; see the project notes for sources.
