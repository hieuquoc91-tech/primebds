# Hướng dẫn viết Bản tin bất động sản – primebds.com

Mục "Bản tin" (https://primebds.com/ban-tin.html) đăng 3 bài/ngày lúc 7:00, 11:00 và 16:00 (giờ Việt Nam, GMT+7).
Mỗi lần chạy chỉ viết **1 bài**, dựng bằng script, kiểm tra, rồi push lên `main` (GitHub Pages tự cập nhật sau 1–2 phút).

## 1. Khung giờ → loại bài
| Giờ VN | slot | Loại bài |
|---|---|---|
| 7:00 | `sang` | **Điểm tin sáng**: tổng hợp 4–6 tin BĐS/kinh tế đáng chú ý trong 24 giờ qua, mỗi tin 1 mục `<h2>` ngắn 2–4 câu + vì sao đáng chú ý. |
| 11:00 | `trua` | **Tiêu điểm trưa**: 1 sự kiện/chính sách/thời sự nổi bật nhất buổi sáng, giải thích kỹ: chuyện gì, ai bị ảnh hưởng, số liệu, mốc thời gian. |
| 16:00 | `chieu` | **Phân tích chiều**: 1 chủ đề phân tích (lãi suất, giá, nguồn cung, hạ tầng, quy hoạch, pháp lý mua nhà…) có bảng số liệu hoặc ví dụ tính toán bằng code. |

Ưu tiên địa bàn: TP.HCM (gồm cả khu vực Bình Dương, Bà Rịa – Vũng Tàu cũ đã sáp nhập), Đồng Nai (Biên Hòa, Long Thành), rồi cả nước.
Chuyên mục (`category`): `thi-truong`, `chinh-sach`, `ha-tang`, `tai-chinh`, `thoi-su`. Xoay vòng, đừng để 1 chuyên mục chiếm quá nửa số bài trong 7 ngày.

## 2. Tìm tin
- Dùng WebSearch/WebFetch, chỉ lấy tin đăng trong **48 giờ** gần nhất (Điểm tin sáng: 24 giờ).
- Nguồn ưu tiên: VnExpress, Tuổi Trẻ, Thanh Niên, Dân trí, VietnamPlus/TTXVN, Báo Chính phủ (baochinhphu.vn), cổng thông tin TP.HCM (hcmcpv.org.vn, thanhuytphcm.vn), Đồng Nai, Bộ Xây dựng, Ngân hàng Nhà nước, CafeF, VnEconomy, Người Lao Động, Báo Xây dựng, Tiền Phong, Sài Gòn Giải Phóng.
- Mỗi bài **ít nhất 2 nguồn khác nhau**; mọi con số, tên người, chức danh, mốc thời gian phải đọc tận mắt trong nguồn (WebFetch), không lấy từ tóm tắt tìm kiếm.
- Trước khi chọn đề tài: `ls _tools/bai | tail -30` và đọc tiêu đề các bài 7 ngày gần nhất → KHÔNG trùng đề tài (trừ khi có diễn biến mới thật sự, khi đó nói rõ "diễn biến mới").

## 3. Viết (bản quyền & chính xác – bắt buộc)
- **Viết lại hoàn toàn bằng lời của mình.** Không chép câu/đoạn của báo. Trích nguyên văn tối đa 1 câu ngắn (< 20 từ) trong ngoặc kép, ghi rõ ai nói/báo nào.
- **Không dùng ảnh của báo, không dùng ảnh cũ trong `assets/img/`.** Bài nào cũng phải có **ảnh thật đúng nội dung** (không để bìa nền xanh): khai báo 2–3 ảnh trong `"photos"`; ảnh 1 làm ảnh bìa, các ảnh sau tự chèn trước mục `<h2>` thứ 2, thứ 3.
  - **Chọn ảnh trong kho đã duyệt trước:** `python3 -c "import json;[print(x['title'],'|',x['alt'],'|',*x['tags']) for x in json.load(open('_tools/kho-anh.json'))]"`. Chép đúng `title` vào `"commons"` và `alt` vào `"alt"`. Chọn ảnh khớp địa điểm/chủ đề của bài, khác ảnh của 6 bài gần nhất (xem `"photos"` của các bài đó).
  - Kho không có ảnh khớp: WebSearch `site:commons.wikimedia.org <từ khóa ngắn 2–4 từ>`, mở trang `File:` bằng WebFetch để xem mô tả + giấy phép (chỉ CC0 / Public domain / CC BY / CC BY-SA), ghi `"commons": "File:Tên ảnh.jpg"` kèm `"q"`; GitHub Actions tự tải và ghi tác giả + giấy phép. Không chọn bản đồ, sơ đồ, phối cảnh, tranh vẽ, ảnh nước ngoài cho tin trong nước, ảnh có logo sàn môi giới, ảnh có người nhận diện rõ.
  - Luôn ghi `"q"` (từ khóa tiếng Anh đúng chủ đề, vd `"Ho Chi Minh City apartment buildings"`): nếu không tải được ảnh chỉ định, script tự lấy ảnh đúng chủ đề trong kho.
  - `"alt"`: 1 câu mô tả tiếng Việt đúng cái ảnh thể hiện; không gán ảnh minh họa là hiện trường sự kiện.
  - Máy viết bài không có mạng tải ảnh ngoài kho/giọng đọc: lúc `build` sẽ báo "GitHub Actions tự tải…" — bình thường, cứ push.
- **Giọng đọc nam AI** (VieNeu-TTS, giọng Hải Đăng) tự tạo bằng GitHub Actions cho 9 bài mới nhất; trang có thanh "Nghe bài viết". Viết câu rõ ràng, tránh ký hiệu lạ để giọng đọc tự nhiên.
- Không bịa số liệu, không phỏng đoán thành sự thật. Dự báo phải ghi của ai. Thiếu dữ kiện → chọn đề tài khác.
- Không chính trị nhạy cảm, không bình luận về cá nhân/doanh nghiệp theo hướng bôi nhọ, không tin đồn, không "chắc chắn tăng giá", không hứa lợi nhuận.
- Giọng: báo chí, trung lập, dễ hiểu; 600–1.100 từ (Điểm tin sáng có thể 500–800). Có ít nhất 2 mục `<h2>`; nên có bảng hoặc danh sách.
- Cuối bài có khối Góc nhìn: `<div class="goc-nhin"><h2>Góc nhìn PrimeBDS</h2>…</div>` 2–4 câu: tin này có nghĩa gì với người mua nhà để ở/đầu tư. Chỉ khi liên quan thật sự mới gắn link tới trang dự án (`bcons-riverside.html`, `bcons-central-park.html`, `conic-boulevard.html`, `norton-park.html`) hoặc bài viết sẵn có (`tin-tuc.html`). Không quảng cáo lộ liễu.
- Ví dụ tính tiền (trả góp, lãi…) phải chạy bằng python, ghi "tạm tính".
- Không ghi số điện thoại/Zalo trong bài.

## 4. File bài
Tạo **một** file `_tools/bai/<id>.html`, `id = yyyy-mm-dd-hhmm-slug` theo giờ VN của khung đăng (vd `2026-12-06-0700-diem-tin-sang-6-12`). Gợi ý id: `python3 _tools/ban_tin.py new "Tiêu đề"` (dùng giờ hiện tại – sửa hhmm về đúng 0700/1100/1600).

```html
<!--META
{
  "title": "Tiêu đề 20–110 ký tự, rõ thông tin, không giật tít",
  "summary": "Sapo 110–260 ký tự: tóm tắt điều quan trọng nhất.",
  "category": "thi-truong",
  "slot": "sang",
  "published": "2026-12-06T07:00:00+07:00",
  "photos": [
    {"commons": "File:… (title trong _tools/kho-anh.json)", "q": "Ho Chi Minh City apartment buildings", "alt": "Các tòa căn hộ ở khu Đông TP.HCM"},
    {"q": "Long Thanh International Airport construction", "commons": "File:….jpg", "alt": "Công trường sân bay Long Thành"}
  ],
  "tags": ["từ khóa 1", "từ khóa 2"],
  "sources": [
    {"name": "VnExpress", "title": "Tên bài báo (dd/mm/yyyy)", "url": "https://..."},
    {"name": "Báo Chính phủ", "title": "Tên bài (dd/mm/yyyy)", "url": "https://..."}
  ]
}
-->
<p>Đoạn mở đầu…</p>
<h2>…</h2>
<p>…</p>
<div class="goc-nhin"><h2>Góc nhìn PrimeBDS</h2><p>…</p></div>
```
Thân bài chỉ dùng thẻ: p, h2, h3, ul, ol, li, table, tr, th, td, b, strong, i, em, a, blockquote, div.goc-nhin, figure/img (ảnh trong repo), br. Không script/iframe/style.

## 5. Dựng & kiểm tra
```bash
pip install pillow -q 2>/dev/null || true
python3 _tools/ban_tin.py build      # tự check; lỗi thì sửa file bài rồi chạy lại
```
Script tự tạo: `ban-tin/<id>.html`, ảnh `assets/bantin/<id>.jpg`, cập nhật `ban-tin.html`, `ban-tin/luu-tru.html`, `ban-tin/rss.xml`, khối Bản tin trên `index.html`, `sitemap.xml`.
Sau khi push, workflow `.github/workflows/ban-tin.yml` chạy `build --fetch` để tải ảnh web + tạo giọng đọc rồi tự commit "Ban tin: tu dong them anh web va giong doc AI". KHÔNG sửa tay `_tools/anh.json`, `_tools/audio.json`, `assets/bantin/anh/`, `assets/bantin/audio/`.

## 6. Đăng
```bash
git add -A _tools/bai _tools/audio.json ban-tin ban-tin.html assets/bantin index.html sitemap.xml
git commit -m "Ban tin: <tiêu đề không dấu>" -m "Nguon: <báo 1>, <báo 2>" -m "Co-Authored-By: Claude <noreply@anthropic.com>"
git pull --rebase origin main && git push origin HEAD:main
```
Nếu rebase xung đột ở `index.html`/`sitemap.xml`/`ban-tin.html`: lấy bản của origin cho các file đó, chạy lại `python3 _tools/ban_tin.py build`, commit, push.
Máy viết bài bị chặn truy cập primebds.com, nên không curl được. Thay vào đó kiểm tra deploy: `gh api repos/hieuquoc91-tech/primebds/commits/<sha>/check-runs --jq '.check_runs[]|.name+" "+.status+" "+(.conclusion//"")'` (deploy … success là xong).

KHÔNG sửa: `assets/config.js`, `CNAME`, `googleda19ef5e90b90da9.html`, `robots.txt`, các trang dự án (trừ khối giữa `<!-- BANTIN:START -->`/`END` do script ghi), `form-google-sheet/`.
