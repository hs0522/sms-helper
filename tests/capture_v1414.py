"""v1.4.14 검수 컷 — 소프트 핑크 3D 테마

    python3 tests/capture_v1414.py

만드는 파일
    downloads/v1.4.14-pc.png      PC 1440×900
    downloads/v1.4.14-mobile.png  폰 390×844
    downloads/v1.4.14-widget.png  윈도우 위젯 420×760 (상단 바 포함)
    downloads/v1.4.14-pc-calc.png 계산기(중개보수 안내) 화면 — 색 검수용 내부 컷
"""
import functools
import http.server
import os
import socketserver
import subprocess
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS = "/workspace/downloads"
PORT = 8872
WIDGET_PORT = 8873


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

for name, viewport, mobile in (("mobile", {"width": 390, "height": 844}, True),
                               ("pc", {"width": 1440, "height": 900}, False)):
    ctx = br.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="networkidle")
    pg.evaluate("localStorage.clear()")
    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(400)
    path = os.path.join(DOWNLOADS, f"v1.4.14-{name}.png")
    pg.screenshot(path=path)
    print(path)
    ctx.close()

# 계산기 화면 — 중개보수 안내를 골라 금액을 넣고 결과 박스를 본다
ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
pg = ctx.new_page()
pg.goto(URL, wait_until="networkidle")
pg.evaluate("localStorage.clear()")
pg.reload(wait_until="networkidle")
pg.wait_for_timeout(300)
pg.get_by_text("중개보수", exact=False).first.click()
pg.wait_for_timeout(400)
for inp in pg.locator(".fields input.inp").all():
    if inp.is_visible():
        try:
            inp.fill("23")
            break
        except Exception:
            continue
pg.wait_for_timeout(400)
path = os.path.join(DOWNLOADS, "v1.4.14-pc-calc.png")
pg.screenshot(path=path)
print(path)
ctx.close()

# 윈도우 위젯 — 420×760 창, 상단 바 포함
ctx = br.new_context(viewport={"width": 420, "height": 760}, device_scale_factor=2)
pg = ctx.new_page()
pg.goto(f"http://127.0.0.1:{WIDGET_PORT}/index.html", wait_until="networkidle")
pg.wait_for_timeout(500)
path = os.path.join(DOWNLOADS, "v1.4.14-widget.png")
pg.screenshot(path=path)
print(path)
ctx.close()

br.close()
pw.stop()
srv.shutdown()
wsrv.shutdown()
