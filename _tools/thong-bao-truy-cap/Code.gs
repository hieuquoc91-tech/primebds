/**
 * PrimeBDS — Thông báo truy cập
 * Mỗi khi có người vào primebds.com: ghi 1 dòng vào Google Sheet và gửi email cho chủ web.
 * Cách cài: xem HUONG-DAN.md cùng thư mục.
 */

const GIO_VN = "Asia/Ho_Chi_Minh";
const TOI_DA_EMAIL_MOI_NGAY = 90; // Gmail thường cho Apps Script gửi ~100 email/ngày

/** Chạy hàm này 1 lần (bấm ▶ Chạy) để cấp quyền, tạo Sheet và nhận email thử. */
function caiDat() {
  const ss = sheet_().getParent();
  MailApp.sendEmail(nguoiNhan_(), "PrimeBDS: đã bật thông báo truy cập",
    "Từ giờ mỗi lượt khách vào primebds.com sẽ có email như thế này.\n\n" +
    "Nhật ký đầy đủ: " + ss.getUrl());
  Logger.log("Xong. Sheet: " + ss.getUrl());
}

function doGet() {
  return ContentService.createTextOutput("PrimeBDS - thong bao truy cap dang chay");
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  if (p.loai === "khach") return baoKhach_(p);
  const lock = LockService.getScriptLock();
  lock.tryLock(10000);
  try {
    const now = new Date();
    const gio = Utilities.formatDate(now, GIO_VN, "HH:mm dd/MM/yyyy");
    const nguon = nguon_(p.ref, p.utm);
    const thietBi = p.mobile === "1" ? "Điện thoại" : "Máy tính";
    const lan = Number(p.lan) > 1 ? "Khách quay lại (lần " + p.lan + ")" : "Khách mới";
    const trang = (p.title || "").slice(0, 150);
    const link = "https://primebds.com" + (p.page || "/");

    sheet_().appendRow([gio, trang, link, nguon, p.ref || "", thietBi, lan, p.screen || "", p.lang || "", p.ua || ""]);

    const props = PropertiesService.getScriptProperties();
    const key = "mail_" + Utilities.formatDate(now, GIO_VN, "yyyyMMdd");
    const daGui = Number(props.getProperty(key) || 0);
    if (daGui < TOI_DA_EMAIL_MOI_NGAY && MailApp.getRemainingDailyQuota() > 3) {
      MailApp.sendEmail(nguoiNhan_(),
        "Có người vào web: " + trang + " (" + nguon + ")",
        "Thời gian: " + gio + "\n" +
        "Trang: " + trang + "\n" + link + "\n" +
        "Đến từ: " + nguon + (p.ref ? " — " + p.ref : "") + "\n" +
        "Thiết bị: " + thietBi + " · " + (p.screen || "") + "\n" +
        lan + "\n\n" +
        "Nhật ký: " + sheet_().getParent().getUrl());
      props.setProperty(key, String(daGui + 1));
    } else if (daGui === TOI_DA_EMAIL_MOI_NGAY) {
      MailApp.sendEmail(nguoiNhan_(), "PrimeBDS: hôm nay đã quá " + TOI_DA_EMAIL_MOI_NGAY + " lượt truy cập",
        "Đã hết giới hạn email trong ngày. Các lượt sau vẫn được ghi vào Sheet: " + sheet_().getParent().getUrl());
      props.setProperty(key, String(daGui + 1));
    }
  } finally {
    lock.releaseLock();
  }
  return ContentService.createTextOutput("ok");
}

/** Khách gửi form đăng ký: email riêng, số điện thoại đứng đầu, có nút gọi; không tính vào giới hạn 90 email/ngày. */
function baoKhach_(p) {
  const so = String(p.phone || "").replace(/[^\d+]/g, "").slice(0, 15);
  const dep = so.replace(/^(\d{4})(\d{3})(\d{3})$/, "$1 $2 $3");
  const gio = Utilities.formatDate(new Date(), GIO_VN, "HH:mm dd/MM/yyyy");
  const ten = String(p.name || "").slice(0, 80), duAn = String(p.project || "").slice(0, 80);
  const link = "https://primebds.com" + (p.page || "/");
  const an = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const dong = [["Họ tên", ten], ["Dự án", duAn]]
    .concat(String(p.ref || "").split(" | ").filter(Boolean).map(s => ["", s]))
    .concat([["Trang", link], ["Lúc", gio]]).map(x => (x[0] ? x[0] + ": " : "") + x[1]);
  MailApp.sendEmail(nguoiNhan_(), "☎ " + dep + " · " + ten + " · " + duAn + " — KHÁCH ĐĂNG KÝ",
    "SỐ ĐIỆN THOẠI: " + dep + "\n\n" + dong.join("\n"), {
      htmlBody: '<p style="font-size:30px;font-weight:700;margin:0 0 14px"><a href="tel:' + an(so) + '">☎ ' + an(dep) + "</a></p>" +
        '<p style="margin:0 0 16px;font-size:17px"><a href="https://zalo.me/' + an(so) + '">Nhắn Zalo cho khách</a></p>' +
        '<p style="font-size:16px;line-height:1.6">' + dong.map(an).join("<br>") + "</p>"
    });
  return ContentService.createTextOutput("ok");
}

function nguon_(ref, utm) {
  if (utm) return utm;
  if (!ref) return "Vào thẳng / mở từ app (Zalo, TikTok, Messenger…)";
  const host = (String(ref).match(/^https?:\/\/([^\/?#]+)/i) || [, ""])[1].toLowerCase();
  if (/primebds\.com$/.test(host)) return "Trang khác trong web";
  if (/google\./.test(host)) return "Google";
  if (/coccoc/.test(host)) return "Cốc Cốc";
  if (/bing\./.test(host)) return "Bing";
  if (/tiktok/.test(host)) return "TikTok";
  if (/facebook|fb\.|messenger/.test(host)) return "Facebook";
  if (/zalo/.test(host)) return "Zalo";
  if (/youtube/.test(host)) return "YouTube";
  return host || "Không rõ";
}

function nguoiNhan_() {
  return Session.getEffectiveUser().getEmail();
}

function sheet_() {
  const props = PropertiesService.getScriptProperties();
  let id = props.getProperty("SHEET_ID");
  let ss;
  if (id) ss = SpreadsheetApp.openById(id);
  else {
    ss = SpreadsheetApp.create("PrimeBDS - Nhat ky truy cap");
    props.setProperty("SHEET_ID", ss.getId());
    ss.getSheets()[0].setName("Truy cap")
      .appendRow(["Thời gian", "Trang", "Link", "Nguồn", "Referrer", "Thiết bị", "Lượt", "Màn hình", "Ngôn ngữ", "Trình duyệt"])
      .setFrozenRows(1);
  }
  return ss.getSheets()[0];
}
