from pathlib import Path

import pytest
from pypdf import PdfReader

from yl_resume.build import build, render_html

ROOT = Path(__file__).resolve().parent.parent


def test_resume_builds_to_one_page(tmp_path: Path) -> None:
    out = tmp_path / "resume.pdf"
    assert build(ROOT / "resume.md", out) == 1
    reader = PdfReader(out)
    text = reader.pages[0].extract_text()
    assert "YANNIS LAM" in text
    assert "Voya Financial" in text
    assert reader.metadata.title == "Yannis Lam Resume"


def test_heading_dates_are_split() -> None:
    html = render_html("### **Acme** – Boston, MA | 01/2020 – Present\n")
    assert '<span class="left"><strong>Acme</strong> – Boston, MA</span>' in html
    assert '<span class="right">01/2020 – Present</span>' in html


def test_page_limit_enforced(tmp_path: Path) -> None:
    src = tmp_path / "long.md"
    src.write_text("---\nname: X\n---\n" + "\n".join(f"- line {i}" for i in range(300)), encoding="utf-8")
    with pytest.raises(SystemExit, match="pages"):
        build(src, tmp_path / "long.pdf", max_pages=1)


def test_undated_heading_stays_together() -> None:
    html = render_html("### **Acme** – Boston, MA\n")
    assert '<h3><span class="left"><strong>Acme</strong> – Boston, MA</span></h3>' in html
