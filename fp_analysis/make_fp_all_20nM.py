#!/usr/bin/env python3
"""All seven 20 nM full-series plates in the reusable workbook, one plate sheet each.

  python3 make_fp_all_20nM.py OUT.xlsx

Every plate is the standard map (A-C titration 28 to 0.2 ug/mL, D-E VLP-only, F fluorescein / NaOH /
aptamer buffer / free aptamer, G1-3 VLP buffer), read at 20 nM aptamer with G 1.052 (the value in each
file's header). Then: recalc.py twice, and fix_chart_caches.py (see that file).
"""
import re
import sys
from glob import glob

from openpyxl import load_workbook

from make_fp_example import UP, read_raw, standard_map
from make_fp_workbook import build

# upload prefix, dataset name, sheet name
PLATES = [
    ("a1d3670a", "Buf-2", "Buf-2 20 nM"),
    ("ffcad7f3", "SMV25 full", "SMV25 full"),
    ("68564410", "SMV25 variable", "SMV25 variable"),
    ("fffa68ed", "M6-2 full", "M6-2 full"),
    ("b06f8c8f", "M6-2 variable", "M6-2 variable"),
    ("ee050c9e", "AP4-11", "AP4-11 20 nM"),
    ("a2f4e075", "AP17-4", "AP17-4 20 nM"),
]


def header(path):
    """Gain, G factor and start date as the instrument wrote them."""
    ws = load_workbook(path, data_only=True).worksheets[0]
    h = {}
    for r in ws.iter_rows(values_only=True):
        if r and r[0] in ("Gain Optimal", "G Factor Manual", "Start Time") and r[0] not in h:
            h[r[0]] = next((x for x in r[1:] if x is not None), None)
    return h


def main(out):
    fills = []
    for pre, name, sheet in PLATES:
        path = glob(f"{UP}{pre}-*.xlsx")[0]
        par, perp = read_raw(path)
        role, vlp, lab = standard_map(name)
        h = header(path)
        fills.append(dict(name=sheet, date=str(h["Start Time"])[:10], g=h["G Factor Manual"], gain=h["Gain Optimal"],
                          apt_nM=20, window=217.2, basemode=1, abmode=2,
                          par=par, perp=perp, role=role, vlp=vlp, label=lab))
        print(f"  {sheet:16} {fills[-1]['date']}  gain {h['Gain Optimal']}  G {h['G Factor Manual']}  <- {path.split('/')[-1][:60]}")
    print("wrote", build(out, len(PLATES), 321, fills=fills))


if __name__ == "__main__":
    main(sys.argv[1])
