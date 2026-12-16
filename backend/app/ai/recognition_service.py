import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.core.logging_config import logger
from app.services.plate_utils import format_plate, infer_vehicle_type_from_plate, is_plausible_vn_plate, normalize_plate

# Ensure Ultralytics & Paddle cache on Drive D before importing them
os.environ.setdefault("YOLO_CONFIG_DIR", settings.YOLO_CONFIG_DIR)
os.environ.setdefault("PADDLE_HOME", settings.PADDLE_HOME)


@dataclass
class PlateCandidate:
    raw_plate: str
    normalized_plate: str
    formatted_plate: str
    confidence: float
    det_confidence: float
    ocr_mode: str
    bbox: List[int]
    suggested_vehicle_type: str


@dataclass
class RecognitionResult:
    success: bool
    status: str  # SUCCESS, LOW_CONFIDENCE, NO_PLATE, ERROR
    raw_plate: Optional[str] = None
    normalized_plate: Optional[str] = None
    formatted_plate: Optional[str] = None
    ocr_mode: str = "NONE"
    confidence: float = 0.0
    det_confidence: float = 0.0
    bbox: Optional[List[int]] = None
    suggested_vehicle_type: Optional[str] = None
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    full_image_path: Optional[str] = None
    crop_image_path: Optional[str] = None
    processing_ms: int = 0
    message: str = ""
    requires_confirmation: bool = True


class PlateRecognitionService:
    """
    Singleton AI service integrating PTMLe2:
    - Detection: YOLO11n (models/detection/best.pt)
    - OCR: PaddleOCR V2 (models/ocr_2line/inference/)
    Loads models once and reuses them across requests.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._infer_lock = threading.Lock()
        self._detector = None
        self._ocr = None
        self._loaded = False
        self._load_error: Optional[str] = None
        self._load_time_ms: int = 0

        models_root = Path(settings.MODELS_DIR)
        self.yolo_path = models_root / "detection" / "best.pt"
        self.ocr_dir = models_root / "ocr_2line" / "inference"
        self.dict_path = self.ocr_dir / "dict_keys.txt"

    def check_model_files(self) -> Dict[str, Any]:
        files = {
            "yolo_best_pt": self.yolo_path.is_file(),
            "ocr_pdmodel": (self.ocr_dir / "inference.pdmodel").is_file(),
            "ocr_pdiparams": (self.ocr_dir / "inference.pdiparams").is_file(),
            "ocr_dict_keys": self.dict_path.is_file(),
        }
        return {
            "all_present": all(files.values()),
            "files": files,
            "yolo_path": str(self.yolo_path),
            "ocr_dir": str(self.ocr_dir),
        }

    def get_status(self) -> Dict[str, Any]:
        file_info = self.check_model_files()
        return {
            "ready": self._loaded and self._detector is not None and self._ocr is not None,
            "loaded": self._loaded,
            "yolo_loaded": self._detector is not None,
            "ocr_loaded": self._ocr is not None,
            "load_time_ms": self._load_time_ms,
            "error": self._load_error,
            "models": file_info,
            "default_confidence_threshold": settings.DEFAULT_CONFIDENCE_THRESHOLD,
        }

    def load_models(self) -> bool:
        if self._loaded and self._detector is not None and self._ocr is not None:
            return True

        with self._lock:
            if self._loaded and self._detector is not None and self._ocr is not None:
                return True

            file_info = self.check_model_files()
            if not file_info["all_present"]:
                self._load_error = f"Thiếu file mô hình AI PTMLe2: {file_info['files']}"
                logger.error(self._load_error)
                return False

            start = time.perf_counter()
            try:
                from ultralytics import YOLO
                from paddleocr import PaddleOCR

                logger.info("Đang nạp mô hình YOLO11n từ %s ...", self.yolo_path)
                detector = YOLO(str(self.yolo_path))

                logger.info("Đang nạp mô hình PaddleOCR V2 từ %s ...", self.ocr_dir)
                ocr = PaddleOCR(
                    det=False,
                    rec=True,
                    use_angle_cls=False,
                    rec_model_dir=str(self.ocr_dir),
                    rec_char_dict_path=str(self.dict_path),
                    det_model_dir=str(self.ocr_dir),
                    cls_model_dir=str(self.ocr_dir),
                    use_gpu=False,
                    show_log=False,
                )

                self._detector = detector
                self._ocr = ocr
                self._loaded = True
                self._load_error = None
                self._load_time_ms = int((time.perf_counter() - start) * 1000)
                logger.info("Nạp thành công mô hình AI PTMLe2 trong %d ms.", self._load_time_ms)
                return True
            except Exception as exc:
                self._load_error = f"Lỗi nạp mô hình AI: {exc}"
                logger.exception("Không thể nạp mô hình AI PTMLe2")
                return False

    def _read_line(self, img) -> Tuple[str, float]:
        if img is None or img.size == 0 or self._ocr is None:
            return "", 0.0
        try:
            result = self._ocr.ocr(img, det=False, cls=False)
            if not result or not result[0]:
                return "", 0.0
            first = result[0][0]
            if not isinstance(first, (list, tuple)) or len(first) < 2:
                return "", 0.0
            text = re.sub(r"[^A-Z0-9.-]", "", str(first[0]).upper())
            return text, float(first[1])
        except Exception as exc:
            logger.warning("OCR line read error: %s", exc)
            return "", 0.0

    def _recognize_cropped_plate(self, plate_img) -> Tuple[str, float, str]:
        """Tái sử dụng thuật toán đọc 1 dòng và chia 2 dòng (0.43, 0.48, 0.53) từ PTMLe2."""
        if plate_img is None or plate_img.size == 0:
            return "", 0.0, "NONE"
        h, w = plate_img.shape[:2]
        if h < 12 or w < 20:
            return "", 0.0, "NONE"

        candidates: List[Tuple[str, float, str]] = []
        raw_fallback: Optional[Tuple[str, float, str]] = None

        text, conf = self._read_line(plate_img)
        if text:
            raw_fallback = (text, conf, "ONE_LINE")
            if is_plausible_vn_plate(text):
                candidates.append((text, conf, "ONE_LINE"))

        for fraction in (0.43, 0.48, 0.53):
            cut = int(h * fraction)
            if cut < 5 or h - cut < 5:
                continue
            top = plate_img[:cut, :]
            bottom = plate_img[cut:, :]
            top_text, top_conf = self._read_line(top)
            bot_text, bot_conf = self._read_line(bottom)
            if not top_text or not bot_text:
                continue
            combined = top_text.rstrip("-.") + "-" + bot_text.lstrip("-.")
            combined_conf = min(top_conf, bot_conf)
            if is_plausible_vn_plate(combined):
                candidates.append((combined, combined_conf, "TWO_LINE"))
            elif raw_fallback is None or combined_conf > raw_fallback[1]:
                raw_fallback = (combined, combined_conf, "TWO_LINE")

        if candidates:
            return max(candidates, key=lambda x: x[1])
        if raw_fallback:
            return raw_fallback
        return "", 0.0, "NONE"

    def _save_image(self, img, subfolder: str, prefix: str) -> Optional[str]:
        try:
            import cv2

            out_dir = Path(settings.UPLOAD_DIR) / subfolder
            out_dir.mkdir(parents=True, exist_ok=True)
            filename = f"{prefix}_{uuid.uuid4().hex[:12]}.jpg"
            full_path = out_dir / filename
            ok = cv2.imwrite(str(full_path), img)
            if ok:
                return f"{subfolder}/{filename}"
            return None
        except Exception as exc:
            logger.warning("Không thể lưu ảnh %s: %s", prefix, exc)
            return None

    def recognize_from_bytes(
        self,
        image_bytes: bytes,
        confidence_threshold: Optional[float] = None,
        save_images: bool = True,
        subfolder: str = "recognitions",
    ) -> RecognitionResult:
        start = time.perf_counter()
        if not image_bytes:
            return RecognitionResult(
                success=False,
                status="ERROR",
                message="Dữ liệu ảnh trống.",
            )

        try:
            import cv2
            import numpy as np

            arr = np.frombuffer(image_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None or frame.size == 0:
                return RecognitionResult(
                    success=False,
                    status="ERROR",
                    processing_ms=int((time.perf_counter() - start) * 1000),
                    message="Ảnh không hợp lệ hoặc bị hỏng, không thể giải mã.",
                )
        except Exception as exc:
            return RecognitionResult(
                success=False,
                status="ERROR",
                processing_ms=int((time.perf_counter() - start) * 1000),
                message=f"Lỗi đọc ảnh: {exc}",
            )

        return self.recognize_from_frame(
            frame=frame,
            confidence_threshold=confidence_threshold,
            save_images=save_images,
            subfolder=subfolder,
        )

    def recognize_from_frame(
        self,
        frame,
        confidence_threshold: Optional[float] = None,
        save_images: bool = True,
        subfolder: str = "recognitions",
    ) -> RecognitionResult:
        import cv2

        start = time.perf_counter()
        threshold = (
            confidence_threshold
            if confidence_threshold is not None
            else settings.DEFAULT_CONFIDENCE_THRESHOLD
        )

        if frame is None or frame.size == 0:
            return RecognitionResult(
                success=False,
                status="ERROR",
                message="Khung hình trống.",
            )

        if not self.load_models():
            return RecognitionResult(
                success=False,
                status="ERROR",
                processing_ms=int((time.perf_counter() - start) * 1000),
                message=self._load_error or "Mô hình AI chưa sẵn sàng.",
            )

        full_rel_path = self._save_image(frame, subfolder, "full") if save_images else None

        try:
            fh, fw = frame.shape[:2]
            with self._infer_lock:
                detections = self._detector.predict(frame, conf=0.35, verbose=False)
                boxes = detections[0].boxes if detections else None

                if boxes is None or len(boxes) == 0:
                    return RecognitionResult(
                        success=False,
                        status="NO_PLATE",
                        full_image_path=full_rel_path,
                        processing_ms=int((time.perf_counter() - start) * 1000),
                        message="Không phát hiện biển số xe trong ảnh.",
                    )

                candidates: List[PlateCandidate] = []
                best_crop = None
                best_score = -1.0

                for i in range(len(boxes)):
                    det_conf = float(boxes.conf[i].item())
                    x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy().astype(int).tolist()
                    bw, bh = x2 - x1, y2 - y1
                    px, py = int(bw * 0.04), int(bh * 0.04)
                    cx1, cy1 = max(0, x1 - px), max(0, y1 - py)
                    cx2, cy2 = min(fw, x2 + px), min(fh, y2 + py)
                    if cx2 <= cx1 or cy2 <= cy1:
                        continue

                    plate_crop = frame[cy1:cy2, cx1:cx2]
                    if plate_crop.size == 0:
                        continue

                    enlarged = cv2.resize(
                        plate_crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC
                    )
                    text, ocr_conf, ocr_mode = self._recognize_cropped_plate(enlarged)
                    norm = normalize_plate(text)
                    formatted = format_plate(text) if text else ""
                    suggested_type = infer_vehicle_type_from_plate(text, ocr_mode)

                    cand = PlateCandidate(
                        raw_plate=text,
                        normalized_plate=norm,
                        formatted_plate=formatted,
                        confidence=round(ocr_conf, 4),
                        det_confidence=round(det_conf, 4),
                        ocr_mode=ocr_mode,
                        bbox=[cx1, cy1, cx2, cy2],
                        suggested_vehicle_type=suggested_type,
                    )
                    candidates.append(cand)

                    # Ưu tiên ứng viên hợp lệ có độ tin cậy cao nhất
                    rank_score = ocr_conf + (0.25 if is_plausible_vn_plate(text) else 0.0)
                    if rank_score > best_score:
                        best_score = rank_score
                        best_crop = plate_crop

            if not candidates:
                return RecognitionResult(
                    success=False,
                    status="NO_PLATE",
                    full_image_path=full_rel_path,
                    processing_ms=int((time.perf_counter() - start) * 1000),
                    message="Phát hiện vùng biển số nhưng không thể cắt ảnh hợp lệ.",
                )

            # Sắp xếp ứng viên tốt nhất lên đầu
            candidates.sort(
                key=lambda c: (is_plausible_vn_plate(c.raw_plate), c.confidence, c.det_confidence),
                reverse=True,
            )
            primary = candidates[0]
            crop_rel_path = (
                self._save_image(best_crop, subfolder, "crop")
                if (save_images and best_crop is not None)
                else None
            )

            elapsed_ms = int((time.perf_counter() - start) * 1000)
            cand_dicts = [
                {
                    "raw_plate": c.raw_plate,
                    "normalized_plate": c.normalized_plate,
                    "formatted_plate": c.formatted_plate,
                    "confidence": c.confidence,
                    "det_confidence": c.det_confidence,
                    "ocr_mode": c.ocr_mode,
                    "bbox": c.bbox,
                    "suggested_vehicle_type": c.suggested_vehicle_type,
                }
                for c in candidates
            ]

            if not primary.raw_plate:
                return RecognitionResult(
                    success=False,
                    status="LOW_CONFIDENCE",
                    ocr_mode=primary.ocr_mode,
                    confidence=primary.confidence,
                    det_confidence=primary.det_confidence,
                    bbox=primary.bbox,
                    candidates=cand_dicts,
                    full_image_path=full_rel_path,
                    crop_image_path=crop_rel_path,
                    processing_ms=elapsed_ms,
                    message="Phát hiện biển số nhưng OCR chưa đọc được ký tự rõ ràng. Vui lòng nhập thủ công.",
                    requires_confirmation=True,
                )

            is_confident = primary.confidence >= threshold and is_plausible_vn_plate(primary.raw_plate)
            status = "SUCCESS" if is_confident else "LOW_CONFIDENCE"
            msg = (
                "Nhận diện thành công. Vui lòng kiểm tra và xác nhận trước khi tạo phiên."
                if is_confident
                else "Độ tin cậy thấp hoặc định dạng biển số chưa chuẩn. Vui lòng kiểm tra và chỉnh sửa thủ công."
            )

            return RecognitionResult(
                success=True,
                status=status,
                raw_plate=primary.raw_plate,
                normalized_plate=primary.normalized_plate,
                formatted_plate=primary.formatted_plate,
                ocr_mode=primary.ocr_mode,
                confidence=primary.confidence,
                det_confidence=primary.det_confidence,
                bbox=primary.bbox,
                suggested_vehicle_type=primary.suggested_vehicle_type,
                candidates=cand_dicts,
                full_image_path=full_rel_path,
                crop_image_path=crop_rel_path,
                processing_ms=elapsed_ms,
                message=msg,
                requires_confirmation=True,
            )
        except Exception as exc:
            logger.exception("Lỗi trong quá trình nhận diện biển số")
            return RecognitionResult(
                success=False,
                status="ERROR",
                full_image_path=full_rel_path,
                processing_ms=int((time.perf_counter() - start) * 1000),
                message=f"Lỗi xử lý AI: {exc}",
            )


class CameraCaptureManager:
    """Quản lý truy cập webcam an toàn (1 kết nối mỗi nguồn, tự động giải phóng)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def capture_single_frame(self, source_uri: str = "0") -> Tuple[Optional[Any], Optional[str]]:
        with self._lock:
            cap = None
            try:
                import cv2

                src: Any = int(source_uri) if str(source_uri).isdigit() else str(source_uri)
                if isinstance(src, int):
                    cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
                    if not cap.isOpened():
                        cap.release()
                        cap = cv2.VideoCapture(src)
                else:
                    cap = cv2.VideoCapture(src)

                if not cap.isOpened():
                    return None, f"Không thể mở camera nguồn '{source_uri}'. Kiểm tra kết nối hoặc quyền truy cập camera."

                # Đọc bỏ 2 frame đầu để ổn định phơi sáng
                frame = None
                for _ in range(3):
                    ok, f = cap.read()
                    if ok and f is not None:
                        frame = f
                if frame is None:
                    return None, "Không đọc được khung hình từ camera."
                return frame, None
            except Exception as exc:
                return None, f"Lỗi camera: {exc}"
            finally:
                if cap is not None:
                    try:
                        cap.release()
                    except Exception:
                        pass


recognition_service = PlateRecognitionService()
camera_manager = CameraCaptureManager()

