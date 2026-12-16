"""scripts/check_links.py: internal 404s fail, everything else passes."""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "check_links.py"


def run(root: Path):
    return subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)


def write(root: Path, rel: str, body: str):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!doctype html><html><head></head><body>{body}</body></html>")


def test_resolving_links_pass(tmp_path):
    write(tmp_path, "index.html", '<a href="s/a.html?x=1#top">a</a><a href="systems/">s</a>'
          '<a href="https://emuskins.com/s/a.html">abs</a><a href="https://example.com/nope">ext</a>'
          '<img src="logo.svg" srcset="logo.svg 1x, logo.svg 2x"><a href="mailto:x@y.z">m</a>')
    write(tmp_path, "s/a.html", '<a href="../index.html">home</a><a href="/">root</a>')
    write(tmp_path, "systems/index.html", "")
    (tmp_path / "logo.svg").write_text("<svg/>")
    result = run(tmp_path)
    assert result.returncode == 0, result.stdout


def test_missing_targets_fail(tmp_path):
    write(tmp_path, "index.html", '<a href="l/line.html?skin=1">line</a>'
          '<meta property="og:image" content="https://emuskins.com/cards/home.jpg">')
    write(tmp_path, "s/a.html", '<a href="../l/line.html?skin=2">line</a>')
    result = run(tmp_path)
    assert result.returncode == 1
    assert "l/line.html  <- index.html" in result.stdout
    assert "../l/line.html  <- s/a.html" in result.stdout
    assert "https://emuskins.com/cards/home.jpg" in result.stdout
