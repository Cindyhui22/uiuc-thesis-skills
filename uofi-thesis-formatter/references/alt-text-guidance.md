# Alternative-Text Drafting Guide

Every generated result must begin with **Draft alt text — author review required**.

## Evidence to inspect

1. The actual visual or rendered PDF page
2. Caption and figure label
3. Paragraphs that introduce and interpret the figure
4. Panel letters, axes, units, legends, annotations, scale bars, and color encodings
5. TikZ/PGFPlots coordinates, source data, or accessible table when available

If any necessary evidence is missing or unreadable, state the uncertainty instead of guessing.

## Draft by visual type

- **Photograph:** identify relevant subjects, arrangement, condition, and why the image matters in context. Omit incidental appearance.
- **Graph/chart:** name variables, axes and units, groups, overall pattern, important comparisons, and exact values only when directly supported.
- **Scientific diagram:** describe components, relationships, directionality, and only the mechanism stated by the manuscript.
- **Multipanel figure:** explain panel organization, then the comparison or progression across panels.
- **Microscopy/image data:** include specimen, modality/stain if stated, relevant visible feature, and scale information.
- **Molecular structure:** identify the molecule and structurally important features supported by the text; do not narrate every bond.
- **Musical example:** write symbols and accidentals in screen-reader-friendly words and keep short excerpts concise.
- **Complex visual:** supply concise embedded alt text plus a proposed nearby long description or data table.
- **Decorative visual:** recommend artifact treatment only when removing the image would lose no information.

## Quality checks

- Does the draft communicate the figure's purpose, not just inventory objects?
- Does it avoid repeating the caption?
- Are all claims, numbers, identities, and relationships traceable to evidence?
- Does it avoid “image of,” color-only distinctions, unexplained abbreviations, and visual directions such as “see above”?
- Would a longer description be more usable than an overloaded alt string?
- Has the author confirmed the scientific interpretation?

## Suggested review presentation

```text
Figure: fig:example
Type: graph
Evidence used: caption, preceding paragraph, x/y labels, plotted coordinates
Draft alt text — author review required: ...
Uncertainties: ...
Insertion point: file.tex:line
```
