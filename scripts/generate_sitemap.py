#!/usr/bin/env python3
"""
Generate sitemap.xml for the EmuSkins catalog site.

Outputs docs/sitemap.xml covering:
  - Main pages (index.html, submit.html, systems/index.html, authors/index.html)
  - All system pages (systems/{code}.html)
  - All author pages (authors/{slug}.html)
"""

import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import skin_canonicals  # noqa: E402
import creator_pages  # noqa: E402
from family_cards import listed  # noqa: E402
from content_policy import split_mature  # noqa: E402

REPO_ROOT = Path(__file__).parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "catalog.json"
SITEMAP_PATH = REPO_ROOT / "docs" / "sitemap.xml"
BASE_URL = "https://emuskins.com/"

SYSTEM_LABELS = {
    "gb": "Game Boy",
    "gbc": "Game Boy Color",
    "gba": "Game Boy Advance",
    "nes": "NES",
    "snes": "SNES",
    "n64": "Nintendo 64",
    "nds": "Nintendo DS",
    "virtualBoy": "Virtual Boy",
    "threeDS": "Nintendo 3DS",
    "gamecube": "GameCube",
    "wii": "Wii",
    "pokemonMini": "Pokemon Mini",
    "genesis": "Sega Genesis",
    "gamegear": "Game Gear",
    "masterSystem": "Master System",
    "sg1000": "SG-1000",
    "segaCD": "Sega CD",
    "sega32X": "Sega 32X",
    "saturn": "Sega Saturn",
    "dreamcast": "Dreamcast",
    "psx": "PlayStation",
    "psp": "PSP",
    "pce": "PC Engine",
    "pcecd": "PC Engine CD",
    "pcfx": "PC-FX",
    "sgfx": "SuperGrafx",
    "lynx": "Atari Lynx",
    "jaguar": "Atari Jaguar",
    "jaguarcd": "Jaguar CD",
    "atari2600": "Atari 2600",
    "atari5200": "Atari 5200",
    "atari7800": "Atari 7800",
    "amiga": "Amiga",
    "atari8bit": "Atari 8-bit",
    "atarist": "Atari ST",
    "neogeo": "Neo Geo",
    "ngp": "Neo Geo Pocket",
    "ngpc": "NGP Color",
    "wonderswan": "WonderSwan",
    "wonderswancolor": "WonderSwan Color",
    "vectrex": "Vectrex",
    "_3do": "3DO",
    "appleII": "Apple II",
    "c64": "C64",
    "cdi": "CD-i",
    "colecovision": "ColecoVision",
    "cps1": "CPS1",
    "cps2": "CPS2",
    "cps3": "CPS3",
    "doom": "DOOM",
    "dos": "DOS",
    "intellivision": "Intellivision",
    "macintosh": "Mac Classic",
    "mame": "MAME",
    "megaduck": "Mega Duck",
    "msx": "MSX",
    "msx2": "MSX2",
    "odyssey2": "Odyssey 2",
    "supervision": "Supervision",
    "tic80": "TIC-80",
    "zxspectrum": "ZX Spectrum",
    "retroarch": "RetroArch",
    "unofficial": "Other",
}


def skin_date(skin: dict) -> "str | None":
    """YYYY-MM-DD a skin last changed: lastUpdated, else the day it was added."""
    value = skin.get("lastUpdated") or skin.get("addedAt") or skin.get("submittedAt")
    return str(value)[:10] if value else None


def newest(skins) -> "str | None":
    """The newest skin_date among skins (what a listing page shows changes with it)."""
    return max((d for d in map(skin_date, skins) if d), default=None)


def url_entry(loc, lastmod, changefreq, priority):
    # lastmod is the day the page's content changed, never the build date:
    # Google stops trusting a sitemap whose every lastmod is today.
    if not lastmod:
        return (
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority:.1f}</priority>\n"
            f"  </url>"
        )
    return (
        f"  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority:.1f}</priority>\n"
        f"  </url>"
    )


def line_pages(catalog: dict) -> list[str]:
    """Site paths of the line pages (generate_line_pages.py), one per catalog line."""
    return [f"l/{line['id']}.html" for line in catalog.get("lines") or [] if line.get("id")]


def main():
    print(f"Reading catalog from {CATALOG_PATH}…")
    with open(CATALOG_PATH) as f:
        catalog = json.load(f)

    # Mature skins have no listed pages (their skin pages are noindex).
    skins, mature_skins = split_mature(catalog.get("skins", []))
    site_date = newest(skins) or date.today().isoformat()
    print(f"Total skins in catalog: {len(skins) + len(mature_skins)} ({len(mature_skins)} mature, not listed)")

    entries = []

    # Main pages — priority 1.0
    # Same form as each page's canonical URL.
    main_pages = [
        "",
        "submit.html",
        "retroarch.html",
        "edit.html",
        "format/",
        "format/tutorial.html",
        "format/examples.html",
        "format/playground.html",
        "format/reference.html",
        "systems/",
        "authors/",
        "blog/",
        "blog/december-2026-update.html",
    ]
    for page in main_pages:
        entries.append(url_entry(
            loc=BASE_URL + page,
            lastmod=site_date if page in ("", "systems/", "authors/") else None,
            changefreq="daily",
            priority=1.0,
        ))

    # System pages — priority 0.8. Pages exist from the skins the generators list:
    # `sample` skins keep their own page but don't count toward a system or author page.
    system_skins = {}
    for skin in listed(skins):
        for sys_code in (skin.get("systems") or []):
            system_skins.setdefault(sys_code, []).append(skin)

    for code, sk_list in sorted(system_skins.items()):
        if len(sk_list) < 3:
            continue
        entries.append(url_entry(
            loc=BASE_URL + f"systems/{code}.html",
            lastmod=newest(sk_list),
            changefreq="weekly",
            priority=0.8,
        ))

    # Author pages — priority 0.8. One per creator with a listed skin
    # (generate_author_pages.py); redirect stubs for old alias slugs are left out.
    creators = creator_pages.load_profiles()
    by_creator = creator_pages.group_by_creator(listed(skins), creators)
    for slug in sorted(by_creator):
        entries.append(url_entry(
            loc=BASE_URL + f"authors/{slug}.html",
            lastmod=newest(by_creator[slug]),
            changefreq="weekly",
            priority=0.8,
        ))

    # Line pages (generate_line_pages.py) — priority 0.8: one design in many configurations
    line_dates = {}
    for skin in skins:
        if skin.get("lineId"):
            line_dates.setdefault(skin["lineId"], []).append(skin)
    for page in line_pages(catalog):
        line_id = page[len("l/"):-len(".html")]
        entries.append(url_entry(
            loc=BASE_URL + page,
            lastmod=newest(line_dates.get(line_id, [])),
            changefreq="weekly",
            priority=0.8,
        ))

    # Static per-skin pages (generate_skin_pages.py) — priority 0.6
    aliases = skin_canonicals.aliases(skins)
    for skin in skins:
        skin_id = skin.get("id")
        if not skin_id or skin_id in aliases:
            continue
        entries.append(url_entry(
            loc=BASE_URL + f"s/{skin_id}.html",
            lastmod=skin_date(skin),
            changefreq="monthly",
            priority=0.6,
        ))

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )

    SITEMAP_PATH.write_text(xml, encoding="utf-8")
    print(f"  Generated: docs/sitemap.xml  ({len(entries)} URLs)")
    print(f"\nDone.")


if __name__ == "__main__":
    main()
