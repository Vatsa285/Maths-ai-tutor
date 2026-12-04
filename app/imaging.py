"""Give the reader and the browser the same metadata-free, upright JPEG."""

from io import BytesIO
from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
import numpy as np
from app.errors import Problem

register_heif_opener()
Image.MAX_IMAGE_PIXELS = 24_000_000


def jpeg(image):
    output = BytesIO()
    image.save(output, format="JPEG", quality=85)
    return output.getvalue()


def prepare(data, max_mb=10):
    if len(data) > max_mb * 1024**2:
        raise Problem("large", "Choose a smaller photo, under the upload limit.", 413)
    try:
        with Image.open(BytesIO(data)) as src:
            if src.format not in {"JPEG", "PNG", "HEIF", "WEBP"}:
                raise UnidentifiedImageError()
            if src.width * src.height > Image.MAX_IMAGE_PIXELS:
                raise Problem("pixels", "This image is too large. Crop it to the notebook page.", 413)
            if min(src.size) < 300:
                raise Problem("tiny", "Move closer. The short side needs at least 300 pixels.")
            image = ImageOps.exif_transpose(src).convert("RGB")
        image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        gray = np.array(image.convert("L"), dtype=np.float32)
        lap = gray[1:-1, :-2] + gray[1:-1, 2:] + gray[:-2, 1:-1] + gray[2:, 1:-1] - 4 * gray[1:-1, 1:-1]
        flags = []
        if lap.var() < 18:
            flags.append("blurry")
        if gray.mean() < 55:
            flags.append("dark")
        if gray.std() < 12:
            flags.append("faint_pencil")
        return jpeg(image), flags
    except Image.DecompressionBombError:
        raise Problem("pixels", "Crop the page and upload a smaller image.", 413) from None
    except (OSError, ValueError, UnidentifiedImageError):
        raise Problem(
            "format", "Use a JPEG, PNG, WebP or HEIC notebook photo. You can also type your work.", 415
        ) from None


def rotate(data, degrees):
    with Image.open(BytesIO(data)) as image:
        return jpeg(image.rotate(-degrees, expand=True))


def ink_mask(data):
    with Image.open(BytesIO(data)) as page:
        gray = page.convert("L")
    background = gray.filter(ImageFilter.BoxBlur(max(4, gray.width // 70)))
    ink = np.asarray(background, dtype=np.int16) - np.asarray(gray, dtype=np.int16) > 32
    # Long ruled lines and page margins can otherwise join or widen unrelated words.
    ink[ink.mean(axis=1) > 0.65, :] = False
    ink[:, ink.mean(axis=0) > 0.55] = False
    return ink


def ink_bands(ink, left, right, top=0, bottom=None):
    h, w = ink.shape
    active = np.flatnonzero(ink[top:bottom, left:right].sum(axis=1) >= max(3, w // 230)) + top
    for group in np.split(active, np.flatnonzero(np.diff(active) > max(3, h // 140)) + 1):
        if len(group) and max(3, h // 160) <= group[-1] - group[0] <= h * 0.14:
            yield int(group[0]), int(group[-1]) + 1


def infer_line_box(data, before, after):
    """Locate an omitted box if two nearby rows bracket exactly one column of writing."""
    overlap = min(before[2], after[2]) - max(before[0], after[0])
    if overlap < 0.06 or not 0.01 < after[1] - before[3] < 0.13:
        return None
    ink = ink_mask(data)
    h, w = ink.shape
    left = max(0, int((min(before[0], after[0]) - 0.045) * w))
    right = min(w, int((max(before[2], after[2]) + 0.09) * w))
    bands = list(ink_bands(ink, left, right, round(before[3] * h), round(after[1] * h)))
    if len(bands) != 1:
        return None
    top, bottom = bands[0]
    cols = np.flatnonzero(ink[top:bottom, left:right].any(axis=0))
    if cols[-1] - cols[0] < w * 0.055 or cols[0] <= 1 or cols[-1] >= right - left - 2:
        return None
    return [
        max(0, left + int(cols[0]) - 4) / w,
        max(0, top - 3) / h,
        min(w, left + int(cols[-1]) + 5) / w,
        min(h, bottom + 3) / h,
    ]


def align_to_ink(data, regions):
    """Refine a single column of estimates only when every box matches a distinct ink band."""
    if not regions:
        return
    regions = sorted(regions, key=lambda region: region.bbox[1])
    if any(a.bbox[3] > b.bbox[1] for a, b in zip(regions, regions[1:])):
        return
    ink = ink_mask(data)
    h, w = ink.shape
    left = max(0, int((min(r.bbox[0] for r in regions) - 0.05) * w))
    right = min(w, int((max(r.bbox[2] for r in regions) + 0.08) * w) + 1)
    bands = []
    for top, bottom in ink_bands(ink, left, right):
        mid = (top + bottom - 1) / (2 * h)
        if regions[0].bbox[1] - 0.10 <= mid <= regions[-1].bbox[3] + 0.15:
            bands.append((top, bottom))
    if len(bands) != len(regions):
        return
    aligned = []
    for region, (top, bottom) in zip(regions, bands):
        x0, y0, x1, y1 = region.bbox
        if abs((top + bottom) / (2 * h) - (y0 + y1) / 2) > 0.13:
            return
        lo, hi = max(0, int((x0 - 0.06) * w)), min(w, int((x1 + 0.08) * w) + 1)
        cols = np.flatnonzero(ink[top:bottom, lo:hi].any(axis=0))
        if len(cols) < 3 or cols[-1] - cols[0] < 0.35 * (x1 - x0) * w:
            return
        aligned.append(
            [
                max(0, lo + int(cols[0]) - 4) / w,
                max(0, top - 3) / h,
                min(w, lo + int(cols[-1]) + 5) / w,
                min(h, bottom + 3) / h,
            ]
        )
    for region, box in zip(regions, aligned):
        region.bbox = box
