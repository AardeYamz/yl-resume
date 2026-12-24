import json
import xml.etree.ElementTree as etree
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

from yl_resume.build import render_html
from yl_resume.cli import build_main
from yl_resume.data_out import SCHEMA, to_data, to_xml

HERE = Path(__file__).resolve().parent
SOURCE = """---
name: A & B
contact: ["Boston, MA", "[a.com](https://a.com)", "[me](mailto:me@a.com)", "[in](https://www.linkedin.com/in/ab)"]
---
Hello *there*.

## Experience

### **Acme – East** – Boston, MA

#### Dev | 01/2020 – Present

- Did & y

## Earlier Experience

### **Old Co**

#### Intern | 05/2018 – 08/2018

## Education

### **State U** – Amherst, MA

#### B.S. Computer Science & B.A. Economics | 09/2014 – 05/2018

- GPA 3.5; Dean's List

## Skills

**Cloud:** Azure (Blob, API), AWS
"""


def test_structure() -> None:
    degree = {"institution": "State U", "location": "Amherst, MA"}
    rest = {"startDate": "2014-09", "endDate": "2018-05", "score": "3.5", "summary": "Dean's List"}
    assert to_data(SOURCE) == {
        "$schema": SCHEMA,
        "basics": {
            "name": "A & B",
            "location": {"city": "Boston", "region": "MA"},
            "url": "https://a.com",
            "email": "me@a.com",
            "profiles": [{"network": "LinkedIn", "username": "ab", "url": "https://www.linkedin.com/in/ab"}],
            "summary": "Hello there.",
        },
        "work": [
            {
                "name": "Acme – East",
                "location": "Boston, MA",
                "position": "Dev",
                "startDate": "2020-01",
                "highlights": ["Did & y"],
            },
            {"name": "Old Co", "position": "Intern", "startDate": "2018-05", "endDate": "2018-08"},
        ],
        "education": [
            degree | {"studyType": "B.S.", "area": "Computer Science"} | rest,
            degree | {"studyType": "B.A.", "area": "Economics"} | rest,
        ],
        "skills": [{"name": "Cloud", "keywords": ["Azure (Blob, API)", "AWS"]}],
    }


def test_phone_and_undated_role() -> None:
    data = to_data('---\ncontact: ["[555-0100](tel:+15550100)"]\n---\n## Experience\n\n### **A**\n\n#### Dev\n')
    assert data["basics"]["phone"] == "555-0100"
    assert data["work"] == [{"name": "A", "position": "Dev"}]


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("## Hobbies\n\nChess\n", "no JSON Resume mapping"),
        ("## Experience\n\n#### Dev | 01/2020\n", "not under an organization"),
        ("## Experience\n\n### **A**\n\nLoose text\n", "not under an organization"),
        ("## Experience\n\n### **A**\n\n#### Dev | Spring 2020\n", "not a MM/YYYY date"),
        ("## Skills\n\nJava\n", "is not a"),
        ("---\ncontact: [Remote]\n---\n", "no place in JSON Resume"),
    ],
)
def test_nothing_is_dropped_silently(source: str, message: str) -> None:
    with pytest.raises(SystemExit, match=message):
        to_data(source)


def test_resume_exports(tmp_path: Path) -> None:
    source = HERE.parent / "resume.md"
    build_main([str(source), "-o", str(tmp_path / "r.pdf"), "--exports"])
    data = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    schema = json.loads((HERE / "jsonresume-schema.json").read_text(encoding="utf-8"))  # the file at SCHEMA
    Draft7Validator(schema).validate(data)

    text = source.read_text(encoding="utf-8")
    bullets = [line[2:] for line in text.split("---", 2)[2].splitlines() if line.startswith("- ")]
    highlights = [h for job in data["work"] for h in job["highlights"]]
    assert highlights == [b for b in bullets if not b.startswith("GPA")]
    root = etree.fromstring((tmp_path / "r.xml").read_bytes())
    assert [h.text for h in root.iter("highlight")] == highlights
    assert (tmp_path / "r.html").read_text(encoding="utf-8").count("<li>") == len(bullets)


def test_html_export_has_no_local_paths() -> None:
    assert "file:" in render_html(SOURCE)
    page = render_html(SOURCE, standalone=True)
    assert "file:" not in page and "@font-face" not in page
    assert "A &amp; B" in to_xml(SOURCE)
