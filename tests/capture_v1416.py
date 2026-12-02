"""v1.4.16 검수 컷 — 안쪽은 블랙+화이트, 하단 주요 버튼만 초록 B

    python3 tests/capture_v1416.py

만드는 파일
    downloads/sms-helper-final-pc.png      PC 1440×900
    downloads/sms-helper-final-mobile.png  폰 390×844
    downloads/v1.4.16-sheet.png            폰 390×844 · 목록 바텀시트
    downloads/v1.4.16-widget.png           윈도우 위젯 420×760 (상단 바 포함)

검수용 내부 컷(보고에는 쓰지 않음)
    browser/v1416-review/*.png             계산기 · 설정 · 달력 · 스위치 ON · 아이콘
"""
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS = "/workspace/downloads"
REVIEW = "/workspace/browser/v1416-review"
PORT = 8876
WIDGET_PORT = 8877


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve(port, directory):
    srv = Server(("127.0.0.1", port), functools.partial(Quiet, directory=directory))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


os.makedirs(DOWNLOADS, exist_ok=True)
os.makedirs(REVIEW, exist_ok=True)

srv = serve(PORT, ROOT)

# 윈도우 위젯 자산(상단 바가 끼워진 사본)을 새로 만든다
sys.path.insert(0, os.path.join(ROOT, "desktop"))
import prepare_www  # noqa: E402

www = os.path.join(ROOT, "desktop", "www")
prepare_www.prepare(www, ROOT)
wsrv = serve(WIDGET_PORT, www)

pw = sync_playwright().start()
br = pw.chromium.launch()

URL = f"http://127.0.0.1:{PORT}/index.html"
errors = []


def fresh(ctx):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="networkidle")
    pg.evaluate("localStorage.clear()")
    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(400)
    return pg


def shot(pg, path):
    pg.screenshot(path=path)
    print(path)


# ---------------- PC 1440×900 ----------------
ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
pg = fresh(ctx)
shot(pg, os.path.join(DOWNLOADS, "sms-helper-final-pc.png"))

# 검수용 — 스위치 ON(근저당) 화면
pg.get_by_text("계약 조건", exact=False).first.click()
pg.wait_for_timeout(350)
sw = pg.locator(".switch").first
if sw.count() and "is-on" not in (sw.get_attribute("class") or ""):
    sw.click()
    pg.wait_for_timeout(300)
shot(pg, os.path.join(REVIEW, "pc-switch-on.png"))

# 검수용 — 폰 설정 모달 · 달력
pg.locator("#btn-settings").click()
pg.wait_for_timeout(400)
shot(pg, os.path.join(REVIEW, "pc-settings.png"))
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)
ctx.close()

# ---------------- 폰 390×844 ----------------
ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                     has_touch=True, device_scale_factor=3)
pg = fresh(ctx)
shot(pg, os.path.join(DOWNLOADS, "sms-helper-final-mobile.png"))

# 폰 — 목록 바텀시트
pg.locator("#btn-sheet").click()
pg.wait_for_timeout(450)
shot(pg, os.path.join(DOWNLOADS, "v1.4.16-sheet.png"))
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)

# 폰 — 날짜 달력 팝업(고른 날짜 = 블랙)
date = pg.locator(".date-btn").first
if date.count():
    date.click()
    pg.wait_for_timeout(400)
    shot(pg, os.path.join(REVIEW, "mobile-calendar.png"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
ctx.close()

# ---------------- 아이콘·로고 검수용 ----------------
ctx = br.new_context(viewport={"width": 900, "height": 260}, device_scale_factor=3)
pg = ctx.new_page()
pg.goto(URL, wait_until="networkidle")
pg.wait_for_timeout(300)
pg.locator(".brand").screenshot(path=os.path.join(REVIEW, "brand.png"))
ctx.close()
ctx = br.new_context(viewport={"width": 512, "height": 512}, device_scale_factor=1)
pg = ctx.new_page()
pg.goto(f"http://127.0.0.1:{PORT}/icons/icon-512.png", wait_until="networkidle")
pg.wait_for_timeout(200)
shot(pg, os.path.join(REVIEW, "icon-512.png"))
ctx.close()

# ---------------- 윈도우 위젯 420×760 ----------------
ctx = br.new_context(viewport={"width": 420, "height": 760}, device_scale_factor=2)
pg = ctx.new_page()
pg.goto(f"http://127.0.0.1:{WIDGET_PORT}/index.html", wait_until="networkidle")
pg.wait_for_timeout(500)
shot(pg, os.path.join(DOWNLOADS, "v1.4.16-widget.png"))
ctx.close()

print("pageerrors:", errors)
br.close()
pw.stop()
srv.shutdown()
wsrv.shutdown()
