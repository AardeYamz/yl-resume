#!/usr/bin/env python3
"""The shared theme (yl-theme.css, yl-theme.js) pinned in theme.json.

    python scripts/theme.py           # fetch the pinned files into .theme-cache/ (build_site.py does this itself when needed)
    python scripts/theme.py --bump    # pin the newest published version and rewrite theme.json

The fetcher is shared: infra-workflows theme-fetch/theme.js, downloaded at the commit below, checked against its SHA-256,
cached in .theme-cache/ and run with Node. To update it, change FETCHER_REF and FETCHER_SHA256 together.
yl-fonts.css is licensed, and this repo is public: never add it here. The page falls back to system fonts.
"""
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN = ROOT / "theme.json"
CACHE = ROOT / ".theme-cache"
FETCHER_REF = "fe5c798c4efd86854922ec8bb2e1b795c9b48753"
FETCHER_SHA256 = "7574ad0358d4ee4ded212e1af50479163bc0343d4ebaef2e8ddaa43919c396f6"
FETCHER_URL = f"https://raw.githubusercontent.com/AardeYamz/infra-workflows/{FETCHER_REF}/theme-fetch/theme.js"


def pin():
    return json.loads(PIN.read_text(encoding="utf-8"))


def matches(path, want):
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == want


def run(*args):
    """Runs the shared fetcher, downloading it first if needed; code that does not match its hash is never run."""
    fetcher = CACHE / f"fetcher-{FETCHER_REF}.cjs"
    if not matches(fetcher, FETCHER_SHA256):
        with urllib.request.urlopen(FETCHER_URL, timeout=30) as r:
            code = r.read()
        if hashlib.sha256(code).hexdigest() != FETCHER_SHA256:
            sys.exit("the theme fetcher does not match FETCHER_SHA256; refusing to run it")
        fetcher.parent.mkdir(parents=True, exist_ok=True)
        fetcher.write_bytes(code)
    result = subprocess.run(["node", str(fetcher), "--dir", str(ROOT), *args])
    if result.returncode:
        sys.exit(result.returncode)


def theme_file(name):
    """Text of a file pinned in theme.json, fetched and verified on first use."""
    p = pin()
    path = CACHE / p["version"] / name
    want = p["files"][name]
    if not matches(path, want):
        run()
    if not matches(path, want):
        sys.exit(f"{name} does not match its hash in theme.json")
    return path.read_text(encoding="utf-8")


if __name__ == "__main__":
    run(*sys.argv[1:])
