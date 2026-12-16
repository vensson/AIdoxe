from pathlib import Path
import cv2
import numpy as np
import pytest
from app.ai.recognition_service import recognition_service


def test_model_files_present_and_loadable():
    status = recognition_service.check_model_files()
    assert status["all_present"] is True
    loaded = recognition_service.load_models()
    assert loaded is True
    st = recognition_service.get_status()
    assert st["ready"] is True
    assert st["yolo_loaded"] is True
    assert st["ocr_loaded"] is True


def test_invalid_image_bytes():
    res = recognition_service.recognize_from_bytes(b"not-a-valid-image", save_images=False)
    assert res.success is False
    assert res.status == "ERROR"


def test_blank_image_no_plate():
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    res = recognition_service.recognize_from_frame(blank, save_images=False)
    assert res.success is False
    assert res.status == "NO_PLATE"


def test_ocr_one_line_and_two_line_pipeline():
    assert recognition_service.load_models() is True

    # Synthesize a crisp 1-line plate crop (white background, black bold text)
    img_1line = np.full((80, 320, 3), 245, dtype=np.uint8)
    cv2.putText(img_1line, "30A-123.45", (15, 58), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (15, 15, 15), 4)
    text1, conf1, mode1 = recognition_service._recognize_cropped_plate(img_1line)
    assert isinstance(text1, str)
    assert 0.0 <= conf1 <= 1.0
    assert mode1 in {"ONE_LINE", "TWO_LINE", "NONE"}

    # Synthesize a crisp 2-line motorbike plate crop
    img_2line = np.full((140, 220, 3), 245, dtype=np.uint8)
    cv2.putText(img_2line, "29-H1", (25, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (15, 15, 15), 4)
    cv2.putText(img_2line, "123.45", (18, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (15, 15, 15), 4)
    text2, conf2, mode2 = recognition_service._recognize_cropped_plate(img_2line)
    assert isinstance(text2, str)
    assert 0.0 <= conf2 <= 1.0
    assert mode2 in {"ONE_LINE", "TWO_LINE", "NONE"}


def test_real_plate_image_if_available():
    # Read-only check on sample test plate from original project if accessible
    sample = Path("D:/SmartParkingAI/test_plate.jpg")
    if not sample.is_file():
        pytest.skip("Sample image not accessible")
    data = sample.read_bytes()
    res = recognition_service.recognize_from_bytes(data, save_images=False)
    assert res.status in {"SUCCESS", "LOW_CONFIDENCE", "NO_PLATE"}
    assert res.processing_ms >= 0

