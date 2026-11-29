"""v1.4.14 색 검수 — 팝업·시트·모달까지 훑는 내부 컷 (임시)

    python3 tests/capture_v1414_review.py
"""
import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "tmp/theme-review"
PORT = 8874


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


os.makedirs(os.path.join("/workspace", OUT), exist_ok=True)
srv = Server(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

pw = sync_playwright().start()
br = pw.chromium.launch()
URL = f"http://127.0.0.1:{PORT}/index.html"

ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
pg = ctx.new_page()
errors = []
pg.on("pageerror", lambda e: errors.append(str(e)))
pg.goto(URL, wait_until="networkidle")
pg.evaluate("localStorage.clear()")
pg.reload(wait_until="networkidle")
pg.wait_for_timeout(300)


def shot(name):
    p = os.path.join("/workspace", OUT, name)
    pg.screenshot(path=p)
    print(p)


# 달력 팝업
pg.locator(".fields .date-btn").first.click()
pg.wait_for_timeout(350)
shot("01-calendar.png")
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)

# 시간 휠 — 방문 희망 시간 문구를 고른다
row = pg.get_by_text("방문 희망 시간", exact=False)
if row.count():
    row.first.click()
    pg.wait_for_timeout(350)
    chips = pg.locator(".time-chip")
    if chips.count():
        chips.first.click()
        pg.wait_for_timeout(350)
        shot("02-wheel.png")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)

# 설정 모달
pg.locator("#btn-settings").click()
pg.wait_for_timeout(400)
shot("03-settings.png")
pg.keyboard.press("Escape")
pg.wait_for_timeout(250)

# 목록 시트 (폰)
ctx2 = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
pg2 = ctx2.new_page()
pg2.goto(URL, wait_until="networkidle")
pg2.evaluate("localStorage.clear()")
pg2.reload(wait_until="networkidle")
pg2.wait_for_timeout(300)
pg2.locator("#btn-sheet").click()
pg2.wait_for_timeout(400)
p = os.path.join("/workspace", OUT, "04-mobile-sheet.png")
pg2.screenshot(path=p)
print(p)

# 스낵바 — '비우기' 뒤 되돌리기
pg2.locator(".sheet .ghost").first.click()
pg2.wait_for_timeout(300)
pg2.locator("#btn-reset").click()
pg2.wait_for_timeout(400)
p = os.path.join("/workspace", OUT, "05-mobile-snack.png")
pg2.screenshot(path=p)
print(p)

print("pageerrors:", errors)
ctx.close()
ctx2.close()
br.close()
pw.stop()
srv.shutdown()
