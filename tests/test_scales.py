#!/usr/bin/env python3
"""Scale-family interoperability and Textbook 3D regression tests; no timing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, re

ROOT = Path(__file__).resolve().parents[1]
THEMES = ('plain','doumont','bbc','infographic','textbook','classicthesis')
MODES = {'linear':('linear','linear','LLL'), 'semilogx':('log','linear','GLL'),
         'semilogy':('linear','log','LGL'), 'loglog':('log','log','GGL')}
HEAD = r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\makeatletter
% Assert the actual initialized native modes, not just the input spelling.
\newcommand\qpCheck[1]{\edef\qpActual{\ifpgfplots@xislinear L\else G\fi\ifpgfplots@yislinear L\else G\fi\ifpgfplots@zislinear L\else G\fi}\def\qpExpected{#1}\ifx\qpActual\qpExpected\else\errmessage{Expected #1, got \qpActual}\fi}
\newcommand\qpLines[1]{\edef\qpActual{\pgfplots@xaxislinesnum\pgfplots@yaxislinesnum\pgfplots@zaxislinesnum}\def\qpExpected{#1}\ifx\qpActual\qpExpected\else\errmessage{Expected axis lines #1, got \qpActual}\fi}
\makeatother
\begin{document}
'''
END = r'\end{document}'

def run(cmd, ok=True):
    p=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert (p.returncode==0)==ok,p.stdout[-9000:]
    return p.stdout

def compile(engine,d,name,body,ok=True):
    source=d/(name+'.tex'); source.write_text(HEAD+body+'\n'+END)
    return run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={d}',str(source)],ok)

def raster(d,name):
    run(['pdftoppm','-r','144',str(d/(name+'.pdf')),str(d/name)])
    return [p.read_bytes() for p in sorted(d.glob(name+'-*.ppm'),key=lambda p:int(p.stem.rsplit('-',1)[1]))]

def comparison(native=False):
    parts=[]
    for theme in THEMES:
        for mode,(x,y,flags) in MODES.items():
            keys=f'xmode={x},ymode={y}' if native else f'quickplots/scale={mode}'
            checks=r'\qpCheck{'+flags+'}'
            if theme=='textbook': checks+=r'\qpLines{'+('222' if mode=='linear' else '110')+'}'
            options=f'quickplots/theme={theme},{keys},domain=1:100,width=6cm,height=4.5cm,execute at begin axis={{{checks}}}'
            parts.append(r'\lineplot['+options+r'][samples=30]{x^2}[model]')
    return '\n'.join(parts)

extra=r'''
\pgfplotsset{quickplots/theme=textbook}
\begin{quickplots}[quickplots/scale=loglog,ymode=linear,clip=false,width=6cm,height=4cm,domain=1:10,execute at begin axis=\qpCheck{GLL}]
 \lineplot+{x^2}[Curve] \scatterplot+{(1,1) (2,4) (10,100)}[Points]
\end{quickplots}
\begin{quickgroups}[quickplots/scale=loglog,group style={group size=3 by 1},width=4cm,height=4cm,domain=1:10]
 \nextgroupplot[execute at begin axis=\qpCheck{GGL}]\lineplot+{x^2}
 \nextgroupplot[xmode=linear,execute at begin axis=\qpCheck{LGL}]\lineplot+{x^2}
 \nextgroupplot[quickplots/scale=linear,execute at begin axis=\qpCheck{LLL}]\lineplot+{x^2}
\end{quickgroups}
\begin{quickgroups}[xmode=log,ymode=log,group style={group size=2 by 1},width=4cm,height=4cm,domain=1:10]
 \nextgroupplot[execute at begin axis=\qpCheck{GGL}]\lineplot+{x^2}
 \nextgroupplot[quickplots/scale=semilogy,execute at begin axis=\qpCheck{LGL}]\lineplot+{x^2}
\end{quickgroups}
\begingroup\pgfplotsset{quickplots/scale=loglog}
 \lineplot[width=6cm,height=4cm,domain=1:10,execute at begin axis=\qpCheck{GGL}]{x^2}
 \lineplot[width=6cm,height=4cm,domain=1:10,ymode=linear,execute at begin axis=\qpCheck{GLL}]{x^2}
 \begin{quickplots}[width=6cm,height=4cm,domain=1:10,execute at begin axis=\qpCheck{GGL}]\lineplot+{x^2}\end{quickplots}
 \begin{quickgroups}[group style={group size=1 by 1},width=6cm,height=4cm,domain=1:10]\nextgroupplot[execute at begin axis=\qpCheck{GGL}]\lineplot+{x^2}\end{quickgroups}
 \begin{tikzpicture}\begin{axis}[domain=1:10,execute at begin axis=\qpCheck{LLL}]\lineplot+{x^2}\end{axis}\end{tikzpicture}
\endgroup
\lineplot[width=6cm,height=4cm,domain=1:10,execute at begin axis=\qpCheck{LLL}]{x^2}
\begin{tikzpicture}\begin{loglogaxis}[quickplots/axis/current,domain=1:10,execute at begin axis={\qpCheck{GGL}\qpLines{110}}]\lineplot+{x^2}\end{loglogaxis}\end{tikzpicture}
\begin{tikzpicture}\begin{axis}[quickplots/axis/current,quickplots/scale=semilogx,domain=1:10,execute at begin axis=\qpCheck{GLL}]\lineplot+{x^2}\end{axis}\end{tikzpicture}
\lineplot[quickplots/scale=loglog,log basis x=2,log basis y=2,domain=1:16,width=6cm,height=4cm]{x^2}
\lineplot[quickplots/scale=loglog,width=6cm,height=4cm][]{(1,1) (10,100) (100,10000)}[Coords]
\scatterplot[quickplots/scale=loglog,width=6cm,height=4cm][][]{x y \\ 1 1 \\ 10 100 \\ 100 10000 \\}[Table]
\smoothplot[quickplots/scale=semilogx,width=6cm,height=4cm]{(1,1) (10,100) (100,10000)}[Smooth]
\constantplot[quickplots/scale=semilogy,width=6cm,height=4cm]{(1,1) (10,100) (100,10000)}[Step]
'''
three=r'''
\pgfplotsset{quickplots/theme=textbook}
\surfaceplot[width=7cm,height=5cm,domain=-4:4,y domain=-4:4,samples=5,samples y=5,xtick=data,ytick=data,execute at begin axis={\qpCheck{LLL}\qpLines{222}}]{x*y}
\meshplot[width=6cm,height=4cm,domain=-2:2,samples=5,samples y=5,execute at begin axis=\qpLines{222}]{x*y}
\lineplot3[width=6cm,height=4cm,execute at begin axis=\qpLines{222}]{(-2,-1,-1) (0,0,0) (2,1,1)}
\scatterplot3[width=6cm,height=4cm,execute at begin axis=\qpLines{222}]{(-2,-1,-1) (0,0,0) (2,1,1)}
\surfaceplot[width=6cm,height=4cm,quickplots/scale=loglog,zmode=log,domain=1:10,y domain=1:10,samples=5,samples y=5,execute at begin axis={\qpCheck{GGG}\qpLines{000}}]{x*y}
\surfaceplot[width=6cm,height=4cm,quickplots/scale=linear,zmode=log,domain=1:10,y domain=1:10,samples=5,samples y=5,execute at begin axis={\qpCheck{LLG}\qpLines{000}}]{x*y}
\begin{quickplots}[quickplots/axis preset=3d,width=6cm,height=4cm,domain=-2:2,samples=5,samples y=5,execute at begin axis=\qpLines{222}]\surfaceplot+{x*y}\end{quickplots}
\begin{quickgroups}[quickplots/axis preset=3d,group style={group size=2 by 1},width=5cm,height=4cm,samples=5,samples y=5,domain=-2:2]
 \nextgroupplot[execute at begin axis=\qpLines{222}]\meshplot+{x*y}
 \nextgroupplot[axis lines=box,execute at begin axis=\qpLines{000}]\surfaceplot+{x*y}
\end{quickgroups}
\filledcontourplot[width=6cm,height=4cm,domain=-2:2,samples=10,samples y=10,execute at begin axis=\qpLines{000}]{x*y}
'''
with TemporaryDirectory(prefix='qp-scales-') as tmp:
    d=Path(tmp)
    for engine in ('pdflatex','lualatex'):
        compile(engine,d,'shortcut',comparison())
        compile(engine,d,'native',comparison(True))
        a,b=raster(d,'shortcut'),raster(d,'native')
        assert len(a)==len(b)==24
        assert a==b, f'{engine}: shortcut and native render mismatch'
        print(f'PASS {engine}: 24 scale/theme combinations, shortcut vs native pixel-identical (144 dpi)',flush=True)
        compile(engine,d,'extra',extra)
        text=run(['pdftotext',str(d/'extra.pdf'),'-'])
        assert all(label in text for label in ('Curve','Points','Coords','Table','Smooth','Step')), (engine, text)
        print(f'PASS {engine}: shared axes, group inheritance/isolation, global scope, native environments, log bases, labels and input types',flush=True)
        compile(engine,d,'three',three)
        print(f'PASS {engine}: centered 3D surface/mesh/line/scatter, shared and group presets, log fallback, native override, framed contour',flush=True)
        for key in ('quickplots/scale=loglog','xmode=log','ymode=log','zmode=log','log basis x=2','log base y=2'):
            log=compile(engine,d,'bad',r'\begin{quickplots}\lineplot+['+key+r']{x^2}\end{quickplots}',ok=False)
            assert 'Axis-wide option' in log, log
        print(f'PASS {engine}: six misplaced scale/base options rejected',flush=True)
print('All targeted scale tests passed.')
