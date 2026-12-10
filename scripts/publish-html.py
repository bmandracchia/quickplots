#!/usr/bin/env python3
"""Post-process Lwarp output: swap gallery figures for SVGs, embed all local images/CSS/JS."""
from pathlib import Path
from urllib.parse import unquote
import re, base64, mimetypes
root=Path(__file__).resolve().parents[1]
source=root/'quickplots-manual.html'
if not source.exists():
    raise SystemExit('Run lwarpmk html and lwarpmk limages first')
s=source.read_text(encoding='utf-8')
# Lwarp selects the native graphics basename; HTML must explicitly use vector SVG.
for basename in ('boxstyles-gallery','boxstyles-semantic-v0211'):
    s=s.replace(f'assets/{basename}.png',f'assets/{basename}.svg')
# Standalone text generated from manual.tex can also link to PNGs, as PDF uses PDFs.
# Retain fixed source assets via links; embedded image tags ensure offline viewing.
s=s.replace('href="quickplots-manual.html#','href="#')
# SVG and PNG plots and mathematical illustrations: embed local images.
def to_data(path):
    p=root/unquote(path)
    if not p.is_file():
        raise FileNotFoundError(f'Cannot embed missing Lwarp asset: {path}')
    mime=mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
    return 'data:'+mime+';base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
def local_asset(m):
    path=m.group(2)
    if path.startswith(('data:','http:','https:','#')):return m.group(0)
    if path.lower().endswith(('.svg','.png','.jpg','.jpeg','.gif')):
        return m.group(1)+to_data(path)+m.group(3)
    return m.group(0)
s=re.sub(r'(\bsrc=["\'])([^"\']+)(["\'])',local_asset,s)
# Links to gallery graphics should also work offline (not only img src).
s=re.sub(r'(\bhref=["\'])(assets/[^"\']+\.(?:png|svg))(["\'])',local_asset,s)
# Inline CSS and JS, both maintained as separate source files in the release.
s=re.sub(r'<link rel="stylesheet"[^>]*href="([^"]+)"[^>]*/?>',
         lambda m:'<style>\n'+(root/m.group(1)).read_text(encoding='utf-8')+'\n</style>', s)
s=re.sub(r'<script src="([^"]+)"></script>',
         lambda m:'<script>\n'+(root/m.group(1)).read_text(encoding='utf-8')+'\n</script>', s)
(root/'quickplots-manual-standalone.html').write_text(s,encoding='utf-8')
print('Wrote standalone HTML from Lwarp output')
