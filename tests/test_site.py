import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402
import theme  # noqa: E402


def test_page_gets_the_pinned_theme() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    html = build_site.render(page, build_site.head("v1", "a{}", 'x="</script>"'))
    assert "<style>a{}</style>" in html
    assert r'<script>x="<\/script>"</script>' in html
    assert "https://theme.yannislam.org/v1/favicon.svg" in html
    assert build_site.MARKER not in html
    for kind in ("pdf", "html", "md", "json", "xml"):
        assert f'href="resume.{kind}" target="_blank"' in html
    assert "resume.docx" in html


def test_a_preview_opens_its_own_word_file_and_is_not_indexed() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert build_site.for_url(page, build_site.LIVE) == page and "noindex" not in page
    preview = build_site.for_url(page, "https://resume.yannislam.org/pull/7/")
    assert "src=https%3A%2F%2Fresume.yannislam.org%2Fpull%2F7%2Fresume.docx" in preview
    assert '<meta name="robots" content="noindex">' in preview
    with pytest.raises(SystemExit, match="not an address"):
        build_site.for_url(page, 'https://a.com/"><script>/')
    with pytest.raises(SystemExit, match="one Word viewer link"):
        build_site.for_url("<head>\n", "https://a.com/")


def test_page_without_the_marker_is_refused() -> None:
    with pytest.raises(SystemExit, match="exactly once"):
        build_site.render("<html></html>", "")


def test_fetcher_with_a_wrong_hash_is_never_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "fetcher.js"
    fake.write_text("process.exit(0)", encoding="utf-8")
    monkeypatch.setattr(theme, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(theme, "FETCHER_URL", fake.as_uri())
    with pytest.raises(SystemExit, match="refusing to run it"):
        theme.run()
    assert not (tmp_path / "cache").exists()
