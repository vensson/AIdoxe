# Tích hợp Mô hình AI Nhận diện Biển số (PTMLe2)

## 1. Tài nguyên mô hình (sao chép nguyên bản từ PTMLe2)

- **Phát hiện vùng biển số (YOLO11n)**: `D:\SmartParkingSystem\models\detection\best.pt` (5.5 MB)
- **Nhận dạng ký tự (PaddleOCR V2)**: `D:\SmartParkingSystem\models\ocr_2line\inference/`
  - `inference.pdmodel`
  - `inference.pdiparams`
  - `inference.pdiparams.info`
  - `dict_keys.txt` (từ điển 33 ký tự biển số Việt Nam)

> Không huấn luyện lại, không thay thế model và tuyệt đối không chỉnh sửa thư mục gốc `D:\SmartParkingAI`.

## 2. Quy trình suy luận Two-Stage (`backend/app/ai/recognition_service.py`)

1. **Singleton Model Loader**: Nạp YOLO11n và PaddleOCR V2 một lần duy nhất với `threading.Lock`, tái sử dụng trên toàn bộ request, chạy trên CPU (`use_gpu=False`).
2. **Phát hiện vùng biển số**: Chạy `detector.predict(frame, conf=0.35)` lấy toàn bộ bounding box ứng viên, mở rộng biên 4%, cắt crop và phóng đại `2x` bằng nội suy `INTER_CUBIC`.
3. **Đọc 1 dòng & 2 dòng thông minh**:
   - Thử đọc trực tiếp toàn bộ crop (`ONE_LINE` cho ô tô).
   - Thử cắt ngang thành nửa trên/dưới ở 3 tỷ lệ đã kiểm thử từ `PTMLe2/test_camera.py`: **0.43, 0.48, 0.53** (`TWO_LINE` cho xe máy) và ghép bằng dấu gạch nối.
   - Lọc ứng viên hợp lý (`7-10` ký tự chuẩn hóa, tối thiểu `5` chữ số) và chọn kết quả có độ tin cậy cao nhất.
4. **Quy tắc an toàn vận hành**:
   - Không tự động tạo phiên gửi xe chỉ dựa vào confidence.
   - Luôn trả `requires_confirmation: true` để nhân viên xem ảnh, chỉnh sửa OCR nếu cần và bấm xác nhận.
   - Giới hạn dung lượng upload tối đa `10 MB`, xử lý an toàn ảnh hỏng / không có biển số / nhiều biển số.

