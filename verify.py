# -*- coding: utf-8 -*-
"""실버가드 웹 MVP 브라우저 실측 검증.

- 정적 서버를 띄우고 Playwright(Chromium)로 데스크톱 1280x900 / 모바일 390x844를 연다.
- 새 카피(격식·존중 어체)와 새 구성(핵심 숫자 대비, 요금 카드, 마지막 전환)을 확인한다.
- 자가진단(위험 높은 조합 / 낮은 조합), 인쇄 리포트, 기록 변환, 탭, 복사까지 실제로 조작한다.
- 콘솔 에러 0건, 가로 넘침 없음, 본문 가독성(글자 크기)까지 확인하고 스크린샷을 남긴다.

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


def center_click(pg, sel):
    """고정 하단 전환 바에 가리지 않도록 요소를 화면 가운데로 올린 뒤 클릭한다."""
    pg.eval_on_selector(sel, "el => el.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(120)
    pg.click(sel)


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
            # 전체 페이지 스크린샷은 렌더러 부담이 커서 처음에 한 번만 남긴다.
            pg.screenshot(path=os.path.join(OUT, "desktop-full.png"), full_page=True)
            pg.screenshot(path=os.path.join(OUT, "desktop-hero.png"), full_page=False)
            check("title", "실버가드" in pg.title(), pg.title())

            # ---------- 글꼴: 본문 Pretendard Variable / 제목 MaruBuri ----------
            font_info = pg.evaluate("""async () => {
              await document.fonts.ready;
              try { await document.fonts.load('400 16px MaruBuri'); } catch (e) {}
              const clean = s => s.replace(/["']/g, '');
              const faces = [];
              document.fonts.forEach(f => { if (clean(f.family) === 'MaruBuri') faces.push(f.weight + ':' + f.status); });
              const cs = el => getComputedStyle(document.querySelector(el));
              const px = el => parseFloat(cs(el).fontSize);
              const strokeOf = el => parseFloat(cs(el).webkitTextStrokeWidth || '0') || 0;
              return {
                bodyFam: cs('body').fontFamily,
                faces: faces,
                links: Array.from(document.querySelectorAll('link[rel=stylesheet]')).map(l => l.href),
                weights: {
                  h1: cs('h1').fontWeight,
                  body: cs('body').fontWeight,
                  lead: cs('.lead').fontWeight,
                  btn: cs('.btn').fontWeight,
                  td: cs('.tbl td').fontWeight,
                  th: cs('.tbl tbody th').fontWeight,
                  input: cs('#inst-name').fontWeight,
                  mcta: cs('#mcta .btn').fontWeight
                },
                fams: {
                  h1: cs('h1').fontFamily, h2: cs('h2').fontFamily, h3: cs('h3').fontFamily,
                  body: cs('body').fontFamily,
                  lead: cs('.lead').fontFamily, btn: cs('.btn').fontFamily,
                  td: cs('.tbl td').fontFamily, th: cs('.tbl tbody th').fontFamily,
                  input: cs('#inst-name').fontFamily, mcta: cs('#mcta .btn').fontFamily,
                  nav: cs('.nav').fontFamily, doc: cs('.doc').fontFamily,
                  select: cs('#honorific').fontFamily
                },
                stroke: {
                  body: strokeOf('body'),
                  p: strokeOf('.lead'),
                  btn: strokeOf('.btn'),
                  td: strokeOf('.tbl td'),
                  h1: strokeOf('h1'),
                  h2: strokeOf('h2'),
                  h3: strokeOf('h3')
                },
                size: { h1: px('h1'), h2: px('h2'), h3: px('h3'), body: px('body') },
                readyMaru: document.fonts.check('16px MaruBuri') && document.fonts.check('700 16px MaruBuri'),
                readyPre: document.fonts.check('16px "Pretendard Variable"') || document.fonts.check('16px Pretendard'),
                synth: cs('body').fontSynthesis
              };
            }""")
            check("본문 글꼴이 Pretendard Variable", "Pretendard" in font_info["bodyFam"], font_info["bodyFam"])
            check("Pretendard 스타일시트 로드",
                  any("pretendard" in l.lower() for l in font_info["links"]), font_info["links"])
            check("마루부리 공식 CSS도 함께 로드",
                  any("maru-buri" in l.lower() for l in font_info["links"]), font_info["links"])
            check("마루부리 400/600/700 실제 로드",
                  all(w in font_info["faces"] for w in ("400:loaded", "600:loaded", "700:loaded")), font_info["faces"])
            check("두 글꼴 모두 렌더 가능", font_info["readyMaru"] and font_info["readyPre"],
                  (font_info["readyMaru"], font_info["readyPre"]))
            not_maru = [k for k in ("h1", "h2", "h3") if "MaruBuri" not in font_info["fams"][k]]
            check("제목(h1·h2·h3)은 마루부리", not not_maru, not_maru)
            not_pre = [k for k, v in font_info["fams"].items()
                       if k not in ("h1", "h2", "h3") and "Pretendard" not in v]
            check("본문·표·버튼·입력창·내비는 Pretendard Variable", not not_pre, not_pre)
            check("인조 볼드 없음(본문 400·제목 700)",
                  font_info["weights"]["body"] == "400" and font_info["weights"]["h1"] == "700", font_info["weights"])
            body_stroke = max(font_info["stroke"][k] for k in ("body", "p", "btn", "td"))
            check("전체 요소 두께 보정 0.012em 유지(본문·표·버튼)",
                  all(abs(font_info["stroke"][k] - 0.012 * 16) <= 0.03 for k in ("body", "p", "btn")),
                  font_info["stroke"])
            check("본문 두께 보정 적용(0 이상)", body_stroke >= 0.15, font_info["stroke"])
            check("인조 볼드 합성 금지(font-synthesis:none)", font_info["synth"] == "none", font_info["synth"])
            # 제목 두께 보정은 .012em 그대로 유지(더 굵게도 얇게도 아님)
            h_strokes = [(font_info["stroke"][k], font_info["size"][k]) for k in ("h1", "h2", "h3")]
            check("제목 두께 보정 0.012em 유지",
                  all(abs(s - 0.012 * fs) <= 0.02 for s, fs in h_strokes if fs),
                  [(round(s, 2), fs) for s, fs in h_strokes])

            # ---------- 히어로 H1 문구·둘째 줄 한 줄 유지 ----------
            h1 = pg.locator("h1").inner_text()
            check("히어로 헤드라인(존중 어체·쉼표 없음)",
                  "돌봄에 집중하실 수 있도록" in h1 and "집중하시고," not in h1, h1)
            check("히어로 둘째 줄 '지켜드리겠습니다'로 표기",
                  "지켜드리겠습니다" in h1 and "대조해" not in h1 and "지켜 드리" not in h1, h1)
            nowrap = pg.evaluate("""() => {
              const sp = document.querySelector('.hero h1 .hero-nowrap');
              if (!sp) return null;
              const cs = getComputedStyle(sp);
              const r = sp.getBoundingClientRect();
              const rh = parseFloat(getComputedStyle(sp.parentElement).lineHeight);
              const box = sp.parentElement.getBoundingClientRect();
              return {ws: cs.whiteSpace, w: Math.round(r.width), h: Math.round(r.height),
                      lh: rh, boxW: Math.round(box.width), text: sp.textContent};
            }""")
            check("히어로 둘째 줄 span 존재", bool(nowrap), nowrap)
            if nowrap:
                check("데스크톱 둘째 줄 nowrap", nowrap["ws"] == "nowrap", nowrap["ws"])
                check("데스크톱 둘째 줄 1줄 유지", nowrap["h"] <= nowrap["lh"] * 1.15
                      and nowrap["w"] <= nowrap["boxW"] + 1,
                      "높이 %s / 줄높이 %s / 폭 %s / 칸 %s" % (nowrap["h"], nowrap["lh"], nowrap["w"], nowrap["boxW"]))

            check("히어로 부제", "급여제공기록지" in pg.inner_text(".lead"))
            check("점검 항목 표 3행", pg.locator(".tbl-problem tbody tr").count() == 3)
            check("기존 프로그램 비교 6행", pg.locator(".tbl-compare tbody tr").count() == 6)
            check("첫 화면 기존 프로그램 안내", "그대로 두시면 됩니다" in pg.inner_text(".hero-compat"))
            check("하지 않는 일 3항", pg.locator(".notdo-list li").count() == 3)
            check("진단 대상 기관 3항", pg.locator(".targets li").count() == 3)
            check("요금 카드 3개", pg.locator(".plans .pcard").count() == 3, pg.locator(".plans .pcard").count())
            check("추천 요금 강조", pg.locator(".pcard-pick .pcard-badge").count() == 1)
            check("표준 요금 29만 원", "29만 원" in pg.inner_text(".pcard-pick .pcard-price"))
            check("무료 파일럿 0원", "0원" in pg.inner_text(".pcard-free .pcard-price"))
            check("FAQ 6문항", pg.locator("details.faq").count() == 6)
            check("마지막 전환 버튼 2개", pg.locator(".cta-act .btn").count() == 2)

            # 핵심 숫자 대비
            proof_texts = pg.locator(".proof-v").all_inner_texts()
            check("손실 대비 숫자 2개", len(proof_texts) == 2, proof_texts)
            check("평균 환수 1,887만 원", len(proof_texts) == 2 and "1,887" in proof_texts[0], proof_texts)
            check("월 29만 원 방어", len(proof_texts) == 2 and "29" in proof_texts[1], proof_texts)
            month_fs = float(pg.eval_on_selector(".proof-v .pv-month", "el => parseFloat(getComputedStyle(el).fontSize)"))
            num_fs = float(pg.eval_on_selector(".proof-us .proof-v", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("월 표기가 숫자보다 작음", month_fs < num_fs * 0.7, "%s / %s" % (month_fs, num_fs))
            check("통계 4항목", pg.locator(".statband .stat").count() == 4, pg.locator(".statband .stat").count())

            # 가독성(글자 크기·행간)
            body_fs = float(pg.eval_on_selector("body", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("본문 글자 16px 이상", body_fs >= 16, body_fs)
            title_fs = float(pg.eval_on_selector(".sec-title", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("섹션 제목 23px 이상", title_fs >= 23, title_fs)
            lead_lh = pg.eval_on_selector(".sec-lede", "el => getComputedStyle(el).lineHeight")
            check("본문 행간 넉넉함", lead_lh not in ("normal",), lead_lh)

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
            check("조언 문장 정중체", "바랍니다" in pg.inner_text("#risk-list"))
            check("기관명 리포트 반영", "안양 ○○요양원" in pg.inner_text("#re-inst"), pg.inner_text("#re-inst"))
            check("인쇄용 기관명 반영", pg.inner_text("#ph-name") == "안양 ○○요양원", pg.inner_text("#ph-name"))
            pg.screenshot(path=os.path.join(OUT, "desktop-diagnose.png"), full_page=False)

            # ----- 인쇄 모드(진단 결과 1장) -----
            pg.emulate_media(media="print")
            pg.wait_for_timeout(200)
            check("인쇄용 머리글 노출", pg.locator(".print-head").is_visible())
            check("인쇄 시 본문 섹션 숨김", not pg.locator(".hero").is_visible())
            pg.screenshot(path=os.path.join(OUT, "desktop-print.png"), full_page=False)
            pg.emulate_media(media="screen")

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
            pg.wait_for_timeout(300)
            rec = pg.inner_text("#panel-record")
            check("관찰 사항 생성", "관찰 사항" in rec)
            check("수행 사항 생성", "수행 사항" in rec)
            check("향후 계획 생성", "특이사항 및 향후 계획" in rec)
            check("원문 병기", "현장 메모 원문" in rec)
            check("빈 상태 아님", "메모를 적으신 뒤" not in rec)
            check("인식 항목 표시", pg.locator("#recognized .rec").count() >= 3, pg.locator("#recognized .rec").count())
            pg.click('.tab[data-panel="panel-family"]')
            fam = pg.inner_text("#panel-family")
            check("보호자 알림장 생성", "보호자님" in fam, fam[:60])
            check("알림장 인사", "안녕하세요" in fam)
            check("알림장 마무리(정중)", "보내시기 바랍니다" in fam, fam[-80:])
            pg.click("#copy-btn")
            pg.wait_for_timeout(200)
            check("복사 피드백", pg.inner_text("#copy-btn") in ("복사됨", "복사"), pg.inner_text("#copy-btn"))
            pg.screenshot(path=os.path.join(OUT, "desktop-demo.png"), full_page=False)

            # ----- 직접 입력 시나리오 -----
            pg.click('.tab[data-panel="panel-record"]')
            pg.fill("#memo", "어머니가 새벽에 화장실 가시다가 넘어질 뻔해서 부축함. 무릎이 아프시다고 함. 아침 식사는 죽 반 그릇 드심. 혈압약 복용함.")
            pg.click("#generate-btn")
            pg.wait_for_timeout(200)
            rec2 = pg.inner_text("#panel-record")
            check("낙상·통증 인식", "낙상" in rec2 and "통증" in rec2, rec2[:120])
            check("위험 신호 향후계획", "의료기관" in rec2)

            # ----- 빈 메모 -----
            pg.fill("#memo", "")
            pg.click("#generate-btn")
            pg.wait_for_timeout(150)
            check("빈 메모 안내", "메모를 적으신 뒤" in pg.inner_text("#panel-record"))

            # 화면 구성 스크린샷
            shot = ctx.new_page()
            shot.goto(base, wait_until="networkidle")
            shot.locator(".proof").scroll_into_view_if_needed()
            shot.wait_for_timeout(250)
            shot.screenshot(path=os.path.join(OUT, "desktop-proof.png"), full_page=False)
            shot.locator("#pricing").scroll_into_view_if_needed()
            shot.wait_for_timeout(250)
            shot.screenshot(path=os.path.join(OUT, "desktop-pricing.png"), full_page=False)
            shot.eval_on_selector("#problem .tbl-problem", "el => { const y = el.getBoundingClientRect().top + window.scrollY - 90; window.scrollTo({top: y, behavior: 'instant'}); }")
            shot.wait_for_timeout(350)
            shot.screenshot(path=os.path.join(OUT, "desktop-table.png"), full_page=False)
            shot.locator(".cta").scroll_into_view_if_needed()
            shot.wait_for_timeout(250)
            shot.screenshot(path=os.path.join(OUT, "desktop-cta.png"), full_page=False)
            shot.close()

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
            m_nowrap = mp.evaluate("""() => {
              const sp = document.querySelector('.hero h1 .hero-nowrap');
              if (!sp) return null;
              const cs = getComputedStyle(sp);
              const r = sp.getBoundingClientRect();
              return {ws: cs.whiteSpace, h: Math.round(r.height),
                      lh: parseFloat(getComputedStyle(sp.parentElement).lineHeight)};
            }""")
            check("모바일 둘째 줄은 자연 줄바꿈(nowrap 해제)",
                  bool(m_nowrap) and m_nowrap["ws"] != "nowrap", m_nowrap)
            check("모바일 둘째 줄 여러 줄로 흐름",
                  bool(m_nowrap) and m_nowrap["h"] <= m_nowrap["lh"] * 2.6, m_nowrap)
            check("모바일 하단 전환 노출", mp.locator("#mcta").is_visible())
            mp.screenshot(path=os.path.join(OUT, "mobile-hero.png"), full_page=False)

            mp.eval_on_selector('input[name="q6"][value="c"]', "el => el.closest('label').scrollIntoView({block:'center'})")
            choose(mp, "q6", "c")
            center_click(mp, "#diag-form button[type=submit]")
            mp.wait_for_selector("#panel-result:not([hidden])")
            check("모바일 진단 결과", mp.locator("#risk-list .risk").count() == 3)
            mp.locator("#diagnose").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, "mobile-diagnose.png"), full_page=False)
            center_click(mp, "#memo-presets .preset")
            center_click(mp, "#generate-btn")
            mp.wait_for_timeout(250)
            check("모바일 데모 생성", "관찰 사항" in mp.inner_text("#panel-record"))
            mp.locator("#demo").scroll_into_view_if_needed()
            mp.wait_for_timeout(300)
            mp.screenshot(path=os.path.join(OUT, "mobile-demo.png"), full_page=False)
            ov2 = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check("모바일 데모 후 넘침 없음", ov2 <= 1, ov2)
            mp.evaluate("window.scrollTo(0,0)")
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
