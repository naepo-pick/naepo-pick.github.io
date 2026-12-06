import asyncio, sys
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8123/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        # 모바일
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path="/workspace/downloads/naepo-pick-mobile-home.png", full_page=False)
        for tab in ["life", "gas", "bus", "news"]:
            await pg.goto(URL + "#/" + tab)
            await pg.wait_for_timeout(2000)
            await pg.screenshot(path=f"/workspace/downloads/naepo-pick-mobile-{tab}.png")
        # PC
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900})
        pg2 = await ctx2.new_page()
        pg2.on("pageerror", lambda e: errs.append(str(e)))
        await pg2.goto(URL, wait_until="networkidle")
        await pg2.wait_for_timeout(2500)
        await pg2.screenshot(path="/workspace/downloads/naepo-pick-pc-home.png")
        body = await pg2.inner_text("body")
        checks = {
            "title": await pg2.title(),
            "places_txt": "688" in body,
            "no_cheongju": ("청주" not in body),
            "has_naepo": "내포" in body,
        }
        print(checks)
        print("console errors:", errs[:8])
        await b.close()

asyncio.run(main())
