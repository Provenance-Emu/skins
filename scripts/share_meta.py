"""
Shared <head> tags for every EmuSkins page: title, description, canonical, and
the Open Graph / Twitter card set that Facebook, X, LinkedIn, Discord, Slack,
iMessage, WhatsApp and Telegram read.

Image width/height come from the file itself, so the tags can't disagree with
the card. `tests/test_share_meta.py` checks every generated page against this.
"""

import hashlib
import json
from html import escape
from pathlib import Path

from PIL import Image

SITE_URL = "https://emuskins.com/"
SITE_NAME = "EmuSkins"
DOCS_DIR = Path(__file__).parent.parent / "docs"
HOME_CARD = "cards/home.jpg"
HOME_CARD_ALT = ("EmuSkins logo above the words Free Controller Skins for iPhone & iPad emulators, "
                 "with five skin previews")


def system_card(code):
    """The system's own card if generate_share_cards.py made one, else the home card."""
    rel = f"cards/systems/{code}.jpg"
    return rel if (DOCS_DIR / rel).exists() else HOME_CARD


def author_card(slug):
    """The author's own card if generate_share_cards.py made one, else the home card."""
    rel = f"cards/authors/{slug}.jpg"
    return rel if (DOCS_DIR / rel).exists() else HOME_CARD


def skin_card_path(skin_id):
    return f"cards/skins/{skin_id}.jpg"


def family_card_path(group_id):
    """A groupId can hold any character ("deltastyles:464"), so the file is named by its hash."""
    return f"cards/families/{hashlib.sha1(str(group_id).encode('utf-8')).hexdigest()[:16]}.jpg"


def line_card_path(line_id):
    return f"cards/lines/{line_id}.jpg"


def skin_page_card(skin):
    """(card, kind) for a skin's page, from the cards generate_share_cards.py made:
    its family's card ("family") when the skin is one of several variants, its own
    ("skin") when it stands alone, else (None, None) and the page keeps its thumbnail."""
    for kind, rel in (("family", skin.get("groupId") and family_card_path(skin["groupId"])),
                      ("skin", skin.get("id") and skin_card_path(skin["id"]))):
        if rel and (DOCS_DIR / rel).exists():
            return rel, kind
    return None, None


def line_card(line_id):
    """The line's own card if generate_share_cards.py made one, else None."""
    rel = line_card_path(line_id)
    return rel if (DOCS_DIR / rel).exists() else None


def image_size(rel):
    with Image.open(DOCS_DIR / rel) as im:
        return im.size


def head_meta(*, title, description, path, image=HOME_CARD, image_alt=HOME_CARD_ALT,
              og_type="website", indent="  ", external_image=None, card="summary_large_image",
              noindex=False):
    """Tags for one page. `path` and `image` are relative to the site root
    ("" for the home page, "systems/snes.html", "cards/home.jpg").

    `external_image` is (url, (width, height)) for an image hosted elsewhere,
    such as a skin thumbnail; pair it with card="summary" for a small square
    preview. `noindex` keeps the page out of search results (mature skin pages)."""
    url = SITE_URL + path
    if external_image:
        image_url, (width, height) = external_image
    else:
        image_url = SITE_URL + image
        width, height = image_size(image)
    image_type = "image/jpeg" if image_url.endswith((".jpg", ".jpeg")) else "image/png"
    t, d, a = escape(title), escape(description), escape(image_alt)
    lines = [
        f"<title>{t}</title>",
        f'<meta name="description" content="{d}">',
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        '<meta property="og:locale" content="en_US">',
        f'<meta property="og:title" content="{t}">',
        f'<meta property="og:description" content="{d}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image_url}">',
        f'<meta property="og:image:type" content="{image_type}">',
        f'<meta property="og:image:width" content="{width}">',
        f'<meta property="og:image:height" content="{height}">',
        f'<meta property="og:image:alt" content="{a}">',
        f'<meta name="twitter:card" content="{card}">',
        f'<meta name="twitter:title" content="{t}">',
        f'<meta name="twitter:description" content="{d}">',
        f'<meta name="twitter:image" content="{image_url}">',
        f'<meta name="twitter:image:alt" content="{a}">',
    ]
    if noindex:
        lines.append('<meta name="robots" content="noindex">')
    return "".join(f"{indent}{line}\n" for line in lines) + ga_tags(indent)


def ga_tags(indent="  "):
    """Google Analytics 4. docs/js/ga.js holds the measurement ID and loads
    Google's tag on the live site only, so local runs and CI send no hits."""
    return f'{indent}<script async src="/js/ga.js"></script>\n'


def breadcrumb_jsonld(crumbs, indent="  "):
    """A BreadcrumbList <script> for `crumbs`, a list of (name, path) from the home page down."""
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE_URL + path}
            for i, (name, path) in enumerate(crumbs)
        ],
    }
    body = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'{indent}<script type="application/ld+json">{body}</script>\n'
