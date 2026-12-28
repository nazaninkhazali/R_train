#!/usr/bin/env python3
"""Fill the stored data behind every chart in a recalculated .xlsx.

xlsxwriter cannot know what a formula returns, so it stores every chart's data cache as zeros.
Excel redraws from the cells once editing is on, but Protected View, file previews, Excel for the web
and phone viewers draw the cache, so every chart looks empty there. This reads the recalculated cell
values and writes them into each chart's numCache / strCache.

Order matters: build -> recalc -> this script (recalc.py rewrites cells, not charts).

    python3 make_fp_workbook.py templates/FP_analysis_template.xlsx --plates 6
    python3 <skill>/xlsx/scripts/recalc.py templates/FP_analysis_template.xlsx 900
    python3 fix_chart_caches.py templates/FP_analysis_template.xlsx
"""
import re
import sys
import zipfile
from xml.sax.saxutils import escape

import openpyxl
from openpyxl.utils import range_boundaries

NUM = re.compile(r"<c:numRef><c:f>([^<]+)</c:f><c:numCache>.*?</c:numCache></c:numRef>", re.S)
STR = re.compile(r"<c:strRef><c:f>([^<]+)</c:f><c:strCache>.*?</c:strCache></c:strRef>", re.S)


def cells(wb, ref):
    """The values of a chart reference such as 'Plate 1'!$CJ$5:$CJ$16, in reading order."""
    sheet, rng = ref.rsplit("!", 1)
    ws = wb[sheet.strip("'").replace("''", "'")]
    c1, r1, c2, r2 = range_boundaries(rng.replace("$", ""))
    return [ws.cell(r, c).value for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


def num_cache(vals):
    pts = "".join(f'<c:pt idx="{i}"><c:v>{float(v)!r}</c:v></c:pt>'
                  for i, v in enumerate(vals) if isinstance(v, (int, float)) and not isinstance(v, bool))
    return (f'<c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="{len(vals)}"/>{pts}</c:numCache>')


def str_cache(vals):
    pts = "".join(f'<c:pt idx="{i}"><c:v>{escape(str(v))}</c:v></c:pt>'
                  for i, v in enumerate(vals) if v not in (None, ""))
    return f'<c:strCache><c:ptCount val="{len(vals)}"/>{pts}</c:strCache>'


def fix(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    zin = zipfile.ZipFile(path)
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    changed = 0
    out = []
    for info, data in items:
        if re.match(r"xl/charts/chart\d+\.xml$", info.filename):
            x = data.decode("utf-8")
            x = NUM.sub(lambda m: f"<c:numRef><c:f>{m.group(1)}</c:f>{num_cache(cells(wb, m.group(1).replace('&apos;', chr(39))))}</c:numRef>", x)
            x = STR.sub(lambda m: f"<c:strRef><c:f>{m.group(1)}</c:f>{str_cache(cells(wb, m.group(1).replace('&apos;', chr(39))))}</c:strRef>", x)
            data = x.encode("utf-8")
            changed += 1
        out.append((info, data))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in out:
            z.writestr(info.filename, data)
    return changed


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(f"{f}: refreshed {fix(f)} charts")
