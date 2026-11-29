"""v1.4.13 검수 컷 — 홈 화면 아이콘이 흰 배경인지, 화면이 그대로인지

    python3 tests/capture_v1413.py

만드는 파일
    downloads/v1.4.13-icon-check.png  어두운 바탕 위 180·192·512 아이콘 (흰 배경 확인)
    downloads/v1.4.13-mobile.png      폰 390×844 — 상단 바 로고
    downloads/v1.4.13-pc.png          PC 1440×900 — 상단 바 로고
"""
import functools
import http.server
import os
import socketserver
import threading

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS = "/workspace/downloads"
KRFONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
WHITE = (255, 255, 255, 255)


def rounded(im, radius_frac=0.225):
    """iOS 홈 화면처럼 모서리를 둥글게 깎은 정사각 아이콘."""
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1],
                                           radius=int(im.width * radius_frac), fill=255)
    out = im.convert("RGBA").copy()
    out.putalpha(mask)
    return out


def squircle(im, radius_frac=0.27):
    """삼성 One UI 스쿼클 마스크(모서리가 더 둥근 사각형)."""
    return rounded(im, radius_frac)


def icon_check():
    """어두운 바탕·삼성 스쿼클 마스크 위에 아이콘을 놓아 배경과 여백을 눈으로 본다."""
    W, H = 1360, 930
    sheet = Image.new("RGBA", (W, H), (24, 24, 28, 255))       # iOS 다크 배경 느낌
    d = ImageDraw.Draw(sheet)
    small = ImageFont.truetype(KRFONT, 20)
    big = ImageFont.truetype(KRFONT, 26)

    # ---------- 위: iOS 다크 홈 화면 + 원본 PNG ----------
    ios = rounded(Image.open(os.path.join(ROOT, "icons", "icon-180.png")).resize((220, 220), Image.LANCZOS))
    sheet.alpha_composite(ios, (80, 120))
    d.text((80, 372), "iOS 홈 화면 180", font=big, fill=(235, 235, 240, 255))
    d.text((80, 408), "모서리까지 흰 배경", font=small, fill=(160, 160, 170, 255))

    items = [("icon-192.png", 192), ("icon-512.png", 240), ("icon-maskable-512.png", 300)]
    x = 380
    for name, size in items:
        im = Image.open(os.path.join(ROOT, "icons", name)).convert("RGBA")
        im = im.resize((size, size), Image.LANCZOS)
        sheet.alpha_composite(im, (x, 110 + (300 - size) // 2))
        d.text((x, 425), f"{name.replace('icon-', '').replace('.png', '')} · {size}px",
               font=big, fill=(235, 235, 240, 255))
        d.text((x, 461), f"귀퉁이 {im.getpixel((0, 0))}", font=small, fill=(160, 160, 170, 255))
        x += size + 50

    # ---------- 아래: 삼성 One UI 마스크 미리보기 ----------
    d.rectangle([0, 495, W, H], fill=(238, 240, 244, 255))
    d.text((80, 530), "삼성 스쿼클·원형 마스크 (60% 안전영역)", font=big, fill=(38, 40, 48, 255))
    d.text((80, 568), "마스크 선 밖으로 말풍선이 나가지 않는지 확인", font=small, fill=(110, 114, 126, 255))

    res = os.path.join(ROOT, "android", "app", "src", "main", "res", "mipmap-xxxhdpi")

    def adaptive():
        """흰 배경 + 적응형 앞면 → 108dp 중 보이는 72dp만 잘라낸 실제 홈 화면 모습."""
        canvas = Image.new("RGBA", (432, 432), WHITE)
        fg = Image.open(os.path.join(res, "ic_launcher_foreground.png")).convert("RGBA")
        canvas.alpha_composite(fg)
        view = canvas.crop((72, 72, 360, 360)).resize((220, 220), Image.LANCZOS)
        return view, squircle(view)

    def maskable():
        """maskable 은 가운데 80% 안전영역이 런처 타일을 채운다."""
        im = Image.open(os.path.join(ROOT, "icons", "icon-maskable-512.png")).convert("RGBA")
        view = im.crop((51, 51, 461, 461)).resize((220, 220), Image.LANCZOS)
        return view, squircle(view)

    tiles = []
    view, masked = adaptive()
    tiles.append(("적응형 · APK", view, masked))
    im = Image.open(os.path.join(res, "ic_launcher_round.png")).convert("RGBA")
    rnd = im.resize((220, 220), Image.LANCZOS)
    tiles.append(("원형 마스크", rnd, rnd))
    view, masked = maskable()
    tiles.append(("PWA maskable", view, masked))

    x = 80
    for label, view, masked in tiles:
        # 점선으로 60% 안전영역을 그린다
        guide = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
        gd = ImageDraw.Draw(guide)
        inset = int(220 * 0.20)
        gd.rounded_rectangle([inset, inset, 219 - inset, 219 - inset], radius=10,
                             outline=(120, 160, 255, 190), width=2)
        sheet.alpha_composite(view, (x, 620))
        sheet.alpha_composite(masked, (x, 620))
        sheet.alpha_composite(guide, (x, 620))
        d.text((x, 858), label, font=big, fill=(38, 40, 48, 255))
        x += 300

    path = os.path.join(DOWNLOADS, "v1.4.13-icon-check.png")
    sheet.convert("RGB").save(path)
    print(path)


icon_check()

# ---------------------------------------------------------------- 화면 검수
from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8871


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


srv = Server(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
pw = sync_playwright().start()
br = pw.chromium.launch()
URL = f"http://127.0.0.1:{PORT}/index.html"

for name, viewport, mobile in (("mobile", {"width": 390, "height": 844}, True),
                               ("pc", {"width": 1440, "height": 900}, False)):
    ctx = br.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="networkidle")
    pg.evaluate("localStorage.clear()")
    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(400)
    path = os.path.join(DOWNLOADS, f"v1.4.13-{name}.png")
    pg.screenshot(path=path)
    print(path)
    ctx.close()

br.close()
pw.stop()
srv.shutdown()
