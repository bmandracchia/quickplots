#!/usr/bin/env python3
"""Compare end-to-end compile times. Run on an idle system for best precision.
Default: pdfLaTeX, 100 points, 3 repeated runs, 4 plots per document.
Use --sizes 10 100 1000 10000 for a larger benchmark.
"""
import argparse, csv, math, statistics, subprocess, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--sizes',nargs='+',type=int,default=[100]); p.add_argument('--repeats',type=int,default=3); p.add_argument('--plots',type=int,default=4); p.add_argument('--engine',default='pdflatex'); p.add_argument('--output',type=Path,default=ROOT/'tests/benchmark-results.csv'); args=p.parse_args()
rows=[]
with tempfile.TemporaryDirectory(prefix='qp-bench-') as tmp:
    out=Path(tmp)
    for n in args.sizes:
        coords=' '.join(f'({i},{math.sin(i/max(n-1,1)*6.28):.7f})' for i in range(n))
        (out/'data.dat').write_text('x y\n'+'\n'.join(f'{i} {math.sin(i/max(n-1,1)*6.28):.7f}' for i in range(n)))
        for kind,data in [('coordinates',coords),('expression','sin(deg(x))'),('table','data.dat')]:
            axis='width=7cm,height=5cm,domain=0:6.28' if kind=='expression' else 'width=7cm,height=5cm'
            popt=f'samples={n}' if kind=='expression' else ''
            times={m:[] for m in ['native','explicit','auto']}
            for m in times:
                prefix=r'\documentclass[tikz,border=2pt]{standalone}\usepackage{pgfplots}\usepgfplotslibrary{quickplots}\pgfplotsset{compat=1.18}\begin{document}'
                if m=='native':
                    handler='' if kind=='expression' else kind+' '
                    plot=r'\begin{tikzpicture}\begin{axis}['+axis+r']\addplot+['+popt+'] '+handler+'{'+data+r'};\end{axis}\end{tikzpicture}'
                else:
                    mode=',quickplots/input='+kind if m=='explicit' else ''
                    plot=r'\lineplot['+axis+mode+']['+popt+']{'+data+'}'
                (out/(m+'.tex')).write_text(prefix+'\n'+('\n'.join([plot]*args.plots))+ '\n'+r'\end{document}')
            for rep in range(args.repeats):
                order=list(times); order=order[rep%3:]+order[:rep%3]
                for m in order:
                    t=time.perf_counter(); proc=subprocess.run([args.engine,'-interaction=batchmode','-halt-on-error',m+'.tex'],cwd=out,env={**__import__('os').environ,'TEXINPUTS':str(ROOT)+':'+__import__('os').environ.get('TEXINPUTS','')},stdout=subprocess.DEVNULL); elapsed=time.perf_counter()-t
                    if proc.returncode: raise RuntimeError((out/(m+'.log')).read_text())
                    times[m].append(elapsed)
            med={m:statistics.median(v) for m,v in times.items()}
            row={'input':kind,'points':n,'plots':args.plots,'repeats':args.repeats,'engine':args.engine,**{m+'_median_s':round(v,5) for m,v in med.items()},'auto_vs_explicit_pct':round(100*(med['auto']/med['explicit']-1),2),**{m+'_runs_s':';'.join(f'{x:.5f}' for x in v) for m,v in times.items()}}
            rows.append(row); print(row,flush=True)
            with args.output.open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=row.keys()); writer.writeheader(); writer.writerows(rows)
