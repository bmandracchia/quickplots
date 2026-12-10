#!/usr/bin/env python3
"""Measure classifier cost alone (pdfTeX clock, 65536 ticks/second).
Includes the expansion needed to pass the already-stored input tokens to the
classifier, but no PGFPlots numeric processing, plot construction or file read.
"""
from pathlib import Path
import subprocess, tempfile, re, csv, os, statistics
ROOT=Path(__file__).resolve().parents[1]
output=ROOT/'tests/detection-results.csv'; rows=[]
with tempfile.TemporaryDirectory(prefix='qp-detect-') as tmp:
    out=Path(tmp)
    for kind,n,data in [('coordinates',n,' '.join(f'({i},{i%17})' for i in range(n))) for n in (10,100,1000,10000)]+[('expression',0,'sin(deg(x))'),('table',0,'measurements.csv')]:
        reps=200 if n>=10000 else 1000
        text=r'''\documentclass{article}
\usepackage{pgfplots}\usepgfplotslibrary{quickplots}
\makeatletter
\newcount\qppbenchcount
\def\qpp@fallback{expression}
\def\qppbenchdata{DATA}
\begin{document}
\pdfresettimer
\qppbenchcount=0
\loop\ifnum\qppbenchcount<REPS
  \expandafter\qpp@detect\expandafter{\qppbenchdata}
  \advance\qppbenchcount by1
\repeat
\typeout{QPPTICKS=\the\pdfelapsedtime}
\typeout{QPPMODE=\qpp@detected}
\end{document}'''.replace('DATA',data).replace('REPS',str(reps))
        (out/'measure.tex').write_text(text)
        measurements=[]
        for _ in range(3):
            p=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','measure.tex'],cwd=out,env={**os.environ,'TEXINPUTS':str(ROOT)+':'+os.environ.get('TEXINPUTS','')},capture_output=True,text=True)
            if p.returncode: raise RuntimeError(p.stdout)
            assert 'QPPMODE='+kind in p.stdout, p.stdout
            ticks=int(re.search(r'QPPTICKS=(\d+)',p.stdout).group(1)); measurements.append(ticks/65536/reps*1000)
        row={'input':kind,'coordinate_points':n,'iterations_per_run':reps,'runs':3,'median_ms_per_detection':round(statistics.median(measurements),5),'runs_ms':';'.join(f'{v:.5f}' for v in measurements)}
        print(row,flush=True); rows.append(row)
        with output.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=row.keys()); writer.writeheader(); writer.writerows(rows)
