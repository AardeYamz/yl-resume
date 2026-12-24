import json
import xml.etree.ElementTree as etree
from pathlib import Path

import pytest

from yl_resume.build import render_html
from yl_resume.cli import build_main
from yl_resume.data_out import to_data, to_json, to_xml

SOURCE = """---
name: A & B
contact: [Boston, "[a.com](https://a.com)"]
---
Hello *there*.

## Work

### **Acme – East** – Boston, MA

#### Dev | 01/2020 – Present

- Did & y

## Skills

**Cloud:** Azure (Blob, API), AWS
"""


def test_structure() -> None:
    assert to_data(SOURCE) == {
        "name": "A & B",
        "contact": [{"text": "Boston"}, {"text": "a.com", "url": "https://a.com"}],
        "summary": ["Hello there."],
        "sections": [
            {
                "title": "Work",
                "entries": [
                    {
                        "organization": "Acme – East",
                        "location": "Boston, MA",
                        "roles": [{"title": "Dev", "start": "2020-01", "end": "present", "highlights": ["Did & y"]}],
                    }
                ],
            },
            {"title": "Skills", "groups": [{"label": "Cloud", "items": ["Azure (Blob, API)", "AWS"]}]},
        ],
    }


def test_role_without_an_organization_is_refused() -> None:
    with pytest.raises(SystemExit, match="no ### organization"):
        to_data("## Work\n\n#### Dev | 01/2020\n")


def test_all_formats_hold_the_whole_resume(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parent.parent / "resume.md"
    build_main([str(source), "-o", str(tmp_path / "r.pdf"), "--exports"])
    data = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    root = etree.fromstring((tmp_path / "r.xml").read_bytes())
    page = (tmp_path / "r.html").read_text(encoding="utf-8")
    bullets = [line[2:] for line in source.read_text(encoding="utf-8").split("---", 2)[2].splitlines() if line[:2] == "- "]
    roles = [r for s in data["sections"] for e in s.get("entries", []) for r in e["roles"]]
    assert [h for r in roles for h in r["highlights"]] == bullets
    assert [h.text for h in root.iter("highlight")] == bullets
    assert page.count("<li>") == len(bullets)


def test_downloadable_html_has_no_local_paths() -> None:
    assert "file:" in render_html(SOURCE)
    page = render_html(SOURCE, standalone=True)
    assert "file:" not in page and "@font-face" not in page
    assert to_json(SOURCE).endswith("}\n") and "A &amp; B" in to_xml(SOURCE)
