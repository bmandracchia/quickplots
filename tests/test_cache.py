#!/usr/bin/env python3
"""Functional caching tests; no timing benchmarks."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil, hashlib
ROOT=Path(__file__).resolve().parents[1]
LIB='tikzlibrarypgfplots.quickplots.code.tex'
BODY=r'''
\lineplot[quickplots/filename=curve,domain=0:3]{x^2}
\par\lineplot[quickplots/filename=data]{data.csv}
\par\lineplot[quickplots/filename=dependency,quickplots/dependencies={extra.dat}]{x}
\par\begin{quickplots}[quickplots/filename=shared,width=7cm,height=5cm,domain=0:3]
  \lineplot+{x^2}\lineplot+{2*x}\legend{A,B}
\end{quickplots}
\par\begin{quickgroups}[quickplots/filename=group,group style={group size=2 by 1},width=4cm,height=3cm]
  \nextgroupplot\lineplot+{x^2}
  \nextgroupplot\scatterplot+{data.csv}
\end{quickgroups}
\par\surfaceplot[quickplots/filename=surface,samples=5,domain=-2:2]{x*y}
\par\lineplot{(0,0) (1,1)}
\par\begin{tikzpicture}\draw (0,0)--(1,1);\end{tikzpicture}
'''
HEAD=r'''\documentclass{article}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/cache=MODE,quickplots/theme=THEME}
\begin{document}
'''
def run(d,cmd):
    p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert p.returncode==0,p.stdout[-6000:]
    return p.stdout

def compile(d,engine,shell=False):
    return run(d,[engine,'-shell-escape' if shell else '-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'])

def stamp(d):
    return {p.stem:(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()) for p in (d/'figures').glob('*.pdf')}
def change(d,old,new):
    p=d/'main.tex';s=p.read_text();assert old in s;p.write_text(s.replace(old,new,1))
def setup(d,mode):
    (d/'figures').mkdir();shutil.copy(ROOT/LIB,d/LIB)
    (d/'main.tex').write_text(HEAD.replace('MODE',mode).replace('THEME','plain')+BODY+r'\end{document}')
    (d/'data.csv').write_text('x,y\n0,0\n1,2\n2,3\n');(d/'extra.dat').write_text('a\n')
for engine in ('pdflatex','lualatex'):
    with TemporaryDirectory(prefix='qp-cache-') as tmp:
        d=Path(tmp);setup(d,'auto');compile(d,engine,True);a=stamp(d)
        assert set(a)=={'curve','data','dependency','shared','group','surface','main-quickplot-7'},a.keys()
        compile(d,engine);assert stamp(d)==a
        print(f'PASS {engine}: standalone 2D/3D, shared/group axes, named and generated names; native unnamed picture stays inline; reuse with shell escape disabled',flush=True)
        (d/'data.csv').write_text('x,y\n0,0\n1,4\n2,5\n');compile(d,engine,True);b=stamp(d)
        assert {k for k in a if a[k]!=b[k]}=={'data','group'},(a,b)
        (d/'extra.dat').write_text('b\n');compile(d,engine,True);c=stamp(d)
        assert {k for k in b if b[k]!=c[k]}=={'dependency'}
        change(d,'width=4cm,height=3cm','width=5cm,height=3cm');compile(d,engine,True);e=stamp(d)
        assert {k for k in c if c[k]!=e[k]}=={'group'}
        change(d,'domain=0:3]{x^2}','domain=0:3]{x^3}');compile(d,engine,True);f=stamp(d)
        assert {k for k in e if e[k]!=f[k]}=={'curve'}
        change(d,'quickplots/filename=curve,','quickplots/filename=curve,quickplots/force remake=true,');compile(d,engine,True);g=stamp(d)
        compile(d,engine,True);h=stamp(d);assert {k for k in g if g[k]!=h[k]}=={'curve'}
        change(d,'quickplots/theme=plain','quickplots/theme=bbc');compile(d,engine,True);i=stamp(d)
        assert all(h[k]!=i[k] for k in h)
        print(f'PASS {engine}: CSV edits selectively invalidate standalone/group; explicit dependency; group option edits; plot edit; force remake; theme changes',flush=True)
    with TemporaryDirectory(prefix='qp-make-') as tmp:
        d=Path(tmp);setup(d,'manual');compile(d,engine);assert not stamp(d)
        run(d,['make','-j2','-f','main.makefile']);a=stamp(d);assert len(a)==7
        compile(d,engine);run(d,['make','-j2','-f','main.makefile']);assert stamp(d)==a
        (d/'data.csv').write_text('x,y\n0,0\n1,8\n2,9\n');compile(d,engine);run(d,['make','-j2','-f','main.makefile']);b=stamp(d)
        assert {k for k in a if a[k]!=b[k]}=={'data','group'}
        compile(d,engine)
        print(f'PASS {engine}: no-shell-escape Make build, reuse and CSV invalidation',flush=True)
    with TemporaryDirectory(prefix='qp-off-') as tmp:
        d=Path(tmp);setup(d,'off');compile(d,engine);assert not stamp(d)
        print(f'PASS {engine}: default/off inline, no external PDFs',flush=True)
print('All cache tests passed.',flush=True)
