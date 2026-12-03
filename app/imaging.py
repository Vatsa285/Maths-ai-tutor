"""Give the reader and the browser the same metadata-free, upright JPEG."""

from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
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
