#!/usr/bin/env python3
"""Builds the landing page: site/ -> _site/, with the pinned theme (theme.json) inlined into index.html.

    python scripts/build_site.py    # then copy resume.pdf, resume.docx and resume.md next to it
"""
import re
import shutil

import theme

SITE = theme.ROOT / "site"
OUT = theme.ROOT / "_site"
MARKER = "<!-- yl-theme -->"


def head(version, css, js):
    """The theme's tags. The script comes first, so the mode is set before the first paint."""
    base = f"https://theme.yannislam.org/{version}"
    js = re.sub(r"</script", r"<\\/script", js, flags=re.IGNORECASE)
    return "\n".join((
        f"<script>{js}</script>",
        f"<style>{css}</style>",
        f'<link rel="icon" href="{base}/favicon.svg" type="image/svg+xml">',
        f'<link rel="icon" href="{base}/favicon.ico" sizes="48x48">',
        f'<link rel="apple-touch-icon" href="{base}/apple-touch-icon.png">',
    ))


def render(page, tags):
    if page.count(MARKER) != 1:
        raise SystemExit(f"site/index.html must contain {MARKER} exactly once")
    return page.replace(MARKER, tags)


def main():
    tags = head(theme.pin()["version"], theme.theme_file("yl-theme.css"), theme.theme_file("yl-theme.js"))
    page = render((SITE / "index.html").read_text(encoding="utf-8"), tags)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SITE, OUT)
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
