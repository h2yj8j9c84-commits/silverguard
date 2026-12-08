# -*- coding: utf-8 -*-
"""라이브(배포본) 검증 — GitHub Pages와 사용자 도메인을 실제로 열어 v4 화면과 기능을 확인한다."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # mvp/
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)
CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1155/chrome-linux/headless_shell"
os.environ["LD_LIBRARY_PATH"] = "/workspace/chromedeps/root/usr/lib/x86_64-linux-gnu" + (
    ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

URLS = [
    ("gh", "https://h2yj8j9c84-commits.github.io/silverguard/", "v4-daejolink-style-live-gh"),
    ("www", "http://www.silverguardcare.co.kr/", "v4-daejolink-style-live-www"),
]
# GitHub Pages 주소는 CNAME(www.silverguardcare.co.kr)으로 301 이동한다. 두 주소 모두 이 사이트로 본다.
OWN_HOSTS = {"h2yj8j9c84-commits.github.io", "www.silverguardcare.co.kr", "silverguardcare.co.kr"}
HIGH = [("q1", "hv"), ("q2", "xl"), ("q3", "d"), ("q4", "d"), ("q5", "d"), ("q6", "d"), ("q7", "b"), ("q8", "d"), ("q9", "c")]
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("  — " + str(detail)) if detail and not ok else ""))


def choose(pg, pairs):
    for name, val in pairs:
        sel = 'input[name="%s"][value="%s"]' % (name, val)
        if not pg.is_checked(sel):
            pg.locator("label.opt:has(%s) span" % sel).first.click()


def top(pg):
    """부드러운 스크롤을 잠시 끄고 맨 위로 올린 뒤 캡처한다(히어로 증거 사진)."""
    pg.evaluate("document.documentElement.style.scrollBehavior='auto'; document.scrollingElement.scrollTop=0")
    pg.wait_for_timeout(400)


def overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for tag, url, shot in URLS:
            errs = []
            ext = set()
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR",
                                      ignore_https_errors=True)
            pg = ctx.new_page()
            pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            pg.on("request", lambda r: ext.add(r.url.split("/")[2])
                  if r.url.startswith("http") and r.url.split("/")[2] not in OWN_HOSTS else None)
            r = pg.goto(url + "?v=v4live", wait_until="networkidle", timeout=45000)
            check("%s 라이브 HTTP 200" % tag, r is not None and r.status == 200, getattr(r, "status", None))

            # 확정 카피
            h1 = pg.inner_text("h1")
            check("%s 히어로 확정 문구(1줄)" % tag, "돌봄에 집중하실 수 있도록" in h1, h1)
            check("%s 히어로 확정 문구(2줄)" % tag, "청구와 기록" in h1 and "지켜드리겠습니다" in h1, h1)

            # 대조링크 디자인 시스템
            check("%s 상단 고정 헤더" % tag,
                  pg.eval_on_selector(".site-header", "el => getComputedStyle(el).position") == "sticky")
            brand = pg.evaluate("""() => {
              const t = document.querySelector('.site-header .logo-text');
              const e = document.querySelector('.site-header .logo-en');
              const lh = parseFloat(getComputedStyle(t).lineHeight);
              return {ko: t.textContent.trim(), en: e.textContent.trim(),
                      lines: Math.round(t.getBoundingClientRect().height / lh)};
            }""")
            check("%s 헤더 브랜드 실버가드케어·SilverGuard Care" % tag,
                  brand["ko"] == "실버가드케어" and brand["en"].upper() == "SILVERGUARD CARE" and brand["lines"] == 1, brand)
            og = pg.get_attribute('meta[property="og:title"]', "content") or ""
            check("%s 탭 제목·og:title 실버가드케어" % tag,
                  pg.title().startswith("실버가드케어") and og.startswith("실버가드케어"),
                  {"title": pg.title(), "og": og})
            fbrand = pg.evaluate("""() => {
              const t = document.querySelector('.site-footer .logo-text');
              const e = document.querySelector('.site-footer .logo-en');
              const b = document.querySelector('#panel-result .print-head .ph-brand');
              return {ko: t.textContent.trim(), en: e.textContent.trim(),
                      lines: Math.round(t.getBoundingClientRect().height / parseFloat(getComputedStyle(t).lineHeight)),
                      print: b ? b.textContent.trim() : null};
            }""")
            check("%s 푸터·인쇄 머리 브랜드 실버가드케어·SilverGuard Care" % tag,
                  fbrand["ko"] == "실버가드케어" and fbrand["en"].upper() == "SILVERGUARD CARE"
                  and fbrand["lines"] == 1 and fbrand["print"] == "실버가드케어 SilverGuard Care", fbrand)
            check("%s 내비 7개" % tag, pg.locator(".site-nav a").count() == 7, pg.locator(".site-nav a").count())
            check("%s 히어로 2단" % tag,
                  pg.evaluate("getComputedStyle(document.querySelector('.hero-grid')).gridTemplateColumns.split(' ').length") == 2)
            check("%s 근거 스트립 4칸" % tag, pg.locator(".proof-strip .proof-item").count() == 4)
            check("%s 01~08 kicker" % tag, pg.locator(".kicker .k-idx").all_inner_texts() == [str(i).zfill(2) for i in range(1, 9)],
                  pg.locator(".kicker .k-idx").all_inner_texts())
            check("%s 비교표 강조 열" % tag,
                  pg.eval_on_selector("#compare .compare-table thead th.ours", "el => getComputedStyle(el).backgroundColor") == "rgb(36, 71, 216)")
            check("%s 작업실 탭 2개" % tag, pg.locator(".app-tabs .tab-btn").count() == 2)
            check("%s 요금 카드 3개" % tag, pg.locator(".price-grid .price-card").count() == 3)
            check("%s 다크 보안 카드 4개" % tag, pg.locator("#security .trust-card").count() == 4)
            check("%s FAQ 6문항" % tag, pg.locator("#faq .faq-item").count() == 6)

            # 기능: 진단 9문항
            check("%s 진단 문항 9개" % tag, pg.locator("#diag-form fieldset.q").count() == 9)
            check("%s 미리 고른 값 없음" % tag,
                  pg.evaluate("document.querySelectorAll('#diag-form input[type=radio]:checked').length") == 0)
            pg.fill("#inst-name", "라이브 점검 기관")
            choose(pg, HIGH)
            pg.click("#diag-submit")
            pg.wait_for_selector("#panel-result:not([hidden])", timeout=15000)
            score = int(pg.inner_text("#score-value"))
            check("%s 진단 점수 계산(70~100)" % tag, 70 <= score <= 100, score)
            check("%s 취약 항목·노출액·90일 순서" % tag,
                  pg.locator("#risk-list .risk").count() == 3
                  and "원" in pg.inner_text("#exposure-value")
                  and pg.locator("#plan-list li").count() == 3)
            pg.add_style_tag(content=".site-header{position:static !important}")
            pg.locator("#diag-panel").screenshot(path=os.path.join(OUT, shot + "-diagnose-result.png"))
            pg.locator("#app-shell-root") if False else None
            pg.locator(".app-shell").screenshot(path=os.path.join(OUT, shot + "-workspace.png"))
            pg.emulate_media(media="print")
            pg.wait_for_timeout(200)
            pg.emulate_media(media="screen")

            # 기능: 기록 변환
            pg.click('.app-tabs .tab-btn[data-tab="record"]')
            pg.wait_for_timeout(300)
            pg.click("#memo-presets .preset")
            pg.wait_for_timeout(200)
            pg.click("#generate-btn")
            pg.wait_for_timeout(300)
            rec = pg.inner_text("#panel-record")
            check("%s 기록 변환 생성" % tag, "관찰 사항" in rec and "특이사항 및 향후 계획" in rec, rec[:60])
            pg.click("#rtab-family")
            check("%s 보호자 알림장 생성" % tag, "보호자님" in pg.inner_text("#panel-family"))

            # 요금·계산 근거
            check("%s 스탠다드 29만 원" % tag, "29만" in pg.inner_text(".price-card.featured .price-amount"))
            check("%s 계산 근거 접이식" % tag, pg.locator("details.calc").count() == 1)
            pg.locator("#pricing").scroll_into_view_if_needed()
            pg.wait_for_timeout(400)

            # 공식 메일·개인정보
            check("%s 공식 이메일만 노출" % tag,
                  "silverguardcare@gmail.com" in pg.inner_text(".site-footer")
                  and ("manguny" + "son") not in pg.content().lower())
            check("%s 외부 도메인 요청 0건" % tag, len(ext) == 0, sorted(ext))
            check("%s 콘솔 에러 0" % tag, len(errs) == 0, "; ".join(errs[:3]))
            check("%s 1280 넘침 없음" % tag, overflow(pg) <= 1, overflow(pg))

            top(pg)
            pg.screenshot(path=os.path.join(OUT, shot + "-hero.png"))
            pg.locator("#pricing").scroll_into_view_if_needed()
            pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(OUT, shot + "-pricing.png"))
            pg.locator("#security").scroll_into_view_if_needed()
            pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(OUT, shot + "-security.png"))
            ctx.close()

            # 모바일 390
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                       is_mobile=True, has_touch=True, ignore_https_errors=True)
            mp = mctx.new_page()
            mp.on("pageerror", lambda e: errs.append("m-pageerror:" + str(e)))
            mp.goto(url + "?v=v4live", wait_until="networkidle", timeout=45000)
            check("%s 모바일 넘침 없음" % tag, overflow(mp) <= 1, overflow(mp))
            check("%s 모바일 비교표 카드형" % tag,
                  mp.eval_on_selector("#compare .compare-table", "el => getComputedStyle(el).display") == "block")
            mp.screenshot(path=os.path.join(OUT, shot + "-mobile-hero.png"))
            mp.locator("#compare").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, shot + "-mobile-compare.png"))
            mp.locator("#demo").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.locator('.app-tabs .tab-btn[data-tab="record"]').click()
            mp.click("#memo-presets .preset")
            mp.click("#generate-btn")
            mp.wait_for_timeout(300)
            check("%s 모바일 기록 변환" % tag, "관찰 사항" in mp.inner_text("#panel-record"))
            mp.locator("#demo").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, shot + "-mobile-record.png"))
            check("%s 모바일 넘침 없음(조작 후)" % tag, overflow(mp) <= 1, overflow(mp))
            mctx.close()

            # 320
            c = browser.new_context(viewport={"width": 320, "height": 760}, locale="ko-KR",
                                    is_mobile=True, has_touch=True, ignore_https_errors=True)
            np_ = c.new_page()
            np_.goto(url + "?v=v4live", wait_until="networkidle", timeout=45000)
            check("%s 320 넘침 없음" % tag, overflow(np_) <= 1, overflow(np_))
            np_.screenshot(path=os.path.join(OUT, shot + "-320.png"))
            c.close()
        browser.close()

    passed = sum(1 for _, ok in RESULTS if ok)
    print("\n라이브 결과: %d/%d" % (passed, len(RESULTS)))
    if passed != len(RESULTS):
        sys.exit(1)


if __name__ == "__main__":
    main()
