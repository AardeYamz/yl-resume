"""Build a one-page PDF resume from a Markdown file.

Markdown conventions (see resume.md):
  * YAML front matter: ``name``, ``title`` (PDF metadata) and ``contact`` (list of inline Markdown items).
  * ``## Section`` headings get a rule underneath.
  * ``### Organization – Place | Dates`` and ``#### Role | Dates``: text after `` | `` is right-aligned.
"""

from __future__ import annotations

import html
import re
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
    """Wrap h3/h4 text in a left span, and ``### Left | Right`` into left and right spans, so CSS can push the right
    part over. Wrapping even undated headings keeps flex layout from spreading their bold and plain parts apart."""

    def run(self, root: etree.Element) -> None:
        for el in root.iter():
            if el.tag in ("h3", "h4") and el.text and len(el) == 0:
                left, _, right = el.text.rpartition(SPLIT) if SPLIT in el.text else (el.text, "", "")
                el.text = None
                for cls, text in (("left", left), ("right", right)):
                    if text.strip():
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


def parse(source: str) -> tuple[dict, etree.Element]:
    """Front matter, plus the body as an element tree (a <div> of h2/h3/h4/ul/p), for non-HTML writers."""
    meta, body = split_front_matter(source)
    content = markdown.markdown(body, extensions=[ResumeExtension()])
    return meta, etree.fromstring(f"<div>{content}</div>")


def inline(md_text: str) -> str:
    """Render a short Markdown string without the wrapping <p>."""
    out = markdown.markdown(md_text)
    return out.removeprefix("<p>").removesuffix("</p>")


def render_html(source: str, standalone: bool = False) -> str:
    """The page WeasyPrint prints; ``standalone`` is the copy to share, without the font files on this machine."""
    meta, body = split_front_matter(source)
    name = meta.get("name", "")
    contact = " <span class=sep>|</span> ".join(inline(str(c)) for c in meta.get("contact", []))
    content = markdown.markdown(body, extensions=[ResumeExtension()])
    fonts = PACKAGE / "fonts"
    css = (PACKAGE / "resume.css").read_text(encoding="utf-8").replace("{fonts}", Path(str(fonts)).as_uri())
    if standalone:
        css = re.sub(r"@font-face \{.*?\}\n", "", css)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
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
