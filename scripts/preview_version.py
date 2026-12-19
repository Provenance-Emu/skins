"""Shared by link health (archive discovery) and the thumbnail generator."""

# Bump when enhanced previews need to be rendered again.
RENDERER_VERSION = 1
MANIFEST = "control-previews.json"


def has_control_art(node):
    if not isinstance(node, dict):
        return False
    for item in node.get("items") or []:
        if not isinstance(item, dict):
            continue
        for path in (("thumbstick", "name"), ("states", "normal", "image"), ("asset", "normal")):
            value = item
            for key in path:
                value = value.get(key) if isinstance(value, dict) else None
            if isinstance(value, str) and value:
                return True
    return any(has_control_art(child) for child in node.values() if isinstance(child, dict))


def stale(entry, controls=False):
    version = entry.get("thumbnailRendererVersion")
    if version is not None:
        return isinstance(version, int) and version < RENDERER_VERSION
    # Avoid overwriting artist-supplied screenshots during the initial migration.
    url = entry.get("thumbnailURL") or ""
    return controls and url.split("?")[0].endswith(f"/{entry.get('id')}.png") and (
        "/releases/download/thumbnails" in url or "/main/thumbnails/" in url)
