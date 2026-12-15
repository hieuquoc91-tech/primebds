# Cập nhật giỏ hàng Conic Boulevard

Cách đơn giản nhất: gửi cho Claude trong chat: video/ảnh (đường dẫn file trên máy), loại **bán/thuê**,
diện tích, số PN, giá, tình trạng (**thô / đang hoàn thiện / hoàn thiện / full nội thất**),
pháp lý (**khối B có sổ / chung cư A HĐMB**), tầng, hướng, ghi chú. Claude sẽ chạy lệnh dưới và đẩy lên web.

Tự chạy:

    python _tools/gio_hang.py them --loai ban --dt 84 --pn 2 --gia "2,5 tỷ" --tinh-trang hoan-thien \
        --phap-ly so-hong --khu "Khối B" --tang "Tầng trung" --huong "Đông Nam" \
        --mo-ta "Căn góc, view đại lộ hàng cọ" --video "D:/clip.MOV" --anh "D:/1.jpg" "D:/2.jpg"
    git add -A && git commit -m "Gio hang: them can" && git push

- Video được nén về 720p (~3–6 MB/30 s), ảnh về 1400 px, lưu trong assets/gio-hang/.
- Căn mới thêm luôn lên đầu, cả trên trang Conic (#gio-hang) và trang chủ (3 căn mới nhất).
- Bán/thuê xong: `python _tools/gio_hang.py xong <id>` (id xem trong _tools/gio-hang-conic.json).
- Xoá hẳn: `python _tools/gio_hang.py xoa <id>`.
- Không đưa lên web: tên chủ nhà, số căn cụ thể nếu chủ nhà không muốn, số HĐ, CCCD.
