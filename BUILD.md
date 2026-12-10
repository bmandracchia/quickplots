# Build and distribution guide

## Canonical sources
- `manual.tex` produces the PDF and, through Lwarp, the HTML manual.
- `MANUAL.md` is the human-readable manual; do not remove it.
- `examples/`, `assets/`, `tests/` fixtures are needed by `manual.tex`.

## Rebuild PDF and HTML
```bash
bash scripts/build-docs.sh
```
All temporary LaTeX/Lwarp files are regenerated in-place and are **not** release inputs.

## Publish GitHub Pages
`githubpages/index.html` is prebuilt, so the GitHub Actions Pages workflow just uploads that directory. Run `python3 scripts/build-githubpages.py` after updating the standalone HTML.

## Clean public release
Source, documentation, examples, test code/fixtures and a ready-to-deploy website are included. Intermediate PDFs, logs, caches and duplicated build graphics are not.
