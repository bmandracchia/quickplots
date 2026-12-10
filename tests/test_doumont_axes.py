#!/usr/bin/env python3
"""Verify actual PDF spine endpoints, not just successful TeX compilation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil
import fitz
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
HEAD=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/theme=doumont,width=7cm,height=5cm}
\begin{document}
'''
base='xmin=0,xmax=5,ymin=0,ymax=5,xtick={1,2,3,4},ytick={1,2,3,4}'
def plot(opts='',data='(0,0)(5,5)'):
 return r'\lineplot['+base+','+opts+']{'+data+'}'
body='\n'.join([
 plot(),plot('quickplots/doumont axes=connected'),plot(),
 plot('x dir=reverse,y dir=reverse,xtick={4,1,3,2},ytick={4,2,3,1}'),
 r'\lineplot[quickplots/scale=loglog,xmin=.5,xmax=500,ymin=.5,ymax=500,xtick={1,10,100},ytick={1,10,100},minor tick num=0]{(1,1)(100,100)}',
 plot('xtick={-1,1,2,4,6},ytick={-1,1,2,4,6},xtickmin=2,ytickmax=2'),
 r'\lineplot[domain=.3:5.7, xmin=.3,xmax=5.7,ymin=.3,ymax=5.7]{x}',
 r'\barplot[symbolic x coords={A,B,C},xtick=data,ymin=0,ymax=5,ytick={1,2,3,4}]{(A,1)(B,3)(C,4)}',
 plot('xtick={2},ytick=\\empty'),
 r'\pgfplotsset{quickplots/doumont axes=connected}', plot(),plot('quickplots/doumont axes=detached'),plot(),
 r'\pgfplotsset{quickplots/doumont axes=detached}',
 r'\begin{quickgroups}[group style={group size=2 by 1,horizontal sep=1cm},'+base+']'+r'\nextgroupplot\lineplot+{(0,0)(5,5)}\nextgroupplot[quickplots/doumont axes=connected]\lineplot+{(0,0)(5,5)}\end{quickgroups}',
 r'\surfaceplot[domain=-2:2,samples=6,samples y=6,xtick={-1,0,1},ytick={-1,0,1},ztick={0,.5,1}]{exp(-x^2-y^2)}',
 r'\filledcontourplot[domain=-2:2,samples=8,samples y=8,xtick={-1,0,1},ytick={-1,0,1}]{exp(-x^2-y^2)}',
 r'\lineplot[quickplots/theme=plain,xmin=0,xmax=5,ymin=0,ymax=5,xtick={1,2,3,4},ytick={1,2,3,4}]{(0,0)(5,5)}'
])
def lines(page):
 return [(x[1],x[2]) for d in page.get_drawings() if d['color'] and tuple(round(c*255) for c in d['color'])==(115,115,115) for x in d['items'] if x[0]=='l']
def check(ls,connected=False):
 h=[(a,b) for a,b in ls if abs(a.y-b.y)<.04 and abs(a.x-b.x)>10];v=[(a,b) for a,b in ls if abs(a.x-b.x)<.04 and abs(a.y-b.y)>10]
 assert len(h)==len(v)==1,(h,v)
 h=h[0];v=v[0]
 # Tick roots lie on their spines; identify major tick strokes by length.
 xt=[a.x for a,b in ls if abs(a.x-b.x)<.04 and 2.8<abs(a.y-b.y)<3.2 and min(abs(a.y-h[0].y),abs(b.y-h[0].y))<.04]
 yt=[a.y for a,b in ls if abs(a.y-b.y)<.04 and 2.8<abs(a.x-b.x)<3.2 and min(abs(a.x-v[0].x),abs(b.x-v[0].x))<.04]
 assert len(xt)>=2 and len(yt)>=2,(xt,yt)
 if connected:
  assert min(abs(a-b) for a in h for b in v)<.05
  assert min(a.x for a in h)<min(xt)-1 and max(a.x for a in h)>max(xt)+1
 else:
  assert abs(min(a.x for a in h)-min(xt))<.05 and abs(max(a.x for a in h)-max(xt))<.05,(h,xt)
  assert abs(min(a.y for a in v)-min(yt))<.05 and abs(max(a.y for a in v)-max(yt))<.05,(v,yt)
  assert min(abs(a-b) for a in h for b in v)>3
for engine in ('pdflatex','lualatex'):
 with TemporaryDirectory() as tmp:
  d=Path(tmp);shutil.copy(ROOT/LIB,d/LIB);(d/'test.tex').write_text(HEAD+body+'\n'+r'\end{document}')
  p=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode','test.tex'],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  assert p.returncode==0,p.stdout[-6000:]
  with fitz.open(d/'test.pdf') as doc:
   assert len(doc)==16,len(doc)
   for k in (0,2,3,4,5,6,7,10): check(lines(doc[k]))
   for k in (1,9,11):check(lines(doc[k]),True)
   assert not any(abs(a-b)>10 for a,b in lines(doc[8]))
   ls=lines(doc[12]);mid=doc[12].rect.width/2;check([(a,b) for a,b in ls if max(a.x,b.x)<mid]);check([(a,b) for a,b in ls if min(a.x,b.x)>mid],True)
   assert sum(abs(a-b)>10 for a,b in lines(doc[13]))>=3
   assert sum(abs(a-b)>10 for a,b in lines(doc[14]))>=2
   assert not lines(doc[15]) # no Doumont grey spines on plain theme
  print(f'PASS {engine}: explicit, automatic, filtered, reversed, logarithmic and symbolic ticks; empty/single ticks; connected/global/local and grouped modes; surface/contour; plain theme isolation',flush=True)
