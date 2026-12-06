#!/usr/bin/env python3
"""확충된 청주 생활정보 로컬 검증: 목록 분할 렌더·더 보기·지도 더 찾기·상세 시트·모바일.

사용: python3 scripts/verify_expand.py
캡처: downloads/cheongju-expanded-places.png (PC), downloads/cheongju-expanded-places-mobile.png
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
PORT = 8766
OUT_PC = os.path.join(WS, "downloads", "cheongju-expanded-places.png")
OUT_MO = os.path.join(WS, "downloads", "cheongju-expanded-places-mobile.png")
OUT_MO2 = os.path.join(WS, "downloads", "cheongju-expanded-places-mobile-more.png")

places = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))["items"]
by_name = {p["name"]: p for p in places}
problems = []


def expect(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        problems.append(msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=BASE)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def goto(page, hash_):
    page.goto(f"http://127.0.0.1:{PORT}/index.html{hash_}", wait_until="load")
    page.wait_for_function("window.__CHEONGJU_READY === true", timeout=20000)


def main():
    httpd = serve()
    with sync_playwright() as pw:
        exe = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell")
        launch = {"args": ["--no-sandbox"]}
        if os.path.exists(exe):
            launch["executable_path"] = exe
        browser = pw.chromium.launch(**launch)

        # ── PC ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        goto(page, "#/life")
        print("\n[PC · 목록]")
        expect(page.locator(".place-card").count() == 36, f"첫 화면 카드 36개 (실제 {page.locator('.place-card').count()})")
        total_txt = page.locator("#resultLine").inner_text()
        expect(str(len(places)) in page.locator("#lifeTitle").inner_text(), f"제목에 전체 {len(places)}곳 표시")
        expect(page.locator("#moreBtn").count() == 1, "더 보기 버튼 표시")
        expect("더 보기" in page.locator("#moreBtn").inner_text(), f"버튼 문구: {page.locator('#moreBtn').inner_text()}")
        page.click("#moreBtn")
        page.wait_for_timeout(200)
        expect(page.locator(".place-card").count() == 76, f"더 보기 후 76개 (실제 {page.locator('.place-card').count()})")
        dom = page.evaluate("document.querySelectorAll('*').length")
        expect(dom < 4000, f"DOM 노드 {dom}개 (모바일 성능)")
        expect(page.evaluate("window.__CHEONGJU_ERRORS.length") == 0, "JS 런타임 오류 0건")

        print("\n[PC · 지도에서 더 찾기]")
        links = page.eval_on_selector_all(".find-more a", "els => els.map(e => ({h: e.href, t: e.textContent.trim()}))")
        expect(len(links) == 2, f"네이버·카카오 바로가기 2개 (실제 {len(links)})")
        expect(any("map.naver.com" in l["h"] for l in links), "네이버 지도 링크")
        expect(any("map.kakao.com" in l["h"] for l in links), "카카오맵 링크")
        expect(all("청주" in l["h"] or "%EC%B2%AD%EC%A3%BC" in l["h"] for l in links), f"기본 검색어 포함: {links[0]['h']}")

        print("\n[PC · 카페 필터 · 오송]")
        page.click('[data-action="cat"][data-cat="cafe"]')
        page.wait_for_timeout(300)
        expect(page.locator(".place-card").count() == 36, "필터 변경 시 36개로 초기화")
        txt = page.locator("#resultLine").inner_text()
        expect("140" in txt, f"카페 140곳 결과줄: {txt.strip()[:60]}")
        page.fill("#q", "오송")
        page.wait_for_timeout(400)
        names = page.eval_on_selector_all(".place-card .place-name", "els => els.map(e => e.textContent)")
        expect(any("오송" in n for n in names), f"검색 '오송' 결과: {names[:4]}")
        expect(link_check(page), "검색어 반영된 지도 링크")

        print("\n[PC · 새 카페 상세 시트]")
        p = by_name["스타벅스 청주오송점"]
        goto(page, f"#/life?cat=cafe&q={quote('스타벅스 청주오송')}")
        page.wait_for_timeout(300)
        page.locator('.place-card [data-action="open-place"]').first.click()
        page.wait_for_selector("#sheetWrap:not([hidden])")
        sheet = page.locator("#sheet").inner_text()
        expect("스타벅스" in sheet, "장소명 표시")
        expect("★" in sheet and "카카오" in sheet, "카카오 별점 표시")
        expect(page.locator(".hours-table tr td", has_text="06:30").count() >= 1, "요일별 영업시간(06:30~) 표시")
        expect(page.locator(".sheet-navi .navi-btn").count() == 3, "길찾기 3버튼")
        expect(page.locator('.sheet-actions a[href^="tel:"]').count() == 1, "전화 버튼")
        expect("2026-12-03 확인 기준" in sheet, "확인 기준일 2026-12-03")
        page.locator(".sheet-close").click()

        print("\n[PC · 영업시간 미확인 가게]")
        goto(page, f"#/life?cat=all&q={quote('우리아빠짬뽕가게')}")
        page.wait_for_timeout(300)
        chip = page.locator(".place-card .status").first.inner_text()
        expect("영업시간 확인" in chip, f"상태 칩: {chip}")
        page.locator('.place-card [data-action="open-place"]').first.click()
        page.wait_for_selector("#sheetWrap:not([hidden])")
        expect("확인 필요" in page.locator("#sheet").inner_text(), "시트에 '확인 필요' 표시")
        expect("영업시간이 확인되지 않았어요" in page.locator("#sheet").inner_text(), "미확인 안내 문구")
        page.locator(".sheet-close").click()

        print("\n[PC · 홈 지금 문 연 곳]")
        goto(page, "#/home")
        page.wait_for_timeout(300)
        stats = page.locator(".open-cats").inner_text()
        nums = [int(x) for x in __import__("re").findall(r"\d+", stats)]
        expect(nums and nums[0] > 0, f"지금 문 연 곳 숫자: {stats.replace(chr(10), ' ')}")
        expect(not errors, f"PC 콘솔 오류 {len(errors)}건 " + ("; ".join(errors[:4]) if errors else ""))

        # PC 캡처: 목록이 잘 보이는 지점
        goto(page, "#/life")
        page.wait_for_timeout(400)
        page.screenshot(path=OUT_PC, full_page=False)
        print(f"  캡처 {OUT_PC}")
        ctx.close()

        # ── 모바일 ──
        print("\n[모바일]")
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR",
                                  user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
        page = ctx.new_page()
        merrors = []
        page.on("pageerror", lambda e: merrors.append(f"pageerror: {e}"))
        page.on("console", lambda m: merrors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        goto(page, "#/life?cat=food")
        page.wait_for_timeout(400)
        expect(page.locator(".place-card").count() == 36, f"모바일 첫 카드 36개 ({page.locator('.place-card').count()})")
        expect(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "가로 스크롤 없음")
        expect(page.locator("#moreBtn").is_visible(), "더 보기 버튼 보임")
        expect(page.locator(".find-more").count() == 1, "지도 더 찾기 블록")
        page.locator("#placeList").scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=OUT_MO)
        print(f"  캡처 {OUT_MO}")
        page.locator(".find-more").scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        page.screenshot(path=OUT_MO2)
        print(f"  캡처 {OUT_MO2}")
        t0 = page.evaluate("performance.now()")
        expect(not merrors, f"모바일 콘솔 오류 {len(merrors)}건 " + ("; ".join(merrors[:4]) if merrors else ""))
        ctx.close()
        browser.close()
    httpd.shutdown()
    print("\n" + ("전체 통과" if not problems else f"{len(problems)}건 실패"))
    return 1 if problems else 0


def link_check(page):
    hrefs = page.eval_on_selector_all(".find-more a", "els => els.map(e => e.getAttribute('href'))")
    return any("%EC%98%A4%EC%86%A1" in (h or "") for h in hrefs)


if __name__ == "__main__":
    sys.exit(main())
