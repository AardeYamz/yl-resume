"""Build a one-page PDF resume from a Markdown file.

Markdown conventions (see resume.md):
  * YAML front matter: ``name``, ``title`` (PDF metadata) and ``contact`` (list of inline Markdown items).
  * ``## Section`` headings get a rule underneath.
  * ``### Organization – Place | Dates`` and ``#### Role | Dates``: text after `` | `` is right-aligned.
"""

from __future__ import annotations

import argparse
import html
import sys
import xml.etree.ElementTree as etree
from importlib.resources import files
from pathlib import Path

import markdown
import yaml
from markdown.treeprocessors import Treeprocessor
from weasyprint import HTML

PACKAGE = files("yl_resume")
SPLIT = " | "


class RightAlignedDates(Treeprocessor):
    """Split ``### Left | Right`` headings into two spans so CSS can push the right part over."""

    def run(self, root: etree.Element) -> None:
        for el in root.iter():
            if el.tag in ("h3", "h4") and el.text and SPLIT in el.text and len(el) == 0:
                left, right = el.text.rsplit(SPLIT, 1)
                el.text = None
                for cls, text in (("left", left), ("right", right)):
                    span = etree.SubElement(el, "span", {"class": cls})
                    span.text = text.strip()


class ResumeExtension(markdown.Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        # Above the inline processor (priority 20), so bold/links inside each half still render.
        md.treeprocessors.register(RightAlignedDates(md), "right_aligned_dates", 25)


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    _, front, body = text.split("---", 2)
    return yaml.safe_load(front) or {}, body


def inline(md_text: str) -> str:
    """Render a short Markdown string without the wrapping <p>."""
    out = markdown.markdown(md_text)
    return out.removeprefix("<p>").removesuffix("</p>")


def render_html(source: str) -> str:
    meta, body = split_front_matter(source)
    name = meta.get("name", "")
    contact = " <span class=sep>|</span> ".join(inline(str(c)) for c in meta.get("contact", []))
    content = markdown.markdown(body, extensions=[ResumeExtension()])
    fonts = PACKAGE / "fonts"
    css = (PACKAGE / "resume.css").read_text(encoding="utf-8").replace("{fonts}", Path(str(fonts)).as_uri())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(meta.get("title", name))}</title>
<meta name="author" content="{html.escape(name)}">
<style>{css}</style>
</head>
<body>
<header><h1>{html.escape(name)}</h1><p class="contact">{contact}</p></header>
{content}
</body>
</html>
"""


def build(src: Path, out: Path, max_pages: int | None = 1) -> int:
    document = HTML(string=render_html(src.read_text(encoding="utf-8")), base_url=str(src.parent)).render()
    pages = len(document.pages)
    if max_pages and pages > max_pages:
        raise SystemExit(f"{src} renders to {pages} pages (limit {max_pages}); trim it or raise --max-pages.")
    out.parent.mkdir(parents=True, exist_ok=True)
    document.write_pdf(out)
    return pages


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", nargs="?", default="resume.md", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("dist/resume.pdf"))
    parser.add_argument("--html", type=Path, help="also write the intermediate HTML here (for debugging)")
    parser.add_argument("--max-pages", type=int, default=1, help="fail if longer than this (0 for no limit)")
    args = parser.parse_args(argv)
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render_html(args.source.read_text(encoding="utf-8")), encoding="utf-8")
    pages = build(args.source, args.output, args.max_pages)
    print(f"Wrote {args.output} ({pages} page{'s' if pages != 1 else ''})", file=sys.stderr)


if __name__ == "__main__":
    main()
