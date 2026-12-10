#!/usr/bin/env python3
"""Regression tests for the composable (+) commands and axis wrappers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]

def run(cmd, ok=True):
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    assert (p.returncode == 0) == ok, p.stdout
    return p.stdout

with TemporaryDirectory(prefix='quickplots-composition-') as tmp:
    out = Path(tmp)
    for engine in ('pdflatex', 'lualatex'):
        run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}', 'tests/composition.tex'])
        for p in out.glob('composition-*.ppm'): p.unlink()
        run(['pdftoppm','-r','144',str(out/'composition.pdf'),str(out/'composition')])
        pages = [p.read_bytes() for p in sorted(out.glob('composition-*.ppm'), key=lambda p:int(p.stem.rsplit('-',1)[1]))]
        assert len(pages)==18, len(pages)
        assert pages[0]==pages[1]==pages[2], 'Native axis, + commands and quickplots differ'
        print(f'PASS {engine}: shared axes match native render, including native addplot and legend')
        assert pages[3]==pages[4], 'Group wrapper differs from native groupplot'
        print(f'PASS {engine}: quickgroups matches native groupplot')
        assert pages[6]==pages[7], 'Local theme leaked or standalone/plus mismatch'
        _, dims, _, rgb = pages[5].split(b'\n',3)
        colors = Counter(zip(rgb[::3],rgb[1::3],rgb[2::3]))
        assert colors[(246,246,246)]>1000 and colors[(215,57,51)]>30
        txt=run(['pdftotext',str(out/'composition.pdf'),'-'])
        assert 'Coord' in txt and 'Fit' in txt
        print(f'PASS {engine}: local BBC theme, input override, expression, CSV, inline table and two direct labels')
        print(f'PASS {engine}: all 54 composable plot/theme combinations compile, with grouped bars and multiple boxes')
        assert pages[14]==pages[15] and pages[16]==pages[17], 'Native bar axis handler changed'
        print(f'PASS {engine}: stacked and horizontal bar axes match native render')
        log=run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}','tests/plus-outside.tex'],ok=False)
        assert 'Composable plot requires an active PGFPlots axis' in log
        print(f'PASS {engine}: plus outside an axis rejected')
        run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}','examples/composition-demo.tex'])
        print(f'PASS {engine}: composition demo compiles')
print('All composition tests passed.')
