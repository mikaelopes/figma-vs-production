"""Fetch a frame from Figma as a PNG using the REST API (needs FIGMA_TOKEN)."""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.figma.com/v1"


def _get(url: str, token: str) -> bytes:
    req = urllib.request.Request(url, headers={"X-Figma-Token": token})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def export_frame(file_key: str, node_id: str, out: Path, scale: float = 1.0, token: str | None = None) -> Path:
    token = token or os.environ["FIGMA_TOKEN"]
    query = urllib.parse.urlencode({"ids": node_id, "format": "png", "scale": scale})
    data = json.loads(_get(f"{API}/images/{file_key}?{query}", token))
    if data.get("err"):
        raise RuntimeError(f"Figma export failed: {data['err']}")
    image_url = data["images"][node_id]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_get(image_url, token))
    return out
