#!/usr/bin/env python3
"""Builds the landing page: site/ -> _site/, with the pinned theme (theme.json) inlined into index.html.

    python scripts/build_site.py [URL]    # then copy dist/resume.* and resume.md next to it (build_pages.sh does both)

URL is where the result will be served, by default the live site. A copy anywhere else, such as a PR preview, asks search
engines to stay away and opens its own Word file in the viewer, which needs a full address.
"""
import re
import shutil
import sys
from urllib.parse import quote

import theme

SITE = theme.ROOT / "site"
OUT = theme.ROOT / "_site"
MARKER = "<!-- yl-theme -->"
LIVE = "https://resume.yannislam.org/"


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


def for_url(page, url):
    """The page as served at ``url`` instead of the live address."""
    if url == LIVE:
        return page
    if not re.fullmatch(r"https?://[\w.:-]+/([\w.-]+/)*", url):
        raise SystemExit(f"{url!r} is not an address ending in /")
    word = quote(LIVE + "resume.docx", safe="")
    if page.count(word) != 1 or page.count("<head>\n") != 1:
        raise SystemExit("site/index.html must have one <head> and one Word viewer link")
    page = page.replace("<head>\n", '<head>\n<meta name="robots" content="noindex">\n')
    return page.replace(word, quote(url + "resume.docx", safe=""))


def main(url=LIVE):
    tags = head(theme.pin()["version"], theme.theme_file("yl-theme.css"), theme.theme_file("yl-theme.js"))
    page = render(for_url((SITE / "index.html").read_text(encoding="utf-8"), url), tags)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SITE, OUT)
    (OUT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
