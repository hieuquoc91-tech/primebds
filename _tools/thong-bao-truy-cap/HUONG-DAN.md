# Báo email mỗi khi có người vào primebds.com

Mỗi lượt khách vào web, bạn nhận 1 email ghi họ xem trang nào, đến từ đâu (Google, TikTok, Zalo, Facebook…), dùng điện thoại hay máy tính, khách mới hay khách quay lại. Mọi lượt cũng được ghi vào Google Sheet "PrimeBDS - Nhat ky truy cap".

## Cài đặt (làm 1 lần, khoảng 5 phút)

1. Vào https://script.google.com bằng tài khoản Gmail muốn nhận thông báo, bấm **Dự án mới**.
2. Xoá hết code mẫu, dán toàn bộ nội dung file `Code.gs` (cùng thư mục này) vào, bấm 💾 Lưu. Đặt tên dự án: `PrimeBDS Thong bao truy cap`.
3. Ở thanh trên chọn hàm **caiDat**, bấm **▶ Chạy** → **Xem xét quyền** → chọn tài khoản → **Nâng cao** → **Đi tới … (không an toàn)** → **Cho phép**. Bạn sẽ nhận email "đã bật thông báo truy cập".
4. Bấm **Triển khai → Triển khai mới** → biểu tượng ⚙ chọn **Ứng dụng web**:
   - Thực thi với tư cách: **Tôi**
   - Người có quyền truy cập: **Bất kỳ ai**
   
   Bấm **Triển khai**, sao chép **URL ứng dụng web** (dạng `https://script.google.com/macros/s/…/exec`).
5. Dán URL đó vào `visitEndpoint` trong `assets/config.js` (hoặc gửi cho Claude để dán và đưa lên web).

## Không báo khi chính bạn vào web

Trên mỗi điện thoại/máy tính của bạn, mở **https://primebds.com/?toi=1** một lần. Từ đó máy đó không gửi thông báo nữa. Muốn bật lại: mở `https://primebds.com/?toi=0`.

## Lưu ý

- Mỗi lượt vào web chỉ báo 1 lần (khách xem thêm nhiều trang trong cùng lượt không gửi thêm email).
- Bot của Google, Facebook… bị bỏ qua.
- Gmail giới hạn khoảng 100 email/ngày cho Apps Script: quá 90 lượt/ngày thì bạn nhận 1 email báo, các lượt sau chỉ ghi vào Sheet.
- Muốn tắt: xoá URL trong `visitEndpoint` (để `""`).
- Sửa `Code.gs` xong phải **Triển khai → Quản lý triển khai → ✎ → Phiên bản mới** thì mới có hiệu lực.

## Khách đăng ký tư vấn

Khi khách gửi form, web gửi thêm một tin qua kênh này; tiêu đề bắt đầu bằng ☎ và số điện thoại của khách.

- `Code.gs` bản cũ vẫn báo được, tiêu đề dạng "Có người vào web: ☎ 0901 234 567 · Tên · Dự án (KHÁCH ĐĂNG KÝ TƯ VẤN)", nhưng ngày quá 90 lượt truy cập thì không gửi.
- `Code.gs` bản mới gửi email riêng "☎ 0901 234 567 · Tên · Dự án — KHÁCH ĐĂNG KÝ", có nút bấm gọi và nhắn Zalo, không bị giới hạn 90 lượt. Muốn dùng: dán lại `Code.gs`, rồi **Triển khai → Quản lý triển khai → ✎ → Phiên bản mới** (giữ nguyên URL).
