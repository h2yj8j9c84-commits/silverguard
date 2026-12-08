/* 실버가드 시제품 — 화면 동작
   1) 현지조사·환수 위험 자가진단 (가중치 규칙)
   2) 현장 메모 → 급여제공기록지 특이사항 + 보호자 알림장 (규칙 기반 문장 조립)
   서버 없음. 계산과 생성은 브라우저 안에서만 이루어지고 저장되지 않습니다. */

(function () {
  "use strict";

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function dateKo(d) {
    return d.getFullYear() + ". " + (d.getMonth() + 1) + ". " + d.getDate() + ".";
  }

  /* =========================================================
     1. 위험 진단
     ========================================================= */

  // 문항별 배점 합계 100. 선택지 값은 위험 기여도(0~1).
  var QUESTIONS = {
    q1: {
      w: 8, label: "기관 유형",
      opts: { nh: 0.5, gh: 0.55, dc: 0.6, hv: 0.65 },
      texts: { nh: "요양원(노인요양시설)", gh: "공동생활가정", dc: "주간보호(주야간보호)", hv: "방문요양" },
      advice: "시설급여에서는 인력배치 기준과 급여제공기록지가, 재가급여에서는 제공일수와 방문기록이 주된 지적사유입니다. 기관 유형에 맞는 점검표부터 적용해 보시기 바랍니다."
    },
    q2: {
      w: 6, label: "규모",
      opts: { s: 0.45, m: 0.55, l: 0.7, xl: 0.8 },
      texts: { s: "10명 미만", m: "10~29명", l: "30~79명", xl: "80명 이상" },
      advice: "규모가 클수록 청구 건수와 인력 변동이 많아 오류가 쌓이기 쉽습니다. 표본이 아니라 월 단위 전수 대조가 필요합니다."
    },
    q3: {
      w: 14, label: "요양보호사 1인당 수급자 수",
      opts: { a: 0.2, b: 0.45, c: 0.75, d: 1.0, x: 0.8 },
      texts: { a: "2.0명 이하", b: "2.1~2.5명", c: "2.6~3.0명", d: "3.1명 이상", x: "모름" },
      advice: "법정 기준에 가까울수록 근무시간 몇 시간의 부족이 곧 인력배치 위반으로 이어집니다. 월별 근무시간을 청구 전에 미리 집계해 두시기 바랍니다."
    },
    q4: {
      w: 14, label: "기록 담당",
      opts: { a: 0.15, b: 0.55, c: 0.85, d: 0.95 },
      texts: { a: "전담 사회복지사·간호사", b: "시설장이 겸임", c: "요양보호사가 직접", d: "담당자가 자주 바뀜" },
      advice: "기록 담당이 한 사람에게 집중되면 휴가나 퇴사 때 공백이 생깁니다. 대체 작성자와 표준 문장을 미리 정해 두시기 바랍니다."
    },
    q5: {
      w: 14, label: "상태변화기록 작성 시점",
      opts: { a: 0.15, b: 0.5, c: 0.85, d: 1.0 },
      texts: { a: "당일 바로", b: "주 1회 몰아서", c: "월말에 몰아서", d: "누락이 잦음" },
      advice: "몰아서 쓰시면 시간과 상황에 대한 기억이 흐려져 사실과 다른 기록이 됩니다. 하루 3분, 당일 기록을 습관으로 만들어 보시기 바랍니다."
    },
    q6: {
      w: 14, label: "급여제공기록 누락",
      opts: { a: 0.1, b: 0.45, c: 0.8, d: 0.95 },
      texts: { a: "거의 없음", b: "월 1~5건", c: "주 1~5건", d: "확인할 방법이 없음" },
      advice: "누락이 있다는 사실조차 모르는 상태가 가장 위험합니다. 청구 일수와 기록 일수를 매달 대조하는 것만으로도 절반은 줄어듭니다."
    },
    q7: {
      w: 12, label: "인력배치 가산·근무표",
      opts: { a: 0.2, b: 0.85, c: 0.3, d: 0.9 },
      texts: { a: "가산 청구 안 함", b: "청구 · 근무표 수기 관리", c: "청구 · 자동 관리", d: "청구 여부를 모름" },
      advice: "인력추가배치 가산은 실제 근무시간과 청구가 어긋나면 가산분 전액이 환수 대상이 됩니다. 근무일정표와 급여제공기록을 함께 놓고 확인하시기 바랍니다."
    },
    q8: {
      w: 10, label: "최근 3년 현지조사",
      opts: { a: 0.2, b: 0.35, c: 0.75, d: 1.0 },
      texts: { a: "없음", b: "조사받았으나 지적 없음", c: "지적·시정 지시", d: "환수 처분" },
      advice: "과거 지적 이력은 재조사 대상으로 선정될 가능성을 높입니다. 같은 사유가 다시 나타나지 않았다는 자료를 정리해 두시기 바랍니다."
    },
    q9: {
      w: 8, label: "프로그램·상담 일지",
      opts: { a: 0.15, b: 0.5, c: 0.85, d: 0.9 },
      texts: { a: "정기적으로 작성", b: "가끔 작성", c: "거의 없음", d: "담당자가 없음" },
      advice: "프로그램·상담 일지는 평가 지표이면서 서비스 제공의 증빙이기도 합니다. 월 1회 정기 작성과 참여자 기록을 남겨 주시기 바랍니다."
    }
  };

  var BASE_EXPOSURE = { nh: 3200, gh: 1400, dc: 1800, hv: 1200 }; // 만 원
  var SIZE_FACTOR = { s: 0.6, m: 0.85, l: 1.0, xl: 1.4 };

  var form = $("diag-form");
  var panelEmpty = $("panel-empty");
  var panelResult = $("panel-result");

  function readAnswers() {
    var out = {};
    var missing = [];
    Object.keys(QUESTIONS).forEach(function (key) {
      var el = form.querySelector('input[name="' + key + '"]:checked');
      out[key] = el ? el.value : null;
      if (!el) missing.push(key);
    });
    return { answers: out, missing: missing };
  }

  function answeredCount() {
    var n = 0;
    Object.keys(QUESTIONS).forEach(function (key) {
      if (form.querySelector('input[name="' + key + '"]:checked')) n++;
    });
    return n;
  }

  function updateProgress() {
    var n = answeredCount();
    var total = Object.keys(QUESTIONS).length;
    var fill = $("prog-fill");
    var txt = $("prog-txt");
    if (fill) fill.style.width = Math.round(n / total * 100) + "%";
    if (txt) txt.textContent = n + " / " + total + " 항목 선택" + (n === total ? " · 결과를 보실 수 있습니다" : "");
    return { n: n, total: total };
  }

  function computeRisk(answers) {
    var total = 0;
    var items = [];
    Object.keys(QUESTIONS).forEach(function (key) {
      var q = QUESTIONS[key];
      var val = answers[key];
      var f = q.opts[val] != null ? q.opts[val] : 0.5;
      var points = q.w * f;
      total += points;
      items.push({
        key: key, label: q.label,
        choice: q.texts[val] || "",
        points: points, max: q.w,
        weight: q.w,
        advice: q.advice
      });
    });
    items.sort(function (a, b) { return b.points - a.points; });
    return { score: Math.round(total), items: items };
  }

  function levelOf(score) {
    if (score < 35) return { cls: "lv-ok", name: "안정", desc: "기록과 청구의 기본 구조가 잘 갖추어져 있습니다. 다만 담당자가 바뀌는 달에는 한 번 더 확인하시기 바랍니다." };
    if (score < 55) return { cls: "lv-warn", name: "주의", desc: "한두 항목에서 틈이 반복될 수 있습니다. 순서대로 정리하시면 조사 전에 대부분 해소됩니다." };
    if (score < 73) return { cls: "lv-high", name: "경계", desc: "지적 가능성이 있는 항목이 둘 이상입니다. 30일 안에 1순위 항목부터 정리해 보시기 바랍니다." };
    return { cls: "lv-bad", name: "위험", desc: "청구와 기록의 불일치가 환수 사유로 이어질 수 있는 상태입니다. 근무시간과 기록 누락부터 확인하시기 바랍니다." };
  }

  function formatMan(won) {
    if (won >= 10000) {
      var eok = won / 10000;
      return (Math.round(eok * 10) / 10) + "억 원";
    }
    return Math.round(won).toLocaleString("ko-KR") + "만 원";
  }

  function exposureRange(answers, score) {
    var base = BASE_EXPOSURE[answers.q1] || 2000;
    var size = SIZE_FACTOR[answers.q2] || 1;
    var low = base * size * (0.35 + score / 100 * 0.55);
    var high = base * size * (0.65 + score / 100 * 0.95);
    return { low: Math.round(low / 10) * 10, high: Math.round(high / 10) * 10 };
  }

  function instName() {
    var el = $("inst-name");
    var v = el ? el.value.trim() : "";
    return v;
  }

  function renderResult(answers) {
    var r = computeRisk(answers);
    var lv = levelOf(r.score);
    var exp = exposureRange(answers, r.score);
    var name = instName();
    var today = dateKo(new Date());

    $("score-value").textContent = r.score;
    var levelEl = $("score-level");
    levelEl.textContent = lv.name;
    levelEl.className = "level " + lv.cls;
    $("score-desc").textContent = lv.desc;
    $("gauge-fill").style.left = Math.min(97, Math.max(3, r.score)) + "%";
    var gaugeEl = $("gauge");
    if (gaugeEl) gaugeEl.setAttribute("aria-label", "위험 점수 " + r.score + "점(100점 만점), " + lv.name + " 단계");

    $("re-inst").textContent = name || "기관명 미입력";
    $("re-date").textContent = today;
    $("ph-name").textContent = name || "—";
    $("ph-date").textContent = today;

    // 진단에서 고른 기관 유형을 기록지의 급여 칸에도 맞춰 둔다(따로 바꾸실 수도 있다).
    var BENEFIT_BY_TYPE = { nh: "시설급여(요양원)", gh: "공동생활가정", dc: "주야간보호", hv: "방문요양" };
    var benefitSel = $("benefit");
    if (benefitSel && answers.q1 && BENEFIT_BY_TYPE[answers.q1]) {
      benefitSel.value = BENEFIT_BY_TYPE[answers.q1];
      $("doc-benefit").textContent = benefitSel.value;
    }

    var list = $("risk-list");
    list.innerHTML = "";
    r.items.slice(0, 3).forEach(function (it) {
      var li = document.createElement("li");
      li.className = "risk";
      li.innerHTML =
        '<div class="risk-top"><b>' + esc(it.label) + '</b>' +
        '<i>기여 ' + Math.round(it.points) + '점</i></div>' +
        '<span class="risk-choice">선택: ' + esc(it.choice) + '</span>' +
        '<p>' + esc(it.advice) + '</p>';
      list.appendChild(li);
    });

    $("exposure-value").textContent = formatMan(exp.low) + " ~ " + formatMan(exp.high);

    var plan = $("plan-list");
    plan.innerHTML = "";
    var phases = ["0~30일", "31~60일", "61~90일"];
    r.items.slice(0, 3).forEach(function (it, i) {
      var li = document.createElement("li");
      var tail = i === 2
        ? '<b>' + esc(it.label) + '</b> 마무리 점검 — 이후에는 월 1회 자체 점검을 정례화하시기 바랍니다'
        : '<b>' + esc(it.label) + '</b> — ' + esc(it.advice);
      li.innerHTML = '<span>' + phases[i] + '</span><div>' + tail + '</div>';
      plan.appendChild(li);
    });

    panelEmpty.hidden = true;
    panelResult.hidden = false;
    panelResult.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var read = readAnswers();
      var errEl = $("form-err");
      if (read.missing.length) {
        // 미리 고른 값이 없다. 빈 항목을 그대로 두고 결과를 내면 기관과 다른 결과가 나온다.
        var q = QUESTIONS[read.missing[0]];
        if (errEl) {
          errEl.hidden = false;
          errEl.textContent = "아직 고르지 않으신 항목이 " + read.missing.length + "개 있습니다. " +
            read.missing.map(function (k) { return QUESTIONS[k].label; }).join(", ") +
            "을(를) 골라 주시면 결과를 계산해 드립니다.";
        }
        var first = form.querySelector('input[name="' + read.missing[0] + '"]');
        if (first) {
          var fs = first.closest("fieldset");
          if (fs) fs.scrollIntoView({ behavior: "smooth", block: "center" });
          first.focus({ preventScroll: true });
        }
        return;
      }
      if (errEl) errEl.hidden = true;
      renderResult(read.answers);
    });
    form.addEventListener("change", function () {
      updateProgress();
      var read = readAnswers();
      if (!panelResult.hidden) {
        if (!read.missing.length) renderResult(read.answers);
        else { panelResult.hidden = true; panelEmpty.hidden = false; }
      }
    });
    var instEl = $("inst-name");
    if (instEl) {
      instEl.addEventListener("input", function () {
        var read = readAnswers();
        if (!panelResult.hidden && !read.missing.length) renderResult(read.answers);
        else { $("re-inst").textContent = instName() || "기관명 미입력"; $("ph-name").textContent = instName() || "—"; }
      });
    }
    var dEl = $("diag-date");
    if (dEl) dEl.textContent = dateKo(new Date());
    updateProgress();
  }

  /* 인쇄: 진단 리포트만 한 장으로. 화면 요소를 숨기는 대신 리포트를 인쇄용 영역에 옮겨 담는다. */
  var printBtn = $("print-btn");
  if (printBtn) {
    printBtn.addEventListener("click", function () {
      var area = $("print-report");
      if (!area) { window.print(); return; }
      area.innerHTML = "";
      var head = document.querySelector("#panel-result .print-head");
      if (head) area.appendChild(head.cloneNode(true));
      var body = area.appendChild(document.createElement("div"));
      body.className = "print-body";
      var report = $("panel-result");
      if (report) {
        Array.prototype.forEach.call(report.children, function (child) {
          if (child.classList.contains("print-head") || child.classList.contains("report-act") ||
              child.classList.contains("report-note")) return;
          var copy = child.cloneNode(true);
          if (copy.id) copy.id = "print-" + copy.id;
          copy.removeAttribute("hidden");
          body.appendChild(copy);
        });
      }
      var note = document.createElement("p");
      note.className = "print-report-note";
      note.textContent = "본 진단은 참고용 자가점검입니다. 공단의 조사 결과나 법적 판단을 예측하지 않습니다.";
      body.appendChild(note);
      document.body.classList.add("printing-report");
      var clear = function () { document.body.classList.remove("printing-report"); };
      window.addEventListener("afterprint", clear, { once: true });
      window.print();
      setTimeout(clear, 1200);
    });
  }

  /* 결과 링크: 답을 주소에 담아 직원·회계사에게 보낼 수 있게 한다.
     기관명은 링크에 넣지 않는다(개인·기관 식별 정보가 주소에 남지 않도록). */
  function answerCode(answers) {
    return Object.keys(QUESTIONS).map(function (k) { return answers[k]; }).join(".");
  }

  function resultLink(answers) {
    return location.origin + location.pathname + "?q=" + answerCode(answers) + "#diagnose";
  }

  var shareBtn = $("share-btn");
  if (shareBtn) {
    shareBtn.addEventListener("click", function () {
      var read = readAnswers();
      if (read.missing.length) return;
      var link = resultLink(read.answers);
      var done = function () {
        shareBtn.textContent = "링크 복사됨";
        shareBtn.classList.add("done");
        setTimeout(function () { shareBtn.textContent = "결과 링크 복사"; shareBtn.classList.remove("done"); }, 1900);
      };
      history.replaceState(null, "", "?q=" + answerCode(read.answers) + location.hash);
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(link).then(done, function () { fallbackCopy(link, done); });
      } else {
        fallbackCopy(link, done);
      }
    });
  }

  // 주소에 담긴 답이 있으면 그대로 복원해 결과를 보여 준다.
  (function restoreFromLink() {
    var m = location.search.match(/[?&]q=([^&]+)/);
    if (!m) return;
    var codes = decodeURIComponent(m[1]).split(".");
    var keys = Object.keys(QUESTIONS);
    if (codes.length !== keys.length) return;
    var ok = true;
    keys.forEach(function (k, i) {
      var el = form && form.querySelector('input[name="' + k + '"][value="' + codes[i] + '"]');
      if (!el) { ok = false; return; }
      el.checked = true;
    });
    if (!ok) return;
    updateProgress();
    renderResult(readAnswers().answers);
  })();

  /* =========================================================
     2. 메모 → 기록 변환
     ========================================================= */

  var RULES = [
    {
      key: "meal", re: /(식사|드시|드셨|드심|식사량|입맛|식욕|죽|밥|반찬|국|간식)/, label: "식사",
      observe: function (t) {
        if (/(거의|못 ?드|안 ?드|적게|남기|반 ?공기|반 ?그릇|조금)/.test(t)) return "식사량이 평소보다 감소함";
        if (/(잘 ?드|다 ?드|완식|전부|많이 ?드)/.test(t)) return "식사량이 평소와 같거나 양호함";
        return "식사 상태를 관찰함";
      },
      carry: "식사량과 섭취 시간을 관찰하고 수분 섭취를 함께 권장함",
      family: function (t) {
        if (/(거의|못 ?드|안 ?드|적게|남기|반 ?공기|반 ?그릇|조금)/.test(t)) return "오늘은 식사량이 평소보다 적으셨습니다.";
        if (/(잘 ?드|완식|전부|많이)/.test(t)) return "오늘은 식사를 잘 하셨습니다.";
        return "오늘 식사도 잊지 않고 챙겨 드렸습니다.";
      }
    },
    {
      key: "water", re: /(물|수분|음수|주스)/, label: "수분 섭취",
      observe: function () { return "수분 섭취량을 확인함"; },
      carry: "수분 섭취를 권장하고 섭취량을 확인함",
      family: function () { return "물은 조금씩 나누어 드실 수 있도록 챙겼습니다."; }
    },
    {
      key: "toilet", re: /(기저귀|소변|대변|화장실|배변|배뇨|변기)/, label: "배설",
      observe: function (t) {
        if (/(소변량|소변 ?양).*(적|줄|없)/.test(t) || /(적|줄|없).*(소변)/.test(t)) return "소변량이 평소보다 감소한 것으로 관찰됨";
        if (/(정상|규칙|잘)/.test(t)) return "배설 양상이 평소와 유사함";
        return "배설 상태를 확인하고 위생 관리를 시행함";
      },
      carry: "기저귀 교환 및 위생 관리, 배설 양상 확인",
      family: function (t) {
        if (/(적|줄|없)/.test(t) && /소변/.test(t)) return "소변량이 평소보다 조금 적은 편이었습니다. 수분 섭취를 함께 챙기고 있습니다.";
        return "화장실 이용과 위생 관리는 불편함 없이 도와드렸습니다.";
      }
    },
    {
      key: "med", re: /(약|투약|복용|혈압약|당뇨약|치매약|처방)/, label: "투약",
      observe: function () { return "처방약 투약을 지원하고 복약 여부를 확인함"; },
      carry: "처방약 투약 지원 및 복약 상태 확인",
      family: function () { return "드시는 약은 시간에 맞춰 챙겨 드렸습니다."; }
    },
    {
      key: "dizzy", re: /(어지럽|어지러|현기증|핑|빙빙)/, label: "어지럼",
      observe: function () { return "어지럼을 호소함"; },
      carry: "안정을 유도하고 낙상 예방을 위해 이동 시 부축함",
      family: function () { return "잠시 어지럽다고 하셔서 곁에서 안정을 취하실 수 있도록 살폈습니다."; },
      urgent: true
    },
    {
      key: "pain", re: /(통증|아프|아픈|쑤시|쑤셔|저리)/, label: "통증",
      observe: function () { return "통증을 호소함"; },
      carry: "통증 부위를 확인하고 편안한 자세를 유지하도록 도움",
      family: function () { return "불편하다고 하신 부분은 자세를 편하게 바꿔 드리며 살폈습니다."; },
      urgent: true
    },
    {
      key: "fall", re: /(넘어|낙상|미끄|휘청|비틀|걸려|부축)/, label: "낙상 위험",
      observe: function () { return "보행 시 낙상 위험이 관찰됨"; },
      carry: "이동 시 부축하고 주변 장애물을 정리하여 안전하게 보행하도록 지원함",
      family: function () { return "이동하실 때 넘어지실 수 있어 곁에서 부축해 드렸습니다."; },
      urgent: true
    },
    {
      key: "skin", re: /(욕창|발적|빨갛|짓무|피부|파우더|상처)/, label: "피부",
      observe: function () { return "피부 상태 변화가 관찰됨"; },
      carry: "체위 변경 및 피부 상태 관찰, 보습·보호 조치를 시행함",
      family: function () { return "피부가 붉어진 부분은 자세를 자주 바꿔 드리고 보습 관리를 해 드렸습니다."; },
      urgent: true
    },
    {
      key: "mood", re: /(기분|우울|불안|울|웃|말씀 ?안|말 ?없|가라앉|정서)/, label: "정서",
      observe: function (t) {
        if (/(가라앉|우울|울먹|말씀 ?안|말 ?없|불안|힘들|지침)/.test(t)) return "정서 상태가 저하된 것으로 관찰됨";
        if (/(웃|좋아|편안|안정|밝)/.test(t)) return "정서 상태가 안정적으로 관찰됨";
        return "정서 상태를 관찰함";
      },
      carry: "정서적 안정을 위한 대화와 여가 활동을 지원함",
      family: function (t) {
        if (/(웃|좋아|편안|안정|밝)/.test(t)) return "오늘은 표정이 밝으시고 기분이 좋아 보이셨습니다.";
        return "기분이 가라앉아 계셔서 곁에서 이야기를 나누고 정서적으로 안정되실 수 있도록 도왔습니다.";
      }
    },
    {
      key: "activity", re: /(프로그램|체조|인지 ?활동|인지 ?프로그램|노래|미술|게임|레크)/, label: "프로그램 참여",
      observe: function (t) {
        if (/(중간|쉬|힘들|못|거의)/.test(t)) return "프로그램에 부분적으로 참여함";
        return "프로그램에 참여함";
      },
      carry: "프로그램 참여를 지원하고 참여도와 반응을 관찰함",
      family: function () { return "오늘 프로그램에는 함께 참여하셨습니다."; }
    },
    {
      key: "sleep", re: /(수면|뒤척|불면|졸|낮잠|잠들|잠을|잠이|잠은|잠자|못 ?주무|설침)/, label: "수면",
      observe: function (t) {
        if (/(불면|뒤척|못 ?주|설침)/.test(t)) return "수면이 얕고 뒤척임이 관찰됨";
        return "수면 양상을 관찰함";
      },
      carry: "수면 환경을 조정하고 수면 양상을 관찰함",
      family: function () { return "밤에 잠을 편히 못 이루시는 편이어서 수면 상태를 살피고 있습니다."; }
    },
    {
      key: "hospital", re: /(병원|진료|검진|투석|외래|동행)/, label: "의료기관 방문",
      observe: function () { return "의료기관 진료에 동행함"; },
      carry: "의료기관 방문 동행 및 진료 결과를 확인함",
      family: function () { return "병원 진료는 예정대로 다녀오셨습니다."; }
    },
    {
      key: "vitals", re: /(혈압(?!약)|체온|혈당|맥박|산소포화도|spo2)/i, label: "활력징후",
      observe: function () { return "활력징후를 확인함"; },
      carry: "활력징후를 확인하고 이상 소견은 담당자에게 보고함",
      family: function () { return "혈압 등 건강 상태도 함께 확인했습니다."; }
    },
    {
      key: "hygiene", re: /(목욕|씻|샤워|양치|구강|머리|면도)/, label: "개인위생",
      observe: function () { return "개인위생 관리를 시행함"; },
      carry: "개인위생 관리(세면·구강·목욕 등)를 지원함",
      family: function () { return "씻고 갈아입는 일은 편안하게 도와드렸습니다."; }
    }
  ];

  var memoEl = $("memo");
  var honorificEl = $("honorific");
  var benefitEl = $("benefit");
  var memoLenEl = $("memo-len");
  var recordDoc = $("panel-record");
  var familyDoc = $("panel-family");
  var copyBtn = $("copy-btn");
  var generateBtn = $("generate-btn");
  var lastPlain = { record: "", family: "" };

  function splitClauses(text) {
    return text.replace(/\r/g, "")
      .split(/\n|[.!?。]|\s{2,}/)
      .map(function (s) { return s.trim(); })
      .filter(function (s) { return s.length > 1; });
  }

  function fragmentFor(text, re) {
    var clauses = splitClauses(text);
    for (var i = 0; i < clauses.length; i++) {
      if (re.test(clauses[i])) {
        var c = clauses[i];
        return c.length > 46 ? c.slice(0, 44) + "…" : c;
      }
    }
    return "";
  }

  function analyze(text) {
    var hits = [];
    RULES.forEach(function (rule) {
      rule.re.lastIndex = 0;
      if (rule.re.test(text)) {
        var frag = fragmentFor(text, rule.re);
        var basis = frag || text;
        hits.push({ rule: rule, fragment: frag, observe: rule.observe(basis), family: rule.family(basis) });
      }
    });
    return hits;
  }

  function buildRecord(hits, text, honor) {
    var obs = hits.map(function (h) {
      var frag = h.fragment ? '<span class="frag">메모 「' + esc(h.fragment) + '」</span>' : "";
      return "<li><b>" + esc(h.rule.label) + "</b> — " + esc(h.observe) + frag + "</li>";
    });
    if (!obs.length) {
      obs.push("<li>메모에서 관찰 항목을 확인하지 못했습니다. 시간과 상황, 어르신의 반응을 한 줄 더 적어 주시기 바랍니다.</li>");
    }

    var carry = hits.map(function (h) { return "<li>" + esc(h.rule.carry) + "</li>"; });
    if (!carry.length) carry.push("<li>제공하신 급여 내용을 확인하신 뒤 기록에 반영해 주시기 바랍니다.</li>");

    var urgent = hits.filter(function (h) { return h.rule.urgent; });
    var reaction = urgent.length
      ? "불편을 표현하신 부분이 있어 안정을 취하시도록 도왔으며, 이후 상태 변화를 확인함."
      : "담당자가 살피는 범위 안에서 특별한 불편함은 확인되지 않음.";

    var plan;
    if (urgent.length) {
      var names = urgent.map(function (h) { return h.rule.label; }).join("·");
      plan = names + " 증상이 이어지는지 3일간 살피고, 계속되거나 심해지면 보호자께 알리고 의료기관 상담을 권해 드림.";
    } else if (/(처방|약)[^.]{0,12}(바뀌|변경|교체)/.test(text)) {
      plan = "변경된 처방 내용을 투약 기록에 반영하고, 다음 급여 제공 시 복약 상태와 반응을 확인함.";
    } else if (hits.some(function (h) { return h.rule.key === "med"; })) {
      plan = "투약 뒤 반응과 컨디션 변화를 다음 급여 제공 시까지 살핌.";
    } else {
      plan = "변화 양상을 다음 급여 제공 시까지 살피고 기록에 반영함.";
    }

    var specText = hits.map(function (h) { return h.rule.label + " — " + h.observe; }).join(". ");
    var specLen = specText.length;

    var html =
      '<h5>관찰 사항</h5><ul>' + obs.join("") + "</ul>" +
      '<h5>수행 사항</h5><ul>' + carry.join("") + "</ul>" +
      '<h5>대상자 반응</h5><p>' + esc(reaction) + "</p>" +
      '<h5>특이사항 및 향후 계획</h5><p>' + esc(plan) + "</p>" +
      '<h5>현장 메모 원문</h5><p class="quote">' + esc(text) + "</p>" +
      '<p class="meta-line">작성일 ' + dateKo(new Date()) + " · 담당자 확인 후 서명</p>";

    var plain =
      "[관찰 사항]\n" + hits.map(function (h) {
        return "- " + h.rule.label + ": " + h.observe + (h.fragment ? ' ("' + h.fragment + '")' : "");
      }).join("\n") +
      (hits.length ? "" : "- 메모에서 관찰 항목을 확인하지 못했습니다.") +
      "\n\n[수행 사항]\n" + hits.map(function (h) { return "- " + h.rule.carry; }).join("\n") +
      "\n\n[대상자 반응]\n" + reaction +
      "\n\n[특이사항 및 향후 계획]\n" + plan +
      "\n\n[현장 메모 원문]\n" + text;

    return { html: html, plain: plain, specLen: specLen, urgent: urgent.length };
  }

  function buildFamily(hits, honor) {
    var h = honor || "어르신";
    if (!hits.length) {
      return { html: '<p class="doc-empty">메모에서 전달할 내용을 찾지 못했습니다.<br>식사와 활동, 기분을 한 줄씩 적어 주시기 바랍니다.</p>', plain: "" };
    }
    var lines = hits.slice(0, 5).map(function (x) { return x.family; })
      .filter(function (v, i, a) { return a.indexOf(v) === i; });

    var greet = "안녕하세요, 보호자님. 오늘 " + h + "께서 보내신 하루를 정리해 알려드립니다.";
    var body = lines.join(" ");
    var closing = "오늘도 " + h + " 곁을 지켰습니다. 내일도 같은 마음으로 살피겠습니다. 갑작스러운 변화가 있으면 바로 연락드리겠습니다. 편안한 저녁 보내시기 바랍니다.";
    var sign = "— 담당자 올림";

    var plain = greet + "\n\n" + body + "\n\n" + closing + "\n\n" + sign;
    var html = '<div class="doc-family">' +
      '<p class="greet">' + esc(greet) + "</p>" +
      "<p>" + esc(body) + "</p>" +
      '<p style="margin-top:10px">' + esc(closing) + "</p>" +
      '<p class="sign">' + esc(sign) + "</p></div>";

    return { html: html, plain: plain };
  }

  function renderRecognized(hits) {
    var el = $("recognized");
    if (!el) return;
    if (!hits.length) { el.innerHTML = "—"; return; }
    el.innerHTML = '<span class="rec-list">' + hits.map(function (h) {
      return '<span class="rec">' + esc(h.rule.label) + "</span>";
    }).join("") + "</span>";
  }

  function generate() {
    var text = (memoEl.value || "").trim();
    var honor = honorificEl.value;
    var benefit = benefitEl ? benefitEl.value : "방문요양";
    var hits = analyze(text);

    $("doc-name").textContent = honor;
    $("doc-benefit").textContent = benefit;
    $("doc-date").textContent = dateKo(new Date()).replace(/\.$/, "");

    if (!text) {
      recordDoc.innerHTML = '<p class="doc-empty">메모를 적으신 뒤 <b>기록 만들기</b>를 눌러 주시면, 이 자리에 기록 문장이 만들어집니다.</p>';
      familyDoc.innerHTML = '<p class="doc-empty">보호자께 보내실 안내문이 이 자리에 만들어집니다.</p>';
      lastPlain = { record: "", family: "" };
      renderRecognized([]);
      $("doc-status").textContent = "대기 중";
      $("doc-extra").textContent = "특이사항 0자";
      $("doc-extra").className = "";
      memoEl.focus();
      return;
    }

    var rec = buildRecord(hits, text, honor);
    var fam = buildFamily(hits, honor);

    recordDoc.innerHTML = rec.html;
    familyDoc.innerHTML = fam.html;
    lastPlain.record = rec.plain;
    lastPlain.family = fam.plain;

    renderRecognized(hits);

    var status = hits.length
      ? "작성 완료 · 담당자 확인 필요"
      : "관찰 항목 없음 · 메모 보완 필요";
    $("doc-status").textContent = status;

    var extraEl = $("doc-extra");
    var isLong = rec.specLen >= 50;
    extraEl.textContent = "특이사항 " + rec.specLen + "자" + (isLong ? " · 별지 출력 대상" : " · 본문 기재");
    extraEl.className = isLong ? "is-warn" : "";
  }

  if (memoEl) {
    memoEl.addEventListener("input", function () {
      memoLenEl.textContent = memoEl.value.length;
    });
  }
  if (generateBtn) generateBtn.addEventListener("click", generate);

  document.querySelectorAll("#memo-presets .preset").forEach(function (btn) {
    btn.addEventListener("click", function () {
      memoEl.value = btn.getAttribute("data-memo") || "";
      memoLenEl.textContent = memoEl.value.length;
      generate();
      memoEl.focus();
    });
  });

  // 탭 — 마우스·키보드(←→, Home·End) 모두 지원. 활성 탭만 Tab 키로 들어간다.
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll(".tab"));
  function activePanel() {
    var on = document.querySelector(".tab.is-on");
    return on ? on.getAttribute("data-panel") : "panel-record";
  }
  function activateTab(btn, focus) {
    tabButtons.forEach(function (b) {
      var on = b === btn;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
      b.setAttribute("tabindex", on ? "0" : "-1");
      var pnl = $(b.getAttribute("data-panel"));
      if (pnl) pnl.hidden = !on;
    });
    var isFamily = btn.getAttribute("data-panel") === "panel-family";
    $("doc-title").firstChild.nodeValue = isFamily ? "보호자 알림장 " : "장기요양급여 제공기록지 ";
    $("doc-title-sub").textContent = isFamily ? "문자·앱 발송용" : "특이사항";
    $("doc-no").textContent = isFamily ? "기관 양식에 맞게 수정" : "별지 제12호서식 구성 참고";
    $("doc-fields").hidden = isFamily;
    if (focus) btn.focus();
  }
  tabButtons.forEach(function (btn, i) {
    btn.addEventListener("click", function () { activateTab(btn, false); });
    btn.addEventListener("keydown", function (e) {
      var next = null;
      if (e.key === "ArrowRight" || e.key === "ArrowDown") next = tabButtons[(i + 1) % tabButtons.length];
      else if (e.key === "ArrowLeft" || e.key === "ArrowUp") next = tabButtons[(i - 1 + tabButtons.length) % tabButtons.length];
      else if (e.key === "Home") next = tabButtons[0];
      else if (e.key === "End") next = tabButtons[tabButtons.length - 1];
      if (next) { e.preventDefault(); activateTab(next, true); }
    });
  });

  // 복사
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var which = activePanel() === "panel-family" ? "family" : "record";
      var plain = lastPlain[which];
      if (!plain) return;
      var done = function () {
        copyBtn.textContent = "복사됨";
        copyBtn.classList.add("done");
        setTimeout(function () {
          copyBtn.textContent = "복사";
          copyBtn.classList.remove("done");
        }, 1500);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(plain).then(done, function () { fallbackCopy(plain, done); });
      } else {
        fallbackCopy(plain, done);
      }
    });
  }

  function fallbackCopy(text, done) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); done(); } catch (e) { /* noop */ }
    document.body.removeChild(ta);
  }

  // 초기값
  var t = new Date();
  var docDateEl = $("doc-date");
  if (docDateEl) docDateEl.textContent = dateKo(t).replace(/\.$/, "");
  $("re-inst").textContent = "기관명 미입력";
  $("ph-name").textContent = "—";
  $("re-date").textContent = dateKo(t);
  $("ph-date").textContent = dateKo(t);

  window.SilverGuard = { computeRisk: computeRisk, analyze: analyze, buildRecord: buildRecord, buildFamily: buildFamily };

  /* =========================================================
     3. 상담 요청서 — 서버 없이 화면에서만 만든다
     ========================================================= */
  var cForm = $("contact-form");
  var cOut = $("contact-out");
  var cText = $("contact-text");
  var cCopy = $("contact-copy");
  var cPrint = $("contact-print");
  var cMail = $("contact-mail");
  var cMailCopy = $("contact-mailcopy");
  var MAIL = "silverguardcare@gmail.com";

  function mailHref(name, text) {
    var subject = "[실버가드] 상담 요청서" + (name && name !== "(미입력)" ? " — " + name : "");
    var href = "mailto:" + MAIL + "?subject=" + encodeURIComponent(subject);
    var body = text ? encodeURIComponent(text) : "";
    // 메일 앱·웹메일이 긴 주소를 잘라내지 않는 범위(인코딩 3,000자)에서만 본문을 미리 채운다.
    if (body && body.length <= 3000) href += "&body=" + body;
    return href;
  }

  function buildRequest() {
    var val = function (id) { var el = $(id); return el ? (el.value || "").trim() : ""; };
    var name = val("c-name");
    var lines = [
      "[실버가드 상담 요청서]",
      "",
      "기관명: " + (name || "(미입력)"),
      "기관 유형: " + val("c-type"),
      "규모: " + val("c-size"),
      "문의 종류: " + val("c-kind"),
      "연락 방법: " + val("c-way"),
      "연락처: " + (val("c-contact") || "(미입력)"),
      "연락 편한 시간: " + val("c-time")
    ];
    var note = val("c-note");
    if (note) lines.push("궁금하신 점: " + note);
    lines.push("", "작성일: " + dateKo(new Date()).replace(/\.$/, ""));
    lines.push("보내실 곳: " + MAIL);
    lines.push("", "— 이 요청서는 실버가드 시제품 페이지에서 화면 안에서만 만들어졌습니다. 저절로 전송되지 않았습니다.");
    return { text: lines.join("\n"), name: name };
  }

  if (cForm) {
    cForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var req = buildRequest();
      var text = req.text;
      cText.textContent = text;
      if (cMail) cMail.setAttribute("href", mailHref(req.name, text));
      cOut.hidden = false;
      cOut.scrollIntoView({ behavior: "smooth", block: "nearest" });
      if (cCopy) { cCopy.textContent = "복사"; cCopy.classList.remove("done"); }
      window.SilverGuard.lastRequest = text;
    });
  }

  if (cMailCopy) {
    cMailCopy.addEventListener("click", function () {
      var done = function () {
        cMailCopy.textContent = "주소 복사됨";
        cMailCopy.classList.add("done");
        setTimeout(function () { cMailCopy.textContent = "주소 복사"; cMailCopy.classList.remove("done"); }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(MAIL).then(done, function () { fallbackCopy(MAIL, done); });
      } else {
        fallbackCopy(MAIL, done);
      }
    });
  }

  if (cCopy) {
    cCopy.addEventListener("click", function () {
      var text = cText ? cText.textContent : "";
      if (!text) return;
      var done = function () {
        cCopy.textContent = "복사됨";
        cCopy.classList.add("done");
        setTimeout(function () { cCopy.textContent = "복사"; cCopy.classList.remove("done"); }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text, done); });
      } else {
        fallbackCopy(text, done);
      }
    });
  }

  if (cPrint) {
    cPrint.addEventListener("click", function () {
      var area = $("print-contact");
      if (!area) { window.print(); return; }
      area.textContent = cText ? cText.textContent : "";
      document.body.classList.add("printing-contact");
      var clear = function () { document.body.classList.remove("printing-contact"); };
      window.addEventListener("afterprint", clear, { once: true });
      window.print();
      setTimeout(clear, 1200);
    });
  }

  /* =========================================================
     4. 화면 틀 — 상단 고정 메뉴, 작업실 탭, 현재 섹션 표시
     ========================================================= */

  /* 작업실 탭: 위험 진단 / 기록 변환 */
  function switchTab(name) {
    var btns = document.querySelectorAll(".tab-btn");
    Array.prototype.forEach.call(btns, function (b) {
      var on = b.getAttribute("data-tab") === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    Array.prototype.forEach.call(document.querySelectorAll(".tab-panel"), function (p) {
      p.classList.toggle("active", p.id === "tab-" + name);
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll(".tab-btn"), function (btn) {
    btn.addEventListener("click", function () { switchTab(btn.getAttribute("data-tab")); });
  });

  /* 탭 안으로 바로 가는 링크 (#demo + 진단/기록) */
  function goToTab(name) {
    switchTab(name);
    var demo = $("demo");
    if (demo) demo.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-tab-target]"), function (a) {
    a.addEventListener("click", function (e) {
      e.preventDefault();
      var name = a.getAttribute("data-tab-target");
      if (location.hash !== "#demo") history.replaceState(null, "", "#demo");
      goToTab(name);
    });
  });

  /* 주소에 담긴 진단 결과 링크(?q=...)는 결과를 보여 준 뒤 진단 탭을 연다 */
  if (/[?&]q=/.test(location.search)) switchTab("diagnose");

  /* 상단 메뉴: 스크롤 시 그림자 + 현재 섹션 표시 */
  var header = document.querySelector(".site-header");
  if (header) {
    var onScroll = function () { header.classList.toggle("is-scrolled", window.scrollY > 8); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.site-nav a[href^="#"], .footer-col a[href^="#"]'));
  var linkFor = {};
  navLinks.forEach(function (a) {
    var id = a.getAttribute("href").slice(1);
    if (!id) return;
    (linkFor[id] = linkFor[id] || []).push(a);
  });
  var spyTargets = Object.keys(linkFor).map(function (id) {
    return document.getElementById(id);
  }).filter(Boolean);

  if ("IntersectionObserver" in window && spyTargets.length) {
    var ratios = new Map();
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { ratios.set(en.target, en.isIntersecting ? en.intersectionRatio : 0); });
      var best = null;
      var bestRatio = 0;
      ratios.forEach(function (ratio, sec) { if (ratio > bestRatio) { bestRatio = ratio; best = sec; } });
      navLinks.forEach(function (a) { a.removeAttribute("aria-current"); });
      if (best && bestRatio > 0.1) {
        (linkFor[best.id] || []).forEach(function (a) { a.setAttribute("aria-current", "true"); });
      }
    }, { rootMargin: "-96px 0px -45% 0px", threshold: [0, 0.12, 0.35, 0.6, 1] });
    spyTargets.forEach(function (t) { spy.observe(t); });
  }
})();
