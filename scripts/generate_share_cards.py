#!/usr/bin/env python3
"""
Generate 1200x630 social share cards for the EmuSkins site.

  docs/cards/home.jpg            — home, submit, 404, the index pages, author pages
  docs/cards/systems/{code}.jpg  — one per system page (systems with 3+ skins)
  docs/cards/authors/{slug}.jpg  — one per claimed creator and per creator with 3+ skins:
                                   avatar, display name and a row of their skins
  docs/cards/skins/{id}.jpg      — one per skin that stands alone: its name, who made it
                                   and up to three of its own previews, drawn large
  docs/cards/families/{key}.jpg  — one per family (skins sharing a groupId), used by every
                                   member's page: the family name, how many variants,
                                   and a strip of them
  docs/cards/lines/{id}.jpg      — one per skin line: its name, its layouts and colours,
                                   and a strip of its designs

Skin, family and line cards are drawn from the repo's own thumbnails/ folder
and never fetched: a build would otherwise download thousands of release
assets, and those downloads are counted as views. A skin with no picture
there gets no card and its page keeps the small thumbnail preview.

A variant has no card of its own. The catalog is mostly variants (thousands
of files in a few hundred families), and a card each would add about half a
gigabyte to the site. Members of a family share its card.

Every card is one image that has to survive every platform's crop: Facebook,
X, LinkedIn and Discord show it at 1.91:1, WhatsApp and some iMessage layouts
crop it square. So the logo and title sit inside the centre 630x630, and the
thumbnail row underneath can lose its edges. Text is wrapped to SAFE_WIDTH.

No catalog counts are drawn into the home, system and author images. They
change on every catalog rebuild and would rewrite every card; they go in
og:description instead. A family or line card does say how many variants it
has: that number only moves when the family itself changes. A card is only
rewritten when its bytes change, so an unchanged catalog commits nothing.

Exits non-zero if a font is missing or a card isn't 1200x630 and under
MAX_BYTES (WhatsApp is known to drop large previews).
"""

import colorsys
import functools
import hashlib
import io
import json
import multiprocessing
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import creator_pages  # noqa: E402
import thumbnail_shards  # noqa: E402
from mirror_creator_images import is_mirrored_image  # noqa: E402
from family_cards import family_name, inner_variant_labels, line_badge, listed  # noqa: E402
from content_policy import split_mature  # noqa: E402
from generate_system_pages import FAMILY_APPS_BY_SYSTEM, SYSTEM_LABELS  # noqa: E402
from share_meta import family_card_path, line_card_path, skin_card_path  # noqa: E402

CATALOG_PATH = REPO_ROOT / "docs" / "catalog.json"
FEATURED_PATH = REPO_ROOT / "docs" / "featured.json"
CARDS_DIR = REPO_ROOT / "docs" / "cards"
ASSETS_DIR = SCRIPTS_DIR / "assets"
CACHE_DIR = SCRIPTS_DIR / ".cache" / "thumbs"
THUMBS_DIR = REPO_ROOT / "thumbnails"

WIDTH, HEIGHT = 1200, 630
MAX_BYTES = 300 * 1024
MIN_SYSTEM_SKINS = 3  # same threshold as generate_system_pages.py
MIN_AUTHOR_CARD_SKINS = 3  # an unclaimed creator needs this many skins for a card of their own; claimed ones always get one
AVATAR_SIZE = 120
AVATAR_MAX_BYTES = 2 * 1024 * 1024
THUMBS_PER_CARD = 5
THUMB_SIZE = 180
SKIN_PREVIEWS = 3  # a skin's own card: its thumbnail and up to two more of its previews
SKIN_TILE = 340
TILE_GAP = 22
STRIP_TILES = 5  # a family or line card: this many of its variants
STRIP_TILE = 300  # the most; five across come out near 215
STRIP_GAP = 16
# Text stays inside this width, centred, so a 630x630 centre crop keeps it.
SAFE_WIDTH = 590
IPHONE_IPAD = "iPhone\u00a0&\u00a0iPad"  # never split across lines
USER_AGENT = "EmuSkins-ShareCards/1.0 (+https://emuskins.com)"

BG = (11, 11, 24)
SURFACE = (19, 19, 32)
TEXT = (240, 238, 255)
MUTED = (144, 144, 176)
PINK = (250, 51, 153)
PURPLE = (128, 0, 204)
CYAN = (0, 204, 242)


def font(name, size):
    path = ASSETS_DIR / "fonts" / name
    if not path.exists():
        sys.exit(f"error: missing font {path}")
    return ImageFont.truetype(str(path), size)


def horizontal_gradient(width, height, stops):
    """A left-to-right gradient through `stops` (list of RGB tuples)."""
    grad = Image.new("RGB", (width, height))
    px = grad.load()
    segments = len(stops) - 1
    for x in range(width):
        t = x / max(1, width - 1) * segments
        i = min(int(t), segments - 1)
        f = t - i
        a, b = stops[i], stops[i + 1]
        col = tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3))
        for y in range(height):
            px[x, y] = col
    return grad


def background():
    """A fresh copy of the backdrop every card starts from. It is drawn once per process."""
    return _background().copy()


@functools.lru_cache(maxsize=1)
def _background():
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    # Purple glow from the top centre, cyan from the bottom (same as the site hero).
    for colour, centre_y, strength in ((PURPLE, 0, 0.30), (CYAN, HEIGHT, 0.12)):
        glow = Image.radial_gradient("L").resize((WIDTH * 2, HEIGHT * 2))
        glow = glow.point(lambda v: int((255 - v) * strength))
        layer = Image.new("RGB", (WIDTH, HEIGHT), colour)
        mask = glow.crop((WIDTH // 2, HEIGHT - centre_y, WIDTH // 2 + WIDTH, 2 * HEIGHT - centre_y))
        img.paste(layer, (0, 0), mask)
    # Faint retro grid.
    grid = Image.new("L", (WIDTH, HEIGHT), 0)
    gd = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 40):
        gd.line([(x, 0), (x, HEIGHT)], fill=14)
    for y in range(0, HEIGHT, 40):
        gd.line([(0, y), (WIDTH, y)], fill=14)
    img.paste(Image.new("RGB", (WIDTH, HEIGHT), PINK), (0, 0), grid)
    # Accent bar along the bottom edge.
    img.paste(horizontal_gradient(WIDTH, 6, [PINK, PURPLE, CYAN]), (0, HEIGHT - 6))
    return img


def wrap(text, f, max_width):
    """Greedy word wrap on plain spaces (NBSP keeps a phrase together); a single
    word wider than max_width gets a line of its own."""
    lines, line = [], ""
    for word in text.split(" "):
        trial = f"{line} {word}".strip()
        if line and f.getlength(trial) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def fit_lines(text, name, size, min_size, max_lines=2, max_width=None):
    """The largest size (stepping down by 2) at which `text` wraps into at most
    `max_lines` lines that all fit `max_width`; returns (font, lines)."""
    max_width = max_width or SAFE_WIDTH
    while True:
        f = font(name, size)
        lines = wrap(text, f, max_width)
        if size <= min_size or (len(lines) <= max_lines and all(f.getlength(l) <= max_width for l in lines)):
            return f, lines
        size -= 2


def draw_centered(img, text, f, y, fill):
    d = ImageDraw.Draw(img)
    w = f.getlength(text)
    d.text(((WIDTH - w) / 2, y), text, font=f, fill=fill)


def draw_wordmark(img, y):
    """Logo tile + "Emu" in white + "Skins" in the pink-purple gradient, centred."""
    logo = Image.open(ASSETS_DIR / "logo-160.png").convert("RGBA").resize((64, 64), Image.LANCZOS)
    f = font("Outfit-Bold.ttf", 44)
    emu_w, skins_w = f.getlength("Emu"), f.getlength("Skins")
    total = 64 + 14 + emu_w + skins_w
    x = (WIDTH - total) / 2
    img.paste(logo, (round(x), y), logo)
    tx = x + 64 + 14
    ty = y + 32 - 44 * 0.62  # optical vertical centre against the logo
    d = ImageDraw.Draw(img)
    d.text((tx, ty), "Emu", font=f, fill=TEXT)
    mask = Image.new("L", (round(skins_w) + 4, 70), 0)
    ImageDraw.Draw(mask).text((0, 0), "Skins", font=f, fill=255)
    grad = horizontal_gradient(mask.width, mask.height, [PINK, PURPLE])
    img.paste(grad, (round(tx + emu_w), round(ty)), mask)


def thumb_tile(thumb, size):
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=18, fill=SURFACE + (255,),
                        outline=(250, 51, 153, 60), width=2)
    inner = size - 20
    t = thumb.convert("RGBA")
    t.thumbnail((inner, inner), Image.LANCZOS)
    tile.paste(t, ((size - t.width) // 2, (size - t.height) // 2), t)
    return tile


def draw_thumb_row(img, thumbs, y, size=THUMB_SIZE, gap=TILE_GAP):
    if not thumbs:
        return
    total = len(thumbs) * size + (len(thumbs) - 1) * gap
    x = (WIDTH - total) // 2
    for t in thumbs:
        tile = thumb_tile(t, size)
        img.paste(tile, (x, y), tile)
        x += size + gap


def fetch_thumb(skin):
    """The skin's catalog thumbnail, from the local cache or the network; None on failure."""
    url = skin.get("thumbnailURL")
    if not url:
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / f"{skin['id']}.png"
    if not cached.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                cached.write_bytes(resp.read())
        except Exception as exc:  # network errors, 404s: skip this thumbnail
            print(f"  ! thumbnail {skin['id']}: {exc}")
            return None
    try:
        return Image.open(cached)
    except Exception:
        cached.unlink(missing_ok=True)
        return None


def fetch_avatar(url, slug):
    """Load the creator's mirrored avatar, or leave the card's colored initial."""
    if not is_mirrored_image(url, slug, "avatar"):
        return None
    cached = CACHE_DIR.parent / "avatars" / f"{slug}-{hashlib.sha1(url.encode()).hexdigest()[:10]}.img"
    if not cached.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read(AVATAR_MAX_BYTES + 1)
            if len(data) > AVATAR_MAX_BYTES:
                raise ValueError("avatar is over 2 MB")
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(data)
        except Exception as exc:  # network errors, 404s: fall back to the initial
            print(f"  ! avatar {slug}: {exc}")
            return None
    try:
        im = Image.open(cached)
        im.load()
        return im
    except Exception:
        cached.unlink(missing_ok=True)
        return None


def avatar_tile(avatar, name, size=AVATAR_SIZE):
    """A round avatar with a pink ring: the image cropped to a square, or the
    name's initial on a colour picked from the name (the same hue rule as the site)."""
    ring = 4
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    inner = size - 2 * ring
    if avatar is not None:
        im = avatar.convert("RGBA")
        side = min(im.size)
        left, top = (im.width - side) // 2, (im.height - side) // 2
        face = im.crop((left, top, left + side, top + side)).resize((inner, inner), Image.LANCZOS)
    else:
        hue = sum(ord(c) for c in name) % 360
        rgb = tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue / 360, 0.40, 0.62))
        face = Image.new("RGBA", (inner, inner), rgb + (255,))
        ImageDraw.Draw(face).text((inner / 2, inner / 2), (name or "?")[0].upper(),
                                  font=font("Outfit-Bold.ttf", round(inner * 0.5)), fill=(255, 255, 255, 255), anchor="mm")
    mask = Image.new("L", (inner * 4, inner * 4), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, inner * 4 - 1, inner * 4 - 1], fill=255)
    tile.paste(face, (ring, ring), mask.resize((inner, inner), Image.LANCZOS))
    ImageDraw.Draw(tile).ellipse([0, 0, size - 1, size - 1], outline=PINK + (255,), width=ring)
    return tile


def fit_one_line(text, name, size, min_size):
    """The largest size at which `text` fits SAFE_WIDTH on one line; below `min_size` it is cut with an ellipsis."""
    f, lines = fit_lines(text, name, size, min_size, max_lines=1)
    if len(lines) == 1 and f.getlength(lines[0]) <= SAFE_WIDTH:
        return f, lines[0]
    line = text
    while len(line) > 1 and f.getlength(line.rstrip() + "\u2026") > SAFE_WIDTH:
        line = line[:-1]
    return f, line.rstrip() + "\u2026"


def pick_thumbs(skins, limit, one_per_system=False, prefer_ids=()):
    """Up to `limit` thumbnails: preferred ids first, then most downloaded.
    Variants of one skin share a groupId and look alike, so only one per group."""
    by_id = {s["id"]: s for s in skins if s.get("id")}
    ordered = [by_id[i] for i in prefer_ids if i in by_id]
    ordered += sorted(skins, key=lambda s: (-(s.get("downloadCount") or 0), (s.get("name") or "").lower(), s.get("id", "")))
    picked, seen_groups, seen_systems = [], set(), set()
    for s in ordered:
        group = s.get("groupId") or s.get("id")
        system = (s.get("systems") or [""])[0]
        if group in seen_groups or (one_per_system and system in seen_systems):
            continue
        thumb = fetch_thumb(s)
        if thumb is None:
            continue
        picked.append(thumb)
        seen_groups.add(group)
        seen_systems.add(system)
        if len(picked) == limit:
            break
    return picked


def render_card(title, subtitle, thumbs, footnote=None):
    """Wordmark, title, subtitle and footnote all fit SAFE_WIDTH, so a centre
    square crop keeps them whole; the thumbnail row below may lose its edges."""
    img = background()
    draw_wordmark(img, 36)
    y = 118
    title_font, title_lines = fit_lines(title, "Outfit-Bold.ttf", 76, 52)
    for line in title_lines:
        draw_centered(img, line, title_font, y, TEXT)
        y += round(title_font.size * 1.08)
    y += 10
    sub_font, sub_lines = fit_lines(subtitle, "Outfit-Regular.ttf", 32, 22)
    for line in sub_lines:
        draw_centered(img, line, sub_font, y, MUTED)
        y += round(sub_font.size * 1.25)
    if footnote:
        note_font, note_lines = fit_lines(footnote, "Outfit-Regular.ttf", 24, 18, max_lines=1)
        draw_centered(img, note_lines[0], note_font, y + 4, MUTED)
    draw_thumb_row(img, thumbs, HEIGHT - 6 - 22 - THUMB_SIZE)
    return img


def render_author_card(name, avatar, thumbs):
    """Wordmark, avatar, display name and subtitle inside SAFE_WIDTH, then the skin row.
    No counts, like the other cards: they would rewrite the card on every rebuild."""
    img = background()
    draw_wordmark(img, 36)
    tile = avatar_tile(avatar, name)
    img.paste(tile, ((WIDTH - AVATAR_SIZE) // 2, 116), tile)
    title_font, title = fit_one_line(name, "Outfit-Bold.ttf", 60, 34)
    y = 252
    draw_centered(img, title, title_font, y, TEXT)
    y += round(title_font.size * 1.2)
    sub_font, sub_lines = fit_lines("Controller skins for " + IPHONE_IPAD + " emulators", "Outfit-Regular.ttf", 28, 20, max_lines=1)
    draw_centered(img, sub_lines[0], sub_font, y, MUTED)
    draw_thumb_row(img, thumbs, HEIGHT - 6 - 22 - THUMB_SIZE)
    return img


def own_image_path(url):
    """Where a thumbnail or preview we host sits in the repo's thumbnails/ folder; None when it isn't there."""
    if not thumbnail_shards.is_own_thumbnail_url(url):
        return None
    path = THUMBS_DIR / url.rsplit("/", 1)[-1]
    return path if path.is_file() else None


def own_image(url):
    """A thumbnail or preview we host, read from the repo; None when it is missing or unreadable."""
    path = own_image_path(url)
    if path is None:
        return None
    try:
        im = Image.open(path)
        im.load()
        return im
    except Exception:  # a damaged file: the card goes without it
        return None


def skin_previews(skin, limit=SKIN_PREVIEWS):
    """The skin's thumbnail, then its other previews in catalog order, as images."""
    urls = [skin.get("thumbnailURL"), *(skin.get("screenshotURLs") or [])]
    images = []
    for url in dict.fromkeys(u for u in urls if isinstance(u, str)):
        image = own_image(url)
        if image is not None:
            images.append(image)
        if len(images) == limit:
            break
    return images


def spread(items, limit):
    """Up to `limit` items spaced evenly through the list, first and last included,
    so a strip shows the range of a family and not its first few look-alikes."""
    if len(items) <= limit:
        return list(items)
    if limit == 1:
        return [items[0]]
    return [items[round(i * (len(items) - 1) / (limit - 1))] for i in range(limit)]


def pictured(members):
    """The members with a picture of ours. No file is opened to choose."""
    return [m for m in members if own_image_path(m.get("thumbnailURL"))]


def strip_thumbs(members, limit=STRIP_TILES):
    """Thumbnails for a strip: the members that have a picture, spread through the family."""
    images = (own_image(m["thumbnailURL"]) for m in spread(pictured(members), limit))
    return [image for image in images if image is not None]


def line_strip_members(members):
    """The skins a line's strip is chosen from: one per family, so the strip shows
    different designs before different colours, unless that leaves too few to fill it.
    A family is shown by its first skin that has a picture."""
    shown = pictured(members)
    firsts = list({m.get("groupId") or m["id"]: m for m in reversed(shown)}.values())[::-1]
    return firsts if len(firsts) >= STRIP_TILES else shown


def system_name(skin):
    code = (skin.get("systems") or [""])[0]
    return SYSTEM_LABELS.get(code, code)


def credit(skin, plural=False):
    """'SNES skin by Author', the line under a card's title."""
    kind = " ".join(part for part in (system_name(skin), "skins" if plural else "skin") if part)
    author = skin.get("author") or ""
    return kind[0].upper() + kind[1:] + (f" by {author}" if author else "")


def includes_note(skin):
    """'Includes Jet, Platinum and Spice' for one file that brings its own variants."""
    labels = inner_variant_labels(skin)
    if not labels:
        return None
    if len(labels) > 4:
        return f"Includes {len(labels)} variants"
    return "Includes " + (", ".join(labels[:-1]) + " and " + labels[-1] if len(labels) > 1 else labels[0])


def ellipsize(text, f, max_width=SAFE_WIDTH):
    if f.getlength(text) <= max_width:
        return text
    while len(text) > 1 and f.getlength(text.rstrip() + "\u2026") > max_width:
        text = text[:-1]
    return text.rstrip() + "\u2026"


def fit_title(text, size=56, min_size=38):
    """A skin's name on at most two lines inside SAFE_WIDTH: the largest size that
    fits, and at the smallest size the second line is cut with an ellipsis."""
    f, lines = fit_lines(text, "Outfit-Bold.ttf", size, min_size)
    if len(lines) > 2:
        lines = [lines[0], " ".join(lines[1:])]
    return f, [ellipsize(line, f) for line in lines]


def draw_heading(img, title, subtitle, badge=None):
    """Wordmark, title (one or two lines), one-line subtitle and an optional accent
    line, all inside SAFE_WIDTH. Returns the y below the last line."""
    draw_wordmark(img, 36)
    y = 114
    title_font, title_lines = fit_title(title)
    for line in title_lines:
        draw_centered(img, line, title_font, y, TEXT)
        y += round(title_font.size * 1.12)
    y += 6
    sub_font, sub_line = fit_one_line(subtitle, "Outfit-Regular.ttf", 28, 20)
    draw_centered(img, sub_line, sub_font, y, MUTED)
    y += round(sub_font.size * 1.3)
    if badge:
        badge_font, badge_line = fit_one_line(badge, "Outfit-Bold.ttf", 26, 18)
        draw_centered(img, badge_line, badge_font, y + 4, CYAN)
        y += 4 + round(badge_font.size * 1.3)
    return y


def draw_tiles_below(img, images, top, max_size, gap=TILE_GAP):
    """A centred row of equal tiles in the space under the heading: as large as the
    space and `max_size` allow, and centred in it top to bottom."""
    if not images:
        return
    bottom = HEIGHT - 6 - 22
    top += 14
    across = (WIDTH - 2 * 28 - (len(images) - 1) * gap) // len(images)
    size = min(max_size, bottom - top, across)
    draw_thumb_row(img, images, top + (bottom - top - size) // 2, size=size, gap=gap)


def render_skin_card(name, subtitle, previews, note=None):
    """One skin: its name and credit inside SAFE_WIDTH, then its own previews as
    large tiles filling the rest of the card. With three, the outer tiles may lose
    their edges to a square crop, so the thumbnail goes in the middle. Two have no
    middle tile, so both are sized to stay inside SAFE_WIDTH."""
    img = background()
    top = draw_heading(img, name, subtitle, note)
    order = previews[1:2] + previews[:1] + previews[2:] if len(previews) > 2 else previews
    draw_tiles_below(img, order, top, (SAFE_WIDTH - TILE_GAP) // 2 if len(previews) == 2 else SKIN_TILE)
    return img


def render_strip_card(name, subtitle, badge, thumbs):
    """A family or a line: name, credit, a line saying how many variants, and a strip of them."""
    img = background()
    top = draw_heading(img, name, subtitle, badge)
    draw_tiles_below(img, thumbs, top, STRIP_TILE, gap=STRIP_GAP)
    return img


def plan_skin_cards(skins):
    """Which card each skin page shares: ({skin id: skin}, {groupId: members}).
    A groupId with two or more listed members is a family and gets one card for
    all of them; every other skin gets a card of its own. `skins` is the listed,
    non-mature catalog, so a family never shows a mature variant."""
    by_group = {}
    for skin in skins:
        if skin.get("id") and skin.get("groupId"):
            by_group.setdefault(skin["groupId"], []).append(skin)
    families = {group: sorted(members, key=lambda m: (m.get("groupOrder") is None, m.get("groupOrder") or 0,
                                                      (m.get("name") or "").lower(), m["id"]))
                for group, members in by_group.items() if len(members) > 1}
    singles = {skin["id"]: skin for skin in skins
               if skin.get("id") and skin.get("groupId") not in families}
    return singles, families


def variants_badge(count):
    return f"{count} variants"


def remove_stale(folder, kept, why):
    """Cards whose page moved to another card (or left the catalog) would keep previewing a stale picture."""
    if not folder.is_dir():
        return
    for stale in sorted(folder.glob("*.jpg")):
        if stale.name not in kept:
            stale.unlink()
            print(f"  - cards/{folder.name}/{stale.name} ({why})")


def _call(job):
    function, *args = job
    try:
        return function(*args)
    except SystemExit as stop:  # save_card's size limit: a worker that exits would lose the message
        return stop


def run_jobs(jobs, workers=None):
    """The result of each of `jobs`, a list of (function, *arguments), in order.
    Drawing and encoding a card is CPU work and there are about a thousand, so
    they are spread over the machine's cores. A card's bytes are the same either way."""
    workers = workers or int(os.environ.get("SHARE_CARD_WORKERS") or os.cpu_count() or 1)
    if workers < 2 or len(jobs) < 4 * workers:
        results = [_call(job) for job in jobs]
    else:
        # spawn, not fork: the caller may have threads (pytest-xdist does).
        with multiprocessing.get_context("spawn").Pool(workers) as pool:
            results = pool.map(_call, jobs, chunksize=8)
    for result in results:
        if isinstance(result, SystemExit):
            raise result
    return results


# One card each. They return save_card's result, or None for a card with no picture of ours.

def _skin_card(cards_dir, skin_id, skin):
    previews = skin_previews(skin)
    if not previews:
        return None
    card = render_skin_card(skin.get("name") or "Unnamed skin", credit(skin), previews, includes_note(skin))
    return save_card(card, cards_dir / Path(skin_card_path(skin_id)).relative_to("cards"))


def _family_card(cards_dir, group, members):
    thumbs = strip_thumbs(members)
    if not thumbs:
        return None
    card = render_strip_card(family_name(members[0]), credit(members[0], plural=True), variants_badge(len(members)), thumbs)
    return save_card(card, cards_dir / Path(family_card_path(group)).relative_to("cards"))


def _line_card(cards_dir, line, members):
    thumbs = strip_thumbs(line_strip_members(members))
    if not thumbs:
        return None
    card = render_strip_card(line.get("name") or "Unnamed", credit(members[0], plural=True), line_badge(line), thumbs)
    return save_card(card, cards_dir / Path(line_card_path(line["id"])).relative_to("cards"))


def write_skin_cards(skins, lines=(), cards_dir=None, workers=None):
    """Skin, family and line cards, written under `cards_dir` (docs/cards). Prints a
    summary, not a line per card: there are about a thousand."""
    cards_dir = cards_dir or CARDS_DIR
    singles, families = plan_skin_cards(skins)
    counts = {"written": 0, "unchanged": 0, "no picture": 0}

    planned = []  # (folder, card file name, job, whether a card with no picture is counted)
    for skin_id, skin in sorted(singles.items()):
        planned.append(("skins", Path(skin_card_path(skin_id)).name, (_skin_card, cards_dir, skin_id, skin), True))
    for group, members in sorted(families.items()):
        planned.append(("families", Path(family_card_path(group)).name, (_family_card, cards_dir, group, members), True))
    for line in lines or ():
        if not line.get("id"):
            continue
        members = [s for s in skins if s.get("lineId") == line["id"]]
        planned.append(("lines", Path(line_card_path(line["id"])).name, (_line_card, cards_dir, line, members), False))

    kept = {"skins": set(), "families": set(), "lines": set()}
    for (folder, name, _job, counted), result in zip(planned, run_jobs([p[2] for p in planned], workers)):
        if result is None:
            counts["no picture"] += counted
            continue
        counts["unchanged" if result == "unchanged" else "written"] += 1
        kept[folder].add(name)
    remove_stale(cards_dir / "skins", kept["skins"], "no longer a skin with its own card")
    remove_stale(cards_dir / "families", kept["families"], "no longer a family")
    remove_stale(cards_dir / "lines", kept["lines"], "no longer a line")

    print(f"  v cards/skins, cards/families, cards/lines: {counts['written']} written, "
          f"{counts['unchanged']} unchanged, {counts['no picture']} without a picture of ours")


def save_card(img, path):
    assert img.size == (WIDTH, HEIGHT), img.size
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
    data = buf.getvalue()
    if len(data) > MAX_BYTES:
        sys.exit(f"error: {path.name} is {len(data) // 1024} KB, over {MAX_BYTES // 1024} KB")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return "unchanged"
    path.write_bytes(data)
    return f"{len(data) // 1024} KB"


def system_subtitle(code):
    apps = FAMILY_APPS_BY_SYSTEM.get(code, ["Provenance"])
    return "for " + ", ".join(apps) + " and other " + IPHONE_IPAD + " emulators"


def main():
    with open(CATALOG_PATH, encoding="utf-8") as f:
        catalog = json.load(f)
    skins, _mature = split_mature(listed(catalog.get("skins", [])))  # no samples or mature art on share cards
    featured = []
    if FEATURED_PATH.exists():
        featured = [p["id"] for p in json.loads(FEATURED_PATH.read_text()).get("picks", [])]

    home = render_card(
        "Free Controller Skins",
        "for " + IPHONE_IPAD + " emulators",
        pick_thumbs(skins, THUMBS_PER_CARD, one_per_system=True, prefer_ids=featured),
        footnote="Provenance · iCube · iFly · Delta · Manic EMU",
    )
    print(f"  v cards/home.jpg ({save_card(home, CARDS_DIR / 'home.jpg')})")

    by_system = {}
    for s in skins:
        for code in s.get("systems") or []:
            by_system.setdefault(code, []).append(s)
    for code, sk in sorted(by_system.items()):
        if len(sk) < MIN_SYSTEM_SKINS:
            continue
        label = SYSTEM_LABELS.get(code, code)
        card = render_card(f"{label} Skins", system_subtitle(code), pick_thumbs(sk, THUMBS_PER_CARD))
        print(f"  v cards/systems/{code}.jpg ({save_card(card, CARDS_DIR / 'systems' / f'{code}.jpg')})")

    creators = creator_pages.load_profiles()
    groups = creator_pages.group_by_creator(skins, creators)
    profiles = creator_pages.build_profiles(groups, creators)
    kept = set()
    for slug, sk in sorted(groups.items()):
        profile = profiles[slug]
        if not profile.get("claimed") and len(sk) < MIN_AUTHOR_CARD_SKINS:
            continue
        card = render_author_card(profile["displayName"], fetch_avatar(profile.get("avatarURL"), slug),
                                  pick_thumbs(sk, THUMBS_PER_CARD))
        print(f"  v cards/authors/{slug}.jpg ({save_card(card, CARDS_DIR / 'authors' / f'{slug}.jpg')})")
        kept.add(f"{slug}.jpg")
    # Cards of creators who no longer qualify would keep previewing a stale page.
    authors_dir = CARDS_DIR / "authors"
    if authors_dir.is_dir():
        for stale in sorted(authors_dir.glob("*.jpg")):
            if stale.name not in kept:
                stale.unlink()
                print(f"  - cards/authors/{stale.name} (no longer qualifies)")

    write_skin_cards(skins, catalog.get("lines") or [])


if __name__ == "__main__":
    main()
