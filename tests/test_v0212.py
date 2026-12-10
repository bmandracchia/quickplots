#!/usr/bin/env python3
"""Annotation geometry/API checks for quickplots 0.21.2 (both engines)."""
from pathlib import Path
import shutil, subprocess, tempfile, math
import fitz

ROOT=Path(__file__).resolve().parents[1]
BEGIN=r'''\documentclass{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\begin{document}
\begin{tikzpicture}
\begin{axis}[xmin=0,xmax=10,ymin=0,ymax=5,
 width=11cm,height=7cm,axis lines=none,xtick=\empty,ytick=\empty]
'''
# Lines in magenta make arrow shafts distinguishable from axes and callouts.
BODY=r'''
\qpdoublearrow[color=magenta,arrow length=5pt,label side=right]{(1,1)}{(9,1)}{RIGHT-LABEL}
\qpdoublearrow[color=magenta,arrow length=18pt,label side=left]{(1,2)}{(9,2)}{LEFT-LABEL}
\qpdoublearrow[color=magenta,arrow length=7pt,label side=above]{(1,3)}{(9,3)}{ABOVE-LABEL}
\qpdoublearrow[color=magenta,arrow length=7pt,label side=below]{(1,4)}{(9,4)}{BELOW-LABEL}

\qpannotatepoint[direction=left,color=cyan]{(3,3)}{ALIAS-LEFT}
\qpannotatepoint[direction=right,color=cyan,gap=25pt]{(8,3)}{ALIAS-RIGHT}
\qpannotatepoint[direction=right,color=cyan,gap=5pt]{(8,2.5)}{GAP-NEAR}
\qpannotatepoint[direction=up,color=cyan]{(4,1)}{ALIAS-UP}
\qpannotatepoint[direction=down,color=cyan]{(7,4)}{ALIAS-DOWN}
\qpannotatepoint[direction=west,color=cyan]{(2,2)}{LEGACY-WEST}
'''
END='\\end{axis}\\end{tikzpicture}\\end{document}\n'

for engine in ('pdflatex','lualatex'):
    with tempfile.TemporaryDirectory(prefix='qp0212-') as tmp:
        wd=Path(tmp)
        shutil.copy(ROOT/'tikzlibrarypgfplots.quickplots.code.tex',wd)
        (wd/'main.tex').write_text(BEGIN+BODY+END)
        cmd=[engine,'-halt-on-error','-interaction=nonstopmode','main.tex']
        proc=subprocess.run(cmd,cwd=wd,capture_output=True,text=True,timeout=100)
        if proc.returncode:
            raise AssertionError(f'{engine} compilation failed:\n{proc.stdout[-2800:]}')
        page=fitz.open(wd/'main.pdf')[0]
        txt=page.get_text()
        for word in ('RIGHT-LABEL','LEFT-LABEL','ABOVE-LABEL','BELOW-LABEL',
                     'ALIAS-LEFT','ALIAS-RIGHT','ALIAS-UP','ALIAS-DOWN','LEGACY-WEST','GAP-NEAR'):
            assert word in txt,(engine,word)
        far=page.search_for('ALIAS-RIGHT')[0]
        near=page.search_for('GAP-NEAR')[0]
        assert far.x0>near.x0+15,(engine,'gap key did not change side-label offset',far,near)
        lines=[]
        for drawing in page.get_drawings():
            c=drawing.get('color')
            if c is None or not(c[0]>0.85 and c[1]<0.1 and c[2]>0.4): continue
            for item in drawing['items']:
                if item[0]!='l': continue
                a,b=item[1:3]
                length=math.hypot(b.x-a.x,b.y-a.y)
                if length>2: lines.append((round((a.y+b.y)*0.5,2),length))
        # Distinct horizontal rows have different arrow lengths in points.
        rows={}
        for y,dist in lines: rows.setdefault(y,[]).append(dist)
        assert len(rows)>=4,(engine,rows)
        rowvals=sorted(rows.items(),reverse=True) # y increases downwards; first row is y=1
        short=max(rowvals[0][1]);long=max(rowvals[1][1])
        assert long > short*2.5,(engine,short,long)
        print('PASS',engine,'directions, labels, short/custom arrow strokes',f'{short:.1f}pt',f'{long:.1f}pt')

manual=(ROOT/'manual.tex').read_text()
a=manual.index('\\section{Reference: environments and axes}')
b=manual.index('\\section{Reference: visual emphasis and annotation}')
c=manual.index('\\section{Themes and colour cycles}')
assert a<b<c
assert 'direction=left' in manual
print('PASS manual organization and code example')
