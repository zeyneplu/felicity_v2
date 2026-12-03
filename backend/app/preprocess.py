"""Turn an encoded webcam frame into the CNN's input tensor.

Everything happens in memory: the bytes are decoded, converted and returned as
an array. Nothing is written to disk or logged.
"""
import io

import numpy as np
from PIL import Image, UnidentifiedImageError

INPUT_SIZE = 48  # FER-2013 images are 48x48 grayscale
MIN_SIDE = 32  # smaller frames carry too little detail to classify


class InvalidImage(ValueError):
    """The bytes are not a decodable image of usable size."""


def preprocess(raw: bytes) -> np.ndarray:
    """Decode -> grayscale -> centre square crop -> 48x48 -> float32 in [0, 1].

    Returns an array of shape (48, 48, 1).
    """
    try:
        with Image.open(io.BytesIO(raw)) as img:
            img.load()
            gray = img.convert("L")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImage("Could not decode image") from exc

    w, h = gray.size
    if min(w, h) < MIN_SIDE:
        raise InvalidImage(f"Image too small ({w}x{h}); need at least {MIN_SIDE}px per side")

    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    square = gray.crop((left, top, left + side, top + side))
    small = square.resize((INPUT_SIZE, INPUT_SIZE), Image.Resampling.BILINEAR)

    arr = np.asarray(small, dtype=np.float32) / 255.0
    return arr[..., np.newaxis]
