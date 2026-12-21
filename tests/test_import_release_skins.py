import io
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

import import_release_skins as importer


SOURCE = {"repo": "Artist/skins", "attribution": "Artist"}
FIXTURE = Path(__file__).parent.parent / "fixtures/variants/sample-themes-gba.deltaskin"


def skin(name="Test", identifier="com.test.skin"):
    buffer = io.BytesIO()
    with ZipFile(FIXTURE) as original, ZipFile(buffer, "w") as out:
        for member in original.infolist():
            data = original.read(member.filename)
            if member.filename == "info.json":
                info = importer.parse_info_json(data)
                info.update(name=name, identifier=identifier)
                data = json.dumps(info).encode()
            out.writestr(member.filename, data)
    return buffer.getvalue()


def pack(entries):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as out:
        for name, data in entries.items():
            out.writestr(name, data)
    return buffer.getvalue()


def test_nested_release_skins_are_installable():
    data = pack({"Part.zip": pack({"Test.manicskin": skin()})})
    result = importer.unpack_skins(data)
    assert len(result) == 1
    assert result[0]["info"]["name"] == "Test"


def test_existing_pack_and_repeated_release_asset_do_not_duplicate():
    first, new = skin(), skin("New", "com.test.new")
    bodies = {
        "old": pack({"Original.manicskin": first}),
        "release": pack({"Renamed.manicskin": first, "New.manicskin": new}),
        "starter": pack({"Again.manicskin": new}),
    }
    plans, skipped = importer.plan_import(SOURCE,
        [{"id": "original-id", "author": "Artist", "downloadURL": "old"}],
        [{"name": "Release.zip", "browser_download_url": "release"},
         {"name": "Starter.zip", "browser_download_url": "starter"}], bodies.__getitem__)
    assert len(plans) == 1
    assert plans[0]["entry"]["name"] == "New"
    assert skipped["identical"] == 2
    assert plans[0]["entry"]["originalURL"] == "release"


def retyped(data, game_type):
    buffer = io.BytesIO()
    with ZipFile(io.BytesIO(data)) as original, ZipFile(buffer, "w") as out:
        for member in original.infolist():
            body = original.read(member.filename)
            if member.filename == "info.json":
                info = importer.parse_info_json(body)
                if game_type is None:
                    info.pop("gameTypeIdentifier", None)
                else:
                    info["gameTypeIdentifier"] = game_type
                body = json.dumps(info).encode()
            out.writestr(member.filename, body)
    return buffer.getvalue()


def test_unknown_game_type_is_listed_as_unofficial():
    # #151: one Flash pack stopped the whole weekly import.
    flash = retyped(skin("Flash", "com.test.flash"), "public.aoshuang.game.flash")
    bodies = {"release": pack({"Flash.manicskin": flash, "New.manicskin": skin("New", "com.test.new")})}
    plans, _ = importer.plan_import(
        SOURCE, [], [{"name": "Release.zip", "browser_download_url": "release"}], bodies.__getitem__)
    entries = {plan["entry"]["name"]: plan["entry"] for plan in plans}
    assert set(entries) == {"Flash", "New"}
    assert entries["Flash"]["systems"] == ["unofficial"]
    assert entries["Flash"]["gameTypeIdentifier"] == "public.aoshuang.game.flash"
    assert entries["Flash"]["downloadURL"].endswith(".manicskin")


def test_missing_game_type_still_stops_the_import():
    bodies = {"release": pack({"Odd.manicskin": retyped(skin("Odd", "com.test.odd"), None)})}
    with pytest.raises(ValueError, match="not installable|missing skin name or game type"):
        importer.plan_import(
            SOURCE, [], [{"name": "Release.zip", "browser_download_url": "release"}], bodies.__getitem__)


def test_same_identifier_with_changed_data_needs_update_review():
    plans, skipped = importer.plan_import(SOURCE,
        [{"id": "original-id", "author": "Artist", "downloadURL": "old"}],
        [{"name": "Release.zip", "browser_download_url": "release"}],
        {"old": skin(), "release": skin("Renamed") }.__getitem__)
    assert plans == []
    assert skipped["existing_identity"] == 1


def test_unavailable_existing_skin_stops_before_reading_releases():
    calls = []
    def read(url):
        calls.append(url)
        raise OSError("Host blocked")
    with pytest.raises(ValueError, match="Cannot compare existing listing"):
        importer.plan_import(SOURCE,
            [{"id": "old", "author": "Artist", "downloadURL": "old"}],
            [{"name": "Release.zip", "browser_download_url": "release"}], read)
    assert calls == ["old"]


@pytest.mark.parametrize("entries", [
    {"../evil.manicskin": skin()},
    {"deep.zip": pack({"deeper.zip": pack({"again.zip": pack({"too-deep.manicskin": skin()})})})},
])
def test_unsafe_or_over_nested_archive_is_rejected(entries):
    with pytest.raises(ValueError):
        importer.unpack_skins(pack(entries))


def test_expansion_budget_applies_before_reading_members(monkeypatch):
    monkeypatch.setattr(importer, "MAX_EXPANDED", 1)
    with pytest.raises(ValueError, match="expansion limit"):
        importer.unpack_skins(skin())


def test_repeated_import_preserves_existing_listing_id():
    original = skin()
    plans, _ = importer.plan_import(SOURCE, [], [{
        "name": "Test.zip", "browser_download_url": "release"}],
        lambda url: pack({"Test.manicskin": original}))
    entry = plans[0]["entry"]
    again, _ = importer.plan_import(SOURCE, [entry], [{
        "name": "Test.zip", "browser_download_url": "release"}],
        lambda url: original if url == entry["downloadURL"] else pack({"Test.manicskin": original}))
    assert again == []


def test_failed_upload_does_not_write_catalog_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(importer, "release_assets", lambda *args: [
        {"name": "Skin.zip", "browser_download_url": "release"}])
    class Client:
        def get_bytes(self, *args, **kwargs):
            return skin()
    monkeypatch.setattr(importer.polite_http, "get_client", lambda: Client())
    def fail_upload(files):
        raise OSError("Upload interrupted")
    monkeypatch.setattr(importer, "upload", fail_upload)
    with pytest.raises(OSError):
        importer.run_source(SOURCE, [], tmp_path / "skins", True, ["v1"])
    assert not (tmp_path / "skins").exists()


def test_original_baseline_pack_can_replace_unavailable_host(tmp_path):
    original = skin()
    (tmp_path / "original-id.zip").write_bytes(pack({"old.manicskin": original}))
    def read(url):
        assert url == "release"
        return pack({"renamed.manicskin": original})
    plans, skipped = importer.plan_import(SOURCE,
        [{"id": "original-id", "author": "Artist", "downloadURL": "missing"}],
        [{"name": "Release.zip", "browser_download_url": "release"}], read, tmp_path)
    assert plans == []
    assert skipped["identical"] == 1


def test_fingerprint_ignores_zip_order_and_info_formatting():
    original = skin()
    buffer = io.BytesIO()
    with ZipFile(io.BytesIO(original)) as source, ZipFile(buffer, "w") as out:
        for name in reversed(source.namelist()):
            data = source.read(name)
            if name == "info.json":
                data = json.dumps(json.loads(data), indent=4).encode()
            out.writestr(name, data)
    assert importer.unpack_skins(original)[0]["fingerprint"] == importer.unpack_skins(buffer.getvalue())[0]["fingerprint"]


def test_successful_publication_writes_skin_and_variants(tmp_path, monkeypatch):
    monkeypatch.setattr(importer, "release_assets", lambda *args: [
        {"name": "Skin.zip", "browser_download_url": "release"}])
    original = skin()
    class Client:
        def get_bytes(self, *args, **kwargs):
            return original
    monkeypatch.setattr(importer.polite_http, "get_client", lambda: Client())
    uploaded, notes, flushed = [], [], []
    def upload(files):
        uploaded.extend(Path(path).read_bytes() for path in files)
    monkeypatch.setattr(importer, "upload", upload)
    monkeypatch.setattr(importer, "note_import", lambda url, info: notes.append(url))
    monkeypatch.setattr(importer, "flush_imports", lambda entries: flushed.extend(entries))
    importer.run_source(SOURCE, [], tmp_path / "skins", True, ["v1"])
    entries = [json.loads(path.read_text()) for path in (tmp_path / "skins").rglob("*.json")]
    assert len(entries) == 1
    assert entries[0]["author"] == "Artist"
    assert uploaded == [original]
    assert notes == [entries[0]["downloadURL"]]
    assert flushed == entries


def test_release_selection_uses_explicit_tags_and_skips_unrelated_assets(monkeypatch):
    calls = []
    def api(path, token):
        calls.append(path)
        return {"assets": [
            {"name": "Skin.zip", "size": 10, "browser_download_url": "https://github.com/Artist/skins/releases/download/v2/Skin.zip"},
            {"name": "Preview.png", "size": 10, "browser_download_url": "https://example.com/Preview.png"},
        ]}
    monkeypatch.setattr(importer, "gh_api", api)
    assets = importer.release_assets("Artist/skins", ["v2"], "")
    assert calls == ["repos/Artist/skins/releases/tags/v2"]
    assert [asset["name"] for asset in assets] == ["Skin.zip"]


def test_mixed_wrapped_and_archived_skins_are_all_indexed():
    first, second = skin(), skin("Sibling", "com.test.sibling")
    with ZipFile(io.BytesIO(first)) as wrapped:
        members = {"Wrapped/" + name: wrapped.read(name) for name in wrapped.namelist()}
    members["Sibling.manicskin"] = second
    mixed = pack(members)
    assert len(importer.unpack_skins(mixed)) == 2
    plans, skipped = importer.plan_import(SOURCE,
        [{"id": "old", "author": "Artist", "downloadURL": "old"}],
        [{"name": "Release.zip", "browser_download_url": "release"}],
        {"old": mixed, "release": pack({"Copy.manicskin": second})}.__getitem__)
    assert plans == []
    assert skipped["identical"] == 1


def test_creator_import_resumes_and_rolls_over_full_shards(monkeypatch, tmp_path):
    import hashlib

    staged = tmp_path / "skin"
    staged.write_bytes(b"contents")
    digest = "sha256:" + hashlib.sha256(staged.read_bytes()).hexdigest()
    assets = [{"name": f"{i}.manicskin", "digest": digest} for i in range(899)]
    monkeypatch.setattr(importer, "gh_api", lambda *args: [{"tag_name": "mirror-artist-1", "assets": assets}])
    uploads = []
    monkeypatch.setattr(importer, "upload", lambda files, tag: uploads.append((len(files), tag)))
    plans = [{"asset": f"{i}.manicskin", "skin": {"staged": staged}, "entry": {}} for i in (898, 899, 900)]
    importer.upload_creator_packs(plans, "Artist", "")
    assert uploads == [(1, "mirror-artist-1"), (1, "mirror-artist-2")]
    assert [p["entry"]["downloadURL"].split("/")[-2] for p in plans] == [
        "mirror-artist-1", "mirror-artist-1", "mirror-artist-2"]


def test_unfinished_shard_asset_is_deleted_and_uploaded_again(monkeypatch, tmp_path):
    import hashlib

    staged = tmp_path / "skin"
    staged.write_bytes(b"contents")
    digest = "sha256:" + hashlib.sha256(staged.read_bytes()).hexdigest()
    assets = [{"name": "done.manicskin", "id": 1, "state": "uploaded", "digest": digest},
              {"name": "stub.manicskin", "id": 2, "state": "starter", "digest": None}]
    monkeypatch.setattr(importer, "gh_api", lambda *args: [{"tag_name": "mirror-artist-1", "assets": assets}])
    deleted, uploads = [], []
    monkeypatch.setattr(importer, "delete_release_asset", deleted.append)
    monkeypatch.setattr(importer, "upload", lambda files, tag: uploads.append((len(files), tag)))
    plans = [{"asset": name, "skin": {"staged": staged}, "entry": {}}
             for name in ("done.manicskin", "stub.manicskin")]
    importer.upload_creator_packs(plans, "Artist", "")
    assert deleted == [2]
    assert uploads == [(1, "mirror-artist-1")]


def test_canonical_crawl_groups_new_colours_with_existing_release_family(tmp_path, monkeypatch):
    repo = SOURCE["repo"]
    old = skin("Pad - Red", "red")
    existing = [{"id": "old", "source": repo, "groupOrder": 7, "downloadURL": "old"}]
    url = "https://github.com/Artist/skins/releases/download/v2/Pad.Part.2.zip"
    new = pack({"blue.manicskin": skin("Pad - Blue", "blue")})
    class Client:
        def get_bytes(self, path, **kwargs):
            return {"old": old, url: new}[path]
    monkeypatch.setattr(importer.polite_http, "get_client", lambda: Client())
    monkeypatch.setattr(importer, "release_assets", lambda *args: [{"name": "Pad.Part.2.zip", "browser_download_url": url}])
    monkeypatch.setattr(importer, "upload_creator_packs", lambda *args: None)
    monkeypatch.setattr(importer, "note_import", lambda *args: None)
    monkeypatch.setattr(importer, "flush_imports", lambda *args: None)
    importer.run_source(dict(SOURCE, canonical=True), existing, tmp_path / "skins", True, ["v2"])
    entry = json.loads(next((tmp_path / "skins").rglob("*.json")).read_text())
    assert entry["groupId"] == importer.make_id(repo, "release-group:pad")
    assert entry["groupOrder"] == 8
    assert entry["variantLabel"] == "Blue"


def test_creator_shards_are_listed_in_small_release_pages(monkeypatch, tmp_path):
    # A page of 100 releases embeds every thumbnail shard's assets (27 MB in
    # December 2026), and one such read cut off mid-body failed the crawl (#131).
    staged = tmp_path / "skin"
    staged.write_bytes(b"contents")
    paths = []

    def gh_api(path, token=""):
        paths.append(path)
        page = int(path.rsplit("page=", 1)[1])
        size = importer.RELEASES_PER_PAGE if page == 1 else 0
        return [{"tag_name": f"other-{page}-{i}", "assets": []} for i in range(size)]
    monkeypatch.setattr(importer, "gh_api", gh_api)
    monkeypatch.setattr(importer, "upload", lambda files, tag: None)
    importer.upload_creator_packs([{"asset": "a.manicskin", "skin": {"staged": staged}, "entry": {}}], "Artist", "")
    assert importer.RELEASES_PER_PAGE <= 20
    assert len(paths) == 2 and all(f"per_page={importer.RELEASES_PER_PAGE}&" in p for p in paths)


def _http_error(code):
    import urllib.error
    return urllib.error.HTTPError("url", code, "error", {}, None)


def test_read_retries_server_and_network_errors():
    import urllib.error
    failures = [_http_error(504), urllib.error.URLError("reset")]
    waits = []
    def fetch():
        if failures:
            raise failures.pop(0)
        return b"ok"
    assert importer.read_with_retry(fetch, "url", sleep=waits.append) == b"ok"
    assert waits == [importer.READ_BACKOFF, importer.READ_BACKOFF * 2]


@pytest.mark.parametrize("error", [_http_error(404), importer.polite_http.HostBlocked("host", 403, "url")])
def test_read_does_not_retry_client_errors_or_blocks(error):
    calls = []
    def fetch():
        calls.append(1)
        raise error
    with pytest.raises(type(error)):
        importer.read_with_retry(fetch, "url", sleep=lambda _: None)
    assert len(calls) == 1


def test_read_gives_up_after_its_attempts():
    calls = []
    def fetch():
        calls.append(1)
        raise _http_error(504)
    with pytest.raises(importer.urllib.error.HTTPError):
        importer.read_with_retry(fetch, "url", attempts=3, sleep=lambda _: None)
    assert len(calls) == 3


def _http_error_after(code, seconds):
    import email.message
    import urllib.error
    headers = email.message.Message()
    headers["Retry-After"] = str(seconds)
    return urllib.error.HTTPError("url", code, "error", headers, None)


def test_read_waits_out_a_named_cooldown():
    failures = [_http_error_after(503, 90)]
    waits = []
    def fetch():
        if failures:
            raise failures.pop(0)
        return b"ok"
    assert importer.read_with_retry(fetch, "url", sleep=waits.append) == b"ok"
    assert waits == [90]


def test_read_fails_at_once_on_a_cooldown_past_the_budget():
    calls = []
    def fetch():
        calls.append(1)
        raise _http_error_after(503, int(importer.READ_MAX_WAIT) + 1)
    with pytest.raises(importer.urllib.error.HTTPError):
        importer.read_with_retry(fetch, "url", sleep=lambda _: None)
    assert len(calls) == 1


def test_read_retries_a_tls_stream_cut():
    import ssl
    failures = [ssl.SSLEOFError("EOF occurred in violation of protocol")]
    waits = []
    def fetch():
        if failures:
            raise failures.pop(0)
        return b"ok"
    assert importer.read_with_retry(fetch, "url", sleep=waits.append) == b"ok"
    assert waits == [importer.READ_BACKOFF]
