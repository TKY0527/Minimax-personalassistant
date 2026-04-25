"""Lightweight image-quality and color-feature extraction. These are coarse
heuristics used only to support the agent's reasoning — they are not
diagnostic features in any clinical sense."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageStat


@dataclass
class ImageQuality:
    width: int
    height: int
    mean_brightness: float
    contrast: float
    sharpness: float
    glare_fraction: float
    underexposed_fraction: float
    quality_verdict: str
    quality_notes: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ColorFeatures:
    region: str
    mean_rgb: tuple[float, float, float]
    redness_index: float
    whiteness_index: float
    saturation: float
    pixel_count: int

    def to_dict(self) -> dict:
        d = asdict(self)
        d["mean_rgb"] = list(d["mean_rgb"])
        return d


def _load_rgb(path: str) -> Image.Image:
    img = Image.open(path).convert("RGB")
    if max(img.size) > 1600:
        img.thumbnail((1600, 1600))
    return img


def assess_quality(path: str) -> ImageQuality:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)

    img = _load_rgb(path)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    gray = arr.mean(axis=2)

    brightness = float(gray.mean())
    contrast = float(gray.std())

    gx = np.diff(gray, axis=1)
    gy = np.diff(gray, axis=0)
    sharpness = float(np.sqrt(gx[:, : gy.shape[1]] ** 2 + gy[: gx.shape[0], :] ** 2).mean())

    glare = float((gray > 0.97).mean())
    dark = float((gray < 0.08).mean())

    notes: list[str] = []
    if brightness < 0.18:
        notes.append("image is underexposed")
    elif brightness > 0.82:
        notes.append("image is overexposed")
    if contrast < 0.08:
        notes.append("low contrast — flat illumination")
    if sharpness < 0.02:
        notes.append("low sharpness — possible motion blur or defocus")
    if glare > 0.05:
        notes.append(f"specular glare on {glare * 100:.1f}% of frame")
    if dark > 0.30:
        notes.append(f"{dark * 100:.1f}% of frame in deep shadow")
    if min(img.size) < 480:
        notes.append("low resolution — surface texture may be unreliable")

    if not notes:
        verdict = "adequate"
    elif len(notes) <= 1 and "low resolution" not in notes[0]:
        verdict = "marginal"
    else:
        verdict = "inadequate"

    return ImageQuality(
        width=img.width,
        height=img.height,
        mean_brightness=round(brightness, 3),
        contrast=round(contrast, 3),
        sharpness=round(sharpness, 4),
        glare_fraction=round(glare, 3),
        underexposed_fraction=round(dark, 3),
        quality_verdict=verdict,
        quality_notes=notes,
    )


def _crop_region(img: Image.Image, region: str | None) -> tuple[Image.Image, str]:
    w, h = img.size
    if region in (None, "whole", "full"):
        return img, "whole_frame"
    presets = {
        "center": (0.25, 0.25, 0.75, 0.75),
        "upper": (0.0, 0.0, 1.0, 0.5),
        "lower": (0.0, 0.5, 1.0, 1.0),
        "left": (0.0, 0.0, 0.5, 1.0),
        "right": (0.5, 0.0, 1.0, 1.0),
    }
    box = presets.get(region.lower())
    if box is None:
        return img, "whole_frame"
    return img.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))), region.lower()


def color_features(path: str, region: str | None = None) -> ColorFeatures:
    img = _load_rgb(path)
    crop, label = _crop_region(img, region)
    arr = np.asarray(crop, dtype=np.float32) / 255.0
    r, g, b = arr[..., 0].mean(), arr[..., 1].mean(), arr[..., 2].mean()

    redness = float(r - 0.5 * (g + b))
    max_c = arr.max(axis=2)
    min_c = arr.min(axis=2)
    saturation = float(((max_c - min_c) / np.maximum(max_c, 1e-6)).mean())
    whiteness = float(((min_c > 0.55) & (saturation < 0.18)).mean()) if max_c.size else 0.0

    return ColorFeatures(
        region=label,
        mean_rgb=(round(float(r), 3), round(float(g), 3), round(float(b), 3)),
        redness_index=round(redness, 3),
        whiteness_index=round(whiteness, 3),
        saturation=round(saturation, 3),
        pixel_count=int(arr.shape[0] * arr.shape[1]),
    )


def encode_base64(path: str) -> tuple[str, str]:
    """Return (base64_data, media_type) for the Messages API image source."""
    import base64

    p = Path(path)
    suffix = p.suffix.lower()
    media = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(suffix, "image/jpeg")

    img = _load_rgb(path)
    from io import BytesIO

    buf = BytesIO()
    save_format = "JPEG" if media == "image/jpeg" else media.split("/")[1].upper()
    if save_format == "JPEG":
        img.save(buf, format=save_format, quality=92)
    else:
        img.save(buf, format=save_format)
    return base64.standard_b64encode(buf.getvalue()).decode("utf-8"), media
