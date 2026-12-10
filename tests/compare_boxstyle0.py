import fitz, subprocess, tempfile, shutil, sys
from pathlib import Path
lib='tikzlibrarypgfplots.quickplots.code.tex'
new=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2: raise SystemExit('Usage: python tests/compare_boxstyle0.py /path/to/quickplots-v0.17.4')
old=Path(sys.argv[1]).resolve()
head=r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}\usepgfplotslibrary{quickplots}\pgfplotsset{compat=1.18}
\begin{document}
'''
body=''
for th in ['plain','doumont','bbc','infographic','textbook','classicthesis','dmol','monai']:
 body+=r'\pgfplotsset{quickplots/theme='+th+'}\n'+r'\boxplot{1,2,2,3,4,5,6,16}'+'\n'+r'\begin{quickplots}[xtick={1,2},xticklabels={A,B}]\boxplot+{1,2,2,3,4,5,6,16}\boxplot+{2,3,4,5,6,7,9}\end{quickplots}'+'\n'
body+=r'\end{document}'
for eng in ('pdflatex','lualatex'):
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'test.tex').write_text(head+body)
  outputs=[]
  for root in (old,new):
   shutil.copy(root/lib,d/lib)
   proc=subprocess.run([eng,'-halt-on-error','-interaction=nonstopmode','test.tex'],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert proc.returncode==0,proc.stdout[-5000:]
   with fitz.open(d/'test.pdf') as doc: outputs.append([(p.rect,p.get_pixmap(matrix=fitz.Matrix(2,2)).samples) for p in doc])
  assert len(outputs[0])==16 and outputs[0]==outputs[1],(eng,[i for i,(a,b) in enumerate(zip(*outputs)) if a!=b])
  print('PASS '+eng+': style 0 is pixel-identical to v0.17.4 across eight themes and both interfaces (16 pages)',flush=True)
