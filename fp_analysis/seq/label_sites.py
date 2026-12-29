#!/usr/bin/env python3
"""Triage the 5' and 3' ends of each aptamer as a FAM attachment site.

Run:  python3 -I seq/label_sites.py

What this does and does not do
------------------------------
It flags ends that are a BAD idea for two reasons that are well supported:
  * guanine next to the dye   - fluorescein is quenched by G through photoinduced
                                electron transfer, and a dye sitting on a G can itself
                                produce (or invert) the anisotropy change on binding.
                                A G carrying the dye counts for more than a G three
                                bases away, so it is flagged on its own;
  * the end lies in the folded core - labelling there risks the fold and the binding.
It also reports whether the terminal base is predicted to be paired. That one is NOT
scored, because its effect on the FP window runs both ways: a dye on a helix end is more
restricted, which raises the free mP (bad, less room) and the bound mP (good, more signal).
Which wins cannot be predicted - it has to be measured.

NOTHING here predicts the size of the FP window. See FAM_placement.md.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I drops the script dir
from motif_scan import canonical, g4hunter, tracts                # noqa: E402

# Sequences present in this repo, from the primary papers. See README.md for sources.
SEQS = {
    "Buf-2":  "GAAATTGGGTTCGGGTTTGGGTTGGGATTACTTAGCGATG",
    "Beier":  "GTCTGTAGTAGGGAGGATGGTCCGGGGCCCCGAGACGACGTTATCAGGC",
    "AP17-4": "GGAACACGACCCGTCTGTGGCCATCACAGTACAGCATCGTCGTG",
    "SMV25":  "CATCTGTGTGAAGACTATATGGCGCTCACATATTTCTTTC",
    "AP4-2":  "AACACGACAACCCTGTGACCAACGAACCACACCAAAGTGGGC",
}
NOT_IN_REPO = ["AP4-11", "M6-2 full", "M6-2 variable", "SMV25 variable"]

# Free aptamer mP measured in this project, all 5'-FAM, 20 nM unless noted.
# Source: results/comparison/All_aptamers_template.xlsx (free-aptamer row of each sheet).
FREE_MP = {"Buf-2": 42.1, "AP17-4": 58.7, "SMV25": 75.6, "Beier": 95.0}   # report gives 95-131 mP across conditions; 95 is the pH 7.6 end
BOUND_MP = {"Buf-2": 236.0}          # highest measured mP, Buf-2 at 70 ug/mL

TAU = 4.0        # FAM excited-state lifetime, ns
R0 = 0.4         # limiting anisotropy of fluorescein
NEAR = 3         # how many bases from the dye count as "next to it"


def mp_from_theta(theta):
    r = R0 / (1 + TAU / theta)
    return 1000 * 3 * r / (2 + r)


def theta_from_mp(mp):
    r = 2 * (mp / 1000) / (3 - (mp / 1000))
    return TAU / (R0 / r - 1)


def pair_prob(seq):
    """Probability that the first and the last base are paired, from the partition function."""
    try:
        import RNA
    except ImportError:
        return None, None, "ViennaRNA not installed"
    try:
        RNA.params_load_DNA_Mathews2004()
        src = "DNA Mathews2004"
    except Exception as exc:
        src = "default RNA parameters (DNA set unavailable: %s)" % exc
    md = RNA.md()
    md.temperature = 25.0
    fc = RNA.fold_compound(seq, md)
    _, mfe = fc.mfe()
    fc.exp_params_rescale(mfe)
    fc.pf()
    bpp = fc.bpp()
    n = len(seq)
    p5 = sum(bpp[1][j] for j in range(2, n + 1)) + sum(bpp[i][1] for i in range(1, 1))
    p3 = sum(bpp[i][n] for i in range(1, n)) + sum(bpp[n][j] for j in range(n + 1, n + 1))
    return p5, p3, src


def end_report(seq, g4span):
    """One dict per end: context, G count near the dye, whether it sits in the G4 core."""
    n = len(seq)
    out = {}
    for end, ctx, pos in (("5'", seq[:6], 1), ("3'", seq[-6:], n)):
        near = seq[:NEAR] if end == "5'" else seq[-NEAR:]
        in_core = bool(g4span) and (g4span[0] <= pos <= g4span[1])
        out[end] = {"context": ctx, "gnear": near.count("G"), "in_core": in_core,
                    "core": g4span, "first_is_g": near[0] == "G" if end == "5'" else near[-1] == "G"}
    return out


def main():
    print("FAM placement triage - which end to label")
    print("=" * 78)
    print("Sequences in this repo: " + ", ".join(SEQS))
    print("NOT analysed, sequence not in the repo: " + ", ".join(NOT_IN_REPO))
    print("AP4-2 below is the published AP4-2. Confirm whether the AP4-11 you ordered is")
    print("the same sequence before using any of its rows.")
    print()

    rows = []
    for name, seq in SEQS.items():
        seq = seq.upper()
        g4 = canonical(seq, "G")
        span = None
        if g4:
            start = seq.index(g4) + 1
            span = (start, start + len(g4) - 1)
        p5, p3, src = pair_prob(seq)
        rows.append((name, seq, end_report(seq, span), span, p5, p3))

    print("Ends, flagged on the two factors that are unambiguous")
    print("-" * 78)
    print("These are risk flags, not vetoes. Buf-2 carries a G directly under its 5' FAM and")
    print("is still the best construct in this project (shift 185 mP measured). Read a flag")
    print("as: check the brightness of that construct, and test the other end as well.")
    print()
    print(f"{'aptamer':8} {'end':4} {'context':12} {'G within %d' % NEAR:>11} "
          f"{'in folded core':>15}  flag")
    for name, seq, ends, span, p5, p3 in rows:
        for end in ("5'", "3'"):
            e = ends[end]
            bad = []
            if e["first_is_g"]:
                bad.append("the base carrying the dye is G")
            if e["gnear"] >= 2:
                bad.append("%d G within %d nt" % (e["gnear"], NEAR))
            elif e["gnear"] == 1 and not e["first_is_g"]:
                bad.append("1 G within %d nt" % NEAR)
            if e["in_core"]:
                bad.append("inside the predicted G4 core")
            verdict = ("do not label here" if e["in_core"]
                       else "quench risk" if (e["gnear"] >= 2 or e["first_is_g"])
                       else "clean")
            ctx = e["context"] if end == "5'" else e["context"]
            print(f"{name:8} {end:4} {ctx:12} {e['gnear']:>11} "
                  f"{('yes' if e['in_core'] else 'no'):>15}  {verdict}"
                  + ("  (" + "; ".join(bad) + ")" if bad else ""))
    print()

    print("Predicted pairing of the terminal base - reported, NOT scored")
    print("-" * 78)
    for name, seq, ends, span, p5, p3 in rows:
        if span:
            print(f"{name:8} suppressed: a G-quadruplex is predicted here ({seq[span[0]-1:span[1]]}, "
                  f"positions {span[0]}-{span[1]}).")
            print(f"{'':8} Nearest-neighbour folding cannot represent a G4, so its structure for")
            print(f"{'':8} this sequence - and any pairing probability from it - is meaningless.")
        elif p5 is None:
            print(f"{name:8} {src}")
        else:
            print(f"{name:8} 5' base paired with probability {p5:.2f}, "
                  f"3' base {p3:.2f}   (parameters: {src})")
    print()

    print("How much room is there? Perrin, from this project's own measurements")
    print("-" * 78)
    print(f"FAM lifetime {TAU} ns, limiting anisotropy {R0}. A 40-mer tumbling as one rigid")
    print(f"body has theta ~4-6 ns, which would read {mp_from_theta(5):.0f} mP. The ceiling, for a dye")
    print(f"that cannot move at all, is {mp_from_theta(1e9):.0f} mP - a bound, not a target: no real")
    print("dye on a linker reaches it.")
    print()
    print(f"{'aptamer':8} {'measured mP':>12} {'implied local theta':>21}  what it means")
    for name in SEQS:
        if name in FREE_MP:
            th = theta_from_mp(FREE_MP[name])
            print(f"{name:8} {FREE_MP[name]:>9.1f} free {th:>18.2f} ns  "
                  f"local motion {5 / th:.0f}x faster than the whole molecule")
    for name, mp in BOUND_MP.items():
        th = theta_from_mp(mp)
        print(f"{name:8} {mp:>8.1f} bound {th:>18.2f} ns  "
              f"still {mp_from_theta(1e9) - mp:.0f} mP below the absolute ceiling")
    print()
    print("Read that last block as: the dye is spinning on its linker, not with the DNA.")
    print("That is what caps the window, and no calculation above tells you how to fix it.")
    print("Only a 5'-FAM versus 3'-FAM plate does. See FAM_placement.md.")


if __name__ == "__main__":
    main()
