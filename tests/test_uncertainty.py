#!/usr/bin/env python3
"""Functional uncertainty regressions (no performance benchmark)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess, shutil, re, argparse
from PIL import Image, ImageChops
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
HEAD=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots,pgfplotstable}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/theme=plain,width=7cm,height=5cm}
'''
DATA='(1,2) (2,4) (3,6)'
ERR='(1,2) +- (0,.2) (2,4) +- (0,.4) (3,6) +- (0,.5)'
ASYM='(1,2) += (0,.3) -= (0,.1) (2,4) += (0,.4) -= (0,.2) (3,6) += (0,.5) -= (0,.3)'
THEMES=['plain','doumont','bbc','infographic','textbook','classicthesis','dmol','monai']
BARS=['lineplot','smoothplot','constantplot','barplot','stemplot','areaplot','scatterplot']
BANDS=['lineplot','smoothplot','constantplot','scatterplot']
AX=r'\begin{quickplots}[xmin=.5,xmax=3.5,ymin=0,ymax=8]'
def run(d,cmd):
 p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
 assert p.returncode==0,p.stdout[-6000:]
 return p.stdout

def compile(d,engine,body,pre=''):
 (d/'main.tex').write_text(HEAD+pre+'\n'+r'\begin{document}'+'\n'+body+'\n'+r'\end{document}')
 return run(d,[engine,'-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'])

def imgs(d):
 for old in d.glob('page-*.png'):old.unlink()
 run(d,['pdftoppm','-r','144','-png','main.pdf','page'])
 return [Image.open(p).convert('RGB') for p in sorted(d.glob('page-*.png'))]

def native(opt,data,table=False):
 return AX+r'\addplot+[only marks,mark=*,mark size=2pt,'+opt+'] '+data+';'+r'\end{quickplots}'

def qp(data,opt='',table=''):
 return AX+r'\scatterplot+['+opt+']['+table+']{'+data+'}'+r'\end{quickplots}'

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--engine',choices=['pdflatex','lualatex'])
parser.add_argument('--checks-only',action='store_true')
a=parser.parse_args()
for engine in ([a.engine] if a.engine else ('pdflatex','lualatex')):
 with TemporaryDirectory(prefix='qp16-') as tmp:
  d=Path(tmp);shutil.copy(ROOT/LIB,d/LIB)
  (d/'data.csv').write_text('x,y,dy\n1,2,.2\n2,4,.4\n3,6,.5\n')
  (d/'asym.csv').write_text('x,y,dy_lower,dy_upper\n1,2,.1,.3\n2,4,.2,.4\n3,6,.3,.5\n')
  (d/'measurements.csv').write_text('x,y,Std\n1,2,.2\n2,4,.4\n3,6,.5\n')
  (d/'input').mkdir(); shutil.copy(d/'data.csv',d/'input'/'search.csv')
  # Native comparison pairs for all documented forms of error bars.
  Y='error bars/y dir=both,error bars/y explicit'
  pairs=[
   ('automatic coordinate errors',qp(ERR),native(Y,'coordinates {'+ERR+'}')),
   ('native asymmetric coordinate errors',qp(ASYM),native(Y,'coordinates {'+ASYM+'}')),
   ('explicit direction',qp(ERR,'quickplots/error bars=y'),native(Y,'coordinates {'+ERR+'}')),
   ('fixed absolute',qp(DATA,'quickplots/y error=.4'),native('error bars/y dir=both,error bars/y fixed=.4','coordinates {'+DATA+'}')),
   ('fixed relative',qp(DATA,'quickplots/y relative error=.1'),native('error bars/y dir=both,error bars/y fixed relative=.1','coordinates {'+DATA+'}')),
   ('fixed x and y',qp(DATA,'quickplots/x error=.2,quickplots/y error=.4'),native('error bars/x dir=both,error bars/x fixed=.2,error bars/y dir=both,error bars/y fixed=.4','coordinates {'+DATA+'}')),
   ('automatic CSV header',qp('data.csv'),native(Y,'table[col sep=comma,y error=dy]{data.csv}')),
   ('asymmetric CSV header',qp('asym.csv'),native(Y,'table[col sep=comma,y error minus=dy_lower,y error plus=dy_upper]{asym.csv}')),
   ('explicit column mapping',qp('measurements.csv','','y error=Std'),native(Y,'table[col sep=comma,y error=Std]{measurements.csv}')),
   ('automatic table search path',qp('search.csv','','search path={input}'),native(Y,'table[col sep=comma,search path={input},y error=dy]{search.csv}')),
   ('automatic inline header',qp(r'x y dy\\1 2 .2\\2 4 .4\\3 6 .5\\'),native(Y,r'table[row sep=\\,y error=dy]{x y dy\\1 2 .2\\2 4 .4\\3 6 .5\\}')),
   ('preloaded table header',qp(r'\mydata'),native(Y,r'table[y error=dy]{\mydata}')),
   ('native explicit settings',qp(ERR,'error bars/.cd,y dir=both,y explicit'),native(Y,'coordinates {'+ERR+'}')),
   ('disable automatic errors',qp(ERR,'quickplots/error bars=none'),native('','coordinates {'+DATA+'}')),
  ]
  compile(d,engine,'\n'.join(q for _,a,b in pairs for q in (a,b)),r'\pgfplotstableread[col sep=comma]{data.csv}\mydata')
  images=imgs(d); assert len(images)==2*len(pairs),len(images)
  for i,(name,_,__) in enumerate(pairs):
   x,y=images[2*i:2*i+2];assert x.size==y.size and ImageChops.difference(x,y).getbbox() is None,(engine,name,x.size,y.size)
   print(f'PASS {engine}: {name} pixel-identical to native PGFPlots at 144 dpi',flush=True)
  # Verify band fill, central line, one legend entry per series and cycle.
  body=r'''\begin{quickplots}[quickplots/theme=monai,domain=1:4,ymin=0,ymax=10]
\lineplot+[quickplots/band=.5]{x}
\lineplot+[quickplots/relative band=.1]{2*x}
\lineplot+{2*x+1}
\legend{Absolute,Relative,No uncertainty}
\end{quickplots}'''
  compile(d,engine,body);im=imgs(d)[0];colors=Counter(im.getdata())
  for rgb in [(0,158,147),(62,92,173),(217,119,6)]:assert colors[rgb]>5,(rgb,colors[rgb])
  # 20% composited fill over pale MONAI background.
  for rgb in [(198,231,231),(211,218,236)]:
   assert sum(n for c,n in colors.items() if max(abs(c[j]-rgb[j]) for j in range(3))<=5)>30,(rgb,colors.most_common(15))
  text=run(d,['pdftotext','main.pdf','-']);assert all(text.count(x)==1 for x in ['Absolute','Relative','No uncertainty']),text
  print(f'PASS {engine}: two band fills and three successive series colours; one legend entry per series',flush=True)
  # Fixed errors inherited from axis and overridden locally; logarithmic,
  # reversed axes, gaps and custom band style exercise the native transforms.
  body=r'''\lineplot[domain=0:3,quickplots/y error=.4]{x^2}
\lineplot[quickplots/scale=loglog,domain=1:10][quickplots/relative band=.1]{x^2}
\lineplot[x dir=reverse,y dir=reverse][quickplots/band=.3]{(1,2) (2,4) (3,6)}
\lineplot[unbounded coords=jump][quickplots/band=.3]{(1,2) (2,4) (3,nan) (4,3) (5,4)}
\lineplot[][quickplots/uncertainty=band]{asym.csv}
\constantplot[][quickplots/band=.3]{(1,2) (2,4) (3,3)}
\lineplot[][quickplots/band=.5,quickplots/band opacity=.35,quickplots/band style={fill=red}]{(1,2) (2,4) (3,3)}
\begin{quickplots}[quickplots/y error=.2]\scatterplot+{(1,2) (2,3)}\scatterplot+[quickplots/error bars=none]{(1,4) (2,5)}\end{quickplots}'''
  compile(d,engine,body);assert len(imgs(d))==8
  print(f'PASS {engine}: inherited/local settings, log and reversed scales, explicit gaps, asymmetric/step bands and custom fill',flush=True)
  # Render a controlled gap: the central column must be white, not a
  # bridge between the two runs. This catches a stream-start/end bug.
  gap=r"""\lineplot[quickplots/theme=monai,axis lines=none,grid=none,
    axis background/.style={fill=white},xtick=\empty,ytick=\empty,
    scale only axis,width=6cm,height=3cm,xmin=0,xmax=6,ymin=0,ymax=5,
    unbounded coords=jump][quickplots/band=.3]{(1,2) (2,4) (3,nan) (4,3) (5,4)}"""
  compile(d,engine,gap);im=imgs(d)[0]
  center=im.crop((im.width//2-2,0,im.width//2+2,im.height))
  assert all(min(c)>=245 for c in center.getdata()),'Band crosses an explicit NaN gap'
  print(f'PASS {engine}: explicit NaN gap remains visually empty',flush=True)
  if not a.checks_only:
   plots=[]
   for theme in THEMES:
    for cmd in BARS:
     for composable in (False,True):
      ax='quickplots/theme='+theme+',width=5cm,height=4cm'
      if composable:
       if cmd=='barplot':ax+=',ybar'
       plots.append(r'\begin{quickplots}['+ax+']\\'+cmd+'+{'+ERR+'}'+r'\end{quickplots}')
      else:plots.append('\\'+cmd+'['+ax+']{'+ERR+'}')
    for cmd in BANDS:
     for composable in (False,True):
      ax='quickplots/theme='+theme+',width=5cm,height=4cm'
      if composable:plots.append(r'\begin{quickplots}['+ax+']\\'+cmd+'+[quickplots/band=.3]{'+DATA+'}'+r'\end{quickplots}')
      else:plots.append('\\'+cmd+'['+ax+'][quickplots/band=.3]{'+DATA+'}')
   compile(d,engine,'\n'.join(plots));pages=int(re.search(r'Pages:\s+(\d+)',run(d,['pdfinfo','main.pdf'])).group(1));assert pages==len(plots),(pages,len(plots))
   print(f'PASS {engine}: {pages} error-bar/band plot/theme/interface combinations',flush=True)
