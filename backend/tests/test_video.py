import io

from PIL import Image

from app.schemas import ROI
from app.video import FrameProcessor, decode_frame, draw_roi, encode_jpeg


class StaticDetector:
    def detect(self, image):
        return ROI(x=10, y=8, width=20, height=18, confidence=1.0)


class EmptyDetector:
    def detect(self, image):
        return None


def make_frame() -> bytes:
    image = Image.new("RGB", (64, 48), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_decode_frame_accepts_png_bytes():
    image = decode_frame(make_frame())

    assert image.size == (64, 48)
    assert image.mode == "RGB"


def test_frame_processor_draws_and_returns_roi():
    result = FrameProcessor(detector=StaticDetector()).process(make_frame())

    assert result.roi == ROI(x=10, y=8, width=20, height=18, confidence=1.0)
    rendered = decode_frame(result.image_bytes)
    assert rendered.getpixel((10, 8)) != (255, 255, 255)


def test_draw_roi_leaves_frame_when_no_roi():
    image = Image.new("RGB", (32, 32), "white")
    rendered = draw_roi(image, None)

    assert encode_jpeg(rendered)
    assert rendered.getpixel((0, 0)) == (255, 255, 255)
