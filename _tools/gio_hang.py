#!/usr/bin/env python3
"""GIỎ HÀNG CONIC BOULEVARD – căn bán / cho thuê, cập nhật hằng ngày, căn mới nhất lên đầu.

Dữ liệu: _tools/gio-hang-conic.json (danh sách căn). Ảnh/video đã nén: assets/gio-hang/.

Lệnh:
  python _tools/gio_hang.py build
      → dựng lại khối giỏ hàng trong conic-boulevard.html (<!-- GIOHANG:START/END -->)
        và trang chủ index.html (<!-- GIOHANG-HOME:START/END -->)

  python _tools/gio_hang.py them --loai ban --dt 84 --pn 2 --gia "2,5 tỷ" \
        --tinh-trang hoan-thien --phap-ly so-hong --khu "Khối B" --tang "Tầng trung" --huong "Đông Nam" \
        --mo-ta "Căn góc, view đại lộ hàng cọ" --video "D:/clip.mp4" --anh "D:/1.jpg" "D:/2.jpg" [--ngay 2026-12-15]
      → nén video (720p, H.264, tối đa 90 giây) + ảnh (1400px), thêm căn vào đầu danh sách rồi build.

  python _tools/gio_hang.py xong <id>      → đánh dấu đã bán / đã cho thuê (xuống cuối, mờ đi)
  python _tools/gio_hang.py xoa <id>       → xoá hẳn căn khỏi giỏ hàng

loai: ban | thue      tinh_trang: tho | dang-hoan-thien | hoan-thien | noi-that
phap_ly: so-hong (khối B, đã có sổ) | hdmb (chung cư A, chuyển nhượng HĐMB với Công ty 584)
"""
import argparse, datetime as dt, html, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "_tools", "gio-hang-conic.json")
MEDIA = os.path.join(ROOT, "assets", "gio-hang")
VN = dt.timezone(dt.timedelta(hours=7))
e = lambda s: html.escape(str(s), quote=True)

LOAI = {"ban": ("Bán", "gh-ban"), "thue": ("Cho thuê", "gh-thue")}
TT = {"tho": "Nhà thô", "dang-hoan-thien": "Đang hoàn thiện", "hoan-thien": "Đã hoàn thiện", "noi-that": "Full nội thất"}
PL = {"so-hong": "📗 Đã có sổ hồng", "hdmb": "📄 HĐMB với CĐT 584"}


def load():
    try: return json.load(open(DB, encoding="utf-8"))
    except FileNotFoundError: return []


def save(items):
    json.dump(items, open(DB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ordered(items):
    """Căn còn hàng trước, mới nhất lên đầu; căn đã bán/thuê xuống cuối."""
    return sorted(items, key=lambda x: (0 if x.get("con", True) else 1,
                                        -int(x.get("ngay", "0").replace("-", "") or 0), -x.get("_n", 0)))


def ddmm(s):
    try: d = dt.date.fromisoformat(s); return f"{d:%d/%m/%Y}"
    except Exception: return s


def card(x, lazy=True):
    lo, cls = LOAI[x["loai"]]
    con = x.get("con", True)
    media = ""
    if x.get("video"):
        poster = f' poster="{e(x["poster"])}"' if x.get("poster") else ""
        media = f'<video controls playsinline preload="none"{poster} src="{e(x["video"])}"></video>'
    elif x.get("anh"):
        media = f'<img src="{e(x["anh"][0])}" alt="{e(x.get("tieu_de") or "Căn hộ Conic Boulevard")}"{" loading=\"lazy\"" if lazy else ""} data-lb="gh-{e(x["id"])}">'
    else:
        media = '<div class="gh-noimg">Ảnh & video đang cập nhật</div>'
    thumbs = "".join(f'<img src="{e(a)}" alt="Ảnh căn {e(x.get("tieu_de", ""))}" loading="lazy" data-lb="gh-{e(x["id"])}">'
                     for a in (x.get("anh") or [])[(0 if x.get("video") else 1):][:6])
    chips = f'<span class="gh-chip {cls}">{lo}</span>'
    if x.get("tinh_trang") in TT: chips += f'<span class="gh-chip gh-tt-{x["tinh_trang"]}">{TT[x["tinh_trang"]]}</span>'
    if x.get("phap_ly") in PL: chips += f'<span class="gh-chip gh-pl">{PL[x["phap_ly"]]}</span>'
    if not con: chips += f'<span class="gh-chip gh-done">{"Đã bán" if x["loai"] == "ban" else "Đã cho thuê"}</span>'
    meta = [f"<b>{e(x['dien_tich'])} m²</b>" if x.get("dien_tich") else "",
            f"{e(x['phong_ngu'])} PN" if x.get("phong_ngu") else "", e(x.get("khu", "")), e(x.get("tang", "")),
            f"Hướng {e(x['huong'])}" if x.get("huong") else ""]
    meta = " · ".join(m for m in meta if m)
    gia = e(x.get("gia", "Liên hệ")) + ("<small>/tháng</small>" if x["loai"] == "thue" and "tháng" not in x.get("gia", "") else "")
    title = e(x.get("tieu_de") or f"Căn {x.get('phong_ngu', '')}PN {x.get('dien_tich', '')} m²")
    return f"""<article class="gh-card{'' if con else ' gh-sold'}" data-loai="{x['loai']}" data-tt="{e(x.get('tinh_trang', ''))}" id="can-{e(x['id'])}">
  <div class="gh-media">{media}<div class="gh-chips">{chips}</div></div>
  <div class="gh-body">
    <div class="gh-top"><h3>{title}</h3><time datetime="{e(x.get('ngay', ''))}">Cập nhật {ddmm(x.get('ngay', ''))}</time></div>
    <div class="gh-price">{gia}</div>
    <p class="gh-meta">{meta}</p>
    {f'<p class="gh-desc">{e(x["mo_ta"])}</p>' if x.get('mo_ta') else ''}
    {f'<div class="gh-thumbs">{thumbs}</div>' if thumbs else ''}
    <div class="gh-act"><a class="btn btn-gold" data-zalo>Hỏi căn này qua Zalo</a><a class="btn btn-line" data-tel>☎ Gọi xem nhà</a></div>
  </div>
</article>"""


def block_conic(items):
    items = ordered(items)
    last = max((x.get("ngay", "") for x in items), default="")
    n_ban = sum(1 for x in items if x["loai"] == "ban" and x.get("con", True))
    n_thue = sum(1 for x in items if x["loai"] == "thue" and x.get("con", True))
    rent = "".join(f'<a href="#can-{e(x["id"])}"><b>{e(x.get("tieu_de", "").replace("Cho thuê ", ""))}</b><span>{e(x.get("gia", ""))}{"" if "tháng" in x.get("gia", "") else "/tháng"}</span></a>'
                   for x in items if x["loai"] == "thue" and x.get("con", True))
    rent = f'<div class="gh-rent"><span class="gh-rent-h">Tuỳ chọn thuê</span>{rent}</div>' if rent else ""
    cards = "\n".join(card(x, i > 1) for i, x in enumerate(items)) or '<p class="gh-empty">Giỏ hàng đang cập nhật – gọi/nhắn Zalo để nhận danh sách căn mới nhất.</p>'
    return f"""<!-- GIOHANG:START -->
<section class="section gh-sec" id="gio-hang">
  <div class="container">
    <div class="section-head">
      <div><span class="eyebrow">Giỏ hàng cập nhật hằng ngày · mới nhất {ddmm(last)}</span>
        <h2 class="reveal">Căn đang bán &amp; cho thuê tại Conic Boulevard</h2></div>
      <p class="lead reveal d1">{n_ban} căn đang bán · {n_thue} căn cho thuê. Căn mới nhất luôn ở đầu, có video quay thực tế và tình trạng từng căn: nhà thô, đang hoàn thiện hay đã hoàn thiện.</p>
    </div>
    <div class="filters gh-filters">
      <button class="active" data-gh="all">Tất cả</button><button data-gh="ban">Đang bán</button><button data-gh="thue">Cho thuê</button>
      <button data-gh="tho">Nhà thô</button><button data-gh="dang-hoan-thien">Đang hoàn thiện</button><button data-gh="hoan-thien">Đã hoàn thiện</button>
    </div>
    {rent}
    <div class="gh-grid">
{cards}
    </div>
    <p class="gh-note">Giá và tình trạng căn theo thông tin chủ nhà tại ngày cập nhật, có thể thay đổi. Anh chị có căn Conic muốn bán/cho thuê? <a data-zalo>Nhắn Zalo để ký gửi</a>.</p>
  </div>
</section>
<script>
(function(){{var bs=document.querySelectorAll('[data-gh]'),cs=document.querySelectorAll('.gh-card');
bs.forEach(function(b){{b.onclick=function(){{var f=b.dataset.gh;bs.forEach(function(x){{x.classList.toggle('active',x===b)}});
cs.forEach(function(c){{c.style.display=(f==='all'||c.dataset.loai===f||c.dataset.tt===f||(f==='hoan-thien'&&c.dataset.tt==='noi-that'))?'':'none'}})}}}});
document.querySelectorAll('.gh-card video').forEach(function(v){{v.addEventListener('play',function(){{document.querySelectorAll('.gh-card video').forEach(function(o){{if(o!==v)o.pause()}})}})}});}})();
</script>
<!-- GIOHANG:END -->"""


def block_home(items):
    items = [x for x in ordered(items) if x.get("con", True)][:3]
    if not items: return "<!-- GIOHANG-HOME:START --><!-- GIOHANG-HOME:END -->"
    last = max(x.get("ngay", "") for x in items)
    return f"""<!-- GIOHANG-HOME:START -->
    <div class="gh-home">
      <div class="section-head" style="margin:40px 0 20px"><div><span class="eyebrow">Giỏ hàng Conic Boulevard · cập nhật {ddmm(last)}</span>
        <h2 class="reveal" style="font-size:clamp(1.5rem,3vw,2.1rem)">Căn mới nhất đang bán &amp; cho thuê</h2></div>
        <a class="btn btn-dark" href="conic-boulevard.html#gio-hang">Xem toàn bộ giỏ hàng →</a></div>
      <div class="gh-grid">
{chr(10).join(card(x) for x in items)}
      </div>
    </div>
<!-- GIOHANG-HOME:END -->"""


def patch(path, tag, block):
    p = os.path.join(ROOT, path); s = open(p, encoding="utf-8").read()
    pat = re.compile(rf"<!-- {tag}:START -->.*?<!-- {tag}:END -->", re.S)
    if not pat.search(s): sys.exit(f"Không thấy dấu <!-- {tag}:START --> trong {path}")
    s = pat.sub(lambda _: block, s, count=1)
    open(p, "w", encoding="utf-8", newline="\n").write(s)


def build():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    items = load()
    for i, x in enumerate(items): x["_n"] = len(items) - i     # cùng ngày: căn thêm sau đứng trước
    patch("conic-boulevard.html", "GIOHANG", block_conic(items))
    patch("index.html", "GIOHANG-HOME", block_home(items))
    print(f"Giỏ hàng: {len(items)} căn ({sum(1 for x in items if x.get('con', True))} còn hàng) → conic-boulevard.html, index.html")


# ---------------------------------------------------------------- nén ảnh / video
def put_video(src, cid):
    os.makedirs(MEDIA, exist_ok=True)
    out = f"assets/gio-hang/{cid}.mp4"; poster = f"assets/gio-hang/{cid}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-t", "90", "-vf",
                    "scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(iw,ih),-2,min(1280,ih))'",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "28", "-maxrate", "2500k", "-bufsize", "5000k",
                    "-c:a", "aac", "-b:a", "80k", "-ac", "1", "-movflags", "+faststart", os.path.join(ROOT, out)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", os.path.join(ROOT, out), "-frames:v", "1",
                    "-q:v", "4", os.path.join(ROOT, poster)], check=True)
    mb = os.path.getsize(os.path.join(ROOT, out)) / 1e6
    print(f"  video → {out} ({mb:.1f} MB)")
    return out, poster


def put_image(src, cid, k):
    from PIL import Image, ImageOps
    try:
        import pillow_heif; pillow_heif.register_heif_opener()   # ảnh iPhone .HEIC
    except ImportError: pass
    os.makedirs(MEDIA, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1400, 1400))
    out = f"assets/gio-hang/{cid}-{k}.jpg"
    im.save(os.path.join(ROOT, out), "JPEG", quality=80, optimize=True, progressive=True)
    return out


def them(a):
    items = load()
    ngay = a.ngay or dt.datetime.now(VN).strftime("%Y-%m-%d")
    base = f"{ngay}-{a.loai}-{int(float(a.dt)) if a.dt else 'x'}"
    cid = base; k = 2
    while any(x["id"] == cid for x in items): cid = f"{base}-{k}"; k += 1
    x = {"id": cid, "ngay": ngay, "loai": a.loai, "con": True}
    for f, v in (("tieu_de", a.tieu_de), ("khu", a.khu), ("phap_ly", a.phap_ly), ("tinh_trang", a.tinh_trang), ("gia", a.gia),
                 ("tang", a.tang), ("huong", a.huong), ("mo_ta", a.mo_ta)):
        if v: x[f] = v
    if a.dt: x["dien_tich"] = float(a.dt) if "." in str(a.dt) else int(a.dt)
    if a.pn: x["phong_ngu"] = int(a.pn)
    if a.video: x["video"], x["poster"] = put_video(a.video, cid)
    if a.anh: x["anh"] = [put_image(p, cid, i + 1) for i, p in enumerate(a.anh)]
    items.insert(0, x); save(items); print("Đã thêm:", cid); build()


def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("build")
    t = sp.add_parser("them")
    t.add_argument("--loai", choices=list(LOAI), required=True); t.add_argument("--dt"); t.add_argument("--pn")
    t.add_argument("--gia"); t.add_argument("--tinh-trang", dest="tinh_trang", choices=list(TT))
    t.add_argument("--phap-ly", dest="phap_ly", choices=list(PL)); t.add_argument("--khu"); t.add_argument("--tang")
    t.add_argument("--huong"); t.add_argument("--tieu-de", dest="tieu_de"); t.add_argument("--mo-ta", dest="mo_ta")
    t.add_argument("--video"); t.add_argument("--anh", nargs="*"); t.add_argument("--ngay")
    for c in ("xong", "xoa"): sp.add_parser(c).add_argument("id")
    a = ap.parse_args()
    if a.cmd == "them": them(a)
    elif a.cmd in ("xong", "xoa"):
        items = load(); hit = [x for x in items if x["id"] == a.id]
        if not hit: sys.exit(f"Không có căn {a.id}")
        if a.cmd == "xong": hit[0]["con"] = False
        else: items = [x for x in items if x["id"] != a.id]
        save(items); build()
    elif a.cmd == "build": build()
    else: print(__doc__)


if __name__ == "__main__":
    main()
