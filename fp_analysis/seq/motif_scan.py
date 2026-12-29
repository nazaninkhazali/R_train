#!/usr/bin/env python3
"""Scan aptamer sequences for canonical i-motif and G-quadruplex signatures.

Canonical intramolecular i-motif  : 4 x C-tract (>=3 C) with loops of 1-7 nt
Canonical intramolecular G4       : 4 x G-tract (>=3 G) with loops of 1-7 nt
G4Hunter                          : Bedrat, Lacroix & Mergny, NAR 2016 (window mean score)
"""
import re, sys

SEQS = {
    "Beier":  "GTCTGTAGTAGGGAGGATGGTCCGGGGCCCCGAGACGACGTTATCAGGC",
    "Buf-2":  "GAAATTGGGTTCGGGTTTGGGTTGGGATTACTTAGCGATG",
    "SMV19":  "CACCAGTGTGTTGAGGTTTGAGCACACTGATAGAGTGTCA",
    "SMV21":  "CCATGTTTTGTAGGTGTAATAGGTCATGTTAGGGTTTCTG",
    "SMV25":  "CATCTGTGTGAAGACTATATGGCGCTCACATATTTCTTTC",
    "AP4-2":  "AACACGACAACCCTGTGACCAACGAACCACACCAAAGTGGGC",
    "AP17-4": "GGAACACGACCCGTCTGTGGCCATCACAGTACAGCATCGTCGTG",
}

def tracts(seq, base, minlen=2):
    """Runs of `base` of length >= minlen, as (start1based, length)."""
    return [(m.start() + 1, len(m.group())) for m in re.finditer(base + "{%d,}" % minlen, seq)]

def canonical(seq, base):
    """Canonical 4-tract motif: X3+ N1-7 X3+ N1-7 X3+ N1-7 X3+."""
    pat = base + "{3,}" + ("[ACGT]{1,7}" + base + "{3,}") * 3
    m = re.search(pat, seq)
    return m.group() if m else None

def g4hunter(seq, window=25):
    """G4Hunter per-base scores, then max window mean (abs)."""
    sc, i, n = [], 0, len(seq)
    while i < n:
        b = seq[i]; j = i
        while j < n and seq[j] == b: j += 1
        run = min(j - i, 4)
        val = run if b == "G" else (-run if b == "C" else 0)
        sc += [val] * (j - i); i = j
    if len(sc) < window: window = len(sc)
    best = max((sum(sc[k:k+window]) / window for k in range(len(sc) - window + 1)), key=abs)
    return sum(sc) / len(sc), best

if __name__ == "__main__":
    print(f"{'aptamer':8} {'len':>4} {'%GC':>5} {'%C':>5} {'%G':>5}  {'C-tracts (pos:len)':<28} {'C>=3':>4} {'G-tracts (pos:len)':<30} {'G>=3':>4}")
    print("-" * 112)
    rows = {}
    for name, s in SEQS.items():
        s = s.upper()
        ct, gt = tracts(s, "C"), tracts(s, "G")
        c3 = [t for t in ct if t[1] >= 3]; g3 = [t for t in gt if t[1] >= 3]
        gc = 100 * (s.count("G") + s.count("C")) / len(s)
        rows[name] = (s, c3, g3)
        f = lambda t: ",".join(f"{p}:{l}" for p, l in t) or "-"
        print(f"{name:8} {len(s):>4} {gc:>5.1f} {100*s.count('C')/len(s):>5.1f} {100*s.count('G')/len(s):>5.1f}  {f(ct):<28} {len(c3):>4} {f(gt):<30} {len(g3):>4}")

    print()
    print(f"{'aptamer':8} {'canonical i-motif?':<20} {'canonical G4?':<16} {'G4Hunter mean':>14} {'max window':>11}")
    print("-" * 76)
    for name, (s, c3, g3) in rows.items():
        im, g4 = canonical(s, "C"), canonical(s, "G")
        mean, win = g4hunter(s)
        print(f"{name:8} {('YES: '+im if im else 'no (needs 4x C3+, has %d)' % len(c3)):<20} "
              f"{('YES' if g4 else 'no (has %d)' % len(g3)):<16} {mean:>14.2f} {win:>11.2f}")
