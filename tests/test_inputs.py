#!/usr/bin/env python3
"""Input-mode tests, comparing rasterized pages to equivalent native plots."""
from pathlib import Path
import subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1]

def run(cmd, ok=True):
    p=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    assert (p.returncode==0)==ok, p.stdout
    return p.stdout

def compile_tex(engine,out,name,source):
    run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}',f'-jobname={name}',str(source)])
    run(['pdftoppm','-r','144',str(out/(name+'.pdf')),str(out/name)])
    return [p.read_bytes() for p in sorted(out.glob(name+'-*.ppm'))]

preamble=r'''\documentclass[tikz,border=2pt]{standalone}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,width=7cm,height=5cm}
\begin{document}
'''
# Each auto source uses the same native handler and keys as the reference.
styles={'lineplot':('',''), 'smoothplot':('','smooth'),
'constantplot':('','const plot'), 'barplot':('ybar,enlarge x limits=.18','mark=none'),
'combplot':('','ycomb,mark=*,mark size=1.8pt'),
'areaplot':('axis on top','mark=none,fill,fill opacity=.20'),
'scatterplot':('','only marks,mark=*,mark size=2pt')}
with tempfile.TemporaryDirectory(prefix='qp-input-') as tmp:
    out=Path(tmp)
    native=[]; wrapped=[]
    for cmd,(axis,style) in styles.items():
        tail=r'\closedcycle' if cmd=='areaplot' else ''
        for src,kind,keys in [('(0,1) (1,3) (2,2) (3,5) (4,3)','coordinates',''),('x^2','expression',''),('tests/input-data.csv','table','col sep=comma,x=x,y=Energy')]:
            args='domain=0:4,ymin=0'; plotargs='samples=5'
            handler = '' if kind=='expression' else ('table['+keys+']' if kind=='table' else kind)
            native.append(r'\begin{tikzpicture}\begin{axis}['+axis+','+args+']'+r'\addplot+['+style+','+plotargs+'] '+handler+' {'+src+'}'+tail+r';\end{axis}\end{tikzpicture}')
            wrapped.append('\\'+cmd+'['+args+']['+plotargs+']['+keys+']{'+src+'}')
    for name,rows in [('native',native),('auto',wrapped)]:
        (out/(name+'.tex')).write_text(preamble+'\n'.join(rows)+'\n'+r'\end{document}')
    for engine in ('pdflatex','lualatex'):
        a=compile_tex(engine,out,'input','tests/input-modes.tex')
        assert len(a)==24
        assert all(p==a[0] for p in a[:6]+a[20:23]); print(f'PASS {engine}: nine coordinate/table sources pixel-identical (including TSV, leading spaces and extensionless file)')
        assert a[9]==a[10]==a[11] and a[12]==a[13]==a[14]; print(f'PASS {engine}: histogram and boxplot table/samples pixel-identical')
        txt=run(['pdftotext',str(out/'input.pdf'),'-']); assert 'Curve' in txt and 'CSV label' in txt; print(f'PASS {engine}: parenthesized expressions, scalar expressions, function macros and endpoint label')
        n=compile_tex(engine,out,'native',out/'native.tex'); w=compile_tex(engine,out,'auto',out/'auto.tex')
        assert len(n)==len(w)==21
        for i,cmd in enumerate(styles):
            assert n[3*i:3*i+3]==w[3*i:3*i+3], f'{engine}: {cmd} differs from native'
            print(f'PASS {engine}: {cmd} coordinates, expression and CSV match native')
        # Forced mode should be scoped, and global mode should be respected.
        scope=out/'scope.tex'; scope.write_text(preamble+r'''
\pgfplotsset{quickplots/input=coordinates}
\lineplot{(0,1)(1,3)(2,2)(3,5)(4,3)}
\lineplot[quickplots/input=table]{tests/input-data.csv}
\lineplot{(0,1)(1,3)(2,2)(3,5)(4,3)}
\pgfplotsset{quickplots/input=auto}
\lineplot{tests/input-data.dat}
\end{document}''')
        pages=compile_tex(engine,out,'scope',scope); assert len(pages)==4 and all(p==pages[0] for p in pages)
        print(f'PASS {engine}: global override, local override, reset to auto')
        invalid=out/'invalid.tex'; invalid.write_text(preamble+r'\histogram[quickplots/input=expression]{x^2}\end{document}')
        log=run([engine,'-interaction=nonstopmode','-halt-on-error',f'-output-directory={out}',str(invalid)],False)
        assert 'Expressions are not statistical samples' in log
        print(f'PASS {engine}: invalid statistical expression rejected')
print('All input tests passed.')
