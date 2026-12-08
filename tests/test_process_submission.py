"""Tests for process_submission.py — URL type detection and entry building."""

import json
import io
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
import process_submission


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_skin_zip(info: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("info.json", json.dumps(info))
    return buf.getvalue()


SAMPLE_INFO = {
    "name": "Dark Mode GBA",
    "gameTypeIdentifier": "com.rileytestut.delta.game.gba",
}


# ---------------------------------------------------------------------------
# detect_url_type
# ---------------------------------------------------------------------------

class TestDetectUrlType:
    def test_deltaskin_direct(self):
        assert process_submission.detect_url_type("https://example.com/MySkin.deltaskin") == "skin_file"

    def test_manicskin_direct(self):
        assert process_submission.detect_url_type("https://example.com/MySkin.manicskin") == "skin_file"

    def test_deltaskin_case_insensitive(self):
        assert process_submission.detect_url_type("https://example.com/MySkin.DELTASKIN") == "skin_file"

    def test_raw_github_skin(self):
        assert process_submission.detect_url_type(
            "https://raw.githubusercontent.com/user/repo/main/Skin.deltaskin"
        ) == "skin_file"

    def test_github_repo(self):
        assert process_submission.detect_url_type("https://github.com/user/repo") == "github_repo"
        assert process_submission.detect_url_type("https://github.com/user/repo/") == "github_repo"

    def test_github_release(self):
        assert process_submission.detect_url_type("https://github.com/user/repo/releases") == "github_release"
        assert process_submission.detect_url_type("https://github.com/user/repo/releases/tag/v1.0") == "github_release"

    def test_json_metadata(self):
        assert process_submission.detect_url_type("https://example.com/skins.json") == "json_metadata"

    def test_unknown(self):
        assert process_submission.detect_url_type("https://example.com/downloads/") == "unknown"


# ---------------------------------------------------------------------------
# process_skin_file (mocked HTTP)
# ---------------------------------------------------------------------------

class TestProcessSkinFile:
    def test_extracts_name_and_system(self):
        zip_bytes = make_skin_zip(SAMPLE_INFO)
        with patch("process_submission.stream_extract_info_json", return_value=SAMPLE_INFO):
            entries = process_submission.process_skin_file("https://example.com/Skin.deltaskin")
        assert len(entries) == 1
        entry = entries[0]
        assert entry["name"] == "Dark Mode GBA"
        assert entry["systems"] == ["gba"]
        assert entry["gameTypeIdentifier"] == "com.rileytestut.delta.game.gba"

    def test_falls_back_to_filename_when_no_info(self):
        with patch("process_submission.stream_extract_info_json", return_value=None):
            entries = process_submission.process_skin_file("https://example.com/MyCoolSkin.deltaskin")
        assert entries[0]["name"] == "MyCoolSkin"
        assert entries[0]["systems"] == ["unofficial"]

    def test_unknown_gti_becomes_unofficial(self):
        info = {"name": "x", "gameTypeIdentifier": "com.unknown.xyz"}
        with patch("process_submission.stream_extract_info_json", return_value=info):
            entries = process_submission.process_skin_file("https://example.com/x.deltaskin")
        assert entries[0]["systems"] == ["unofficial"]

    def test_id_is_16_hex(self):
        with patch("process_submission.stream_extract_info_json", return_value=SAMPLE_INFO):
            entries = process_submission.process_skin_file("https://example.com/Skin.deltaskin")
        entry = entries[0]
        assert len(entry["id"]) == 16
        assert all(c in "0123456789abcdef" for c in entry["id"])

    def test_download_url_preserved(self):
        url = "https://example.com/Skin.deltaskin"
        with patch("process_submission.stream_extract_info_json", return_value=SAMPLE_INFO):
            entries = process_submission.process_skin_file(url)
        assert entries[0]["downloadURL"] == url

    def test_submitted_by_included(self):
        with patch("process_submission.stream_extract_info_json", return_value=SAMPLE_INFO):
            entries = process_submission.process_skin_file(
                "https://example.com/Skin.deltaskin", submitted_by="testuser"
            )
        assert entries[0]["submittedBy"] == "testuser"

    def test_custom_source(self):
        with patch("process_submission.stream_extract_info_json", return_value=SAMPLE_INFO):
            entries = process_submission.process_skin_file(
                "https://example.com/Skin.deltaskin", source="myrepo/skins"
            )
        assert entries[0]["source"] == "myrepo/skins"


def test_collection_submission_requests_review_before_fetching(monkeypatch, tmp_path):
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setattr(sys, "argv", [
        "process_submission.py", "--review-collections",
        "https://github.com/example/skins/releases/tag/current",
    ])

    def unexpected_import(*args, **kwargs):
        raise AssertionError("Collection intake attempted to fetch the release")

    monkeypatch.setattr(process_submission, "process_github_release", unexpected_import)
    process_submission.main()
    assert "collection_review=true" in output.read_text()


# --- gh_api retries (issue #131) ---------------------------------------------

class _Body:
    def __init__(self, payload=b"", error=None):
        self.payload, self.error = payload, error

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        if self.error:
            raise self.error
        return self.payload


def _opener(*responses):
    calls = []

    def urlopen(req, timeout=None):
        calls.append(req.full_url)
        result = responses[len(calls) - 1]
        if isinstance(result, Exception):
            raise result
        return result
    return urlopen, calls


def test_gh_api_retries_a_body_cut_off_mid_read(monkeypatch):
    import http.client
    import process_submission as ps
    urlopen, calls = _opener(
        _Body(error=http.client.IncompleteRead(b"x" * 10, 100)),
        _Body(b'[{"tag_name": "v1"}]'),
    )
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    assert ps.gh_api("repos/o/r/releases") == [{"tag_name": "v1"}]
    assert len(calls) == 2


def test_gh_api_retries_server_errors_and_connection_drops(monkeypatch):
    import urllib.error
    import process_submission as ps
    urlopen, calls = _opener(
        urllib.error.HTTPError("u", 502, "Bad Gateway", {}, None),
        ConnectionResetError(),
        _Body(b"{}"),
    )
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    assert ps.gh_api("repos/o/r") == {}
    assert len(calls) == 3


def test_gh_api_does_not_retry_client_errors(monkeypatch):
    import urllib.error
    import pytest
    import process_submission as ps
    urlopen, calls = _opener(urllib.error.HTTPError("u", 404, "Not Found", {}, None))
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    with pytest.raises(urllib.error.HTTPError):
        ps.gh_api("repos/o/missing")
    assert len(calls) == 1


def test_gh_api_gives_up_after_its_retries(monkeypatch):
    import http.client
    import pytest
    import process_submission as ps
    cut = http.client.IncompleteRead(b"", 5)
    urlopen, calls = _opener(*[_Body(error=cut)] * ps.GH_API_ATTEMPTS)
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    with pytest.raises(http.client.IncompleteRead):
        ps.gh_api("repos/o/r/releases")
    assert len(calls) == ps.GH_API_ATTEMPTS


def test_gh_api_waits_out_a_named_cooldown_on_5xx(monkeypatch):
    import urllib.error
    import process_submission as ps
    urlopen, calls = _opener(
        urllib.error.HTTPError("u", 503, "Unavailable", {"Retry-After": "60"}, None),
        _Body(b"[]"),
    )
    waits = []
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ps.time, "sleep", waits.append)
    assert ps.gh_api("repos/o/r/releases") == []
    assert waits == [60.0]


def test_gh_api_fails_at_once_on_a_cooldown_too_long_to_wait(monkeypatch):
    import urllib.error
    import pytest
    import process_submission as ps
    urlopen, calls = _opener(
        urllib.error.HTTPError("u", 503, "Unavailable", {"Retry-After": str(ps.GH_API_MAX_WAIT + 1)}, None))
    monkeypatch.setattr(ps.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ps.time, "sleep", lambda s: pytest.fail("slept"))
    with pytest.raises(urllib.error.HTTPError):
        ps.gh_api("repos/o/r/releases")
    assert len(calls) == 1
