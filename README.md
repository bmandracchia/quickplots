# quickplots v0.21.4

Native PGFPlots library for concise 2D and 3D plots, eight themes, automatic input detection, composition, uncertainty visualization, caching and draft mode.

## Install

Copy `tikzlibrarypgfplots.quickplots.code.tex` and `quickplots-stats.lua` next to your document (or into a local TeX tree). Requires PGFPlots 1.18 and current LaTeX.

```latex
\documentclass{article}
\usepackage{pgfplots}
\usepgfplotslibrary{quickplots}
\pgfplotsset{compat=1.18,quickplots/theme=monai}
\begin{document}
\lineplot[domain=0:3]{x^2}
\stemplot{(0,1) (1,3) (2,2)}
\histogram[][quickplots/density,hist={bins=5}]{1,2,2,3,4,5}
\end{document}
```

## Distribution

- Root: installable library and this README.
- Project root: canonical `manual.tex`, compiled `manual.pdf`, Lwarp CSS/JS and full example sources. Build the HTML edition with the instructions in `MANUAL.md`. The matching Lwarp-generated `quickplots-manual.html` and `manual-images/` SVG gallery are included for offline use.
- `examples/`: runnable standalone and gallery `.tex` sources; reference PDFs for the full galleries and new histogram demonstration. Compile examples from the project root (e.g. `lualatex examples/histogram-demo.tex`) so the library and `tests/` data are found.
- `tests/`: reproducible regression scripts, input fixtures, current test report and historical reports referenced by the manual. Historical reports are not claims of a new run. Historical benchmark scripts and CSVs remain for reproducibility; no new benchmark was run.

## Reference

Read `manual.pdf` for the established 16 plot types and the new statistical and inline plot types, optional labels, the eight themes (`plain`, `doumont`, `bbc`, `infographic`, `textbook`, `classicthesis`, `dmol`, `monai`), `quickplots` and `quickgroups`, uncertainty, legend placement, logarithmic scales, caching and draft mode. The default theme is `plain`.

Run the new functional checks with `python3 tests/test_histogram.py`. Run `python3 tests/test_histogram_cache.py` for histogram cache invalidation and stem externalization (requires shell escape in the trusted temporary test project). See the manual for earlier regression suites and requirements. LuaLaTeX is recommended for calculated contours and building the manual.


## Rebuilding the manual and website (v0.21.4)

`manual.tex` is the canonical source for both editions, via LuaLaTeX and Lwarp.
Install TeX Live with LuaLaTeX, PGFPlots/TikZ, lwarp, and the packages declared in `manual.tex`; for the Lwarp graphics export also install `dvisvgm`.

```bash
bash scripts/build-docs.sh
```

This runs two LuaLaTeX passes for `manual.pdf`, then `lwarpmk html` and
`lwarpmk limages`, creates `quickplots-manual-standalone.html`, and refreshes
`githubpages/index.html`. For individual builds:

```bash
lualatex -interaction=nonstopmode -halt-on-error manual.tex
lualatex -interaction=nonstopmode -halt-on-error manual.tex
lwarpmk html
lwarpmk limages
python3 scripts/publish-html.py
python3 scripts/build-githubpages.py
```

Keep `lwarpmk.conf`, `quickplots-lwarp.css`, `manual.js`, `examples/`,
`tests/` input data and `assets/` when rebuilding. Generated `.aux`, `.log`,
`manual_html.tex`, Lwarp image/cache files and `.cut` files are intentionally omitted.

**GitHub Pages**: the ready-to-publish site lives in `githubpages/`.
Commit the repository to `main` and enable GitHub Pages with **GitHub Actions**
as the source. `.github/workflows/pages.yml` deploys the folder without building TeX on GitHub Actions.
