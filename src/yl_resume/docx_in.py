"""Turn a Word resume back into resume.md.

Reads the layout the original Word resume uses (and that docx_out writes):
  * first paragraph: the name; the centered paragraph after it: contact items separated by ``|``
  * an all-bold paragraph with no tab (or with a bottom border): a section, ``## Title``
  * a bulleted paragraph: ``- item``
  * a paragraph starting in bold (not a ``Label:``): ``### Org – Place | Dates`` (text after the first tab is the date)
  * a paragraph starting in italics: ``#### Role | Dates``
  * anything else: a plain paragraph, with **bold**, _italic_ and [links](url) kept
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.hyperlink import Hyperlink
from docx.text.paragraph import Paragraph

MD_SPECIAL = re.compile(r"([\\`*_\[\]])")


@dataclass
class Seg:
    text: str
    bold: bool = False
    italic: bool = False
    url: str | None = None


def _segments(p: Paragraph) -> list[Seg]:
    segs: list[Seg] = []
    for item in p.iter_inner_content():
        if isinstance(item, Hyperlink):
            url = item.address or None
            if url and item.fragment:
                url += "#" + item.fragment
            segs += [Seg(r.text, bool(r.bold), bool(r.italic), url) for r in item.runs]
        else:
            segs.append(Seg(item.text, bool(item.bold), bool(item.italic)))
    # Merge neighbours with the same formatting (Word splits text into many runs).
    merged: list[Seg] = []
    for s in segs:
        if not s.text:
            continue
        last = merged[-1] if merged else None
        if last and (last.bold, last.italic, last.url) == (s.bold, s.italic, s.url):
            last.text += s.text
        else:
            merged.append(Seg(s.text, s.bold, s.italic, s.url))
    return merged


def _md(segs: list[Seg], plain_bold=False, plain_italic=False) -> str:
    """Segments to inline Markdown. plain_* drops a marker the heading level already implies."""
    out = []
    for s in segs:
        core = s.text.strip()
        if not core:
            out.append(s.text)
            continue
        lead, trail = s.text[: len(s.text) - len(s.text.lstrip())], s.text[len(s.text.rstrip()) :]
        text = MD_SPECIAL.sub(r"\\\1", core)
        if s.italic and not plain_italic:
            text = f"_{text}_"
        if s.bold and not plain_bold:
            text = f"**{text}**"
        if s.url:
            text = f"[{text}]({s.url})"
        out.append(lead + text + trail)
    return re.sub(r"[ \t]+", " ", "".join(out)).strip()


def _split_tab(segs: list[Seg]) -> tuple[list[Seg], list[Seg]]:
    """Split at the first tab: left text and right-aligned text (extra trailing tabs dropped)."""
    left: list[Seg] = []
    right: list[Seg] = []
    target = left
    for s in segs:
        if target is left and "\t" in s.text:
            before, after = s.text.split("\t", 1)
            left.append(Seg(before, s.bold, s.italic, s.url))
            target = right
            s = Seg(after, s.bold, s.italic, s.url)
        target.append(Seg(s.text.replace("\t", " "), s.bold, s.italic, s.url))
    return left, right


def _dated(segs: list[Seg], level: str, plain_italic=False) -> str:
    left, right = _split_tab(segs)
    text = f"{level} {_md(left, plain_italic=plain_italic)}"
    right_md = _md(right, plain_italic=True)
    return f"{text} | {right_md}" if right_md else text


def _is_bullet(p: Paragraph) -> bool:
    ppr = p._p.pPr
    return (ppr is not None and ppr.numPr is not None) or p.style.name.startswith("List")


def _has_bottom_border(p: Paragraph) -> bool:
    ppr = p._p.pPr
    return ppr is not None and ppr.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pBdr") is not None


def _yaml_str(value: str) -> str:
    if re.search(r'^[\[\]{}&*!|>\'"%@`#,?:-]|: | #', value):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return value


def to_markdown(path: Path) -> str:
    doc = Document(path)
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]
    if not paragraphs:
        raise SystemExit(f"{path} has no text")

    name = paragraphs[0].text.strip()
    if name.isupper():
        name = name.title()
    rest = paragraphs[1:]

    contact: list[str] = []
    if rest and rest[0].alignment == WD_ALIGN_PARAGRAPH.CENTER and not _is_bullet(rest[0]):
        contact = [c.strip() for c in _md(_segments(rest[0])).split("|") if c.strip()]
        rest = rest[1:]

    blocks: list[tuple[str, str]] = []
    for p in rest:
        segs = _segments(p)
        if not segs:
            continue
        text = p.text.strip()
        first = next(s for s in segs if s.text.strip())
        if _is_bullet(p):
            blocks.append(("li", "- " + _md(segs)))
        elif _has_bottom_border(p) or (text.isupper() and "\t" not in p.text and all(s.bold for s in segs if s.text.strip())):
            blocks.append(("h2", "## " + (text.title() if text.isupper() else text)))
        elif first.bold and not first.text.rstrip().endswith(":"):
            blocks.append(("h3", _dated(segs, "###")))
        elif first.italic:
            blocks.append(("h4", _dated(segs, "####", plain_italic=True)))
        else:
            blocks.append(("p", _md(segs)))

    title = doc.core_properties.title or f"{name} Resume"
    lines = ["---", f"name: {_yaml_str(name)}", f"title: {_yaml_str(title)}"]
    if contact:
        lines.append("contact:")
        lines += [f"  - {_yaml_str(c)}" for c in contact]
    lines.append("---")
    out = "\n".join(lines) + "\n"
    previous = None
    for kind, text in blocks:
        # One blank line between blocks; list items of the same list sit on consecutive lines.
        tight = previous is None or (previous == "li" and kind == "li")
        out += ("\n" if tight else "\n\n") + text
        previous = kind
    return out + "\n"
