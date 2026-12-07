# Formatting Recipes

Use these as proposals, not blind substitutions. Check the installed class version and live package compatibility first.

## Body spacing and alignment

The Graduate College permits 1.5-to-double body spacing and forbids full justification. With `setspace` already loaded by `uofithesis`, a robust proposal is:

```latex
\AtBeginDocument{%
  \onehalfspacing
  \raggedright
}
```

Use `\doublespacing` instead only when the author chooses double spacing. Confirm that local environments intentionally single-space only allowed material.

## Table of contents

For `uofithesis`/`article`, chapter-equivalent `\section` is level 1 and the first in-chapter heading `\subsection` is level 2. Do not set `tocdepth` above 2:

```latex
\AtBeginDocument{\setcounter{tocdepth}{1}} % chapters only
% or 2 to include first-level headings
```

Remove `\listoffigures` and `\listoftables` unless the author documents a Thesis Office exception. A symbols/abbreviations list, if present, belongs after the ToC and must add itself to the ToC.

## Front matter

Preserve this order:

```latex
% optional \copyrightpage switch before \maketitle
\maketitle
\abstract{...}
% optional acknowledgements and dedication
\tableofcontents
% optional symbols/abbreviations list
% main \section chapters
% references
% appendices
```

Do not add Abstract, Acknowledgements, Dedication, or Contents as ToC entries.

## Captions

Captions must be left-aligned and stay with the figure. The `caption` package was currently incompatible with LaTeX tagging on 2026-11-05, so do not add it as a quick fix. First check the live registry and current `uofithesis`/LaTeX tagging behavior. If no compatible source-level mechanism is confirmed, flag caption alignment for class-level investigation and visual review rather than weakening accessibility.

## Tables

Declare the visible header structure immediately before `tabular`:

```latex
\tagpdfsetup{table/header-rows={1}}
```

or, when the first row and first column are both headers:

```latex
\tagpdfsetup{table/header-rows={1},table/header-columns={1}}
```

Do not declare headers that are not visibly and semantically headers. Prefer splitting merged, nested, or multi-header tables.

## Figures

For a compatible `graphicx` image:

```latex
\includegraphics[width=0.8\textwidth,alt={Author-approved description}]{figure.png}
```

For a compatible TikZ use:

```latex
\begin{tikzpicture}[alt={Author-approved description}]
```

Verify package status. For a genuinely decorative image, consult current LaTeX tagging instructions for artifact treatment; do not use empty text as a shortcut for an informative figure.

## Validation

Compile with the repository's `latexmk` configuration, inspect warnings and the PDF, then rerun the checker. Do not accept a source-only fix when pagination, caption placement, margins, or reading order changed.
