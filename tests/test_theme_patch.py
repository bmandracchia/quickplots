#!/usr/bin/env python3
"""Verify v0.21.0 categorical palettes and retained legacy plot behaviour."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil, subprocess
import fitz
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
HEAD=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,width=7cm,height=5cm}
\begin{document}
'''
PALETTES={'dmol':['444444','1BBC9B','A895BB','F06060','F3B562'], 'monai':['009E93','3E5CAD','D97706','C45478','64748B']}
def compile(d,engine,body):
 (d/'check.tex').write_text(HEAD+body+'\n'+r'\end{document}')
 p=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode','check.tex'],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 assert p.returncode==0,p.stdout[-6000:]
 return fitz.open(d/'check.pdf')
def rgb(c):return tuple(round(v*255) for v in c)
def colors(page,palette):
 wanted={tuple(bytes.fromhex(c)) for c in palette}
 paths=[rgb(p['color']) for p in page.get_drawings() if p['color'] and rgb(p['color']) in wanted and p['rect'].width>40 and p['width']>.8]
 return paths
for engine in ('pdflatex','lualatex'):
 with TemporaryDirectory() as tmp:
  d=Path(tmp);shutil.copy(ROOT/LIB,d/LIB)
  for theme,palette in PALETTES.items():
   series=''.join(r'\lineplot+{'+str(i+1)+'}' for i in range(6))
   body=r'\begin{quickplots}[quickplots/theme='+theme+r',domain=0:3,ymin=0,ymax=7]'+series+r'\end{quickplots}'
   raw=r'\pgfplotsset{quickplots/theme='+theme+r'}\begin{tikzpicture}\begin{axis}[domain=0:3,ymin=0,ymax=7]'+series+r'\end{axis}\end{tikzpicture}'
   with compile(d,engine,body+'\n'+raw) as pdf:
    expected=[tuple(bytes.fromhex(c)) for c in palette+[palette[0]]]
    for page in pdf:
     assert colors(page,palette)==expected,(engine,theme,colors(page,palette),expected)
   print(f'PASS {engine}: {theme} exact five-colour cycle and sixth-series wrap in themed and native axes',flush=True)
  body=r'\lineplot[quickplots/theme=doumont,xmin=0,xmax=4,ymin=0,ymax=4,xtick={0,1,2,3,4},ytick={0,1,2,3,4},xlabel=Horizontal,ylabel=Vertical]{(1,1)(3,3)}'
  with compile(d,engine,body+'\n'+body.replace('xlabel=Horizontal','axis line shift=0pt,xlabel=Horizontal')) as pdf:
   def spines(page):
    lines=[(item[1],item[2]) for p in page.get_drawings() if p['color'] and rgb(p['color'])==(115,115,115) for item in p['items'] if item[0]=='l' and abs(item[2]-item[1])>40]
    h=[(a,b) for a,b in lines if abs(a.y-b.y)<.05];v=[(a,b) for a,b in lines if abs(a.x-b.x)<.05]
    assert len(h)==len(v)==1,lines
    return min(abs(a-b) for a in h[0] for b in v[0])
   assert spines(pdf[0])>4,spines(pdf[0])
   assert spines(pdf[1])<.1,spines(pdf[1])
   text=pdf[0].get_text();assert 'Horizontal' in text and 'Vertical' in text,text
  with compile(d,engine,r'\surfaceplot[quickplots/theme=doumont,domain=-2:2,samples=10,samples y=10]{exp(-x^2-y^2)}'+'\n'+r'\lineplot[quickplots/theme=doumont,quickplots/scale=loglog,domain=1:100]{x^2}'+'\n'+r'\filledcontourplot[quickplots/theme=doumont,domain=-2:2,samples=10,samples y=10]{exp(-x^2-y^2)}') as pdf:
   assert len(pdf)==3
   for page in pdf:
    lines=[item for p in page.get_drawings() if p['color'] and rgb(p['color'])==(115,115,115) for item in p['items'] if item[0]=='l' and abs(item[2]-item[1])>25]
    assert len(lines)>=2,lines
  print(f'PASS {engine}: Doumont visible separated spines, native zero-shift override, log axes, perspective surface and filled contour',flush=True)
  data='{1,2,2,3,3,4,5,6}'
  for modes in [('density',),('cumulative',),('density','cumulative')]:
   options=[','.join('quickplots/'+m for m in modes),'hist={'+','.join(modes)+'}',','.join('hist/'+m for m in modes)]
   with compile(d,engine,'\n'.join(r'\histogram[]['+o+']'+data for o in options)) as pdf:
    renders=[p.get_pixmap(matrix=fitz.Matrix(2,2)).samples for p in pdf];assert len(renders)==3 and renders[0]==renders[1]==renders[2],modes
  print(f'PASS {engine}: grouped native, individual native, and quickplots histogram keys render identically in all three modes',flush=True)
