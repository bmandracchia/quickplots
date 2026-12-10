#!/usr/bin/env python3
"""Legend geometry, native positioning, plot types and axis scope; no timing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, re
ROOT = Path(__file__).resolve().parents[1]
HEAD = r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\begin{document}
'''
END = r'\end{document}'
THEMES = ['plain','doumont','bbc','infographic','textbook','classicthesis']
def run(cmd, ok=True):
    p = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert (p.returncode == 0) == ok, p.stdout[-7000:]
    return p.stdout

def compile(engine, d, name, body, ok=True):
    f=d/(name+'.tex'); f.write_text(HEAD+body+'\n'+END)
    run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={d}',str(f)],ok)
    return (d/(name+'.log')).read_text(errors='replace')

def choices(log):
    # TeX may wrap the diagnostic in the middle of a word or number.
    return [(re.sub(r'\s+',' ',a).strip(),int(re.sub(r'\s','',b))) for a,b in re.findall(r'Legend placement: ([^;]+); geometry boxes:\s*([0-9]+)\s+on',log)]

def raster(d,name):
    run(['pdftoppm','-r','144',str(d/(name+'.pdf')),str(d/name)])
    return [p.read_bytes() for p in sorted(d.glob(name+'-*.ppm'),key=lambda p:int(p.stem.rsplit('-',1)[1]))]

def curve(extra='',data='(0,0) (4,4)',legend=r'\legend{Model}'):
    return r'\begin{quickplots}[width=8cm,height=5cm,xmin=0,xmax=4,ymin=0,ymax=4,quickplots/theme=bbc,'+extra+']\n'+r'\lineplot+{'+data+'}'+legend+'\n'+r'\end{quickplots}'+'\n'

# A single long diagonal segment must not be mistaken for a filled box.
placement=(curve('quickplots/legend=auto')+
    curve('quickplots/legend=preferred,legend pos=north west')+
    curve('quickplots/legend=preferred,legend pos=north east')+
    curve('quickplots/legend=auto,quickplots/legend candidates={north east},quickplots/legend location=south')+
    curve('quickplots/legend=auto,quickplots/legend candidates={north east},quickplots/legend fallback=minimum overlap')+
    curve('quickplots/legend=auto,quickplots/legend candidates={north east},quickplots/legend fallback=warn')+
    curve('quickplots/legend=auto',legend='')+
    curve('quickplots/legend=preferred,legend style={at={(1.1,.5)},anchor=west}')+
    curve('quickplots/legend=auto,quickplots/legend candidates={north},legend columns=2',data='(0,0) (4,0)'))

# Standalone, both legend mechanisms, grouped axes, native axis, log scale.
more=r'''
\lineplot[quickplots/legend=auto,quickplots/theme=bbc,width=8cm,height=5cm,xmin=0,xmax=4,ymin=0,ymax=4,legend entries={Standalone}]{(0,0) (4,4)}
\begin{quickgroups}[quickplots/legend=auto,quickplots/theme=bbc,group style={group size=2 by 1,horizontal sep=3cm},width=6cm,height=4cm,xmin=0,xmax=4,ymin=0,ymax=4]
\nextgroupplot\lineplot+{(0,0) (4,4)}\legend{A}
\nextgroupplot\lineplot+{(0,4) (4,0)}\addlegendentry{B}
\end{quickgroups}
\begin{tikzpicture}\begin{axis}[quickplots/legend=auto,width=8cm,height=5cm,xmin=0,xmax=4,ymin=0,ymax=4]
\addplot+[mark=none] coordinates {(0,0) (4,4)};\legend{Native}
\end{axis}\end{tikzpicture}
\begin{quickplots}[quickplots/legend=auto,quickplots/scale=loglog,xmin=1,xmax=100,ymin=1,ymax=100,width=8cm,height=5cm]
\lineplot+{(1,1) (100,100)}\legend{Log}
\end{quickplots}
\begin{quickplots}[quickplots/legend=auto,quickplots/axis preset=3d,width=7cm,height=5cm]
\lineplot3+{(0,0,0) (1,1,1) (2,2,3)}\legend{3D}
\end{quickplots}
'''

kinds=r'''
\pgfplotsset{quickplots/legend=auto,width=7cm,height=5cm,quickplots/theme=bbc}
\begin{quickplots}[xmin=0,xmax=5,ymin=0,ymax=5]
\scatterplot+{(4,4) (4.5,4.5) (4.8,4.8)}\legend{Points}\end{quickplots}
\begin{quickplots}[xmin=0,xmax=5,ymin=0,ymax=5]
\smoothplot+{(0,0) (1,1) (2,1.5) (3,3) (5,5)}\legend{Smooth}\end{quickplots}
\begin{quickplots}[quickplots/axis preset=bar,ymin=0,ymax=6]
\barplot+{(1,2) (2,3) (3,5) (4,6)}\legend{Bars}\end{quickplots}
\begin{quickplots}[quickplots/axis preset=histogram,ymin=0]
\histogram+[hist={bins=4}]{1,2,2,3,3,3,4,5}\legend{Samples}\end{quickplots}
\begin{quickplots}[quickplots/axis preset=box]
\boxplot+{1,2,2,3,4,5,6}\legend{Box}\end{quickplots}
\begin{quickplots}[ymin=0]
\areaplot+{(0,3) (1,3) (2,3) (3,3)}\legend{Area}\end{quickplots}
\begin{quickplots}[ymin=0]
\combplot+{(0,1) (1,3) (2,2) (3,5)}\legend{Comb}\end{quickplots}
\begin{quickplots}
\constantplot+{(0,1) (1,3) (2,2) (3,5)}\legend{Constant}\end{quickplots}
'''

def comparison(key):
    return (r'\begin{quickplots}[width=7cm,height=5cm,'+key+']'+r'\lineplot+{(0,0) (1,1) (2,3)}\legend{Curve}\end{quickplots}'+'\n'+
    r'\begin{quickplots}[width=7cm,height=5cm,quickplots/axis preset=3d,'+key+']'+r'\lineplot3+{(0,0,0) (1,1,1) (2,2,3)}\legend{3D}\end{quickplots}')

with TemporaryDirectory(prefix='qp-legends-') as tmp:
    d=Path(tmp)
    for engine in ('pdflatex','lualatex'):
        log=compile(engine,d,'placement',placement)
        got=choices(log)
        assert [x[0] for x in got]==['north west','preferred','north west','outside south','north east','north east','preferred','north'],got
        assert all(n>0 for _,n in got),got
        assert 'No collision-free legend candidate' in log
        print(f'PASS {engine}: exact line crossing, preferred position, candidate restriction, all fallback modes, no-legend skip, arbitrary exterior preferred position')
        log=compile(engine,d,'more',more)
        got=choices(log)
        assert len(got)==5 and all(n>0 for _,n in got),got
        assert 'Automatic legend placement is 2D only' in log
        print(f'PASS {engine}: standalone legend entries, groups, native addplot, log axes, 3D outside fallback')
        got=choices(compile(engine,d,'kinds',kinds))
        assert len(got)==8 and all(n>0 for _,n in got),got
        print(f'PASS {engine}: all eight non-line 2D handlers capture rendered geometry')
        themed='\n'.join(curve(f'quickplots/legend=auto,quickplots/theme={theme}') for theme in THEMES)
        got=choices(compile(engine,d,'themes',themed))
        assert len(got)==6 and all(n>0 for _,n in got),got
        print(f'PASS {engine}: auto placement on all six themes')
        for a,b,first,second in [('default','auto','','quickplots/legend=auto'),('manual','native','quickplots/legend=manual','legend pos=north east')]:
            compile(engine,d,a,comparison(first)); compile(engine,d,b,comparison(second))
            assert raster(d,a)==raster(d,b),(engine,a,b)
        print(f'PASS {engine}: default automatic (2D)/east (3D) and manual override match native explicit placement in 2D and 3D')
        log=compile(engine,d,'axiserror',r'\begin{quickplots}\lineplot+[quickplots/legend=auto]{x}\end{quickplots}',ok=False)
        assert 'Axis-wide option' in log
        print(f'PASS {engine}: legend mode rejected in series options')
print('All legend tests passed.')
