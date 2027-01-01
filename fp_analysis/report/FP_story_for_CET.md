# Measuring aptamer binding to norovirus VLPs by fluorescence polarisation

A short account of the method and what it has shown so far.

## The problem

We have seven candidate DNA aptamer constructs said to bind norovirus GII.4. An eighth, Beier,
was run separately under different conditions and has a section of its own below. We need to know which of them actually bind the
virus-like particle in solution, and how tightly. Surface methods immobilise the particle,
which can create binding that does not exist in solution and hide binding that does. We wanted
to watch the aptamer and the VLP meet while both are free in buffer.

## How fluorescence polarisation works

Each aptamer carries a fluorescein (FAM) tag on its 5' end. We illuminate the well with
polarised light and measure the emitted light through two filters: one parallel to the
excitation, one perpendicular. The ratio of the two tells us how much the molecule rotated
during the few nanoseconds between absorbing and re-emitting a photon.

A free aptamer tumbles quickly and scrambles the polarisation, so the two channels read almost
the same and the reading is low. Bound to a VLP, it is part of a particle ten million times
heavier that barely moves on that timescale, so the light stays polarised and the reading
rises. The quantity we report is

> mP = 1000 x (G x I-parallel - I-perpendicular) / (G x I-parallel + I-perpendicular)

where G is an instrument correction measured from a free fluorescein standard (G = 1.052 on
these plates). **Nothing is washed away and nothing is immobilised.** The number simply reports
how freely the labelled aptamer is moving, so a rise in mP is direct evidence of a complex
forming in solution.

## How a plate is run

The aptamer is held at a fixed concentration and the VLP is titrated across it: thirteen
amounts from 0.2 to 70 µg/mL, read in triplicate. One µg/mL of VLP is about 17 nM of its VP1
coat protein.

Three controls run on every plate, and they matter:

- **VLP-only wells at every VLP amount.** VLPs scatter light, and the scatter grows with
  concentration. Each sample well is corrected against a blank at its own VLP amount, not a
  single pooled blank, so the rise we report is binding, not scatter.
- **Free aptamer wells.** Every shift is measured against the free aptamer read on the same
  plate, on the same day.
- **Fluorescein and buffer wells**, to check the instrument and the blanks.

The analysis is deliberately conservative: a shift counts as real only if it clears a detection
floor of twice the median scatter between replicates on that plate, *and* survives a Welch
t-test. Either alone would be too easy to pass.

## What we found

Seven aptamers at 20 nM, each titrated to 70 µg/mL of VLP:

| Aptamer | Shift at 70 µg/mL | p | Verdict |
|---|---|---|---|
| Buf-2 | +184.8 mP | 0.0001 | binds |
| SMV25 full length | +110.0 mP | 0.0055 | binds |
| M6-2 full length | +48.1 mP | 0.0006 | binds |
| SMV25 variable region | +19.1 mP | 0.0104 | weak |
| AP4-11 | +12.3 mP | 0.0418 | weak, borderline |
| M6-2 variable region | +10.9 mP | 0.0888 | no binding detected |
| AP17-4 | +6.6 mP | 0.2655 | no binding detected |

Three results stand out.

**Buf-2 is clearly the best binder.** It gives a shift of 185 mP, sixteen times the detection
floor of its plate, and it clears that floor at eleven of its fourteen VLP amounts. It is also
the only construct we have driven to saturation: on a separate plate at 5 nM aptamer the curve
genuinely flattens between 14 and 28 µg/mL, giving a dissociation constant of **2.8 µg/mL (95 %
confidence 1.8–4.4)**.

**The full-length constructs beat their variable regions.** For both SMV25 and M6-2 the
variable region alone binds far more weakly than the full-length sequence. The flanking
constant regions are therefore not inert spacers; they are part of what makes these aptamers
work. That is worth knowing before anyone truncates them for a sensor.

**Two aptamers show nothing.** AP17-4 and the M6-2 variable region give shifts below their
detection floors. AP4-11 is the awkward case: it clears its floor at two of thirteen VLP
amounts and shows no trend across the titration, which is close to what chance alone produces.
We record it as weak but would not present it as a binder.

## Beier: the informative negative

Beier carries the tightest reported affinity of any aptamer in this panel, and in our hands it
produces no measurable shift. We tested it at 20 nM against 5.5 µg/mL of VLP at four pH values:

| pH | Free aptamer (mP) | Shift (mP) | p |
|---|---|---|---|
| 6.0 | 130.8 | −10.2 ± 9.9 | 0.37 |
| 6.5 | 117.6 | +16.2 ± 7.1 | 0.11 |
| 7.0 | 101.9 | +6.3 ± 10.8 | 0.59 |
| 7.5 | 108.6 | −0.3 ± 5.5 | 0.95 |

**This is not yet a firm negative, and I would not present it as one.** Every other aptamer was
judged at 70 µg/mL of VLP. Beier has only ever been run at 5.5 µg/mL, and at that concentration
even Buf-2 — our best binder — shifts just +37 mP. A weak binder would be invisible there
whatever the pH. The honest statement is that Beier has not yet been tested at a concentration
where a negative result would mean anything.

Two features are worth noting in their own right. Its free polarisation is anomalously high,
95–131 mP against 42–75 mP for every other construct of similar length, so something is
restricting its label — and a restricted label raises the baseline and compresses the window
that any binding signal has to work in. Separately, its FAM brightness falls steeply below pH
7, retaining only 16 % of the pH 7.5 signal at pH 6, which makes the two low-pH rows the least
reliable of the four.

If the negative does hold at 70 µg/mL, the most likely explanation is the assay format. The
reported affinities come from surface-based assays, where immobilised target permits avidity
effects that solution-phase FP deliberately excludes. An aptamer that performs well on a plate
surface need not bind a freely diffusing particle. That would be a result worth reporting in
itself, but we cannot claim it yet.

## What we can and cannot claim

I want to be plain about the limits, because they bear directly on how the numbers should be
read.

**Only one curve reaches a plateau.** At 20 nM aptamer, none of the seven saturates by 70 µg/mL
— Buf-2 is at roughly two-thirds of its projected maximum there and would need several hundred
µg/mL to flatten. Without a plateau the binding model has a free parameter it cannot pin down,
so **we quote no dissociation constant for any of the 20 nM datasets.** The one K_d above comes
from the 5 nM Buf-2 plate, which does plateau. The analysis workbook marks every curve as
plateau reached or not reached and withholds K_d accordingly, rather than reporting a number
the data do not support.

**A negative result is not proof of no binding.** It means no shift above the noise at up to 70
µg/mL of VLP, at 20 nM aptamer, in this buffer.

**The label limits the signal.** Putting our measured values through the Perrin equation shows
the FAM tag is spinning on its linker roughly ten times faster than the aptamer itself tumbles.
That caps how large a shift any of these constructs can give, and it is a property of where the
dye sits rather than of the binding. It explains why the weak binders give small numbers, and
it means the assay window could probably be improved.

Each result also rests on a single plate per aptamer at the top VLP amount; replicates on other
days are still to come.

## Next steps

1. Push Buf-2 and SMV25 beyond 70 µg/mL, or drop the aptamer concentration, to reach a plateau
   and measure real affinities for the 20 nM series.
2. Beier at 20 nM with 70 µg/mL of VLP, on the same plate as a Buf-2 positive control. This is
   what turns the Beier result from suggestive into firm, in either direction.
3. Compare 5'-FAM against 3'-FAM on Buf-2 — a single 24-well plate — to test whether the label
   position is costing us assay window.
4. Repeat the 70 µg/mL points on a second day.
5. A nuclease digest of the free aptamers, to confirm that the baseline readings behave as
   labelled DNA should.

All plates are analysed in one Excel workbook that recalculates from the raw instrument export,
so every number above can be traced back to the wells it came from.
