# UIUC Thesis Skills

Unofficial Codex skills for checking and improving LaTeX theses prepared for the University of Illinois Urbana-Champaign.

I built and used this skill set to move through thesis format review and deposit smoothly, without having to reformat the thesis at the last minute. I am sharing it so other students can catch common formatting and accessibility problems earlier. Results still depend on the thesis, current university requirements, and final review by the Thesis Office.

## Included skills

| Skill | Purpose |
|---|---|
| `uofi-thesis-format-checker` | Audits LaTeX source and a compiled PDF for UIUC thesis formatting and accessibility requirements. |
| `uofi-thesis-formatter` | Uses checker findings to propose controlled formatting fixes and author-reviewed alternative text. |

The checker produces requirement-by-requirement findings with one of five statuses: `PASS`, `FAIL`, `REVIEW`, `NOT APPLICABLE`, or `UNCHECKED`. The formatter follows a suggest-then-apply workflow and does not treat formatting help as permission to alter scientific content.

## What it checks

- Document order, title-page fields, abstract placement, and front matter
- Page size, margins, spacing, alignment, headings, and pagination
- Tables, figures, captions, references, and LaTeX package compatibility
- Alternative-text presence and items requiring author review
- PDF metadata, embedded fonts, tagging, and PDF/UA validation status

Automated checks cannot verify private university records, scientific meaning, publication permissions, or final deposit approval.

## Installation

Each skill is a self-contained directory with a `SKILL.md` file and supporting references or scripts.

### Install for one project

From the root of the project where you want to use the skills:

```bash
mkdir -p .agents/skills
cp -R /path/to/uiuc-thesis-skills/uofi-thesis-format-checker .agents/skills/
cp -R /path/to/uiuc-thesis-skills/uofi-thesis-formatter .agents/skills/
```

### Install for your user account

To make the skills available across projects:

```bash
mkdir -p ~/.agents/skills
cp -R /path/to/uiuc-thesis-skills/uofi-thesis-format-checker ~/.agents/skills/
cp -R /path/to/uiuc-thesis-skills/uofi-thesis-formatter ~/.agents/skills/
```

Start a new Codex session after installation.

## Usage

Ask Codex to run the checker:

```text
Use $uofi-thesis-format-checker to audit my LaTeX thesis and final PDF.
```

After reviewing its findings, ask for proposed fixes:

```text
Use $uofi-thesis-formatter to propose fixes for the audit findings.
```

The deterministic checker can also be run directly:

```bash
python3 uofi-thesis-format-checker/scripts/check_thesis.py \
  --project /path/to/thesis \
  --main thesis.tex \
  --pdf thesis.pdf \
  --format markdown
```

Use `--format json` when passing the report to another tool or workflow.

## Requirements

- Python 3.10 or newer
- A LaTeX thesis project
- A final compiled PDF for PDF-specific checks
- Optional command-line tools: `pdfinfo`, `pdffonts`, `pdftotext`, and `veraPDF`

Checks that depend on unavailable optional tools are reported as `UNCHECKED`.

## Privacy

The included checker operates on local files and contains no telemetry or upload code. Generated reports can nevertheless contain:

- Absolute paths and the local computer username
- Thesis title and author metadata
- Locations of installed tools
- Output from PDF validators

Review generated Markdown or JSON reports before sharing them. Do not commit thesis source, compiled thesis PDFs, student records, credentials, or unpublished research data to this repository.

## Important disclaimer

This is an independent, unofficial project. It is not affiliated with, endorsed by, or approved by the University of Illinois. It does not replace the current Graduate College requirements, departmental requirements, accessibility review, or Thesis Office approval.

University requirements and LaTeX package behavior can change. Confirm important findings against the current official guidance before deposit.

## Contributing

Issues and pull requests are welcome. Changes to requirement logic should identify the governing source and its access date. Please use fictional data in bug reports and tests; do not submit real student records or unpublished thesis content.

## License

This project is intended to be released under the MIT License. See `LICENSE` after it is added to the repository.
