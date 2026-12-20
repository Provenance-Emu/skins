"""Fail CI if the catalog starts requiring inline JavaScript again."""
import re
from pathlib import Path


def test_home_csp():
    docs = Path(__file__).resolve().parents[1] / "docs"
    html = (docs / "index.html").read_text()
    for attrs in re.findall(r"<script\b([^>]*)>", html, re.I):
        assert re.search(r'\bsrc\s*=|application/ld\+json', attrs, re.I)
    for source in (html, (docs / "js/browse.js").read_text()):
        # Both quoted and unquoted handler attributes require unsafe-inline.
        assert not re.search(r"\son[a-z]+\s*=", source, re.I)
