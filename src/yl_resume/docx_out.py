"""Write the resume Markdown as a Word document laid out like the PDF.

Same structure as the original Word resume: Times New Roman, 0.5" margins, a right tab stop at the text edge for dates,
``List Bullet`` bullets, and section titles with a bottom border. Contact items become real Word hyperlinks.
"""

from __future__ import annotations

import xml.etree.ElementTree as etree
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

from yl_resume.build import parse

FONT = "Times New Roman"
MARGIN = Inches(0.5)
TEXT_WIDTH = Inches(8.5) - 2 * MARGIN


def _set_font(style_or_run_font, size: float | None = None) -> None:
    style_or_run_font.name = FONT
    if size:
        style_or_run_font.size = Pt(size)


def _run(paragraph: Paragraph, text: str, bold: bool, italic: bool, size: float | None):
    run = paragraph.add_run(text)
    run.bold = bold or None
    run.italic = italic or None
    if size:
        run.font.size = Pt(size)
    return run


def _hyperlink(paragraph: Paragraph, url: str, text: str, bold: bool, italic: bool, size: float | None) -> None:
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = _run(paragraph, text, bold, italic, size)
    link.append(run._r)  # move the run inside the hyperlink
    paragraph._p.append(link)


def _inline(paragraph: Paragraph, el: etree.Element, bold=False, italic=False, size=None, url=None) -> None:
    """Emit an element's text and children as runs, carrying bold/italic/link down the tree."""

    def emit(text: str | None) -> None:
        if not text:
            return
        if url:
            _hyperlink(paragraph, url, text, bold, italic, size)
        else:
            _run(paragraph, text, bold, italic, size)

    emit(el.text)
    for child in el:
        _inline(
            paragraph,
            child,
            bold=bold or child.tag in ("strong", "b"),
            italic=italic or child.tag in ("em", "i"),
            size=size,
            url=child.get("href") if child.tag == "a" else url,
        )
        emit(child.tail)


def _bottom_border(paragraph: Paragraph) -> None:
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "auto")):
        bottom.set(qn(key), value)
    border.append(bottom)
    paragraph._p.get_or_add_pPr().append(border)


def _dated_line(doc, el: etree.Element, italic: bool) -> None:
    """h3/h4: left part, a tab, then the right-aligned dates."""
    p = doc.add_paragraph()
    p.paragraph_format.tab_stops.add_tab_stop(TEXT_WIDTH, WD_TAB_ALIGNMENT.RIGHT)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(2)
    spans = {s.get("class"): s for s in el.findall("span")}
    if spans:  # left always, right only when the heading has `` | dates``
        _inline(p, spans["left"], italic=italic)
        if "right" in spans:
            _run(p, "\t", False, False, None)
            _inline(p, spans["right"])
    else:
        _inline(p, el, italic=italic)


def write_docx(source: str, out: Path) -> None:
    meta, root = parse(source)
    doc = Document()

    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = MARGIN

    normal = doc.styles["Normal"]
    _set_font(normal.font, 11)
    normal.element.rPr.rFonts.set(qn("w:cs"), FONT)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    bullet = doc.styles["List Bullet"]
    _set_font(bullet.font, 11)
    bullet.paragraph_format.space_after = Pt(0)
    bullet.paragraph_format.left_indent = Inches(0.45)  # hanging bullet, indented like the original
    bullet.paragraph_format.first_line_indent = Inches(-0.2)

    name = str(meta.get("name", ""))
    doc.core_properties.title = str(meta.get("title", name))
    doc.core_properties.author = name

    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(header, name.upper(), True, False, 22)

    contact = meta.get("contact", [])
    if contact:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for i, item in enumerate(contact):
            if i:
                _run(p, "  |  ", False, False, 10)
            _, item_root = parse(str(item))
            _inline(p, item_root.find("p"), size=10)

    for el in root:
        if el.tag == "h2":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            _bottom_border(p)
            _run(p, "".join(el.itertext()).upper(), True, False, 13)
        elif el.tag == "h3":
            _dated_line(doc, el, italic=False)
        elif el.tag == "h4":
            _dated_line(doc, el, italic=True)
        elif el.tag == "ul":
            for li in el.findall("li"):
                _inline(doc.add_paragraph(style="List Bullet"), li)
        elif el.tag == "p":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1.5)
            _inline(p, el)

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
