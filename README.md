# Yannis's Resume (yl-resume)

[![CI](https://github.com/AardeYamz/yl-resume/actions/workflows/ci.yml/badge.svg)](https://github.com/AardeYamz/yl-resume/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/AardeYamz/yl-resume/graph/badge.svg)](https://codecov.io/gh/AardeYamz/yl-resume)
[![Build](https://github.com/AardeYamz/yl-resume/actions/workflows/build.yml/badge.svg)](https://github.com/AardeYamz/yl-resume/actions/workflows/build.yml)
[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![WeasyPrint](https://img.shields.io/badge/WeasyPrint-2A6F97)](https://weasyprint.org/)

My resume, written in Markdown ([`resume.md`](resume.md)) and built with Python to a one-page PDF
([WeasyPrint](https://weasyprint.org)) and a Word file ([python-docx](https://python-docx.readthedocs.io)). A Word file
can also be imported back into the Markdown.

The newest build is served at <https://resume.yannislam.org/> ([PDF](https://resume.yannislam.org/resume.pdf),
[Word](https://resume.yannislam.org/resume.docx), [HTML](https://resume.yannislam.org/resume.html), [Markdown](https://resume.yannislam.org/resume.md),
[JSON](https://resume.yannislam.org/resume.json), [XML](https://resume.yannislam.org/resume.xml)), and in the [`latest` release](../../releases/tag/latest).

## Build

Needs [uv](https://docs.astral.sh/uv/) and Pango (`sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0`).

```sh
uv run yl-resume                      # resume.md -> dist/resume.pdf + dist/resume.docx
uv run yl-resume other.md -o out.pdf  # any file; Word goes next to it (out.docx)
uv run yl-resume --no-docx            # PDF only (--docx PATH to put the Word file elsewhere)
uv run yl-resume --exports            # also dist/resume.html, .json and .xml (both in the JSON Resume format)
uv run yl-resume --html dist/r.html   # also dump the intermediate HTML
uv run pytest
```

The build fails if the PDF spills onto a second page (`--max-pages 0` turns that off).

## Start from a Word file

Edited the resume in Word? Import it back:

```sh
uv run yl-resume-import "Yannis Lam Resume.docx"   # -> resume.md, then dist/resume.pdf + .docx
uv run yl-resume-import new.docx --no-build        # only rewrite resume.md
```

The importer reads the layout the Word resume uses (and that the build writes): name first, a centered contact line
split on `|`, all-caps bold section titles, bold organization lines and italic role lines with the dates after a tab,
`List Bullet` bullets, and `Label:` paragraphs. Bold, italics and hyperlinks carry over. Review the `git diff` of
`resume.md` after importing. Markdown → Word → Markdown round-trips exactly (tested).

## Layout

```
resume.md            the resume source
site/                landing page for GitHub Pages
theme.json           the pinned yl-theme version and the SHA-256 of each file
scripts/             theme.py (fetches and bumps the theme), build_site.py (site/ + theme -> _site/),
                     build_pages.sh (the whole site: landing page and every format)
src/yl_resume/       build.py (Markdown -> HTML -> PDF), data_out.py (JSON, XML), resume.css, fonts/
tests/               build tests
.github/             CI and Dependabot
```

## Landing page

`site/index.html` uses the shared theme from [yl-theme](https://github.com/AardeYamz/yl-theme), served at
`theme.yannislam.org` and pinned in `theme.json`. Needs Node, which runs the shared fetcher.

```sh
scripts/build_pages.sh            # the whole site -> _site/: site/ with the theme inlined, and the resume in every format
python3 scripts/theme.py --bump   # pin the newest theme (yl-theme also opens a PR for this after each release)
```

The theme's fonts (Calibre, SF Mono) are licensed and this repo is public, so they are not included: the page uses
system fonts. The theme does not affect the PDF or the Word file.

## JSON and XML

`resume.json` follows the [JSON Resume](https://jsonresume.org) schema, and a test validates it against
`tests/jsonresume-schema.json` (MIT, version 1.11.0). `resume.xml` holds the same structure. The sections are matched by
title ("... Experience", "Education", "Skills"); a new kind of section fails the build until `data_out.py` maps it.

The page opens each format in a new tab. Browsers cannot show a Word file, so that link uses Microsoft's web viewer.

## Markdown conventions

```markdown
---
name: Your Name # page header and PDF author
title: Your Name Resume # PDF title
contact: [Boston, MA, "[site.com](https://site.com)"]
---

## Experience # section, ruled underneath

### **Company** – City, ST | 01/2020 – Present # text after " | " is right-aligned

#### Role | 01/2020 – 06/2022 # italic role line, optional dates

- Bullet
  **Skills:** plain paragraphs work too
```

Styling is in [`src/yl_resume/resume.css`](src/yl_resume/resume.css). The font is bundled Liberation Serif (metric-compatible
with Times New Roman, SIL OFL 1.1), so the PDF looks the same everywhere.

## How it is built

| Workflow          | What it does                                                                                                                                                                                    | Keys                  |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| `ci.yml`          | shared lint and `pytest`                                                                                                                                                                        | none                  |
| `build.yml`       | builds the resume in every format, and the site; keeps the PDF and Word file as an artifact, and on `main` publishes both to the [`latest` release](../../releases/tag/latest)                  | none (`GITHUB_TOKEN`) |
| `pr-previews.yml` | builds each PR's copy of the site, then starts `pages.yml`                                                                                                                                      | none (`GITHUB_TOKEN`) |
| `pages.yml`       | deploys `main` (<https://resume.yannislam.org/>) and every open PR (`/pull/<number>/`, listed at [`/pulls/`](https://resume.yannislam.org/pulls/)) to GitHub Pages, and comments each PR's link | none (`GITHUB_TOKEN`) |

Shared workflows come from [infra-workflows](https://github.com/AardeYamz/infra-workflows), pinned by SHA. Every job runs on GitHub-hosted `ubuntu-26.04` runners, which are free for public repos. The repo is public, so a pull request from a fork must never reach the self-hosted runner; every workflow names the hosted label.

A Pages deploy replaces the whole site, so each one publishes `main` and all previews together: a new, updated or closed PR redeploys the live site too, always from `main`'s own build. Previews are public. PRs from forks get none. Pages caches for 10 minutes, so an update can take that long to show.

`main` is merged into every open PR a few times a day, from [infra-sites](https://github.com/AardeYamz/infra-sites) (`bulk-repos.yml`) with a one-hour GitHub App token; no key for it is stored here. A PR that conflicts gets a comment. Add the `no-sync` label to opt a PR out. Fork and Dependabot PRs are skipped.

Every repo, with a diagram: [gitops.md](https://github.com/AardeYamz/dev-repos/blob/main/docs/gitops.md). Keys and how they rotate: [secrets.md](https://github.com/AardeYamz/infra-sites/blob/main/docs/secrets.md).

## Third-party licences

The code is MIT ([`LICENSE`](LICENSE)). The resume itself (`resume.md` and the PDF and Word files built from it) is not licensed for reuse: all rights reserved. The bundled Liberation Serif fonts are under the SIL OFL 1.1 ([`LICENSE-LiberationSerif`](src/yl_resume/fonts/LICENSE-LiberationSerif)).
