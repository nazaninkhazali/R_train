#!/usr/bin/env python3
"""All aptamers, one sheet each: the 20 nM series (0.2 to 28 ug/mL) AND the 18 Dec 70 ug/mL wells on the same sheet.

  python3 make_fp_all_aptamers.py OUT.xlsx

Each sheet holds the aptamer's own series plate (run 1). The wells of the 18 Dec plate that belong to that aptamer
(aptamer + VLP, VLP-only blank, aptamer alone, aptamer buffer) are copied into the free wells G4-G12 and H1-H12 and
tagged run 2 in the Run grid. The workbook then measures every VLP amount against the free aptamer of its own day
(the free aptamer reads differently on different days: Buf-2 +9 mP and M6-2 variable +12 mP on 18 Dec) and
fits one curve through all amounts.
Then: recalc.py twice, and fix_chart_caches.py.
"""
import sys
from glob import glob

from make_fp_all_20nM import PLATES, UP, header
from make_fp_example import read_raw, smv_m62_map, standard_map
from make_fp_workbook import build

SMV, AP = "5fd8c761", "9d8d7f8a"          # the two 18 Dec plates
# dataset -> (source plate, {role: [wells as (row letter, columns)]}); the VLP amount comes from the source map
SOURCE = {
    "Buf-2":          (AP, {"S": [("C", 1, 3), ("C", 4, 6)], "A": [("C", 7, 9)], "B": [("C", 10, 11), ("D", 10, 11)], "AB": [("E", 1, 3)]}),
    "SMV25 full":     (SMV, {"S": [("A", 1, 3)], "A": [("B", 1, 3)], "B": [("C", 7, 8)], "AB": [("C", 1, 3)]}),
    "SMV25 variable": (SMV, {"S": [("A", 4, 6)], "A": [("B", 4, 6)], "B": [("C", 7, 8)], "AB": [("C", 1, 3)]}),
    "M6-2 full":      (SMV, {"S": [("A", 7, 9)], "A": [("B", 7, 9)], "B": [("C", 10, 11)], "AB": [("C", 1, 3)]}),
    "M6-2 variable":  (SMV, {"S": [("A", 10, 12)], "A": [("B", 10, 12)], "B": [("C", 10, 11)], "AB": [("C", 1, 3)]}),
    "AP4-11":         (AP, {"S": [("A", 1, 3)], "A": [("B", 1, 3)], "B": [("B", 7, 8)], "AB": [("A", 7, 9)]}),
    "AP17-4":         (AP, {"S": [("A", 4, 6)], "A": [("B", 4, 6)], "B": [("B", 7, 8)], "AB": [("A", 7, 9)]}),
}
FREE = [(6, c) for c in range(3, 12)] + [(7, c) for c in range(12)]      # G4-G12, H1-H12


def wells(spec):
    for letter, c0, c1 in spec:
        for c in range(c0, c1 + 1):
            yield "ABCDEFGH".index(letter), c - 1


def main(out):
    src = {}
    for pre in (SMV, AP):
        path = glob(f"{UP}{pre}-*.xlsx")[0]
        par, perp = read_raw(path)
        src[pre] = dict(par=par, perp=perp, hdr=header(path), path=path)
    src[SMV]["map"] = smv_m62_map()
    src[AP]["map"] = ap_buf_map()

    fills = []
    for pre, name, sheet in PLATES:
        path = glob(f"{UP}{pre}-*.xlsx")[0]
        par, perp = read_raw(path)
        role, vlp, lab = standard_map(name)
        h = header(path)
        run = [[None] * 12 for _ in range(8)]
        sp, spec = SOURCE[name]
        s = src[sp]
        free = iter(FREE)
        notes = []
        for rl in ("S", "A", "B", "AB"):
            for (r, c) in wells(spec[rl]):
                assert s["map"][0][r][c] == rl, (name, rl, r, c, s["map"][0][r][c])
                dr, dc = next(free)
                assert role[dr][dc] is None and par[dr][dc] is None, (name, dr, dc)
                par[dr][dc], perp[dr][dc] = s["par"][r][c], s["perp"][r][c]
                role[dr][dc], lab[dr][dc], run[dr][dc] = rl, name, 2
                vlp[dr][dc] = s["map"][1][r][c] if rl in ("S", "B") else None
                notes.append(f"{'ABCDEFGH'[dr]}{dc + 1}<-{'ABCDEFGH'[r]}{c + 1}")
        h2 = s["hdr"]
        note = (f"Run 2 = the 18 Dec 2026 plate ({'SMV25 and M6-2' if sp == SMV else 'AP and Buf-2'}, gain {h2['Gain Optimal']}, "
                f"G {h2['G Factor Manual']}), copied well by well ({', '.join(notes)}). Run 1 = this sheet's own plate "
                f"({str(h['Start Time'])[:10]}, gain {h['Gain Optimal']}). Each run is compared with its own free aptamer and blank wells.")
        fills.append(dict(name=f"{sheet} + 70 ug/mL", date=str(h["Start Time"])[:10],
                          g=h["G Factor Manual"], gain=h["Gain Optimal"], apt_nM=20, window=217.2, basemode=1, abmode=2,
                          par=par, perp=perp, role=role, vlp=vlp, label=lab, run=run, run_note=note))
        print(f"  {name:16} run-2 wells: {len(notes)}")
    # 8th sheet: Buf-2 at 5 nM aptamer (16 Nov), the one dataset whose top VLP amounts reach a plateau
    path = glob(f"{UP}033e6851-*.xlsx")[0]
    par, perp = read_raw(path)
    role, vlp, lab = standard_map("Buf-2 5 nM")
    # the 16 Nov export has no G factor / gain fields in its header: values as recorded for the worked example
    fills.append(dict(name="Buf-2 5 nM", date="2026-11-16", g=1.059, gain=178,
                      apt_nM=5, window=217.2, basemode=1, abmode=2, par=par, perp=perp, role=role, vlp=vlp, label=lab))
    print("  Buf-2 5 nM       2026-11-16  gain 178  G 1.059")
    print("wrote", build(out, len(fills), 321, fills=fills, compare_vlp=70))


def ap_buf_map():
    """18 Dec 'AP and Buf-2' plate, as recorded in fp_high_vlp_test_AP_Buf2.R (roles and VLP amounts only):
      A1-3 AP4-11 + VLP 70 | A4-6 AP17-4 + VLP 70 | A7-9 AP aptamer buffer | A10-12 AP VLP buffer
      B1-3 AP4-11 alone    | B4-6 AP17-4 alone    | B7-8 VLP only 70 in AP buffer
      C1-3 Buf-2 + VLP 56  | C4-6 Buf-2 + VLP 70  | C7-9 Buf-2 alone | C10-11 VLP only 56 (Buf-2 buffer)
      D1-3 fluorescein | D4-6 NaOH | D10-11 VLP only 70 (Buf-2 buffer)
      E1-3 Buf-2 aptamer buffer | E4-6 Buf-2 VLP buffer"""
    from make_fp_example import blank_grid
    role, vlp, lab = blank_grid(), blank_grid(), blank_grid()
    for j in range(3):
        role[0][j], vlp[0][j] = "S", 70
        role[0][3 + j], vlp[0][3 + j] = "S", 70
        role[0][6 + j] = "AB"
        role[0][9 + j] = "VB"
        role[1][j] = "A"
        role[1][3 + j] = "A"
        role[2][j], vlp[2][j] = "S", 56
        role[2][3 + j], vlp[2][3 + j] = "S", 70
        role[2][6 + j] = "A"
        role[3][j], role[3][3 + j] = "F", "FB"
        role[4][j] = "AB"
        role[4][3 + j] = "VB"
    for c in (6, 7):
        role[1][c], vlp[1][c] = "B", 70
    for c in (9, 10):
        role[2][c], vlp[2][c] = "B", 56
        role[3][c], vlp[3][c] = "B", 70
    return role, vlp, lab


if __name__ == "__main__":
    main(sys.argv[1])
