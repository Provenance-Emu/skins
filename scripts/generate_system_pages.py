#!/usr/bin/env python3
"""
Generate per-system SEO landing pages for the EmuSkins catalog.

Creates static HTML — no runtime JavaScript fetch required:
  docs/systems/{systemCode}.html  — for each system with 3+ skins
  docs/systems/index.html         — directory overview of all systems

All skin cards are baked into the HTML at build time so pages work for
search engines, AI agents, and users with JavaScript disabled.
"""

import json
import os
import re
import sys
from html import escape
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from content_policy import MATURE_CSS, mature_listing_html, report_link_html, split_mature  # noqa: E402
from share_meta import breadcrumb_jsonld, head_meta, system_card  # noqa: E402
import family_cards  # noqa: E402


def slugify(name):
    slug = name.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug[:50]

REPO_ROOT = Path(__file__).parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "catalog.json"
SYSTEMS_DIR = REPO_ROOT / "docs" / "systems"

SYSTEM_LABELS = {
    # Nintendo handheld
    "gb": "Game Boy",
    "gbc": "Game Boy Color",
    "gba": "Game Boy Advance",
    "nds": "Nintendo DS",
    "threeDS": "Nintendo 3DS",
    "virtualBoy": "Virtual Boy",
    "pokemonMini": "Pokémon Mini",
    # Nintendo console
    "nes": "NES",
    "snes": "SNES",
    "n64": "Nintendo 64",
    "gamecube": "GameCube",
    "wii": "Wii",
    # Sega
    "genesis": "Sega Genesis",
    "gamegear": "Game Gear",
    "masterSystem": "Master System",
    "sg1000": "SG-1000",
    "segaCD": "Sega CD",
    "sega32X": "Sega 32X",
    "saturn": "Sega Saturn",
    "dreamcast": "Dreamcast",
    # Sony
    "psx": "PlayStation",
    "psp": "PSP",
    # NEC
    "pce": "PC Engine / TurboGrafx-16",
    "pcecd": "PC Engine CD",
    "sgfx": "PC Engine SuperGrafx",
    "pcfx": "PC-FX",
    # Atari
    "atari2600": "Atari 2600",
    "atari5200": "Atari 5200",
    "atari7800": "Atari 7800",
    "lynx": "Atari Lynx",
    "jaguar": "Atari Jaguar",
    "jaguarcd": "Atari Jaguar CD",
    "amiga": "Amiga",
    "atari8bit": "Atari 8-bit",
    # SNK
    "neogeo": "Neo Geo",
    "ngp": "Neo Geo Pocket",
    "ngpc": "Neo Geo Pocket Color",
    # Bandai
    "wonderswan": "WonderSwan",
    "wonderswancolor": "WonderSwan Color",
    # Other
    "vectrex": "Vectrex",
    "colecovision": "ColecoVision",
    "intellivision": "Intellivision",
    "_3do": "3DO",
    "c64": "Commodore 64",
    "cdi": "Philips CD-i",
    "mame": "MAME",
    "dos": "DOS",
    "doom": "DOOM",
    "msx": "MSX",
    "msx2": "MSX2",
}

DUAL_SCREEN_SYSTEMS = {"nds", "threeDS"}
DUAL_SCREEN_ISSUE = "https://github.com/Provenance-Emu/Provenance/issues/2540"

# Family apps named first for a system, ahead of "other iPhone and iPad emulators".
FAMILY_APPS_BY_SYSTEM = {
    "gamecube": ["iCube", "Provenance"],
    "wii": ["iCube", "Provenance"],
    "dreamcast": ["iFly", "Provenance"],
}


def apps_phrase(system_code):
    apps = FAMILY_APPS_BY_SYSTEM.get(system_code, ["Provenance"])
    return ", ".join(apps) + " and other iPhone and iPad emulators"


def cluster_groups(skins):
    """Collapse entries sharing a `groupId` into (primary, [siblings]) tuples.

    Primary is the lowest-`groupOrder` entry (falling back to insertion order
    when `groupOrder` is missing). Ungrouped skins are returned as
    `(skin, [])`. The output list preserves the input order of the primary
    of each group, so the page's natural sort is unaffected.
    """
    groups: dict[str, list[dict]] = {}
    primaries: list[dict] = []
    seen_groups: set[str] = set()
    for s in skins:
        gid = s.get("groupId")
        if not gid:
            primaries.append(s)
            continue
        groups.setdefault(gid, []).append(s)
        if gid not in seen_groups:
            primaries.append({"_group_placeholder": gid})
            seen_groups.add(gid)

    out: list[tuple[dict, list[dict]]] = []
    for item in primaries:
        gid = item.get("_group_placeholder") if isinstance(item, dict) else None
        if gid:
            members = sorted(
                groups[gid],
                key=lambda s: (
                    s.get("groupOrder") is None,
                    s.get("groupOrder") or 0,
                ),
            )
            out.append((members[0], members[1:]))
        else:
            out.append((item, []))
    return out

# ---------------------------------------------------------------------------
# Shared HTML fragments
# ---------------------------------------------------------------------------

INLINE_CSS = (
    ":root{--retro-pink:#FA3399;--retro-purple:#8000CC;--retro-blue:#00CCF2;"
    "--retro-cyan:#00F2F2;--retro-black:#0D0D1A;--retro-dark:#0D0D33;"
    "--bg:#0B0B18;--surface:#131320;--surface2:#1a1a2e;"
    "--border:rgba(250,51,153,0.18);--border-subtle:rgba(255,255,255,0.06);"
    "--text:#f0eeff;--text-muted:#9090b0;--accent:#FA3399;--accent-hover:#ff55aa;"
    "--accent-dim:rgba(250,51,153,0.12);--accent-glow:rgba(250,51,153,0.35);"
    "--cyan:#00CCF2;--cyan-dim:rgba(0,204,242,0.12);--success:#00F2CC;"
    "--danger:#ff4060;--warning:#FAD633;--radius:10px;--radius-sm:6px;"
    "--font:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;"
    "--gradient-neon:linear-gradient(135deg,#FA3399 0%,#8000CC 100%);"
    "--gradient-cyber:linear-gradient(135deg,#00CCF2 0%,#8000CC 100%)}"
    + MATURE_CSS +
    "*{box-sizing:border-box;margin:0;padding:0}"
    "body{background:var(--bg);color:var(--text);font-family:var(--font);"
    "font-size:15px;line-height:1.6;min-height:100vh}"
    "a{color:var(--accent);text-decoration:none}"
    "a:hover{color:var(--accent-hover);text-decoration:underline}"
    "nav{background:rgba(11,11,24,.92);backdrop-filter:blur(16px);"
    "border-bottom:1px solid var(--border);position:sticky;top:0;z-index:100;padding:0 24px}"
    ".nav-inner{max-width:1200px;margin:0 auto;display:flex;align-items:center;gap:24px;height:56px}"
    ".nav-logo{font-weight:800;font-size:17px;color:var(--text);display:flex;align-items:center;gap:8px}"
    ".nav-logo:hover{color:var(--text);text-decoration:none}"
    ".nav-logo img{display:block;flex:none}.nav-logo b{font-weight:inherit}"
    ".nav-logo span{background:var(--gradient-neon);-webkit-background-clip:text;"
    "-webkit-text-fill-color:transparent;background-clip:text}"
    ".nav-links{display:flex;gap:4px;margin-left:auto}"
    ".nav-links a{color:var(--text-muted);padding:6px 12px;border-radius:var(--radius-sm);"
    "font-size:14px;transition:color .15s,background .15s}"
    ".nav-links a:hover,.nav-links a.active{color:var(--text);background:var(--surface2);text-decoration:none}"
    ".nav-cta{background:var(--gradient-neon)!important;color:#fff!important;font-weight:700;"
    "padding:6px 16px!important;border-radius:var(--radius-sm);box-shadow:0 0 16px var(--accent-glow)}"
    ".nav-cta:hover{filter:brightness(1.15);text-decoration:none!important}"
    "@media(max-width:760px){nav{padding:0 16px}.nav-inner{gap:12px}"
    ".nav-links{min-width:0;overflow-x:auto;scrollbar-width:none}"
    ".nav-links::-webkit-scrollbar{display:none}.nav-links a{flex:none}}"
    ".hero{text-align:center;padding:64px 24px 48px;position:relative;overflow:hidden;"
    "background:linear-gradient(rgba(250,51,153,.03) 1px,transparent 1px),"
    "linear-gradient(90deg,rgba(250,51,153,.03) 1px,transparent 1px),"
    "radial-gradient(ellipse at 50% 0%,rgba(128,0,204,.18) 0%,transparent 65%),"
    "radial-gradient(ellipse at 50% 100%,rgba(0,204,242,.1) 0%,transparent 60%),"
    "var(--bg);background-size:40px 40px,40px 40px,100% 100%,100% 100%,100% 100%}"
    ".hero::before{content:'';position:absolute;inset:0;"
    "background:repeating-linear-gradient(0deg,transparent,transparent 2px,"
    "rgba(0,0,0,.08) 2px,rgba(0,0,0,.08) 4px);pointer-events:none}"
    ".hero h1{font-size:clamp(28px,5vw,52px);font-weight:900;letter-spacing:-1px;"
    "margin-bottom:12px;background:var(--gradient-neon);-webkit-background-clip:text;"
    "-webkit-text-fill-color:transparent;background-clip:text}"
    ".hero p{color:var(--text-muted);font-size:17px;max-width:560px;margin:0 auto 28px}"
    ".hero-count-detail{opacity:.7;font-size:.85em}"
    ".hero-actions{display:flex;gap:12px;justify-content:center;flex-wrap:wrap}"
    ".btn{display:inline-flex;align-items:center;gap:6px;padding:10px 20px;"
    "border-radius:var(--radius-sm);font-size:14px;font-weight:700;cursor:pointer;"
    "border:none;transition:all .15s;text-decoration:none!important}"
    ".btn-primary{background:var(--gradient-neon);color:#fff;box-shadow:0 0 20px var(--accent-glow)}"
    ".btn-primary:hover{filter:brightness(1.15);box-shadow:0 0 28px var(--accent-glow);color:#fff}"
    ".btn-outline{background:transparent;color:var(--cyan);border:1px solid var(--cyan)}"
    ".btn-outline:hover{background:var(--cyan-dim);border-color:var(--cyan);color:var(--cyan)}"
    ".btn-sm{padding:6px 12px;font-size:13px}"
    ".btn-success{background:var(--success);color:#0D0D1A;font-weight:800}"
    ".btn-success:hover{filter:brightness(1.1);color:#0D0D1A}"
    ".grid-wrap{max-width:1200px;margin:20px auto;padding:0 24px 48px}"
    ".skin-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}"
    ".skin-card{background:var(--surface);border:1px solid var(--border-subtle);"
    "border-radius:var(--radius);overflow:hidden;transition:transform .15s,border-color .15s,"
    "box-shadow .15s;display:flex;flex-direction:column}"
    ".skin-card:hover{transform:translateY(-3px);border-color:var(--accent);"
    "box-shadow:0 8px 32px var(--accent-glow),0 0 0 1px var(--accent)}"
    ".card-thumb{aspect-ratio:16/10;background:var(--surface2);"
    "background-image:linear-gradient(rgba(250,51,153,.04) 1px,transparent 1px),"
    "linear-gradient(90deg,rgba(250,51,153,.04) 1px,transparent 1px);"
    "background-size:20px 20px;display:flex;align-items:center;justify-content:center;"
    "overflow:hidden;position:relative}"
    ".card-thumb img{width:100%;height:100%;object-fit:cover}"
    ".card-thumb .no-thumb{font-size:40px;opacity:.15}"
    ".variant-badge{position:absolute;top:8px;right:8px;background:rgba(11,11,24,.82);"
    "color:var(--cyan);border:1px solid rgba(0,204,242,.4);border-radius:999px;"
    "padding:3px 9px;font-size:11px;font-weight:700;letter-spacing:.02em;"
    "backdrop-filter:blur(4px);text-shadow:0 0 6px rgba(0,204,242,.4)}"
    ".modal-variants{background:var(--surface2);border-radius:var(--radius-sm);"
    "padding:12px 14px;display:flex;flex-direction:column;gap:6px}"
    ".modal-variants-title{font-size:13px;font-weight:700;color:var(--text-muted);"
    "text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}"
    ".variant-row{display:flex;align-items:center;gap:8px;padding:6px 8px;"
    "background:var(--surface);border:1px solid var(--border-subtle);border-radius:var(--radius-sm);"
    "font-size:13px;transition:border-color .15s,background .15s}"
    ".variant-row:hover{border-color:var(--accent);background:var(--accent-dim)}"
    ".variant-row-name{flex:1;color:var(--text);font-weight:600}"
    ".variant-row-current{color:var(--text-muted);font-size:11px;text-transform:uppercase;"
    "letter-spacing:.04em}"
    ".variant-row .btn{padding:4px 10px;font-size:12px;flex:0 0 auto}"
    ".card-body{padding:12px;flex:1;display:flex;flex-direction:column;gap:6px}"
    ".card-name{font-weight:700;font-size:14px;line-height:1.3}"
    ".card-author{font-size:12px;color:var(--text-muted)}"
    ".card-tags{display:flex;gap:4px;flex-wrap:wrap;margin-top:2px}"
    ".tag{font-size:11px;padding:2px 7px;border-radius:4px;background:var(--surface2);"
    "color:var(--text-muted);border:1px solid var(--border-subtle)}"
    ".card-footer{padding:0 12px 12px}"
    ".card-footer .btn{width:100%;justify-content:center}"
    ".dl-count{font-size:11px;color:var(--text-muted);margin-top:4px;text-align:center}"
    ".dual-screen-warning{padding:10px 16px;background:rgba(250,214,51,.07);"
    "border:1px solid rgba(250,214,51,.3);border-radius:var(--radius-sm);"
    "font-size:13px;color:var(--warning);line-height:1.5;"
    "max-width:1200px;margin:16px auto 0;padding-left:24px;padding-right:24px}"
    ".dual-screen-warning a{color:var(--warning);text-decoration:underline}"
    "footer{border-top:1px solid var(--border-subtle);padding:32px 24px;"
    "text-align:center;color:var(--text-muted);font-size:13px}"
    "footer a{color:var(--text-muted)}"
    "footer a:hover{color:var(--accent)}"
    "::-webkit-scrollbar{width:6px}::-webkit-scrollbar-track{background:var(--bg)}"
    "::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}"
    "::-webkit-scrollbar-thumb:hover{background:var(--accent)}"
    "@media(max-width:600px){.nav-logo{font-size:15px}}"
    ".systems-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}"
    ".system-card{background:var(--surface);border:1px solid var(--border-subtle);"
    "border-radius:var(--radius);overflow:hidden;transition:transform .15s,border-color .15s,"
    "box-shadow .15s;text-decoration:none!important;display:flex;flex-direction:column}"
    ".system-card:hover{transform:translateY(-3px);border-color:var(--accent);"
    "box-shadow:0 8px 32px var(--accent-glow),0 0 0 1px var(--accent)}"
    ".system-card-thumb{aspect-ratio:16/9;background:var(--surface2);"
    "background-image:linear-gradient(rgba(250,51,153,.04) 1px,transparent 1px),"
    "linear-gradient(90deg,rgba(250,51,153,.04) 1px,transparent 1px);"
    "background-size:20px 20px;overflow:hidden;display:flex;align-items:center;justify-content:center}"
    ".system-card-thumb img{width:100%;height:100%;object-fit:cover}"
    ".system-card-thumb .no-thumb{font-size:36px;opacity:.15}"
    ".system-card-body{padding:14px;flex:1}"
    ".system-card-name{font-weight:800;font-size:15px;margin-bottom:4px;color:var(--text)}"
    ".system-card-count{font-size:12px;color:var(--text-muted)}"
    ".system-card-count span{background:var(--gradient-neon);-webkit-background-clip:text;"
    "-webkit-text-fill-color:transparent;background-clip:text;font-weight:800}"
    ".skin-card{cursor:pointer}"
    ".modal-overlay{position:fixed;inset:0;background:rgba(7,7,18,.85);backdrop-filter:blur(8px);"
    "z-index:1000;display:none;align-items:center;justify-content:center;padding:20px}"
    ".modal-overlay.open{display:flex;animation:modalFadeIn .18s ease}"
    "@keyframes modalFadeIn{from{opacity:0}to{opacity:1}}"
    ".modal-card{background:var(--surface);border:1px solid var(--border);border-radius:14px;"
    "max-width:780px;width:100%;max-height:90vh;overflow-y:auto;position:relative;"
    "box-shadow:0 24px 80px rgba(0,0,0,.7),0 0 0 1px rgba(250,51,153,.15);"
    "animation:modalSlideIn .2s cubic-bezier(.34,1.56,.64,1)}"
    "@keyframes modalSlideIn{from{transform:scale(.94) translateY(12px);opacity:0}to{transform:scale(1) translateY(0);opacity:1}}"
    ".modal-close{position:absolute;top:14px;right:14px;background:var(--surface2);"
    "border:1px solid var(--border-subtle);color:var(--text-muted);width:32px;height:32px;"
    "border-radius:50%;font-size:14px;cursor:pointer;display:flex;align-items:center;"
    "justify-content:center;transition:all .15s;z-index:2}"
    ".modal-close:hover{background:var(--accent-dim);color:var(--accent);border-color:var(--accent)}"
    ".modal-nav{position:absolute;top:50%;transform:translateY(-50%);"
    "background:rgba(11,11,24,.7);border:1px solid var(--border-subtle);color:var(--text-muted);"
    "width:36px;height:60px;font-size:22px;cursor:pointer;display:flex;align-items:center;"
    "justify-content:center;transition:all .15s;z-index:2}"
    ".modal-prev{left:0;border-radius:0 8px 8px 0}.modal-next{right:0;border-radius:8px 0 0 8px}"
    ".modal-nav:hover{background:var(--accent-dim);color:var(--accent);border-color:var(--accent)}"
    ".modal-body{display:grid;grid-template-columns:1fr 1fr;gap:0}"
    ".modal-thumb{aspect-ratio:4/3;background:var(--surface2);"
    "background-image:linear-gradient(rgba(250,51,153,.04) 1px,transparent 1px),"
    "linear-gradient(90deg,rgba(250,51,153,.04) 1px,transparent 1px);"
    "background-size:20px 20px;display:flex;align-items:center;justify-content:center;"
    "overflow:hidden;border-radius:14px 0 0 14px}"
    ".modal-thumb img{width:100%;height:100%;object-fit:contain}"
    ".modal-no-thumb{font-size:64px;opacity:.15}"
    ".modal-info{padding:28px 36px 28px 28px;display:flex;flex-direction:column;gap:12px}"
    ".modal-title{font-size:20px;font-weight:800;line-height:1.2;margin:0}"
    ".modal-author{color:var(--text-muted);font-size:14px}"
    ".modal-author a{color:var(--text-muted);text-decoration:underline dotted;text-underline-offset:2px}"
    ".modal-author a:hover{color:var(--accent)}"
    ".modal-systems{display:flex;gap:6px;flex-wrap:wrap}"
    ".modal-tags{display:flex;gap:4px;flex-wrap:wrap}"
    ".modal-tags .tag{text-decoration:none}"
    ".modal-tags a.tag{cursor:pointer}"
    ".modal-tags a.tag:hover{border-color:var(--accent);color:var(--accent)}"
    ".modal-meta{background:var(--surface2);border-radius:var(--radius-sm);padding:12px 14px;"
    "display:flex;flex-direction:column;gap:6px}"
    ".modal-meta-row{display:flex;justify-content:space-between;font-size:13px;gap:8px}"
    ".modal-meta-row span{color:var(--text-muted)}"
    ".modal-meta-row strong{color:var(--text);text-align:right}"
    ".modal-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}"
    ".modal-actions .btn{flex:1;justify-content:center;min-width:120px}"
    ".modal-hint{font-size:12px;color:var(--text-muted);padding:8px 10px;"
    "background:rgba(0,204,242,.05);border:1px solid rgba(0,204,242,.15);"
    "border-radius:var(--radius-sm);line-height:1.5}"
    ".modal-counter{text-align:center;padding:10px;font-size:12px;"
    "color:var(--text-muted);border-top:1px solid var(--border-subtle)}"
    ".img-gallery{position:relative;display:flex;flex-direction:column;gap:0}"
    ".img-gallery-main{position:relative}"
    ".img-dots{display:flex;gap:5px;justify-content:center;padding:6px 0;position:absolute;"
    "bottom:6px;left:0;right:0}"
    ".img-dot{width:6px;height:6px;border-radius:50%;background:rgba(255,255,255,.3);"
    "cursor:pointer;transition:background .15s;border:none;padding:0}"
    ".img-dot.active{background:var(--accent)}"
    ".img-arrow{position:absolute;top:50%;transform:translateY(-50%);"
    "background:rgba(11,11,24,.6);border:1px solid rgba(255,255,255,.1);color:rgba(255,255,255,.7);"
    "width:28px;height:28px;border-radius:50%;font-size:14px;cursor:pointer;display:flex;"
    "align-items:center;justify-content:center;z-index:3;transition:all .15s}"
    ".img-arrow:hover{background:var(--accent-dim);border-color:var(--accent);color:var(--accent)}"
    ".img-arrow-prev{left:6px}.img-arrow-next{right:6px}"
    ".dual-screen-warning{padding:10px 12px;background:rgba(250,214,51,.07);"
    "border:1px solid rgba(250,214,51,.3);border-radius:var(--radius-sm);"
    "font-size:12px;color:var(--warning);line-height:1.5}"
    ".dual-screen-warning a{color:var(--warning);text-decoration:underline}"
    "@media(max-width:620px){"
    ".modal-body{grid-template-columns:1fr}"
    ".modal-thumb{border-radius:14px 14px 0 0;aspect-ratio:16/9}"
    ".modal-info{padding:20px}"
    ".modal-nav{display:none}}"
)

# Small JS snippet — purely progressive enhancement for iOS install button.
# Pages are fully usable (all links work) without JS.
INSTALL_JS = (
    "<script>\n"
    "(function(){\n"
    "  var isIOS=/iPhone|iPad|iPod/.test(navigator.userAgent)&&!window.MSStream;\n"
    "  var isInApp=isIOS&&!/Safari\\//.test(navigator.userAgent);\n"
    "  if(!isIOS)return;\n"
    "  document.querySelectorAll('.btn-download').forEach(function(a){\n"
    "    a.textContent=isInApp?'\\u{1F4F2} Install Skin':'\\u{1F4F2} Install';\n"
    "    a.removeAttribute('download');\n"
    "  });\n"
    "})();\n"
    "</script>"
)

NAV = """\
<nav>
  <div class="nav-inner">
    <a href="../index.html" class="nav-logo" title="EmuSkins home"><img src="../logo.svg" alt="" width="28" height="28"><b>Emu<span>Skins</span></b></a>
    <div class="nav-links">
      <a href="../index.html">Browse</a>
      <a href="index.html" class="active">Systems</a>
      <a href="../authors/index.html">Authors</a>
      <a href="../submit.html">Submit</a>
      <a href="../format/">Create</a>
      <a href="../blog/">Blog</a>
      <a href="https://wiki.provenance-emu.com/info/skins-guide" target="_blank">Docs</a>
      <a href="https://github.com/Provenance-Emu/skins" target="_blank" class="nav-cta">GitHub</a>
    </div>
  </div>
</nav>"""

INDEX_NAV = NAV.replace('href="index.html" class="active"', 'href="index.html" class="active"')

FOOTER = """\
<footer>
  <p>
    <a href="https://provenance-emu.com" target="_blank">Provenance</a> \xb7
    <a href="https://icube-emu.com" target="_blank">iCube</a> \xb7
    <a href="https://ifly-emu.com" target="_blank">iFly</a> \xb7
    <a href="../submit.html">Submit a Skin</a> \xb7
    <a href="https://github.com/Provenance-Emu/skins" target="_blank">GitHub</a> \xb7
    <a href="https://github.com/Provenance-Emu/skins#remove-your-skins" target="_blank">Remove your skins</a> \xb7
    <a href="https://discord.gg/provenance" target="_blank">Discord</a> \xb7
    <a href="https://wiki.provenance-emu.com" target="_blank">Wiki</a>
  </p>
  <p style="margin-top:8px;font-size:12px">EmuSkins is run by the team behind Provenance, iCube and iFly. Skins are made by their authors. Not affiliated with Delta, Manic EMU or DeltaStyles.</p>
</footer>"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def prefer_own_thumbnail(skins):
    """Return a thumbnail URL, preferring skins-repo thumbnails (most reliable)."""
    own = next(
        (s["thumbnailURL"] for s in skins
         if s.get("thumbnailURL") and "Provenance-Emu/skins" in s["thumbnailURL"]),
        None,
    )
    if own:
        return own
    return next((s["thumbnailURL"] for s in skins if s.get("thumbnailURL")), "")


def build_card(skin, idx=None, siblings=()):
    sibling_count = len(siblings)
    raw_name = family_cards.family_name(skin) if siblings else (skin.get("name") or "Unnamed Skin")
    name = escape(raw_name)
    author = escape(skin.get("author") or "")
    thumb_url = skin.get("thumbnailURL") or ""
    download_url = escape(skin.get("downloadURL") or "#")
    tags = (skin.get("tags") or [])[:3]
    dl_count = skin.get("downloadCount") or 0

    # Use onerror to hide broken images (hide, not replace inline HTML — no quoting issues)
    if thumb_url:
        thumb_html = (
            f'<img src="{escape(thumb_url)}" alt="{name}" loading="lazy" '
            'onerror="this.style.display=\'none\'">'
        )
    else:
        thumb_html = '<span class="no-thumb">\U0001f3ae</span>'

    thumb_html += family_cards.badge_html(skin, sibling_count)
    all_btn = family_cards.download_all_button(skin, siblings)

    tags_html = "".join(f'<span class="tag">{escape(t)}</span>' for t in tags)
    # downloadCount is how often the thumbnail was fetched, so it is shown as views.
    dl_html = f'<div class="dl-count">{dl_count:,} views</div>' if dl_count else ""

    idx_attr = f' data-idx="{idx}"' if idx is not None else ""
    return (
        f'<article class="skin-card" itemscope itemtype="https://schema.org/SoftwareApplication"{idx_attr}>\n'
        f'  <div class="card-thumb">{thumb_html}</div>\n'
        f'  <div class="card-body">\n'
        f'    <div class="card-name" itemprop="name">{name}</div>\n'
        + (f'    <div class="card-author" itemprop="author">{author}</div>\n' if author else "")
        + (f'    <div class="card-tags">{tags_html}</div>\n' if tags_html else "")
        + family_cards.body_html(skin, siblings)
        + f'  </div>\n'
        f'  <div class="card-footer">\n'
        + (f'    {all_btn}\n' if all_btn else
           f'    <a href="{download_url}" class="btn btn-success btn-sm btn-download" '
           f'download itemprop="downloadUrl" onclick="event.stopPropagation()">\u2b07 Download</a>\n')
        + (f'    {dl_html}\n' if dl_html else "")
        + f'    {report_link_html(skin)}\n'
        + f'  </div>\n'
        f'</article>'
    )


def build_jsonld_system(system_code, system_name, skins):
    items = []
    for i, skin in enumerate(skins[:20]):
        items.append({
            "@type": "ListItem",
            "position": i + 1,
            "item": {
                "@type": "SoftwareApplication",
                "name": skin.get("name") or "Unnamed",
                "author": {"@type": "Person", "name": skin.get("author") or "Unknown"},
                "applicationCategory": "GameApplication",
                "operatingSystem": "iOS, iPadOS, macOS, tvOS",
                "downloadUrl": skin.get("downloadURL") or "",
                "image": skin.get("thumbnailURL") or "",
                "isAccessibleForFree": True,
            },
        })
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{system_name} Skins on EmuSkins",
        "description": (
            f"Browse {len(skins)} free community-made {system_name} controller skins "
            f"for {apps_phrase(system_code)}."
        ),
        "url": f"https://emuskins.com/systems/{system_code}.html",
        "numberOfItems": len(skins),
        "itemListElement": items,
    }


MODAL_HTML = (
    '<div id="skin-modal" class="modal-overlay" role="dialog" aria-modal="true" aria-label="Skin detail">\n'
    '  <div id="modal-content" class="modal-card"></div>\n'
    '</div>'
)

MODAL_JS = """\
<script>
(function(){
  var skins = window.SKINS_DATA || [];
  var cur = -1;

  function esc(s){
    return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  function slugify(n){
    return n.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,50);
  }

  var isIOS=/iPhone|iPad|iPod/.test(navigator.userAgent)&&!window.MSStream;
  var isInApp=isIOS&&!/Safari\\//.test(navigator.userAgent);

  // Make cards clickable
  document.querySelectorAll('.skin-card[data-idx]').forEach(function(card){
    card.addEventListener('click',function(){ openCard(parseInt(card.dataset.idx,10)); });
  });

  // iOS download button label swap
  document.querySelectorAll('.btn-download').forEach(function(a){
    if(!isIOS) return;
    a.textContent=isInApp?'\\u{1F4F2} Install Skin':'\\u{1F4F2} Install';
    a.removeAttribute('download');
  });

  function openCard(idx){
    cur=idx;
    render(skins[idx]);
    var m=document.getElementById('skin-modal');
    m.classList.add('open');
    document.body.style.overflow='hidden';
    m.focus();
  }

  function closeCard(){
    document.getElementById('skin-modal').classList.remove('open');
    document.body.style.overflow='';
    cur=-1;
  }

  function navigate(dir){
    var next=cur+dir;
    if(next<0||next>=skins.length) return;
    cur=next;
    render(skins[cur]);
  }

  var imgIdx=0;

  function buildGallery(skin,name){
    var images=[];
    if(skin.thumb) images.push(skin.thumb);
    (skin.screenshots||[]).forEach(function(u){if(u&&u!==skin.thumb)images.push(u);});
    if(!images.length) return '<div class="modal-no-thumb">\\u{1F3AE}</div>';
    if(images.length===1){
      return '<img id="gallery-img" src="'+esc(images[0])+'" alt="'+name+'" onerror="this.remove()">';
    }
    imgIdx=0;
    var dots=images.map(function(_,i){
      return '<button class="img-dot'+(i===0?' active':'')+'" onclick="setGalleryImg('+i+')" aria-label="Image '+(i+1)+'"></button>';
    }).join('');
    return '<div class="img-gallery-main">'
      +'<img id="gallery-img" src="'+esc(images[0])+'" alt="'+name+'" onerror="this.remove()">'
      +'<button class="img-arrow img-arrow-prev" onclick="stepGallery(-1,'+images.length+')" aria-label="Previous image">\\u2039</button>'
      +'<button class="img-arrow img-arrow-next" onclick="stepGallery(1,'+images.length+')" aria-label="Next image">\\u203A</button>'
      +'<div class="img-dots">'+dots+'</div>'
      +'</div>';
  }

  window.setGalleryImg=function(i){
    var skin=skins[cur];
    if(!skin) return;
    var images=[];
    if(skin.thumb) images.push(skin.thumb);
    (skin.screenshots||[]).forEach(function(u){if(u&&u!==skin.thumb)images.push(u);});
    if(i<0||i>=images.length) return;
    imgIdx=i;
    var el=document.getElementById('gallery-img');
    if(el) el.src=esc(images[i]);
    document.querySelectorAll('.img-dot').forEach(function(d,j){
      d.classList.toggle('active',j===i);
    });
  };

  window.stepGallery=function(dir,total){
    setGalleryImg((imgIdx+dir+total)%total);
  };

  function render(skin){
    if(!skin) return;
    // Prefer the umbrella name when this card opens onto a bundle of variants.
    var name=esc((skin.members && skin.groupName) || skin.name||'Unnamed Skin');
    var url=skin.download||'#';
    var ext=(url.split('.').pop()||'').toLowerCase();
    var installApps=ext==='manicskin'?'Provenance or Manic EMU':'Provenance, Delta or Manic EMU';

    var thumb=buildGallery(skin,name);

    var systems=(skin.systems||[]).map(function(s){
      return '<span class="system-badge">'+esc(skin.sysLabels&&skin.sysLabels[s]||s)+'</span>';
    }).join(' ');

    var tags=(skin.tags||[]).map(function(t){
      return '<a class="tag" href="../index.html?q='+encodeURIComponent(t)+'" onclick="event.stopPropagation()">'+esc(t)+'</a>';
    }).join(' ');

    var authorHtml='';
    if(skin.author){
      var slug=slugify(skin.author);
      authorHtml='by <a href="../authors/'+esc(slug)+'.html" onclick="event.stopPropagation()">'+esc(skin.author)+'</a>';
    }

    var meta='';
    if(skin.version) meta+='<div class="modal-meta-row"><span>Version</span><strong>'+esc(skin.version)+'</strong></div>';
    if(skin.lastUpdated){
      var d=new Date(skin.lastUpdated).toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric'});
      meta+='<div class="modal-meta-row"><span>Updated</span><strong>'+d+'</strong></div>';
    }
    if(skin.fileSize){
      var kb=Math.round(skin.fileSize/1024);
      meta+='<div class="modal-meta-row"><span>Size</span><strong>'+(kb>1024?(kb/1024).toFixed(1)+'MB':kb+'KB')+'</strong></div>';
    }
    if(skin.downloadCount) meta+='<div class="modal-meta-row"><span>Views</span><strong>'+skin.downloadCount.toLocaleString()+'</strong></div>';

    var installBtn=isInApp
      ? '<a href="'+esc(url)+'" class="btn btn-primary">\\u{1F4F2} Install Skin</a>'
      : isIOS
        ? '<a href="'+esc(url)+'" class="btn btn-primary">\\u{1F4F2} Install</a>'
        : '<a href="'+esc(url)+'" class="btn btn-primary" download>\\u{2B07} Download .'+esc(ext)+'</a>';

    var hint=isInApp
      ? 'Tap <strong>Install Skin</strong> to add it to this app\\'s skin library.'
      : isIOS
        ? 'Tap <strong>Install</strong> and iOS opens the skin in '+installApps+'. iCube and iFly install skins from their in-app catalog.'
        : 'On iPhone or iPad, open this page in Safari and tap the download link to install it in '+installApps+'. iCube and iFly install skins from their in-app catalog.';

    var dualWarn=skin.isDual
      ? '<div class="dual-screen-warning">\\u26A0\\uFE0F <strong>Dual-screen layouts aren\\'t active in Provenance yet.</strong> DS and 3DS dual-screen support is in development there. <a href="https://github.com/Provenance-Emu/Provenance/issues/2540" target="_blank" rel="noopener">Track progress \\u2192</a></div>'
      : '';

    var variantsHtml='';
    if(skin.members && skin.members.length>1){
      var rows=skin.members.map(function(v){
        var dlExt=(v.download.split('.').pop()||'').toLowerCase();
        var btn=isInApp
          ? '<a class="btn btn-success btn-sm" href="'+esc(v.download)+'">\\u{1F4F2} Install</a>'
          : isIOS
            ? '<a class="btn btn-success btn-sm" href="'+esc(v.download)+'">\\u{1F4F2} Open</a>'
            : '<a class="btn btn-success btn-sm" href="'+esc(v.download)+'" download>\\u2B07 .'+esc(dlExt)+'</a>';
        return '<div class="variant-row">'
          +'<span class="variant-row-name">'+esc(v.label||'Variant')+'</span>'
          +(v.primary?'<span class="variant-row-current">Primary</span>':'')
          +btn
          +'</div>';
      }).join('');
      var allUrls=JSON.stringify(skin.members.map(function(v){return v.download;}));
      variantsHtml='<div class="modal-variants">'
        +'<div class="modal-variants-title">'+skin.members.length+' variants in this bundle</div>'
        +rows
        +(isIOS?'':'<button type="button" class="btn btn-outline btn-sm" data-download-all="'+esc(allUrls)+'">\\u2B07 Download all ('+skin.members.length+')</button>')
        +'</div>';
    } else if(skin.includes && skin.includes.length){
      variantsHtml='<div class="modal-variants">'
        +'<div class="modal-variants-title">Includes '+skin.includes.length+' variant'+(skin.includes.length===1?'':'s')+'</div>'
        +'<div>'+esc(skin.includes.join(', '))+'</div>'
        +'</div>';
    }

    document.getElementById('modal-content').innerHTML=
      '<button class="modal-nav modal-prev" onclick="navigate(-1)" aria-label="Previous">\\u2039</button>'
      +'<button class="modal-nav modal-next" onclick="navigate(1)" aria-label="Next">\\u203A</button>'
      +'<button class="modal-close" onclick="closeCard()" aria-label="Close">\\u2715</button>'
      +'<div class="modal-body">'
        +'<div class="modal-thumb">'+thumb+'</div>'
        +'<div class="modal-info">'
          +'<h2 class="modal-title">'+name+'</h2>'
          +(authorHtml?'<div class="modal-author">'+authorHtml+'</div>':'')
          +(systems?'<div class="modal-systems">'+systems+'</div>':'')
          +(tags?'<div class="modal-tags">'+tags+'</div>':'')
          +(meta?'<div class="modal-meta">'+meta+'</div>':'')
          +dualWarn
          +'<div class="modal-actions">'+installBtn+'</div>'
          +variantsHtml
          +'<p class="modal-hint">'+hint+'</p>'
        +'</div>'
      +'</div>'
      +'<div class="modal-counter">'+(cur+1)+' / '+skins.length+'</div>';
  }

  // Expose for onclick in HTML
  window.closeCard=closeCard;
  window.navigate=navigate;

  // Close on overlay click
  document.getElementById('skin-modal').addEventListener('click',function(e){
    if(e.target===this) closeCard();
  });

  // Keyboard navigation
  document.addEventListener('keydown',function(e){
    if(!document.getElementById('skin-modal').classList.contains('open')) return;
    if(e.key==='Escape') closeCard();
    if(e.key==='ArrowLeft') navigate(-1);
    if(e.key==='ArrowRight') navigate(1);
  });
})();
</script>"""

DUAL_SCREEN_SYSTEMS_SET = {"nds", "threeDS"}


def build_skins_data_script(clustered, system_code):
    """Emit a <script> block with SKINS_DATA array for the modal JS.

    `clustered` is the (primary, siblings) tuple list from cluster_groups().
    Primaries with siblings get a `members` array so the modal can list every
    variant (including the primary itself) with its own download link.
    """
    data = []
    for i, (skin, siblings) in enumerate(clustered):
        sys_codes = skin.get("systems") or []
        sys_labels = {s: SYSTEM_LABELS.get(s, s) for s in sys_codes}
        shots = [u for u in (skin.get("screenshotURLs") or []) if u]

        entry = {
            "idx": i,
            "name": skin.get("name") or "",
            "author": skin.get("author") or "",
            "thumb": skin.get("thumbnailURL") or "",
            "screenshots": shots,
            "download": skin.get("downloadURL") or "",
            "version": skin.get("version") or "",
            "tags": (skin.get("tags") or [])[:8],
            "systems": sys_codes,
            "sysLabels": sys_labels,
            "fileSize": skin.get("fileSize") or 0,
            "downloadCount": skin.get("downloadCount") or 0,
            "lastUpdated": skin.get("lastUpdated") or "",
            "source": skin.get("source") or "",
            "isDual": any(s in DUAL_SCREEN_SYSTEMS_SET for s in sys_codes),
        }
        if siblings:
            entry["groupName"] = family_cards.family_name(skin)
            members = [skin] + list(siblings)
            entry["members"] = [
                {
                    "label": family_cards.variant_label(m),
                    "download": m.get("downloadURL") or "",
                    "thumb": m.get("thumbnailURL") or "",
                    "primary": j == 0,
                }
                for j, m in enumerate(members)
            ]
        else:
            includes = family_cards.inner_variant_labels(skin)
            if includes:
                entry["includes"] = includes
        data.append(entry)
    return (
        "<script>\n"
        f"window.SKINS_DATA = {json.dumps(data, ensure_ascii=False)};\n"
        "</script>"
    )


# ---------------------------------------------------------------------------
# Page generators
# ---------------------------------------------------------------------------

def generate_system_page(system_code, system_name, skins, mature_count=0, lines=()):
    """`skins` are the visible ones; `mature_count` is how many mature skins the page
    leaves out (docs/js/mature.js lists them for viewers who opt in)."""
    count = len(skins)
    is_dual = system_code in DUAL_SCREEN_SYSTEMS
    apps = apps_phrase(system_code)

    # A line is one card that links to its page; only the other cards open the modal,
    # so only they get an index into SKINS_DATA.
    items = family_cards.split_lines(cluster_groups(skins), lines)
    clustered = [item for item in items if not family_cards.is_line_item(item)]
    primaries = [primary for primary, _ in clustered]
    indexes = iter(range(len(clustered)))
    cards_html = "\n".join(
        family_cards.line_card_html(item[1], item[2], "../") if family_cards.is_line_item(item)
        else build_card(item[0], next(indexes), item[1])
        for item in items
    )

    dual_warning = ""
    if is_dual:
        dual_warning = (
            '<div class="dual-screen-warning">'
            f'<strong>\u26a0\ufe0f Dual-screen layout not yet active in Provenance.</strong> '
            f'{system_name} dual-screen skin support is in development. '
            f'<a href="{DUAL_SCREEN_ISSUE}" target="_blank" rel="noopener">Track progress \u2192</a>'
            '</div>'
        )

    jsonld = json.dumps(
        build_jsonld_system(system_code, system_name, primaries),
        ensure_ascii=False,
    )

    suffix = "s" if count != 1 else ""
    bundle_count = sum(1 for _, siblings in clustered if siblings)
    card_count = len(clustered)
    if bundle_count:
        hero_count_html = (
            f'{card_count} bundle{"s" if card_count != 1 else ""} '
            f'<span class="hero-count-detail">/ {count} skin{suffix}</span>'
        )
    else:
        hero_count_html = f'{count} community-created skin{suffix}'
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        + head_meta(
            title=f"{system_name} Skins — {count} Free Download{suffix} | EmuSkins",
            description=(f"Download {count} free {system_name} controller skins for {apps}. "
                         "Community-made designs for iPhone and iPad."),
            path=f"systems/{system_code}.html",
            image=system_card(system_code),
            image_alt=(f"EmuSkins card: {system_name} Skins, {apps}, "
                       f"with previews of popular {system_name} skins"),
        )
        + breadcrumb_jsonld([("EmuSkins", ""), ("Systems", "systems/"), (system_name, f"systems/{system_code}.html")])
        + '  <meta name="apple-itunes-app" content="app-id=1596862805">\n'
        '  <link rel="icon" href="../logo.svg" type="image/svg+xml">\n'
        '  <link rel="apple-touch-icon" href="../apple-touch-icon.png">\n'
        f'  <script type="application/ld+json">{jsonld}</script>\n'
        f'  <style>{INLINE_CSS}{family_cards.FAMILY_CSS}{family_cards.LINE_CARD_CSS}</style>\n'
        "</head>\n"
        "<body>\n\n"
        f"{NAV}\n\n"
        '<div class="hero">\n'
        f'  <h1>{system_name} Skins</h1>\n'
        f'  <p>{hero_count_html} for {apps}</p>\n'
        '  <div class="hero-actions">\n'
        '    <a href="../submit.html" class="btn btn-primary">\u2795 Submit Your Skin</a>\n'
        '    <a href="index.html" class="btn btn-outline">\u2190 All Systems</a>\n'
        '  </div>\n'
        '</div>\n\n'
        + (dual_warning + "\n\n" if dual_warning else "")
        + '<div class="grid-wrap">\n'
        '  <div class="skin-grid" itemscope itemtype="https://schema.org/ItemList">\n'
        + cards_html + "\n"
        + '  </div>\n'
        '</div>\n\n'
        + mature_listing_html("system", system_code, mature_count)
        + FOOTER + "\n\n"
        + MODAL_HTML + "\n\n"
        + build_skins_data_script(clustered, system_code) + "\n"
        + MODAL_JS + "\n"
        + family_cards.DOWNLOAD_ALL_JS + "\n"
        + ('<script src="../js/mature.js" defer></script>\n' if mature_count else "")
        + "</body>\n</html>\n"
    )


def generate_systems_index(systems_data):
    total_skins = sum(item["count"] for item in systems_data)
    total_systems = len(systems_data)

    cards_html = ""
    for item in sorted(systems_data, key=lambda x: x["label"]):
        code = item["code"]
        label = escape(item["label"])
        count = item["count"]
        thumb = item.get("thumbnail", "")
        is_dual = code in DUAL_SCREEN_SYSTEMS

        if thumb:
            thumb_html = (
                f'<img src="{escape(thumb)}" alt="{label}" loading="lazy" '
                'onerror="this.style.display=\'none\'">'
            )
        else:
            thumb_html = '<span class="no-thumb">\U0001f3ae</span>'

        dual_badge = (
            ' <span style="font-size:10px;color:var(--warning);font-weight:800" '
            'title="Dual-screen layouts are not active in Provenance yet">DUAL SCREEN</span>'
            if is_dual else ""
        )
        suffix = "s" if count != 1 else ""

        cards_html += (
            f'  <a href="{code}.html" class="system-card">\n'
            f'    <div class="system-card-thumb">{thumb_html}</div>\n'
            f'    <div class="system-card-body">\n'
            f'      <div class="system-card-name">{label}{dual_badge}</div>\n'
            f'      <div class="system-card-count"><span>{count}</span> skin{suffix}</div>\n'
            f'    </div>\n'
            f'  </a>\n'
        )

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "EmuSkins — Browse by System",
        "description": (
            f"Browse {total_systems} emulated systems with {total_skins} "
            f"community-made controller skins for Provenance, iCube, iFly, Delta and Manic EMU."
        ),
        "url": "https://emuskins.com/systems/",
        "numberOfItems": total_systems,
    }, ensure_ascii=False)

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        + head_meta(
            title="All Systems — Free Emulator Skins for iPhone and iPad | EmuSkins",
            description=(f"Browse {total_systems} retro gaming systems with {total_skins} free "
                         "controller skins for Provenance, iCube, iFly, Delta and Manic EMU. "
                         "SNES, N64, PlayStation, GBA, Dreamcast and more, for iPhone and iPad."),
            path="systems/",
        )
        + '  <meta name="apple-itunes-app" content="app-id=1596862805">\n'
        '  <link rel="icon" href="../logo.svg" type="image/svg+xml">\n'
        '  <link rel="apple-touch-icon" href="../apple-touch-icon.png">\n'
        f'  <script type="application/ld+json">{jsonld}</script>\n'
        f'  <style>{INLINE_CSS}</style>\n'
        "</head>\n"
        "<body>\n\n"
        f"{NAV}\n\n"
        '<div class="hero">\n'
        '  <h1>Browse by <span style="background:var(--gradient-cyber);'
        '-webkit-background-clip:text;-webkit-text-fill-color:transparent;'
        'background-clip:text;">System</span></h1>\n'
        f'  <p>{total_systems} systems \xb7 {total_skins} community skins</p>\n'
        '  <div class="hero-actions">\n'
        '    <a href="../index.html" class="btn btn-outline">\u2190 Browse All Skins</a>\n'
        '    <a href="../submit.html" class="btn btn-primary">\u2795 Submit a Skin</a>\n'
        '  </div>\n'
        '</div>\n\n'
        '<div class="grid-wrap">\n'
        '  <div class="systems-grid">\n'
        + cards_html
        + '  </div>\n'
        '</div>\n\n'
        + FOOTER + "\n"
        "</body>\n</html>\n"
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print(f"Reading catalog from {CATALOG_PATH}...")
    with open(CATALOG_PATH, encoding="utf-8") as f:
        catalog = json.load(f)

    skins, mature_skins = split_mature(family_cards.listed(catalog.get("skins", [])))
    print(f"Total skins in catalog: {len(skins) + len(mature_skins)} ({len(mature_skins)} mature, left out of the pages)")

    system_skins: dict = {}
    for skin in skins:
        for sys_code in (skin.get("systems") or []):
            system_skins.setdefault(sys_code, []).append(skin)
    mature_counts: dict = {}
    for skin in mature_skins:
        for sys_code in (skin.get("systems") or []):
            mature_counts[sys_code] = mature_counts.get(sys_code, 0) + 1

    SYSTEMS_DIR.mkdir(parents=True, exist_ok=True)

    generated = []
    skipped = []

    for code, sk_list in sorted(system_skins.items()):
        count = len(sk_list)
        label = SYSTEM_LABELS.get(code, code)
        if count < 3:
            skipped.append(f"{label} ({code}): {count} skin(s) -- skipped")
            continue

        sk_sorted = sorted(sk_list, key=lambda s: (s.get("name") or "").lower())
        thumb = prefer_own_thumbnail(sk_sorted)

        out_path = SYSTEMS_DIR / f"{code}.html"
        out_path.write_text(generate_system_page(code, label, sk_sorted, mature_counts.get(code, 0),
                                                 lines=catalog.get("lines") or []), encoding="utf-8")

        thumb_src = "own" if thumb and "Provenance-Emu/skins" in thumb else ("external" if thumb else "none")
        print(f"  v {out_path.name}  ({count} skins, thumb: {thumb_src})")
        generated.append({"code": code, "label": label, "count": count, "thumbnail": thumb})

    for msg in skipped:
        print(f"  - {msg}")

    # Prune pages for systems that no longer qualify (fewer than 3 skins).
    # Otherwise they linger with stale URLs.
    keep = {f"{g['code']}.html" for g in generated} | {"index.html"}
    for stale in sorted(SYSTEMS_DIR.glob("*.html")):
        if stale.name not in keep:
            stale.unlink()
            print(f"  - removed {stale.name} (no longer in catalog)")

    index_path = SYSTEMS_DIR / "index.html"
    index_path.write_text(generate_systems_index(generated), encoding="utf-8")
    print(f"  v systems/index.html  ({len(generated)} systems)")
    print(f"\nDone. Generated {len(generated)} system pages + index.")


if __name__ == "__main__":
    main()
