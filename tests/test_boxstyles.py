#!/usr/bin/env python3
"""Check boxplot styles, native statistics, and actual observation overlays."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil, re, collections, sys
import fitz
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
THEMES=['plain','doumont','bbc','infographic','textbook','classicthesis','dmol','monai']
DATA='-30,1,2,3,4,5,6,7,8,9,10,40'
HEAD=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepackage{pgfplotstable}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\begin{document}
'''
# Log the actual measured values delivered to the marker drawing function.
HOOK=r'''\makeatletter
\let\QPdrawobs\qpp@box@drawobservation
\def\qpp@box@drawobservation#1#2{\typeout{QP-OBS: \qpp@boxstyle:#1}\QPdrawobs{#1}{#2}}
\makeatother
'''
def run(d,engine,body,ok=True):
 (d/'check.tex').write_text(HEAD+body+'\n'+r'\end{document}')
 p=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode','check.tex'],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
 if ok: assert p.returncode==0,p.stdout[-6000:]
 else: assert p.returncode!=0,p.stdout[-6000:]
 return p.stdout

def pages(d):
 with fitz.open(d/'check.pdf') as doc:
  return [(p.rect,p.get_pixmap(matrix=fitz.Matrix(2,2)).samples) for p in doc]

def check_obs(log,expected):
 got=collections.defaultdict(list)
 for st,val in re.findall(r'QP-OBS: (\d+):([^\r\n]+)',log): got[int(st)].append(float(val))
 assert {k:sorted(v) for k,v in got.items()}=={k:sorted(v) for k,v in expected.items()},got

for engine in sys.argv[1:] or ('pdflatex','lualatex'):
 with TemporaryDirectory() as t:
  d=Path(t);shutil.copy(ROOT/LIB,d/LIB)
  (d/'data.csv').write_text('v\n'+'\n'.join(DATA.split(','))+'\n')
  # The same data are supplied in four ways, including a table already loaded in memory.
  for inp,tab in [(DATA,''),(' '.join(f'(0,{v})' for v in DATA.split(',')),''),('data.csv','y=v'),(r'\sampletable','y=v')]:
   body=HOOK+r'\pgfplotstableread[col sep=comma]{data.csv}\sampletable'+'\n'
   for st in (4,6,7,9): body+=r'\boxplot[boxstyle='+str(st)+'][ ]['+tab+']{'+inp+'}\n'
   log=run(d,engine,body)
   check_obs(log,{4:list(range(1,11)),6:list(range(1,11)),7:list(range(1,11)),9:[-30,*range(1,11),40]})
  print(f'PASS {engine}: exact measured observations in styles 4,6,7,9 (raw samples, coordinates, CSV, preloaded table)',flush=True)
  for theme in THEMES:
   body=r'\pgfplotsset{quickplots/theme='+theme+'}\n'
   body+=r'\boxplot{'+DATA+'}\n'+r'\boxplot[boxstyle=0]{'+DATA+'}\n'
   for st in range(1,10):
    body+=r'\boxplot[boxstyle='+str(st)+']{'+DATA+'}\n'
    body+=r'\boxplot[][quickplots/boxstyle='+str(st)+']{'+DATA+'}\n'
   run(d,engine,body);p=pages(d);assert len(p)==20,len(p)
   assert all(a==b for a,b in zip(p[::2],p[1::2])),(engine,theme,[i for i in range(0,len(p),2) if p[i]!=p[i+1]])
   body=r'\pgfplotsset{quickplots/theme='+theme+'}\n'
   for st in range(10):
    body+=r'\begin{quickplots}[boxstyle='+str(st)+r']\boxplot+{'+DATA+r'}\boxplot+{2,3,4,5,6,7,8,9,10}\end{quickplots}'+'\n'
   run(d,engine,body);assert len(pages(d))==10
   print(f'PASS {engine}: {theme}, styles 0--9, standalone key aliases and shared axes',flush=True)
  log=run(d,engine,HOOK+r'\begin{quickplots}[boxstyle=4]\boxplot+{'+DATA+r'}\boxplot+[boxstyle=0]{'+DATA+r'}\boxplot+[boxstyle=6]{'+DATA+r'}\boxplot+{'+DATA+r'}\end{quickplots}')
  check_obs(log,{4:list(range(1,11))*2,6:list(range(1,11))})
  log=run(d,engine,HOOK+r'\begin{quickgroups}[group style={group size=2 by 1}]\nextgroupplot[boxstyle=4]\boxplot+{'+DATA+r'}\nextgroupplot[boxstyle=9]\boxplot+{'+DATA+r'}\end{quickgroups}')
  check_obs(log,{4:list(range(1,11)),9:[-30,*range(1,11),40]})
  log=run(d,engine,r'\boxplot[boxstyle=10]{1,2,3}',ok=False);assert 'Unknown boxstyle' in log
  run(d,engine,r'\boxplot[quickplots/draft=true,boxstyle=4]{missing.csv}')
  print(f'PASS {engine}: per-series and panel scope, invalid selector, draft bypass',flush=True)
print('All boxstyle checks passed.')
