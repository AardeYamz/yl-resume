from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.shared import Inches

from yl_resume.cli import build_main, import_main
from yl_resume.docx_in import to_markdown
from yl_resume.docx_out import write_docx

ROOT = Path(__file__).resolve().parent.parent
RESUME = (ROOT / "resume.md").read_text(encoding="utf-8")


def test_markdown_survives_a_word_round_trip(tmp_path: Path) -> None:
    out = tmp_path / "resume.docx"
    write_docx(RESUME, out)
    assert to_markdown(out) == RESUME


def test_word_output_structure(tmp_path: Path) -> None:
    out = tmp_path / "resume.docx"
    write_docx(RESUME, out)
    doc = Document(out)
    texts = [p.text for p in doc.paragraphs]
    assert texts[0] == "YANNIS LAM"
    assert "EXPERIENCE" in texts
    # every "| dates" heading becomes "left<TAB>dates" (checked structurally, so editing resume.md never breaks this)
    dated = [line.split(" | ")[-1] for line in RESUME.splitlines() if line.startswith("#") and " | " in line]
    assert dated and all(any(t.endswith("\t" + d) for t in texts) for d in dated)
    assert sum(p.style.name == "List Bullet" for p in doc.paragraphs) == RESUME.count("\n- ")
    links = {r.target_ref for r in doc.part.rels.values() if r.is_external}
    assert "mailto:email@yannislam.org" in links
    assert doc.core_properties.title == "Yannis Lam Resume"


def _word_like_docx(path: Path) -> None:
    """A docx with the quirks real Word files have: split runs, stray tabs, a skills label."""
    doc = Document()
    doc.add_paragraph().add_run("JANE DOE").bold = True
    contact = doc.add_paragraph("Boston, MA  |  jane@example.com")
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph().add_run("EXPERIENCE").bold = True
    org = doc.add_paragraph()
    org.paragraph_format.tab_stops.add_tab_stop(Inches(7.5), WD_TAB_ALIGNMENT.RIGHT)
    org.add_run("Acme ").bold = True
    org.add_run("– Boston, MA")
    org.add_run("\t01/20")
    org.add_run("20 – Present")
    role = doc.add_paragraph()
    role.add_run("Engineer").italic = True
    role.add_run("\t\t\t")  # trailing tabs Word leaves behind
    bullet = doc.add_paragraph(style="List Bullet")
    bullet.add_run("Shipped ")
    bullet.add_run("things")
    bullet.add_run(" with *care*_.")
    skills = doc.add_paragraph()
    skills.add_run("Languages: ").bold = True
    skills.add_run("Python")
    doc.save(path)


def test_import_handles_word_quirks(tmp_path: Path) -> None:
    src = tmp_path / "in.docx"
    _word_like_docx(src)
    assert to_markdown(src) == (
        "---\nname: Jane Doe\ntitle: Jane Doe Resume\ncontact:\n  - Boston, MA\n  - jane@example.com\n---\n\n"
        "## Experience\n\n"
        "### **Acme** – Boston, MA | 01/2020 – Present\n\n"
        "#### Engineer\n\n"
        "- Shipped things with \\*care\\*\\_.\n\n"
        "**Languages:** Python\n"
    )


def test_formatting_and_link_anchors_round_trip(tmp_path: Path) -> None:
    md = "---\nname: Jane Doe\ntitle: Jane Doe Resume\n---\n\nPlain, _italic_ and [a link](https://a.com/page#part).\n"
    out = tmp_path / "r.docx"
    write_docx(md, out)
    doc = Document(out)
    link = doc.paragraphs[1].hyperlinks[0]
    link._hyperlink.anchor = "part"  # how Word itself stores a link's #part: apart from the address
    doc.part.rels[link._hyperlink.rId]._target = "https://a.com/page"
    doc.paragraphs[1].add_run("")  # an empty run, which Word leaves behind
    doc.save(out)
    assert to_markdown(out) == md


def test_empty_heading_and_empty_document(tmp_path: Path) -> None:
    out = tmp_path / "r.docx"
    write_docx("---\nname: Jane Doe\n---\n\n###\n\nText\n", out)
    assert to_markdown(out).endswith("---\n\nText\n")
    Document().save(out)
    with pytest.raises(SystemExit, match="has no text"):
        to_markdown(out)


def test_cli_builds_both_and_imports(tmp_path: Path) -> None:
    pdf = tmp_path / "out" / "resume.pdf"
    page = tmp_path / "debug" / "resume.html"
    build_main([str(ROOT / "resume.md"), "-o", str(pdf), "--html", str(page)])
    assert pdf.exists() and pdf.with_suffix(".docx").exists()
    assert "Yannis Lam" in page.read_text(encoding="utf-8")

    md = tmp_path / "imported.md"
    import_main([str(pdf.with_suffix(".docx")), "--md", str(md), "-o", str(tmp_path / "again" / "resume.pdf")])
    assert md.read_text(encoding="utf-8") == RESUME
    assert (tmp_path / "again" / "resume.docx").exists()


def test_undated_heading_round_trips(tmp_path: Path) -> None:
    md = "---\nname: Jane Doe\ntitle: Jane Doe Resume\n---\n\n## Experience\n\n### **Acme** – Boston, MA\n\n#### Engineer | 01/2020 – Present\n\n- Did things\n"
    out = tmp_path / "r.docx"
    write_docx(md, out)
    assert to_markdown(out) == md
