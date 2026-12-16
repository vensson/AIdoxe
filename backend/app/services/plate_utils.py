import re
from typing import Optional


def normalize_plate(plate: str) -> str:
    """Chuẩn hóa biển số: in hoa, bỏ mọi ký tự ngoài A-Z và 0-9."""
    if not plate:
        return ""
    return re.sub(r"[^A-Z0-9]", "", plate.strip().upper())


def format_plate(plate: str) -> str:
    """Chuẩn hóa hiển thị biển số VN (giữ nguyên cấu trúc hợp lệ nếu đã có dấu)."""
    if not plate:
        return ""
    cleaned = re.sub(r"[^A-Z0-9.\-]", "", plate.strip().upper())
    norm = normalize_plate(cleaned)
    if "-" in cleaned:
        return cleaned
    # Tự động định dạng cơ bản cho biển số VN phổ biến (7-9 ký tự)
    if len(norm) == 8 and norm[:2].isdigit() and norm[2].isalpha():
        # VD: 30A12345 -> 30A-123.45
        return f"{norm[:3]}-{norm[3:6]}.{norm[6:]}"
    if len(norm) == 9 and norm[:2].isdigit() and norm[2].isalpha():
        # VD: 29H112345 -> 29H1-123.45
        return f"{norm[:4]}-{norm[4:7]}.{norm[7:]}"
    if len(norm) == 7 and norm[:2].isdigit() and norm[2].isalpha():
        # VD: 30A1234 -> 30A-1234
        return f"{norm[:3]}-{norm[3:]}"
    return cleaned or norm


def is_plausible_vn_plate(plate: str) -> bool:
    """Kiểm tra tính hợp lý cơ bản của biển số xe Việt Nam (7-10 ký tự, ít nhất 5 chữ số)."""
    norm = normalize_plate(plate)
    return 7 <= len(norm) <= 10 and sum(c.isdigit() for c in norm) >= 5


def infer_vehicle_type_from_plate(plate: str, ocr_mode: Optional[str] = None) -> str:
    """Gợi ý loại xe dựa trên chế độ OCR hoặc định dạng biển số (chỉ mang tính gợi ý)."""
    if ocr_mode == "TWO_LINE":
        return "MOTORBIKE"
    norm = normalize_plate(plate)
    # Biển xe máy thường có dạng 2 số + 1 chữ + 1 số/chữ + 5 số (9 ký tự, VD 29H112345)
    if len(norm) >= 9 and norm[:2].isdigit() and norm[2].isalpha() and norm[3].isalnum():
        return "MOTORBIKE"
    if ocr_mode == "ONE_LINE":
        return "CAR"
    return "MOTORBIKE"

