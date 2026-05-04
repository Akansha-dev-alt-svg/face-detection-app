import base64
import io
from dataclasses import dataclass
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, UnidentifiedImageError
from skimage import color, data
from skimage.feature import Cascade

from app.schemas import ROI


class FrameDecodeError(ValueError):
    pass


@dataclass(frozen=True)
class DetectionResult:
    image_bytes: bytes
    roi: Optional[ROI]


class FaceDetector:
    max_detection_width = 220

    def __init__(self) -> None:
        self._cascade = Cascade(data.lbp_frontal_face_cascade_filename())

    def detect(self, image: Image.Image) -> Optional[ROI]:
        rgb = image.convert("RGB")
        scale = 1.0
        if rgb.width > self.max_detection_width:
            scale = self.max_detection_width / rgb.width
            detection_height = max(1, int(rgb.height * scale))
            rgb = rgb.resize((self.max_detection_width, detection_height), Image.Resampling.BILINEAR)

        gray = color.rgb2gray(np.asarray(rgb))
        detections = self._cascade.detect_multi_scale(
            gray,
            scale_factor=1.3,
            step_ratio=1.4,
            min_size=(35, 35),
            max_size=(min(rgb.width, rgb.height), min(rgb.width, rgb.height)),
        )
        if len(detections) == 0:
            return None

        detection = max(detections, key=lambda item: item["width"] * item["height"])
        confidence = float(detection.get("confidence", 0.0)) if "confidence" in detection else None
        return ROI(
            x=int(detection["c"] / scale),
            y=int(detection["r"] / scale),
            width=int(detection["width"] / scale),
            height=int(detection["height"] / scale),
            confidence=confidence,
        )


class FrameProcessor:
    def __init__(self, detector: Optional[FaceDetector] = None) -> None:
        self.detector = detector or FaceDetector()

    def process(self, payload: bytes) -> DetectionResult:
        image = decode_frame(payload)
        roi = self.detector.detect(image)
        rendered = draw_roi(image, roi)
        return DetectionResult(image_bytes=encode_jpeg(rendered), roi=roi)


def decode_frame(payload: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(payload)) as image:
            image.load()
            return image.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise FrameDecodeError("Frame payload is not a supported image") from exc


def decode_data_url(value: str) -> bytes:
    if "," in value:
        value = value.split(",", 1)[1]
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as exc:
        raise FrameDecodeError("Frame payload is not valid base64") from exc


def encode_data_url(image_bytes: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode("ascii")


def encode_jpeg(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=82, optimize=True)
    return buffer.getvalue()


def draw_roi(image: Image.Image, roi: Optional[ROI]) -> Image.Image:
    rendered = image.copy()
    if roi is None:
        return rendered

    draw = ImageDraw.Draw(rendered)
    x2 = roi.x + roi.width
    y2 = roi.y + roi.height
    for offset in range(3):
        draw.rectangle(
            [roi.x - offset, roi.y - offset, x2 + offset, y2 + offset],
            outline=(34, 197, 94),
        )
    return rendered
