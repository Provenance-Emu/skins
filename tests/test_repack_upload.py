import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import repack_skins  # noqa: E402


class FakeGH:
    """Stands in for `gh`: a release whose uploads fail on chosen attempts."""

    def __init__(self, failures, land_before_failing=0):
        self.failures = list(failures)
        self.land_before_failing = land_before_failing
        self.assets = set()
        self.uploads = []

    def __call__(self, args, **kwargs):
        if args[:3] == ["gh", "release", "view"]:
            return subprocess.CompletedProcess(args, 0, stdout="7\n")
        if args[:2] == ["gh", "api"]:
            return subprocess.CompletedProcess(args, 0, stdout="\n".join(sorted(self.assets)))
        assert args[:3] == ["gh", "release", "upload"]
        files = [Path(a).name for a in args[4:] if not a.startswith("--")]
        self.uploads.append(files)
        if self.failures and self.failures.pop(0):
            self.assets.update(files[:self.land_before_failing])
            return subprocess.CompletedProcess(args, 1)
        duplicates = self.assets.intersection(files)
        if duplicates and "--clobber" not in args:
            return subprocess.CompletedProcess(args, 1)
        self.assets.update(files)
        return subprocess.CompletedProcess(args, 0)


def paths(count):
    return [f"/tmp/build/{index:03}.manicskin" for index in range(count)]


def test_rate_limited_batch_resumes_with_only_missing_assets(monkeypatch):
    gh = FakeGH([True, False], land_before_failing=3)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    waits = []
    repack_skins.upload(paths(5), "mirror-artist-1", sleep=waits.append)
    assert gh.assets == {Path(p).name for p in paths(5)}
    assert gh.uploads[1] == ["003.manicskin", "004.manicskin"]
    assert waits == [repack_skins.UPLOAD_BACKOFF[0]]


def test_batches_are_paced(monkeypatch):
    gh = FakeGH([])
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    waits = []
    repack_skins.upload(paths(45), "mirror-artist-1", sleep=waits.append)
    assert [len(batch) for batch in gh.uploads] == [20, 20, 5]
    assert waits == [repack_skins.UPLOAD_PAUSE] * 2


def test_gives_up_after_backoff(monkeypatch):
    gh = FakeGH([True] * 10)
    monkeypatch.setattr(repack_skins.subprocess, "run", gh)
    waits = []
    with pytest.raises(RuntimeError, match="rerun to resume"):
        repack_skins.upload(paths(2), "mirror-artist-1", sleep=waits.append)
    assert waits == list(repack_skins.UPLOAD_BACKOFF)
