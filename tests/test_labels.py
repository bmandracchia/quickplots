#!/usr/bin/env python3
"""Check direct labels for every 2D command and theme with both engines."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import re
ROOT = Path(__file__).resolve().parents[1]
THEMES = ['plain','doumont','bbc','infographic','textbook','classicthesis']
TYPES = ['lineplot','smoothplot','constantplot','barplot','histogram','boxplot','combplot','areaplot','scatterplot']
DATA = {k:'(0,1) (1,3) (2,2) (3,5)' for k in TYPES}
DATA.update(histogram='1,1,2,2,3,4,4,4',boxplot='1,1,2,2,3,4,4,4,16')
PRESET = {'barplot':'bar','histogram':'histogram','boxplot':'box','areaplot':'area'}
HEAD = r'''\documentclass{article}
\usepackage[margin=1cm]{geometry}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18}
\pagestyle{empty}
\begin{document}
'''

def run(cmd, cwd=ROOT):
    p=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert p.returncode==0, p.stdout[-7000:]
    return p.stdout

def compile(engine, file, out, cwd=ROOT):
    run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}',str(file)],cwd)
    return out/(file.stem+'.pdf')

def doc(labels=True, theme_set=THEMES):
    body=[]; expected=[]
    for t,theme in enumerate(theme_set):
        body.append(r'\pgfplotsset{quickplots/theme='+theme+'}')
        for plus in (False,True):
            for k,cmd in enumerate(TYPES):
                label=f'Q{t}{int(plus)}{k}'
                if labels: expected.append(label)
                suffix=f'[{label}]' if labels else ''
                axis='width=5cm,height=3.5cm,clip=false'
                if plus:
                    preset=',quickplots/axis preset='+PRESET[cmd] if cmd in PRESET else ''
                    if cmd=='boxplot': preset+=r',xmin=.3,xmax=1.7,xtick=\empty'
                    body.append(r'\begin{quickplots}['+axis+preset+']')
                    body.append('\\'+cmd+'+{'+DATA[cmd]+'}'+suffix)
                    body.append(r'\end{quickplots}')
                else:
                    body.append('\\'+cmd+'['+axis+']{'+DATA[cmd]+'}'+suffix)
                body.append(r'\par\medskip' if k%3==2 else r'\hfill')
            body.append(r'\newpage')
    return HEAD+'\n'.join(body)+r'\end{document}',expected

with TemporaryDirectory(prefix='quickplots-labels-') as tmp:
    out=Path(tmp)
    file=out/'labels.tex'; source,expected=doc(); file.write_text(source)
    extra=out/'label-extra.tex'; extra.write_text(HEAD+r'''
\pgfplotsset{quickplots/theme=bbc}
\begin{quickplots}[domain=0:3,clip=false,width=8cm,height=5cm]
 \lineplot+{x^2}[Theory]
 \scatterplot+[][x=x,y=Energy]{tests/input-data.csv}[CSVdata]
 \areaplot+[fill opacity=.1]{x}[Filled]
\end{quickplots}\par
\begin{quickplots}[quickplots/axis preset=box,clip=false,width=8cm,height=5cm,xtick={1,2}]
 \boxplot+{1,2,3,4,5}[BoxA]
 \boxplot+{2,3,4,5,6}[BoxB]
\end{quickplots}\par
\boxplot[width=7cm,height=4cm,boxplot/draw direction=x,xmin=0,xmax=7,ymin=.5,ymax=1.5]{1,2,3,4,5}[HorizontalBox]\par
\barplot[xbar,width=7cm,height=4cm,symbolic y coords={A,B,C},ytick=data]{(2,A) (3,B) (4,C)}[HorizontalBar]\par
\begin{tikzpicture}
\begin{axis}[quickplots/axis/current,clip=false,width=7cm,height=4cm]
 \scatterplot+{(0,1) (1,2)}[NativeAxis]
\end{axis}
\end{tikzpicture}\par
\begin{quickgroups}[group style={group size=2 by 1,horizontal sep=2cm},clip=false,width=6cm,height=4cm]
 \nextgroupplot \smoothplot+{(0,1) (1,2) (2,1)}[PanelA]
 \nextgroupplot[quickplots/axis preset=box,xmin=.3,xmax=1.7] \boxplot+{1,2,3,4,5}[PanelB]
\end{quickgroups}\par
{\tikzset{quickplots label/.append style={text=black,anchor=south}}
\lineplot[width=6cm,height=4cm]{x}[Styled]}
\smoothplot[width=6cm,height=4cm]{x}[]
\histogram[width=6cm,height=4cm][][]{1,2,3,4}[]
\end{document}''')
    for engine in ('pdflatex','lualatex'):
        pdf=compile(engine,file,out)
        text=run(['pdftotext','-layout',str(pdf),'-'])
        missing=[x for x in expected if not re.search(r'\b'+x+r'\b',text)]
        assert not missing, (engine,missing)
        print(f'PASS {engine}: all {len(expected)} labelled standalone/plus plot/theme combinations',flush=True)
        pdf=compile(engine,extra,out)
        text=run(['pdftotext','-layout',str(pdf),'-'])
        names=['Theory','CSVdata','Filled','BoxA','BoxB','HorizontalBox','HorizontalBar','NativeAxis','PanelA','PanelB','Styled']
        assert all(x in text for x in names),[x for x in names if x not in text]
        print(f'PASS {engine}: expression, CSV, mixed series, multiple boxes, horizontal plots, native axes, groups, custom style and empty labels',flush=True)
print('All direct-label tests passed.')
