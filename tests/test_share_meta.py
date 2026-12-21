"""Share-card and SEO tags on every page type.

Checks the hand-written pages in docs/ and pages rendered in-process by the
generators (so it doesn't depend on the committed, CI-generated copies):
every required tag is present, canonical == og:url, twitter:image ==
og:image, the image is a local file whose real size matches the tags and is
under the size cap, and JSON-LD parses.
"""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from PIL import Image  # noqa: E402

import generate_author_pages as authors  # noqa: E402
import generate_system_pages as systems  # noqa: E402
from generate_share_cards import MAX_BYTES  # noqa: E402
from generate_sitemap import BASE_URL  # noqa: E402
from share_meta import SITE_URL, family_card_path, skin_card_path  # noqa: E402

REQUIRED = [
    "description", "og:type", "og:site_name", "og:title", "og:description", "og:url",
    "og:image", "og:image:type", "og:image:width", "og:image:height", "og:image:alt",
    "twitter:card", "twitter:title", "twitter:description", "twitter:image", "twitter:image:alt",
]


class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.canonical, self.titles, self.jsonld = {}, None, 0, []
        self._in_jsonld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "title":
            self.titles += 1
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._in_jsonld = True
            self.jsonld.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_jsonld = False

    def handle_data(self, data):
        if self._in_jsonld:
            self.jsonld[-1] += data


def parse(html):
    p = HeadParser()
    p.feed(html)
    return p


def check_page(html, expected_url):
    p = parse(html)
    assert p.titles == 1
    missing = [k for k in REQUIRED if not p.meta.get(k)]
    assert not missing, f"missing tags: {missing}"
    assert p.canonical == expected_url
    assert p.meta["og:url"] == p.canonical
    assert p.meta["twitter:card"] == "summary_large_image"
    assert p.meta["twitter:image"] == p.meta["og:image"]
    assert p.meta["og:image"].startswith(SITE_URL)
    image = ROOT / "docs" / p.meta["og:image"][len(SITE_URL):]
    assert image.exists(), image
    assert image.stat().st_size <= MAX_BYTES
    with Image.open(image) as im:
        assert im.size == (int(p.meta["og:image:width"]), int(p.meta["og:image:height"]))
        assert im.size == (1200, 630)
    for block in p.jsonld:
        json.loads(block)
    return p


SKINS = [
    {"id": f"{i:016x}", "name": f"Skin {i}", "author": "Test Author", "systems": ["snes"],
     "downloadURL": f"https://example.com/{i}.deltaskin", "source": "test"}
    for i in range(3)
]


@pytest.mark.parametrize("page,url", [
    ("index.html", SITE_URL),
    ("submit.html", SITE_URL + "submit.html"),
    ("retroarch.html", SITE_URL + "retroarch.html"),
    ("edit.html", SITE_URL + "edit.html"),
])
def test_hand_written_pages(page, url):
    check_page((ROOT / "docs" / page).read_text(encoding="utf-8"), url)


def test_system_page():
    p = check_page(systems.generate_system_page("snes", "SNES", SKINS), SITE_URL + "systems/snes.html")
    assert p.meta["og:image"] == SITE_URL + "cards/systems/snes.jpg"
    types = {json.loads(b).get("@type") for b in p.jsonld}
    assert "BreadcrumbList" in types


def test_systems_index():
    html = systems.generate_systems_index([{"code": "snes", "label": "SNES", "count": 3, "thumbnail": ""}])
    check_page(html, SITE_URL + "systems/")


def test_author_page():
    p = check_page(authors.generate_author_page("Test Author", "test-author", SKINS),
                   SITE_URL + "authors/test-author.html")
    types = {json.loads(b).get("@type") for b in p.jsonld}
    assert "BreadcrumbList" in types


CLAIMED = {
    "slug": "test-author", "displayName": "Test Author", "aliases": ["Test Author"], "claimed": True,
    "githubLogin": "octocat", "bio": "Hardware-inspired skins.", "avatarURL": "https://github.com/octocat.png",
    "bannerURL": "https://example.com/banner.png", "links": [{"label": "Site", "url": "https://example.com"}],
    "socials": {"github": "octocat", "discord": "test_author", "bluesky": "test.bsky.social"},
}


def test_claimed_author_page():
    html = authors.generate_author_page("Test Author", "test-author", SKINS, profile=CLAIMED)
    p = check_page(html, SITE_URL + "authors/test-author.html")
    types = {json.loads(b).get("@type") for b in p.jsonld}
    assert {"BreadcrumbList", "ProfilePage", "ItemList"} <= types


def test_authors_index():
    html = authors.generate_authors_index(
        [{"author": "Test Author", "slug": "test-author", "count": 3, "systems": ["snes"]}])
    check_page(html, SITE_URL + "authors/")


def test_sitemap_uses_canonical_forms():
    assert BASE_URL == SITE_URL
    src = (ROOT / "scripts" / "generate_sitemap.py").read_text(encoding="utf-8")
    assert '"index.html",' not in src
    assert '"systems/index.html",' not in src


def test_every_system_card_is_valid():
    cards = sorted((ROOT / "docs" / "cards").rglob("*.jpg"))
    assert cards, "no share cards generated"
    for card in cards:
        assert card.stat().st_size <= MAX_BYTES, card
        with Image.open(card) as im:
            assert im.size == (1200, 630), card
            assert im.mode == "RGB", card


def test_404_is_noindex():
    html = (ROOT / "docs" / "404.html").read_text(encoding="utf-8")
    assert re.search(r'<meta name="robots" content="noindex">', html)


@pytest.mark.parametrize("text,face,size,min_size", [
    ("Free Controller Skins", "Outfit-Bold.ttf", 76, 52),
    ("Sega Master System Skins", "Outfit-Bold.ttf", 76, 52),
    ("for iCube, Provenance and other iPhone\u00a0&\u00a0iPad emulators", "Outfit-Regular.ttf", 32, 22),
])
def test_card_text_fits_square_crop(text, face, size, min_size):
    """Same fonts and sizes render_card uses for the title and subtitle."""
    from generate_share_cards import SAFE_WIDTH, fit_lines
    f, lines = fit_lines(text, face, size, min_size)
    assert len(lines) <= 2
    assert all(f.getlength(line) <= SAFE_WIDTH for line in lines)
    assert SAFE_WIDTH <= 630


def _own_thumb_name():
    return sorted((ROOT / "thumbnails").glob("*.png"))[0].name


def test_skin_page_uses_own_thumbnail_as_small_card():
    import generate_skin_pages as skin_pages
    name = _own_thumb_name()
    skin = dict(SKINS[0], description="A <test> skin.",
                thumbnailURL="https://github.com/Provenance-Emu/skins/releases/download/thumbnails/" + name)
    html = skin_pages.generate_skin_page(skin, system_pages={"snes"}, author_pages={"test-author"})
    p = parse(html)
    assert p.titles == 1
    assert not [k for k in REQUIRED if not p.meta.get(k)]
    assert p.canonical == p.meta["og:url"] == SITE_URL + f"s/{skin['id']}.html"
    assert p.meta["twitter:card"] == "summary"
    assert p.meta["og:image"] == p.meta["twitter:image"] == skin["thumbnailURL"]
    with Image.open(ROOT / "thumbnails" / name) as im:
        assert im.size == (int(p.meta["og:image:width"]), int(p.meta["og:image:height"]))
    assert p.meta["description"] == "A <test> skin."
    types = {json.loads(b).get("@type") for b in p.jsonld}
    assert {"BreadcrumbList", "SoftwareApplication"} <= types
    assert 'href="../systems/snes.html"' in html and 'href="../authors/test-author.html"' in html


def test_skin_page_without_own_thumbnail_uses_system_card():
    import generate_skin_pages as skin_pages
    skin = dict(SKINS[1], thumbnailURL="https://example.com/third-party.png")
    p = check_page(skin_pages.generate_skin_page(skin, system_pages=set(), author_pages=set()),
                   SITE_URL + f"s/{skin['id']}.html")
    assert p.meta["og:image"] == SITE_URL + "cards/systems/snes.jpg"


def test_feeds_and_sitemap_link_skin_pages():
    import generate_rss
    assert generate_rss.skin_permalink({"id": "abc"}) == SITE_URL + "s/abc.html"
    src = (ROOT / "scripts" / "generate_sitemap.py").read_text(encoding="utf-8")
    assert 'f"s/{skin_id}.html"' in src and "?skin=" not in src


def test_skin_page_nav_links_resolve():
    """Skin pages live in docs/s/ and reuse the author pages' nav; every
    relative link must reach a real file from there."""
    import generate_skin_pages as skin_pages
    html = skin_pages.generate_skin_page(SKINS[0], system_pages=set(), author_pages=set())
    nav = html[html.index("<nav>"):html.index("</nav>")]
    hrefs = re.findall(r'href="(\.\./[^"]+)"', nav)
    assert "../authors/index.html" in hrefs
    for href in hrefs:
        assert (ROOT / "docs" / "s" / href).resolve().exists(), href


# --- Share cards for skins, families and lines -------------------------------

THUMB_BASE = "https://github.com/Provenance-Emu/skins/releases/download/thumbnails/"


def _card_skin(i, **extra):
    """A catalog skin whose thumbnail is a real file in thumbnails/."""
    name = sorted((ROOT / "thumbnails").glob("*.png"))[i].name
    return dict(SKINS[i % len(SKINS)], id=f"card{i:012x}", name=f"Card Skin {i}", thumbnailURL=THUMB_BASE + name, **extra)


@pytest.fixture
def card_docs(tmp_path, monkeypatch):
    """An empty docs/ for cards, so a page is generated against known card files."""
    monkeypatch.setattr("share_meta.DOCS_DIR", tmp_path)
    return tmp_path


def check_card_page(html, docs, expected_url, expected_card):
    """check_page for a page whose card sits in a temporary docs/."""
    p = parse(html)
    assert not [k for k in REQUIRED if not p.meta.get(k)]
    assert p.canonical == p.meta["og:url"] == expected_url
    assert p.meta["twitter:card"] == "summary_large_image"
    assert p.meta["og:image"] == p.meta["twitter:image"] == SITE_URL + expected_card
    assert p.meta["og:image:type"] == "image/jpeg"
    card = docs / expected_card
    assert card.stat().st_size <= MAX_BYTES
    with Image.open(card) as im:
        assert im.size == (1200, 630) == (int(p.meta["og:image:width"]), int(p.meta["og:image:height"]))
        assert im.mode == "RGB"
    return p


def test_skin_with_own_card_gets_large_preview(card_docs):
    import generate_share_cards as cards
    import generate_skin_pages as skin_pages
    skin = _card_skin(0)
    cards.write_skin_cards([skin], cards_dir=card_docs / "cards")
    html = skin_pages.generate_skin_page(skin, system_pages={"snes"}, author_pages=set())
    p = check_card_page(html, card_docs, SITE_URL + f"s/{skin['id']}.html", f"cards/skins/{skin['id']}.jpg")
    assert "Card Skin 0" in p.meta["og:image:alt"]


def test_variants_share_one_family_card(card_docs):
    import generate_share_cards as cards
    import generate_skin_pages as skin_pages
    group = "deltastyles:464"  # real groupIds hold characters a file name can't
    family = [_card_skin(i, groupId=group, groupOrder=i, variantLabel=f"V{i}") for i in range(3)]
    lone = _card_skin(3)
    cards.write_skin_cards(family + [lone], cards_dir=card_docs / "cards")
    rel = family_card_path(group)
    assert re.fullmatch(r"cards/families/[0-9a-f]{16}\.jpg", rel)
    assert sorted(f.name for f in (card_docs / "cards" / "skins").iterdir()) == [f"{lone['id']}.jpg"]
    for member in family:
        html = skin_pages.generate_skin_page(member, system_pages=set(), author_pages=set(), siblings=family)
        p = check_card_page(html, card_docs, SITE_URL + f"s/{member['id']}.html", rel)
        assert "variants" in p.meta["og:image:alt"]


def test_mature_skin_page_never_shows_a_card(card_docs):
    import generate_share_cards as cards
    import generate_skin_pages as skin_pages
    skin = _card_skin(0)
    cards.write_skin_cards([skin], cards_dir=card_docs / "cards")
    assert (card_docs / skin_card_path(skin["id"])).exists()  # as if it was tagged mature after its card was made
    (card_docs / "cards").joinpath("home.jpg").write_bytes((ROOT / "docs" / "cards" / "home.jpg").read_bytes())
    html = skin_pages.generate_skin_page(dict(skin, tags=["mature"]), system_pages=set(), author_pages=set())
    p = parse(html)
    assert p.meta["og:image"] == SITE_URL + "cards/home.jpg"
    assert "Card Skin" not in p.meta["og:title"]


def test_skin_cards_skip_what_has_no_picture_and_drop_stale_ones(card_docs):
    import generate_share_cards as cards
    stale = card_docs / "cards" / "skins" / "gone.jpg"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"old")
    third_party = dict(SKINS[1], id="thirdparty", thumbnailURL="https://example.com/t.png")
    cards.write_skin_cards([_card_skin(0), third_party], cards_dir=card_docs / "cards")
    assert sorted(f.name for f in stale.parent.iterdir()) == [f"{_card_skin(0)['id']}.jpg"]


def test_cards_drawn_on_several_cores_are_the_same_files(card_docs):
    import generate_share_cards as cards
    family = [_card_skin(i, groupId="g", groupOrder=i, variantLabel=f"V{i}") for i in range(2)]
    third_party = dict(SKINS[1], id="thirdparty", thumbnailURL="https://example.com/t.png")
    skins = family + [_card_skin(i) for i in range(2, 10)] + [third_party]
    cards.write_skin_cards(skins, cards_dir=card_docs / "one" / "cards", workers=1)
    cards.write_skin_cards(skins, cards_dir=card_docs / "two" / "cards", workers=2)
    files = lambda root: {str(f.relative_to(root)): f.read_bytes() for f in sorted(root.rglob("*.jpg"))}
    assert len(files(card_docs / "one")) == 9  # eight skins and one family; the third-party skin has none
    assert files(card_docs / "one") == files(card_docs / "two")


def _square(i):
    return i * i


def _too_big():
    sys.exit("error: card.jpg is 400 KB, over 300 KB")


def test_run_jobs_keeps_order_and_reports_an_oversized_card():
    from generate_share_cards import run_jobs
    assert run_jobs([(_square, i) for i in range(20)], workers=2) == [i * i for i in range(20)]
    with pytest.raises(SystemExit, match="over 300 KB"):
        run_jobs([(_square, 1)] * 10 + [(_too_big,)], workers=2)
    with pytest.raises(SystemExit, match="over 300 KB"):
        run_jobs([(_too_big,)], workers=1)


def test_card_plan_groups_listed_variants():
    from generate_share_cards import plan_skin_cards
    skins = [
        {"id": "a2", "groupId": "g", "groupOrder": 2}, {"id": "a1", "groupId": "g", "groupOrder": 1},
        {"id": "b", "groupId": "alone"},  # its siblings are hidden (mature or samples): a card of its own
        {"id": "c"},
    ]
    singles, families = plan_skin_cards(skins)
    assert sorted(singles) == ["b", "c"]
    assert [m["id"] for m in families["g"]] == ["a1", "a2"]


def test_strip_shows_the_range_of_a_family():
    from generate_share_cards import spread
    assert spread(list(range(41)), 5) == [0, 10, 20, 30, 40]
    assert spread([1, 2, 3], 5) == [1, 2, 3]


@pytest.mark.parametrize("name", [
    "Indigo",
    "Kawapad Starter Pack \u2014 Big Buttons XL + Photo Background (GBA) \u2014 Kawapad-Big Buttons XL",
    "Supercalifragilisticexpialidocious" * 3,
])
def test_skin_name_fits_square_crop(name):
    from generate_share_cards import SAFE_WIDTH, fit_title
    f, lines = fit_title(name)
    assert 1 <= len(lines) <= 2
    assert all(f.getlength(line) <= SAFE_WIDTH for line in lines)


@pytest.mark.parametrize("count, whole", [(1, True), (2, True), (3, False)])
def test_two_previews_stay_inside_square_crop(count, whole):
    """A chat app may crop the card to its centre square. One or two previews are kept
    whole there; three keep the middle one whole and may lose the edges of the others."""
    import generate_share_cards as cards
    from PIL import ImageChops
    previews = [Image.new("RGB", (400, 400), (0, 255, 0))] * count
    bare = cards.render_skin_card("Indigo", "GameCube skin by Someone", [])
    left, _, right, _ = ImageChops.difference(cards.render_skin_card("Indigo", "GameCube skin by Someone", previews), bare).getbbox()
    crop = ((1200 - 630) // 2, (1200 + 630) // 2)
    assert (crop[0] <= left and right <= crop[1]) is whole


def test_line_strip_shows_each_family_by_a_skin_with_a_picture():
    from generate_share_cards import STRIP_TILES, line_strip_members
    families = [[_card_skin(2 * f, groupId=f"g{f}"), _card_skin(2 * f + 1, groupId=f"g{f}")] for f in range(STRIP_TILES)]
    families[1][0]["thumbnailURL"] = "https://example.com/elsewhere.png"  # the family's first skin has no picture of ours
    members = [m for family in families for m in family]
    assert line_strip_members(members) == [families[0][0], families[1][1], *(f[0] for f in families[2:])]
    # With too few families to fill a strip, every pictured skin may be shown.
    assert line_strip_members(members[:6]) == [m for m in members[:6] if m is not families[1][0]]


def test_skin_card_with_every_part_is_valid():
    """Two-line name, credit, variants note and three previews: the fullest card still has room for its tiles."""
    import generate_share_cards as cards
    previews = [Image.open(p) for p in sorted((ROOT / "thumbnails").glob("*.png"))[:3]]
    img = cards.render_skin_card("A Skin Name Long Enough To Need Two Lines On The Card", "Game Boy Advance skin by Someone",
                                 previews, "Includes Jet, Platinum and Spice")
    assert img.size == (1200, 630)
