"""v1.4.15 검수 컷 — 맑은 화이트 바탕 + 핑크 포인트

    python3 tests/capture_v1415.py

만드는 파일
    downloads/v1.4.15-pc.png      PC 1440×900
    downloads/v1.4.15-mobile.png  폰 390×844
    downloads/v1.4.15-sheet.png   폰 390×844 · 목록 바텀시트 연 화면
    downloads/v1.4.15-widget.png  윈도우 위젯 420×760 (상단 바 포함)

검수용 내부 컷(보고에는 쓰지 않음)
    browser/v1415-review/*.png    계산기 · 설정 모달 · 달력 · 스낵바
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
REVIEW = "/workspace/browser/v1415-review"
PORT = 8874
WIDGET_PORT = 8875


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
shot(pg, os.path.join(DOWNLOADS, "v1.4.15-pc.png"))
ctx.close()

# ---------------- 폰 390×844 ----------------
ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                      has_touch=True, device_scale_factor=2)
pg = fresh(ctx)
shot(pg, os.path.join(DOWNLOADS, "v1.4.15-mobile.png"))

# ---------------- 폰 · 목록 바텀시트 ----------------
pg.locator("#btn-sheet").click()
pg.wait_for_timeout(450)
shot(pg, os.path.join(DOWNLOADS, "v1.4.15-sheet.png"))
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)

# 검수용 — 비우기 스낵바
pg.locator("#btn-reset").click()
pg.wait_for_timeout(400)
shot(pg, os.path.join(REVIEW, "mobile-snack.png"))
ctx.close()

# ---------------- PC 검수용 — 계산기·설정·달력 ----------------
ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
pg = fresh(ctx)
pg.get_by_text("중개보수", exact=False).first.click()
pg.wait_for_timeout(350)
for inp in pg.locator(".fields input.inp").all():
    if inp.is_visible():
        try:
            inp.fill("23")
            break
        except Exception:
            continue
pg.wait_for_timeout(350)
shot(pg, os.path.join(REVIEW, "pc-calc.png"))

pg.locator("#btn-settings").click()
pg.wait_for_timeout(400)
shot(pg, os.path.join(REVIEW, "pc-settings.png"))
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)

row = pg.get_by_text("집보기 일정", exact=False).first
row.click()
pg.wait_for_timeout(300)
date = pg.locator(".date-btn").first
if date.count():
    date.click()
    pg.wait_for_timeout(400)
    shot(pg, os.path.join(REVIEW, "pc-calendar.png"))
    pg.keyboard.press("Escape")
ctx.close()

# ---------------- 윈도우 위젯 420×760 ----------------
ctx = br.new_context(viewport={"width": 420, "height": 760}, device_scale_factor=2)
pg = ctx.new_page()
pg.goto(f"http://127.0.0.1:{WIDGET_PORT}/index.html", wait_until="networkidle")
pg.wait_for_timeout(500)
shot(pg, os.path.join(DOWNLOADS, "v1.4.15-widget.png"))
ctx.close()

print("pageerrors:", errors)
br.close()
pw.stop()
srv.shutdown()
wsrv.shutdown()
