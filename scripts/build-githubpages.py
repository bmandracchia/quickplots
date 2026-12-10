#!/usr/bin/env python3
'''Create a Pages-ready offline-documentation site from the HTML manual.'''
from pathlib import Path
import shutil, re
root=Path(__file__).resolve().parents[1]
pages=root/'githubpages'
pages.mkdir(exist_ok=True)
src=root/'quickplots-manual-standalone.html'
if not src.exists():raise SystemExit('Missing standalone HTML. Run scripts/build-docs.sh first.')
html=src.read_text(encoding='utf-8').replace('href="quickplots-manual.html#','href="#')
(pages/'index.html').write_text(html,encoding='utf-8')
for rel in ['manual.pdf','tikzlibrarypgfplots.quickplots.code.tex','quickplots-stats.lua']:
    shutil.copy2(root/rel,pages/rel)
# Preserve links to the source example files shown inside the manual.
for p in (root/'examples').glob('*.tex'):
    d=pages/'examples'/p.name;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
# Some images are also download links even when displayed images are embedded.
for src in (root/'assets').glob('*'):
    if src.suffix.lower() in {'.svg','.png'}:
        d=pages/'assets'/src.name;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,d)
(pages/'.nojekyll').touch()
(pages/'README.md').write_text('''# Quickplots GitHub Pages\n\nDeploy this `githubpages/` directory using the included `.github/workflows/pages.yml` workflow.\n\n- `index.html`: the full manual, with inline SVG figures and styling.\n- `manual.pdf`: print edition.\n- `examples/`: downloadable example source files.\n- `assets/`: vector figures and linked gallery artwork.\n\nRegenerate with `bash scripts/build-docs.sh` from the repository root.\n''')
print('Prepared githubpages/index.html')
