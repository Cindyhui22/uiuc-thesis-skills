---
name: uofi-thesis-formatter
description: Help format a University of Illinois Urbana-Champaign LaTeX thesis from checker findings, including proposed patches, front matter, spacing, headings, tables, captions, and contextual alternative-text drafts. Use for UIUC thesis remediation or accessible figure descriptions. Always propose before editing and require author review for alt text and scientific meaning.
---

# UIUC Thesis Formatter

Turn audit findings into controlled, reviewable improvements. Do not treat formatting assistance as permission to change research content.

## Required operating mode

Use **suggest, then apply**:

1. Obtain a current report from `$uofi-thesis-format-checker`. If no report exists, run its `scripts/check_thesis.py` from the sibling skill first.
2. Read [references/protected-content.md](references/protected-content.md). For mechanical findings, also read [references/formatting-recipes.md](references/formatting-recipes.md). For any visual, read [references/alt-text-guidance.md](references/alt-text-guidance.md).
3. Divide findings into mechanical changes, author choices, institutional facts, and unverifiable items.
4. Show the proposed patch or exact replacement and its requirement IDs. Do not edit thesis files in the same step unless the user explicitly asked to apply already-reviewed changes.
5. After authorization, make only the approved edits. Preserve citations, terminology, numbers, class customizations, and unrelated user changes.
6. Compile with the project's documented LuaLaTeX/latexmk workflow, inspect the final PDF, and rerun the checker. Report resolved, remaining, and new findings.

## Alternative text

Inspect the visual, caption, surrounding discussion, labels, axes, units, legends, scale bars, annotations, and source data when available. Draft one or two contextual sentences for an ordinary visual; use a separate long description or accessible table for a complex visual.

Every generated description must be labeled **Draft alt text — author review required**. Never insert it until the author confirms the scientific meaning. Do not infer causality, significance, identity, conditions, or values not supported by the source.

For raster images, inspect the actual local file. For TikZ/PGFPlots, inspect both source and rendered output. For multipanel figures, account for panel labels and relationships. Do not duplicate the caption.

## Package compatibility

Before recommending a package or package-specific alt mechanism, check the live LaTeX tagging registry and package documentation. An available `alt` option does not make an incompatible package conforming. Do not recommend the `caption` package while it remains currently incompatible merely to solve alignment.

## Boundaries

- Never independently change student identity, degree data, committee facts, citation style, scientific claims, numerical results, publication permissions, or collaborator attribution.
- Do not log in to University systems or request credentials.
- Do not remove content to make a checker finding disappear. Explain exceptions and alternatives.
- Keep department rules separate from Graduate College rules unless supplied by the user.
