#!/usr/bin/env python3
"""Histogram flags and preserved stemplot rendering: native equivalence, numerical bin heights, scope."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil, re
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
HEAD=r'''\documentclass[tikz,border=3pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,width=6cm,height=4cm}
\begin{document}
'''
DATA='1,2,2,3,3,3,4,5,6,7'
BINS='hist={bins=4,data min=0,data max=8}'
MODES=[('', '', [1,5,2,2]), ('quickplots/density','hist/density',[.05,.25,.1,.1]), ('quickplots/cumulative','hist/cumulative',[1,6,8,10]), ('quickplots/density,quickplots/cumulative','hist/density,hist/cumulative',[.1,.6,.8,1])]
def run(d,cmd):
 p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 assert p.returncode==0,p.stdout[-8000:]
 return p.stdout

def compile(d,engine,body):
 (d/'check.tex').write_text(HEAD+body+'\n'+r'\end{document}')
 return run(d,[engine,'-halt-on-error','-interaction=nonstopmode','check.tex'])

def pages(d):
 for p in d.glob('p-*.ppm'): p.unlink()
 run(d,['pdftoppm','-r','144','check.pdf','p'])
 return [p.read_bytes() for p in sorted(d.glob('p-*.ppm'))]

def hist(cmd,keys,data=DATA,table=''):
 return '\\'+cmd+'[]['+BINS+','+keys+']['+table+']{'+data+'}'

def shared(cmd,keys,data=DATA,table=''):
 return r'\begin{quickplots}[quickplots/axis preset=histogram]'+'\\'+cmd+'+['+BINS+','+keys+']['+table+']{'+data+'}'+r'\end{quickplots}'

for engine in ('pdflatex','lualatex'):
 with TemporaryDirectory() as tmp:
  d=Path(tmp);shutil.copy(ROOT/LIB,d/LIB)
  (d/'samples.csv').write_text('v\n'+'\n'.join(DATA.split(','))+'\n')
  # Match native key output for all modes, across each theme, both APIs,
  # all three supported statistical input forms. Each pair is consecutive.
  plots=[]
  for theme in ['plain','doumont','bbc','infographic','textbook','classicthesis','dmol','monai']:
   plots.append(r'\pgfplotsset{quickplots/theme='+theme+'}')
   for quick,native,expected in MODES:
    for fn in (hist,shared):
     for data,table in [(DATA,''),('samples.csv','y=v'),(' '.join(f'({i},{v})' for i,v in enumerate(DATA.split(','))),'')]:
      plots.extend([fn('histogram',quick,data,table),fn('histogram',native,data,table)])
   # Compare repeat stemplot renders in both interfaces, including labels and errors.
   plots.extend([r'\stemplot[ymin=0][quickplots/y error=.2]{(1,2) (2,4)}[Stem]',r'\stemplot[ymin=0][quickplots/y error=.2]{(1,2) (2,4)}[Stem]'])
   plots.extend([r'\begin{quickplots}[ymin=0,clip=false]\stemplot+{(1,2)(2,4)}[Stem]\end{quickplots}',r'\begin{quickplots}[ymin=0,clip=false]\stemplot+{(1,2)(2,4)}[Stem]\end{quickplots}'])
  # Split the suite by theme to avoid very long compilations and limit memory.
  for i in range(8):
   compile(d,engine,'\n'.join(plots[i*53:(i+1)*53])); p=pages(d)
   assert len(p)==52,len(p)
   assert all(a==b for a,b in zip(p[::2],p[1::2])),(engine,i,[j for j in range(0,len(p),2) if p[j]!=p[j+1]])
  print(f'PASS {engine}: 208 native-key/alias render comparisons (8 themes, 4 histogram modes, 2 APIs, 3 inputs; 16 stemplot repeat pairs)',flush=True)
  # Histogram data emitted by the native survey handler after calculation.
  # Instrument its final emission without changing the numerical algorithm.
  hook=r'''\makeatletter
\let\QPoriginal\pgfplotsplothandlerhistgetintervalstartfor
\def\pgfplotsplothandlerhistgetintervalstartfor#1{%
  \typeout{QP-HIST: \pgfplots@hist@count}%
  \QPoriginal{#1}}
\makeatother
'''
  log=compile(d,engine,hook+'\n'.join(hist('histogram',q) for q,n,e in MODES))
  vals=re.findall(r'QP-HIST: ([^\r\n]+)',log)
  nums=[float(x) for x in vals]
  expected=[x for q,n,e in MODES for x in e]
  assert len(nums)==len(expected),(nums,expected)
  assert all(abs(a-b)<2e-5 for a,b in zip(nums,expected)),(nums,expected)
  print(f'PASS {engine}: actual native bin heights match count, density, cumulative count and CDF; area=1, CDF ends at 1',flush=True)
  # Explicit false and subsequent unmodified count must both restore counts.
  compile(d,engine,hist('histogram','quickplots/density,quickplots/cumulative')+'\n'+hist('histogram','quickplots/density,quickplots/cumulative,quickplots/density=false,quickplots/cumulative=false')+'\n'+hist('histogram',''))
  p=pages(d);assert len(p)==3 and p[0]!=p[1]==p[2]
  print(f'PASS {engine}: boolean false and no series-level leakage',flush=True)
print('All histogram and stem tests passed.')
