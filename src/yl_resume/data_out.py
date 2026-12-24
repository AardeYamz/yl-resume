"""The resume in the JSON Resume format (https://jsonresume.org), as JSON and, with the same structure, as XML.

Contact line -> basics; text above the first section -> basics.summary. The sections are matched by title: "Education" ->
education, "Skills" -> skills, any "... Experience" -> work. In them, ``### **Organization** – Place`` with ``#### Role |
Dates`` is one item per role, and ``**Label:** a, b`` is one skill group. Anything with no place in the format stops the
build, so that nothing is dropped silently.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as etree

from yl_resume.build import parse

SCHEMA = "https://raw.githubusercontent.com/jsonresume/jsonresume.org/@jsonresume/schema@1.11.0/packages/schema/schema.json"
NETWORKS = {"linkedin.com": "LinkedIn", "github.com": "GitHub"}
# List keys -> the element name of one item in the XML.
ITEM = {"profiles": "profile", "work": "job", "highlights": "highlight", "education": "degree", "skills": "skill",
        "keywords": "keyword"}  # fmt: skip


def _text(el: etree.Element | None) -> str:
    return "" if el is None else " ".join("".join(el.itertext()).split())


def _date(text: str) -> str:
    month = re.fullmatch(r"(\d{2})/(\d{4})", text)
    if not month:
        raise SystemExit(f'"{text}" is not a MM/YYYY date')
    return f"{month[2]}-{month[1]}"


def _dates(text: str) -> dict:
    """``12/2022 – Present`` -> startDate 2022-12. The format leaves out endDate for a current position."""
    if not text:
        return {}
    start, _, end = text.partition(" – ")
    return {"startDate": _date(start)} | ({"endDate": _date(end)} if end and end.lower() != "present" else {})


def _heading(el: etree.Element) -> tuple[etree.Element, str]:
    spans = {s.get("class"): s for s in el.findall("span")}
    return spans.get("left", el), _text(spans.get("right"))


def _contact(item: str, basics: dict) -> None:
    p = parse(item)[1].find("p")
    text, link = _text(p), p.find("a")
    url = "" if link is None else link.get("href")
    host, _, path = url.partition("://")[2].removeprefix("www.").partition("/")
    if url.startswith("mailto:"):
        basics["email"] = url.removeprefix("mailto:")
    elif url.startswith("tel:"):
        basics["phone"] = text
    elif host in NETWORKS:
        username = path.strip("/").rpartition("/")[2]
        basics.setdefault("profiles", []).append({"network": NETWORKS[host], "username": username, "url": url})
    elif url and "url" not in basics:
        basics["url"] = url
    elif not url and (place := re.fullmatch(r"(.+), ([A-Z]{2})", text)):
        basics["location"] = {"city": place[1], "region": place[2]}
    else:
        raise SystemExit(f'the contact item "{text}" has no place in JSON Resume')


def _degrees(institution: dict, title: str, dates: dict, bullets: list[str]) -> list[dict]:
    """One item per degree: ``B.S. Computer Science & B.A. Economics`` is two. "GPA 3.69" becomes the score."""
    notes = [note.strip() for bullet in bullets for note in bullet.split(";")]
    score = next((note.removeprefix("GPA ") for note in notes if note.startswith("GPA ")), "")
    summary = "; ".join(note for note in notes if not note.startswith("GPA "))
    items = []
    for degree in re.split(r" & (?=[A-Z][\w.]*\. )", title):
        kind, _, area = degree.partition(" ") if re.match(r"[A-Z][\w.]*\. ", degree) else ("", "", degree)
        item = institution | {"studyType": kind, "area": area} | dates | {"score": score, "summary": summary}
        items.append({key: value for key, value in item.items() if value})
    return items


def _entries(title: str, body: list[etree.Element]) -> list[dict]:
    """The items of a work or education section: one per ``####`` role (or degree)."""
    items: list[dict] = []
    place: dict = {}
    for i, el in enumerate(body):
        if el.tag == "h3":
            left = _heading(el)[0]
            name = _text(left.find("strong")) or _text(left)
            location = _text(left).removeprefix(name).removeprefix(" – ")
            place = {"institution" if title == "Education" else "name": name} | ({"location": location} if location else {})
        elif el.tag == "h4" and place:
            left, dates = _heading(el)
            follows = body[i + 1] if i + 1 < len(body) else None
            bullets = [_text(li) for li in follows.findall("li")] if follows is not None and follows.tag == "ul" else []
            if title == "Education":
                items += _degrees(place, _text(left), _dates(dates), bullets)
            else:
                highlights = {"highlights": bullets} if bullets else {}
                items.append(place | {"position": _text(left)} | _dates(dates) | highlights)
        elif not (el.tag == "ul" and i and body[i - 1].tag == "h4"):
            raise SystemExit(f'"{title}": "{_text(el)[:60]}" is not under an organization (###) and a role (####)')
    return items


def _skill(el: etree.Element) -> dict:
    text, label = _text(el), _text(el.find("strong"))
    if el.tag != "p" or not label.endswith(":") or not text.startswith(label):
        raise SystemExit(f'"Skills": "{text[:60]}" is not a "**Label:** a, b" line')
    # commas inside parentheses do not separate skills
    return {"name": label[:-1], "keywords": re.split(r",\s*(?![^()]*\))", text.removeprefix(label).strip())}


def to_data(source: str) -> dict:
    meta, root = parse(source)
    basics: dict = {"name": str(meta.get("name", ""))}
    for item in meta.get("contact", []):
        _contact(str(item), basics)
    data: dict = {"$schema": SCHEMA, "basics": basics}

    sections: list[tuple[str, list[etree.Element]]] = [("", [])]
    for el in root:
        if el.tag == "h2":
            sections.append((_text(el), []))
        else:
            sections[-1][1].append(el)
    for title, body in sections:
        if not title:
            if body:
                basics["summary"] = "\n\n".join(_text(el) for el in body)
        elif title == "Skills":
            data.setdefault("skills", []).extend(_skill(el) for el in body)
        elif title == "Education" or title.endswith("Experience"):
            data.setdefault("education" if title == "Education" else "work", []).extend(_entries(title, body))
        else:
            raise SystemExit(f'the section "{title}" has no JSON Resume mapping; add one in data_out.py')
    return data


def to_json(source: str) -> str:
    return json.dumps(to_data(source), ensure_ascii=False, indent=2) + "\n"


def _fill(parent: etree.Element, value: dict | list | str, item: str = "") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            _fill(etree.SubElement(parent, key), child, ITEM.get(key, ""))
    elif isinstance(value, list):
        for child in value:
            _fill(etree.SubElement(parent, item), child)
    else:
        parent.text = value


def to_xml(source: str) -> str:
    data = to_data(source)
    del data["$schema"]  # describes the JSON, and is not a valid element name
    root = etree.Element("resume")
    _fill(root, data)
    etree.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + etree.tostring(root, encoding="unicode") + "\n"
