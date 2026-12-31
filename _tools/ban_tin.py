#!/usr/bin/env python3
"""Dựng mục BẢN TIN BẤT ĐỘNG SẢN cho primebds.com (HTML tĩnh, GitHub Pages).

Nguồn bài: _tools/bai/<id>.html — mỗi file = 1 khối META (JSON) + thân bài HTML.
    id = yyyy-mm-dd-hhmm-slug  (vd 2026-12-05-0700-lai-suat-vay-mua-nha-thang-12)

Lệnh:
    python3 _tools/ban_tin.py check            # chỉ kiểm tra các bài nguồn
    python3 _tools/ban_tin.py build            # kiểm tra + dựng lại toàn bộ
    python3 _tools/ban_tin.py new "Tiêu đề"    # in ra id gợi ý theo giờ VN hiện tại

build tạo/ghi đè:
    ban-tin/<id>.html          trang bài
    assets/bantin/<id>.jpg      ảnh bìa 1200x675 (tự vẽ, không dùng ảnh báo khác)
    ban-tin.html                trang danh sách kiểu báo điện tử
    ban-tin/luu-tru.html        lưu trữ toàn bộ bài theo tháng
    ban-tin/rss.xml             RSS
    index.html                  khối "Bản tin" giữa <!-- BANTIN:START --> … <!-- BANTIN:END -->
    sitemap.xml                 các URL bản tin
Chỉ dùng thư viện chuẩn + Pillow (pip install pillow nếu thiếu).
"""
import hashlib, html, json, os, re, sys, unicodedata, datetime as dt
from html.parser import HTMLParser
from xml.sax.saxutils import escape as xesc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_tools", "bai")
OUT = os.path.join(ROOT, "ban-tin")
IMG = os.path.join(ROOT, "assets", "bantin")
FONTS = os.path.join(ROOT, "_tools", "fonts")
SITE = "https://primebds.com"
VN = dt.timezone(dt.timedelta(hours=7))

CATS = {
    "thi-truong": ("Thị trường", "#1f8fb8"),
    "chinh-sach": ("Chính sách – Pháp lý", "#a8731b"),
    "ha-tang":    ("Hạ tầng – Quy hoạch", "#2e7d4f"),
    "tai-chinh":  ("Tài chính – Lãi suất", "#b3541e"),
    "thoi-su":    ("Thời sự", "#c0392b"),
}
SLOTS = {"sang": "Điểm tin sáng", "trua": "Tiêu điểm trưa", "chieu": "Phân tích chiều"}
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
e = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- tiện ích
def slugify(s, n=70):
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:n].rstrip("-")


def now_vn():
    return dt.datetime.now(VN)


def fmt_dt(d, long=True):
    if long:
        return f"{THU[d.weekday()]}, {d:%d/%m/%Y}, {d:%H:%M} (GMT+7)"
    return f"{d:%H:%M} · {d:%d/%m/%Y}"


def parse_dt(s):
    d = dt.datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=VN)


class TagCheck(HTMLParser):
    VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "col"}

    def __init__(self):
        super().__init__(); self.stack = []; self.err = []; self.hrefs = []; self.srcs = []; self.text = []

    def handle_starttag(self, t, a):
        a = dict(a)
        if t in ("script", "iframe", "style", "form", "object", "embed"):
            self.err.append(f"không được dùng thẻ <{t}> trong thân bài")
        if t == "a" and a.get("href"): self.hrefs.append(a["href"])
        if t == "img":
            self.srcs.append(a.get("src", ""))
            if not a.get("alt"): self.err.append("ảnh thiếu alt")
        if t not in self.VOID: self.stack.append(t)

    def handle_endtag(self, t):
        if t in self.VOID: return
        if not self.stack or self.stack[-1] != t:
            self.err.append(f"thẻ đóng </{t}> không khớp (đang mở: {self.stack[-1:] or 'không có'})")
            if t in self.stack:
                while self.stack and self.stack.pop() != t: pass
        else:
            self.stack.pop()

    def handle_data(self, d): self.text.append(d)


# ---------------------------------------------------------------- đọc bài nguồn
def load(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"\s*<!--META\s*(\{.*?\})\s*-->\s*(.*)\Z", raw, re.S)
    if not m: raise ValueError("thiếu khối <!--META {...} --> ở đầu file")
    meta = json.loads(m.group(1)); body = m.group(2).strip()
    meta["id"] = os.path.splitext(os.path.basename(path))[0]
    meta["body"] = body
    return meta


def check(meta):
    errs = []; idv = meta["id"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]{3,80}", idv):
        errs.append("tên file phải dạng yyyy-mm-dd-hhmm-slug-khong-dau")
    for k in ("title", "summary", "category", "published", "sources"):
        if not meta.get(k): errs.append(f"META thiếu '{k}'")
    if errs: return errs
    if meta["category"] not in CATS: errs.append(f"category phải là một trong {list(CATS)}")
    if meta.get("slot") and meta["slot"] not in SLOTS: errs.append(f"slot phải là một trong {list(SLOTS)}")
    if not 20 <= len(meta["title"]) <= 110: errs.append("title nên dài 20–110 ký tự")
    if not 110 <= len(meta["summary"]) <= 260: errs.append("summary (sapo) nên dài 110–260 ký tự")
    try:
        d = parse_dt(meta["published"])
        if idv[:15] != f"{d:%Y-%m-%d-%H%M}": errs.append("published không khớp ngày giờ trong tên file")
    except Exception as x:
        errs.append(f"published sai định dạng ISO: {x}")
    src = meta["sources"]
    if not isinstance(src, list) or len(src) < 2:
        errs.append("cần ít nhất 2 nguồn tham khảo")
    else:
        for s in src:
            if not (isinstance(s, dict) and s.get("name") and s.get("title") and str(s.get("url", "")).startswith("http")):
                errs.append("mỗi nguồn cần name, title, url (http…)")
    cp = meta.get("cover_photo")
    if cp and not os.path.isfile(os.path.join(ROOT, cp)):
        errs.append(f"cover_photo không tồn tại: {cp}")
    ph = meta.get("photos", [])
    if not isinstance(ph, list) or len(ph) > 4:
        errs.append("photos phải là danh sách tối đa 4 ảnh")
    else:
        for p in ph:
            if not (isinstance(p, dict) and (p.get("q") or p.get("commons")) and p.get("alt")):
                errs.append('mỗi ảnh cần "q" (từ khóa tiếng Anh) hoặc "commons" ("File:…") và "alt" (mô tả tiếng Việt)')
            elif p.get("commons") and not str(p["commons"]).startswith("File:"):
                errs.append('"commons" phải dạng "File:Tên ảnh.jpg"')
    p = TagCheck(); p.feed(meta["body"]); p.close()
    errs += p.err
    if p.stack: errs.append(f"thẻ chưa đóng: {p.stack}")
    for h in p.hrefs:
        if h.startswith(("http://", "https://", "mailto:", "tel:", "#")): continue
        f = h.split("#")[0].split("?")[0]
        if f and not os.path.isfile(os.path.join(ROOT, f)): errs.append(f"link nội bộ hỏng: {h}")
    for s in p.srcs:
        if s.startswith("http"): errs.append(f"chỉ dùng ảnh trong repo, không nhúng ảnh ngoài: {s}")
        elif not os.path.isfile(os.path.join(ROOT, s)): errs.append(f"ảnh không tồn tại: {s}")
    words = len(re.findall(r"\w+", " ".join(p.text)))
    if words < 400: errs.append(f"thân bài quá ngắn ({words} từ, cần ≥ 400)")
    if "<h2" not in meta["body"]: errs.append("thân bài cần ít nhất một <h2>")
    meta["_words"] = words
    return errs


# ---------------------------------------------------------------- ảnh web có giấy phép tự do
# META "photos": [{"q": "từ khóa tiếng Anh", "alt": "mô tả tiếng Việt", "commons": "File:Tên.jpg" (tuỳ chọn)}]
# Ảnh 1 = ảnh bìa, các ảnh sau chèn vào thân bài. Chỉ tải khi chạy `build --fetch` (GitHub Actions có mạng);
# đã tải thì lưu vào assets/bantin/anh/ + _tools/anh.json (tác giả, giấy phép) và dùng lại mãi.
ANH = os.path.join(IMG, "anh")
ANH_DB = os.path.join(ROOT, "_tools", "anh.json")
AUD = os.path.join(IMG, "audio")
AUD_DB = os.path.join(ROOT, "_tools", "audio.json")
AUD_KEEP = 9          # chỉ giữ giọng đọc mp3 của 9 bài mới nhất (bài cũ dùng giọng trình duyệt)
VOICE = "Hải Đăng"    # giọng nam miền Bắc có sẵn của VieNeu-TTS v3 Turbo (Apache-2.0)
VOICE_FROM = "2026-12-25-1100"  # chạy thử: chỉ bài từ mốc này dùng VOICE; mp3 giọng cũ của bài trước đó giữ nguyên
UA = {"User-Agent": "PrimeBDS-news/1.0 (https://primebds.com; static news site)"}
BAD_WORDS = re.compile(r"map|logo|diagram|flag|chart|coat.of.arms|seal|icon|banner|poster|plan\b|svg|location", re.I)
OK_LIC = re.compile(r"^(cc[ -]?by(-sa)?[ -]?\d|cc0|public domain|pd|pdm|by|by-sa)", re.I)


def jload(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d


def jsave(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)


def strip_tags(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def http_json(url):
    import urllib.request
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def commons_candidates(q=None, title=None):
    import urllib.parse
    p = dict(action="query", format="json", prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=1600)
    if title: p["titles"] = title
    else: p.update(generator="search", gsrsearch=q + " filetype:bitmap", gsrnamespace=6, gsrlimit=20)
    r = http_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    out = []
    for pg in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        if "imageinfo" not in pg: continue
        i = pg["imageinfo"][0]; md = i.get("extmetadata", {})
        g = lambda k: (md.get(k) or {}).get("value", "")
        out.append(dict(title=pg["title"], w=i["width"], h=i["height"], mime=i.get("mime", ""),
                        dl=i.get("thumburl") or i["url"], page=i.get("descriptionurl", ""),
                        license=strip_tags(g("LicenseShortName")), license_url=g("LicenseUrl"),
                        nonfree=str(g("NonFree")).lower() == "true",
                        author=strip_tags(g("Artist"))[:70] or "Không rõ tác giả", src="Wikimedia Commons"))
    return out


def good(c, used, strict=True):
    if c["nonfree"] or c["page"] in used or not OK_LIC.match(c["license"] or ""): return False
    if strict:
        if "jpeg" not in c["mime"] or c["w"] < 1200 or not (1.2 <= c["w"] / max(c["h"], 1) <= 2.3): return False
        if BAD_WORDS.search(c["title"]): return False
    return True


def download(c, out):
    import urllib.request, io
    from PIL import Image
    raw = urllib.request.urlopen(urllib.request.Request(c["dl"], headers=UA), timeout=60).read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > 1600: im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, "JPEG", quality=80, optimize=True, progressive=True)
    return im.size


# Kho ảnh thật đã duyệt bằng mắt (_tools/kho-anh.json, file trong assets/bantin/anh/kho-*.jpg): bài nào cũng có ảnh, không còn bìa nền xanh.
KHO = jload(os.path.join(ROOT, "_tools", "kho-anh.json"), [])
PHOTO_FROM = "2026-12-31-1100"  # bài từ mốc này luôn có ảnh thật; bài cũ giữ nguyên, không tìm lại (tìm lại mỗi lần dựng làm kho ảnh chặn lỗi 429)
CHU_DE = {  # chủ đề → từ nhận biết trong từ khóa ảnh / tiêu đề / thẻ của bài
    "metro": r"metro|đường sắt đô thị|\btod\b|nhà ga", "cao-toc": r"expressway|highway|viaduct|cao tốc|vành đai|đường trên cao|quốc lộ",
    "cau": r"bridge|\bcầu (?!thủ|toàn|về|nhà|đầu)", "giao-thong": r"traffic|kẹt xe|ùn tắc|giao thông|đi lại",
    "can-ho": r"apartment|condo|residential|high-rise|căn hộ|chung cư|cao tầng", "noxh": r"social housing|nhà ở xã hội|noxh",
    "nha-pho": r"shophouse|street house|townhouse|alley|nhà phố|mặt tiền|mặt bằng|nhà trọ|hẻm", "xay-dung": r"construction|crane|xây dựng|thi công|khởi công|công trường",
    "tien": r"banknote|money|\bbank|lãi suất|\bvay\b|ngân hàng|trả góp|tín dụng|\bthuế|\btiền\b", "phap-ly": r"government|city hall|assembly|\bluật|nghị quyết|nghị định|dự thảo|ubnd|sổ hồng|pháp lý",
    "trung-tam": r"skyline|downtown|aerial|quận 1|trung tâm", "thu-thiem": r"thu thiem|thủ thiêm", "khu-dong": r"thu duc|thủ đức|thao dien|khu đông",
    "binh-duong": r"binh duong|di an\b|bình dương|dĩ an|thuận an", "dong-nai": r"dong nai|bien hoa|long thanh|đồng nai|biên hòa|long thành",
    "cong-nghiep": r"industrial|factory|warehouse|khu công nghiệp|nhà xưởng", "cang": r"container|\bport\b|\bcảng", "vung-ven": r"suburb|farmland|countryside|rice field|đất nền|nông nghiệp|thổ cư|vùng ven",
    "bien": r"beach|can gio|vung tau|cần giờ|vũng tàu|nghỉ dưỡng", "ha-noi": r"hanoi|hà nội", "san-bay": r"airport|sân bay"}


def chu_de(txt):
    return {k for k, rx in CHU_DE.items() if re.search(rx, txt, re.I)}


def anh_kho(m, p, db, trong_bai, bat_buoc):
    """Chọn ảnh trong kho: đúng chủ đề trước, rồi tới ảnh lâu chưa dùng."""
    muon = chu_de(f"{p.get('q', '')} {p.get('alt', '')}"); bai = chu_de(" ".join([m["title"], m["summary"]] + list(m.get("tags") or [])))
    lan = {}                                                     # trang ảnh → bài gần nhất đã dùng
    for k, v in db.items():
        b = k.split("#")[0]
        if b != m["id"]: lan[v["page"]] = max(lan.get(v["page"], ""), b)
    bai_cu = sorted({k.split("#")[0] for k in db if k.split("#")[0] != m["id"]}, reverse=True)
    gan, sat = set(bai_cu[:18]), set(bai_cu[:6])                 # 6 bài sát nhất: tránh lặp; 18 bài: trừ điểm
    noi = {"ha-noi", "bien", "binh-duong", "dong-nai", "thu-thiem"}  # ảnh gắn địa danh: chỉ hợp khi bài nói tới nơi đó
    ds = []
    for x in KHO:
        t = set(x["tags"]); cu = lan.get(x["page"], "")
        if x["page"] in trong_bai or not os.path.isfile(os.path.join(ROOT, x["file"])): continue
        lac = bool(t & noi) and not t & noi & (muon | bai) and "TP.HCM" not in x["alt"]
        dung = bool(t & muon) and not lac
        if not bat_buoc and not dung: continue
        d = 3 * len(t & muon) + len(t & bai) - 2 * (cu in gan) - 4 * lac
        ds.append((0 if dung and cu not in sat else 1 if dung else 2 if t & bai and not lac else 3, -d, cu, x["file"], x))
    return min(ds, key=lambda z: z[:4])[4] if ds else None


def resolve_photos(m, fetch):
    """Gắn m['_photos'] = [{file, alt, author, license, license_url, page, src, w, h}] cho các ảnh đã có / tải được."""
    db = jload(ANH_DB, {}); res = []; moi = m["id"] >= PHOTO_FROM
    used = {v["page"] for k, v in db.items() if not k.startswith(m["id"] + "#")}
    ds = list(m.get("photos") or []) or ([{}] if moi else [])
    for i, p in enumerate(ds):
        key = f"{m['id']}#{i}"; ent = db.get(key); want = p.get("commons") or p.get("q") or ""
        if ent and ent.get("want") != want: ent = None   # bài đổi ảnh → tìm lại
        if not ent and moi:
            tk = next((x for x in KHO if p.get("commons") and x["title"] == p["commons"] and x["page"] not in {r["page"] for r in res}), None)
            if tk: ent = dict({x: tk[x] for x in ("file", "title", "author", "license", "license_url", "page", "src", "w", "h", "alt")}, want=want)
            elif fetch and p.get("commons"):             # ảnh người viết chỉ định đích danh trên Wikimedia Commons
                try:
                    pick = next((c for c in commons_candidates(title=p["commons"]) if good(c, used, strict=False)), None)
                    if pick:
                        rel = f"assets/bantin/anh/{m['id'][:15]}-{i + 1}-{slugify(p.get('q') or pick['title'], 40)}.jpg"
                        w, h = download(pick, os.path.join(ROOT, rel))
                        ent = dict(file=rel, want=want, w=w, h=h, **{k: pick[k] for k in ("title", "author", "license", "license_url", "page", "src")})
                except Exception as x:
                    print(f"   ! lỗi tải ảnh {p['commons']}: {x}")
            if not ent:                                  # còn lại: kho ảnh đã duyệt; ảnh đầu (bìa) bắt buộc phải có
                k = anh_kho(m, p, db, {r["page"] for r in res}, bat_buoc=not res)
                if k: ent = dict({x: k[x] for x in ("file", "title", "author", "license", "license_url", "page", "src", "w", "h", "alt")}, want=want)
            if ent and fetch:
                db[key] = ent; used.add(ent["page"]); jsave(ANH_DB, db)
                print(f"   + ảnh {i + 1}: {ent['title']} ({ent['license']}, {ent['author']})")
            elif not ent: print(f"   · bỏ qua ảnh {i + 1}: kho chưa có ảnh đúng chủ đề “{want}”")
        if ent and os.path.isfile(os.path.join(ROOT, ent["file"])):
            res.append(dict(ent, alt=ent.get("alt") or p.get("alt") or m["title"]))  # ảnh kho dùng mô tả đúng của chính ảnh đó
    m["_photos"] = res


def credit(ph):
    lic = e(ph["license"])
    if ph.get("license_url"): lic = f'<a href="{e(ph["license_url"])}" target="_blank" rel="noopener nofollow license">{lic}</a>'
    return (f'Ảnh: <a href="{e(ph["page"])}" target="_blank" rel="noopener nofollow">{e(ph["author"])}</a>'
            f' / {e(ph["src"])}, {lic}')


def fig(ph, lazy=True):
    return (f'<figure class="bt-fig"><img src="{ph["file"]}" alt="{e(ph["alt"])}" width="{ph["w"]}" height="{ph["h"]}"'
            f'{" loading=\"lazy\"" if lazy else ""}><figcaption>{e(ph["alt"])}. <span>{credit(ph)}</span></figcaption></figure>')


def body_with_photos(m):
    b = m["body"]; extra = m["_photos"][1:]
    if not extra: return b
    pos = [x.start() for x in re.finditer(r"<h2", b) if 'goc-nhin' not in b[max(0, x.start() - 60):x.start()]]
    slots = pos[1:1 + len(extra)]                       # trước h2 thứ 2, thứ 3…
    for ph, at in sorted(zip(extra, slots), key=lambda t: -t[1]):
        b = b[:at] + fig(ph) + "\n" + b[at:]
    for ph in extra[len(slots):]:                        # thiếu h2 → đặt trước khối Góc nhìn / cuối bài
        k = b.find('<div class="goc-nhin"'); k = k if k >= 0 else len(b)
        b = b[:k] + fig(ph) + "\n" + b[k:]
    return b


# ---------------------------------------------------------------- giọng đọc AI (nam)
class Speech(HTMLParser):
    BLOCK = {"p", "li", "h2", "h3", "blockquote", "tr", "div"}

    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0; self.row = []; self.cell = None

    def handle_starttag(self, t, a):
        if t in ("figure", "figcaption"): self.skip += 1
        if t in ("td", "th"): self.cell = []

    def handle_endtag(self, t):
        if t in ("figure", "figcaption"): self.skip -= 1
        elif t in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(self.cell).strip()); self.cell = None
        elif t == "tr":
            self.out.append(", ".join(c for c in self.row if c) + "."); self.row = []
        elif t in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        if self.skip: return
        if self.cell is not None: self.cell.append(d)
        else: self.out.append(d)


def speak_norm(s):
    R = [(r"TP\.\s?HCM|TPHCM|TP HCM", "Thành phố Hồ Chí Minh"), (r"\bBĐS\b", "bất động sản"), (r"\bCĐT\b", "chủ đầu tư"),
         (r"\bNHNN\b", "Ngân hàng Nhà nước"), (r"m²|m2\b", " mét vuông"), (r"(\d)\s*[–-]\s*(\d)", r"\1 đến \2"),
         (r"≈|~", "khoảng "), (r"/năm", " một năm"), (r"/tháng", " một tháng"), (r"/m²", " một mét vuông"),
         (r"\b([1-9])/([2-9])\b(?!/)", r"\1 phần \2"), (r"(\d)\s*%", r"\1 phần trăm"), (r"\btr\b", "triệu"),
         (r"\bPrimeBDS\b", "Prime B Đ S"), (r"→", ", "), (r"[•·|#*]", " "), (r"\s*\n\s*", "\n"), (r"[ \t]{2,}", " ")]
    s = html.unescape(s)
    s = re.sub(r"\((\d{1,2}/\d{1,2}(?:/\d{4})?)\b", r"(ngày \1", s)  # "(24/12)" → đọc là ngày, không phải phân số
    for a, b in R: s = re.sub(a, b, s)
    return s.strip()


def speech_text(m):
    p = Speech(); p.feed(m["body"]); p.close()
    body = re.sub(r"\n{2,}", "\n", "".join(p.out))
    txt = f"Bản tin bất động sản Prime B Đ S. {m['title']}.\n{m['summary']}\n{body}\nBản tin do Prime B Đ S tổng hợp từ các nguồn báo chí được ghi cuối bài. Cảm ơn quý vị đã lắng nghe."
    return speak_norm(txt)


_tts = None


def make_audio(m):
    """Đọc bài bằng VieNeu-TTS (chạy ngay trên máy, không gọi dịch vụ ngoài) → mp3; trả về số giây."""
    global _tts
    import subprocess
    if _tts is None:  # nạp model 1 lần cho mọi bài
        from vieneu import Vieneu
        _tts = Vieneu()
    os.makedirs(AUD, exist_ok=True)
    out = os.path.join(AUD, m["id"] + ".mp3"); wav = out + ".tmp.wav"; tmp = out + ".tmp.mp3"
    try:
        _tts.save(_tts.infer(speech_text(m), voice=VOICE), wav)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-18:TP=-2", "-ac", "1", "-ar", "24000", "-b:a", "40k", tmp], check=True)
        os.replace(tmp, out)  # chỉ thay mp3 cũ khi bản mới đã xong
    finally:
        for f in (wav, tmp):
            if os.path.exists(f): os.remove(f)
    return round(os.path.getsize(out) * 8 / 40000)


def resolve_audio(allm, fetch):
    db = jload(AUD_DB, {}); keep = {m["id"] for m in allm[:AUD_KEEP]}
    for m in allm:
        f = os.path.join(AUD, m["id"] + ".mp3")
        if m["id"] not in keep:
            if os.path.isfile(f): os.remove(f)
            db.pop(m["id"], None); continue
        if m["id"] < VOICE_FROM and m["id"] in db and os.path.isfile(f): continue
        sig = hashlib.md5((VOICE + speech_text(m)).encode()).hexdigest()[:12]
        if fetch and (not os.path.isfile(f) or db.get(m["id"], {}).get("sig") != sig):
            try:
                db[m["id"]] = {"sec": make_audio(m), "sig": sig}; print(f"   + giọng đọc: {m['id']} ({db[m['id']]['sec']} giây)")
            except Exception as x:
                print(f"   ! lỗi tạo giọng đọc {m['id']}: {x}")
    for k in list(db):
        if k not in keep: db.pop(k)
    jsave(AUD_DB, db)
    for m in allm:
        ok = m["id"] in db and os.path.isfile(os.path.join(AUD, m["id"] + ".mp3"))
        m["_audio"] = (f"assets/bantin/audio/{m['id']}.mp3", db[m["id"]]["sec"]) if ok else None


def listen_bar(m, mast=False):
    a = m.get("_audio"); mins = max(1, round((a[1] if a else m["_words"] / 2.6) / 60))
    src = f' data-src="{a[0]}"' if a else ""
    if mast:
        return (f'<div class="bt-listen bt-listen-mast"{src} data-href="ban-tin/{m["id"]}.html">'
                f'<button type="button" class="bl-play" aria-label="Nghe bản tin mới nhất"><i></i></button>'
                f'<div class="bl-info"><b>Nghe bản tin mới nhất · giọng nam AI</b><span>{e(m["title"])}</span>'
                f'<div class="bl-bar"><i></i></div></div><em class="bl-time">{mins} phút</em></div>')
    return (f'<div class="bt-listen"{src} data-read=".bt-art h1,.bt-sapo,.bt-body">'
            f'<button type="button" class="bl-play" aria-label="Nghe bài viết"><i></i></button>'
            f'<div class="bl-info"><b>Nghe bài viết</b><span>Giọng nam AI · {mins} phút</span><div class="bl-bar"><i></i></div></div>'
            f'<button type="button" class="bl-rate" aria-label="Tốc độ đọc">1×</button></div>')


# ---------------------------------------------------------------- ảnh bìa
def cover(meta):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    os.makedirs(IMG, exist_ok=True)
    out = os.path.join(IMG, meta["id"] + ".jpg")
    W, H = 1200, 675
    cat, col = CATS[meta["category"]]
    hexc = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
    navy = (11, 31, 58)
    F = lambda n, s: ImageFont.truetype(os.path.join(FONTS, f"BeVietnamPro-{n}.ttf"), s)
    if meta.get("_photos"):  # ảnh web thật: để ảnh sạch, chỉ nhãn chuyên mục + dải thương hiệu mảnh
        ph = Image.open(os.path.join(ROOT, meta["_photos"][0]["file"])).convert("RGB")
        r = max(W / ph.width, H / ph.height)
        ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
        x, y = (ph.width - W) // 2, (ph.height - H) // 2
        im = ph.crop((x, y, x + W, y + H)).convert("RGBA")
        sh = Image.new("RGBA", (W, H)); sd = ImageDraw.Draw(sh)
        for i in range(170):
            sd.line([(0, H - i), (W, H - i)], fill=navy + (int(200 * (1 - i / 170) ** 1.6),))
        im = Image.alpha_composite(im, sh).convert("RGB"); d = ImageDraw.Draw(im)
        fc = F("Bold", 24); tw = d.textlength(cat.upper(), font=fc)
        d.rounded_rectangle((40, 40, 40 + tw + 34, 40 + 46), 23, fill=hexc)
        d.text((57, 63), cat.upper(), font=fc, fill="white", anchor="lm")
        pub = parse_dt(meta["published"])
        d.rectangle((40, H - 58, 46, H - 30), fill=(212, 162, 76))
        d.text((58, H - 44), "PrimeBDS · Bản tin bất động sản", font=F("Bold", 24), fill="white", anchor="lm")
        d.text((W - 40, H - 44), f"{pub:%H:%M} · {pub:%d/%m/%Y}", font=F("Medium", 22), fill=(225, 232, 242), anchor="rm")
        im.save(out, "JPEG", quality=84, optimize=True, progressive=True)
        return out
    if meta.get("cover_photo"):
        ph = Image.open(os.path.join(ROOT, meta["cover_photo"])).convert("RGB")
        r = max(W / ph.width, H / ph.height)
        ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
        x, y = (ph.width - W) // 2, (ph.height - H) // 2
        im = ph.crop((x, y, x + W, y + H))
        sh = Image.new("RGBA", (W, H))
        sd = ImageDraw.Draw(sh)
        for i in range(W):  # phủ navy đậm bên trái, nhạt dần sang phải
            a = int(235 - 150 * (i / W) ** 1.4)
            sd.line([(i, 0), (i, H)], fill=navy + (a,))
        im = Image.alpha_composite(im.convert("RGBA"), sh).convert("RGB")
    else:
        im = Image.new("RGB", (W, H), navy)
        d = ImageDraw.Draw(im)
        for i in range(H):
            t = i / H
            d.line([(0, i), (W, i)], fill=(int(11 + 12 * t), int(31 + 20 * t), int(58 + 30 * t)))
        for gx in range(0, W, 48): d.line([(gx, 0), (gx, H)], fill=(24, 48, 82))
        for gy in range(0, H, 48): d.line([(0, gy), (W, gy)], fill=(24, 48, 82))
        glow = Image.new("RGB", (W, H), (0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse((W - 520, -260, W + 260, 420), fill=hexc)
        glow = glow.filter(ImageFilter.GaussianBlur(120))
        im = Image.blend(im, Image.composite(glow, im, glow.convert("L")), 0.55)
    d = ImageDraw.Draw(im)
    # chuyên mục
    fc = F("Bold", 26); tw = d.textlength(cat.upper(), font=fc)
    d.rounded_rectangle((64, 64, 64 + tw + 36, 64 + 50), 25, fill=hexc)
    d.text((82, 89), cat.upper(), font=fc, fill="white", anchor="lm")
    # tiêu đề tự xuống dòng, tự thu nhỏ
    title = meta.get("cover_title") or meta["title"]
    maxw = W - 128 if not meta.get("cover_photo") else int(W * 0.72)
    for size in (64, 58, 52, 47, 42, 38):
        ft = F("ExtraBold", size); lines = []; cur = ""
        for w in title.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=ft) <= maxw: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 4: break
    lh = int(size * 1.22); y0 = 150 + max(0, (4 - len(lines))) * lh // 2
    for i, ln in enumerate(lines[:5]):
        d.text((64, y0 + i * lh), ln, font=ft, fill="white")
    # chân ảnh
    d.line([(64, H - 92), (W - 64, H - 92)], fill=(212, 162, 76), width=3)
    pub = parse_dt(meta["published"])
    d.text((64, H - 52), "PrimeBDS · Bản tin bất động sản", font=F("Bold", 26), fill=(240, 201, 119), anchor="lm")
    d.text((W - 64, H - 52), f"{pub:%H:%M} · {pub:%d/%m/%Y}", font=F("Medium", 26), fill=(220, 228, 240), anchor="rm")
    im.save(out, "JPEG", quality=84, optimize=True, progressive=True)
    return out


# ---------------------------------------------------------------- khung trang
HEAD = """<!doctype html>
<html lang="vi">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-8YNP8EH85N"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-8YNP8EH85N');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<base href="/">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="{ogtype}">
<meta property="og:locale" content="vi_VN">
<meta property="og:site_name" content="PrimeBDS">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<link rel="alternate" type="application/rss+xml" title="Bản tin bất động sản PrimeBDS" href="{site}/ban-tin/rss.xml">
{jsonld}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=Playfair+Display:wght@600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css?v=5">
<link rel="stylesheet" href="assets/bantin.css?v=2">
<script src="assets/config.js?v=10"></script>
</head>
<body class="bt-page">

<header class="header">
  <div class="container">
    <a href="index.html" class="brand">
      <span class="brand-mark"></span>
      <span class="brand-name"><span data-agent="name"></span><small data-agent="title"></small></span>
    </a>
    <nav class="nav">
      <a href="index.html">Trang chủ</a>
      <a href="index.html#du-an">Dự án</a>
      <a href="ban-tin.html">Bản tin</a>
      <a href="conic-boulevard.html">Conic Boulevard</a>
      <a href="tin-tuc.html">Bài viết</a>
      <a href="bcons-riverside.html">Bcons Riverside</a>
      <a href="bcons-central-park.html">Central Park</a>
      <a href="dang-ky.html">Đăng ký</a>
    </nav>
    <div class="header-cta">
      <a class="btn btn-gold" data-tel>☎ <span data-agent="phoneDisplay"></span></a>
      <button class="menu-btn" aria-label="Mở menu">☰</button>
    </div>
  </div>
</header>
"""

FOOT = """
<footer class="footer">
  <div class="container">
    <div><b data-agent="name"></b> · <span data-agent="brand"></span><br><span data-agent="title"></span></div>
    <div><b>Liên hệ</b><br>Gọi: <a data-tel data-agent="phoneDisplay"></a><br>Zalo: <a data-zalo data-agent="zaloDisplay"></a><br><a data-mail data-agent="email"></a></div>
    <div><b>Chuyên mục</b><br>{cats}<br><a href="ban-tin/luu-tru.html">Lưu trữ bản tin</a> · <a href="ban-tin/rss.xml">RSS</a></div>
    <p class="disc">© <span class="year"></span> <span data-agent="name"></span> – <span data-agent="brand"></span>. Bản tin do PrimeBDS tổng hợp và viết lại từ các nguồn báo chí, cơ quan nhà nước được ghi rõ cuối mỗi bài; số liệu theo nguồn tại thời điểm đăng. Nội dung mang tính tham khảo, không phải lời khuyên đầu tư.</p>
  </div>
</footer>

<div class="float">
  <a class="zalo" data-zalo aria-label="Nhắn Zalo">Zalo</a>
  <a class="call" data-tel aria-label="Gọi điện">☎</a>
</div>

<script src="assets/main.js?v=6"></script>
{extra}
</body>
</html>
"""


def foot(extra=""):
    cats = "<br>".join(f'<a href="ban-tin.html#{k}">{e(v[0])}</a>' for k, v in CATS.items())
    return FOOT.format(cats=cats, extra=extra)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


def url_of(m): return f"{SITE}/ban-tin/{m['id']}.html"
def img_of(m): return f"assets/bantin/{m['id']}.jpg"


def card(m, cls="bt-item", show_sum=True, lazy=True):
    cat, col = CATS[m["category"]]; d = m["_dt"]
    return (f'<a class="{cls}" href="ban-tin/{m["id"]}.html" data-cat="{m["category"]}">'
            f'<img src="{img_of(m)}" alt="{e(m["title"])}"{" loading=\"lazy\"" if lazy else ""} width="1200" height="675">'
            f'<div><span class="bt-cat" style="--c:{col}">{e(cat)}</span><time datetime="{d.isoformat()}">{fmt_dt(d, False)}</time>'
            f'<h3>{e(m["title"])}</h3>' + (f'<p>{e(m["summary"])}</p>' if show_sum else "") + "</div></a>")


# ---------------------------------------------------------------- trang bài
def page_article(m, allm):
    cat, col = CATS[m["category"]]; d = m["_dt"]; url = url_of(m)
    mod = parse_dt(m["modified"]) if m.get("modified") else d
    jl = ld({"@context": "https://schema.org", "@type": "NewsArticle", "headline": m["title"][:110],
             "description": m["summary"], "image": [f"{SITE}/{img_of(m)}"], "datePublished": d.isoformat(),
             "dateModified": mod.isoformat(), "inLanguage": "vi", "articleSection": cat,
             "mainEntityOfPage": url, "author": {"@type": "Organization", "name": "PrimeBDS", "url": SITE + "/"},
             "publisher": {"@type": "Organization", "name": "PrimeBDS", "url": SITE + "/",
                           "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/img/avatar.jpg"}},
             "citation": [s["url"] for s in m["sources"]]}) + "\n" + ld(
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Trang chủ", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Bản tin", "item": SITE + "/ban-tin.html"},
            {"@type": "ListItem", "position": 3, "name": cat, "item": f"{SITE}/ban-tin.html#{m['category']}"},
            {"@type": "ListItem", "position": 4, "name": m["title"], "item": url}]})
    h = HEAD.format(title=e(m["title"][:90] + " · Bản tin PrimeBDS"), desc=e(m["summary"]), url=url,
                    ogtype="article", image=f"{SITE}/{img_of(m)}", site=SITE, jsonld=jl)
    src = "".join(f'<li><b>{e(s["name"])}</b> – <a href="{e(s["url"])}" target="_blank" rel="noopener nofollow">{e(s["title"])}</a></li>'
                  for s in m["sources"])
    same = [x for x in allm if x["id"] != m["id"] and x["category"] == m["category"]][:3]
    other = [x for x in allm if x["id"] != m["id"] and x not in same][: 6 - len(same)]
    rel = "".join(card(x, "bt-mini", False) for x in same + other)
    rel = f'<div class="bt-side-box"><h4>Tin khác</h4>{rel}</div>' if rel else ""
    slot = f'<span class="bt-slot">{e(SLOTS[m["slot"]])}</span>' if m.get("slot") else ""
    upd = f' · cập nhật {fmt_dt(mod, False)}' if mod > d else ""
    tags = "".join(f'<span>#{e(t)}</span>' for t in m.get("tags", [])[:6])
    if m.get("_photos"):
        p0 = m["_photos"][0]
        cover_fig = (f'<figure class="bt-cover"><img src="{p0["file"]}" alt="{e(p0["alt"])}" width="{p0["w"]}" height="{p0["h"]}">'
                     f'<figcaption>{e(p0["alt"])}. <span>{credit(p0)}</span></figcaption></figure>')
    else:
        cover_fig = f'<figure class="bt-cover"><img src="{img_of(m)}" alt="{e(m["title"])}" width="1200" height="675"></figure>'
    body = f"""
<main class="bt-art container">
  <nav class="bt-crumbs"><a href="index.html">Trang chủ</a> › <a href="ban-tin.html">Bản tin</a> › <a href="ban-tin.html#{m['category']}" style="color:{col}">{e(cat)}</a></nav>
  <div class="bt-art-grid">
    <article>
      <div class="bt-meta-top">{slot}<time datetime="{d.isoformat()}">{fmt_dt(d)}</time>{upd}</div>
      <h1>{e(m['title'])}</h1>
      <p class="bt-sapo">{e(m['summary'])}</p>
      {listen_bar(m)}
      {cover_fig}
      <div class="bt-body">
{body_with_photos(m)}
      </div>
      <div class="bt-src"><b>Nguồn tham khảo</b><ul>{src}</ul>
        <p>Bài do PrimeBDS tổng hợp, viết lại và bình luận từ các nguồn trên. Số liệu theo nguồn tại thời điểm đăng, có thể đã thay đổi.</p></div>
      <div class="bt-tags">{tags}</div>
      <div class="bt-share"><span>Chia sẻ:</span>
        <a href="https://www.facebook.com/sharer/sharer.php?u={e(url)}" target="_blank" rel="noopener">Facebook</a>
        <button type="button" data-copy="{e(url)}">Sao chép link</button></div>
      <div class="bt-cta"><div><b>Cần tư vấn mua nhà theo tin mới?</b><span><b data-agent="name"></b> – 15 năm trong nghề, tư vấn độc lập dự án TP.HCM &amp; Đồng Nai.</span></div>
        <a class="btn btn-gold" href="dang-ky.html">Đăng ký tư vấn</a><a class="btn btn-ghost" data-zalo>Nhắn Zalo</a></div>
    </article>
    <aside class="bt-side">
      {rel}
      <div class="bt-side-box bt-proj"><h4>Dự án đang tư vấn</h4>
        <a href="bcons-central-park.html">Bcons Central Park · Biên Hòa</a><a href="conic-boulevard.html">Conic Boulevard · Tân Nhựt</a>
        <a href="bcons-riverside.html">Bcons Riverside · Quận 8</a><a href="norton-park.html">Norton Park · Thuận Giao</a></div>
    </aside>
  </div>
</main>
"""
    js = ('<script>document.querySelectorAll("[data-copy]").forEach(b=>b.onclick=()=>{try{navigator.clipboard.writeText(b.dataset.copy);b.textContent="Đã sao chép ✓"}catch(_){}})</script>'
          '\n<script src="assets/bantin-nghe.js?v=1" defer></script>')
    return h + body + foot(js)


# ---------------------------------------------------------------- trang danh sách
def page_list(allm):
    today = now_vn()
    jl = ld({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Bản tin bất động sản PrimeBDS",
             "url": SITE + "/ban-tin.html", "inLanguage": "vi",
             "hasPart": [{"@type": "NewsArticle", "headline": m["title"], "url": url_of(m),
                          "datePublished": m["_dt"].isoformat()} for m in allm[:20]]})
    img = f"{SITE}/{img_of(allm[0])}" if allm else f"{SITE}/assets/img/cn-boulevard.jpg"
    h = HEAD.format(title="Bản tin bất động sản hôm nay: thị trường, chính sách, hạ tầng · PrimeBDS",
                    desc="Bản tin bất động sản cập nhật 3 lần mỗi ngày (7h, 11h, 16h): thị trường nhà đất TP.HCM, Đồng Nai, chính sách – pháp lý, lãi suất vay mua nhà, hạ tầng – quy hoạch. PrimeBDS tổng hợp, có dẫn nguồn.",
                    url=SITE + "/ban-tin.html", ogtype="website", image=img, site=SITE, jsonld=jl)
    tabs = '<button class="on" data-f="all">Tất cả</button>' + "".join(
        f'<button data-f="{k}" style="--c:{v[1]}">{e(v[0])}</button>' for k, v in CATS.items())
    if allm:
        lead = allm[0]; sec = allm[1:4]; rest = allm[4:60]
        top = (f'<div class="bt-top">{card(lead, "bt-lead", True, False)}'
               f'<div class="bt-sec">{"".join(card(x, "bt-mini", False, False) for x in sec)}</div></div>')
        lst = "".join(card(x) for x in rest) or '<p class="bt-empty">Các tin tiếp theo sẽ lên lúc 7h, 11h và 16h mỗi ngày.</p>'
    else:
        top = ""; lst = '<p class="bt-empty">Bản tin đầu tiên sẽ lên lúc 7h sáng.</p>'
    counts = {k: sum(1 for m in allm if m["category"] == k) for k in CATS}
    side_cats = "".join(f'<a href="ban-tin.html#{k}" data-jump="{k}"><i style="background:{v[1]}"></i>{e(v[0])}<b>{counts[k]}</b></a>'
                        for k, v in CATS.items())
    body = f"""
<section class="bt-mast">
  <div class="container">
    <p class="bt-date">{THU[today.weekday()]}, {today:%d/%m/%Y} · Cập nhật 7h – 11h – 16h hằng ngày</p>
    <h1>Bản tin <em>Bất động sản</em></h1>
    <p class="bt-lede">Thị trường, chính sách, lãi suất và hạ tầng — tổng hợp có dẫn nguồn, kèm góc nhìn của người làm nghề 15 năm.</p>
    {listen_bar(allm[0], True) if allm else ""}
  </div>
</section>
<nav class="bt-tabs"><div class="container">{tabs}</div></nav>
<main class="container bt-home">
  {top}
  <div class="bt-cols">
    <section class="bt-list" id="bt-list"><h2 class="bt-h">Tin mới nhất</h2>{lst}
      <p class="bt-more"><a href="ban-tin/luu-tru.html">Xem tất cả bản tin theo tháng →</a></p></section>
    <aside class="bt-side">
      <div class="bt-side-box"><h4>Chuyên mục</h4><div class="bt-catlist">{side_cats}</div></div>
      <div class="bt-side-box bt-proj"><h4>Dự án đang tư vấn</h4>
        <a href="bcons-central-park.html">Bcons Central Park · Biên Hòa</a><a href="conic-boulevard.html">Conic Boulevard · Tân Nhựt</a>
        <a href="bcons-riverside.html">Bcons Riverside · Quận 8</a><a href="norton-park.html">Norton Park · Thuận Giao</a></div>
      <div class="bt-side-box bt-ask"><h4>Hỏi nhanh chuyên gia</h4><p>Tin này ảnh hưởng gì đến căn anh/chị định mua? Nhắn để được phân tích riêng.</p>
        <a class="btn btn-gold" href="dang-ky.html">Đăng ký tư vấn</a></div>
    </aside>
  </div>
</main>
"""
    js = """<script>
(function(){var bs=document.querySelectorAll('.bt-tabs button'),items=document.querySelectorAll('.bt-home [data-cat]');
function f(c){bs.forEach(function(b){b.classList.toggle('on',b.dataset.f===c)});
 document.querySelector('.bt-top')&&(document.querySelector('.bt-top').style.display=c==='all'?'':'none');
 items.forEach(function(i){if(i.closest('.bt-top'))return;i.style.display=(c==='all'||i.dataset.cat===c)?'':'none'});}
bs.forEach(function(b){b.onclick=function(){f(b.dataset.f);history.replaceState(null,'',b.dataset.f==='all'?location.pathname:'#'+b.dataset.f)}});
document.querySelectorAll('[data-jump]').forEach(function(a){a.onclick=function(ev){ev.preventDefault();f(a.dataset.jump);document.getElementById('bt-list').scrollIntoView({behavior:'smooth'})}});
var h=location.hash.slice(1);if(h&&document.querySelector('.bt-tabs [data-f="'+h+'"]')){f(h);items.forEach(function(i){if(i.closest('.bt-top'))i.style.display=i.dataset.cat===h?'':'none'});document.querySelector('.bt-top')&&(document.querySelector('.bt-top').style.display='none');}
})();</script>
<script src="assets/bantin-nghe.js?v=1" defer></script>"""
    return h + body + foot(js)


def page_archive(allm):
    groups = {}
    for m in allm: groups.setdefault(m["_dt"].strftime("%m/%Y"), []).append(m)
    h = HEAD.format(title="Lưu trữ bản tin bất động sản · PrimeBDS", desc="Toàn bộ bản tin bất động sản PrimeBDS theo tháng: thị trường, chính sách – pháp lý, lãi suất, hạ tầng – quy hoạch.",
                    url=SITE + "/ban-tin/luu-tru.html", ogtype="website", image=f"{SITE}/assets/img/cn-boulevard.jpg", site=SITE, jsonld="")
    secs = ""
    for k, ms in groups.items():
        li = "".join(f'<li><time>{m["_dt"]:%d/%m %H:%M}</time><span class="bt-cat" style="--c:{CATS[m["category"]][1]}">{e(CATS[m["category"]][0])}</span>'
                     f'<a href="ban-tin/{m["id"]}.html">{e(m["title"])}</a></li>' for m in ms)
        secs += f'<h2 class="bt-h">Tháng {k}</h2><ul class="bt-arch">{li}</ul>'
    body = f"""
<section class="bt-mast"><div class="container"><p class="bt-date"><a href="ban-tin.html">← Bản tin</a></p><h1>Lưu trữ <em>bản tin</em></h1></div></section>
<main class="container bt-home">{secs or '<p class="bt-empty">Chưa có bài.</p>'}</main>
"""
    return h + body + foot()


def rss(allm):
    items = "".join(
        f"<item><title>{xesc(m['title'])}</title><link>{url_of(m)}</link><guid>{url_of(m)}</guid>"
        f"<pubDate>{m['_dt'].strftime('%a, %d %b %Y %H:%M:%S +0700')}</pubDate><category>{xesc(CATS[m['category']][0])}</category>"
        f"<description>{xesc(m['summary'])}</description></item>" for m in allm[:40])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Bản tin bất động sản PrimeBDS</title>'
            f"<link>{SITE}/ban-tin.html</link><description>Bản tin bất động sản cập nhật 7h, 11h, 16h mỗi ngày</description>"
            f"<language>vi</language>{items}</channel></rss>\n")


def home_block(allm):
    if not allm: return ""
    lead = allm[0]; rest = allm[1:5]
    return f"""<!-- BANTIN:START -->
<section class="section bt-homeblock" id="ban-tin">
  <div class="container">
    <div class="section-head"><div><span class="eyebrow">Bản tin bất động sản</span><h2 class="reveal">Tin mới trong ngày</h2></div>
      <a class="btn btn-dark" href="ban-tin.html">Xem tất cả bản tin →</a></div>
    <div class="bt-hb">{card(lead, "bt-lead", True)}<div class="bt-sec">{"".join(card(x, "bt-mini", False) for x in rest)}</div></div>
  </div>
</section>
<!-- BANTIN:END -->"""


def patch_index(block):
    p = os.path.join(ROOT, "index.html"); s = open(p, encoding="utf-8").read()
    if "<!-- BANTIN:START -->" in s:
        s = re.sub(r"<!-- BANTIN:START -->.*?<!-- BANTIN:END -->", lambda _: block, s, flags=re.S)
    elif block:
        anchor = '<section class="section" id="bai-viet"'
        if anchor not in s: anchor = "<!-- CONTACT -->"
        s = s.replace(anchor, block + "\n\n" + anchor, 1)
    if "assets/bantin.css" not in s:
        s = s.replace('<link rel="stylesheet" href="assets/style.css?v=5">',
                      '<link rel="stylesheet" href="assets/style.css?v=5">\n<link rel="stylesheet" href="assets/bantin.css?v=2">', 1)
    open(p, "w", encoding="utf-8").write(s)


def patch_sitemap(allm):
    p = os.path.join(ROOT, "sitemap.xml"); s = open(p, encoding="utf-8").read()
    s = re.sub(r"\s*<url>\s*<loc>https://primebds\.com/ban-tin[^<]*</loc>.*?</url>", "", s, flags=re.S)
    today = now_vn().strftime("%Y-%m-%d")
    add = f"\n  <url><loc>{SITE}/ban-tin.html</loc><lastmod>{today}</lastmod><changefreq>hourly</changefreq><priority>0.8</priority></url>"
    for m in allm:
        lm = (parse_dt(m["modified"]) if m.get("modified") else m["_dt"]).strftime("%Y-%m-%d")
        add += f"\n  <url><loc>{url_of(m)}</loc><lastmod>{lm}</lastmod><priority>0.6</priority></url>"
    s = s.replace("</urlset>", add + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)
    import xml.dom.minidom; xml.dom.minidom.parseString(s.encode())  # phải là XML hợp lệ


def load_all():
    os.makedirs(SRC, exist_ok=True)
    ms, bad = [], 0
    for f in sorted(os.listdir(SRC)):
        if not f.endswith(".html"): continue
        try:
            m = load(os.path.join(SRC, f)); errs = check(m)
        except Exception as x:
            m, errs = None, [str(x)]
        if errs:
            bad += 1; print(f"✗ {f}"); [print("   -", x) for x in errs]
        else:
            m["_dt"] = parse_dt(m["published"]); ms.append(m)
            print(f"✓ {f} ({m['_words']} từ)")
    ms = [m for m in ms if m["_dt"] <= now_vn() + dt.timedelta(minutes=90)]  # không đăng bài hẹn quá xa
    ms.sort(key=lambda m: m["_dt"], reverse=True)
    return ms, bad


def build(fetch=False):
    allm, bad = load_all()
    if bad: sys.exit(f"Có {bad} bài lỗi – sửa rồi chạy lại (chưa ghi gì).")
    os.makedirs(OUT, exist_ok=True)
    keep = {m["id"] for m in allm}
    for f in os.listdir(OUT):  # dọn trang của bài nguồn đã xoá
        if f.endswith(".html") and f != "luu-tru.html" and f[:-5] not in keep: os.remove(os.path.join(OUT, f))
    for m in allm: resolve_photos(m, fetch)
    resolve_audio(allm, fetch)
    if not fetch and any((m.get("photos") and len(m["_photos"]) < len(m["photos"])) or (i < AUD_KEEP and not m["_audio"])
                         for i, m in enumerate(allm)):
        print("ℹ Ảnh web / giọng đọc của bài mới sẽ do GitHub Actions tự tải và tạo sau khi push (1–3 phút).")
    for m in allm:
        cover(m)
        open(os.path.join(OUT, m["id"] + ".html"), "w", encoding="utf-8").write(page_article(m, allm))
    open(os.path.join(ROOT, "ban-tin.html"), "w", encoding="utf-8").write(page_list(allm))
    open(os.path.join(OUT, "luu-tru.html"), "w", encoding="utf-8").write(page_archive(allm))
    open(os.path.join(OUT, "rss.xml"), "w", encoding="utf-8").write(rss(allm))
    patch_index(home_block(allm))
    patch_sitemap(allm)
    # kiểm tra lại HTML sinh ra
    for f in ["ban-tin.html"] + [f"ban-tin/{m['id']}.html" for m in allm]:
        t = TagCheck(); t.VOID = TagCheck.VOID | {"base"}
        t.feed(open(os.path.join(ROOT, f), encoding="utf-8").read())
        for js in re.findall(r'<script type="application/ld\+json">(.*?)</script>', open(os.path.join(ROOT, f), encoding="utf-8").read(), re.S):
            json.loads(js)
    print(f"Đã dựng {len(allm)} bài → ban-tin.html, ban-tin/, assets/bantin/, rss.xml, index.html, sitemap.xml")


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "check":
        _, bad = load_all(); sys.exit(1 if bad else 0)
    elif cmd == "build":
        build(fetch="--fetch" in sys.argv)
    elif cmd == "new":
        t = " ".join(sys.argv[2:]) or "tieu de"
        print(f"{now_vn():%Y-%m-%d-%H%M}-{slugify(t)}")
    else:
        print(__doc__)
