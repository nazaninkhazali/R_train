# Word build

Generates `../Aptamer_binding_results.docx` from `../report/index.html`,
so the Word file and the web report never drift apart.

```bash
python3 docx/extract.py          # report/index.html -> content.json
node docx/build.js               # content.json + report/fig/*.png -> .docx
```

`extract.py` writes `content.json` to the scratchpad; `build.js` reads it
from the directory it is run in. Figures are embedded at 6.5 in wide
(the Letter text width). Tables of seven or more columns drop to 8 pt so
values such as "+186.6 ± 6.7" stay on one line.
