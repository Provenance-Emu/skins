#!/usr/bin/env python3
"""
Generate docs/llms.txt (https://llmstxt.org) for EmuSkins.

A Markdown index for AI agents and answer engines: what the site is, its
pages (title and meta description read from the built HTML, so it follows
the pages), the system pages, skin lines, and the machine-readable catalog,
which is the useful thing for an agent that wants to search skins. Run after
the page generators (build_site.sh does).
"""

import html
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
DOCS = REPO_ROOT / "docs"
OUT = DOCS / "llms.txt"
BASE_URL = "https://emuskins.com/"

PAGES = [
    ("Browse", ["index.html", "systems/index.html", "authors/index.html"]),
    ("Make and submit skins", ["submit.html", "edit.html", "retroarch.html"]),
    ("Skin format 2.0", [
        "format/index.html", "format/tutorial.html", "format/examples.html",
        "format/playground.html", "format/reference.html", "format/migration.html",
        "format/hosts.html",
    ]),
]


def head_field(text: str, pattern: str) -> str:
    m = re.search(pattern, text, re.I | re.S)
    return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""


def page_line(rel: str) -> "str | None":
    path = DOCS / rel
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    title = head_field(text, r"<title>(.*?)</title>") or rel
    desc = head_field(text, r'<meta\s+name="description"\s+content="([^"]*)"')
    url = BASE_URL + re.sub(r"(^|/)index\.html$", r"\1", rel)
    return f"- [{title}]({url})" + (f": {desc}" if desc else "")


def main() -> int:
    catalog = json.loads((DOCS / "catalog.json").read_text(encoding="utf-8"))
    skins = catalog.get("skins", [])
    systems = sorted({s for skin in skins for s in skin.get("systems") or []})

    out = [
        "# EmuSkins",
        "",
        f"> Free, community-made controller skins (.deltaskin and .manicskin) for iPhone and "
        f"iPad emulators: Provenance, iCube, iFly, Delta and Manic EMU. {len(skins)} skins "
        f"across {len(systems)} systems, each linking to its creator's own download.",
        "",
        "EmuSkins is run by the Provenance team (https://provenance-emu.com). Skins are indexed "
        "from creators' own repositories and sites; the catalog source is "
        "https://github.com/Provenance-Emu/skins. Every skin has a page at "
        f"{BASE_URL}s/<id>.html, listed in {BASE_URL}sitemap.xml.",
        "",
    ]
    for heading, rels in PAGES:
        lines = [line for line in map(page_line, rels) if line]
        if lines:
            out += [f"## {heading}", "", *lines, ""]

    system_pages = sorted(p for p in (DOCS / "systems").glob("*.html") if p.name != "index.html")
    if system_pages:
        out += ["## Systems", ""]
        out += [line for p in system_pages if (line := page_line(f"systems/{p.name}"))]
        out.append("")

    lines_ = [ln for ln in catalog.get("lines") or [] if ln.get("id")]
    if lines_:
        out += ["## Skin lines", ""]
        for ln in lines_:
            out.append(f"- [{ln.get('name') or ln['id']}]({BASE_URL}l/{ln['id']}.html): "
                       f"one design in {ln.get('layoutCount') or ln.get('memberCount')} layouts")
        out.append("")

    out += [
        "## Data",
        "",
        f"- [catalog.json]({BASE_URL}catalog.json): every listed skin as JSON (id, name, "
        "systems, author, downloadURL, thumbnailURL, screenshots, dates); the in-app skin "
        "browsers read this",
        f"- [catalog.min.json]({BASE_URL}catalog.min.json): the same, minified",
        f"- [creators.json]({BASE_URL}creators.json): skin creators and their profiles",
        f"- [feed.xml]({BASE_URL}feed.xml): RSS feed of newly added skins",
        f"- [skin-2.0.schema.json]({BASE_URL}format/skin-2.0.schema.json): JSON Schema for "
        "skin format 2.0",
        "",
    ]
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"  Generated: docs/llms.txt ({len(skins)} skins, {len(system_pages)} system pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
