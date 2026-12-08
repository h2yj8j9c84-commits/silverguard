# -*- coding: utf-8 -*-
"""레퍼런스 사이트 실측 열람 — 실제로 브라우저로 연 사이트만 기록한다.

사용: python3 tools/reference_crawl.py 0 20
  (목록을 앞에서부터 잘라 순차 방문, 결과는 reference_data.json에 누적)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), "reference", "shots")
DATA = os.path.join(os.path.dirname(ROOT), "reference", "reference_data.json")
CHROME = "/workspace/.cache/ms-playwright/chromium_headless_shell-1155/chrome-linux/headless_shell"
LIBDIR = "/workspace/chromedeps/root/usr/lib/x86_64-linux-gnu"
os.environ["LD_LIBRARY_PATH"] = LIBDIR + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
os.makedirs(OUT, exist_ok=True)

SITES = [
    ("flex", "https://flex.team", "KR", "HR·B2B SaaS"),
    ("channel", "https://channel.io/ko", "KR", "고객상담 SaaS"),
    ("tosspayments", "https://www.tosspayments.com", "KR", "핀테크·결제"),
    ("toss", "https://toss.im", "KR", "핀테크"),
    ("spendit", "https://www.spendit.kr", "KR", "법인카드·핀테크"),
    ("gowid", "https://www.gowid.com", "KR", "법인카드·핀테크"),
    ("care4u", "https://www.care4u.co.kr", "KR", "요양 청구 프로그램"),
    ("ezcaretech", "https://www.ezcaretech.com", "KR", "병원 정보시스템"),
    ("volta", "https://www.volta.co.kr", "KR", "핀테크"),
    ("hiworks", "https://www.hiworks.com", "KR", "그룹웨어"),
    ("daouoffice", "https://www.daouoffice.com", "KR", "그룹웨어"),
    ("douzone", "https://www.douzone.com", "KR", "ERP"),
    ("jandi", "https://www.jandi.com", "KR", "협업 SaaS"),
    ("dooray", "https://dooray.com", "KR", "협업 SaaS"),
    ("naverworks", "https://works.naver.com", "KR", "협업 SaaS"),
    ("kakaowork", "https://kakaowork.com", "KR", "협업 SaaS"),
    ("lawtalk", "https://www.lawtalk.co.kr", "KR", "리걸테크"),
    ("lawngood", "https://www.lawngood.com", "KR", "리걸테크"),
    ("hyodol", "https://www.hyodol.com", "KR", "돌봄 하드웨어"),
    ("carefor", "https://www.carefor.co.kr", "KR", "요양 청구 프로그램"),
    ("allacare", "https://www.allacare.kr", "KR", "시니어 돌봄"),
    ("ddocdoc", "https://www.ddocdoc.com", "KR", "헬스케어 예약"),
    ("doctornow", "https://doctornow.co.kr", "KR", "비대면 진료"),
    ("longtermcare", "https://www.longtermcare.or.kr", "KR", "장기요양 공공"),
    ("nhis", "https://www.nhis.or.kr", "KR", "공공보험"),
    ("hira", "https://www.hira.or.kr", "KR", "공공 심사"),
    ("sendbird", "https://sendbird.com", "KR", "글로벌 SaaS"),
    ("classum", "https://classum.com", "KR", "교육 SaaS"),
    ("ncloud", "https://www.ncloud.com", "KR", "클라우드"),
    ("wanted", "https://www.wanted.co.kr", "KR", "채용 플랫폼"),
    ("vanta", "https://www.vanta.com", "US", "컴플라이언스"),
    ("drata", "https://drata.com", "US", "컴플라이언스"),
    ("secureframe", "https://secureframe.com", "US", "컴플라이언스"),
    ("stripe", "https://stripe.com/ko", "US", "핀테크"),
    ("ramp", "https://ramp.com", "US", "핀테크"),
    ("mercury", "https://mercury.com", "US", "핀테크"),
    ("rippling", "https://www.rippling.com", "US", "HR SaaS"),
    ("deel", "https://www.deel.com", "US", "HR SaaS"),
    ("gusto", "https://gusto.com", "US", "HR·급여"),
    ("brex", "https://www.brex.com", "US", "핀테크"),
    ("linear", "https://linear.app", "US", "프로젝트 SaaS"),
    ("notion", "https://www.notion.com/ko", "US", "문서 SaaS"),
    ("auditboard", "https://www.auditboard.com", "US", "감사·리스크"),
    ("workiva", "https://www.workiva.com", "US", "재무보고"),
    ("avalara", "https://www.avalara.com", "US", "세무 컴플라이언스"),
    ("pointclickcare", "https://pointclickcare.com", "US", "요양 EHR"),
    ("wellsky", "https://wellsky.com", "US", "재가·요양 SW"),
    ("matrixcare", "https://www.matrixcare.com", "US", "요양 EHR"),
    ("alis", "https://www.alis.com", "US", "요양 EHR"),
    ("compliancy-group", "https://compliancy-group.com", "US", "의료 컴플라이언스"),
    ("medtrainer", "https://medtrainer.com", "US", "의료 컴플라이언스"),
    ("slack", "https://slack.com/intl/ko-kr", "US", "협업 SaaS"),
    ("asana", "https://asana.com/ko", "US", "프로젝트 SaaS"),
    ("monday", "https://monday.com/lang/ko", "US", "프로젝트 SaaS"),
    ("xero", "https://www.xero.com/kr/", "NZ", "회계 SaaS"),
    ("bill", "https://www.bill.com", "US", "지급·회계"),
    ("onspring", "https://onspring.com", "US", "GRC"),
    ("logikcull", "https://logikcull.com", "US", "법무 SaaS"),
]

JS = r"""
() => {
  const t = s => (s || '').replace(/\s+/g, ' ').trim();
  const cut = (s, n) => s.length > n ? s.slice(0, n) + '…' : s;
  const h1s = [...document.querySelectorAll('h1')].slice(0, 2).map(e => t(e.innerText)).filter(Boolean);
  const h2s = [...document.querySelectorAll('h2')].slice(0, 6).map(e => t(e.innerText)).filter(Boolean);
  const ps = [...document.querySelectorAll('main p, section p, header p')]
    .map(e => t(e.innerText)).filter(x => x && x.length > 12).slice(0, 4);
  const seen = new Set(); const ctas = [];
  for (const e of document.querySelectorAll('a, button')) {
    const s = t(e.innerText || e.getAttribute('aria-label'));
    if (!s || s.length > 26) continue;
    const k = s.toLowerCase(); if (seen.has(k)) continue;
    seen.add(k); ctas.push(s); if (ctas.length >= 12) break;
  }
  const h1e = document.querySelector('h1');
  const b = getComputedStyle(document.body);
  const txt = document.body.innerText || '';
  const num = [...document.querySelectorAll('*')].length;
  return {
    title: t(document.title),
    desc: cut(t((document.querySelector('meta[name="description"]') || {}).content || ''), 200),
    h1: h1s.map(s => cut(s, 180)),
    h2: h2s.map(s => cut(s, 120)),
    ps: ps.map(s => cut(s, 200)),
    ctas: ctas,
    font: b.fontFamily.slice(0, 80),
    h1font: h1e ? getComputedStyle(h1e).fontFamily.slice(0, 60) : '',
    tables: document.querySelectorAll('table').length,
    details: document.querySelectorAll('details').length,
    forms: document.querySelectorAll('form').length,
    hasPrice: /(월\s*[\d,.]+\s*만?\s*원|\$\s?\d|₩\s?\d|\/mo|\/월)/.test(txt),
    hasCompare: /(비교|vs\.?|차이|Compare|vs )/.test(txt),
    hasFaq: /(FAQ|자주 묻|질문)/.test(txt),
    len: txt.length,
    nodes: num
  };
}
"""


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end = int(sys.argv[2]) if len(sys.argv) > 2 else len(SITES)
    batch = SITES[start:end]
    from playwright.sync_api import sync_playwright

    data = {}
    if os.path.exists(DATA):
        data = json.load(open(DATA, encoding="utf-8"))
    force = "--force" in sys.argv

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 820}, locale="ko-KR",
                                 user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        for i, (slug, url, region, cat) in enumerate(batch, start=start + 1):
            if not force and slug in data and data[slug].get("status") not in ("err", None):
                continue
            rec = {"slug": slug, "url": url, "region": region, "cat": cat}
            pg = ctx.new_page()
            # https가 TLS/프로토콜 문제로 막히는 사이트가 있어 http로 한 번 더 시도한다.
            cands = [url, url.replace("https://", "http://", 1)]
            for cand in cands:
                try:
                    r = pg.goto(cand, wait_until="domcontentloaded", timeout=28000)
                    pg.wait_for_timeout(1800)
                    rec["status"] = r.status if r else 0
                    rec["final"] = pg.url
                    info = pg.evaluate(JS)
                    rec.update(info)
                    rec.pop("error", None)
                    try:
                        pg.screenshot(path=os.path.join(OUT, "%02d-%s.png" % (i, slug)), full_page=False, timeout=12000)
                        rec["shot"] = "%02d-%s.png" % (i, slug)
                    except Exception:
                        pass
                    break
                except Exception as e:
                    rec["status"] = "err"
                    rec["error"] = str(e).split("\n")[0][:160]
            pg.close()
            data[slug] = rec
            print("%02d %-16s %s %s | %s" % (i, slug, rec.get("status"), (rec.get("title") or "")[:40],
                                             (rec.get("h1") or [""])[0][:60] if rec.get("h1") else ""))
            json.dump(data, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        browser.close()


if __name__ == "__main__":
    main()
