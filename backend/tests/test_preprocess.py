import numpy as np
import pytest
from PIL import Image

from app.preprocess import INPUT_SIZE, InvalidImage, preprocess
from tests.conftest import encode


def test_output_is_48x48x1_float_in_unit_range(solid_png):
    x = preprocess(solid_png(640, 480, (255, 255, 255)))
    assert x.shape == (48, 48, 1)
    assert x.dtype == np.float32
    assert x.min() == pytest.approx(1.0) and x.max() == pytest.approx(1.0)


def test_black_frame_is_all_zero(solid_png):
    assert preprocess(solid_png(100, 100, (0, 0, 0))).max() == 0.0


def test_colour_is_converted_to_luminance(solid_png):
    # Pure red has ITU-R 601 luma 76 (PIL "L" mode): 76/255 ~= 0.298
    x = preprocess(solid_png(48, 48, (255, 0, 0)))
    assert x.mean() == pytest.approx(76 / 255, abs=1e-3)


def test_non_square_frame_is_centre_cropped_not_squashed():
    # 300x100: left and right 100px are black, centre 100px is white.
    img = Image.new("L", (300, 100), 0)
    img.paste(255, (100, 0, 200, 100))
    x = preprocess(encode(img))
    # After a centre crop only the white middle remains.
    assert x.min() > 0.95


def test_jpeg_is_accepted(solid_png):
    raw = encode(Image.new("RGB", (64, 64), (200, 200, 200)), "JPEG")
    assert preprocess(raw).shape == (INPUT_SIZE, INPUT_SIZE, 1)


@pytest.mark.parametrize("raw", [b"", b"not an image at all", b"\x89PNG\r\n\x1a\n" + b"\x00" * 20])
def test_garbage_raises_invalid_image(raw):
    with pytest.raises(InvalidImage):
        preprocess(raw)


def test_tiny_frame_is_rejected(solid_png):
    with pytest.raises(InvalidImage):
        preprocess(solid_png(8, 8))
