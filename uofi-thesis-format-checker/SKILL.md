---
name: uofi-thesis-format-checker
description: Audit University of Illinois Urbana-Champaign theses written in LaTeX against current Graduate College formatting and accessibility requirements. Use for UIUC thesis format checks, uofithesis reviews, pre-deposit audits, source/PDF compliance reports, or requirement-by-requirement evidence. Do not use to silently rewrite thesis files.
---

# UIUC Thesis Format Checker

Audit a thesis without changing its source. Treat the result as a pre-deposit aid, not Graduate College approval.

## Authority

Use this order when sources differ:

1. The current [Graduate College format requirements](https://grad.illinois.edu/academics/thesis-dissertation/format-requirements).
2. The repository's `thesis_format/format_guide/format_guide.md`.
3. The checked-in `uofithesis` class, sample, and README.
4. Linked accessibility resources as implementation guidance.

For a substantive audit, check the live Graduate College page and the live [LaTeX tagging registry](https://latex3.github.io/tagging-project/tagging-status/). Record the access date. If browsing is unavailable, use the dated fallback in [references/requirements.md](references/requirements.md) and mark currency `UNCHECKED`.

## Workflow

1. Locate the project root, main `.tex`, final PDF, class file, and included sources. Do not infer authorization to edit them.
2. Read [references/requirements.md](references/requirements.md). Read [references/manual-review.md](references/manual-review.md) when the project contains figures, tables, previously published work, supplemental files, or unresolved title-page facts.
3. Run the deterministic audit:

   ```bash
   python3 scripts/check_thesis.py --project PROJECT --main MAIN.tex --pdf THESIS.pdf --format markdown --live-source-date YYYY-MM-DD
   ```

   Supply `--live-source-date` only after checking both governing live pages that day. Omit `--pdf` only when no final PDF exists. Use `--format json` when handing results to `$uofi-thesis-formatter`.
4. Compare every loaded package with the live tagging registry. The script's package warnings are a dated fallback, not a substitute for the live check.
5. Review semantic and visual items manually. Never turn lack of machine evidence into a pass.
6. Report `PASS`, `FAIL`, `REVIEW`, `NOT APPLICABLE`, or `UNCHECKED`, with requirement ID, evidence, source, location, and remediation.

## Boundaries

- Do not log in to Student Self-Service or the campus directory, request credentials, or claim to verify institutional records.
- Do not claim PDF/UA conformance without a conformance validator. A tagged PDF is not necessarily a conforming PDF.
- Do not approve generated alt text merely because an `alt` option exists; meaning and non-duplication require author review.
- Do not enforce departmental citation or style rules unless the user supplies them. Flag them as a separate manual layer.
- Lists of Figures/Tables fail unless the user provides a documented Thesis Office exception; record the exception instead of assuming one.

## Handoff

Give the formatter the JSON report plus the project paths. Preserve the original findings so the post-edit audit can distinguish resolved, remaining, and new issues.
