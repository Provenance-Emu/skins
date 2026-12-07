import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import repack_skins  # noqa: E402


class FakeGH:
    """Stands in for `gh`: a release whose uploads fail on chosen attempts.

    A failing attempt can land the first `land_before_failing` files of its batch
    whole, and leave the next `stub_before_failing` as empty `starter` assets,
    which is what GitHub leaves behind after a 502.
    """

    def __init__(self, failures, land_before_failing=0, stub_before_failing=0):
        self.failures = list(failures)
        self.land_before_failing = land_before_failing
        self.stub_before_failing = stub_before_failing
        self.assets = {}
        self.uploads = []
        self.deleted = []
        self.next_id = 1

    def add(self, path, state="uploaded"):
        digest = "sha256:" + hashlib.sha256(Path(path).read_bytes()).hexdigest() if state == "uploaded" else None
        self.assets[Path(path).name] = {"name": Path(path).name, "id": self.next_id, "state": state, "digest": digest}
        self.next_id += 1

    def __call__(self, args, **kwargs):
        if args[:3] == ["gh", "release", "view"]:
            return subprocess.CompletedProcess(args, 0, stdout="7\n")
        if args[:4] == ["gh", "api", "-X", "DELETE"]:
            asset_id = int(args[4].rsplit("/", 1)[1])
            name = next(name for name, asset in self.assets.items() if asset["id"] == asset_id)
            self.deleted.append(name)
            del self.assets[name]
            return subprocess.CompletedProcess(args, 0)
        if args[:2] == ["gh", "api"]:
            out = "\n".join(json.dumps(asset) for asset in self.assets.values())
            return subprocess.CompletedProcess(args, 0, stdout=out)
        assert args[:3] == ["gh", "release", "upload"]
        files = [a for a in args[4:] if not a.startswith("--")]
        self.uploads.append([Path(f).name for f in files])
        if self.failures and self.failures.pop(0):
            landed = files[:self.land_before_failing]
            stubs = files[self.land_before_failing:self.land_before_failing + self.stub_before_failing]
            for path in landed:
                self.add(path)
            for path in stubs:
                self.add(path, state="starter")
            return subprocess.CompletedProcess(args, 1)
        if any(Path(f).name in self.assets for f in files) and "--clobber" not in args:
            return subprocess.CompletedProcess(args, 1)
        for path in files:
            self.add(path)
        return subprocess.CompletedProcess(args, 0)


@pytest.fixture
def paths(tmp_path):
    def make(count):
        result = []
        for index in range(count):
            path = tmp_path / f"{index:03}.manicskin"
            path.write_bytes(f"skin {index}".encode())
            result.append(str(path))
        return result
    return make


def complete(gh, files):
    return all(gh.assets.get(Path(f).name, {}).get("state") == "uploaded" for f in files)


def test_rate_limited_batch_resumes_with_only_missing_assets(monkeypatch, paths):
    gh = FakeGH([True, False], land_before_failing=3)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    files, waits = paths(5), []
    repack_skins.upload(files, "mirror-artist-1", sleep=waits.append)
    assert complete(gh, files)
    assert gh.uploads[1] == ["003.manicskin", "004.manicskin"]
    assert waits == [repack_skins.UPLOAD_BACKOFF[0]]


def test_incomplete_asset_is_deleted_and_sent_again(monkeypatch, paths):
    gh = FakeGH([True, False], land_before_failing=1, stub_before_failing=1)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    files = paths(3)
    repack_skins.upload(files, "mirror-artist-1", sleep=lambda _: None)
    assert gh.deleted == ["001.manicskin"]
    assert gh.uploads[1] == ["001.manicskin", "002.manicskin"]
    assert complete(gh, files)


def test_asset_with_a_different_digest_is_replaced(monkeypatch, paths):
    gh = FakeGH([True, False], land_before_failing=1)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    files = paths(2)
    original = repack_skins.still_to_upload

    def corrupt_then_check(batch, tag):
        gh.assets["000.manicskin"]["digest"] = "sha256:other"
        return original(batch, tag)
    monkeypatch.setattr(repack_skins, "still_to_upload", corrupt_then_check)
    repack_skins.upload(files, "mirror-artist-1", sleep=lambda _: None)
    assert gh.deleted == ["000.manicskin"]
    assert complete(gh, files)


def test_failed_lookup_counts_as_an_attempt(monkeypatch, paths):
    gh = FakeGH([True, False])
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)

    def rate_limited(batch, tag):
        raise subprocess.CalledProcessError(1, ["gh", "release", "view"])
    monkeypatch.setattr(repack_skins, "still_to_upload", rate_limited)
    files = paths(2)
    repack_skins.upload(files, "mirror-artist-1", sleep=lambda _: None)
    assert gh.uploads == [["000.manicskin", "001.manicskin"]] * 2
    assert complete(gh, files)


def test_batches_are_paced(monkeypatch, paths):
    gh = FakeGH([])
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    waits = []
    repack_skins.upload(paths(45), "mirror-artist-1", sleep=waits.append)
    assert [len(batch) for batch in gh.uploads] == [20, 20, 5]
    assert waits == [repack_skins.UPLOAD_PAUSE] * 2


def test_gives_up_after_backoff(monkeypatch, paths):
    gh = FakeGH([True] * 10)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    waits = []
    with pytest.raises(RuntimeError, match="rerun to resume"):
        repack_skins.upload(paths(2), "mirror-artist-1", sleep=waits.append)
    assert waits == list(repack_skins.UPLOAD_BACKOFF)
