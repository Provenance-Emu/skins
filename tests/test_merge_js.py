"""Run the browser merger against the same families and bytes as the catalog job."""
import hashlib
import json
import shutil
import subprocess

import pytest

from .test_merge_variants import CASES, MERGE_FIXTURES, ROOT, members_of, mv, zip_folder


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node")
@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("item_art", [False, True])
def test_browser_catalog_parity(case, item_art):
    argv = ["node", ROOT / "docs/js/skin/merge-cli.mjs", MERGE_FIXTURES / case]
    if item_art:
        argv.append("--item-art-themes")
    actual = json.loads(subprocess.check_output(argv))
    members, _ = members_of(case)
    result = mv.merge_family(members, item_art)
    assert actual == {
        "kind": result.kind, "info": result.info,
        "files": {n: hashlib.sha256(b).hexdigest() for n, b in result.files.items()},
    }


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node")
def test_state_images_with_same_name_and_different_bytes(tmp_path):
    # Keep frames, inputs and filenames identical so the byte comparison decides.
    case = tmp_path / "family"
    shutil.copytree(MERGE_FIXTURES / "themes-three-colours", case)
    family = json.loads((case / "family.json").read_text())
    family["members"] = family["members"][:2]
    (case / "family.json").write_text(json.dumps(family))
    members = []
    for spec in family["members"]:
        folder = case / "members" / spec["folder"]
        info = json.loads((folder / "info.json").read_text())
        item = info["representations"]["iphone"]["edgeToEdge"]["portrait"]["items"][0]
        item["states"] = {"pressed": {"image": "pressed.png"}}
        item["assets"] = {"small": "shared.png"}
        (folder / "info.json").write_text(json.dumps(info))
        (folder / "shared.png").write_bytes(b"shared")
        (folder / "pressed.png").write_bytes((folder / "bg-edge.png").read_bytes())
        members.append(mv.read_member(spec["entry"], zip_folder(folder)))

    for item_art in (True, False):
        flags = ["--item-art-themes"] if item_art else []
        actual = json.loads(subprocess.check_output(["node", ROOT / "docs/js/skin/merge-cli.mjs", case, *flags]))
        result = mv.merge_family(members, item_art)
        assert actual["kind"] == result.kind == "alt"
        assert actual["info"] == result.info
        item = result.info["altRepresentations"]["iphone"]["edgeToEdge"]["portrait"]["items"][0]
        assert item["assets"]["small"] == "alt__shared.png"
        assert item["states"]["pressed"]["image"] == "alt__pressed.png"
        expected = members[1].files["pressed.png"]
        assert result.files["alt__pressed.png"] == expected
        assert actual["files"]["alt__pressed.png"] == hashlib.sha256(expected).hexdigest()
