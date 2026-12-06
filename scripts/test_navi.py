#!/usr/bin/env python3
"""길찾기 버튼 로컬 검증: 상세 시트 열기, 3종 href 생성, PC/모바일 레이아웃, 콘솔 오류.

사용: python3 scripts/test_navi.py
결과 캡처: downloads/cheongju-navi-pc.png, downloads/cheongju-navi-mobile.png
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
from urllib.parse import quote

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))
PORT = 8765
OUT_PC = os.path.join(WS, "downloads", "cheongju-navi-pc.png")
OUT_MO = os.path.join(WS, "downloads", "cheongju-navi-mobile.png")

places = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))["items"]
outing = json.load(open(os.path.join(BASE, "data", "outing.json"), encoding="utf-8"))["items"]

problems = []


def expect(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        problems.append(msg)


def expected(p):
    name = quote(p["name"], safe="")
    return {
        "kakao": f"https://map.kakao.com/link/to/{name},{p['lat']},{p['lng']}",
        "naver": f"https://map.naver.com/p/directions/-/{p['lng']},{p['lat']},{name},,/-/car",
        "tmap": f"tmap://route?goalname={name}&goalx={p['lng']}&goaly={p['lat']}",
    }


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=BASE)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check_sheet(page, p, label, screenshot=None, scroll=True):
    print(f"\n[{label}] {p['name']}")
    page.goto(f"http://127.0.0.1:{PORT}/index.html#/life", wait_until="load")
    page.wait_for_function("window.__CHEONGJU_READY === true", timeout=15000)
    card = page.locator(f'.place-card[data-id="{p["id"]}"]').first
    if card.count() == 0:
        # 필터 없이 목록에 없으면 상세 시트를 직접 연다
        page.evaluate("(id) => document.querySelector('[data-action=\"open-place\"]')", p["id"])
    card.locator('[data-action="open-place"]').last.click()
    page.wait_for_selector("#sheetWrap:not([hidden])")
    page.wait_for_selector(".sheet-navi", timeout=5000)
    expect(page.locator(".sheet-navi .navi-btn").count() == 3, "길찾기 버튼 3개 렌더링")

    hrefs = page.eval_on_selector_all(
        ".sheet-navi .navi-btn",
        "els => els.map(e => ({href: e.getAttribute('href'), cls: e.className, dis: e.getAttribute('aria-disabled')}))",
    )
    got = {h["cls"].split("navi-")[1].split()[0]: h for h in hrefs}
    exp = expected(p)
    expect(got["kakao"]["href"] == exp["kakao"], f"카카오맵 href = {got['kakao']['href']}")
    expect(got["naver"]["href"] == exp["naver"], f"네이버지도 href = {got['naver']['href']}")
    tmap = got["tmap"]["href"] or ""
    expect(tmap == exp["tmap"], f"티맵 href = {tmap}")
    expect(p["name"] in [p["name"]] and quote(p["name"], safe="") in (got["kakao"]["href"] or ""),
           "장소명 퍼센트 인코딩 확인")
    expect("\u00a0" not in tmap and " " not in tmap, "티맵 href 에 공백 없음")

    if scroll:
        page.eval_on_selector(".sheet-navi", "el => el.scrollIntoView({block:'center'})")
        page.wait_for_timeout(350)
    if screenshot:
        page.screenshot(path=screenshot)
        print(f"  캡처 {screenshot}")
    return got


def run():
    httpd = serve()
    with sync_playwright() as pw:
        exe = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell")
        launch = {"args": ["--no-sandbox"]}
        if os.path.exists(exe):
            launch["executable_path"] = exe

        # ── PC ──
        browser = pw.chromium.launch(**launch)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR",
                                  user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        got = check_sheet(page, places[0], "PC · 청주 생활정보", OUT_PC)
        expect("is-pc" in got["tmap"]["cls"], "PC에서 티맵 버튼이 '모바일 전용' 상태로 표시")
        expect(got["tmap"]["dis"] == "true", "PC에서 티맵 aria-disabled=true")

        # PC에서 티맵 클릭 → 앱 이동 없이 안내 토스트
        url_before = page.url
        page.click(".sheet-navi .navi-tmap")
        page.wait_for_timeout(400)
        toast = page.locator("#toast").inner_text()
        expect("티맵은 스마트폰" in toast, f"PC 티맵 클릭 안내 토스트: '{toast}'")
        expect(page.url == url_before, "PC 티맵 클릭 시 페이지 이동 없음")

        # 나들이 장소도 같은 3종 버튼
        page.goto(f"http://127.0.0.1:{PORT}/index.html#/life?cat=outing", wait_until="load")
        page.wait_for_function("window.__CHEONGJU_READY === true")
        page.wait_for_timeout(400)
        check_sheet(page, outing[0], "PC · 전국 나들이")

        expect(not errors, f"PC 콘솔/페이지 오류 {len(errors)}건 " + ("; ".join(errors[:5]) if errors else ""))
        ctx.close()

        # ── 모바일 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                                  has_touch=True, locale="ko-KR",
                                  user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
        page = ctx.new_page()
        merrors = []
        page.on("pageerror", lambda e: merrors.append(f"pageerror: {e}"))
        page.on("console", lambda m: merrors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        got = check_sheet(page, places[1], "모바일 · 청주 생활정보", OUT_MO)
        expect("is-pc" not in got["tmap"]["cls"], "모바일에서 티맵 버튼이 활성 상태")
        box = page.eval_on_selector(".navi-grid", "el => {const r = el.getBoundingClientRect(); return {w: r.width, h: r.height}}")
        expect(box["w"] <= 390 and box["h"] < 120, f"모바일 길찾기 버튼 한 줄 배치 (w={box['w']:.0f}, h={box['h']:.0f})")
        expect(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "모바일 가로 스크롤 없음")
        expect(not merrors, f"모바일 콘솔/페이지 오류 {len(merrors)}건 " + ("; ".join(merrors[:5]) if merrors else ""))
        ctx.close()
        browser.close()
    httpd.shutdown()

    print("\n" + ("전체 통과" if not problems else f"{len(problems)}건 실패"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(run())
