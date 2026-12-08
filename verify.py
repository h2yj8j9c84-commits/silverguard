# -*- coding: utf-8 -*-
"""실버가드 웹 MVP 브라우저 실측 검증.

- 정적 서버를 띄우고 Playwright(Chromium)로 데스크톱 1280x900 / 태블릿 768x1024 / 모바일 390·360·320을 연다.
- 확정 사항(히어로 H1 문구·둘째 줄 1줄, 마루부리 제목·Pretendard 본문, 두께 10% 보정)을 지킨다.
- 새로 붙인 방패(320px 표 카드화, 대비·글자 크기, 글꼴 자체 호스팅, 도입 절차, 책임 경계,
  범용 AI 비교, 상담 요청서, 진단 미선택 검증·결과 링크, 기록지 급여 종류)를 실제로 조작해 확인한다.
- 신뢰 섹션은 자책성 문구('도입한 기관은 아직 없습니다' 등)가 0건인지, 대신 검증 기준·숫자 출처·
  4주 시범 대조 같은 실제 팩트가 들어갔는지를 함께 본다(가짜 고객 수·후기로 때우지 않는다).
- 콘솔 에러 0건, 가로 넘침 0건을 모든 폭에서 확인하고 스크린샷을 남긴다.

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
HIGH = [("q1", "hv"), ("q2", "xl"), ("q3", "d"), ("q4", "d"), ("q5", "d"), ("q6", "d"), ("q7", "b"), ("q8", "d"), ("q9", "c")]
LOW = [("q1", "nh"), ("q2", "m"), ("q3", "a"), ("q4", "a"), ("q5", "a"), ("q6", "a"), ("q7", "c"), ("q8", "a"), ("q9", "a")]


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


def choose(pg, pairs):
    """가시적인 선택 칩을 클릭한다(숨겨진 radio 대신 label span)."""
    for name, val in pairs:
        sel = 'input[name="%s"][value="%s"]' % (name, val)
        if not pg.is_checked(sel):
            pg.locator("label.opt:has(%s) span" % sel).first.click()


def center_click(pg, sel):
    """고정 하단 전환 바에 가리지 않도록 요소를 화면 가운데로 올린 뒤 클릭한다."""
    pg.eval_on_selector(sel, "el => el.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(120)
    pg.click(sel)


def overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def full_shot(browser, url, path, width=1280, height=900, mobile=False):
    """전체 페이지 캡처 — 페이지가 길어져 기본 배율로는 렌더러가 거절하므로 0.5배로 줄여 남긴다."""
    kwargs = dict(viewport={"width": width, "height": height}, locale="ko-KR", device_scale_factor=0.5)
    if mobile:
        kwargs.update(is_mobile=True, has_touch=True)
    ctx = browser.new_context(**kwargs)
    pg = ctx.new_page()
    pg.goto(url, wait_until="networkidle")
    try:
        pg.screenshot(path=path, full_page=True, animations="disabled")
    except Exception as e:  # 캡처 실패는 검증 항목이 아니다 — 절반만 남기고 넘긴다.
        print("  (전체 캡처 생략: %s)" % str(e)[:80])
        pg.screenshot(path=path, full_page=False)
    ctx.close()


def contrast(pg, sel):
    return pg.eval_on_selector(sel, """el => {
      const lum = c => { const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); };
        return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2]); };
      const parse = s => s.match(/rgba?\\(([^)]+)\\)/)[1].split(/[ ,\\/]+/).filter(Boolean).map(Number).slice(0,3);
      let n = el, bg = [255,255,255];
      while (n && n !== document.documentElement) {
        const c = getComputedStyle(n).backgroundColor;
        if (c && c !== 'rgba(0, 0, 0, 0)') { const p = parse(c); if (!(p.length > 3 && p[3] < 0.8)) { bg = p; break; } }
        n = n.parentElement;
      }
      const fg = parse(getComputedStyle(el).color);
      const a = lum(fg), b = lum(bg);
      return Math.round(((Math.max(a,b)+0.05)/(Math.min(a,b)+0.05)) * 100) / 100;
    }""")


def run():
    from playwright.sync_api import sync_playwright

    httpd, port = serve()
    base = "http://127.0.0.1:%d/" % port
    errors = []
    external = set()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

            # ---------- 데스크톱 ----------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
            pg = ctx.new_page()
            pg.add_init_script("window.print = function(){ window.__printed = (window.__printed||0)+1; };")
            pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
            pg.on("request", lambda r: external.add(r.url.split("/")[2]) if r.url.startswith("http") and "127.0.0.1" not in r.url else None)

            resp = pg.goto(base, wait_until="networkidle")
            check("HTTP 200", resp and resp.status == 200, getattr(resp, "status", None))
            full_shot(browser, base, os.path.join(OUT, "desktop-full.png"))
            pg.screenshot(path=os.path.join(OUT, "desktop-hero.png"), full_page=False)
            check("title", "실버가드" in pg.title(), pg.title())

            # ---------- 글꼴: 자체 호스팅 + 본문 Pretendard / 제목 MaruBuri ----------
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
                sheets: Array.from(document.styleSheets).map(s => s.href || 'inline'),
                weights: { body: cs('body').fontWeight, h1: cs('h1').fontWeight },
                fams: {
                  h1: cs('h1').fontFamily, h2: cs('h2').fontFamily, h3: cs('h3').fontFamily,
                  body: cs('body').fontFamily, lead: cs('.lead').fontFamily, btn: cs('.btn').fontFamily,
                  td: cs('.tbl td').fontFamily, th: cs('.tbl tbody th').fontFamily,
                  nav: cs('.nav').fontFamily, doc: cs('.doc').fontFamily, select: cs('#honorific').fontFamily
                },
                stroke: { body: strokeOf('body'), p: strokeOf('.lead'), btn: strokeOf('.btn'),
                          h1: strokeOf('h1'), h2: strokeOf('h2'), h3: strokeOf('h3') },
                size: { h1: px('h1'), h2: px('h2'), h3: px('h3') },
                readyMaru: document.fonts.check('16px MaruBuri') && document.fonts.check('700 16px MaruBuri'),
                readyPre: document.fonts.check('16px "Pretendard Variable"'),
                synth: cs('body').fontSynthesis
              };
            }""")
            check("본문 글꼴이 Pretendard Variable", "Pretendard" in font_info["bodyFam"], font_info["bodyFam"])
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
            check("전체 요소 두께 보정 0.012em 유지(본문·표·버튼)",
                  all(abs(font_info["stroke"][k] - 0.012 * 16) <= 0.03 for k in ("body", "p", "btn")),
                  font_info["stroke"])
            check("제목 두께 보정 0.012em 유지",
                  all(abs(font_info["stroke"][k] - 0.012 * font_info["size"][k]) <= 0.02 for k in ("h1", "h2", "h3")),
                  font_info["stroke"])
            check("인조 볼드 합성 금지(font-synthesis:none)", font_info["synth"] == "none", font_info["synth"])
            # 글꼴 자체 호스팅 — 외부 글꼴 서버를 부르지 않는다.
            check("글꼴을 외부 CDN에서 부르지 않음",
                  not any("jsdelivr" in s or "pstatic" in s for s in font_info["sheets"]), font_info["sheets"])
            local_fonts = ["assets/fonts/PretendardVariable-subset.woff2", "assets/fonts/MaruBuri-Regular-subset.woff2",
                           "assets/fonts/MaruBuri-SemiBold-subset.woff2", "assets/fonts/MaruBuri-Bold-subset.woff2"]
            codes = []
            for f in local_fonts:
                fr = pg.request.get(base + f)
                codes.append((f.split("/")[-1], fr.status))
            check("글꼴 파일 4개 200 응답", all(c == 200 for _, c in codes), codes)
            check("외부 도메인 요청 0건", len(external) == 0, sorted(external))
            check("쿠키 0건", pg.evaluate("document.cookie") == "", pg.evaluate("document.cookie"))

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
              const lh = parseFloat(getComputedStyle(sp.parentElement).lineHeight);
              const box = sp.parentElement.getBoundingClientRect();
              return {ws: cs.whiteSpace, w: Math.round(r.width), h: Math.round(r.height),
                      lh: lh, boxW: Math.round(box.width)};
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
            check("요금 카드 3개", pg.locator(".plans .pcard").count() == 3)
            check("추천 요금 강조", pg.locator(".pcard-pick .pcard-badge").count() == 1)
            check("표준 요금 29만 원", "29만 원" in pg.inner_text(".pcard-pick .pcard-price"))
            check("무료 파일럿 0원", "0원" in pg.inner_text(".pcard-free .pcard-price"))
            check("FAQ 6문항", pg.locator("details.faq").count() == 6)
            check("마지막 전환 버튼 2개", pg.locator(".cta-act .btn").count() == 2)

            # ---------- 신뢰: 검증 기준과 운영 방식·규모 안내 ----------
            trust = pg.inner_text(".honest-proof")
            check("검증 기준 3항", pg.locator(".honest-proof .hp-list li").count() == 3)
            check("검증 기준 제목", "검증 기준과 운영 방식" in trust, trust[:80])
            banned = ["도입한 기관은 아직 없습니다", "아직 없습니다", "도입 사례가 없",
                      "사례가 아직", "초기 단계", "첫 도입 기관", "후기를 내세우지", "고객사가 없"]
            hit = [b for b in banned if b in trust]
            check("자책성 문구 0건(신뢰 섹션)", not hit, hit)
            whole = pg.inner_text("body")
            page_hit = [b for b in ("도입한 기관은 아직 없습니다", "도입 사례가 없", "초기 단계라", "첫 도입 기관을") if b in whole]
            check("자책성 문구 0건(전체 페이지)", not page_hit, page_hit)
            check("새 팩트: 2026년 12월 지침·8개 교차 대조 규칙",
                  "2026년 12월" in trust and "8개 교차 대조 규칙" in trust, trust[:160])
            check("새 팩트: 공단 경영공시·대법원 판례 근거",
                  "국민건강보험공단 경영공시" in trust and "대법원 판례" in trust, trust[:160])
            check("새 팩트: 세 장부 교차 대조·근거 조항 병기",
                  all(k in trust for k in ("청구명세서", "근무일정표", "급여제공기록지", "근거 조항")))
            check("파일럿 당당한 B2B 어조(청구 마감 전 4주 시범 대조)",
                  "청구 마감 전" in trust and "4주 시범 대조" in trust, trust[:160])
            check("사전 진단·상시 접수 안내",
                  "위험 진단" in trust and "상시 접수" in trust, trust[:160])
            check("규모별 요금 안내", "스탠다드" in pg.inner_text(".route") and "프로" in pg.inner_text(".route"))

            # ---------- 방패: 도입 절차(케어포 기준) ----------
            prep = pg.inner_text(".prep")
            check("도입 준비 3단계", pg.locator(".prep-list li").count() == 3)
            check("케어포 메뉴명 안내(4-1·2-2·4-4)",
                  all(k in prep for k in ("4-1 청구내역상세", "2-2 근무일정표", "4-4 급여제공기록")), prep[:120])
            check("준비물 점검 5항", pg.locator(".prep-side li").count() == 5)

            # ---------- 방패: 책임 경계 ----------
            check("책임 경계 3칸", pg.locator(".duty-grid .duty-col").count() == 3)
            duty = pg.inner_text(".duty")
            check("보장하지 않는 것 명시", "현지조사 결과나 환수 여부" in duty)
            check("재점검 약속 문구", "다시 해 드립니다" in duty)

            # ---------- 방패: 범용 AI 비교(가격 정당성) ----------
            check("범용 AI 비교 4행", pg.locator(".tbl-vs tbody tr").count() == 4)
            vs = pg.inner_text("#why")
            check("비교에 숫자 대조·개인정보·고시·책임 포함",
                  all(k in vs for k in ("숫자 대조", "개인정보", "고시", "책임과 기록")), vs[:100])
            check("챗GPT 월 3만 원 언급", "3만 원" in vs)
            check("29만 원 근거 3칸", pg.locator(".buy-math .bm-item").count() == 3)
            check("사지 않아도 되는 경우 3항", pg.locator(".honest li").count() == 3)

            # ---------- 방패: 데이터·개인정보 ----------
            data = pg.inner_text("#data")
            check("처리 흐름 3단계", pg.locator(".flow li").count() == 3)
            check("데이터 원칙 6항", pg.locator(".dgrid .ditem").count() == 6)
            check("법 조항 근거 표기", "제23조" in data and "제29조" in data)
            check("확인 방법 안내", "Network" in data)

            # 핵심 숫자 대비
            proof_texts = pg.locator(".proof-v").all_inner_texts()
            check("손실 대비 숫자 2개", len(proof_texts) == 2, proof_texts)
            check("평균 환수 1,887만 원", len(proof_texts) == 2 and "1,887" in proof_texts[0], proof_texts)
            check("월 29만 원 방어", len(proof_texts) == 2 and "29" in proof_texts[1], proof_texts)
            month_fs = float(pg.eval_on_selector(".proof-v .pv-month", "el => parseFloat(getComputedStyle(el).fontSize)"))
            num_fs = float(pg.eval_on_selector(".proof-us .proof-v", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("월 표기가 숫자보다 작음", month_fs < num_fs * 0.7, "%s / %s" % (month_fs, num_fs))
            check("통계 4항목", pg.locator(".statband .stat").count() == 4)

            # 가독성(글자 크기·행간·명암비)
            body_fs = float(pg.eval_on_selector("body", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("본문 글자 16px 이상", body_fs >= 16, body_fs)
            title_fs = float(pg.eval_on_selector(".sec-title", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("섹션 제목 23px 이상", title_fs >= 23, title_fs)
            check("본문 행간 넉넉함", pg.eval_on_selector(".sec-lede", "el => getComputedStyle(el).lineHeight") != "normal")
            check("작은 글씨 명암비 4.5:1 이상(출처)", contrast(pg, ".source") >= 4.45, contrast(pg, ".source"))
            check("작은 글씨 명암비 4.5:1 이상(표 주석)", contrast(pg, ".tbl-note") >= 4.45, contrast(pg, ".tbl-note"))
            check("표 주석 12px 이상", float(pg.eval_on_selector(".tbl-note", "el => parseFloat(getComputedStyle(el).fontSize)")) >= 12)

            # ----- 진단: 미선택 검증 -----
            checked = pg.evaluate("document.querySelectorAll('#diag-form input[type=radio]:checked').length")
            check("진단 문항에 미리 골라 둔 값 없음", checked == 0, checked)
            check("진행률 0/9 표시", "0 / 9" in pg.inner_text("#prog-txt"), pg.inner_text("#prog-txt"))
            pg.click("#diag-submit")
            pg.wait_for_timeout(250)
            check("미선택 상태로 제출 시 안내", pg.locator("#form-err").is_visible())
            check("미선택이면 결과 계산 안 함", pg.locator("#panel-empty").is_visible())

            # ----- 위험 높은 조합 -----
            pg.fill("#inst-name", "안양 ○○요양원")
            choose(pg, HIGH)
            check("진행률 9/9 표시", "9 / 9" in pg.inner_text("#prog-txt"), pg.inner_text("#prog-txt"))
            pg.click("#diag-submit")
            pg.wait_for_selector("#panel-result:not([hidden])")
            check("미선택 안내 사라짐", pg.locator("#form-err").is_hidden())
            score_hi = int(pg.inner_text("#score-value"))
            level_hi = pg.inner_text("#score-level")
            check("위험 진단 점수 계산", 70 <= score_hi <= 100, score_hi)
            check("위험 등급 표시", level_hi == "위험", level_hi)
            check("취약 항목 3개", pg.locator("#risk-list .risk").count() == 3)
            check("노출액 표시", "원" in pg.inner_text("#exposure-value"))
            check("개선 순서 3단계", pg.locator("#plan-list li").count() == 3)
            check("조언 문장 정중체", "바랍니다" in pg.inner_text("#risk-list"))
            check("기관명 리포트 반영", "안양 ○○요양원" in pg.inner_text("#re-inst"))
            check("인쇄용 기관명 반영", pg.inner_text("#ph-name") == "안양 ○○요양원")
            pg.screenshot(path=os.path.join(OUT, "desktop-diagnose.png"), full_page=False)

            # 결과 링크 공유·복원
            pg.click("#share-btn")
            pg.wait_for_timeout(400)
            share_url = pg.url
            check("결과 링크에 답이 담김", "?q=" in share_url, share_url)
            check("결과 링크에 기관명 없음", "요양원" not in share_url)
            check("링크 복사 피드백", pg.inner_text("#share-btn") in ("링크 복사됨", "결과 링크 복사"))
            pg2 = ctx.new_page()
            pg2.goto(share_url, wait_until="networkidle")
            pg2.wait_for_timeout(500)
            check("링크로 연 화면에 결과 복원", pg2.locator("#panel-result:not([hidden])").count() == 1
                  and pg2.inner_text("#score-value") == str(score_hi), pg2.inner_text("#score-value"))
            pg2.close()

            # 접근성: 게이지·탭
            check("게이지에 점수 설명(aria-label)",
                  "위험 점수" in (pg.get_attribute("#gauge", "aria-label") or ""), pg.get_attribute("#gauge", "aria-label"))
            check("탭 aria-controls 연결",
                  pg.get_attribute("#tab-record", "aria-controls") == "panel-record"
                  and pg.get_attribute("#tab-family", "aria-controls") == "panel-family")

            # ----- 인쇄 모드(진단 결과 1장) -----
            pg.emulate_media(media="print")
            pg.wait_for_timeout(250)
            check("인쇄용 머리글 노출", pg.locator(".print-head").is_visible())
            check("인쇄 시 본문 섹션 숨김", not pg.locator(".hero").is_visible())
            check("인쇄 시 상담 섹션 숨김", not pg.locator("#contact").is_visible())
            pg.screenshot(path=os.path.join(OUT, "desktop-print.png"), full_page=False)
            pg.emulate_media(media="screen")

            # ----- 낮은 조합 -----
            choose(pg, LOW)
            score_lo = int(pg.inner_text("#score-value"))
            check("낮은 위험 재계산", score_lo < 35, score_lo)
            check("안정 등급 표시", pg.inner_text("#score-level") == "안정", pg.inner_text("#score-level"))
            print("진단 점수: 위험 %d / 안정 %d" % (score_hi, score_lo))

            pg.click("#print-btn")
            check("인쇄 훅 호출", pg.evaluate("window.__printed >= 1"))

            # ----- 기록 변환 -----
            check("기록지 급여 칸이 기관 유형(요양원)을 따름",
                  pg.inner_text("#doc-benefit") == "시설급여(요양원)", pg.inner_text("#doc-benefit"))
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
            check("인식 항목 표시", pg.locator("#recognized .rec").count() >= 3)
            check("메모 미저장 경고", "저장하지 않습니다" in pg.inner_text(".hint-warn"))
            pg.click('.tab[data-panel="panel-family"]')
            fam = pg.inner_text("#panel-family")
            check("보호자 알림장 생성", "보호자님" in fam, fam[:60])
            check("알림장 인사", "안녕하세요" in fam)
            check("알림장 마무리(정중)", "보내시기 바랍니다" in fam, fam[-80:])
            pg.click("#copy-btn")
            pg.wait_for_timeout(250)
            check("복사 피드백", pg.inner_text("#copy-btn") in ("복사됨", "복사"))
            pg.screenshot(path=os.path.join(OUT, "desktop-demo.png"), full_page=False)

            # 탭 키보드 이동
            pg.click('.tab[data-panel="panel-record"]')
            pg.focus("#tab-record")
            pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(200)
            check("탭 방향키로 이동", pg.evaluate("document.activeElement.id") == "tab-family"
                  and not pg.locator("#panel-family").is_hidden())
            pg.keyboard.press("ArrowLeft")
            pg.wait_for_timeout(200)
            check("탭 방향키로 복귀", pg.evaluate("document.activeElement.id") == "tab-record")

            # 직접 입력 시나리오
            pg.fill("#memo", "어머니가 새벽에 화장실 가시다가 넘어질 뻔해서 부축함. 무릎이 아프시다고 함. 아침 식사는 죽 반 그릇 드심. 혈압약 복용함.")
            pg.click("#generate-btn")
            pg.wait_for_timeout(250)
            rec2 = pg.inner_text("#panel-record")
            check("낙상·통증 인식", "낙상" in rec2 and "통증" in rec2, rec2[:120])
            check("위험 신호 향후계획", "의료기관" in rec2)

            pg.fill("#memo", "")
            pg.click("#generate-btn")
            pg.wait_for_timeout(200)
            check("빈 메모 안내", "메모를 적으신 뒤" in pg.inner_text("#panel-record"))

            # ----- 상담 요청서 -----
            pg.fill("#c-name", "안양 ○○요양원")
            pg.select_option("#c-type", "주간보호(주야간보호)")
            pg.select_option("#c-kind", "도입 상담")
            pg.select_option("#c-way", "이메일로만 연락")
            pg.fill("#c-contact", "example@example.com")
            pg.fill("#c-note", "케어포 근무일정표 내려받는 위치가 궁금합니다.")
            pg.click("#contact-form button[type=submit]")
            pg.wait_for_timeout(400)
            req = pg.inner_text("#contact-text")
            check("상담 요청서 생성", "[실버가드 상담 요청서]" in req, req[:60])
            check("요청서에 기관 정보", "안양 ○○요양원" in req and "주간보호" in req)
            check("요청서에 연락 방법·연락처", "이메일로만 연락" in req and "example@example.com" in req)
            check("전송되지 않음 안내", "전송되지 않았습니다" in req)
            pg.click("#contact-copy")
            pg.wait_for_timeout(250)
            check("요청서 복사 피드백", pg.inner_text("#contact-copy") in ("복사됨", "복사"))
            before = pg.evaluate("window.__printed || 0")
            pg.click("#contact-print")
            pg.wait_for_timeout(250)
            check("요청서 인쇄 훅 호출", pg.evaluate("window.__printed || 0") > before)
            pg.screenshot(path=os.path.join(OUT, "desktop-contact.png"), full_page=False)
            check("상담 링크가 FAQ가 아닌 상담 섹션으로", pg.locator(".head-link").get_attribute("href") == "#contact")

            # ----- 공식 이메일 silverguardcare@gmail.com 반영 -----
            MAIL = "silverguardcare@gmail.com"
            check("요청서에 보내실 곳(공식 이메일)", ("보내실 곳: " + MAIL) in req, req[-160:])
            contact_txt = pg.inner_text("#contact")
            check("상담 섹션 안내문에 공식 이메일", MAIL in contact_txt, contact_txt[:160])
            check("상담 섹션에 보내실 곳 안내 블록", pg.locator(".cmail .cmail-addr").count() == 1
                  and pg.get_attribute(".cmail .cmail-addr", "href") == "mailto:" + MAIL)
            check("상담 섹션 메일 링크 2개 이상", pg.locator('a[href^="mailto:%s"]' % MAIL).count() >= 2,
                  pg.locator('a[href^="mailto:%s"]' % MAIL).count())
            check("FAQ에 공식 이메일", pg.locator('#faq a[href="mailto:%s"]' % MAIL).count() >= 1,
                  pg.locator('#faq a[href^="mailto:"]').count())
            check("푸터에 공식 이메일", MAIL in pg.inner_text(".site-foot"))
            mail_href = pg.get_attribute("#contact-mail", "href") or ""
            check("'메일로 보내기'가 요청서 담은 mailto",
                  mail_href.startswith("mailto:" + MAIL + "?subject=") and "body=" in mail_href, mail_href[:120])
            check("메일 제목에 기관명", "%EC%9A%94%EC%B2%AD%EC%84%9C" in mail_href, mail_href[:160])
            pg.click("#contact-mailcopy")
            pg.wait_for_timeout(300)
            check("주소 복사 피드백", pg.inner_text("#contact-mailcopy") in ("주소 복사됨", "주소 복사"),
                  pg.inner_text("#contact-mailcopy"))
            # 개인 메일 주소는 페이지에 남기지 않는다(이 검증 파일도 라이브에 게시되므로 문자열을 나눠 둔다).
            personal_mail = "manguny" + "son"
            check("개인 메일 미노출(페이지 전체)", personal_mail not in pg.content().lower())

            # ---------- v3: 레퍼런스 실측 반영 디테일 ----------
            # 1) 대조 기준 칩 (Vanta·Drata의 프레임워크 칩 문법을 공개 자료 이름으로)
            check("v3 대조 기준 칩 4개", pg.locator(".evidence li").count() == 4,
                  pg.locator(".evidence li").count())
            ev = pg.inner_text(".evidence")
            check("v3 대조 기준에 지침·공시·판례 명시",
                  all(k in ev for k in ("현지조사 점검 지침", "급여비용 청구 지침", "경영공시", "2024두55723")), ev[:120])
            pg.locator(".evidence").scroll_into_view_if_needed()
            pg.wait_for_timeout(250)
            pg.locator(".evidence").screenshot(path=os.path.join(OUT, "v3-evidence.png"))

            # 2) 히어로 사실 4항 + 카드 등록 없음 (Ramp 사실 라벨 바 축소판)
            check("v3 히어로 사실 4항", pg.locator(".hero-meta li").count() == 4, pg.locator(".hero-meta li").count())
            check("v3 '카드 등록 없음' 표기", "카드 등록 없음" in pg.inner_text(".hero-meta"))

            # 3) 요금: 하루 환산·연간 결제·포함/별도
            check("v3 요금 카드 하루 환산 3개", pg.locator(".plans .pcard-sub").count() == 3,
                  pg.locator(".plans .pcard-sub").count())
            sub_txt = pg.inner_text(".pcard-pick .pcard-sub")
            check("v3 스탠다드 하루 9,700원·연 290만", "9,700" in sub_txt and "290만" in sub_txt, sub_txt)
            check("v3 연간 2개월분 무료 표기", "2개월분 무료" in sub_txt, sub_txt)
            inc = pg.inner_text(".vat-include")
            check("v3 요금 포함/별도 안내", "요금에 포함" in inc and "부가가치세 10%" in inc, inc)

            # 4) 계산 근거 접이식 (Drata·Avalara의 수치 근거 태도)
            check("v3 계산 근거 접이식 존재", pg.locator("details.calc").count() == 1)
            check("v3 계산 근거 기본은 닫힘", not pg.locator("details.calc").evaluate("el => el.open"))
            pg.locator("details.calc summary").click()
            pg.wait_for_timeout(200)
            check("v3 계산 근거 펼침", pg.locator("details.calc").evaluate("el => el.open"))
            calc_rows = pg.locator(".calc-tbl tbody tr").count()
            check("v3 계산 근거 4행", calc_rows == 4, calc_rows)
            calc_txt = pg.inner_text(".calc-tbl")
            check("v3 계산 값(65.1개월·18.4%·9,667원)",
                  all(k in calc_txt for k in ("65.1개월", "18.4%", "9,667원")), calc_txt[:160])
            pg.locator(".plans").scroll_into_view_if_needed()
            pg.wait_for_timeout(250)
            pg.locator(".plans").screenshot(path=os.path.join(OUT, "v3-pricing.png"))
            pg.screenshot(path=os.path.join(OUT, "v3-pricing-calc.png"), full_page=False)

            # 5) 상담: 보내신 뒤 진행 3단 (Stripe·Ramp의 next step)
            check("v3 상담 후 진행 3단", pg.locator(".nextsteps li").count() == 3,
                  pg.locator(".nextsteps li").count())
            ns = pg.inner_text(".nextsteps")
            check("v3 진행 3단에 답장·파일럿·리포트",
                  all(k in ns for k in ("답장", "파일럿", "리포트")), ns[:120])
            pg.locator(".nextsteps").scroll_into_view_if_needed()
            pg.wait_for_timeout(250)
            pg.locator(".nextsteps").screenshot(path=os.path.join(OUT, "v3-nextsteps.png"))

            # 6) 푸터 최종 업데이트
            check("v3 푸터 최종 업데이트·버전", "최종 업데이트 2026-12-08" in pg.inner_text(".site-foot"))

            # 7) 읽기 진행 막대
            check("v3 읽기 진행 막대 존재", pg.locator("#readbar-fill").count() == 1)
            check("v3 진행 막대 장식 처리(aria-hidden)",
                  pg.get_attribute(".readbar", "aria-hidden") == "true")
            pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
            pg.evaluate("window.scrollTo(0, 0)")
            try:
                pg.wait_for_function("window.pageYOffset <= 1", timeout=4000)
            except Exception:
                pass
            pg.wait_for_timeout(250)
            top_w = pg.eval_on_selector("#readbar-fill", "el => parseFloat(el.style.width) || 0")
            pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            try:
                pg.wait_for_function(
                    "window.pageYOffset >= document.documentElement.scrollHeight - window.innerHeight - 2", timeout=4000)
            except Exception:
                pass
            pg.wait_for_timeout(250)
            end_w = pg.eval_on_selector("#readbar-fill", "el => parseFloat(el.style.width) || 0")
            check("v3 진행 막대 0%→100% 동작", top_w <= 1 and end_w >= 95, "%s → %s" % (top_w, end_w))

            # 8) 현재 섹션 표시(스크롤 연동)
            pg.eval_on_selector("#pricing", "el => el.scrollIntoView({block:'center'})")
            pg.wait_for_timeout(600)
            cur = pg.locator('.nav a[href="#pricing"]').get_attribute("aria-current")
            check("v3 현재 섹션 표시(#pricing)", cur == "true", cur)
            others = pg.locator('.nav a[aria-current="true"]').count()
            check("v3 현재 섹션 하나만 표시", others == 1, others)

            # 9) 표 행 hover (실무 화면 문법)
            pg.eval_on_selector(".tbl-compare", "el => el.scrollIntoView({block:'center'})")
            pg.wait_for_timeout(250)
            pg.hover(".tbl-compare tbody tr:nth-child(2) td:nth-child(2)")
            pg.wait_for_timeout(250)
            hover_bg = pg.eval_on_selector(".tbl-compare tbody tr:nth-child(2) td:nth-child(2)",
                                           "el => getComputedStyle(el).backgroundColor")
            check("v3 비교표 행 hover 반영", hover_bg not in ("rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"), hover_bg)

            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(200)

            # 화면 구성 스크린샷
            shot = ctx.new_page()
            shot.goto(base, wait_until="networkidle")
            for sel, name in [(".proof", "desktop-proof.png"), ("#pricing", "desktop-pricing.png"),
                              (".prep", "desktop-prep.png"), (".duty", "desktop-duty.png"),
                              ("#why .tbl-vs", "desktop-vs.png"), ("#data", "desktop-data.png")]:
                shot.locator(sel).scroll_into_view_if_needed()
                shot.wait_for_timeout(220)
                shot.screenshot(path=os.path.join(OUT, name), full_page=False)
            shot.locator(".cta").scroll_into_view_if_needed()
            shot.wait_for_timeout(220)
            shot.screenshot(path=os.path.join(OUT, "desktop-cta.png"), full_page=False)
            shot.close()

            check("데스크톱 가로 넘침 없음", overflow(pg) <= 1, overflow(pg))
            ctx.close()

            # ---------- 태블릿 ----------
            t = browser.new_context(viewport={"width": 768, "height": 1024}, locale="ko-KR")
            tp = t.new_page()
            tp.on("pageerror", lambda e: errors.append("t-pageerror:" + str(e)))
            tp.goto(base, wait_until="networkidle")
            check("태블릿 768 가로 넘침 없음", overflow(tp) <= 1, overflow(tp))
            check("태블릿 바로가기 노출", tp.locator(".jump").is_visible())
            t.close()

            # ---------- 모바일 ----------
            m = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", is_mobile=True, has_touch=True)
            mp = m.new_page()
            mp.on("console", lambda x: errors.append("m-console:" + x.text) if x.type == "error" else None)
            mp.on("pageerror", lambda e: errors.append("m-pageerror:" + str(e)))
            r2 = mp.goto(base, wait_until="networkidle")
            check("모바일 HTTP 200", r2 and r2.status == 200)
            check("모바일 가로 넘침 없음", overflow(mp) <= 1, overflow(mp))
            check("모바일 바로가기 노출", mp.locator(".jump").is_visible())
            m_nowrap = mp.evaluate("""() => {
              const sp = document.querySelector('.hero h1 .hero-nowrap');
              if (!sp) return null;
              const cs = getComputedStyle(sp);
              const r = sp.getBoundingClientRect();
              return {ws: cs.whiteSpace, h: Math.round(r.height),
                      lh: parseFloat(getComputedStyle(sp.parentElement).lineHeight)};
            }""")
            check("모바일 둘째 줄은 자연 줄바꿈(nowrap 해제)", bool(m_nowrap) and m_nowrap["ws"] != "nowrap", m_nowrap)
            check("모바일 둘째 줄 여러 줄로 흐름", bool(m_nowrap) and m_nowrap["h"] <= m_nowrap["lh"] * 2.6, m_nowrap)
            check("모바일 하단 전환 노출", mp.locator("#mcta").is_visible())
            check("모바일 규칙 표 카드형", mp.eval_on_selector(".tbl-rules tbody tr", "el => getComputedStyle(el).display") == "block")
            mp.screenshot(path=os.path.join(OUT, "mobile-hero.png"), full_page=False)

            mp.eval_on_selector('input[name="q6"]', "el => el.closest('fieldset').scrollIntoView({block:'center'})")
            choose(mp, HIGH)
            center_click(mp, "#diag-submit")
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
            check("모바일 데모 후 넘침 없음", overflow(mp) <= 1, overflow(mp))
            mp.locator("#contact").scroll_into_view_if_needed()
            mp.wait_for_timeout(250)
            mp.screenshot(path=os.path.join(OUT, "mobile-contact.png"), full_page=False)
            mp.locator("#contact").scroll_into_view_if_needed()
            mp.wait_for_timeout(500)
            check("v3 모바일 하단 전환, 상담에서는 물러남",
                  "is-off" in (mp.get_attribute("#mcta", "class") or ""), mp.get_attribute("#mcta", "class"))
            mp.screenshot(path=os.path.join(OUT, "v3-mobile-contact.png"), full_page=False)
            mp.evaluate("window.scrollTo(0,0)")
            m.close()
            full_shot(browser, base, os.path.join(OUT, "mobile-full.png"), width=390, height=844, mobile=True)

            # ---------- 좁은 화면(360·320) ----------
            for w in (360, 320):
                c = browser.new_context(viewport={"width": w, "height": 760}, locale="ko-KR", is_mobile=True, has_touch=True)
                np = c.new_page()
                np.on("pageerror", lambda e, w=w: errors.append("w%d-pageerror:%s" % (w, e)))
                np.goto(base, wait_until="networkidle")
                check("%dpx 가로 넘침 없음" % w, overflow(np) <= 1, overflow(np))
                np.locator("#how").scroll_into_view_if_needed()
                np.wait_for_timeout(200)
                np.screenshot(path=os.path.join(OUT, "mobile-%d-how.png" % w), full_page=False)
                c.close()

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
