# -*- coding: utf-8 -*-
"""라이브(배포본) 검증 — GitHub Pages와 사용자 도메인을 실제로 열어 확인한다."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # mvp/
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)
CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1155/chrome-linux/headless_shell"
os.environ["LD_LIBRARY_PATH"] = "/workspace/chromedeps/root/usr/lib/x86_64-linux-gnu" + (
    ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

URLS = [
    ("gh", "https://h2yj8j9c84-commits.github.io/silverguard/", "v3-live"),
    ("www", "http://www.silverguardcare.co.kr/", "v3-live-www"),
]
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("  — " + str(detail)) if detail and not ok else ""))


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for tag, url, shot in URLS:
            errs = []
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", ignore_https_errors=True, device_scale_factor=0.5)
            pg = ctx.new_page()
            pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            r = pg.goto(url + "?v=v3live", wait_until="networkidle", timeout=45000)
            check("%s 라이브 HTTP 200" % tag, r is not None and r.status == 200, getattr(r, "status", None))
            h1 = pg.inner_text("h1")
            check("%s 히어로 확정 문구" % tag, "어르신 돌봄에 집중하실 수 있도록" in h1 and "지켜드리겠습니다" in h1, h1)
            check("%s v3 대조 기준 칩" % tag, pg.locator(".evidence li").count() == 4, pg.locator(".evidence li").count())
            check("%s v3 계산 근거" % tag, pg.locator("details.calc").count() == 1)
            check("%s v3 상담 후 3단" % tag, pg.locator(".nextsteps li").count() == 3)
            check("%s v3 진행 막대" % tag, pg.locator("#readbar-fill").count() == 1)
            check("%s v3 요금 하루 환산" % tag, pg.locator(".pcard-sub").count() == 3)
            check("%s 공식 이메일만 노출" % tag,
                  "silverguardcare@gmail.com" in pg.inner_text(".site-foot")
                  and ("manguny" + "son") not in pg.content().lower())
            check("%s 콘솔 에러 0" % tag, len(errs) == 0, "; ".join(errs[:3]))
            check("%s 1280 넘침 없음" % tag,
                  pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1)
            pg.screenshot(path=os.path.join(OUT, shot + "-hero.png"))
            pg.locator("#pricing").scroll_into_view_if_needed()
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.path.join(OUT, shot + "-pricing.png"))
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(300)
            try:
                pg.screenshot(path=os.path.join(OUT, shot + "-full.png"), full_page=True, animations="disabled")
            except Exception as e:
                print("  (전체 캡처 생략: %s)" % str(e)[:60])
            ctx.close()

            mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                       is_mobile=True, has_touch=True, ignore_https_errors=True)
            mp = mctx.new_page()
            mp.on("pageerror", lambda e: errs.append("m-pageerror:" + str(e)))
            mp.goto(url + "?v=v3live", wait_until="networkidle", timeout=45000)
            check("%s 모바일 넘침 없음" % tag,
                  mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1,
                  mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
            mp.locator(".evidence").scroll_into_view_if_needed()
            mp.wait_for_timeout(400)
            mp.screenshot(path=os.path.join(OUT, shot + "-mobile-evidence.png"))
            mctx.close()
        browser.close()

    passed = sum(1 for _, ok in RESULTS if ok)
    print("\n라이브 결과: %d/%d" % (passed, len(RESULTS)))
    if passed != len(RESULTS):
        sys.exit(1)


if __name__ == "__main__":
    main()
