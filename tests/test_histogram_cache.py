#!/usr/bin/env python3
"""Check histogram cache invalidation and stem alias externalization."""
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil,subprocess,hashlib
lib=Path(__file__).resolve().parents[1]/'tikzlibrarypgfplots.quickplots.code.tex'
for eng in ('pdflatex','lualatex'):
 with TemporaryDirectory() as t:
  d=Path(t);shutil.copy(lib,d);(d/'figures').mkdir()
  def build(key,shell):
   (d/'main.tex').write_text(r'\documentclass{article}\usepackage{pgfplots}\usepgfplotslibrary{quickplots}\pgfplotsset{compat=1.18,quickplots/cache=auto,'+key+r'}\begin{document}\histogram[quickplots/filename=hist][hist={bins=4,data min=0,data max=8}]{1,2,2,3,3,3,4,5,6,7}\stemplot[quickplots/filename=stem]{(1,2)(2,3)}\end{document}')
   p=subprocess.run([eng,'-shell-escape' if shell else '-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=d,stdout=subprocess.PIPE,text=True);assert p.returncode==0,p.stdout[-5000:];return {p.name:(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()) for p in (d/'figures').glob('*.pdf')}
  a=build('quickplots/density=false',True);assert len(a)==2,a
  assert a==build('quickplots/density=false',False)
  b=build('quickplots/density=true',True);assert a['hist.pdf']!=b['hist.pdf']
  assert b==build('quickplots/density=true',False)
  print('PASS',eng,'histogram density setting invalidates cache; stemplot externalization; cache reuse without shell escape',flush=True)
