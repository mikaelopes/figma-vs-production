"""Pixel comparison with tolerance, grouped into human-readable regions."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


@dataclass
class Region:
    x: int
    y: int
    width: int
    height: int
    pixels: int


@dataclass
class Result:
    mismatch_ratio: float
    regions: list[Region]
    size: tuple[int, int]
    height_delta: int

    def to_dict(self) -> dict:
        d = asdict(self)
        d["mismatch_percent"] = round(self.mismatch_ratio * 100, 3)
        return d


def _load_pair(design: Path, actual: Path) -> tuple[np.ndarray, np.ndarray, int]:
    a = Image.open(design).convert("RGB")
    b = Image.open(actual).convert("RGB")
    if a.width != b.width:  # Figma export at another scale: match widths, keep aspect ratio
        b = b.resize((a.width, round(b.height * a.width / b.width)), Image.LANCZOS)
    height_delta = b.height - a.height
    h = min(a.height, b.height)
    return np.asarray(a.crop((0, 0, a.width, h)), dtype=np.int16), np.asarray(b.crop((0, 0, b.width, h)), dtype=np.int16), height_delta


def compare(design: Path, actual: Path, tolerance: int = 24, min_region_px: int = 40, merge_px: int = 6) -> Result:
    """tolerance: max per-channel difference still considered equal (absorbs anti-aliasing and font rendering).
    min_region_px: ignore specks smaller than this. merge_px: join nearby changes into one region."""
    a, b, height_delta = _load_pair(design, actual)
    mask = np.abs(a - b).max(axis=2) > tolerance
    grown = ndimage.binary_dilation(mask, iterations=merge_px) if merge_px else mask
    labels, _ = ndimage.label(grown)
    regions: list[Region] = []
    for i, sl in enumerate(ndimage.find_objects(labels), start=1):
        if sl is None:
            continue
        own = mask[sl] & (labels[sl] == i)  # real changed pixels, not the dilated halo
        count = int(own.sum())
        if count >= min_region_px:
            ys, xs = np.nonzero(own)
            x0, y0 = sl[1].start + int(xs.min()), sl[0].start + int(ys.min())
            regions.append(Region(x0, y0, int(xs.max() - xs.min()) + 1, int(ys.max() - ys.min()) + 1, count))
    regions = _merge_overlapping(regions)
    regions.sort(key=lambda r: r.pixels, reverse=True)
    counted = sum(r.pixels for r in regions)
    return Result(counted / mask.size, regions, (a.shape[1], a.shape[0]), height_delta)


def _merge_overlapping(regions: list[Region], pad: int = 8) -> list[Region]:
    """Fold touching or nested boxes into one, so a changed heading is one finding, not three."""
    merged = list(regions)
    changed = True
    while changed:
        changed = False
        for i in range(len(merged)):
            for j in range(i + 1, len(merged)):
                a, b = merged[i], merged[j]
                if (a.x - pad <= b.x + b.width and b.x - pad <= a.x + a.width
                        and a.y - pad <= b.y + b.height and b.y - pad <= a.y + a.height):
                    x, y = min(a.x, b.x), min(a.y, b.y)
                    merged[i] = Region(x, y, max(a.x + a.width, b.x + b.width) - x,
                                       max(a.y + a.height, b.y + b.height) - y, a.pixels + b.pixels)
                    del merged[j]
                    changed = True
                    break
            if changed:
                break
    return merged


def render_overlay(actual: Path, result: Result, out: Path) -> Path:
    img = Image.open(actual).convert("RGB")
    if img.width != result.size[0]:
        img = img.resize((result.size[0], round(img.height * result.size[0] / img.width)))
    shade = Image.new("RGB", img.size, (255, 255, 255))
    img = Image.blend(img, shade, 0.45)
    draw = ImageDraw.Draw(img)
    for n, r in enumerate(result.regions, start=1):
        draw.rectangle([r.x - 3, r.y - 3, r.x + r.width + 3, r.y + r.height + 3], outline=(220, 38, 38), width=3)
        draw.rectangle([r.x - 3, r.y - 22, r.x + 22, r.y - 3], fill=(220, 38, 38))
        draw.text((r.x + 3, r.y - 19), str(n), fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
