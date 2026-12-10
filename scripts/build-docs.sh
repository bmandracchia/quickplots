#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v lualatex >/dev/null || { echo 'Missing lualatex (TeX Live)' >&2; exit 1; }
command -v lwarpmk >/dev/null || { echo 'Missing lwarpmk (TeX Live lwarp)' >&2; exit 1; }
# The identical canonical manual.tex is used for print and HTML.
lualatex -interaction=nonstopmode -halt-on-error manual.tex
lualatex -interaction=nonstopmode -halt-on-error manual.tex
# lwarpmk builds HTML and vectorized inline LaTeX graphics.
lwarpmk html
lwarpmk limages
python3 scripts/publish-html.py
python3 scripts/build-githubpages.py
printf '\nBuilt: manual.pdf, quickplots-manual.html, quickplots-manual-standalone.html, githubpages/index.html\n'
