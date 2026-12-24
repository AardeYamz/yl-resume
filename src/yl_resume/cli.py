"""Command-line entry points.

  yl-resume [resume.md]          -> dist/resume.pdf and dist/resume.docx (--exports: also .html, .json and .xml)
  yl-resume-import resume.docx   -> resume.md, then the same build
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from yl_resume.build import build, render_html
from yl_resume.data_out import to_json, to_xml
from yl_resume.docx_in import to_markdown
from yl_resume.docx_out import write_docx


def _build_all(source: Path, pdf: Path, docx: Path | None, max_pages: int) -> None:
    pages = build(source, pdf, max_pages)
    print(f"Wrote {pdf} ({pages} page{'s' if pages != 1 else ''})", file=sys.stderr)
    if docx:
        write_docx(source.read_text(encoding="utf-8"), docx)
        print(f"Wrote {docx}", file=sys.stderr)


def _output_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-o", "--output", type=Path, default=Path("dist/resume.pdf"), help="PDF path")
    parser.add_argument("--docx", type=Path, help="Word path (default: next to the PDF, same name)")
    parser.add_argument("--no-docx", action="store_true", help="skip the Word file")
    parser.add_argument("--max-pages", type=int, default=1, help="fail if the PDF is longer (0 for no limit)")


def _docx_path(args: argparse.Namespace) -> Path | None:
    return None if args.no_docx else args.docx or args.output.with_suffix(".docx")


def build_main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build the resume Markdown into PDF and Word.")
    parser.add_argument("source", nargs="?", default="resume.md", type=Path)
    _output_args(parser)
    parser.add_argument("--html", type=Path, help="also write the intermediate HTML here (for debugging)")
    parser.add_argument("--exports", action="store_true", help="also write .html, .json and .xml next to the PDF")
    args = parser.parse_args(argv)
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render_html(args.source.read_text(encoding="utf-8")), encoding="utf-8")
    _build_all(args.source, args.output, _docx_path(args), args.max_pages)
    if args.exports:
        source = args.source.read_text(encoding="utf-8")
        exports = {".html": render_html(source, standalone=True), ".json": to_json(source), ".xml": to_xml(source)}
        for suffix, text in exports.items():
            path = args.output.with_suffix(suffix)
            path.write_text(text, encoding="utf-8")
            print(f"Wrote {path}", file=sys.stderr)


def import_main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Convert a Word resume to Markdown, then build PDF and Word from it.")
    parser.add_argument("docx_source", type=Path, help="the .docx to import")
    parser.add_argument("--md", type=Path, default=Path("resume.md"), help="Markdown to write (default: resume.md)")
    parser.add_argument("--no-build", action="store_true", help="only write the Markdown")
    _output_args(parser)
    args = parser.parse_args(argv)
    args.md.parent.mkdir(parents=True, exist_ok=True)
    args.md.write_text(to_markdown(args.docx_source), encoding="utf-8")
    print(f"Wrote {args.md}", file=sys.stderr)
    if not args.no_build:
        _build_all(args.md, args.output, _docx_path(args), args.max_pages)
