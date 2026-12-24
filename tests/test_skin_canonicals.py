import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from skin_canonicals import aliases  # noqa: E402


def test_verified_duplicates_only(monkeypatch):
    skins = [{"id": c * 16, "name": "Identical title", "downloadURL": c} for c in "edcba"]
    assets = [{"browser_download_url": c, "digest": "sha256:" + "1" * 64} for c in "abc"]
    assets.append({"browser_download_url": "d", "digest": None})
    expected = {"c" * 16: "a" * 16, "b" * 16: "a" * 16}
    assert aliases(skins, assets) == aliases(skins[::-1], assets) == expected
    assert aliases(skins[:-1], assets) == {"c" * 16: "b" * 16}
    monkeypatch.setattr("skin_canonicals.is_mature", lambda s: s["downloadURL"] in "ab")
    assert aliases(skins, assets) == {}


def test_snapshot_matches_only_current_downloads(tmp_path, monkeypatch):
    import json
    ids = ["e6ecddd32605a879", "a59d51723c320e47"]
    items = [{"id": sid, "downloadURL": "https://example.org/" + sid} for sid in ids]
    assets = [{"browser_download_url": i["downloadURL"], "digest": "sha256:" + "b" * 64}
              for i in items]
    snapshot = tmp_path / "mirror.json"
    snapshot.write_text(json.dumps(assets))
    monkeypatch.setenv("SKIN_MIRROR_ASSETS", str(snapshot))
    assert aliases(items) == {ids[0]: ids[1]}
    items[0]["downloadURL"] += ".new"
    assert aliases(items) == {}
