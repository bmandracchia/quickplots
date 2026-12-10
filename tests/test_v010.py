#!/usr/bin/env python3
"""Theme cycles, axis presets, group isolation, and 3D plot tests; no timing."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import subprocess, shutil, os
ROOT=Path(__file__).resolve().parents[1]

def run(cmd,cwd,ok=True):
    p=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert (p.returncode==0)==ok,p.stdout
    return p.stdout

def compile(engine,cwd,name,source,flags='',ok=True):
    return run([engine,'-interaction=nonstopmode','-halt-on-error',f'-jobname={name}',flags+r'\input{'+source+'}'],cwd,ok)

def raster(cwd,name):
    run(['pdftoppm','-r','144',name+'.pdf',name],cwd)
    return [p.read_bytes() for p in sorted(cwd.glob(name+'-*.ppm'),key=lambda p:int(p.stem.rsplit('-',1)[1]))]

def colors(ppm):
    _,dims,_,rgb=ppm.split(b'\n',3)
    return Counter(zip(rgb[::3],rgb[1::3],rgb[2::3]))

with TemporaryDirectory(prefix='qp-v010-') as tmp:
    d=Path(tmp)
    shutil.copy(ROOT/'tikzlibrarypgfplots.quickplots.code.tex',d)
    shutil.copy(ROOT/'examples/three-d-gallery.tex',d)
    shutil.copytree(ROOT/'tests',d/'tests')
    for engine in ('pdflatex','lualatex'):
        compile(engine,d,'cycles-'+engine,'tests/cycles.tex')
        a=raster(d,'cycles-'+engine)
        assert len(a)==9
        for i in [0,1,2]:
            c=colors(a[i]); assert all(c[x]>8 for x in [(215,57,51),(51,51,51),(68,126,150)]),(i,c.most_common(10))
        print(f'PASS {engine}: BBC line, scatter and bar series use successive theme colours, including raw axis',flush=True)
        c=colors(a[3]); assert c[(255,0,255)]>10 and c[(0,255,255)]>10
        c=colors(a[4]); assert c[(215,57,51)]>20 and c[(68,126,150)]==0
        print(f'PASS {engine}: custom cycles and cycle opt-out',flush=True)
        c=colors(a[5]); assert all(c[x]>8 for x in [(246,246,246),(238,236,232),(5,86,95),(0,0,255),(255,0,0)])
        assert colors(a[6])[(238,236,232)]>1000 and a[7]!=a[6]
        assert colors(a[8])[(246,246,246)]>1000 and colors(a[8])[(215,57,51)]>10
        print(f'PASS {engine}: independent panel themes, local standalone theme, horizontal boxes, restoration',flush=True)
        compile(engine,d,'native-'+engine,'tests/three-d.tex',r'\def\NativePlot{1}')
        compile(engine,d,'three-'+engine,'tests/three-d.tex')
        native=raster(d,'native-'+engine); quick=raster(d,'three-'+engine)
        assert len(native)==len(quick)==7
        for i,k in enumerate(['coordinate 3D line','parametric 3D line','CSV 3D scatter','CSV mesh','surface','prepared contour','filled contour']):
            assert native[i]==quick[i], f'{engine}: mismatch for {k}'
            print(f'PASS {engine}: {k} matches equivalent native PGFPlots',flush=True)
        compile(engine,d,'gallery-'+engine,'three-d-gallery.tex')
        info=run(['pdfinfo',f'gallery-{engine}.pdf'],d)
        assert any(line.startswith('Pages:') and line.split()[-1]=='8' for line in info.splitlines())
        print(f'PASS {engine}: all 48 3D theme/type combinations, '+('calculated contour lines (Lua)' if engine=='lualatex' else 'prepared contour lines'),flush=True)
        (d/'bad-axis.tex').write_text(r'\documentclass{article}\usepackage{pgfplots}\usepgfplotslibrary{quickplots}\begin{document}\begin{quickplots}\lineplot+[width=5cm]{x^2}\end{quickplots}\end{document}')
        log=compile(engine,d,'bad-axis','bad-axis.tex',ok=False)
        assert 'Axis-wide option' in log, log
        print(f'PASS {engine}: misplaced axis-wide option rejected with clear diagnostic',flush=True)
print('All v0.10.0 tests passed.')
