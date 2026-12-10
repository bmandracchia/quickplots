#!/usr/bin/env python3
"""Check revised Doumont defaults and boolean option in actual PDF geometry."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, shutil
import fitz
ROOT = Path(__file__).resolve().parents[1]
LIB = 'tikzlibrarypgfplots.quickplots.code.tex'
HEAD = r'''\documentclass[tikz,border=4pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/theme=doumont,width=7cm,height=5cm}
\begin{document}
'''
base = 'xmin=0,xmax=5,ymin=0,ymax=5,enlargelimits=false'
def plot(options='', data='(0,0)(5,5)', limits=base):
    return r'\lineplot[' + limits + ',' + options + ']{' + data + '}'
body = '\n'.join([
    plot(), plot('quickplots/detached=false'), plot(),
    plot('xtick={1,2,4},ytick={1,2,3,4}'),
    plot('x dir=reverse,y dir=reverse'),
    plot('quickplots/scale=loglog', '(1,1)(100,100)', 'xmin=1,xmax=100,ymin=1,ymax=100,enlargelimits=false'),
    plot('xtick distance=1,ytick distance=1'),
    r'\pgfplotsset{quickplots/detached=false}', plot(), plot('quickplots/detached'), plot(),
    r'\pgfplotsset{quickplots/detached=true}',
    r'\begin{quickgroups}[group style={group size=2 by 1,horizontal sep=1cm},'+base+']'+r'\nextgroupplot\lineplot+{(0,0)(5,5)}\nextgroupplot[quickplots/detached=false]\lineplot+{(0,0)(5,5)}\end{quickgroups}',
    plot('quickplots/theme=plain'),
    plot('', '(0.3,0.3)(5.7,5.7)', 'xmin=.3,xmax=5.7,ymin=.3,ymax=5.7,enlargelimits=false'),
    plot('quickplots/doumont axes=connected'),
])
def lines(page):
    return [(x[1],x[2]) for d in page.get_drawings() if d['color'] and tuple(round(c*255) for c in d['color']) == (115,115,115) for x in d['items'] if x[0]=='l']
def check(ls, detached=True, counts=None):
    h=[(a,b) for a,b in ls if abs(a.y-b.y)<.04 and abs(a.x-b.x)>10]
    v=[(a,b) for a,b in ls if abs(a.x-b.x)<.04 and abs(a.y-b.y)>10]
    assert len(h)==len(v)==1,(h,v)
    h,v=h[0],v[0]
    xt=[a.x for a,b in ls if abs(a.x-b.x)<.04 and 2.8<abs(a.y-b.y)<3.2 and min(abs(a.y-h[0].y),abs(b.y-h[0].y))<.04]
    yt=[a.y for a,b in ls if abs(a.y-b.y)<.04 and 2.8<abs(a.x-b.x)<3.2 and min(abs(a.x-v[0].x),abs(b.x-v[0].x))<.04]
    if counts: assert (len(xt),len(yt))==counts,(xt,yt,counts)
    if detached:
        assert abs(min(a.x for a in h)-min(xt))<.06 and abs(max(a.x for a in h)-max(xt))<.06
        assert abs(min(a.y for a in v)-min(yt))<.06 and abs(max(a.y for a in v)-max(yt))<.06
        # When limits and endpoints match, each spine starts 10 TeX pt
        # away from the adjacent spine's endpoint (in PDF points).
        if counts==(2,2):
            assert abs((min(a.x for a in h)-v[0].x)-10*72/72.27)<.06
            assert abs((h[0].y-max(a.y for a in v))-10*72/72.27)<.06
    else:
        assert min(abs(a-b) for a in h for b in v)<.06
        assert len(xt)>2 and len(yt)>2,(xt,yt)
for engine in ('pdflatex','lualatex'):
    with TemporaryDirectory() as tmp:
        d=Path(tmp); shutil.copy(ROOT/LIB,d/LIB)
        (d/'test.tex').write_text(HEAD+body+'\n'+r'\end{document}')
        p=subprocess.run([engine,'-halt-on-error','-interaction=nonstopmode','test.tex'],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        assert p.returncode==0,p.stdout[-6000:]
        with fitz.open(d/'test.pdf') as doc:
            assert len(doc)==14,len(doc)
            for k in (0,2,4,5,8,12): check(lines(doc[k]),counts=(2,2))
            for k in (1,7,9,13): check(lines(doc[k]),False)
            check(lines(doc[3]),counts=(3,4)); check(lines(doc[6]),counts=(6,6))
            ls=lines(doc[10]); mid=doc[10].rect.width/2
            check([(a,b) for a,b in ls if max(a.x,b.x)<mid],counts=(2,2))
            check([(a,b) for a,b in ls if min(a.x,b.x)>mid],False)
            assert not lines(doc[11])
            # Non-round limits are printed, rather than snapped to regular ticks.
            text=doc[12].get_text(); assert '0.3' in text and '5.7' in text,text
        print(f'PASS {engine}: two endpoint ticks, exact 10 pt shifts, native connected ticks, explicit tick lists and distances, logarithmic/reversed axes, non-round limits, global/local and group modes, theme isolation, compatibility alias',flush=True)
