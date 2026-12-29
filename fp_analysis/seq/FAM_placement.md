# Where to put the FAM, and how far to trust the computational tools

Two questions: how do you choose the label position for an FP assay, and what can software
tell you? Short answer: software can rule out bad positions, and it cannot pick the best
one. The window has to be measured. This note sets out why, using this project's own
numbers, and then grades each tool.

Run `python3 -I seq/label_sites.py` for the per-aptamer triage.

## 1. Why the position matters, in our numbers

FP measures how fast the **fluorophore** tumbles, not how fast the aptamer tumbles. Those
are different things when the dye hangs off a flexible linker.

Perrin's equation ties them together. With FAM's excited-state lifetime t = 4 ns and
fluorescein's limiting anisotropy r0 = 0.4, a probe with rotational correlation time
theta reads:

| theta | mP |
|---|---|
| 0.3 ns | 41 |
| 0.5 ns | 65 |
| 1 ns | 115 |
| 5 ns (a 40-mer tumbling as one rigid body) | 300 |
| infinite (dye cannot move at all) | 500 |

Our measured free-aptamer values, all 5'-FAM at 20 nM:

| Aptamer | Free mP | Implied local theta | |
|---|---|---|---|
| Buf-2 | 42.1 | 0.31 ns | local motion ~16x faster than the whole molecule |
| AP17-4 | 58.7 | 0.44 ns | ~11x |
| SMV25 full | 75.6 | 0.59 ns | ~8x |
| Beier (pH 7.6) | 95.0 | 0.78 ns | ~6x |

A folded 40-mer with a rigidly attached dye should read about 300 mP. We read 40-95. **The
FAM is spinning on its linker, largely decoupled from the DNA.** That is not a fault in our
assay; it is the normal behaviour of a terminal dye, and it matches the published figure
that only about 15 % of linker-attached fluorescein rotates together with the DNA's global
motion ([Frontiers in Chemistry 2020](https://www.frontiersin.org/journals/chemistry/articles/10.3389/fchem.2020.00112/full)).

Now the part that decides the window. A GII.4 VLP is roughly 10 MDa. Once the aptamer is
bound, global tumbling stops contributing entirely, so the bound mP is set **only** by
whatever local motion the dye has left. Buf-2 bound reaches 236 mP, i.e. theta ~3 ns: the
label is much more restricted on the VLP than free, but still moving.

So the window is not a property of the affinity alone. It is:

> window = (how restricted the dye is when bound) - (how restricted it is when free)

and both terms are set by where the dye sits and what it touches. **This is why label
position matters, and it is also why no sequence-based calculation can predict the
window** - it depends on contacts with the VLP surface that we do not know.

## 2. What to decide, in order

**a. Do not label into the binding site.** This is the one that can cost you the whole
experiment, and no predictor will tell you where the site is (see AF3 below). Use
truncation data. Our own full-length-versus-variable-region result is the local evidence:
for both SMV25 and M6-2 the variable region alone binds far more weakly than the full
construct, so the flanking regions are not inert and are not automatically safe ground.

**b. Watch the guanines next to the dye.** Fluorescein is quenched by guanine through
photoinduced electron transfer, and the effect is sequence-dependent and well characterised
([NAR 2022](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8982050/)). Worse, a dye resting on
a G is not a passive reporter: in a thrombin-aptamer study the dye-guanine contact was
itself the source of the anisotropy change, and the signal **fell** on binding because the
contact was disrupted ([Anal. Chem. 2012](https://pubs.acs.org/doi/10.1021/ac3004133)).
Our ends are G-rich: Buf-2 is `G`AAATT at the 5' end and ...GCGAT`G` at the 3'; AP17-4 is
`GG`AACA and GTCGT`G`. Only SMV25 and AP4-2 have a clean 5' end.

This is a risk flag, not a veto. Buf-2 carries a G directly under its 5' FAM and still gives
the largest shift we have measured (185 mP). Treat a flag as: check that construct's
brightness, and test the other end too.

**c. Keep out of the folded core.** Buf-2's G-quadruplex runs from position 7 to 26, so its
6-nt 5' tail is outside the core and the label is unlikely to be disturbing the fold.

**d. Use the shortest linker on offer.** A longer linker gives the dye more freedom, which
lowers the free mP a little and the bound mP a lot. Reviews of anisotropy aptasensors make
the same recommendation: label at a terminus with minimal linker length to limit the dye's
mobility in the bound state.

**e. Test both ends.** Every published comparison that looked found the two ends behaved
differently, and some aptamers give a usable signal from one position only. If neither
terminus works, an internal FAM-dT restricts the dye far more - bigger potential window,
higher risk to the fold.

## 3. The tools, and how far to trust them

| Tool | What it actually answers | Trust | The catch |
|---|---|---|---|
| **ViennaRNA, mfold/UNAFold, NUPACK, RNAstructure** (nearest-neighbour DNA parameters) | Which bases pair | Moderate for ordinary hairpins | **Cannot represent a G-quadruplex or an i-motif at all.** Our `fold_dna.py` output for Buf-2 is therefore meaningless - it reports a hairpin for a sequence that CD says is a G4. Use base-pair probabilities, not the single MFE structure. No K+ specificity. Says nothing about the dye. |
| **G4Hunter, QGRS Mapper, pqsfinder** | Whether a G-quadruplex is likely | Good - the best-validated tool here | Our Buf-2 call (G4Hunter 1.40) reproduces the published CD spectrum of [Schilling-Loeffler et al. 2021](https://doi.org/10.3390/ijms22168868); that agreement is the validation. But it gives propensity only - not the topology, not which end is left free. |
| **AlphaFold 3, Boltz, Chai-1** | The 3D fold, and complexes | Mixed, and better than its reputation on secondary structure | On a 36-structure ssDNA set AF3 got the secondary structure exactly right in ~78 % of cases, but only ~38 % of 149 ssDNAs reached GDT = 1 in 3D ([bioRxiv 2025](https://www.biorxiv.org/content/10.1101/2025.09.10.675391v1.full)). Parallel G4s come out right **only if you supply enough K+ ions**. Aptamers absent from the PDB are much less confident. Critically, on protein-aptamer complexes the models cannot distinguish a native pair from a mismatched one ([Brief. Bioinform. 2026](https://academic.oup.com/bib/article/27/3/bbag206/8666819)) - **so do not use it to locate the epitope**, which is exactly what you would want it for. |
| **Molecular dynamics** (AMBER OL15/bsc1 + GAFF dye parameters) | The local motion of the dye - the actual observable | Low to moderate, and expensive | The only method that models the right physical quantity. But ssDNA force fields over-stabilise, FAM linker parameters are non-standard and must be built by hand, and published dye-DNA runs have been as short as 140 ps - orders of magnitude too short for a converged order parameter. At best it ranks 5' against 3'. It will not give you an mP. |
| **Perrin / Weber calculation** | The ceiling, and whether your numbers make physical sense | High | Three parameters, all known. This is what section 1 is. It tells you how much room is left; it does not tell you where to put the dye. |
| **Accessible-volume / ideal-chain linker models** (from the FRET field) | How far the dye roams on its linker | Moderate, for the purpose they were built for | Calibrated for FRET distance distributions, not anisotropy. Gives intuition about linker freedom, not a window. |
| **Anything that predicts the FP window** | - | **Does not exist** | No published tool predicts the anisotropy change on binding from sequence. |

## 4. The experiment that settles it

One plate, one aptamer. Buf-2 is the construct to use: it is the only one with a measured
plateau, so you can read a real window rather than a lower bound.

- Order **5'-FAM Buf-2** and **3'-FAM Buf-2**, same linker chemistry, same supplier, same
  synthesis scale.
- Each at 20 nM, in triplicate: free aptamer, and at one saturating VLP amount (70 ug/mL),
  plus the matching VLP-only and buffer blanks.
- Read three things per construct: **free mP** (how decoupled the dye is), **total intensity**
  (G-quenching - the 3'-FAM sits on a G, so expect it to be dimmer if PET is operating), and
  the **shift**.
- Both constructs go on the same plate, same day, same gain. Cross-plate intensity
  comparisons are not valid here (see below).

That is 24 wells. It answers the question directly, which no amount of computation will.

If you want a second round: a Buf-2 with an internal FAM-dT in the 3' tail, outside the G4
core, would test whether tighter coupling buys a bigger window.

## 5. Limits of what is written above

- **Four of our constructs have no sequence in this repo** - AP4-11, M6-2 full, M6-2 variable
  and SMV25 variable. The triage script covers the five we do have and names the gap. The
  `AP4-2` sequence in `motif_scan.py` may not be the AP4-11 that was actually ordered.
- **Brightness cannot be compared between our aptamers** as the data stand, because the
  plates ran at different detector gains (178, 167, 157). The G-quenching argument above is
  taken from the literature and from the sequences, not from our intensities. A within-plate
  comparison, as in section 4, is valid.
- **The 300 mP figure for a rigid 40-mer** assumes a compact fold and a spherical
  approximation. An extended or elongated conformer tumbles more slowly, so the true figure
  is a range, roughly 280-310 mP. It does not change the conclusion, which rests on a gap of
  nearly an order of magnitude.
- **Beier's free mP** is quoted as 95 mP, the pH 7.6 end of the 95-131 mP range the report
  gives across conditions. It comes from the 1 December plate and is not in the
  all-aptamer workbook; it was measured on a different day from the rest.
