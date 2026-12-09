"""Image pre-processing for diagnosis (TZ M2, 4.4).

* decode with Pillow (anything Pillow cannot decode is "not an image")
* apply EXIF orientation, then re-encode as JPEG WITHOUT any metadata (EXIF/GPS removed)
* downscale to MAX_STORED_SIDE
* quality checks: too small / too dark / too bright / blurry
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import get_settings

Image.MAX_IMAGE_PIXELS = 60_000_000  # decompression-bomb guard
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "MPO"}


class ImageRejected(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code  # too_large | not_image | unsupported_format


@dataclass
class ProcessedImage:
    jpeg: bytes
    sha256: str
    width: int
    height: int
    quality_issue: str | None  # None | too_small | too_dark | too_bright | blurry


def sharpness_score(gray: Image.Image) -> float:
    """Variance of a 4-neighbour Laplacian on a <=512px grayscale copy (higher = sharper)."""
    g = gray.copy()
    g.thumbnail((512, 512))
    a = np.asarray(g, dtype=np.float32)
    if a.shape[0] < 3 or a.shape[1] < 3:
        return 0.0
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())


def brightness(gray: Image.Image) -> float:
    g = gray.copy()
    g.thumbnail((256, 256))
    return float(np.asarray(g, dtype=np.float32).mean())


def check_quality(img: Image.Image, orig_w: int, orig_h: int) -> str | None:
    s = get_settings()
    if min(orig_w, orig_h) < s.min_image_side:
        return "too_small"
    gray = img.convert("L")
    b = brightness(gray)
    if b < s.quality_min_brightness:
        return "too_dark"
    if b > 250:
        return "too_bright"
    if sharpness_score(gray) < s.quality_min_sharpness:
        return "blurry"
    return None


def process_image(data: bytes) -> ProcessedImage:
    s = get_settings()
    if len(data) > s.max_image_mb * 1024 * 1024:
        raise ImageRejected("too_large")
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as exc:
        raise ImageRejected("not_image") from exc
    if fmt not in ALLOWED_FORMATS:
        raise ImageRejected("unsupported_format")

    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    orig_w, orig_h = img.size
    issue = check_quality(img, orig_w, orig_h)

    if max(img.size) > s.max_stored_side:
        img.thumbnail((s.max_stored_side, s.max_stored_side), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=90, optimize=True)  # no exif= argument -> metadata dropped
    jpeg = out.getvalue()
    return ProcessedImage(
        jpeg=jpeg,
        sha256=hashlib.sha256(jpeg).hexdigest(),
        width=img.size[0],
        height=img.size[1],
        quality_issue=issue,
    )


def combined_sha256(hashes: list[str]) -> str:
    return hashlib.sha256("|".join(sorted(hashes)).encode()).hexdigest()
