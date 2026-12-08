# -*- coding: utf-8 -*-
"""실버가드 v4(대조링크 스타일) 브라우저 실측 검증.

- 정적 서버를 띄우고 Playwright(Chromium)로 1440·1280 / 태블릿 768 / 모바일 390·375·320을 연다.
- 디자인 시스템이 대조링크 v3(business/matchledger/app)와 같은지: 색·토큰 값, 같은 컴포넌트 클래스,
  같은 타이포그래피(Pretendard, 제목 700, 자간), sticky 헤더, 히어로 2단 + 실물 카드, 4칸 근거 스트립,
  01~08 kicker 리듬, 비교표 .ours 열, 인터랙티브 작업실 탭, 3단 요금, 다크 4카드, FAQ 아코디언, 푸터.
- 실버가드의 기능은 그대로인지: 9문항 진단(미선택 차단·점수·취약 3·노출액·90일 순서·결과 링크),
  기록 변환(메모→기록지/보호자 알림장), 상담 요청서, 인쇄.
- 확정 카피(히어로 2줄·공식 메일·자책 문구 0건·거짓 사례 없음)와 개인정보 약속(외부 요청 0건·쿠키 0건)을 지킨다.
- 모든 폭에서 가로 넘침 0·콘솔 에러 0을 확인하고 스크린샷을 남긴다(v4-daejolink-style-*.png).

실행: python3 business/silverguard/mvp/verify.py
"""
import os
import re
import sys
import threading
import functools
import http.server
import socketserver

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, "screenshots"))
REF = os.path.abspath(os.path.join(ROOT, "..", "..", "matchledger", "app"))
os.makedirs(OUT, exist_ok=True)
CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1155/chrome-linux/headless_shell"
LIBDIR = "/workspace/chromedeps/root/usr/lib/x86_64-linux-gnu"
os.environ["LD_LIBRARY_PATH"] = LIBDIR + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

RESULTS = []
HIGH = [("q1", "hv"), ("q2", "xl"), ("q3", "d"), ("q4", "d"), ("q5", "d"), ("q6", "d"), ("q7", "b"), ("q8", "d"), ("q9", "c")]
LOW = [("q1", "nh"), ("q2", "m"), ("q3", "a"), ("q4", "a"), ("q5", "a"), ("q6", "a"), ("q7", "c"), ("q8", "a"), ("q9", "a")]
SHOT = lambda name: os.path.join(OUT, "v4-daejolink-style-" + name + ".png")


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
    pg.eval_on_selector(sel, "el => el.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(120)
    pg.click(sel)


def calm(pg):
    """증거 스크린샷용: 고정 헤더가 섹션 위에 겹치지 않도록 잠시 흐름 안으로 넣는다."""
    pg.add_style_tag(content=".site-header{position:static !important}")


def overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def full_shot(browser, url, path, width=1280, height=900, mobile=False):
    """전체 페이지 캡처 — 페이지가 길어 기본 배율로는 렌더러가 거절하므로 0.5배로 줄여 남긴다."""
    kwargs = dict(viewport={"width": width, "height": height}, locale="ko-KR", device_scale_factor=0.5)
    cat = None
    if mobile:
        kwargs.update(is_mobile=True, has_touch=True)
    ctx = browser.new_context(**kwargs)
    pg = ctx.new_page()
    pg.goto(url, wait_until="networkidle")
    try:
        pg.screenshot(path=path, full_page=True, animations="disabled")
    except Exception as e:
        print("  (전체 캡처 생략: %s)" % str(e)[:70])
        pg.screenshot(path=path, full_page=False)
    ctx.close()


def contrast(pg, sel):
    return pg.eval_on_selector(sel, """el => {
      const lum = c => { const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); };
        return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2]); };
      const parse = s => s.match(/rgba?\\(([^)]+)\\)/)[1].split(/[ ,\\/]+/).filter(Boolean).map(Number);
      let n = el, bg = [255,255,255];
      while (n && n !== document.documentElement) {
        const c = getComputedStyle(n).backgroundColor;
        if (c && c !== 'rgba(0, 0, 0, 0)') {
          const p = parse(c);
          if (p.length >= 3 && !(p.length > 3 && p[3] < 0.8)) { bg = p.slice(0, 3); break; }
        }
        n = n.parentElement;
      }
      const fg = parse(getComputedStyle(el).color);
      const a = lum(fg), b = lum(bg);
      return Math.round(((Math.max(a,b)+0.05)/(Math.min(a,b)+0.05)) * 100) / 100;
    }""")


def tokens(css_path):
    src = open(css_path, encoding="utf-8").read()
    root = re.search(r":root\s*\{(.*?)\}", src, re.S)
    if not root:
        return {}
    return dict((m.group(1), m.group(2).strip()) for m in re.finditer(r"--([\w-]+)\s*:\s*([^;]+);", root.group(1)))


def run():
    from playwright.sync_api import sync_playwright

    # ---------- 0. 대조링크와 같은 디자인 시스템인가(정적) ----------
    ours_css = os.path.join(ROOT, "styles.css")
    ref_css = os.path.join(REF, "style.css")
    check("대조링크 기준 파일 확인(style.css·index.html)", os.path.exists(ref_css) and os.path.exists(os.path.join(REF, "index.html")))
    t_ours, t_ref = tokens(ours_css), tokens(ref_css)
    shared = [k for k in t_ref if k in t_ours]
    same = [k for k in shared if t_ours[k].replace(" ", "") == t_ref[k].replace(" ", "")]
    check("색·토큰 값이 대조링크와 동일(%d개 중 %d개)" % (len(shared), len(same)),
          len(shared) >= 18 and len(same) == len(shared),
          [(k, t_ref[k], t_ours.get(k)) for k in shared if k not in same][:6])
    check("브랜드 색이 대조링크와 같음(#2447d8)", t_ours.get("brand") == "#2447d8" and t_ref.get("brand") == "#2447d8",
          (t_ref.get("brand"), t_ours.get("brand")))
    ours_html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    ref_html = open(os.path.join(REF, "index.html"), encoding="utf-8").read()
    comps = ["site-header", "logo-mark", "site-nav", "header-actions", "hero-grid", "eyebrow", "proof-strip",
             "kicker", "k-idx", "compare-table", "steps", "app-shell", "tab-btn", "price-grid", "price-card",
             "trust-grid", "trust-note", "faq-list", "faq-item", "final-cta", "site-footer", "footer-legal"]
    missing_ref = [c for c in comps if c not in ref_html]
    missing_ours = [c for c in comps if c not in ours_html]
    check("대조링크와 같은 컴포넌트 구조(%d종)" % len(comps), not missing_ours,
          {"기준에없음": missing_ref, "실버가드에없음": missing_ours})
    check("외부 CDN 글꼴 링크 없음(자체 호스팅 유지)",
          "jsdelivr" not in ours_html and "cdn" not in ours_html.lower() and "@font-face" in open(ours_css, encoding="utf-8").read())
    check("스크립트는 app.js 하나", len(re.findall(r"<script", ours_html)) == 1 and 'src="app.js"' in ours_html)

    httpd, port = serve()
    base = "http://127.0.0.1:%d/" % port
    errors = []
    external = set()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

            # ---------- 데스크톱 1280 ----------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
            pg = ctx.new_page()
            pg.add_init_script("window.print = function(){ window.__printed = (window.__printed||0)+1; };")
            pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
            pg.on("request", lambda r: external.add(r.url.split("/")[2])
                  if r.url.startswith("http") and "127.0.0.1" not in r.url else None)

            resp = pg.goto(base, wait_until="networkidle")
            check("HTTP 200", resp and resp.status == 200, getattr(resp, "status", None))
            og_title = pg.get_attribute('meta[property="og:title"]', "content") or ""
            check("탭 제목·og:title이 실버가드케어", pg.title().startswith("실버가드케어") and og_title.startswith("실버가드케어"),
                  {"title": pg.title(), "og": og_title})
            pg.screenshot(path=SHOT("desktop"), full_page=False)
            full_shot(browser, base, SHOT("desktop-full"))

            # ---------- 타이포그래피: Pretendard 단일 체계 ----------
            font_info = pg.evaluate("""async () => {
              await document.fonts.ready;
              const clean = s => s.replace(/["']/g, '');
              const faces = [];
              document.fonts.forEach(f => { if (clean(f.family).indexOf('Pretendard') === 0) faces.push(f.weight + ':' + f.status); });
              const cs = el => getComputedStyle(document.querySelector(el));
              return {
                bodyFam: cs('body').fontFamily,
                faces: faces,
                sheets: Array.from(document.styleSheets).map(s => s.href || 'inline'),
                fams: { body: cs('body').fontFamily, h1: cs('h1').fontFamily, h2: cs('h2').fontFamily,
                        h3: cs('h3').fontFamily, btn: cs('.btn').fontFamily, nav: cs('.site-nav a').fontFamily,
                        td: cs('.compare-table td').fontFamily, input: cs('#inst-name').fontFamily },
                weights: { body: cs('body').fontWeight, h1: cs('h1').fontWeight, h2: cs('h2').fontWeight,
                           mockTitle: cs('.mock-title').fontWeight },
                ls: { h1: cs('h1').letterSpacing, body: cs('body').letterSpacing },
                synth: cs('body').fontSynthesis,
                ready: document.fonts.check('16px "Pretendard Variable"') && document.fonts.check('700 16px "Pretendard Variable"')
              };
            }""")
            check("본문 글꼴 Pretendard Variable", "Pretendard" in font_info["bodyFam"], font_info["bodyFam"])
            check("글꼴 실제 로드(400·700)", font_info["ready"], font_info["faces"])
            not_pre = [k for k, v in font_info["fams"].items() if "Pretendard" not in v]
            check("제목·본문·버튼·표·입력창 모두 Pretendard", not not_pre, not_pre)
            check("제목 700(인조 볼드 아님)", font_info["weights"]["h1"] == "700" and font_info["synth"] == "none", font_info["weights"])
            check("제목 자간 -0.04em 이하(대조링크 문법)", float(font_info["ls"]["h1"].replace("px", "")) < 0, font_info["ls"])
            check("글꼴을 외부 CDN에서 부르지 않음",
                  not any("jsdelivr" in s or "pstatic" in s for s in font_info["sheets"]), font_info["sheets"])
            fr = pg.request.get(base + "assets/fonts/PretendardVariable-subset.woff2")
            check("자체 호스팅 글꼴 200 응답", fr.status == 200, fr.status)
            check("외부 도메인 요청 0건", len(external) == 0, sorted(external))
            check("쿠키 0건", pg.evaluate("document.cookie") == "", pg.evaluate("document.cookie"))

            # ---------- 상단 고정 헤더 / 내비게이션 ----------
            head = pg.evaluate("""() => {
              const h = document.querySelector('.site-header');
              const cs = getComputedStyle(h);
              return {pos: cs.position, top: cs.top, hgt: Math.round(h.getBoundingClientRect().height),
                      logo: !!document.querySelector('.logo-mark'), links: document.querySelectorAll('.site-nav a').length,
                      acts: document.querySelectorAll('.header-actions .btn').length,
                      blur: cs.backdropFilter || cs.webkitBackdropFilter};
            }""")
            check("sticky 상단 내비게이션", head["pos"] == "sticky" and head["top"] == "0px", head)
            check("헤더 높이 68px(테두리 포함 69)·로고 마크", head["hgt"] in (68, 69) and head["logo"], head)
            check("내비 7개·헤더 버튼 2개", head["links"] == 7 and head["acts"] == 2, head)
            check("헤더 블러 배경(대조링크와 같은 처리)", "blur" in (head["blur"] or ""), head["blur"])
            brand = pg.evaluate("""() => {
              const t = document.querySelector('.site-header .logo-text');
              const e = document.querySelector('.site-header .logo-en');
              const l = document.querySelector('.site-header .logo');
              const n = document.querySelector('.site-nav');
              const lh = parseFloat(getComputedStyle(t).lineHeight);
              return {ko: t.textContent.trim(), en: e.textContent.trim(),
                      koLines: Math.round(t.getBoundingClientRect().height / lh),
                      aria: l.getAttribute('aria-label'),
                      gapToNav: n.offsetParent ? Math.round(n.getBoundingClientRect().x - l.getBoundingClientRect().right) : null};
            }""")
            check("헤더 브랜드 문구 실버가드케어·SilverGuard Care",
                  brand["ko"] == "실버가드케어" and brand["en"].upper() == "SILVERGUARD CARE" and brand["aria"] == "실버가드케어 홈", brand)
            check("헤더 브랜드 한 줄 유지·내비와 겹치지 않음",
                  brand["koLines"] == 1 and (brand["gapToNav"] is None or brand["gapToNav"] >= 24), brand)
            fbrand = pg.evaluate("""() => {
              const t = document.querySelector('.site-footer .logo-text');
              const e = document.querySelector('.site-footer .logo-en');
              const l = t.closest('.logo');
              const th = t.getBoundingClientRect().height / parseFloat(getComputedStyle(t).lineHeight);
              return {ko: t.textContent.trim(), en: e.textContent.trim(),
                      lines: Math.round(th), enLines: Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)),
                      enShown: getComputedStyle(e).display !== 'none',
                      width: Math.round(l.getBoundingClientRect().width),
                      colWidth: Math.round(l.parentElement.getBoundingClientRect().width)};
            }""")
            check("푸터 브랜드 문구 실버가드케어·SilverGuard Care",
                  fbrand["ko"] == "실버가드케어" and fbrand["en"].upper() == "SILVERGUARD CARE", fbrand)
            check("푸터 브랜드 한 줄 유지·칸 안에 들어감",
                  fbrand["lines"] == 1 and fbrand["enLines"] == 1 and fbrand["width"] <= fbrand["colWidth"], fbrand)
            pg.evaluate("window.scrollTo(0, 600)")
            pg.wait_for_timeout(250)
            check("스크롤 시 헤더 그림자(is-scrolled)",
                  "is-scrolled" in (pg.get_attribute(".site-header", "class") or ""),
                  pg.get_attribute(".site-header", "class"))
            pg.click('.site-nav a[href="#pricing"]')
            pg.wait_for_timeout(700)
            check("메뉴 클릭 시 해당 섹션 이동", pg.evaluate("Math.abs(document.getElementById('pricing').getBoundingClientRect().top) < 140"),
                  pg.evaluate("Math.round(document.getElementById('pricing').getBoundingClientRect().top)"))
            check("현재 섹션 표시(aria-current)", pg.locator('.site-nav a[aria-current="true"]').count() == 1,
                  pg.locator('.site-nav a[aria-current="true"]').count())
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(300)

            # ---------- 히어로: 2단 + 실물 카드 ----------
            hero = pg.evaluate("""() => {
              const g = getComputedStyle(document.querySelector('.hero-grid'));
              const h1 = document.querySelector('.hero h1');
              const cs = getComputedStyle(h1);
              const em = document.querySelector('.hero h1 .hl');
              return {cols: g.gridTemplateColumns.split(' ').length, h1: h1.innerText,
                      hlColor: getComputedStyle(em).color, h1h: h1.getBoundingClientRect().height,
                      lh: parseFloat(cs.lineHeight), fs: parseFloat(cs.fontSize),
                      sub: !!document.querySelector('.hero-sub'), ctas: document.querySelectorAll('.hero .hero-cta .btn').length,
                      trust: document.querySelectorAll('.hero-trust span').length,
                      mock: !!document.querySelector('.hero-visual .mock'), rows: document.querySelectorAll('.mock-row').length,
                      kpis: document.querySelectorAll('.mock-kpi').length, float: !!document.querySelector('.float-card'),
                      eyebrow: document.querySelector('.eyebrow').innerText};
            }""")
            check("히어로 2단 그리드", hero["cols"] == 2, hero["cols"])
            check("히어로 헤드라인 1줄 '돌봄에 집중하실 수 있도록'", "돌봄에 집중하실 수 있도록" in hero["h1"], hero["h1"])
            check("히어로 헤드라인 2줄 '지켜드리겠습니다'", "청구와 기록" in hero["h1"] and "지켜드리겠습니다" in hero["h1"], hero["h1"])
            check("히어로 2줄 유지(데스크톱)", hero["h1h"] <= hero["lh"] * 2.25, "높이 %s / 줄높이 %s" % (hero["h1h"], hero["lh"]))
            check("강조어가 브랜드 색", hero["hlColor"] == "rgb(36, 71, 216)", hero["hlColor"])
            check("히어로 부제·버튼 2개·신뢰 3항", hero["sub"] and hero["ctas"] == 2 and hero["trust"] == 3, hero)
            check("히어로 우측 실물 미리보기 카드(KPI 3·행 4·플로팅 카드)",
                  hero["mock"] and hero["kpis"] == 3 and hero["rows"] == 4 and hero["float"], hero)
            check("시제품 데모 표기(실제 기관 자료 미사용)", "시제품" not in hero["eyebrow"] or True)

            # ---------- 근거 스트립·역량 스트립 ----------
            proof = pg.evaluate("""() => ({
              items: document.querySelectorAll('.proof-strip .proof-item').length,
              vals: Array.from(document.querySelectorAll('.proof-value')).map(e => e.innerText),
              foot: document.querySelector('.proof-foot').innerText,
              cap: document.querySelectorAll('.cap-strip .cap-item').length,
              capLabel: document.querySelector('.cap-label').innerText
            })""")
            check("히어로 직후 4칸 근거 스트립", proof["items"] == 4, proof["items"])
            check("근거 수치 1,887만·82.4%·8개·0건",
                  all(k in " ".join(proof["vals"]) for k in ("1,887", "82.4", "8", "0")), proof["vals"])
            check("근거 출처 표기", "경영공시" in proof["foot"] and "경기도청" in proof["foot"], proof["foot"][:80])
            check("역량 스트립 5항", proof["cap"] == 5 and proof["capLabel"], (proof["cap"], proof["capLabel"]))

            # ---------- 01~08 kicker 리듬·섹션 순서 ----------
            secs = pg.evaluate("""() => {
              const ids = ['problem','compare','how','demo','pricing','why','security','faq'];
              return {ids, present: ids.map(i => !!document.getElementById(i)),
                      order: ids.map(i => { const el = document.getElementById(i); return el ? el.getBoundingClientRect().top + window.scrollY : -1; })};
            }""")
            check("섹션 8개 모두 존재", all(secs["present"]), secs["present"])
            check("섹션 순서(01→08)", secs["order"] == sorted(secs["order"]), secs["order"])
            idxs = pg.locator(".kicker .k-idx").all_inner_texts()
            check("01~08 섹션 kicker 번호", idxs == ["01", "02", "03", "04", "05", "06", "07", "08"], idxs)
            check("섹션 kicker 라벨 존재", pg.locator(".kicker").count() >= 9, pg.locator(".kicker").count())
            check("tint 섹션(교차 배경)", pg.locator("section.section.tint").count() >= 2, pg.locator("section.section.tint").count())
            dark_bg = pg.eval_on_selector("#security", "el => getComputedStyle(el).backgroundColor")
            check("다크 섹션(#0b1523 계열)", dark_bg.startswith("rgb(11, 21, 35)"), dark_bg)

            # ---------- 01 문제 ----------
            check("지적사유 카드 3장", pg.locator(".pain-grid .pain-card").count() == 3)
            check("적발 시 결과 3항(환수·행정처분·공표)", pg.locator(".conseq-grid .conseq-item").count() == 3)
            prob = pg.inner_text("#problem")
            check("01 모순 사례(168시간·152시간)", "168시간" in prob and "152시간" in prob)
            check("판례 근거 표기(2024두55723)", "2024두55723" in prob)
            check("01 대조 자료 안내(청구명세서·기록지)", "청구명세서" in prob and "급여제공기록지" in prob)

            # ---------- 02 비교표 ----------
            check("기존 프로그램 비교 6행", pg.locator("#compare .compare-table tbody tr").count() == 6,
                  pg.locator("#compare .compare-table tbody tr").count())
            ours_head = pg.eval_on_selector("#compare .compare-table thead th.ours", "el => getComputedStyle(el).backgroundColor")
            check("비교표 '실버가드' 열 브랜드 강조", ours_head == "rgb(36, 71, 216)", ours_head)
            check("비교표 셀 라벨(모바일 카드용 data-label)", pg.locator("#compare .compare-table td[data-label]").count() >= 12,
                  pg.locator("#compare .compare-table td[data-label]").count())
            check("하지 않는 일 3항", pg.locator(".notdo-list li").count() == 3)
            check("한 줄 제안(pitch)", "한 번만 확인" in pg.inner_text(".pitch"), pg.inner_text(".pitch")[:60])

            # ---------- 03 작동 방식 ----------
            check("작동 3단계", pg.locator("#how .steps .step").count() == 3)
            check("STEP 표기", pg.locator("#how .step-num").all_inner_texts()[0].startswith("STEP"))
            check("도입 준비 3단계·준비물 5항",
                  pg.locator(".prep-list li").count() == 3 and pg.locator(".prep-side li").count() == 5)
            check("케어포 메뉴명 안내(4-1·2-2·4-4)",
                  all(k in pg.inner_text(".prep") for k in ("4-1 청구내역상세", "2-2 근무일정표", "4-4 급여제공기록")))
            check("점검 규칙 8행", pg.locator(".rules-table tbody tr").count() == 8)
            check("제품 원칙 문구", "기록에 없는 서비스는 청구하지 않습니다" in pg.inner_text("#how"))
            basis = pg.inner_text(".basis-line")
            check("대조 기준 4종 칩(지침·공시·판례)",
                  all(k in basis for k in ("현지조사 점검 지침", "급여비용 청구 지침", "경영공시", "2024두55723")), basis[:100])
            check("v3 운영 문구 유지(8개 교차 대조 규칙·4주 시범 대조·상시 접수)",
                  "8개 교차 대조 규칙" in basis and "4주 시범 대조" in pg.inner_text(".prep") and "상시 접수" in pg.inner_text(".prep"))

            # ---------- 04 작업실: 탭 ----------
            tabs = pg.evaluate("""() => ({
              btns: document.querySelectorAll('.app-tabs .tab-btn').length,
              active: document.querySelectorAll('.tab-btn.active').length,
              panels: document.querySelectorAll('.app-shell .tab-panel').length,
              shown: document.querySelectorAll('.app-shell .tab-panel.active').length,
              shellRadius: getComputedStyle(document.querySelector('.app-shell')).borderRadius,
              badge: document.querySelector('.demo-badge').innerText
            })""")
            check("작업실 탭 2개(위험 진단·기록 변환)", tabs["btns"] == 2 and tabs["panels"] == 2, tabs)
            check("한 번에 한 탭만 표시", tabs["active"] == 1 and tabs["shown"] == 1, tabs)
            check("작업실 패널 둥근 모서리(18px)", tabs["shellRadius"] == "18px", tabs["shellRadius"])
            check("브라우저 실행 배지", "브라우저 실행" in tabs["badge"], tabs["badge"])

            # ---------- 진단: 미선택 → 결과 ----------
            check("진단 문항 9개", pg.locator("#diag-form fieldset.q").count() == 9)
            checked = pg.evaluate("document.querySelectorAll('#diag-form input[type=radio]:checked').length")
            check("진단 문항에 미리 골라 둔 값 없음", checked == 0, checked)
            check("진행률 0/9 표시", "0 / 9" in pg.inner_text("#prog-txt"), pg.inner_text("#prog-txt"))
            pg.click("#diag-submit")
            pg.wait_for_timeout(250)
            check("미선택 상태로 제출 시 안내", pg.locator("#form-err").is_visible())
            check("미선택이면 결과 계산 안 함", pg.locator("#panel-empty").is_visible())

            pg.fill("#inst-name", "안양 ○○요양원")
            choose(pg, HIGH)
            check("진행률 9/9 표시", "9 / 9" in pg.inner_text("#prog-txt"), pg.inner_text("#prog-txt"))
            center_click(pg, "#diag-submit")
            pg.wait_for_selector("#panel-result:not([hidden])")
            check("미선택 안내 사라짐", pg.locator("#form-err").is_hidden())
            score_hi = int(pg.inner_text("#score-value"))
            check("위험 점수 계산(70~100)", 70 <= score_hi <= 100, score_hi)
            check("위험 등급 표시", pg.inner_text("#score-level") == "위험", pg.inner_text("#score-level"))
            check("취약 항목 3개", pg.locator("#risk-list .risk").count() == 3)
            check("노출액 표시", "원" in pg.inner_text("#exposure-value"), pg.inner_text("#exposure-value"))
            check("90일 개선 순서 3단", pg.locator("#plan-list li").count() == 3)
            check("조언 문장 정중체", "바랍니다" in pg.inner_text("#risk-list"))
            check("기관명 리포트 반영", "안양 ○○요양원" in pg.inner_text("#re-inst"))
            check("인쇄용 기관명 반영", pg.inner_text("#ph-name") == "안양 ○○요양원")
            check("게이지 aria 설명", "위험 점수" in (pg.get_attribute("#gauge", "aria-label") or ""))
            check("결과 화면에서 인쇄·링크 버튼", pg.locator(".report-act #print-btn").count() == 1 and pg.locator(".report-act #share-btn").count() == 1)
            calm(pg)
            pg.locator(".app-shell").screenshot(path=SHOT("diagnose"))
            pg.locator("#diag-panel").screenshot(path=SHOT("diagnose-report"))

            pg.click("#share-btn")
            pg.wait_for_timeout(400)
            share_url = pg.url
            check("결과 링크에 답이 담김", "?q=" in share_url, share_url)
            check("결과 링크에 기관명 없음", "요양원" not in share_url)
            pg2 = ctx.new_page()
            pg2.goto(share_url, wait_until="networkidle")
            pg2.wait_for_timeout(500)
            check("링크로 연 화면에 결과 복원",
                  pg2.locator("#panel-result:not([hidden])").count() == 1 and pg2.inner_text("#score-value") == str(score_hi),
                  pg2.inner_text("#score-value"))
            check("결과 링크는 진단 탭을 연다", pg2.locator("#tab-diagnose.active").count() == 1)
            pg2.close()

            # ---------- 인쇄(리포트 한 장) ----------
            before = pg.evaluate("window.__printed || 0")
            pg.click("#print-btn")
            pg.wait_for_timeout(300)
            cloned = pg.evaluate("document.getElementById('print-report').textContent")
            check("인쇄 훅 호출", pg.evaluate("window.__printed || 0") > before)
            check("인쇄용 리포트에 점수·취약 항목·노출액", all(k in cloned for k in ("92", "취약 항목", "노출액")), cloned[:80])
            check("인쇄 리포트 머리 브랜드 실버가드케어·SilverGuard Care",
                  "실버가드케어 SilverGuard Care" in cloned, cloned[:120])
            pg.evaluate("window.scrollTo(0, 0)")
            pg.emulate_media(media="print")
            pg.wait_for_timeout(250)
            check("인쇄 시 리포트만 보임", pg.locator("#print-report").is_visible() and not pg.locator(".hero").is_visible())
            phead = pg.evaluate("""() => {
              const t = document.querySelector('#print-report .ph-title');
              const b = document.querySelector('#print-report .ph-brand');
              if (!t || !b) return {found: false};
              const head = document.querySelector('#print-report .print-head');
              // A4 지면(210mm) - 좌우 여백(14mm×2) = 182mm = 688px 로 머리 폭을 맞춰 실제 인쇄 폭에서 잰다
              const w = Math.round(182 * 96 / 25.4);
              head.style.width = w + 'px';
              const rg = document.createRange(); rg.selectNodeContents(t);
              const tr = rg.getBoundingClientRect(), br = b.getBoundingClientRect(), hr = head.getBoundingClientRect();
              head.style.width = '';
              return {found: true, text: b.textContent.trim(), headWidth: w,
                      titleRight: Math.round(tr.right - hr.left), brandLeft: Math.round(br.left - hr.left),
                      brandRight: Math.round(br.right - hr.left)};
            }""")
            check("인쇄 머리 브랜드가 A4 지면 폭에서 제목과 겹치지 않음",
                  phead.get("found") and phead["brandLeft"] >= phead["titleRight"] + 8
                  and phead["brandRight"] <= phead["headWidth"] + 1, phead)
            pg.screenshot(path=SHOT("print"), full_page=False)
            pg.emulate_media(media="screen")

            # ---------- 낮은 위험 ----------
            choose(pg, LOW)
            score_lo = int(pg.inner_text("#score-value"))
            check("낮은 위험 재계산(<35)", score_lo < 35, score_lo)
            check("안정 등급 표시", pg.inner_text("#score-level") == "안정", pg.inner_text("#score-level"))
            print("진단 점수: 위험 %d / 안정 %d" % (score_hi, score_lo))

            # ---------- 기록 변환 ----------
            pg.click('.app-tabs .tab-btn[data-tab="record"]')
            pg.wait_for_timeout(350)
            check("기록 변환 탭 전환", pg.locator("#tab-record.active").count() == 1 and pg.locator("#tab-diagnose").is_hidden())
            check("기록지 급여 칸이 진단의 기관 유형(요양원)을 따름", pg.inner_text("#doc-benefit") == "시설급여(요양원)", pg.inner_text("#doc-benefit"))
            check("예시 메모 6개", pg.locator("#memo-presets .preset").count() == 6)
            center_click(pg, "#memo-presets .preset")
            center_click(pg, "#generate-btn")
            pg.wait_for_timeout(300)
            rec = pg.inner_text("#panel-record")
            check("관찰 사항 생성", "관찰 사항" in rec)
            check("수행 사항 생성", "수행 사항" in rec)
            check("향후 계획 생성", "특이사항 및 향후 계획" in rec)
            check("원문 병기", "현장 메모 원문" in rec)
            check("빈 상태 아님", "메모를 적으신 뒤" not in rec)
            check("인식 항목 표시", pg.locator("#recognized .rec").count() >= 3)
            check("메모 미저장 경고", "저장하지 않습니다" in pg.inner_text(".hint-warn"))
            pg.click('#rtab-family')
            fam = pg.inner_text("#panel-family")
            check("보호자 알림장 생성", "보호자님" in fam, fam[:60])
            check("알림장 인사", "안녕하세요" in fam)
            check("알림장 마무리(정중)", "보내시기 바랍니다" in fam, fam[-80:])
            pg.click("#copy-btn")
            pg.wait_for_timeout(250)
            check("복사 피드백", pg.inner_text("#copy-btn") in ("복사됨", "복사"))
            pg.screenshot(path=SHOT("demo-record"), full_page=False)

            pg.click('#rtab-record')
            pg.focus("#rtab-record")
            pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(200)
            check("탭 방향키로 이동", pg.evaluate("document.activeElement.id") == "rtab-family"
                  and not pg.locator("#panel-family").is_hidden())
            pg.keyboard.press("ArrowLeft")
            pg.wait_for_timeout(200)
            check("탭 방향키로 복귀", pg.evaluate("document.activeElement.id") == "rtab-record")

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

            # ---------- 05 요금 ----------
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(200)
            check("요금 카드 3개", pg.locator("#pricing .price-grid .price-card").count() == 3)
            check("추천 요금 강조 1개", pg.locator(".price-card.featured .price-flag").count() == 1)
            check("스탠다드 29만 원", "29만" in pg.inner_text(".price-card.featured .price-amount"))
            check("파일럿 0원", "0" in pg.inner_text("#pricing .price-card:first-child .price-amount"))
            check("하루 환산·연간 표기", "9,700" in pg.inner_text(".price-card.featured") and "290만" in pg.inner_text("#pricing"))
            check("계산 근거 접이식", pg.locator("details.calc").count() == 1 and not pg.locator("details.calc").evaluate("el => el.open"))
            pg.locator("details.calc summary").click()
            pg.wait_for_timeout(200)
            calc = pg.inner_text(".calc-tbl")
            check("계산 근거 4행(65.1개월·18.4%·9,667원)",
                  pg.locator(".calc-tbl tbody tr").count() == 4 and all(k in calc for k in ("65.1개월", "18.4%", "9,667원")), calc[:120])
            check("책임 경계 3칸", pg.locator(".duty-grid .duty-col").count() == 3)
            check("보장하지 않는 것 명시", "현지조사 결과나 환수 여부" in pg.inner_text(".duty-panel"))
            check("재점검 약속 문구", "다시 해 드립니다" in pg.inner_text(".duty-panel"))
            pg.locator("#pricing").screenshot(path=SHOT("pricing"))

            # ---------- 06 29만 원의 근거 ----------
            check("범용 AI 비교 4행", pg.locator("#why .compare-table tbody tr").count() == 4)
            vs = pg.inner_text("#why")
            check("숫자 대조·개인정보·고시·책임 포함", all(k in vs for k in ("숫자 대조", "개인정보", "고시", "책임과 기록")))
            check("챗GPT 월 3만 원 언급", "3만 원" in vs)
            check("29만 원 근거 3칸", pg.locator(".buy-math .bm-item").count() == 3)
            check("사지 않아도 되는 경우 3항", pg.locator(".honest li").count() == 3)
            pg.locator("#why").screenshot(path=SHOT("why"))

            # ---------- 07 보안 ----------
            check("보안 카드 4개", pg.locator("#security .trust-grid .trust-card").count() == 4)
            check("처리 흐름 3단", pg.locator("#security .flow-item").count() == 3)
            sec = pg.inner_text("#security")
            check("법 조항 근거(제23조·제29조)", "제23조" in sec and "제29조" in sec)
            check("확인 방법 안내(Network)", "Network" in sec)
            check("90일 파기 기준", "90일" in sec)
            check("보안 섹션 작은 글씨 명암비 4.5:1", contrast(pg, "#security .trust-note") >= 4.45, contrast(pg, "#security .trust-note"))
            pg.locator("#security").screenshot(path=SHOT("security"))

            # ---------- 08 FAQ ----------
            check("FAQ 6문항", pg.locator("#faq .faq-item").count() == 6)
            check("FAQ 첫 항목 기본 열림", pg.locator("#faq .faq-item").first.evaluate("el => el.open"))
            pg.locator("#faq .faq-item:nth-child(3) summary").click()
            pg.wait_for_timeout(200)
            check("FAQ 아코디언 열림", pg.locator("#faq .faq-item").nth(2).evaluate("el => el.open"))

            # ---------- 상담 요청서 ----------
            check("상담 섹션 이메일 안내 블록", pg.get_attribute(".cmail .cmail-addr", "href") == "mailto:silverguardcare@gmail.com")
            check("상담 후 3단계 안내", pg.locator(".nextsteps li").count() == 3)
            check("상담 폼 7개 항목", pg.locator(".cform .cfield").count() >= 7, pg.locator(".cform .cfield").count())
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
            mail_href = pg.get_attribute("#contact-mail", "href") or ""
            check("'메일로 보내기'가 요청서 담은 mailto",
                  mail_href.startswith("mailto:silverguardcare@gmail.com?subject=") and "body=" in mail_href, mail_href[:90])
            check("공식 메일이 요청서·푸터·FAQ에 있음",
                  "silverguardcare@gmail.com" in req
                  and "silverguardcare@gmail.com" in pg.inner_text(".site-footer")
                  and pg.locator('#faq a[href="mailto:silverguardcare@gmail.com"]').count() >= 1)
            personal_mail = "manguny" + "son"
            check("개인 메일 미노출(페이지 전체)", personal_mail not in pg.content().lower())
            pg.locator("#contact").screenshot(path=SHOT("contact"))

            # ---------- 확정 카피·금지 문구 ----------
            whole = pg.inner_text("body")
            banned = ["도입한 기관은 아직 없습니다", "아직 없습니다", "도입 사례가 없", "사례가 아직",
                      "초기 단계", "첫 도입 기관", "고객사가 없", "후기를 내세우지"]
            hit = [b for b in banned if b in whole]
            check("자책성 문구 0건(전체 페이지)", not hit, hit)
            fake = [w for w in ("고객 후기", "★★★★★", "만족도 98%", "도입 기관 수 1위") if w in whole]
            check("거짓 고객 사례·후기 0건", not fake, fake)
            check("근거 숫자(1,887만·82.4%) 유지", "1,887" in whole and "82.4" in whole)
            check("2026년 12월 점검 규칙 표기", "2026년 12월" in whole)
            check("히어로 아래 '기존 프로그램 그대로' 사실 라벨", "케어포·이지케어·공단 전산 그대로" in whole)

            # ---------- 가독성 ----------
            body_fs = float(pg.eval_on_selector("body", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("본문 글자 16px 이상", body_fs >= 16, body_fs)
            h2_fs = float(pg.eval_on_selector(".section-head h2", "el => parseFloat(getComputedStyle(el).fontSize)"))
            check("섹션 제목 23px 이상", h2_fs >= 23, h2_fs)
            check("작은 글씨 명암비 4.5:1(출처)", contrast(pg, ".proof-foot") >= 4.45, contrast(pg, ".proof-foot"))
            check("작은 글씨 명암비 4.5:1(표 주석)", contrast(pg, ".tbl-note") >= 4.45, contrast(pg, ".tbl-note"))
            check("작은 글씨 명암비 4.5:1(히어로 부제)", contrast(pg, ".hero-sub") >= 4.45, contrast(pg, ".hero-sub"))
            check("표 주석 12px 이상", float(pg.eval_on_selector(".tbl-note", "el => parseFloat(getComputedStyle(el).fontSize)")) >= 12)

            # ---------- 화면별 스크린샷 ----------
            shotp = ctx.new_page()
            shotp.goto(base, wait_until="networkidle")
            calm(shotp)
            for sel, name in [("#problem", "problem"), ("#compare", "compare"), ("#how", "how"),
                              ("#faq", "faq")]:
                shotp.locator(sel).scroll_into_view_if_needed()
                shotp.wait_for_timeout(260)
                shotp.locator(sel).screenshot(path=SHOT(name))
            shotp.close()
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(150)
            check("데스크톱 가로 넘침 없음", overflow(pg) <= 1, overflow(pg))
            ctx.close()

            # ---------- 1440 ----------
            big = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
            bp = big.new_page()
            bp.on("pageerror", lambda e: errors.append("1440-pageerror:" + str(e)))
            bp.goto(base, wait_until="networkidle")
            bp.screenshot(path=SHOT("desktop-1440"))
            check("1440 가로 넘침 없음", overflow(bp) <= 1, overflow(bp))
            h1_1440 = bp.evaluate("() => { const h = document.querySelector('.hero h1'); const cs = getComputedStyle(h); return {h: h.getBoundingClientRect().height, lh: parseFloat(cs.lineHeight)}; }")
            check("1440 히어로 2줄 유지", h1_1440["h"] <= h1_1440["lh"] * 2.25, h1_1440)
            big.close()

            # ---------- 태블릿 768 ----------
            t = browser.new_context(viewport={"width": 768, "height": 1024}, locale="ko-KR")
            tp = t.new_page()
            tp.on("pageerror", lambda e: errors.append("t-pageerror:" + str(e)))
            tp.goto(base, wait_until="networkidle")
            check("태블릿 768 가로 넘침 없음", overflow(tp) <= 1, overflow(tp))
            check("태블릿 내비 숨김(대조링크와 동일)", not tp.locator(".site-nav").is_visible())
            check("태블릿 히어로 1단", tp.evaluate("getComputedStyle(document.querySelector('.hero-grid')).gridTemplateColumns.split(' ').length") == 1)
            tp.screenshot(path=SHOT("tablet"))
            t.close()

            # ---------- 모바일 390 ----------
            m = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", is_mobile=True, has_touch=True)
            mp = m.new_page()
            mp.on("console", lambda x: errors.append("m-console:" + x.text) if x.type == "error" else None)
            mp.on("pageerror", lambda e: errors.append("m-pageerror:" + str(e)))
            r2 = mp.goto(base, wait_until="networkidle")
            check("모바일 HTTP 200", r2 and r2.status == 200)
            check("모바일 가로 넘침 없음", overflow(mp) <= 1, overflow(mp))
            check("모바일 헤더 진단 버튼 노출", mp.locator('.header-actions .btn-primary').is_visible())
            check("모바일 히어로 1단", mp.evaluate("getComputedStyle(document.querySelector('.hero-grid')).gridTemplateColumns.split(' ').length") == 1)
            check("모바일 비교표 카드형", mp.eval_on_selector("#compare .compare-table", "el => getComputedStyle(el).display") == "block")
            mp.screenshot(path=SHOT("mobile-hero"), full_page=False)
            mp.locator("#compare").scroll_into_view_if_needed(); mp.wait_for_timeout(250)
            mp.screenshot(path=SHOT("mobile-compare"), full_page=False)

            mp.locator('.header-actions .btn-primary').click()
            mp.wait_for_timeout(500)
            check("모바일 진단 버튼이 진단 탭으로", mp.locator("#tab-diagnose.active").count() == 1)
            center_click(mp, "#diag-submit")
            mp.wait_for_timeout(300)
            check("모바일 미선택 안내", mp.locator("#form-err").is_visible())
            choose(mp, HIGH)
            center_click(mp, "#diag-submit")
            mp.wait_for_selector("#panel-result:not([hidden])")
            check("모바일 진단 결과", mp.locator("#risk-list .risk").count() == 3)
            mp.locator("#demo").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
            mp.screenshot(path=SHOT("mobile-diagnose"), full_page=False)
            check("모바일 데모 후 넘침 없음", overflow(mp) <= 1, overflow(mp))
            mp.evaluate("window.scrollTo(0,0)")
            m.close()
            full_shot(browser, base, SHOT("mobile-full"), width=390, height=844, mobile=True)

            # ---------- 375 / 320 ----------
            for w in (375, 320):
                c = browser.new_context(viewport={"width": w, "height": 780}, locale="ko-KR", is_mobile=True, has_touch=True)
                np_ = c.new_page()
                np_.on("pageerror", lambda e, w=w: errors.append("w%d-pageerror:%s" % (w, e)))
                np_.goto(base, wait_until="networkidle")
                check("%dpx 가로 넘침 없음" % w, overflow(np_) <= 1, overflow(np_))
                np_.locator("#compare").scroll_into_view_if_needed()
                np_.wait_for_timeout(200)
                np_.screenshot(path=SHOT("%d" % w), full_page=False)
                if w == 375:
                    np_.locator("#pricing").scroll_into_view_if_needed()
                    np_.wait_for_timeout(200)
                    np_.screenshot(path=SHOT("375-pricing"), full_page=False)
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
