#!/usr/bin/env python3
"""Build the worked example of the reusable FP workbook: three real plates filled in.

  python3 -I make_fp_example.py OUT.xlsx

Plate 1  Buf-2 16 Nov, 5 nM, full titration  (the plate the report's K_d comes from)
Plate 2  AP4-11 16 Dec, 20 nM, full titration (a non-binder, same standard map)
Plate 3  SMV25 / M6-2 18 Dec, 20 nM, one VLP amount, four datasets on one plate
"""
import sys

from openpyxl import load_workbook

from make_fp_workbook import build

UP = "/root/.claude/uploads/91b504f5-2674-5852-a1ef-8e73b2c457e3/"
SERIES = [28, 14, 7, 5.5, 4.5, 3.5, 3, 2.3, 1.7, 0.8, 0.4, 0.2]


def read_raw(path):
    """The two raw 8x12 count tables of a Tecan Spark export, as lists of lists."""
    rows = [list(r) for r in load_workbook(path, data_only=True).worksheets[0].iter_rows(values_only=True)]
    out = {}
    for name in ("Rawdata (parallel)", "Rawdata (perpendicular)"):
        g = [[None] * 12 for _ in range(8)]
        for i, r in enumerate(rows):
            if r and r[0] == name:
                for rr in rows[i + 2:i + 10]:
                    if not rr or rr[0] not in "ABCDEFGH" or not isinstance(rr[0], str):
                        continue
                    ri = "ABCDEFGH".index(rr[0])
                    for j in range(12):
                        if isinstance(rr[1 + j], (int, float)):
                            g[ri][j] = rr[1 + j]
                break
        out[name] = g
    return out["Rawdata (parallel)"], out["Rawdata (perpendicular)"]


def blank_grid():
    return [[None] * 12 for _ in range(8)]


def standard_map(label):
    """The standard map: A-C titration (3 wells each), D-E VLP-only (2 each),
    F1-3 fluorescein, F4-6 NaOH, F7-9 aptamer buffer, F10-12 free aptamer, G1-3 VLP buffer."""
    role, vlp, lab = blank_grid(), blank_grid(), blank_grid()
    for r in range(3):
        for c in range(12):
            role[r][c] = "S"
            vlp[r][c] = SERIES[r * 4 + c // 3]
            lab[r][c] = label
    for r in (3, 4):
        for c in range(12):
            role[r][c] = "B"
            vlp[r][c] = SERIES[(r - 3) * 6 + c // 2]
            lab[r][c] = label
    for c in range(12):
        role[5][c] = "F" if c < 3 else "FB" if c < 6 else "AB" if c < 9 else "A"
        lab[5][c] = label
    for c in range(3):
        role[6][c] = "VB"
    return role, vlp, lab


def smv_m62_map():
    """18 December complementary plate, 70 ug/mL VLP, four aptamers on one plate.
    Map as recorded in fp_high_vlp_test.R:
      A1-3 SMV25 full + VLP | A4-6 SMV25 variable | A7-9 M6-2 full | A10-12 M6-2 variable
      B1-3 SMV25 full alone | B4-6 SMV25 variable | B7-9 M6-2 full | B10-12 M6-2 variable
      C1-3 SMV aptamer buffer   C4-6 SMV VLP buffer
      C7-8 VLP only in SMV buffer      C10-11 VLP only in M6-2 buffer
      D1-3 fluorescein   D4-6 NaOH   D7-9 M6-2 VLP buffer
    Only two VLP-only wells exist per buffer, shared by the full and variable constructs,
    so the variable datasets fall to a tier-2 blank. Measured here as under 0.3 mP."""
    role, vlp, lab = blank_grid(), blank_grid(), blank_grid()
    names = ["SMV25 full", "SMV25 variable", "M6-2 full", "M6-2 variable"]
    for k, nm in enumerate(names):
        for j in range(3):
            c = 3 * k + j
            role[0][c], vlp[0][c], lab[0][c] = "S", 70, nm
            role[1][c], lab[1][c] = "A", nm
    for c in range(3):
        role[2][c], lab[2][c] = "AB", "SMV25 full"
        role[2][3 + c] = "VB"
        role[3][c] = "F"
        role[3][3 + c] = "FB"
        role[3][6 + c] = "VB"
    for c in (6, 7):
        role[2][c], vlp[2][c], lab[2][c] = "B", 70, "SMV25 full"
    for c in (9, 10):
        role[2][c], vlp[2][c], lab[2][c] = "B", 70, "M6-2 full"
    return role, vlp, lab


def main(out):
    p1, q1 = read_raw(UP + "033e6851-Method_buf-2_full_series_20261116_205301.xlsx")
    r1, v1, l1 = standard_map("Buf-2")
    p2, q2 = read_raw(UP + "3c3d1301-Method_AP4-11_20261216_211834.xlsx")
    r2, v2, l2 = standard_map("AP4-11")
    p3, q3 = read_raw(UP + "5fd8c761-Method_SMV_and_M6-2_20261218_194826.xlsx")
    r3, v3, l3 = smv_m62_map()

    fills = [
        dict(name="Buf-2 16 Nov", date="2026-11-16", g=1.059, gain=178, apt_nM=5, window=217.2,
             basemode=1, datasets=["Buf-2"], levels=SERIES, par=p1, perp=q1, role=r1, vlp=v1, label=l1),
        dict(name="AP4-11 16 Dec", date="2026-12-16", g=1.052, gain=167, apt_nM=20, window=217.2,
             basemode=1, datasets=["AP4-11"], levels=SERIES, par=p2, perp=q2, role=r2, vlp=v2, label=l2),
        dict(name="SMV25 / M6-2 18 Dec", date="2026-12-18", g=1.052, gain=157, apt_nM=20, window=217.2,
             basemode=1, datasets=["SMV25 full", "SMV25 variable", "M6-2 full", "M6-2 variable"],
             levels=[70], par=p3, perp=q3, role=r3, vlp=v3, label=l3),
    ]
    build(out, 3, 321, fills=fills)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "FP_analysis_worked_example.xlsx")
