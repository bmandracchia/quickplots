# Quickplots v0.21.4 — release notes

Date: 9 December 2026.

- `\qpdoublearrow` now supports `arrow direction=outward|inward` (default: outward). The arrowheads are anchored at the given endpoints for either direction; only the stroke directions change. The original `arrow length` and `label side` keys continue to work.
- Figure 69: Gaussian peak with smaller dot, an east-side callout, a reference line at the mean, and a tip-anchored FWHM measured from (-1.18, 0.5) to (1.18, 0.5); no manual projection lines.
- Figures 28/31: style-8 means shown explicitly in the median colours of style 5. Vector SVGs regenerated; no gallery PNGs.
- PDF and HTML manuals refreshed, with an inward/outward arrow test example.

# Quickplots v0.21.3 — release notes

Date: 9 December 2026. Documentation refresh for annotation examples and HTML vector assets.

## Summary

- Replaced the visual-emphasis Figure 69 example with a Gaussian peak annotated using `\qpannotatepoint` (east side), `\qpdoublearrow` for the FWHM, and a vertical `\qprefline` at the mean.
- Figures 28 and 31 are now generated as vector assets for the HTML manual and linked as SVGs instead of PNGs.
- Removed the PNG versions of the Figure 28 and Figure 31 gallery assets from the release package.

# Quickplots v0.21.2 — release notes

Date: 9 December 2026. Refinement of v0.21.1's editorial annotation API and documentation layout.

## Documentation packaging correction

- Included the v0.21.3 `quickplots-manual.html` generated from the same `manual.tex` as the PDF.
- Bundled `manual-images/` (SVG plot graphics), the stylesheet and interactive navigation script for offline use.
- Checked that every local HTML image and link exists. Fixed the navigation header/footer version to v0.21.3.

## Changes

- `\qpdoublearrow` now draws short inward-pointing strokes at both interval endpoints, rather than arrows that run almost to the middle. `arrow length=9pt` is the default, with dimension-valued overrides; for intervals shorter than twice the arrow length, choose a smaller value to avoid crossed strokes.
- Labels on `\qpdoublearrow` are placed beside an endpoint by default (`label side=right`), not in the middle. `label side=left|right|above|below` and `gap` customize the placement.
- `\qpannotatepoint[direction=left]` is now supported, alongside `right`, `up`, `down` and the existing compass aliases.
- Reworked the annotated amplifier-spectrum example, adding a highlighted maximum, half-power reference, two estimated 3-dB crossings, a narrow bandwidth interval and a short arrow with a side label.
- Moved the visual-emphasis and annotation chapter immediately after **Reference: environments and axes**, and retitled it **Reference: visual emphasis and annotation**.
- Updated PDF manual, examples and gallery. Existing colour policies and plot styles are unchanged.

## Compatibility

- Existing `\qpdoublearrow` syntax remains valid, but **the appearance intentionally changes** (shorter strokes and an endpoint-side label).
- The compass `direction=east|west|north|south` options remain valid for `\qpannotatepoint`.
- Ordinary annotation helpers work with both pdfLaTeX and LuaLaTeX. Computed statistics and KDE still need LuaLaTeX.
- No changes to the MONAI continuous colour map.

---

# Quickplots v0.21.1 — release notes

Date: 9 December 2026. A documentation and visual-emphasis release built from v0.21.0. No changes were made to the MONAI continuous colour map.

## Improvements

- Marker cycle corrected: the first automatically cycled shape is the circle.
- `\combplot` is now a clean dot chart with horizontal category gridlines; obsolete per-point full-width tracks removed. `\stemplot` remains unchanged.
- Aligned categorical horizontal-bar values moved beyond the axis boundary with correct unclipped rendering.
- Three new editorial annotation helpers: `\qprefline`, `\qpannotatepoint`, `\qpdoublearrow`, all compatible with native PGFPlots axes and pdfLaTeX. Labels can be placed outside without letting connector lines cross the axis boundary.
- `quickplots/box colors=element` applies semantic observation and median-glyph colours as well as native box, whisker, median and outlier styles.
- New bimodal KDE dataset and example.
- Every example gets numbered figure captions. All ten reference tables use `qptable` with automatic heading colour and row striping. A new visual-emphasis chapter demonstrates single-bar highlighting and the two annotation designs. Fixed the `qpsignature` conventions from v0.21.0.

## Compatibility

- Existing plot commands and theme/series-cycle choices remain available. The only intentional appearance change is the simplified `\combplot` point-grid display; if you need tracks, use the bar-track option on horizontal bars instead.
- `\qpannotatepoint` enables `clip=false` on the containing axis to show text outside the plotting rectangle. This is limited to axes in which the annotation is actually used.
- Ordinary plots and all annotation helpers work under both pdfLaTeX and LuaLaTeX. Lua-dependent statistics, KDE, ensembles and category bar calculations still need LuaLaTeX.
- All gallery datasets are illustrative; the two reference illustrations supplied by the user informed the design, rather than being treated as measured results.

## Documentation

- `manual.tex` remains in the project root, accompanied by the PDF manual and executable examples.
- The optional Lwarp HTML edition was not rebuilt. No stale HTML is distributed.

---

# Quickplots v0.21.0 — release notes

Date: 9 December 2026

## New functionality

- Separate native `\stemplot` from full-width horizontal-track `\combplot`. This changes the earlier semantics of `\combplot`; migrate old calls to `\stemplot`.
- 2D statistical scatter with sample covariance ellipses, matching centroid marker, sigma and probability levels, labels and optional nested fills.
- Separate KDE probability contours (`\kdecontour`) with Gaussian kernel and in-memory contour extraction.
- Ensemble and summary plots for wide numeric tables, central lines and uncertainty bands, including nested quantile bands.
- Horizontal category bars with optional full tracks and aligned values, and axis-free `\inlinebar` / `\inlinecomb` for tables.
- Colour, marker and line-style cycling policies; semantic boxplot colours; theme-dependent error-bar caps.
- MONAI minimal-axis variant, white background, updated categorical cycle: teal `#009E93`, indigo `#3E5CAD`, amber `#D97706`, rose `#C45478`, slate `#64748B`. Existing continuous colormap unchanged.
- Documentation signatures normalized: no separator dots or explicit manual line-break commands, just an empty line between variants.

## Engines and compatibility

- Standard Quickplots plots remain available under pdfLaTeX and LuaLaTeX.
- New in-memory statistical, KDE, ensemble, summary, full-track comb and horizontal-category bar functions require LuaLaTeX and the adjacent `quickplots-stats.lua` companion.
- The statistics engine is loaded only when these new commands are invoked; ordinary plots do not require the companion.
- The root `manual.tex` prevents the nested-directory contour example compilation problem on Overleaf.

## Verification

- PDF manual: LuaLaTeX twice, 61 pages, no unresolved references, fatal errors or overfull boxes in final build.
- Main examples: LuaLaTeX smoke, new-command regression and visual gallery compiled.
- Legacy tests: `test_theme_patch.py` and `test_statistics_piecewise.py` passed under both engines, after updating the expected MONAI categorical palette.
- pdfLaTeX compatibility smoke compiled.
- No new benchmarks were performed.

## Known documentation limitation

- Updated Lwarp HTML conversion did not finish in the available execution environment. This ZIP includes `manual.tex`, `manual.pdf`, the Lwarp stylesheet/script and rebuilding instructions, but deliberately excludes outdated `quickplots-manual.html` and SVGs rather than distributing them as current documentation.
- The sample-covariance ellipses describe empirical moments, not confidence intervals. KDE probability contours are numerical estimates, dependent on kernel bandwidth and sampling grid.

## Public archive cleanup (packaging-only update)

- Removed compiler auxiliaries, generated Lwarp intermediate sources, temporary figures,
  cached previews and outdated test result reports from the distribution.
- Preserved `manual.tex`, `MANUAL.md`, the Lwarp configuration and custom styles,
  the example sources and necessary fixtures.
- Added `scripts/build-docs.sh` to regenerate the PDF and HTML from `manual.tex`.
  The clean source release was verified with `lualatex manual.tex`,
  `lwarpmk html`, and `lwarpmk limages`.
- Added `githubpages/` and an opt-in GitHub Actions Pages deployment workflow.
