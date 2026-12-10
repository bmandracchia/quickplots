# Building the quickplots manual with Lwarp

`manual.tex` is the canonical editable source. The quickplots library is v0.21.2. All chapters, tables, command signatures, palette entries and updated example bodies are in this file. The PDF and HTML are produced by LaTeX itself, using Lwarp's normal utilities. No Pandoc, Python, WeasyPrint or custom conversion script is needed. The library's separately distributed regression tests still use Python.

## Requirements

Use a TeX distribution with LuaLaTeX, Lwarp (`lwarpmk`), PGFPlots 1.18 or later, and the LaTeX packages in the preamble. Lwarp uses Poppler (`pdftotext`, `pdfseparate`, `pdftocairo`) and `pdfcrop`/Ghostscript to generate HTML and SVGs. See the [Lwarp manual](https://ctan.org/pkg/lwarp) for platform-specific installation instructions. LuaLaTeX is used so the calculated contour example works without Gnuplot or shell escape. Lwarp v0.918 was used for this build.

## Build both formats

Extract the complete project. Open a terminal in its root directory, then run:

```sh
lualatex manual.tex
lualatex manual.tex
lwarpmk html
lwarpmk limages
```

The first LuaLaTeX run initializes Lwarp's configuration for the current TeX engine. The second resolves the PDF table of contents and cross-references. `lwarpmk html` compiles the HTML edition; `lwarpmk limages` converts plot pages into SVG images. If you rebuild after changing examples, `lwarpmk cleanlimages` before `lwarpmk limages` forces regeneration of all SVGs. On later edits, `lwarpmk print` can build the print version.

On Windows, if Lwarp needs explicit platform configuration, add `OSWindows` to the options of `\usepackage[HomeHTMLFilename=quickplots-manual]{lwarp}` and run LuaLaTeX again. Use the platform-specific Poppler and PDF utilities recommended in the Lwarp manual. Lwarp regenerates the configuration on the local platform; Windows compilation was not tested here.

Outputs when both builds complete:

- `manual.pdf` — native LuaLaTeX reference manual.
- `quickplots-manual.html` — the Lwarp-generated offline site. Open it in your browser after extracting the archive. Keep `quickplots-lwarp.css`, `manual.js`, `manual-images/`, `assets/`, `examples/` and `manual.pdf` alongside it, and the library source in the project root. The page has no external font or MathJax dependency. For static hosting, serve the whole project (or its relevant files) so the library download link also resolves.

The HTML uses Lwarp markup with a stylesheet and a small browser-side script to reproduce the previous fixed header, searchable sidebar, section permalinks and copy buttons. These assets control presentation only; they do not contain or convert the manual text. The new native PDF and HTML have slightly different typography and layout from the previous Pandoc/WeasyPrint exports.

## Edit the source

Write ordinary LaTeX `\section`, `\subsection`, `\label`, `\texttt`, `\textbf`, `\emph`, `\href`, `\hyperref`, lists, `qptable`, `figure` and `verbatim` within `manual.tex`. Preserve unique section labels so internal references remain stable. For longtable footers, use the Lwarp-aware syntax already present in the source.

An example is written once, using this verbatim environment (no nested `verbatim` is needed):

```latex
\begin{qpexample}{quadratic-demo}{textbook}
\lineplot[domain=-3:3]{x^2}
\end{qpexample}
```

The first argument is a unique example ID; the second is a theme. `qpexample` captures the literal code using `fancyvrb`, writes its body and a complete standalone document under `examples/`, displays the source and executes the same body using native quickplots. Lwarp captures TikZ figures as `lateximage` objects, which `lwarpmk limages` exports as SVG. All individual plot examples refresh when you compile. The generated examples can be run from the project root (e.g. `lualatex examples/quadratic-demo.tex`); paths such as `tests/input-data.csv` resolve relative to the project root. The manual loads the library directly from the project root.

`qpsignature` highlights command syntax. `qppalettes` contains `\qppalette{Theme}{RRGGBB}{RRGGBB}{RRGGBB}{RRGGBB}{RRGGBB}` rows. The metadata commands near the preamble are shared by both editions. The three overview PNG gallery figures in `assets/` are generated from the gallery PDFs; regenerate them when changing the library or corresponding gallery sources. Do not edit the generated `examples/` or `manual-images/` files directly; edit the canonical example body in `manual.tex` instead.

The generated `*-body.tex` files and TeX auxiliary files are not distributed. They are recreated automatically. No performance benchmarks were rerun, and the library now includes all 2D direct labels.

## Editorial styling update

The PDF uses 23 mm margins on all sides. Code blocks use a warm light-grey background and beige left rule; all ten `qptable` reference tables apply shaded bold headings, automatic alternating warm-grey rows, thin horizontal rules and muted red monospaced identifiers. The corresponding HTML CSS follows the same style, with slightly wider desktop content padding. The build remains entirely LuaLaTeX/Lwarp.

The documentation itself keeps `quickplots/cache=off` for the Lwarp live example export. See the externalization section of the manual for caching regular documents.

## v0.21.0 command signatures

Every `qpsignature` has a single blank line between variants (no `\\`, `\par` or decorative dots). Statistical examples load `quickplots-stats.lua` and require LuaLaTeX. The MONAI continuous colormap is unchanged.

**Packaging note (v0.21.0):** The updated 61-page print PDF passed two LuaLaTeX runs and is included. This environment could not complete the full Lwarp HTML/image pass; the bundled CSS, JS and source allow regeneration, but the outdated v0.20.1 HTML and rendered SVGs are intentionally omitted from the release.

## v0.21.1 editorial conventions

Every `qpexample` now creates a numbered, linkable figure caption. The source and rendered figure remain together; the example ID provides the cross-reference anchor `fig:example-<id>`. Gallery images that are not executable examples use ordinary LaTeX `figure` captions.

Use the single table environment for **every** reference table:

```latex
\begin{qptable}{@{}llp{.45\linewidth}@{}}
Heading & Heading & Heading \\
\midrule
A & B & C \\
\end{qptable}
```

The `qptable` environment wraps `longtable`, sets the spacing and rule weights, fills the header and stripes successive body rows. Do **not** insert individual `\rowcolor` directives inside a `qptable`: that can break alternation when a table spans pages. The PDF version uses the warm editorial palette; corresponding Lwarp HTML uses the bundled stylesheet.

Place `\qpannotatepoint` after the relevant plotted data; it changes the current axis to `clip=false` so its outside text is displayed. The helper's connector itself ends within the plot rectangle. For `\qprefline`, explicitly setting `xmin`/`xmax` is advisable for plots whose x coordinates are large absolute years. All annotation styles can be customized through `/quickplots/annotation/`.

### Build status

The complete native PDF manual is generated with LuaLaTeX. The matching v0.21.2 Lwarp HTML edition is included, together with the generated SVG images. Both `lwarpmk html` and `lwarpmk limages` completed successfully; all local HTML image and link paths were checked.

## v0.21.2 annotation behavior

Use `\qpdoublearrow[arrow length=9pt,label side=right]{(a,b)}{(c,d)}{label}` to place short facing arrows at the interval endpoints, with the label at the right side rather than covering the center. Arrow length accepts a TeX dimension; keep it shorter than half the physical interval span. `label side=left|right|above|below` places the label beside either endpoint. `\qpannotatepoint[direction=left]` accepts left/right/up/down as clearer alternatives to west/east/north/south, which still work.

The manual's **Reference: visual emphasis and annotation** chapter now follows **Reference: environments and axes**. Examples are written in `manual.tex` and regenerated during manual compilation.
