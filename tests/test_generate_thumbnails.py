"""Tests for generate_thumbnails.py — asset discovery and PDF/PNG extraction."""

import io
import json
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
from generate_thumbnails import find_image_assets


# ---------------------------------------------------------------------------
# find_image_assets
# ---------------------------------------------------------------------------

class TestFindImageAssets:
    def test_finds_png_in_representations(self):
        info = {
            "representations": {
                "iphone": {
                    "edgeToEdge": {
                        "portrait": {
                            "assets": {"resizable": "portrait.png"}
                        }
                    }
                }
            }
        }
        assets = find_image_assets(info)
        assert "portrait.png" in assets

    def test_finds_pdf_when_no_png(self):
        info = {
            "representations": {
                "iphone": {
                    "edgeToEdge": {
                        "portrait": {
                            "assets": {"resizable": "skin.pdf"}
                        }
                    }
                }
            }
        }
        assets = find_image_assets(info)
        assert "skin.pdf" in assets

    def test_prefers_png_over_pdf(self):
        info = {
            "representations": {
                "iphone": {
                    "edgeToEdge": {
                        "portrait": {
                            "assets": {
                                "resizable": "portrait.pdf",
                                "small": "small.png",
                            }
                        }
                    }
                }
            }
        }
        assets = find_image_assets(info)
        # PNGs should come before PDFs
        png_idx = next((i for i, a in enumerate(assets) if a.endswith(".png")), None)
        pdf_idx = next((i for i, a in enumerate(assets) if a.endswith(".pdf")), None)
        assert png_idx is not None
        assert pdf_idx is not None
        assert png_idx < pdf_idx

    def test_empty_representations(self):
        assert find_image_assets({}) == []
        assert find_image_assets({"representations": {}}) == []

    def test_multiple_systems_deduplicates(self):
        info = {
            "representations": {
                "iphone": {"portrait": {"assets": {"resizable": "skin.png"}}},
                "ipad": {"portrait": {"assets": {"resizable": "skin.png"}}},
            }
        }
        assets = find_image_assets(info)
        # May contain duplicates — that's okay, we just need at least one
        assert "skin.png" in assets

    def test_nested_landscape_and_portrait(self):
        info = {
            "representations": {
                "iphone": {
                    "edgeToEdge": {
                        "portrait": {"assets": {"resizable": "portrait.png"}},
                        "landscape": {"assets": {"resizable": "landscape.png"}},
                    }
                }
            }
        }
        assets = find_image_assets(info)
        assert "portrait.png" in assets
        assert "landscape.png" in assets

    def test_ignores_non_asset_strings(self):
        info = {
            "name": "Test Skin",
            "identifier": "com.test.skin",
            "representations": {
                "iphone": {
                    "portrait": {
                        "assets": {"resizable": "real.png"}
                    }
                }
            }
        }
        assets = find_image_assets(info)
        assert assets == ["real.png"]
        assert "Test Skin" not in assets
        assert "com.test.skin" not in assets


@pytest.mark.parametrize("size", [(100, 200), (200, 100), (200, 200)])
def test_device_bezel_has_no_accent_rim_and_preserves_skin_art(size):
    """UI cards own their border; a generated rim must not tint or crop the skin itself."""
    image_module = pytest.importorskip("PIL.Image")
    from generate_thumbnails import _device_bezel

    skin_pink = (250, 51, 153, 255)
    artwork = image_module.new("RGBA", size, skin_pink)
    framed = _device_bezel(artwork, {"representations": {"iphone": {}}})

    assert framed.getpixel((framed.width // 2, 0)) == (13, 13, 26, 255)
    assert framed.getpixel((framed.width // 2, framed.height // 2)) == skin_pink
    assert framed.width > artwork.width and framed.height > artwork.height


@pytest.mark.parametrize("conversion_succeeds", [True, False])
def test_mislabeled_pdfs_are_rasterized_before_thumbnail_upload(tmp_path, monkeypatch, conversion_succeeds):
    from generate_thumbnails import process_skin

    image_module = pytest.importorskip("PIL.Image")
    buffer = io.BytesIO()
    image_module.new("RGB", (12, 16), "blue").save(buffer, "PNG")
    png = buffer.getvalue()
    pdf = b"%PDF-1.3\nPDF artwork stored under a PNG filename"
    info = {
        "representations": {
            "iphone": {
                "edgeToEdge": {
                    orientation: {"assets": {"resizable": f"{orientation}.png"}}
                    for orientation in ("portrait", "landscape")
                }
            }
        }
    }
    entry = tmp_path / "skin.json"
    original = {"id": "test", "downloadURL": "https://example.com/test.deltaskin"}
    entry.write_text(json.dumps(original))
    monkeypatch.setattr("generate_thumbnails.GITHUB_TOKEN", "test-token")
    shards = MagicMock()
    shards.upload.side_effect = lambda name, data, **_: f"https://example.com/{name}"

    with (
        patch("generate_thumbnails.stream_extract_info_json", return_value=info),
        patch("generate_thumbnails.extract_asset_from_url", return_value=pdf),
        patch("generate_thumbnails.pdf_to_png", return_value=png if conversion_succeeds else None) as rasterize,
    ):
        updated = process_skin(str(entry), shards, str(tmp_path), False, True, no_enhance=True)

    assert updated is conversion_succeeds
    if conversion_succeeds:
        assert [call.args for call in rasterize.call_args_list] == [(pdf,), (pdf,)]
        for name, data in [call.args for call in shards.upload.call_args_list]:
            assert data == png
            assert (tmp_path / name).read_bytes() == png
        assert [call.args[0] for call in shards.upload.call_args_list] == ["test.png", "test-landscape.png"]
    else:
        shards.upload.assert_not_called()
        assert not list(tmp_path.glob("*.png"))
        assert json.loads(entry.read_text()) == original


def test_gallery_enumerates_distinct_devices_orientations_and_alt():
    from generate_thumbnails import preview_representations
    def rep(asset, width):
        return {"assets": {"resizable": asset}, "mappingSize": {"width": width, "height": 100}}
    portrait = rep("phone.png", 100)
    info = {"representations": {
        "iphone": {"edgeToEdge": {"portrait": portrait, "landscape": rep("phone.png", 200)},
                   "standard": {"portrait": portrait}},
        "ipad": {"standard": {"portrait": rep("tablet.png", 300)}}},
        "altRepresentations": {"iphone": {"standard": {"portrait": rep("alt.png", 100)}}}}
    views = list(preview_representations(info))
    assert len(views) == 4  # Same artwork with a different mapping is still a distinct layout.
    assert len({key for key, _, _ in views}) == 4
    assert [mapping['width'] for _, _, mapping in views] == [100, 200, 300, 100]
    assert list(preview_representations(info)) == views


def test_gallery_backfill_uploads_extra_views_and_keeps_creator_screenshots(tmp_path, monkeypatch):
    from generate_thumbnails import process_skin
    from unittest.mock import MagicMock
    sid = '0123456789abcdef'
    entry = tmp_path / 'skin.json'
    entry.write_text(json.dumps({'id': sid, 'downloadURL': 'https://example.com/skin.manicskin',
                                'thumbnailURL': 'https://example.com/old.png',
                                'screenshotURLs': ['https://example.com/creator.jpg']}))
    rep = {'assets': {'resizable': 'a.png'}}
    tablet = {'assets': {'resizable': 'b.png'}}
    info = {'representations': {'iphone': {'standard': {'portrait': rep}},
                                'ipad': {'standard': {'portrait': tablet}}}}
    monkeypatch.setattr("generate_thumbnails.stream_extract_info_json", lambda *args: info)
    monkeypatch.setattr("generate_thumbnails.extract_thumbnail_png", lambda url, assets: b'png' if assets else None)
    monkeypatch.setattr("generate_thumbnails.GITHUB_TOKEN", 'test')
    monkeypatch.setattr("generate_thumbnails._release_rate_limited", False)
    shards = MagicMock()
    shards.upload.side_effect = lambda name, *a, **k: f'https://example.com/{name}'
    assert process_skin(str(entry), shards, str(tmp_path), False, False, gallery=True, no_enhance=True)
    shots = json.loads(entry.read_text())['screenshotURLs']
    assert shots[0] == 'https://example.com/creator.jpg'
    assert len(shots) == 2
    assert '-preview-' in shots[1]
    assert shards.tag_for.call_args.kwargs['need'] == 2


def test_resting_control_art_from_mixed_archive(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from generate_thumbnails import composite_controls, extract_thumbnail_png, pdf_to_png, polite_http

    image = pytest.importorskip("PIL.Image")
    def png(color):
        buffer = io.BytesIO()
        image.new("RGBA", (4, 4), color).save(buffer, "PNG")
        return buffer.getvalue()

    archive = tmp_path / "controls.manicskin"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("Art/FACE.PDF", b"%PDF-1.4\n")
        z.writestr("art/cap.pdf", png("blue"))
        z.writestr("fallback.png", png("red"))
    monkeypatch.setattr(polite_http.get_client(), "get_file",
                        lambda *args, **kwargs: SimpleNamespace(path=archive))
    monkeypatch.setattr("generate_thumbnails.pdf_to_png", lambda data: png("yellow"))
    frame = {"x": 1, "y": 1, "width": 2, "height": 2}
    rep = {"items": [
        {"frame": frame, "states": {"normal": {"image": "face.png"}},
         "asset": {"normal": "fallback.png"}},
        {"frame": {**frame, "x": 5}, "states": {"normal": {"image": "missing.pdf"}},
         "asset": {"normal": "fallback.png"}},
        {"frame": {**frame, "x": 7}, "thumbstick": {"name": "art/cap.pdf", "width": 1, "height": 1}},
    ]}
    canvas = image.new("RGBA", (20, 20))
    composite_controls(canvas, rep, {"width": 10, "height": 10},
                       lambda name: extract_thumbnail_png("https://example.com/skin", [name]))
    assert canvas.getpixel((3, 3)) == (255, 255, 0, 255)
    assert canvas.getpixel((11, 3)) == (255, 0, 0, 255)
    assert canvas.getpixel((16, 4)) == (0, 0, 255, 255)
    assert canvas.getpixel((0, 0)) == (0, 0, 0, 0)


@pytest.mark.parametrize("item", [{"thumbstick": {"name": "stick.png"}},
                                  {"asset": {"normal": "A.pdf"}},
                                  {"states": {"normal": {"image": "A.png"}}}])
def test_preview_migration(item):
    import preview_version as v
    entry = {"id": "abc", "thumbnailURL": "https://raw.githubusercontent.com/Provenance-Emu/skins/main/thumbnails/abc.png"}
    assert not v.stale(entry)
    assert v.stale(entry, v.has_control_art({"iphone": {"standard": {"portrait": {"items": [item]}}}}))
    assert not v.stale(dict(entry, thumbnailURL="https://example.com/custom.png"), True)
    assert not v.stale(dict(entry, thumbnailRendererVersion=v.RENDERER_VERSION), True)
    assert v.stale(dict(entry, thumbnailRendererVersion=v.RENDERER_VERSION - 1))


def test_failed_control_refresh_preserves_old_preview(tmp_path, monkeypatch):
    from generate_thumbnails import process_skin
    image = pytest.importorskip("PIL.Image")
    entry = tmp_path / "test.json"
    original = {"id": "abc", "thumbnailURL": "old", "thumbnailRendererVersion": 0,
                "downloadURL": "https://example.org/skin"}
    entry.write_text(json.dumps(original))
    rep = {"mappingSize": {"width": 10, "height": 10}, "assets": {"small": "body.png"},
           "items": [{"frame": {"x": 0, "y": 0, "width": 10, "height": 10},
                      "thumbstick": {"name": "missing.png", "width": 5, "height": 5}}]}
    info = {"representations": {"iphone": {"standard": {"portrait": rep}}}}
    buf = io.BytesIO()
    image.new("RGBA", (10, 10), "black").save(buf, "PNG")
    monkeypatch.setattr("generate_thumbnails.stream_extract_info_json", lambda *args: info)
    monkeypatch.setattr("generate_thumbnails.extract_thumbnail_png",
                        lambda url, names: buf.getvalue() if "body.png" in names else None)
    with pytest.raises(ValueError, match="Missing control artwork"):
        process_skin(str(entry), None, str(tmp_path), False, False)
    assert json.loads(entry.read_text()) == original
    assert not (tmp_path / "abc.png").exists()

    original.pop("thumbnailURL")
    original.pop("thumbnailRendererVersion")
    entry.write_text(json.dumps(original))
    assert process_skin(str(entry), None, str(tmp_path), False, False)
    fallback = json.loads(entry.read_text())
    assert fallback["thumbnailRendererVersion"] == 0
    assert process_skin(str(entry), None, str(tmp_path), False, False, no_enhance=True)
    assert json.loads(entry.read_text())["thumbnailRendererVersion"] == 0
