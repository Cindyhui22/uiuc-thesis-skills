#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_thesis.py"


def run_checker(project: Path, output_format: str = "json", pdf: Path | None = None):
    command = [
        sys.executable,
        str(SCRIPT),
        "--project",
        str(project),
        "--main",
        "thesis.tex",
        "--format",
        output_format,
    ]
    if pdf:
        command.extend(["--pdf", str(pdf)])
    return subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)


class CheckerTests(unittest.TestCase):
    def write_project(self, root: Path, violations: bool) -> None:
        preamble = r"""
\DocumentMetadata{lang=en,pdfstandard=ua-2,tagging=on}
\documentclass{uofithesis}
\usepackage{graphicx}
\title{Example Thesis}
\author{Example Author}
\department{Example Major}
\degreeyear{2026}
\committee{\item Professor Example Person, Chair}
"""
        if violations:
            setup = r"\justifying\AtBeginDocument{\setcounter{tocdepth}{3}}"
            abstract = r"\abstract{Text\footnote{Not allowed}.}"
            lists = r"\listoffigures"
            image = r"\includegraphics{figure.png}"
            table_setup = ""
        else:
            setup = r"\AtBeginDocument{\onehalfspacing\raggedright\setcounter{tocdepth}{1}}"
            abstract = r"\abstract{English abstract text.}"
            lists = ""
            image = r"\includegraphics[alt={A measured example used in the chapter.}]{figure.png}"
            table_setup = r"\tagpdfsetup{table/header-rows={1}}"
        body = rf"""
{setup}
\begin{{document}}
\maketitle
{abstract}
\tableofcontents
{lists}
\section{{Chapter}}
\begin{{figure}}{image}\caption{{Example}}\end{{figure}}
\begin{{table}}{table_setup}\begin{{tabular}}{{ll}}Header & Value\\A & 1\end{{tabular}}\caption{{Data}}\end{{table}}
\printbibliography[heading=bibintoc,title={{References}}]
\end{{document}}
"""
        (root / "thesis.tex").write_text(preamble + body, encoding="utf-8")
        (root / "uofithesis.cls").write_text(
            r"\LoadClass[letterpaper,12pt]{article}\RequirePackage{geometry}\geometry{margin=1in}",
            encoding="utf-8",
        )

    def findings(self, result) -> dict[str, str]:
        self.assertIn(result.returncode, (0, 1), result.stderr)
        report = json.loads(result.stdout)
        return {item["requirement_id"]: item["status"] for item in report["findings"]}

    def test_detects_core_source_violations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_project(root, violations=True)
            found = self.findings(run_checker(root))
            self.assertEqual(found["SPACING"], "FAIL")
            self.assertEqual(found["ALIGNMENT"], "FAIL")
            self.assertEqual(found["TOC-DEPTH"], "FAIL")
            self.assertEqual(found["TOC-LISTS"], "FAIL")
            self.assertEqual(found["ABSTRACT"], "FAIL")
            self.assertEqual(found["ALT-TEXT-IMG-001"], "FAIL")
            self.assertEqual(found["TABLE-HEADERS-001"], "FAIL")

    def test_accepts_core_source_controls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_project(root, violations=False)
            found = self.findings(run_checker(root))
            for requirement in (
                "SPACING",
                "ALIGNMENT",
                "TOC-DEPTH",
                "TOC-LISTS",
                "ABSTRACT",
                "ALT-TEXT-IMG-001",
                "TABLE-HEADERS-001",
            ):
                self.assertEqual(found[requirement], "PASS", requirement)

    def test_markdown_and_json_expose_same_requirement_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_project(root, violations=False)
            json_result = run_checker(root, "json")
            markdown_result = run_checker(root, "markdown")
            report = json.loads(json_result.stdout)
            for item in report["findings"]:
                self.assertIn(item["requirement_id"], markdown_result.stdout)

    def test_bundled_sample_has_expected_high_signal_results(self):
        sample = Path(__file__).resolve().parents[3] / "uofithesis-main"
        result = run_checker(sample, "json", sample / "thesis.pdf")
        found = self.findings(result)
        self.assertEqual(found["DOC-ORDER"], "PASS")
        self.assertEqual(found["SPACING"], "FAIL")
        self.assertEqual(found["TOC-LISTS"], "PASS")
        self.assertEqual(found["REFERENCES"], "PASS")
        self.assertEqual(found["PAGINATION"], "PASS")


if __name__ == "__main__":
    unittest.main()
