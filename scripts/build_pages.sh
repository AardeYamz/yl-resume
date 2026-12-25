#!/usr/bin/env bash
# Builds everything resume.yannislam.org serves into _site/: the landing page, the resume in every format and its source.
#   scripts/build_pages.sh                                        the live site
#   scripts/build_pages.sh https://resume.yannislam.org/pull/7/   a copy for that address (a PR preview)
# Needs uv, Pango and Node.
set -euo pipefail
cd "$(dirname "$0")/.."
uv run --locked yl-resume resume.md -o dist/resume.pdf --exports
python3 scripts/build_site.py "$@"
cp dist/resume.{pdf,docx,html,json,xml} resume.md _site/
