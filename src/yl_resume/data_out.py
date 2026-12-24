"""The resume as data: one structure, written as JSON and as XML.

``## Section`` -> section, ``### **Organization** – Place`` -> entry, ``#### Role | Dates`` -> role, bullets -> highlights,
``**Label:** a, b`` paragraphs -> groups. Any other paragraph is kept as text; empty parts are left out.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as etree

from yl_resume.build import parse

# List keys -> the element name of one item in the XML.
ITEM = {
    "contact": "item", "summary": "paragraph", "sections": "section", "text": "paragraph", "entries": "entry",
    "roles": "role", "highlights": "highlight", "groups": "group", "items": "item",
}  # fmt: skip


def _text(el: etree.Element | None) -> str:
    return "" if el is None else " ".join("".join(el.itertext()).split())


def _date(text: str) -> str:
    month = re.fullmatch(r"(\d{2})/(\d{4})", text)
    return f"{month[2]}-{month[1]}" if month else text.lower() if text.lower() == "present" else text


def _dates(text: str) -> dict:
    """``12/2022 – Present`` -> start 2022-12, end present."""
    start, dash, end = text.partition(" – ")
    return {"start": _date(start), "end": _date(end)} if dash else {"date": _date(text)} if text else {}


def _heading(el: etree.Element) -> tuple[etree.Element, dict]:
    spans = {s.get("class"): s for s in el.findall("span")}
    return spans.get("left", el), _dates(_text(spans.get("right")))


def _entry(el: etree.Element) -> dict:
    left, dates = _heading(el)
    name = _text(left.find("strong")) or _text(left)
    location = _text(left).removeprefix(name).removeprefix(" – ").strip()
    return {"organization": name} | ({"location": location} if location else {}) | dates


def _contact(item: str) -> dict:
    p = parse(item)[1].find("p")
    link = p.find("a")
    return {"text": _text(p)} | ({"url": link.get("href")} if link is not None else {})


def _paragraph(el: etree.Element, section: dict) -> None:
    text, label = _text(el), _text(el.find("strong"))
    if label.endswith(":") and text.startswith(label):
        items = re.split(r",\s*(?![^()]*\))", text.removeprefix(label).strip())  # not at commas inside parentheses
        section.setdefault("groups", []).append({"label": label[:-1], "items": items})
    else:
        section.setdefault("text", []).append(text)


def to_data(source: str) -> dict:
    meta, root = parse(source)
    data: dict = {"name": str(meta.get("name", "")), "contact": [_contact(str(c)) for c in meta.get("contact", [])]}
    section: dict = {}  # what paragraphs go to
    target: dict = {}  # what bullets go to: the section, or the entry or role last opened in it
    for el in root:
        if el.tag == "h2":
            section = target = {"title": _text(el)}
            data.setdefault("sections", []).append(section)
        elif el.tag == "h3":
            target = _entry(el)
            section.setdefault("entries", []).append(target)
        elif el.tag == "h4":
            left, dates = _heading(el)
            target = {"title": _text(left)} | dates
            if "entries" not in section:
                raise SystemExit(f'the role "{target["title"]}" has no ### organization above it')
            section["entries"][-1].setdefault("roles", []).append(target)
        elif el.tag == "ul":
            target.setdefault("highlights", []).extend(_text(li) for li in el.findall("li"))
        elif section:
            _paragraph(el, section)
        else:
            data.setdefault("summary", []).append(_text(el))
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
    root = etree.Element("resume")
    _fill(root, to_data(source))
    etree.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + etree.tostring(root, encoding="unicode") + "\n"
