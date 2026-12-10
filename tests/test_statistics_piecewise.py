#!/usr/bin/env python3
"""Targeted functional/numeric checks for v0.19, using both TeX engines."""
from pathlib import Path
import tempfile, subprocess, os, re, math, shutil
ROOT=Path(__file__).resolve().parents[1]
THEMES=['plain','doumont','bbc','infographic','textbook','classicthesis','dmol','monai']
SAMPLES='1,2,2,3,3,3,4,4,4,4,5,5,5,6,6,7'
PRE=r'''\documentclass{article}
\usepackage[margin=1cm]{geometry}
\usepackage{pgfplots,pgfplotstable}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,width=7cm,height=5cm}
\makeatletter
\let\origfit\qpp@hist@fitdraw
\def\qpp@hist@fitdraw#1#2#3#4#5#6#7#8{\typeout{QP-FIT:#1,#2,#3,#7,#8}\origfit{#1}{#2}{#3}{#4}{#5}{#6}{#7}{#8}}
\let\origann\qpp@ann@enqueue
\def\qpp@ann@enqueue#1#2#3#4{\typeout{QP-ANN:#4}\origann{#1}{#2}{#3}{#4}}
\let\origendpoint\qpp@piece@endpoint
\def\qpp@piece@endpoint#1#2#3#4{\typeout{QP-END:#1}\origendpoint{#1}{#2}{#3}{#4}}
\makeatother
\begin{document}
'''
def compile_tex(engine, folder, name, body):
    p=folder/f'{name}.tex';p.write_text(PRE+body+r'\end{document}')
    env=os.environ.copy();env['TEXINPUTS']=str(ROOT)+os.pathsep+env.get('TEXINPUTS','')+os.pathsep
    proc=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode',p.name],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=90)
    if proc.returncode: raise RuntimeError(proc.stdout[-6000:])
    return proc.stdout

def test(engine, folder):
    # Native bins, sample moments and CDF/PDF flags must be correct.
    raw=r'\histogram[][hist={bins=6},quickplots/annotate,quickplots/fit'+r']{'+SAMPLES+'}'
    bodies=[]
    for options in ['',',quickplots/density',',quickplots/cumulative',',quickplots/density,quickplots/cumulative']:
        bodies.append(raw.replace('quickplots/fit]', 'quickplots/fit'+options+']')+r'\par')
    log=compile_tex(engine,folder,'modes', '\n'.join(bodies))
    fits=re.findall(r'QP-FIT:([^\r\n]+)',log);assert len(fits)==4,fits
    for fit,flags in zip(fits,[(0,0),(1,0),(0,1),(1,1)]):
        n,mu,sd,d,c=map(float,fit.split(','));assert n==16 and abs(mu-4)<1e-8 and abs(sd-math.sqrt(2.5))<1e-8 and (d,c)==flags,fit
    bins=list(map(float,re.findall(r'QP-ANN:([^\r\n]+)',log)))
    expected=[1,2,3,4,3,3,1/16,2/16,3/16,4/16,3/16,3/16,1,3,6,10,13,16,1/16,3/16,6/16,10/16,13/16,1]
    assert len(bins)==24 and all(abs(x-y)<1e-5 for x,y in zip(bins,expected)),bins
    print(f'PASS {engine}: four normalization modes, exact native bin values, N=16, mean=4, sigma=sqrt(2.5)',flush=True)
    (folder/'samples.csv').write_text('v\n'+'\n'.join(SAMPLES.split(','))+'\n')
    coord=' '.join(f'(0,{x})' for x in SAMPLES.split(','))
    body=r'\histogram[][quickplots/fit]{'+coord+r'}\par\histogram[][quickplots/fit][y=v]{samples.csv}\par\pgfplotstableread[col sep=comma]{samples.csv}\loaded\histogram[][quickplots/fit][y=v]{\loaded}\par'
    log=compile_tex(engine,folder,'inputs',body)
    fits=re.findall(r'QP-FIT:([^\r\n]+)',log);assert len(fits)==3,fits
    for fit in fits:
        n,mu,sd,d,c=map(float,fit.split(','));assert n==16 and abs(mu-4)<1e-8 and abs(sd-math.sqrt(2.5))<1e-8
    print(f'PASS {engine}: coordinates, CSV and preloaded table fit parameters',flush=True)
    body=r'\boxplot[boxstyle=4][quickplots/annotate]{1,2,2,3,4,4,5,6,7,9,20}\par\boxplot[boxstyle=7][quickplots/annotate,quickplots/annotate mean,boxplot/average=auto]{1,2,2,3,4,4,5,6,7,9,20}\par'
    log=compile_tex(engine,folder,'boxes',body)
    vals=list(map(float,re.findall(r'QP-ANN:([^\r\n]+)',log)));expected=[1,2.5,4,6.5,9];assert len(vals)==11 and all(abs(x-y)<5e-5 for x,y in zip(vals,expected+expected+[63/11])),vals
    print(f'PASS {engine}: vertical/horizontal native quartiles, median, whiskers and optional mean',flush=True)
    body=''
    for theme in THEMES:
        body+=r'\pgfplotsset{quickplots/theme='+theme+r'}\begin{quickplots}[legend pos=north west]\piecewiseplot+{\piece{x+1}{-2}{0}{closed}{open}\piece{2-x}{0}{2}{closed}{closed}}\lineplot+{(0,0) (1,1)}\legend{Piecewise,Line}\end{quickplots}\par\histogram[][quickplots/fit,quickplots/annotate]{'+SAMPLES+r'}\par'
    log=compile_tex(engine,folder,'themes',body)
    assert len(re.findall(r'QP-END:',log))==4*len(THEMES)
    assert len(re.findall(r'QP-FIT:',log))==len(THEMES)
    print(f'PASS {engine}: piecewise + legends and fitted annotated histogram across eight themes',flush=True)
    log=compile_tex(engine,folder,'draft',r'\piecewiseplot[quickplots/draft]{\piece{invalidFunction(x)}{0}{1}{closed}{open}}\par\histogram[quickplots/draft][quickplots/fit,quickplots/annotate]{missing.csv}\par')
    assert 'QP-FIT:' not in log and 'QP-END:' not in log
    print(f'PASS {engine}: draft bypass',flush=True)
if __name__=='__main__':
    for engine in ('pdflatex','lualatex'):
        if shutil.which(engine):
            with tempfile.TemporaryDirectory(prefix='qp-stats-') as tmp:test(engine,Path(tmp))
        else: print(f'SKIP {engine}: not installed')
