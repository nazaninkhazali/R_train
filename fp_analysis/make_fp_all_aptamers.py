#!/usr/bin/env python3
"""All aptamers in one workbook: the seven 20 nM full-series plates plus the two 18 Dec plates at high VLP.

  python3 make_fp_all_aptamers.py OUT.xlsx

Plates 1-7  the 20 nM full series (see make_fp_all_20nM.py), 0.2 to 28 ug/mL
Plate 8     18 Dec, SMV25 full/variable and M6-2 full/variable, 70 ug/mL, one plate
Plate 9     18 Dec, AP4-11 and AP17-4 at 70 ug/mL, Buf-2 at 56 and 70 ug/mL, one plate
Then: recalc.py twice, and fix_chart_caches.py.
"""
import sys
from glob import glob

from make_fp_all_20nM import PLATES, UP, header
from make_fp_example import blank_grid, read_raw, smv_m62_map, standard_map
from make_fp_workbook import build

RENAME = {"SMV25 full": "SMV25 full 70", "SMV25 variable": "SMV25 variable 70",
          "M6-2 full": "M6-2 full 70", "M6-2 variable": "M6-2 variable 70"}


def ap_buf_map():
    """18 Dec 'AP and Buf-2' plate, as recorded in fp_high_vlp_test_AP_Buf2.R:
      A1-3 AP4-11 + VLP 70 | A4-6 AP17-4 + VLP 70 | A7-9 AP aptamer buffer | A10-12 AP VLP buffer
      B1-3 AP4-11 alone    | B4-6 AP17-4 alone    | B7-8 VLP only 70 in AP buffer
      C1-3 Buf-2 + VLP 56  | C4-6 Buf-2 + VLP 70  | C7-9 Buf-2 alone | C10-11 VLP only 56 (Buf-2 buffer)
      D1-3 fluorescein | D4-6 NaOH | D10-11 VLP only 70 (Buf-2 buffer)
      E1-3 Buf-2 aptamer buffer | E4-6 Buf-2 VLP buffer
    AP17-4 has no VLP-only wells of its own, so it takes the AP4-11 ones (tier 2 blank, same buffer)."""
    role, vlp, lab = blank_grid(), blank_grid(), blank_grid()
    for j in range(3):
        role[0][j], vlp[0][j], lab[0][j] = "S", 70, "AP4-11 70"
        role[0][3 + j], vlp[0][3 + j], lab[0][3 + j] = "S", 70, "AP17-4 70"
        role[0][6 + j], lab[0][6 + j] = "AB", "AP4-11 70"
        role[0][9 + j] = "VB"
        role[1][j], lab[1][j] = "A", "AP4-11 70"
        role[1][3 + j], lab[1][3 + j] = "A", "AP17-4 70"
        role[2][j], vlp[2][j], lab[2][j] = "S", 56, "Buf-2 56+70"
        role[2][3 + j], vlp[2][3 + j], lab[2][3 + j] = "S", 70, "Buf-2 56+70"
        role[2][6 + j], lab[2][6 + j] = "A", "Buf-2 56+70"
        role[3][j], role[3][3 + j] = "F", "FB"
        role[4][j], lab[4][j] = "AB", "Buf-2 56+70"
        role[4][3 + j] = "VB"
    for c in (6, 7):
        role[1][c], vlp[1][c], lab[1][c] = "B", 70, "AP4-11 70"
    for c in (9, 10):
        role[2][c], vlp[2][c], lab[2][c] = "B", 56, "Buf-2 56+70"
        role[3][c], vlp[3][c], lab[3][c] = "B", 70, "Buf-2 56+70"
    return role, vlp, lab


def main(out):
    fills = []
    for pre, name, sheet in PLATES:
        path = glob(f"{UP}{pre}-*.xlsx")[0]
        par, perp = read_raw(path)
        role, vlp, lab = standard_map(name)
        h = header(path)
        fills.append(dict(name=sheet, date=str(h["Start Time"])[:10], g=h["G Factor Manual"], gain=h["Gain Optimal"],
                          apt_nM=20, window=217.2, basemode=1, abmode=2, par=par, perp=perp,
                          role=role, vlp=vlp, label=lab))
    # the two 18 Dec plates: aptamer-alone wells are blanked with the aptamer-buffer wells (aptamer-buffer wells, abmode 2, as in the worked example)
    for pre, sheet, mp in (("5fd8c761", "18 Dec SMV25 and M6-2 70", smv_m62_map), ("9d8d7f8a", "18 Dec AP and Buf-2 70", ap_buf_map)):
        path = glob(f"{UP}{pre}-*.xlsx")[0]
        par, perp = read_raw(path)
        role, vlp, lab = mp()
        lab = [[RENAME.get(x, x) for x in row] for row in lab]
        h = header(path)
        fills.append(dict(name=sheet, date=str(h["Start Time"])[:10], g=h["G Factor Manual"], gain=h["Gain Optimal"],
                          apt_nM=20, window=217.2, basemode=1, abmode=2, par=par, perp=perp,
                          role=role, vlp=vlp, label=lab))
    for f in fills:
        print(f"  {f['name']:28} {f['date']}  gain {f['gain']}  G {f['g']}")
    print("wrote", build(out, len(fills), 321, fills=fills))


if __name__ == "__main__":
    main(sys.argv[1])
