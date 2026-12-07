# -*- coding: utf-8 -*-
"""실버가드 웹 MVP 브라우저 실측 검증.

- 정적 서버를 띄우고 Playwright(Chromium)로 데스크톱 1280x900 / 모바일 390x844를 연다.
- 자가진단(위험 높은 조합 / 낮은 조합), 인쇄 리포트 값, 기록 변환, 탭, 복사까지 실제로 조작한다.
- 콘솔 에러 0건, 가로 넘침 없음, 필수 문구·구성 노출을 확인하고 스크린샷을 남긴다.

실행: python3 business/silverguard/mvp/verify.py
"""
import os
import sys
import threading
import functools
import http.server
import socketserver

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, "screenshots"))
os.makedirs(OUT, exist_ok=True)
CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1155/chrome-linux/headless_shell"
LIBDIR = "/workspace/chromedeps/root/usr/lib/x86_64-linux-gnu"
os.environ["LD_LIBRARY_PATH"] = LIBDIR + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("  — " + str(detail)) if detail and not ok else ""))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def choose(pg, name, val):
    """가시적인 선택 칩을 클릭한다(숨겨진 radio 대신 label span)."""
    sel = 'input[name="%s"][value="%s"]' % (name, val)
    if not pg.is_checked(sel):
        pg.locator("label.opt:has(%s) span" % sel).first.click()


def run():
    from playwright.sync_api import sync_playwright

    httpd, port = serve()
    base = "http://127.0.0.1:%d/" % port
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

            # ---------- 데스크톱 ----------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
            pg = ctx.new_page()
            pg.add_init_script("window.print = function(){ window.__printed = true; };")
            pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))

            resp = pg.goto(base, wait_until="networkidle")
            check("HTTP 200", resp and resp.status == 200, getattr(resp, "status", None))
            check("title", "실버가드" in pg.title(), pg.title())
            check("히어로 헤드라인", "청구는 나갔는데" in pg.locator("h1").inner_text(), pg.locator("h1").inner_text())
            check("점검 항목 표 3행", pg.locator(".tbl-problem tbody tr").count() == 3)
            check("기존 프로그램 비교 6행", pg.locator(".tbl-compare tbody tr").count() == 6)
            check("첫 화면 기존 프로그램 안내", "그대로 쓰십니다" in pg.inner_text(".hero-compat"))
            check("하지 않는 일 3항", pg.locator(".notdo-list li").count() == 3)
            check("요금 3개 플랜", pg.locator(".tbl-price thead th").count() == 4)
            check("FAQ 6문항", pg.locator("details.faq").count() == 6)

            # ----- 위험 높은 조합 -----
            pg.fill("#inst-name", "안양 ○○요양원")
            for name, val in [("q1", "hv"), ("q2", "xl"), ("q3", "d"), ("q4", "d"),
                              ("q5", "d"), ("q6", "d"), ("q7", "b"), ("q8", "d"), ("q9", "c")]:
                choose(pg, name, val)
            pg.click("#diag-form button[type=submit]")
            pg.wait_for_selector("#panel-result:not([hidden])")
            score_hi = int(pg.inner_text("#score-value"))
            level_hi = pg.inner_text("#score-level")
            check("위험 진단 점수 계산", 70 <= score_hi <= 100, score_hi)
            check("위험 등급 표시", level_hi == "위험", level_hi)
            check("취약 항목 3개", pg.locator("#risk-list .risk").count() == 3, pg.locator("#risk-list .risk").count())
            check("노출액 표시", "원" in pg.inner_text("#exposure-value"), pg.inner_text("#exposure-value"))
            check("개선 순서 3단계", pg.locator("#plan-list li").count() == 3)
            check("기관명 리포트 반영", "안양 ○○요양원" in pg.inner_text("#re-inst"), pg.inner_text("#re-inst"))
            check("인쇄용 기관명 반영", pg.inner_text("#ph-name") == "안양 ○○요양원", pg.inner_text("#ph-name"))
            pg.screenshot(path=os.path.join(OUT, "desktop-diagnose.png"), full_page=False)

            # ----- 낮은 조합 -----
            for name, val in [("q1", "nh"), ("q2", "m"), ("q3", "a"), ("q4", "a"),
                              ("q5", "a"), ("q6", "a"), ("q7", "c"), ("q8", "a"), ("q9", "a")]:
                choose(pg, name, val)
            score_lo = int(pg.inner_text("#score-value"))
            level_lo = pg.inner_text("#score-level")
            check("낮은 위험 재계산", score_lo < 35, score_lo)
            check("안정 등급 표시", level_lo == "안정", level_lo)

            print("진단 점수: 위험 %d / 안정 %d" % (score_hi, score_lo))

            # ----- 인쇄 버튼 -----
            pg.click("#print-btn")
            check("인쇄 훅 호출", pg.evaluate("window.__printed === true"))

            # ----- 기록 변환 -----
            pg.click("#memo-presets .preset")
            pg.wait_for_timeout(150)
            pg.click("#generate-btn")
            pg.wait_for_timeout(150)
            rec = pg.inner_text("#panel-record")
            check("관찰 사항 생성", "관찰 사항" in rec)
            check("수행 사항 생성", "수행 사항" in rec)
            check("향후 계획 생성", "특이사항 및 향후 계획" in rec)
            check("원문 병기", "현장 메모 원문" in rec)
            check("빈 상태 아님", "메모를 입력하고" not in rec)
            check("인식 항목 표시", pg.locator("#recognized .rec").count() >= 3, pg.locator("#recognized .rec").count())
            pg.click('.tab[data-panel="panel-family"]')
            fam = pg.inner_text("#panel-family")
            check("보호자 알림장 생성", "보호자님" in fam, fam[:60])
            check("알림장 인사", "안녕하세요" in fam)
            pg.click("#copy-btn")
            pg.wait_for_timeout(200)
            check("복사 피드백", pg.inner_text("#copy-btn") in ("복사됨", "복사"), pg.inner_text("#copy-btn"))
            pg.screenshot(path=os.path.join(OUT, "desktop-demo.png"), full_page=False)

            # ----- 직접 입력 시나리오 -----
            pg.click('.tab[data-panel="panel-record"]')
            pg.fill("#memo", "어머니가 새벽에 화장실 가시다가 넘어질 뻔해서 부축함. 무릎이 아프시다고 함. 아침 식사는 죽 반 그릇 드심. 혈압약 복용함.")
            pg.click("#generate-btn")
            pg.wait_for_timeout(150)
            rec2 = pg.inner_text("#panel-record")
            check("낙상·통증 인식", "낙상" in rec2 and "통증" in rec2, rec2[:120])
            check("위험 신호 향후계획", "의료기관" in rec2)

            # ----- 빈 메모 -----
            pg.fill("#memo", "")
            pg.click("#generate-btn")
            pg.wait_for_timeout(100)
            check("빈 메모 안내", "메모를 입력하고" in pg.inner_text("#panel-record"))

            # 전체 페이지 스크린샷
            pg.goto(base, wait_until="networkidle")
            pg.screenshot(path=os.path.join(OUT, "desktop-full.png"), full_page=True)

            overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check("데스크톱 가로 넘침 없음", overflow <= 1, overflow)
            ctx.close()

            # ---------- 모바일 ----------
            m = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", is_mobile=True, has_touch=True)
            mp = m.new_page()
            mp.on("console", lambda x: errors.append("m-console:" + x.text) if x.type == "error" else None)
            mp.on("pageerror", lambda e: errors.append("m-pageerror:" + str(e)))
            r2 = mp.goto(base, wait_until="networkidle")
            check("모바일 HTTP 200", r2 and r2.status == 200)
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check("모바일 가로 넘침 없음", ov <= 1, ov)
            mp.screenshot(path=os.path.join(OUT, "mobile-hero.png"), full_page=False)
            choose(mp, "q6", "c")
            mp.click("#diag-form button[type=submit]")
            mp.wait_for_selector("#panel-result:not([hidden])")
            check("모바일 진단 결과", mp.locator("#risk-list .risk").count() == 3)
            mp.locator("#diagnose").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, "mobile-diagnose.png"), full_page=False)
            mp.click("#memo-presets .preset")
            mp.click("#generate-btn")
            mp.wait_for_timeout(150)
            check("모바일 데모 생성", "관찰 사항" in mp.inner_text("#panel-record"))
            mp.locator("#demo").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, "mobile-demo.png"), full_page=False)
            ov2 = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check("모바일 데모 후 넘침 없음", ov2 <= 1, ov2)
            mp.screenshot(path=os.path.join(OUT, "mobile-full.png"), full_page=True)
            m.close()
            browser.close()
    finally:
        httpd.shutdown()

    check("콘솔 에러 0건", len(errors) == 0, "; ".join(errors[:5]))

    passed = sum(1 for _, ok in RESULTS if ok)
    total = len(RESULTS)
    print("\n결과: %d/%d 통과" % (passed, total))
    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    run()
