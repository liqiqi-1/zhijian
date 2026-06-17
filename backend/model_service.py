from __future__ import annotations

import base64
import io
import os
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "best.pt"
ANNOTATION_COLOR = (240, 82, 204)
ANNOTATION_TEXT_COLOR = (255, 255, 255)
FONT_CANDIDATES = (
    "ANNOTATION_FONT_PATH",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


class ModelLoadError(RuntimeError):
    pass


class InvalidImageError(ValueError):
    pass


@dataclass
class ModelState:
    loaded: bool
    device: str
    model_path: str
    error: str | None = None


class YoloModelService:
    def __init__(self, model_path: Path = MODEL_PATH) -> None:
        self.model_path = model_path
        self.model: Any | None = None
        self.device = "cpu"
        self.error: str | None = None
        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path.exists():
            self.error = f"Model file not found: {self.model_path}"
            return

        try:
            import torch
            from ultralytics import YOLO

            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = YOLO(str(self.model_path))
        except Exception as exc:  # pragma: no cover - exercised by runtime env
            self.error = str(exc)
            self.model = None

    def state(self) -> ModelState:
        return ModelState(
            loaded=self.model is not None,
            device=self.device,
            model_path=str(self.model_path),
            error=self.error,
        )

    def detect(self, image_bytes: bytes, filename: str) -> dict[str, Any]:
        if not image_bytes:
            raise InvalidImageError("Uploaded file is empty.")
        if self.model is None:
            raise ModelLoadError(self.error or "YOLO model is not loaded.")

        try:
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except UnidentifiedImageError as exc:
            raise InvalidImageError("Uploaded file is not a valid image.") from exc

        started = time.perf_counter()
        results = self.model.predict(image, device=self.device, verbose=False)
        duration_ms = round((time.perf_counter() - started) * 1000)

        result = results[0]
        names = getattr(result, "names", {}) or {}
        detections: list[dict[str, Any]] = []

        for box in result.boxes:
            xyxy = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            detections.append(
                {
                    "label": str(names.get(class_id, class_id)),
                    "confidence": round(confidence * 100, 2),
                    "box": {
                        "x1": round(float(xyxy[0]), 2),
                        "y1": round(float(xyxy[1]), 2),
                        "x2": round(float(xyxy[2]), 2),
                        "y2": round(float(xyxy[3]), 2),
                    },
                }
            )

        max_confidence = max((item["confidence"] for item in detections), default=100.0)
        status = self._status_from_detections(detections)

        return {
            "id": f"ZJ-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}",
            "fileName": filename,
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "status": status,
            "confidence": round(max_confidence),
            "durationMs": duration_ms,
            "detections": detections,
            "summary": self._summary_from_detections(detections, status),
            "image": self._annotated_image(result),
        }

    @staticmethod
    def _status_from_detections(detections: list[dict[str, Any]]) -> str:
        if not detections:
            return "passed"
        max_confidence = max(item["confidence"] for item in detections)
        return "failed" if max_confidence >= 75 else "warning"

    @staticmethod
    def _summary_from_detections(detections: list[dict[str, Any]], status: str) -> str:
        if not detections:
            return "模型未检测到异常目标，建议按业务规则复核原图。"
        labels = sorted({item["label"] for item in detections})
        if status == "failed":
            return f"检测到 {len(detections)} 个高置信目标：{', '.join(labels)}。"
        return f"检测到 {len(detections)} 个待复核目标：{', '.join(labels)}。"

    @staticmethod
    def _annotated_image(result: Any) -> str:
        image = Image.fromarray(result.orig_img[:, :, ::-1]).convert("RGB")
        draw = ImageDraw.Draw(image)
        font = YoloModelService._annotation_font(image.width)
        names = getattr(result, "names", {}) or {}

        for box in result.boxes:
            xyxy = [float(value) for value in box.xyxy[0].tolist()]
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            label = str(names.get(class_id, class_id))
            text = YoloModelService._annotation_text(label, confidence, font)

            x1, y1, x2, y2 = xyxy
            draw.rectangle((x1, y1, x2, y2), outline=ANNOTATION_COLOR, width=3)

            text_box = draw.textbbox((0, 0), text, font=font)
            text_width = text_box[2] - text_box[0]
            text_height = text_box[3] - text_box[1]
            padding_x = 8
            padding_y = 5
            label_height = text_height + padding_y * 2
            label_width = text_width + padding_x * 2
            label_top = max(0, int(y1) - label_height)
            label_left = max(0, min(int(x1), image.width - label_width))

            draw.rectangle(
                (
                    label_left,
                    label_top,
                    label_left + label_width,
                    label_top + label_height,
                ),
                fill=ANNOTATION_COLOR,
            )
            draw.text(
                (label_left + padding_x, label_top + padding_y),
                text,
                fill=ANNOTATION_TEXT_COLOR,
                font=font,
            )

        output = io.BytesIO()
        image.save(output, format="JPEG", quality=90)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"

    @staticmethod
    def _annotation_font(image_width: int) -> ImageFont.ImageFont:
        font_size = max(14, min(28, image_width // 32))
        for candidate in FONT_CANDIDATES:
            font_path = os.getenv(candidate) if candidate == "ANNOTATION_FONT_PATH" else candidate
            if not font_path:
                continue
            try:
                path = Path(font_path)
                if path.exists():
                    return ImageFont.truetype(str(path), font_size)
            except OSError:
                continue
        return ImageFont.load_default()

    @staticmethod
    def _annotation_text(label: str, confidence: float, font: ImageFont.ImageFont) -> str:
        text = f"{label} {confidence:.2f}"
        try:
            font.getbbox(text)
            return text
        except UnicodeEncodeError:
            return f"target {confidence:.2f}"


model_service = YoloModelService()
