#!/usr/bin/env python3
"""Fold the aptamers with ViennaRNA DNA parameters at the temperatures used in the lab."""
import RNA, sys
SEQS = {
 "Beier":  "GTCTGTAGTAGGGAGGATGGTCCGGGGCCCCGAGACGACGTTATCAGGC",
 "Buf-2":  "GAAATTGGGTTCGGGTTTGGGTTGGGATTACTTAGCGATG",
 "AP17-4": "GGAACACGACCCGTCTGTGGCCATCACAGTACAGCATCGTCGTG",
 "SMV25":  "CATCTGTGTGAAGACTATATGGCGCTCACATATTTCTTTC",
}
try:
    RNA.params_load_DNA_Mathews2004(); src = "DNA Mathews2004"
except Exception as e:
    src = "default RNA params (DNA set unavailable: %s)" % e
print("parameters:", src)
for T in (25.0, 37.0):
    md = RNA.md(); md.temperature = T
    print(f"\n--- {T:.0f} C")
    for n, s in SEQS.items():
        fc = RNA.fold_compound(s, md)
        st, mfe = fc.mfe()
        fc.exp_params_rescale(mfe); _, ens = fc.pf()
        # 5' end pairing: is base 1 (where FAM sits) paired?
        pt = RNA.ptable(st)
        five = "paired to %d" % pt[1] if pt[1] else "unpaired"
        print(f"  {n:8} MFE {mfe:7.2f}  ensemble {ens:7.2f} kcal/mol   5' base: {five}")
        print(f"           {s}")
        print(f"           {st}")
