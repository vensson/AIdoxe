# Hướng dẫn Sử dụng SmartParking AI

## 1. Đăng nhập hệ thống
- Truy cập `http://localhost:5173`.
- Đăng nhập bằng tài khoản `admin` / `Admin@123` (hoặc `manager` / `Manager@123`, `staff` / `Staff@123`).

## 2. Quy trình cho Xe vào bãi
1. Mở mục **Xe vào bãi** trên thanh điều hướng bên trái.
2. Nhấn **Tải ảnh xe vào** (hoặc chuyển kết quả từ trang **Giám sát Camera AI**) để AI tự động nhận diện biển số.
3. Kiểm tra lại biển số OCR (có thể sửa tay nếu mờ/lóa), chọn loại xe (Xe máy / Ô tô) và chọn vị trí trống.
4. Nhấn **Xác nhận cho xe vào bãi**. Hệ thống tự động tạo phiên gửi xe, lưu ảnh bằng chứng và đổi trạng thái vị trí sang `Đang sử dụng`.

## 3. Quy trình cho Xe ra & Thu phí
1. Mở mục **Xe ra & Thu phí**.
2. Chọn xe trong danh sách đang gửi, nhập biển số hoặc nhấn **Quét ảnh biển số xe ra bằng AI**.
3. Hệ thống tự động tính thời gian gửi và tiền phí theo bảng giá hiện hành. Có thể nhập tiền miễn giảm nếu có.
4. Chọn phương thức thanh toán (**Tiền mặt**, **Chuyển khoản xác nhận thủ công**, hoặc **Miễn phí**) và nhấn **Xác nhận xe ra & Giải phóng chỗ đỗ**.
5. Xem biên nhận thanh toán. Vị trí đỗ được tự động giải phóng về `Còn trống`.

## 4. Giám sát Camera AI
1. Mở mục **Giám sát Camera AI**.
2. Nhấn **Bật Webcam trực tiếp** để dùng webcam trên trình duyệt (hoặc **Chụp qua Camera Server**, hoặc **Tải ảnh kiểm thử**).
3. Xem ảnh kết quả có vẽ khung Bounding Box, biển số, độ tin cậy và ảnh crop.
4. Nhấn **Chuyển sang Xe vào** hoặc **Chuyển sang Xe ra** để tiếp tục quy trình nghiệp vụ.

## 5. Quản lý Bãi đỗ, Bảng giá, Báo cáo & Nhân sự
- **Sơ đồ bãi đỗ**: Nhấn vào từng ô vị trí để xem xe đang đỗ hoặc khóa/mở bảo trì. Admin/Manager có thể thêm khu vực mới.
- **Bảng giá**: Xem/sửa bảng giá và dùng **Công cụ tính thử phí gửi xe**.
- **Báo cáo & Lịch sử**: Lọc theo thời gian, loại xe, trạng thái và bấm **Xuất CSV** để mở bằng Excel.
- **Nhân viên & Nhật ký hệ thống** (ADMIN/MANAGER): Tạo tài khoản, phân quyền, khóa tài khoản và theo dõi Audit Logs.

