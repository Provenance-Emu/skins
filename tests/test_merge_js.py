"""Run the browser merger against the same families and bytes as the catalog job."""
import hashlib
import json
import shutil
import subprocess

import pytest

from .test_merge_variants import CASES, MERGE_FIXTURES, ROOT, members_of, mv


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
