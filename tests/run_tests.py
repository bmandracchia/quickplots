#!/usr/bin/env python3
"""Compile the library and compare rendered output with native PGFPlots.
Requires pdfLaTeX, LuaLaTeX, Poppler (pdftoppm) and the standalone class.
Run from any directory: python3 tests/run_tests.py
"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(cmd, ok=True):
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    if (p.returncode == 0) != ok:
        raise AssertionError(f"Unexpected exit code: {cmd}\n{p.stdout}")
    return p.stdout


def compile_tex(engine, out, name, source, flags='', ok=True):
    return run([engine, '-interaction=nonstopmode', '-halt-on-error',
                f'-output-directory={out}', f'-jobname={name}',
                flags + r'\input{' + source + '}'], ok=ok)


def rasterize(out, name):
    for old in out.glob(name + '-*.ppm'):
        old.unlink()
    run(['pdftoppm', '-r', '144', str(out / (name + '.pdf')),
         str(out / name)])
    return [p.read_bytes() for p in sorted(out.glob(name + '-*.ppm'))]


with tempfile.TemporaryDirectory(prefix='quickplots-') as tmp:
    out = Path(tmp)
    for engine in ('pdflatex', 'lualatex'):
        compile_tex(engine, out, 'native', 'tests/compare.tex', r'\def\NativePlot{1}')
        reference = rasterize(out, 'native')
        assert len(reference) == 3, f'Expected three reference plots, got {len(reference)}'
        for name, flag in [('default', ''),
                           ('explicit', r'\def\ExplicitPlain{1}'),
                           ('bracket', r'\def\BracketLoad{1}'),
                           ('combined', r'\def\CombinedLoad{1}')]:
            compile_tex(engine, out, name, 'tests/compare.tex', flag)
            result = rasterize(out, name)
            assert result == reference, f'{engine}: {name} differs from native PGFPlots'
            print(f'PASS {engine}: {name}, all 3 plots pixel-identical to native')
        compile_tex(engine, out, 'demo', 'examples/demo.tex')
        print(f'PASS {engine}: demo compiles')
        log = compile_tex(engine, out, 'invalid', 'tests/unknown-theme.tex', ok=False)
        assert 'nonexistent' in log and ('unknown' in log.lower() or 'invalid' in log.lower()), log
        print(f'PASS {engine}: unknown theme rejected')
        compile_tex(engine, out, 'themes', 'tests/themes.tex')
        pages = rasterize(out, 'themes')
        assert len(pages) == 9, f'Expected 9 plots, got {len(pages)}'
        assert pages[0] == pages[2] == pages[4] == reference[0]
        assert pages[1] == pages[3] and pages[1] != pages[0]
        print(f'PASS {engine}: theme switching, group scope, native plot isolation')
        assert pages[5] == pages[6] and pages[5] != pages[1]
        print(f'PASS {engine}: native axis and plot overrides')
        def ppm_parts(data):
            magic, dims, maxval, pixels = data.split(b'\n', 3)
            assert magic == b'P6' and maxval == b'255'
            w, h = map(int, dims.split())
            return w, h, pixels
        w0, h0, p0 = ppm_parts(pages[7])
        w1, h1, p1 = ppm_parts(pages[8])
        assert w1 > w0 + 20 and h1 == h0
        assert any(min(p1[(y*w1+x)*3:(y*w1+x)*3+3]) < 100
                   for y in range(h1) for x in range(w0+4, w1-4))
        txt = run(['pdftotext', str(out / 'themes.pdf'), '-'])
        assert 'Endpoint label' in txt
        print(f'PASS {engine}: visible endpoint label beyond axis boundary')
        compile_tex(engine, out, 'bbc', 'tests/bbc.tex')
        bbc = rasterize(out, 'bbc')
        assert len(bbc) == 7
        assert bbc[0] == bbc[2] and bbc[1] == pages[1]
        assert bbc[3] == bbc[6] == reference[0]
        print(f'PASS {engine}: BBC theme switching, group scope, native plot isolation')
        assert bbc[4] == bbc[5] and bbc[4] != bbc[0]
        print(f'PASS {engine}: BBC user option overrides')
        w, h, pix = ppm_parts(bbc[0])
        from collections import Counter
        colors = Counter(zip(pix[::3], pix[1::3], pix[2::3]))
        assert colors[(246,246,246)] > w*h*.25, 'Missing light grey plotting surface'
        assert colors[(215,57,51)] > 50, 'Missing red data line'
        print(f'PASS {engine}: BBC rendered palette')
        compile_tex(engine, out, 'new-themes', 'tests/new-themes.tex')
        new = rasterize(out, 'new-themes')
        assert len(new) == 13
        assert new[0] == new[2] and new[0] != new[1]
        assert new[11] == new[12] == reference[0]
        print(f'PASS {engine}: new themes group scope and native plot isolation')
        for page, color in [(new[0], (70,71,66)), (new[3], (5,86,95)), (new[4], (230,132,115))]:
            w,h,pix = ppm_parts(page)
            colors = Counter(zip(pix[::3], pix[1::3], pix[2::3]))
            assert colors[(238,236,232)] > w*h*.25
            assert colors[color] > 30
        print(f'PASS {engine}: infographic palette and accent colors')
        assert new[5] == new[6] and new[5] != new[0]
        print(f'PASS {engine}: infographic user option overrides')
        assert new[7] == new[8], 'Textbook line differs from supplied native styles'
        print(f'PASS {engine}: textbook line matches native supplied styles')
        assert new[9] == new[10], 'Textbook markers differ from supplied native styles'
        print(f'PASS {engine}: textbook markers match native supplied styles')
        compile_tex(engine, out, 'classic', 'tests/classicthesis.tex')
        classic = rasterize(out, 'classic')
        assert len(classic) == 9
        assert classic[0] == classic[1] == classic[7] and classic[2] == classic[3]
        print(f'PASS {engine}: textbook name, legacy aliases and group scope')
        assert classic[5] == classic[6] and classic[4] != classic[5]
        assert classic[8] == reference[0]
        print(f'PASS {engine}: classicthesis fallback, overrides and native plot isolation')
        compile_tex(engine, out, 'plot-native', 'tests/plot-types.tex', r'\def\NativePlot{1}')
        compile_tex(engine, out, 'plot-wrapped', 'tests/plot-types.tex')
        native_types = rasterize(out, 'plot-native')
        wrapped_types = rasterize(out, 'plot-wrapped')
        assert len(native_types) == len(wrapped_types) == 8
        for i, kind in enumerate(('smooth', 'constant', 'bar', 'histogram', 'box', 'comb', 'area', 'scatter')):
            assert native_types[i] == wrapped_types[i], f'{engine}: {kind} differs from native'
            print(f'PASS {engine}: {kind} matches equivalent native PGFPlots')
        compile_tex(engine, out, 'gallery', 'examples/gallery.tex')
        assert len(rasterize(out, 'gallery')) == 8
        print(f'PASS {engine}: gallery compiles all 72 plot/theme combinations on eight pages')
        compile_tex(engine, out, 'type-options', 'tests/type-options.tex')
        assert len(rasterize(out, 'type-options')) == 5
        print(f'PASS {engine}: horizontal bars, negative area, step variant, scatter overrides, sample macros')
        log = compile_tex(engine, out, 'empty-sample', 'tests/empty-sample.tex', ok=False)
        assert 'Empty sample list' in log
        print(f'PASS {engine}: empty sample input rejected')
        if engine == 'lualatex' and any(not subprocess.run(['kpsewhich', font], capture_output=True).stdout.strip() for font in ('texgyrepagella-regular.otf', 'texgyrepagella-math.otf')):
            print('SKIP lualatex: actual classicthesis integration requires missing TeX Gyre Pagella OpenType fonts')
            continue
        compile_tex(engine, out, 'ct-demo', 'examples/classicthesis-demo.tex')
        ct = rasterize(out, 'ct-demo')
        assert len(ct) == 1
        compile_tex(engine, out, 'ct-custom', 'examples/classicthesis-demo.tex', r'\def\CustomAccent{1}')
        custom = rasterize(out, 'ct-custom')
        assert len(custom) == 1
        w,h,pix = ppm_parts(custom[0])
        colors = Counter(zip(pix[::3], pix[1::3], pix[2::3]))
        assert colors[(0,110,100)] > 50, 'CTtitle override did not reach plot'
        assert ct != custom
        print(f'PASS {engine}: actual classicthesis integration and CTtitle colour inheritance')
print('All tests passed.')
