#!/usr/bin/env python3
"""
Check every internal link in the built site (docs/) for 404s.

    python3 scripts/check_links.py [docs]

Reads each HTML page's href/src/srcset and og:image/twitter:image, resolves
relative links and https://emuskins.com/ links against docs/, and fails when
one points at a file the site does not publish. External links are not
fetched (link_health.py checks skin downloads). htmlproofer takes over eight
minutes on the ~9,500 pages; this takes seconds.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag, urlsplit

SITE = "emuskins.com"
# Served from other places on the same host, not from docs/.
IGNORE_PREFIXES = ("/cdn-cgi/",)
META_URL_PROPS = {"og:image", "og:url", "twitter:image"}


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []
        self.base = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "base" and a.get("href"):
            self.base = a["href"]
        for key in ("href", "src"):
            if a.get(key):
                self.urls.append(a[key])
        if a.get("srcset"):
            self.urls += [part.split()[0] for part in a["srcset"].split(",") if part.strip()]
        if tag == "meta" and (a.get("property") or a.get("name")) in META_URL_PROPS and a.get("content"):
            self.urls.append(a["content"])


def target(root: Path, page: Path, url: str):
    """The file in root that url points at, or None for an external/ignored URL."""
    url = urldefrag(url.strip())[0]
    if not url or url.startswith(("mailto:", "tel:", "data:", "javascript:", "blob:")):
        return None
    parts = urlsplit(url)
    if parts.scheme or parts.netloc:
        if parts.scheme not in ("http", "https", "") or parts.netloc.removeprefix("www.") != SITE:
            return None
        path = parts.path or "/"
    elif parts.path.startswith("/"):
        path = parts.path
    elif parts.path:
        rel = page.parent.relative_to(root).as_posix()
        path = "/" + (rel + "/" if rel != "." else "") + parts.path
    else:
        return None  # query-only link to the same page
    if path.startswith(IGNORE_PREFIXES) or "{" in path or "${" in path:
        return None
    return root / unquote(path).lstrip("/")


def exists(p: Path) -> bool:
    p = Path(re.sub(r"/+", "/", str(p)))
    return p.is_file() or (p / "index.html").is_file() or p.with_suffix(p.suffix + ".html").is_file()


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "docs").resolve()
    pages = sorted(root.rglob("*.html"))
    broken: dict[str, list[str]] = {}
    checked = 0
    for page in pages:
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        if parser.base:
            continue  # resolution would need the base; none of our pages set one
        for url in parser.urls:
            t = target(root, page, url)
            if t is None:
                continue
            checked += 1
            if not exists(t.resolve() if ".." in t.parts else t):
                broken.setdefault(url.split("?")[0], []).append(page.relative_to(root).as_posix())
    print(f"Checked {checked} internal links on {len(pages)} pages.")
    if not broken:
        return 0
    print(f"{len(broken)} broken link target(s):")
    for url, where in sorted(broken.items()):
        where = sorted(set(where))
        more = f" (+{len(where) - 3} more pages)" if len(where) > 3 else ""
        print(f"  {url}  <- {', '.join(where[:3])}{more}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
