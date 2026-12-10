#!/usr/bin/env python3
"""Regression: Doumont and Textbook share second cycle colour in both axis modes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess,shutil
ROOT=Path(__file__).resolve().parents[1]
source=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\begin{document}
\foreach \theme in {doumont,textbook}{
  \pgfplotsset{quickplots/theme/.expand once=\theme}
  \begin{quickplots}[hide axis,width=6cm,height=4cm,xmin=0,xmax=3,ymin=0,ymax=3]
    \lineplot+{(0,1) (3,1)}
    \lineplot+{(0,2) (3,2)}
  \end{quickplots}
  \begin{tikzpicture}
    \begin{axis}[hide axis,width=6cm,height=4cm,xmin=0,xmax=3,ymin=0,ymax=3]
      \lineplot+{(0,1) (3,1)}
      \lineplot+{(0,2) (3,2)}
    \end{axis}
  \end{tikzpicture}
}
\end{document}'''
with TemporaryDirectory() as tmp:
    d=Path(tmp); shutil.copy(ROOT/'tikzlibrarypgfplots.quickplots.code.tex',d); (d/'palette.tex').write_text(source)
    for engine in ('pdflatex','lualatex'):
        p=subprocess.run([engine,'-interaction=nonstopmode','-halt-on-error','palette.tex'],cwd=d,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert p.returncode==0,p.stdout
        subprocess.run(['pdftoppm','-r','144','palette.pdf','palette'],cwd=d,check=True)
        pages=sorted(d.glob('palette-*.ppm')); assert len(pages)==4
        for i,page in enumerate(pages):
            _,_,_,rgb=page.read_bytes().split(b'\n',3)
            c=Counter(zip(rgb[::3],rgb[1::3],rgb[2::3]))
            assert c[(115,115,115)]>20,(engine,page,c.most_common(10))
            assert c[(36,61,115)]==0,(engine,page)
            print('PASS',engine,('doumont' if i<2 else 'textbook'),('wrapped axis' if i%2==0 else 'native axis'),'second line RGB 115,115,115',flush=True)
print('8 palette checks passed; no timing benchmark executed.')
