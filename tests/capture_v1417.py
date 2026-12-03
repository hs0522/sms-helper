"""v1.4.17 검수 컷 — 계약관리(다가오는 일정 · 계약 목록)와 12번 중도금 안내

    python3 tests/capture_v1417.py

만드는 파일
    work/sms-helper-contract-load-pc.png   PC 1200×880 — 계약관리 일정 · 계약 목록 (가로 2장)
    work/sms-helper-contract-load-mo.png   폰 390×844  — 12번 중도금 · 계약관리 일정 · 계약 목록 (가로 3장)

검수용 내부 컷(보고에는 쓰지 않음)
    browser/v1417-review/*.png
"""
import datetime
import functools
import http.server
import json
import os
import socketserver
import threading

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = "/workspace/work"
REVIEW = "/workspace/browser/v1417-review"
PORT = 8878

os.makedirs(WORK, exist_ok=True)
os.makedirs(REVIEW, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


srv = Server(("127.0.0.1", PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/index.html"


def dday(days):
    return (datetime.date.today() + datetime.timedelta(days=days)).isoformat()


CONTRACTS = {"v": 1, "list": [
    {"id": "c1", "complex": "마포래미안푸르지오", "dong": "105", "ho": "901",
     "trade": "매매", "amount": 240000, "deposit": "", "rent": "",
     "account": "국민 47900201037629 박소미", "memo": "매수인 박소미 · 잔금 은행 방문",
     "pay": {"gyeyak": [{"amount": 24000, "date": {"date": dday(-2), "hour": 14, "min": 0}}],
             "jung": [{"amount": 48000, "date": {"date": dday(3), "hour": 10, "min": 0}}],
             "jan": [{"amount": "", "date": {"date": dday(43), "hour": 10, "min": 0}}]},
     "done": {"gyeyak:0": True}, "createdAt": 1, "updatedAt": 1},
    {"id": "c2", "complex": "마포래미안푸르지오", "dong": "204", "ho": "101",
     "trade": "전세", "amount": 90000, "deposit": "", "rent": "",
     "account": "우리은행 1002762106047 황호선", "memo": "",
     "pay": {"gyeyak": [{"amount": 9000, "date": {"date": dday(0), "hour": 11, "min": 0}}],
             "jan": [{"amount": 81000, "date": {"date": dday(28), "hour": 10, "min": 0}}]},
     "done": {}, "createdAt": 2, "updatedAt": 2},
    {"id": "c3", "complex": "마포래미안푸르지오", "dong": "208", "ho": "1103",
     "trade": "월세", "amount": "", "deposit": 10000, "rent": 300,
     "account": "하나은행 54791017281007 황호선", "memo": "",
     "pay": {"gyeyak": [{"amount": 1000, "date": {"date": dday(9), "hour": 15, "min": 0}}]},
     "done": {}, "createdAt": 3, "updatedAt": 3},
]}


def fresh(ctx):
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('sms_helper_saved_contracts_v1', %s);"
                       % json.dumps(json.dumps(CONTRACTS)))
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_timeout(500)
    return pg


def shot(pg, path):
    pg.screenshot(path=path)
    print(path)
    return path


FONT_DIR = "/workspace/.fonts"


def title_font(size):
    for name in ("Freesentation-7Bold.ttf", "Freesentation-6SemiBold.ttf", "NanumGothic-Bold.ttf"):
        fp = os.path.join(FONT_DIR, name)
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def body_font(size):
    for name in ("Freesentation-4Regular.ttf", "Freesentation-5Medium.ttf"):
        fp = os.path.join(FONT_DIR, name)
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def compose(paths, captions, out, title, note, panel_w=420):
    """화면들을 같은 폭으로 줄여 가로로 나란히 놓고 아래에 설명을 붙인다"""
    imgs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        if im.width > panel_w:
            h = round(im.height * panel_w / im.width)
            im = im.resize((panel_w, h), Image.LANCZOS)
        imgs.append(im)
    pad, gap, top, cap_h = 40, 28, 104, 64
    width = pad * 2 + sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    height = top + max(i.height for i in imgs) + cap_h
    canvas = Image.new("RGB", (width, height), (250, 250, 251))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 34), title, fill=(24, 24, 27), font=title_font(34))
    if note:
        draw.text((pad, 74), note, fill=(113, 113, 122), font=body_font(21))
    x = pad
    for img, cap in zip(imgs, captions):
        canvas.paste(img, (x, top))
        draw.rectangle([x, top, x + img.width - 1, top + img.height - 1], outline=(228, 228, 231))
        draw.text((x + 2, top + img.height + 16), cap, fill=(82, 82, 91), font=body_font(22))
        x += img.width + gap
    canvas.save(out)
    print(out)


pw = sync_playwright().start()
br = pw.chromium.launch()
errors = []

# ---------------- PC 1200×880 ----------------
ctx = br.new_context(viewport={"width": 1200, "height": 880}, device_scale_factor=2)
pg = fresh(ctx)
pg.on("pageerror", lambda e: errors.append(str(e)))
pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
pg.click("#btn-contracts")
pg.wait_for_timeout(500)
pc_sched = shot(pg, os.path.join(REVIEW, "pc-schedule.png"))
pg.click('[data-ct-view="list"]')
pg.wait_for_timeout(450)
pc_list = shot(pg, os.path.join(REVIEW, "pc-list.png"))
compose([pc_sched, pc_list],
        ["다가오는 일정 — 약정·계약·중도금·잔금 D-day 타임라인", "계약 목록 — 건별 카드(다음 일정·금액 요약·계좌)"],
        os.path.join(WORK, "sms-helper-contract-load-pc.png"),
        "계약관리 — PC 1200 × 880",
        "저장한 계약 3건 · 일정 줄에서 「안내 문자 쓰기」 · 「완료」 체크, 카드에서 불러오기·문자 쓰기·수정·삭제",
        panel_w=700)
ctx.close()

# ---------------- 폰 390×844 ----------------
ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                     device_scale_factor=3)
pg = fresh(ctx)
pg.on("pageerror", lambda e: errors.append(str(e)))
pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
# 12번 중도금 — 계약을 불러와 안내 문자를 쓴 화면
pg.click("#btn-contracts")
pg.wait_for_timeout(400)
pg.click('[data-ct-view="schedule"]')
pg.wait_for_timeout(250)
mo_sched = shot(pg, os.path.join(REVIEW, "mo-schedule.png"))
pg.click('[data-ct-view="list"]')
pg.wait_for_timeout(300)
mo_list = shot(pg, os.path.join(REVIEW, "mo-list.png"))
# 일정에서 중도금 안내 문자 쓰기
pg.click('[data-ct-view="schedule"]')
pg.wait_for_timeout(250)
row = pg.locator(".ct-row").filter(has_text="중도금").first
row.locator("[data-ct-write]").click()
pg.wait_for_timeout(2300)          # 토스트가 사라진 뒤에 찍는다
pg.evaluate("() => window.scrollTo(0, 0)")
pg.wait_for_timeout(250)
mo_form = shot(pg, os.path.join(REVIEW, "mo-jung-form.png"))
# 미리보기 안에서 입금계좌 아래 문장이 보이도록 스크롤을 맨 아래로
pg.evaluate("() => { const t = document.querySelector('#preview'); if (t) t.scrollTop = t.scrollHeight; }")
pg.wait_for_timeout(200)
preview_path = os.path.join(REVIEW, "mo-jung-preview.png")
pg.locator(".preview-panel").screenshot(path=preview_path)
print(preview_path)
mo_prev = preview_path
jung_day = "{}월 {}일".format(int(dday(3)[5:7]), int(dday(3)[8:10]))
compose([mo_form, mo_prev, mo_sched, mo_list],
        ["12번 중도금 — 계약 저장/불러오기 · 그 단계로 열림", "미리보기 — 입금계좌 아래 당일 입금 시간 확인 한 줄",
         "계약관리 · 다가오는 일정 (D-day)", "계약관리 · 계약 목록 카드"],
        os.path.join(WORK, "sms-helper-contract-load-mo.png"),
        "계약관리 · 12번 중도금 — 폰 390 × 844",
        "「안내 문자 쓰기」로 12번이 중도금 · " + jung_day + " 10:00 로 채워집니다",
        panel_w=420)
ctx.close()

print("pageerrors:", errors)
br.close()
pw.stop()
srv.shutdown()
