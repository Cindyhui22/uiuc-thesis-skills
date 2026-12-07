# UIUC Thesis Requirements Matrix

Fallback reviewed: **2026-11-05**. Refresh the live sources for every substantive audit.

## Authority and source register

Primary authority: [Graduate College Format Requirements](https://grad.illinois.edu/academics/thesis-dissertation/format-requirements).

The local guide contains 14 explicit external links:

| Source | URL | Audit note (2026-11-05) |
|---|---|---|
| Student Self-Service | https://apps.uillinois.edu/selfservice | Public landing page; student record verification requires authentication and is manual. |
| Registrar preferred/diploma name | https://registrar.illinois.edu/academic-records/preferred-first-name/ | Redirects to `www`; distinguishes preferred first name from diploma name. |
| Campus directory | https://directory.illinois.edu/search | Search page is public; some searches require login/recaptcha. |
| Wikibooks sectioning | https://en.wikibooks.org/wiki/LaTeX/Document_Structure#Sectioning_commands | General LaTeX guidance; not institutional policy. |
| Overleaf sectioning | https://www.overleaf.com/learn/latex/Sections_and_chapters | General LaTeX guidance; not institutional policy. |
| Package tagging status | https://latex3.github.io/tagging-project/tagging-status/ | Dynamic registry; always recheck. |
| Illinois alt text | https://digitalaccessibility.illinois.edu/getting-started/accessibility-fundamentals/alternative-text-images | Distinguishes informative, decorative, and complex images. |
| WebAIM alt text | https://webaim.org/techniques/alttext/ | Context-dependent alt-text guidance. |
| UNT music alt text | https://digitalstrategy.unt.edu/clear/teaching-resources/accessibility/music-accessibility/describing-musical-examples-text-and-alt-text.html | Guidance for short musical examples and screen-reader-friendly notation. |
| ACS accessibility | https://www.acs.org/about/inclusion/inclusivity-style-guide/accessibility.html#alternative-text-and-image-descriptions | Scientific alt text; avoid caption duplication. |
| UCI STEM accessibility | https://dtei.uci.edu/2025/08/29/making-stem-content-accessible/ | Intermittently returned 502; indexed content covers equations and structured graph descriptions. |
| Microsoft accessible tables | https://support.microsoft.com/en-us/office/video-create-accessible-tables-in-word-cb464015-59dc-46a0-ac01-6217c62210e5 | Redirects to the current Word accessibility guide. |
| LaTeX table tagging | https://latex3.github.io/tagging-project/documentation/usage-instructions#handling-tables-tabular-in-the-document | Current LaTeX tagging instructions; LuaLaTeX is preferred. |
| Minnesota tables | https://accessibility.umn.edu/getting-started/learn-7-core-accessibility-skills/tables | Redirects; recommends simple tables and programmatic headers. |

The local Markdown and current Graduate College page both mention, but do not link, the Registrar process for changing first/last names and the campus-approved graduate-minor list. Report those as missing upstream links. The current handbook directs students to the Academic Catalog for approved credentials.

## Requirement matrix

| ID | Requirement | Level | Automated evidence |
|---|---|---:|---|
| DOC-ORDER | Copyright optional; title; abstract; optional acknowledgments/dedication; ToC; main text; references; appendices | MUST | Source order plus PDF page order |
| TITLE-PAGE | One-inch margins, 10/12 pt, no page number, only title bold, title case | MUST | Partial source/PDF; visual review |
| TITLE-DATA | Name, degree, major, optional credentials, year, committee facts are institutionally correct | MUST | Manual institutional review |
| ABSTRACT | Immediately follows title; English; first page 2 or 3 with copyright; no images/footnotes | MUST | Source and PDF text |
| TOC-CONTENT | No pre-ToC entries; all post-ToC chapter equivalents listed; exact titles/pages | MUST | Source plus generated ToC/PDF review |
| TOC-DEPTH | Only chapter and first-level headings | MUST | `tocdepth` no greater than 2 for `article`/`uofithesis` |
| TOC-LISTS | No List of Figures/Tables without prior Thesis Office exception | MUST | Source command scan |
| SYMBOLS | Optional symbols/abbreviations list appears after ToC and is listed in ToC | CONDITIONAL | Source/PDF review |
| MARGINS | At least one inch; only page numbers may enter margins | MUST | Geometry source plus visual review |
| FONT | Body 10–12 pt, legible/consistent; special material at least 7 pt; no ornamental font | MUST | Class/options/font inventory plus visual review |
| SPACING | Body consistently 1.5-to-double; named exceptions may be single-spaced | MUST | Global spacing declarations plus visual review |
| ALIGNMENT | Body left-aligned and not fully justified | MUST | Ragged declaration/justification override scan |
| PAGINATION | Arabic sequence continues from front matter; chapters start new page; no blank pages | MUST | PDF page text plus source behavior |
| HEADINGS | Use sectioning commands and logical hierarchy; title uses `\maketitle` | MUST | Source scan plus structure review |
| NUMBERING | Each object type independent; continuous or chapter-decimal numbering | MUST | Class options/counter definitions plus captions |
| ALT-TEXT | Every informative visual has descriptive, contextual, nonduplicate alt text | MUST | Presence automated; quality manual |
| CAPTIONS | Same page, left-aligned; continued pages labeled | MUST | Partial source/PDF; visual review |
| FIGURE-PLACEMENT | Inside margins and in number order; grouped figures get headings | MUST | Partial source; visual review |
| TABLE-HEADERS | At least one programmatically identified row/column header; keep tables simple | MUST | `\tagpdfsetup` proximity plus manual structure review |
| REFERENCES | Bibliography or reference list required; end list is chapter-styled but not numbered as a chapter | MUST | Source and ToC/PDF review |
| APPENDICES | Titled chapter equivalents, A/B/C order, new pages, continuous pagination | CONDITIONAL | Source and PDF review |
| SUPPLEMENTAL | Supplemental items get a numbered appendix page, description, and filename | CONDITIONAL | Manual/source review |
| PUBLISHED | Reused publication cited on chapter first page with permission statement | CONDITIONAL | Manual/source review |
| COLLABORATORS | Contributions and reused figures/tables/data acknowledged | CONDITIONAL | Manual review |
| PDF-TAGGING | Accessible PDF metadata/tagging and compatible packages | MUST | PDF metadata, package registry, validator when available |

## Known local template gaps

- The sample has no global 1.5/double body-spacing declaration.
- `\raggedright` is in `thesis.tex`, not enforced by `uofithesis.cls`, although the README calls it a template default.
- Caption left alignment is not enforced. Do not add the currently incompatible `caption` package without a new compatibility review.
- Title case, institutional identity, degree line fit, committee order/titles, and affiliations remain manual.
- Symbols/abbreviations, supplementary labels, multipage continuation labels, publication attribution, and collaborator acknowledgment are not demonstrated.
- Alt-text presence and table headers are demonstrated but not enforced by the class.
- Margin overflow, caption pagination, and blank pages require output inspection.

## Package-status fallback

As checked on 2026-11-05: `graphicx` is compatible; `pgfplots`, `chemfig`, and `caption` are currently incompatible; `mhchem` is unchecked. These values expire immediately when a live audit is possible.
