#!/usr/bin/env python3
"""Conservative UIUC Graduate College LaTeX thesis format checker.

This tool gathers evidence; it does not certify deposit readiness or PDF/UA
conformance. It uses only the Python standard library and optional Poppler or
veraPDF command-line tools already installed on the system.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Iterable


PRIMARY_SOURCE = (
    "https://grad.illinois.edu/academics/thesis-dissertation/format-requirements"
)
TAGGING_SOURCE = "https://latex3.github.io/tagging-project/tagging-status/"
STATUSES = ("PASS", "FAIL", "REVIEW", "NOT APPLICABLE", "UNCHECKED")


@dataclass
class SourceFile:
    path: Path
    text: str


@dataclass
class Finding:
    requirement_id: str
    status: str
    requirement: str
    evidence: str
    source: str = PRIMARY_SOURCE
    location: str = ""
    remediation: str = ""

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"Unknown status: {self.status}")


def strip_comments(text: str) -> str:
    """Remove TeX comments while preserving line numbers."""
    lines: list[str] = []
    for line in text.splitlines(keepends=True):
        cut = None
        for index, char in enumerate(line):
            if char != "%":
                continue
            backslashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                backslashes += 1
                cursor -= 1
            if backslashes % 2 == 0:
                cut = index
                break
        if cut is None:
            lines.append(line)
        else:
            newline = "\n" if line.endswith("\n") else ""
            lines.append(line[:cut] + newline)
    return "".join(lines)


def ensure_within(path: Path, root: Path, label: str) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} must be inside project root: {resolved}") from exc
    return resolved


def include_target(raw: str, parent: Path, build_root: Path | None = None) -> Path:
    target = Path(raw.strip())
    if target.suffix == "":
        target = target.with_suffix(".tex")
    # TeX resolves ordinary inputs against the compilation working directory,
    # not against the directory of the file containing the input command.
    # Also accept document-relative layouts when the root candidate is absent.
    root_candidate = (build_root or parent) / target
    if root_candidate.exists():
        return root_candidate
    local_candidate = parent / target
    return local_candidate if local_candidate.exists() else root_candidate


def collect_sources(main: Path, project: Path) -> tuple[list[SourceFile], str, list[str]]:
    sources: list[SourceFile] = []
    warnings: list[str] = []
    active: set[Path] = set()
    seen: set[Path] = set()
    include_re = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")

    def visit(path: Path) -> str:
        try:
            path = ensure_within(path, project, "Included source")
        except ValueError as exc:
            warnings.append(str(exc))
            return ""
        if path in active:
            warnings.append(f"Recursive include skipped: {path}")
            return ""
        if not path.exists():
            warnings.append(f"Included source not found: {path}")
            return ""
        raw = path.read_text(encoding="utf-8", errors="replace")
        clean = strip_comments(raw)
        if path not in seen:
            sources.append(SourceFile(path=path, text=clean))
            seen.add(path)
        active.add(path)
        output: list[str] = []
        cursor = 0
        for match in include_re.finditer(clean):
            output.append(clean[cursor : match.start()])
            child = include_target(match.group(1), path.parent, main.parent)
            output.append(f"\n% BEGIN INCLUDED {child}\n")
            output.append(visit(child))
            output.append(f"\n% END INCLUDED {child}\n")
            cursor = match.end()
        output.append(clean[cursor:])
        active.remove(path)
        return "".join(output)

    expanded = visit(main)
    return sources, expanded, warnings


def source_location(sources: Iterable[SourceFile], pattern: str, flags: int = 0) -> str:
    regex = re.compile(pattern, flags)
    for source in sources:
        match = regex.search(source.text)
        if match:
            line = source.text.count("\n", 0, match.start()) + 1
            return f"{source.path}:{line}"
    return ""


def balanced_content(text: str, brace_start: int) -> tuple[str, int] | None:
    if brace_start >= len(text) or text[brace_start] != "{":
        return None
    depth = 0
    escaped = False
    for index in range(brace_start, len(text)):
        char = text[index]
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[brace_start + 1 : index], index + 1
    return None


def command_arguments(text: str, command: str) -> list[tuple[int, str, str]]:
    """Return (position, optional argument, required argument)."""
    results: list[tuple[int, str, str]] = []
    regex = re.compile(r"\\" + re.escape(command) + r"(?![A-Za-z@])")
    for match in regex.finditer(text):
        cursor = match.end()
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        optional = ""
        if cursor < len(text) and text[cursor] == "[":
            end = text.find("]", cursor + 1)
            if end == -1:
                continue
            optional = text[cursor + 1 : end]
            cursor = end + 1
            while cursor < len(text) and text[cursor].isspace():
                cursor += 1
        parsed = balanced_content(text, cursor)
        if parsed:
            required, _ = parsed
            results.append((match.start(), optional, required))
    return results


def line_for_position(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def first_index(text: str, patterns: Iterable[str]) -> int:
    indexes = []
    for pattern in patterns:
        match = re.search(pattern, text, re.S)
        if match:
            indexes.append(match.start())
    return min(indexes) if indexes else -1


def run_tool(args: list[str]) -> tuple[bool, str]:
    try:
        process = subprocess.run(
            args,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    return process.returncode == 0, process.stdout


def parse_pdfinfo(output: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in output.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def packages_in(text: str) -> list[str]:
    packages: set[str] = set()
    regex = re.compile(
        r"\\(?:usepackage|RequirePackage)(?:\s*\[[^\]]*\])?\s*\{([^{}]+)\}",
        re.S,
    )
    for match in regex.finditer(text):
        packages.update(item.strip() for item in match.group(1).split(",") if item.strip())
    return sorted(packages)


def source_findings(
    project: Path,
    main: Path,
    sources: list[SourceFile],
    text: str,
    class_text: str,
) -> tuple[list[Finding], list[str]]:
    findings: list[Finding] = []
    combined_config = text + "\n" + class_text
    packages = packages_in(combined_config)
    main_label = str(main)

    documentclass = command_arguments(text, "documentclass")
    class_name = documentclass[0][2].strip() if documentclass else ""
    findings.append(
        Finding(
            "HEADINGS-CLASS",
            "PASS" if class_name == "uofithesis" else "REVIEW",
            "Use a structure capable of accessible LaTeX sectioning",
            f"Document class is {class_name or 'not detected'}.",
            location=source_location(sources, r"\\documentclass"),
            remediation=(
                "Review custom class behavior against every requirement."
                if class_name != "uofithesis"
                else ""
            ),
        )
    )

    positions = {
        "title": first_index(text, [r"\\maketitle\b"]),
        "abstract": first_index(text, [r"\\abstract\s*\{", r"\\begin\s*\{abstract\}"]),
        "ack": first_index(text, [r"\\acknowledgements\s*\{", r"\\begin\s*\{acknowledgements\}"]),
        "dedication": first_index(text, [r"\\begin\s*\{dedication\}"]),
        "toc": first_index(text, [r"\\tableofcontents\b"]),
        "chapter": first_index(text, [r"\\section\s*\{"]),
        "references": first_index(text, [r"\\printbibliography\b", r"\\bibliography\s*\{", r"\\begin\s*\{thebibliography\}"]),
        "appendix": first_index(text, [r"\\appendices\s*\{", r"\\begin\s*\{appendices\}", r"\\appendix\b"]),
    }
    required_present = all(positions[name] >= 0 for name in ("title", "abstract", "toc", "chapter", "references"))
    ordered = required_present and (
        positions["title"] < positions["abstract"] < positions["toc"] < positions["chapter"] < positions["references"]
    )
    optional_order = all(
        position < 0 or positions["abstract"] < position < positions["toc"]
        for position in (positions["ack"], positions["dedication"])
    )
    appendix_order = positions["appendix"] < 0 or positions["references"] < positions["appendix"]
    missing = [name for name in ("title", "abstract", "toc", "chapter", "references") if positions[name] < 0]
    findings.append(
        Finding(
            "DOC-ORDER",
            "PASS" if ordered and optional_order and appendix_order else "FAIL",
            "Use the required thesis element order",
            "Required commands occur in order." if ordered and optional_order and appendix_order else f"Missing or misordered elements: {', '.join(missing) or 'see command order'}.",
            location=main_label,
            remediation="Place title, abstract, optional acknowledgments/dedication, ToC, chapters, references, and appendices in the required order.",
        )
    )

    title_fields = ["title", "author", "department", "degreeyear", "committee"]
    absent_fields = [name for name in title_fields if not command_arguments(text, name)]
    findings.append(
        Finding(
            "TITLE-PAGE",
            "REVIEW" if not absent_fields else "FAIL",
            "Provide a correctly formatted and factually accurate title page",
            f"Detected title fields; manual title case, boldface, line fit, and institutional review remain." if not absent_fields else f"Missing title-page fields: {', '.join(absent_fields)}.",
            location=source_location(sources, r"\\title\s*\{"),
            remediation="Supply missing fields, then visually and institutionally verify the title page.",
        )
    )

    abstract_content = ""
    abstract_commands = command_arguments(text, "abstract")
    if abstract_commands:
        abstract_content = abstract_commands[0][2]
    else:
        match = re.search(r"\\begin\s*\{abstract\}(.*?)\\end\s*\{abstract\}", text, re.S)
        if match:
            abstract_content = match.group(1)
    abstract_violations = []
    if re.search(r"\\(?:includegraphics|footnote)\b", abstract_content):
        abstract_violations.append("image or footnote command")
    findings.append(
        Finding(
            "ABSTRACT",
            "PASS" if abstract_content and not abstract_violations else "FAIL",
            "Place an English abstract after the title with no images or footnotes",
            "Abstract found with no image/footnote commands; language still needs review." if abstract_content and not abstract_violations else f"Abstract problem: {', '.join(abstract_violations) or 'not found'}.",
            location=source_location(sources, r"\\(?:abstract\s*\{|begin\s*\{abstract\})"),
            remediation="Use the abstract command immediately after the title and remove images/footnotes.",
        )
    )

    list_matches = list(re.finditer(r"\\(listoffigures|listoftables)\b", text))
    findings.append(
        Finding(
            "TOC-LISTS",
            "FAIL" if list_matches else "PASS",
            "Do not include Lists of Figures/Tables without a Thesis Office exception",
            "Found: " + ", ".join(match.group(1) for match in list_matches) if list_matches else "No List of Figures/Tables commands found.",
            location=source_location(sources, r"\\(?:listoffigures|listoftables)\b"),
            remediation="Remove the list or record the prior Thesis Office exception.",
        )
    )

    toc_depths = [int(value) for value in re.findall(r"\\setcounter\s*\{tocdepth\}\s*\{(-?\d+)\}", text)]
    if not toc_depths:
        toc_depths = [int(value) for value in re.findall(r"\\setcounter\s*\{tocdepth\}\s*\{(-?\d+)\}", class_text)]
    effective_depth = max(toc_depths) if toc_depths else None
    findings.append(
        Finding(
            "TOC-DEPTH",
            "FAIL" if effective_depth is not None and effective_depth > 2 else "PASS",
            "Include no deeper than chapter and first-level headings in the ToC",
            f"Maximum detected tocdepth is {effective_depth}; inspect rendered Contents for exact titles and pages." if effective_depth is not None else "No explicit tocdepth override found; verify class default.",
            location=source_location(sources, r"\\setcounter\s*\{tocdepth\}"),
            remediation="Set tocdepth to 1 for chapters only or 2 to include first-level headings.",
        )
    )

    geometry_ok = bool(re.search(r"\\(?:newgeometry|geometry)\s*\{[^{}]*margin\s*=\s*1(?:\.0+)?in", combined_config, re.S))
    suspicious_margin = bool(re.search(r"margin\s*=\s*0(?:\.\d+)?in", combined_config))
    findings.append(
        Finding(
            "MARGINS",
            "REVIEW" if geometry_ok and not suspicious_margin else "FAIL",
            "Keep all margins at least one inch",
            "A one-inch geometry setting was found; output and floats still require visual review." if geometry_ok and not suspicious_margin else "A reliable one-inch base margin was not established or a smaller margin was found.",
            location=source_location(sources, r"\\(?:newgeometry|geometry)"),
            remediation="Use one-inch-or-larger geometry and inspect every PDF page for overflow.",
        )
    )

    font_ok = bool(re.search(r"\\LoadClass\s*\[[^\]]*(?:10pt|12pt)[^\]]*\]", class_text)) or bool(
        documentclass and re.search(r"(?:^|,)(?:10pt|12pt)(?:,|$)", documentclass[0][1].replace(" ", ""))
    )
    findings.append(
        Finding(
            "FONT",
            "REVIEW" if font_ok else "FAIL",
            "Use legible and consistent 10–12 point body type",
            "A 10/12 point base class option was found; font consistency and ornamental fonts require visual review." if font_ok else "No 10/12 point base class option was detected.",
            remediation="Set a 10- or 12-point base and inspect font use and special material.",
        )
    )

    body_prefix_end = positions["chapter"] if positions["chapter"] >= 0 else len(text)
    setup_region = text[:body_prefix_end]
    spacing_ok = bool(re.search(r"\\(?:onehalfspacing|doublespacing)\b", setup_region))
    for stretch in re.findall(r"\\setstretch\s*\{([0-9.]+)\}", setup_region):
        try:
            spacing_ok = spacing_ok or float(stretch) >= 1.5
        except ValueError:
            pass
    findings.append(
        Finding(
            "SPACING",
            "PASS" if spacing_ok else "FAIL",
            "Use consistent 1.5-to-double spacing for body text",
            "A global 1.5/double spacing declaration was found." if spacing_ok else "No effective global 1.5/double body-spacing declaration was detected before the first chapter.",
            location=source_location(sources, r"\\(?:onehalfspacing|doublespacing|setstretch)\b"),
            remediation="Add a global onehalfspacing or doublespacing declaration and compile to verify exceptions.",
        )
    )

    ragged = bool(re.search(r"\\(?:raggedright|RaggedRight)\b", setup_region + class_text))
    justified = bool(re.search(r"\\(?:justifying\b|begin\s*\{justify\})", text))
    findings.append(
        Finding(
            "ALIGNMENT",
            "FAIL" if justified or not ragged else "PASS",
            "Keep body text left-aligned and not fully justified",
            "Ragged-right declaration found and no obvious full-justification override found." if ragged and not justified else "Missing ragged-right declaration or an explicit full-justification command was found.",
            location=source_location(sources, r"\\(?:raggedright|RaggedRight|justifying|begin\s*\{justify\})"),
            remediation="Use ragged-right body text and remove full-justification overrides.",
        )
    )
    class_enforces_ragged = bool(
        re.search(r"\\AtBeginDocument\s*\{[^{}]*\\(?:raggedright|RaggedRight)", class_text, re.S)
        or re.search(r"^\s*\\(?:raggedright|RaggedRight)\s*$", class_text, re.M)
    )
    if class_name == "uofithesis":
        findings.append(
            Finding(
                "ALIGNMENT-CLASS",
                "PASS" if class_enforces_ragged else "REVIEW",
                "Keep ragged-right alignment effective when the sample preamble is customized",
                "The class enforces ragged-right body text." if class_enforces_ragged else "Ragged-right is not enforced globally by the class; the thesis-level declaration must be preserved.",
                remediation="Keep an effective thesis-level ragged-right declaration or make a separately reviewed class change.",
            )
        )

    sectioning = bool(re.search(r"\\section\s*\{", text)) and positions["title"] >= 0
    manual_heading = bool(re.search(r"\{\\(?:large|Large|LARGE|bfseries)[^{}]{2,80}\}", text))
    findings.append(
        Finding(
            "HEADINGS",
            "REVIEW" if sectioning else "FAIL",
            "Use LaTeX sectioning commands and maketitle for logical structure",
            "Sectioning commands and maketitle were found" + ("; possible manually formatted headings also need review." if manual_heading else "; manual visual headings still require review."),
            remediation="Replace visual-only headings with the appropriate sectioning level without changing wording.",
        )
    )

    continuous = bool(documentclass and "continuousnumbering" in documentclass[0][1])
    numbering_ok = class_name == "uofithesis" or bool(re.search(r"\\counterwithin\*?\s*\{(?:figure|table|equation)\}", combined_config))
    findings.append(
        Finding(
            "NUMBERING",
            "PASS" if numbering_ok else "REVIEW",
            "Use independent continuous or chapter-decimal object numbering",
            f"Detected {'continuous' if continuous else 'chapter-decimal/default'} numbering configuration.",
            remediation="Verify figures, tables, and equations are independent and use one permitted scheme.",
        )
    )

    graphics = command_arguments(text, "includegraphics")
    tikz = list(re.finditer(r"\\begin\s*\{tikzpicture\}\s*(?:\[([^\]]*)\])?", text, re.S))
    chemfig = list(re.finditer(r"\\chemfig\s*\{", text))
    visual_count = len(graphics) + len(tikz) + len(chemfig)
    alt_failures = 0
    for number, (position, optional, filename) in enumerate(graphics, 1):
        has_alt = bool(re.search(r"(?:^|,)\s*alt\s*=\s*\{\s*\S", optional, re.S))
        artifact = bool(re.search(r"(?:^|,)\s*artifact(?:\s*=|\s*,|\s*$)", optional))
        status = "REVIEW" if artifact else ("PASS" if has_alt else "FAIL")
        alt_failures += status == "FAIL"
        findings.append(
            Finding(
                f"ALT-TEXT-IMG-{number:03d}", status, "Provide contextual alt text for each informative image",
                f"Image `{filename.strip()}` " + ("has a nonempty alt option." if has_alt else "is marked artifact; confirm it is truly decorative." if artifact else "has no nonempty alt option."),
                location=f"{main}:{line_for_position(text, position)}",
                remediation="Draft from the visual, caption, and surrounding text; obtain author approval before insertion.",
            )
        )
    for number, match in enumerate(tikz, 1):
        options = match.group(1) or ""
        has_alt = bool(re.search(r"(?:^|,)\s*alt\s*=\s*\{\s*\S", options, re.S))
        alt_failures += not has_alt
        findings.append(
            Finding(
                f"ALT-TEXT-TIKZ-{number:03d}", "PASS" if has_alt else "FAIL", "Provide contextual alt text for each TikZ visual",
                "TikZ visual has a nonempty alt option." if has_alt else "TikZ visual has no nonempty alt option.",
                location=f"{main}:{line_for_position(text, match.start())}",
                remediation="Draft from rendered output, source data, caption, and context; confirm with the author.",
            )
        )
    for number, match in enumerate(chemfig, 1):
        alt_failures += 1
        findings.append(
            Finding(
                f"ALT-TEXT-CHEM-{number:03d}", "REVIEW", "Provide an accessible alternative for chemical structures",
                "chemfig structure detected; package tagging is currently incompatible and no enclosing verified alternative was detected.",
                source=TAGGING_SOURCE,
                location=f"{main}:{line_for_position(text, match.start())}",
                remediation="Describe the molecule from supported context and use a currently documented accessible mechanism.",
            )
        )
    if visual_count == 0:
        findings.append(Finding("ALT-TEXT", "NOT APPLICABLE", "Provide alt text for informative visuals", "No supported visual commands were detected."))
    else:
        findings.append(
            Finding(
                "ALT-TEXT-QUALITY", "REVIEW", "Ensure alt text is meaningful and does not duplicate captions",
                f"Detected {visual_count} visual command(s); {alt_failures} need missing/mechanism review. Semantic quality is not machine-verifiable.",
                remediation="Review every draft with the author and add long descriptions for complex visuals.",
            )
        )

    captions = list(re.finditer(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", text))
    caption_alignment = bool(
        re.search(
            r"\\captionsetup(?:\s*\[[^\]]*\])?\s*\{[^{}]*justification\s*=\s*(?:raggedright|RaggedRight)",
            combined_config,
            re.S,
        )
        or (
            re.search(r"\\patchcmd\s*\{\\@makecaption\}", class_text)
            and re.search(r"\\raggedright", class_text)
        )
    )
    findings.append(
        Finding(
            "CAPTIONS",
            "REVIEW" if captions else "NOT APPLICABLE",
            "Keep figure captions left-aligned and on the same page",
            f"Detected {len(captions)} caption(s); " + ("an alignment customization was found, but output still needs review." if caption_alignment else "no reliable compatible left-alignment enforcement was detected."),
            remediation="Inspect the PDF. Do not add an incompatible caption package as a quick fix.",
        )
    )

    tabulars = list(re.finditer(r"\\begin\s*\{(?:tabular|tabularx|longtable|xltabular)\}", text))
    for number, match in enumerate(tabulars, 1):
        prior = text[max(0, match.start() - 1200) : match.start()]
        last_table = prior.rfind("\\begin{table}")
        if last_table >= 0:
            prior = prior[last_table:]
        header_tag = bool(re.search(r"\\tagpdfsetup\s*\{[^{}]*table/header-(?:rows|columns)\s*=", prior, re.S))
        findings.append(
            Finding(
                f"TABLE-HEADERS-{number:03d}", "PASS" if header_tag else "FAIL", "Identify at least one table header row or column",
                "A nearby table header tagging declaration was found." if header_tag else "No nearby table header tagging declaration was found.",
                location=f"{main}:{line_for_position(text, match.start())}",
                remediation="Declare the visible header rows/columns with current LaTeX tagging syntax and simplify complex tables.",
            )
        )
    if not tabulars:
        findings.append(Finding("TABLE-HEADERS", "NOT APPLICABLE", "Identify table headers", "No supported table environments were detected."))

    bibliography = positions["references"] >= 0
    bib_in_toc = bool(re.search(r"heading\s*=\s*(?:bibintoc|subbibintoc)", text)) or "sectionwithreferences" in text
    findings.append(
        Finding(
            "REFERENCES", "PASS" if bibliography and bib_in_toc else "FAIL", "Include a bibliography or reference list in the ToC",
            "Bibliography command and ToC-aware heading detected." if bibliography and bib_in_toc else "Bibliography missing or its ToC integration was not detected.",
            location=source_location(sources, r"\\(?:printbibliography|bibliography|begin\s*\{thebibliography\})"),
            remediation="Add the required reference list with a chapter-styled, non-Chapter heading and ToC entry.",
        )
    )

    has_appendix = positions["appendix"] >= 0
    findings.append(
        Finding(
            "APPENDICES", "REVIEW" if has_appendix else "NOT APPLICABLE", "Format appendices as titled chapter equivalents with continued pagination",
            "Appendix commands detected; verify titles, A/B/C order, new pages, ToC, and continuous pagination." if has_appendix else "No appendices detected.",
            location=source_location(sources, r"\\(?:appendices|appendix)\b"),
            remediation="Use the class appendix mechanism and inspect the generated PDF.",
        )
    )

    symbols = bool(
        re.search(
            r"\\(?:printnomenclature|printglossar(?:y|ies)|listofsymbols)\b|List of (?:Symbols|Abbreviations)",
            text,
            re.I,
        )
    )
    findings.append(
        Finding(
            "SYMBOLS",
            "REVIEW" if symbols else "NOT APPLICABLE",
            "Place an optional symbols/abbreviations list after the ToC and list it in the ToC",
            "A possible symbols/abbreviations list was detected; verify placement and ToC entry." if symbols else "No symbols/abbreviations list detected.",
            remediation="If included, place it after the ToC and add a chapter-level ToC entry.",
        )
    )

    findings.append(
        Finding(
            "TOC-CONTENT",
            "REVIEW",
            "Ensure ToC titles, page numbers, leader dots, and inclusion rules are correct",
            "Source structure was checked, but exact generated titles, destinations, and page alignment require PDF review.",
            remediation="Compare every generated ToC entry with the corresponding heading and page.",
        )
    )

    findings.append(
        Finding(
            "FIGURE-PLACEMENT",
            "REVIEW" if visual_count else "NOT APPLICABLE",
            "Keep figures in number order, within margins, with required group headings",
            f"Detected {visual_count} visual command(s); placement and margin fit require output review." if visual_count else "No supported visual commands detected.",
            remediation="Inspect the compiled PDF, including float order and grouped-figure headings.",
        )
    )

    supplemental = bool(re.search(r"supplemental (?:file|material)|supplementary (?:file|material)", text, re.I))
    findings.append(
        Finding(
            "SUPPLEMENTAL",
            "REVIEW" if supplemental else "NOT APPLICABLE",
            "Document deposited supplemental files on a numbered appendix page",
            "Possible supplemental material detected; verify appendix title, description, and filename." if supplemental else "No obvious supplemental-file language detected.",
            remediation="If applicable, add a numbered appendix page with the material description and filename.",
        )
    )

    published_terms = bool(re.search(r"previously published|reprinted|permission to reprint|adapted from", text, re.I))
    findings.append(
        Finding(
            "PUBLISHED", "REVIEW", "Acknowledge previously published material and permission",
            "Possible publication/reprint language detected; verify first-page citation and permissions." if published_terms else "No obvious previously published-material language detected; only the author can confirm non-applicability.",
            remediation="Confirm publication history, collaborator contributions, and permission with the author.",
        )
    )

    fallback_status = {
        "adjustbox": ("REVIEW", "currently-incompatible"),
        "babel": ("REVIEW", "unchecked"),
        "biblatex": ("REVIEW", "partially-compatible"),
        "csquotes": ("REVIEW", "partially-compatible"),
        "float": ("PASS", "compatible"),
        "graphicx": ("PASS", "compatible"),
        "hyperref": ("REVIEW", "partially-compatible"),
        "makecell": ("REVIEW", "partially-compatible"),
        "pgfplots": ("REVIEW", "currently-incompatible"),
        "chemfig": ("REVIEW", "currently-incompatible"),
        "caption": ("REVIEW", "currently-incompatible"),
        "mhchem": ("REVIEW", "unchecked"),
        "sectsty": ("REVIEW", "partially-compatible"),
        "varwidth": ("REVIEW", "currently-incompatible"),
    }
    for package in packages:
        if package not in fallback_status:
            continue
        status, registry = fallback_status[package]
        findings.append(
            Finding(
                f"PACKAGE-{package.upper()}", status, "Use packages compatible with accessible PDF tagging",
                f"Dated 2026-11-05 fallback: `{package}` is `{registry}`. Refresh against the live registry.",
                source=TAGGING_SOURCE,
                remediation="Check the live registry and package documentation; document any mitigation.",
            )
        )

    findings.extend(
        [
            Finding("TITLE-DATA", "REVIEW", "Verify title-page and committee facts in University records", "Private institutional facts cannot be verified from the thesis files.", remediation="Author verifies name, degree data, year, and committee; do not request credentials."),
            Finding("ALT-TEXT-AUTHOR", "REVIEW" if visual_count else "NOT APPLICABLE", "Obtain author review of scientific alt text", "Automated presence checks do not establish semantic accuracy.", remediation="Label drafts for author review and record confirmation."),
            Finding("DEPARTMENT", "REVIEW", "Meet department-specific formatting and citation requirements", "Graduate College rules do not replace department requirements.", remediation="Obtain and audit the applicable department rules separately."),
            Finding("COLLABORATORS", "REVIEW", "Acknowledge collaborator contributions when applicable", "Authorship and reused contributions cannot be inferred reliably.", remediation="Author confirms applicability and supplies accurate language."),
        ]
    )
    return findings, packages


def pdf_findings(
    pdf: Path | None, expected_copyright: bool = False
) -> tuple[list[Finding], dict[str, str]]:
    findings: list[Finding] = []
    tools = {name: shutil.which(name) or "" for name in ("pdfinfo", "pdffonts", "pdftotext", "verapdf")}
    if pdf is None:
        for req, label in (
            ("PDF-METADATA", "Inspect final PDF metadata and tagging"),
            ("PAGINATION", "Verify visible Arabic pagination"),
            ("PDF-FONTS", "Verify fonts are embedded"),
            ("PDF-UA", "Validate PDF/UA conformance"),
        ):
            findings.append(Finding(req, "UNCHECKED", label, "No PDF was supplied."))
        return findings, tools
    if not pdf.exists():
        findings.append(Finding("PDF-FILE", "FAIL", "Supply the final compiled PDF", f"PDF not found: {pdf}"))
        return findings, tools

    info: dict[str, str] = {}
    if tools["pdfinfo"]:
        ok, output = run_tool([tools["pdfinfo"], str(pdf)])
        if ok:
            info = parse_pdfinfo(output)
            tagged = info.get("Tagged", "").lower() == "yes"
            page_size = info.get("Page size", "")
            letter = "612 x 792" in page_size or "letter" in page_size.lower()
            metadata = bool(info.get("Title")) and bool(info.get("Author"))
            findings.extend(
                [
                    Finding("PDF-TAGGING", "PASS" if tagged else "FAIL", "Produce a tagged accessible PDF", f"pdfinfo Tagged: {info.get('Tagged', 'unknown')}.", location=str(pdf), remediation="Enable DocumentMetadata tagging and validate the result."),
                    Finding("PDF-PAGE-SIZE", "PASS" if letter else "FAIL", "Use US letter pages", f"pdfinfo Page size: {page_size or 'unknown'}.", location=str(pdf)),
                    Finding("PDF-METADATA", "PASS" if metadata else "FAIL", "Provide PDF title and author metadata", f"Title={info.get('Title', '')!r}; Author={info.get('Author', '')!r}.", location=str(pdf), remediation="Set title/author and use hyperref pdfusetitle or equivalent."),
                ]
            )
        else:
            findings.append(Finding("PDF-INFO", "UNCHECKED", "Inspect PDF metadata", f"pdfinfo failed: {output.strip()}"))
    else:
        findings.append(Finding("PDF-INFO", "UNCHECKED", "Inspect PDF metadata", "pdfinfo is unavailable."))

    if tools["pdffonts"]:
        ok, output = run_tool([tools["pdffonts"], str(pdf)])
        if ok:
            font_lines = [line for line in output.splitlines() if re.search(r"\s(?:yes|no)\s+(?:yes|no)\s+(?:yes|no)\s+\d+\s+\d+\s*$", line)]
            unembedded = [line for line in font_lines if re.search(r"\sno\s+(?:yes|no)\s+(?:yes|no)\s+\d+\s+\d+\s*$", line)]
            findings.append(
                Finding("PDF-FONTS", "PASS" if font_lines and not unembedded else "FAIL", "Embed all PDF fonts", f"Inspected {len(font_lines)} font entries; {len(unembedded)} appear unembedded.", location=str(pdf), remediation="Use embeddable fonts and inspect pdffonts output.")
            )
        else:
            findings.append(Finding("PDF-FONTS", "UNCHECKED", "Embed all PDF fonts", f"pdffonts failed: {output.strip()}"))
    else:
        findings.append(Finding("PDF-FONTS", "UNCHECKED", "Embed all PDF fonts", "pdffonts is unavailable."))

    if tools["pdftotext"]:
        ok, output = run_tool([tools["pdftotext"], "-layout", str(pdf), "-"])
        if ok:
            pages = output.split("\f")
            if pages and not pages[-1].strip():
                pages.pop()
            abstract_page = next((index for index, page in enumerate(pages) if re.search(r"^\s*Abstract\s*$", page, re.M)), None)
            extracted_copyright = any(
                "Copyright" in page or "©" in page for page in pages[:2]
            )
            has_copyright = expected_copyright or extracted_copyright
            copyright_wording = bool(
                pages
                and re.search(
                    r"\bCopyright\s+\d{4}\s+\S", pages[0], re.I
                )
            )
            findings.append(
                Finding(
                    "COPYRIGHT-FORMAT",
                    (
                        "PASS"
                        if expected_copyright and copyright_wording
                        else "FAIL"
                        if expected_copyright
                        else "NOT APPLICABLE"
                    ),
                    "Format an optional copyright notice as Copyright, year, and student name",
                    (
                        "The first PDF page uses the required Copyright–year–name wording."
                        if expected_copyright and copyright_wording
                        else "A copyright page is requested, but the required Copyright–year–name wording was not extracted from its first page."
                        if expected_copyright
                        else "No copyright page is requested in the source."
                    ),
                    location=str(pdf),
                    remediation="Use `Copyright YEAR STUDENT NAME`, centered horizontally and vertically, and verify the protected year/name values.",
                )
            )
            expected_abstract_index = 2 if has_copyright else 1
            abstract_number = None
            if abstract_page is not None:
                lines = [line.strip() for line in pages[abstract_page].splitlines() if line.strip()]
                numeric = [line for line in lines[-5:] if re.fullmatch(r"\d+", line)]
                abstract_number = int(numeric[-1]) if numeric else None
            expected_number = 3 if has_copyright else 2
            pagination_ok = abstract_page == expected_abstract_index and abstract_number == expected_number
            findings.append(
                Finding("PAGINATION", "PASS" if pagination_ok else "FAIL", "Begin visible Arabic numbering on the abstract and continue it", f"Abstract physical index={None if abstract_page is None else abstract_page + 1}; visible number={abstract_number}; copyright={has_copyright} (source={expected_copyright}, extracted={extracted_copyright}).", location=str(pdf), remediation="Count optional copyright and title pages but suppress their visible numbers; do not restart numbering.")
            )
            blank_pages = [index + 1 for index, page in enumerate(pages) if not page.strip()]
            findings.append(
                Finding("BLANK-PAGES", "PASS" if not blank_pages else "REVIEW", "Do not include completely blank pages", "No text-empty pages detected." if not blank_pages else f"Text extraction found possible blank pages: {blank_pages}.", location=str(pdf), remediation="Inspect suspected pages visually; image-only pages can be false positives.")
            )
            toc_present = any(re.search(r"^\s*(?:Contents|Table of Contents)\s*$", page, re.M) for page in pages)
            findings.append(Finding("TOC-PDF", "PASS" if toc_present else "FAIL", "Include the generated Table of Contents", "A Contents heading was extracted." if toc_present else "No Contents heading was extracted.", location=str(pdf)))
        else:
            findings.append(Finding("PDF-TEXT", "UNCHECKED", "Inspect PDF pagination and text", f"pdftotext failed: {output.strip()}"))
    else:
        findings.append(Finding("PDF-TEXT", "UNCHECKED", "Inspect PDF pagination and text", "pdftotext is unavailable."))

    if tools["verapdf"]:
        ok, output = run_tool([tools["verapdf"], "--format", "text", str(pdf)])
        passed = ok and bool(re.search(r"compliant\s*=\s*true|PASS", output, re.I))
        findings.append(Finding("PDF-UA", "PASS" if passed else "FAIL", "Validate PDF/UA with a conformance validator", output.strip()[-1000:] or "veraPDF returned no output.", location=str(pdf), remediation="Review the veraPDF report; tagging alone is not conformance."))
    else:
        findings.append(Finding("PDF-UA", "UNCHECKED", "Validate PDF/UA with a conformance validator", "veraPDF is unavailable; no conformance claim can be made.", location=str(pdf)))
    return findings, tools


def markdown_report(report: dict) -> str:
    lines = [
        "# UIUC Thesis Format Audit",
        "",
        f"- Audit date: {report['metadata']['audit_date']}",
        f"- Project: `{report['metadata']['project']}`",
        f"- Main source: `{report['metadata']['main']}`",
        f"- PDF: `{report['metadata'].get('pdf') or 'not supplied'}`",
        f"- Live-source currency: **{report['metadata']['live_source_currency']}**",
        "- This is a pre-deposit aid, not Graduate College approval or a PDF/UA certification.",
        "",
        "## Summary",
        "",
    ]
    for status in STATUSES:
        lines.append(f"- {status}: {report['summary'].get(status, 0)}")
    lines.extend(["", "## Findings", "", "| ID | Status | Requirement | Evidence | Source | Location | Remediation |", "|---|---|---|---|---|---|---|"])
    for item in report["findings"]:
        def safe(value: str) -> str:
            return str(value).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {safe(item['requirement_id'])} | **{safe(item['status'])}** | {safe(item['requirement'])} | {safe(item['evidence'])} | {safe(item['source'])} | {safe(item['location'])} | {safe(item['remediation'])} |"
        )
    lines.extend(["", "## Package inventory", "", ", ".join(f"`{name}`" for name in report["metadata"]["packages"]) or "No packages detected.", "", "Refresh every package against the live tagging registry before relying on the dated fallback.", ""])
    return "\n".join(lines)


def build_report(args: argparse.Namespace) -> dict:
    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        raise ValueError(f"Project directory not found: {project}")
    main_candidate = Path(args.main).expanduser()
    if not main_candidate.is_absolute():
        main_candidate = project / main_candidate
    main = ensure_within(main_candidate, project, "Main source")
    if not main.is_file():
        raise ValueError(f"Main source not found: {main}")
    pdf: Path | None = None
    if args.pdf:
        pdf_candidate = Path(args.pdf).expanduser()
        if not pdf_candidate.is_absolute():
            pdf_candidate = project / pdf_candidate
        pdf = ensure_within(pdf_candidate, project, "PDF")

    sources, expanded, warnings = collect_sources(main, project)
    class_path = project / "uofithesis.cls"
    class_text = strip_comments(class_path.read_text(encoding="utf-8", errors="replace")) if class_path.exists() else ""
    findings, packages = source_findings(project, main, sources, expanded, class_text)
    expected_copyright = bool(re.search(r"\\copyrightpage\b", expanded))
    pdf_items, tools = pdf_findings(pdf, expected_copyright=expected_copyright)
    findings.extend(pdf_items)
    for index, warning in enumerate(warnings, 1):
        findings.append(Finding(f"SOURCE-INCLUDE-{index:03d}", "REVIEW", "Resolve all included source files", warning, location=str(main)))
    order = {status: index for index, status in enumerate(STATUSES)}
    findings.sort(key=lambda item: (order[item.status], item.requirement_id))
    summary = Counter(item.status for item in findings)
    return {
        "schema_version": "1.0",
        "metadata": {
            "audit_date": date.today().isoformat(),
            "project": str(project),
            "main": str(main),
            "pdf": str(pdf) if pdf else "",
            "authority": PRIMARY_SOURCE,
            "live_source_currency": (
                f"VERIFIED by invoking workflow on {args.live_source_date}"
                if args.live_source_date
                else "UNCHECKED — the invoking skill must refresh live sources"
            ),
            "packages": packages,
            "tools": tools,
        },
        "summary": {status: summary.get(status, 0) for status in STATUSES},
        "findings": [asdict(item) for item in findings],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="Thesis project root")
    parser.add_argument("--main", required=True, help="Main .tex file, absolute or relative to project")
    parser.add_argument("--pdf", help="Final PDF, absolute or relative to project")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", help="Write report to this path instead of stdout")
    parser.add_argument(
        "--live-source-date",
        help="YYYY-MM-DD; provide only after checking the live Graduate College and tagging-registry pages",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    if args.live_source_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.live_source_date):
        print("error: --live-source-date must use YYYY-MM-DD", file=sys.stderr)
        return 2
    try:
        report = build_report(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n" if args.format == "json" else markdown_report(report)
    if args.output:
        output = Path(args.output).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 1 if report["summary"].get("FAIL", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
