"""Share one alias decision between the page and sitemap generators."""
import json
import os
import re
from collections import defaultdict
from pathlib import Path

from content_policy import is_mature
from family_cards import listed
from skin_schema import valid_skin_id


def aliases(skins, assets=None):
    """Only merge public listings backed by identical, verified mirror bytes."""
    if assets is None:
        snapshot = os.environ.get("SKIN_MIRROR_ASSETS")
        if not snapshot:  # Offline previews without release metadata.
            return {}
        assets = json.loads(Path(snapshot).read_text(encoding="utf-8"))
    digests = {asset["browser_download_url"]: asset.get("digest") for asset in assets}
    groups = defaultdict(set)
    for skin in listed(skins):
        sid = skin.get("id", "")
        if not valid_skin_id(sid) or is_mature(skin):
            continue
        digest = digests.get(skin.get("downloadURL"))
        if digest and re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            groups[digest].add(sid)
    # Content IDs are stable across catalog reordering. Always point directly
    # at the smallest active ID so a removed target cannot leave a redirect chain.
    result = {}
    for ids in groups.values():
        target = min(ids)
        result.update({sid: target for sid in ids if sid != target})
    return result
