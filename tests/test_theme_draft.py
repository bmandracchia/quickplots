#!/usr/bin/env python3
"""Functional tests for the two new themes and picture-wide draft mode; no benchmarks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess, shutil, hashlib, re, argparse
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
HEAD=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
'''
DATA={
 'lineplot':'(1,1) (2,4) (3,2)', 'smoothplot':'(1,1) (2,4) (3,2)',
 'constantplot':'(1,1) (2,4) (3,2)', 'barplot':'(1,1) (2,4) (3,2)',
 'histogram':'1,2,2,3,3,4,5,6', 'boxplot':'1,2,2,3,3,4,5,8',
 'combplot':'(1,1) (2,4) (3,2)', 'areaplot':'(1,1) (2,4) (3,2)',
 'scatterplot':'(1,1) (2,4) (3,2)', 'lineplot3':'(0,0,0) (1,1,1) (2,2,3)',
 'scatterplot3':'(0,0,0) (1,1,1) (2,2,3)', 'meshplot':'exp(-x^2-y^2)',
 'surfaceplot':'x*y', 'contourplot':'prepared-contours.dat', 'filledcontourplot':'exp(-x^2-y^2)'}
PRESET={'barplot':'bar','histogram':'histogram','boxplot':'box','areaplot':'area','lineplot3':'line3', 'scatterplot3':'scatter3','meshplot':'mesh','surfaceplot':'surface','contourplot':'contour','filledcontourplot':'filledcontour'}
PALETTES={'dmol':['444444','1BBC9B','A895BB','F06060','F3B562'], 'monai':['009E93','3E5CAD','05789E','8056B3','64748B']}
def run(d,cmd,ok=True):
 p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 assert (p.returncode==0)==ok,p.stdout[-6000:]
 return p.stdout
def compile(d,engine,content,shell=False,ok=True):
 (d/'main.tex').write_text(content)
 return run(d,[engine,'-shell-escape' if shell else '-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],ok)
def doc(body,pre=''):
 return HEAD+pre+'\n'+r'\begin{document}'+'\n'+body+'\n'+r'\end{document}'
def pixels(d):
 run(d,['pdftoppm','-r','144','-singlefile','main.pdf','image'])
 b=(d/'image.ppm').read_bytes().split(b'\n',3)[-1];return Counter(zip(b[::3],b[1::3],b[2::3]))
def stamp(d):
 return {p.name:(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()) for p in (d/'figures').glob('*.pdf')}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--engine',choices=['pdflatex','lualatex'])
parser.add_argument('--theme',choices=['dmol','monai'])
parser.add_argument('--plots-only',action='store_true')
parser.add_argument('--checks-only',action='store_true')
args=parser.parse_args()
for engine in ([args.engine] if args.engine else ('pdflatex','lualatex')):
 with TemporaryDirectory(prefix='qp15-') as tmp:
  d=Path(tmp);shutil.copy(ROOT/LIB,d/LIB);shutil.copy(ROOT/'tests/prepared-contours.dat',d/'prepared-contours.dat')
  if not args.checks_only:
   # 2 themes x 15 types x 2 APIs; each complete picture is independent.
   plots=[]
   for theme in ([args.theme] if args.theme else PALETTES):
    for command,data in DATA.items():
     ax=f'quickplots/theme={theme},width=5cm,height=4cm,domain=-2:2,samples=9,samples y=9'
     opt='quickplots/contour backend=prepared' if command=='contourplot' else ''
     plots.append('\\'+command+'['+ax+']['+opt+']{'+data+'}')
     preset=(',quickplots/axis preset='+PRESET[command]) if command in PRESET else ''
     plots.append(r'\begin{quickplots}['+ax+preset+']\\'+command+'+['+opt+']{'+data+'}'+r'\end{quickplots}')
   compile(d,engine,doc('\n'.join(plots)))
   assert int(re.search(r'Pages:\s+(\d+)',run(d,['pdfinfo','main.pdf'])).group(1))==len(plots)
   print(f'PASS {engine}: {len(plots)} new theme/type/API combinations ({args.theme or "both themes"})',flush=True)
  if args.plots_only: continue
  for theme,palette in PALETTES.items():
   body=r'\begin{quickplots}[quickplots/theme='+theme+',domain=0:3,width=8cm,height=6cm,quickplots/legend=auto]'+''.join(r'\lineplot+{'+str(i+1)+'}' for i in range(6))+r'\legend{A,B,C,D,E,F}\end{quickplots}'
   compile(d,engine,doc(body));colors=pixels(d)
   for c in palette:
    rgb=tuple(bytes.fromhex(c));assert colors[rgb]>30,(theme,c,colors[rgb])
   print(f'PASS {engine}: {theme} all five exact rendered cycle colours',flush=True)
  # All draft commands, grouped and shared axes deliberately contain bad data.
  bad='\n'.join('\\'+cmd+'[quickplots/filename='+cmd+']{missing.csv}' for cmd in DATA)
  bad+=r'''\begin{quickplots}[quickplots/filename=shared]\undefinedmacro\end{quickplots}
\begin{quickgroups}[group style={group size=2 by 2,horizontal sep=1cm,vertical sep=2cm},quickplots/filename=group,width=4cm,height=3cm]\undefinedmacro\end{quickgroups}
\lineplot[quickplots/draft=false,domain=0:3]{x^2}'''
  # article mode avoids standalone treating each placeholder as text between pictures.
  article=doc(bad,r'\pgfplotsset{quickplots/draft=true}').replace(r'\documentclass[tikz,border=4pt]{standalone}',r'\documentclass{article}')
  compile(d,engine,article);text=run(d,['pdftotext','main.pdf','-']);assert text.count('Quickplots draft')==17,text
  print(f'PASS {engine}: all 15 standalone commands and both environments skip missing files/undefined body; local final override',flush=True)
  # Exact outer dimensions, including the frame, for explicit and group boxes.
  sizes=r'''\newsavebox{\testbox}
\sbox{\testbox}{\lineplot[quickplots/draft,width=6cm,height=4cm]{missing.csv}}
\ifdim\wd\testbox=6cm\else\errmessage{Incorrect draft width}\fi
\ifdim\dimexpr\ht\testbox+\dp\testbox\relax=4cm\else\errmessage{Incorrect draft height}\fi
\usebox{\testbox}
\sbox{\testbox}{\begin{quickgroups}[quickplots/draft,group style={group size=2 by 2,horizontal sep=1cm,vertical sep=1cm},width=4cm,height=3cm]\undefinedmacro\end{quickgroups}}
\ifdim\wd\testbox<\dimexpr9cm-4sp\relax\errmessage{Incorrect group width}\fi
\ifdim\wd\testbox>\dimexpr9cm+4sp\relax\errmessage{Incorrect group width}\fi
\ifdim\dimexpr\ht\testbox+\dp\testbox\relax<\dimexpr7cm-4sp\relax\errmessage{Incorrect group height}\fi
\ifdim\dimexpr\ht\testbox+\dp\testbox\relax>\dimexpr7cm+4sp\relax\errmessage{Incorrect group height}\fi
\usebox{\testbox}
\sbox{\testbox}{\surfaceplot[quickplots/draft,quickplots/draft width=5cm,quickplots/draft height=3cm]{missing.csv}}
\ifdim\wd\testbox=5cm\else\errmessage{Incorrect override width}\fi
\ifdim\dimexpr\ht\testbox+\dp\testbox\relax=3cm\else\errmessage{Incorrect override height}\fi
\usebox{\testbox}'''
  compile(d,engine,doc(sizes).replace(r'\documentclass[tikz,border=4pt]{standalone}',r'\documentclass{article}'))
  print(f'PASS {engine}: exact explicit, group and placeholder-override dimensions',flush=True)
  # Cache generated normally, then draft on without shell escape: no reuse,
  # no regeneration. Return to final and verify existing cached PDFs reused.
  (d/'figures').mkdir(); final=doc(r'\lineplot[quickplots/filename=one]{x^2}\lineplot{x^3}',r'\pgfplotsset{quickplots/cache=auto,quickplots/theme=monai}').replace(r'\documentclass[tikz,border=4pt]{standalone}',r'\documentclass{article}')
  compile(d,engine,final,True);initial=stamp(d);assert len(initial)==2,initial
  drafting=final.replace(r'\begin{document}',r'\pgfplotsset{quickplots/draft=true}\begin{document}')
  compile(d,engine,drafting);assert stamp(d)==initial
  assert run(d,['pdftotext','main.pdf','-']).count('Quickplots draft')==2
  compile(d,engine,final);assert stamp(d)==initial
  # Draft an earlier picture but keep the subsequent auto-generated name.
  compile(d,engine,final.replace('quickplots/filename=one','quickplots/filename=one,quickplots/draft=true'));assert stamp(d)==initial
  print(f'PASS {engine}: draft bypasses cache, preserves cached files and automatic naming; final reuse without shell escape',flush=True)
print('All theme/draft tests passed.',flush=True)
