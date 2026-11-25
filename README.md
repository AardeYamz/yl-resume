# yl-resume

My resume, written in Markdown ([`resume.md`](resume.md)) and built to a one-page PDF with Python
([WeasyPrint](https://weasyprint.org)).

## Build

Needs [uv](https://docs.astral.sh/uv/) and Pango (`sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0`).

```sh
uv run yl-resume                      # resume.md -> dist/resume.pdf
uv run yl-resume other.md -o out.pdf  # any file, any output
uv run yl-resume --html dist/r.html   # also dump the intermediate HTML
uv run pytest
```

The build fails if the resume spills onto a second page (`--max-pages 0` turns that off).

## Layout

```
resume.md            the resume source
src/yl_resume/       build.py (Markdown -> HTML -> PDF), resume.css, fonts/
tests/               build tests
.github/             CI and Dependabot
```

## Markdown conventions

```markdown
---
name: Your Name             # page header and PDF author
title: Your Name Resume     # PDF title
contact: [Boston, MA, "[site.com](https://site.com)"]
---
## Experience                                # section, ruled underneath
### **Company** – City, ST | 01/2020 – Present   # text after " | " is right-aligned
#### Role | 01/2020 – 06/2022                     # italic role line, optional dates
- Bullet
**Skills:** plain paragraphs work too
```

Styling is in [`src/yl_resume/resume.css`](src/yl_resume/resume.css). The font is bundled Liberation Serif (metric-compatible
with Times New Roman, SIL OFL 1.1), so the PDF looks the same everywhere.

## CI

- `ci.yml`: shared checks from [AardeYamz/workflows](https://github.com/AardeYamz/workflows) plus `pytest`.
- `build.yml`: builds the PDF as an artifact on every run; pushes to `main` publish it to the
  [`latest` release](../../releases/tag/latest).
