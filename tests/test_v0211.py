#!/usr/bin/env python3
"""Visual/API smoke tests for the v0.21.1 editor-focused release."""
from pathlib import Path
import subprocess, tempfile, shutil, re
import fitz
ROOT=Path(__file__).resolve().parents[1]
BASE=r'''\documentclass{article}
\usepackage[margin=1in]{geometry}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/theme=monai}
\begin{document}
'''
CASES={
 'native-ann':r'''\begin{tikzpicture}
\begin{axis}[xmin=0,xmax=5,ymin=0,ymax=5,width=8cm,height=5cm]
\addplot coordinates {(0,1)(1,3)(4,2)};
\qprefline[orientation=horizontal]{3}{REFERENCE}
\qprefline[orientation=vertical]{2}{}
\qpannotatepoint[direction=east]{(4,2)}{OUTSIDE-EAST}
\qpannotatepoint[direction=west]{(1,3)}{OUTSIDE-WEST}
\qpannotatepoint[direction=north]{(2,2)}{OUTSIDE-NORTH}
\qpannotatepoint[direction=south]{(2,4)}{OUTSIDE-SOUTH}
\qpdoublearrow{(1,1)}{(3,1)}{PAIR-ARROWS}
\end{axis}\end{tikzpicture}
''',
 'hbar':r'''\barplot[quickplots/orientation=horizontal, width=8cm,height=5cm,
  quickplots/bar track=true][quickplots/values=aligned]
  {(82.2,Germany)(60.5,France)(58.8,UK)(15.9,Netherlands)(10.2,Belgium)}
''',
 'comb':r'''\combplot[width=8cm,height=4cm,xmin=77,xmax=80,ytick={1,2,3},
 yticklabels={A,B,C}]{(79.2,3) (78.3,2) (77.9,1)}
''',
 'kde':r'''\kdecontour[width=8cm,height=5cm]
 [quickplots/kde samples=45,quickplots/contour fill=true,
 quickplots/probability levels={.35,.65,.90},quickplots/values=auto]
 {kde-bimodal-v0211.dat}
''',
}
with tempfile.TemporaryDirectory(prefix='qp0211-') as tmp:
    tmp=Path(tmp)
    for name in ('tikzlibrarypgfplots.quickplots.code.tex','quickplots-stats.lua'):
        shutil.copy(ROOT/name,tmp/name)
    shutil.copy(ROOT/'tests/kde-bimodal-v0211.dat',tmp/'kde-bimodal-v0211.dat')
    for engine in ('pdflatex','lualatex'):
        for name,body in CASES.items():
            if engine=='pdflatex' and name in ('hbar','comb','kde'): continue
            source=tmp/'main.tex';source.write_text(BASE+body+r'\end{document}')
            proc=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=tmp,
                                capture_output=True,text=True,timeout=90)
            if proc.returncode:raise AssertionError(f'{engine} {name} compile: {proc.stdout[-2800:]}')
            doc=fitz.open(tmp/'main.pdf');page=doc[0];visible=page.get_text()
            if name=='native-ann':
                for label in ('REFERENCE','OUTSIDE-EAST','OUTSIDE-WEST','OUTSIDE-NORTH','OUTSIDE-SOUTH','PAIR-ARROWS'):
                    assert label in visible,(engine,name,label,visible)
                assert page.get_drawings(),(engine,name,'no paths')
            if name=='hbar':
                for v in ('82.2','60.5','58.8','15.9','10.2'): assert v in visible,(name,v,visible)
                max_tick=max(r.x1 for r in page.search_for('80'))
                assert min(r.x0 for r in page.search_for('82.2'))>max_tick,(name,'values must be external')
            if name=='kde': assert page.get_drawings(),(name,'no paths')
            print('PASS',engine,name, len(page.get_drawings()),'vector paths')
assert r'\def\qpp@markcycle{*,square*,triangle*,diamond*,x}' in (ROOT/'tikzlibrarypgfplots.quickplots.code.tex').read_text()
manual=(ROOT/'manual.tex').read_text()
assert manual.count(r'\begin{qptable}')==manual.count(r'\end{qptable}')==10
assert not re.search(r'\warpprintonly\{\rowcolor\{white\}',manual)
assert r'\captionof{figure}' in manual
print('PASS source consistency')
