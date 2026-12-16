/* 기준이음 — calc.js
   본문 계산 위젯(`:::` 대신 build.py 의 `:::calc <id>`)을 다시 계산한다.
   build.py 가 만든 초기값과 같은 식·같은 반올림(원 단위)을 쓴다. 한쪽을 고치면 다른 쪽도 고친다. */
(function () {
  "use strict";

  function toNum(v) {
    var n = parseFloat(String(v).replace(/[^0-9.\-]/g, ""));
    return isFinite(n) ? n : NaN;
  }

  function won(n) {
    return Math.round(n).toLocaleString("ko-KR") + "원";
  }

  function num(n) {
    var r = Math.round(n * 10) / 10;
    var v = Math.abs(r - Math.round(r)) < 0.05 ? Math.round(r) : r;
    return v.toLocaleString("ko-KR");
  }

  function val(root, k) {
    var el = root.querySelector('[data-k="' + k + '"]');
    if (!el) return NaN;
    if (String(el.value).trim() === "") return NaN;
    return toNum(el.value);
  }

  function out(root, k, text) {
    var el = root.querySelector('[data-out="' + k + '"]');
    if (el) el.textContent = text;
  }

  function clear(root, keys) {
    keys.forEach(function (k) { out(root, k, "—"); });
  }

  /* 원 단위 반올림(.5는 올림) — build.py 의 _r() 과 같은 규칙 */
  function r(x) {
    return Math.floor(x + 0.5);
  }

  function severanceTax(pay, years) {
    var ded;
    if (years <= 5) ded = 1000000 * years;
    else if (years <= 10) ded = 5000000 + 2000000 * (years - 5);
    else if (years <= 20) ded = 15000000 + 2500000 * (years - 10);
    else ded = 40000000 + 3000000 * (years - 20);
    ded = Math.min(ded, pay);
    var conv = (pay - ded) / years * 12;
    var convDed;
    if (conv <= 8000000) convDed = conv;
    else if (conv <= 70000000) convDed = 8000000 + (conv - 8000000) * 0.6;
    else if (conv <= 100000000) convDed = 45200000 + (conv - 70000000) * 0.55;
    else if (conv <= 300000000) convDed = 61700000 + (conv - 100000000) * 0.45;
    else convDed = 151700000 + (conv - 300000000) * 0.35;
    var base = Math.max(conv - convDed, 0);
    var brackets = [[14000000, 0.06, 0], [50000000, 0.15, 1260000], [88000000, 0.24, 5760000],
                    [150000000, 0.35, 15440000], [300000000, 0.38, 19940000],
                    [500000000, 0.40, 25940000], [1000000000, 0.42, 35940000]];
    var tax = Math.max(base * 0.45 - 65940000, 0);
    for (var i = 0; i < brackets.length; i++) {
      if (base <= brackets[i][0]) {
        tax = Math.max(base * brackets[i][1] - brackets[i][2], 0);
        break;
      }
    }
    var nat = tax / 12 * years;
    return r(nat) + r(nat * 0.1);
  }

  var RULES = {
    /* 월 통상임금 ÷ 209 × 8 = 1일 수당, × 남은 연차 일수 = 정산액 */
    "annual-leave": function (root) {
      var keys = ["hourly", "daily", "total"];
      var wage = val(root, "wage"), days = val(root, "days");
      if (!isFinite(wage) || !isFinite(days)) return clear(root, keys);
      var daily = wage * 8 / 209;
      out(root, "hourly", won(wage / 209));
      out(root, "daily", won(daily));
      out(root, "total", won(daily * days));
      out(root, "days", num(days));
    },

    /* 월정액 × 25% = 월 할인액, × 약정 개월 = 총 할인액 */
    "selective-25": function (root) {
      var keys = ["monthly", "total", "pay"];
      var fee = val(root, "fee"), term = val(root, "term");
      if (!isFinite(fee) || !isFinite(term) || term <= 0) return clear(root, keys);
      var disc = fee * 0.25;
      out(root, "monthly", won(disc));
      out(root, "total", won(disc * term));
      out(root, "pay", won(fee - disc));
      out(root, "termLabel", num(term) + "개월");
    },

    /* 1주 소정근로시간 ÷ 5(통상 근로자 1일) × 시급 = 주휴수당 */
    "weekly-holiday": function (root) {
      var keys = ["week", "pay", "month"];
      var hourly = val(root, "hourly"), hours = val(root, "hours"), days = val(root, "days");
      var flag = root.querySelector('[data-out="flag"]');
      if (!isFinite(hourly) || !isFinite(hours) || !isFinite(days)) {
        clear(root, keys);
        out(root, "flag", "—");
        if (flag) flag.classList.add("is-no");
        return;
      }
      var week = hours * days;
      var pay = week / 5 * hourly;
      var ok = week >= 15;
      out(root, "week", num(week) + "시간");
      out(root, "pay", won(pay));
      out(root, "month", won(pay * 4));
      out(root, "flag", ok ? "대상" : "미달");
      if (flag) flag.classList.toggle("is-no", !ok);
    },

    /* 3개월 임금총액 ÷ 92일 = 1일 평균임금, × 30일 × 재직일수/365 = 퇴직금 */
    "severance-pay": function (root) {
      var keys = ["day", "pay", "tax", "net"];
      var wage = val(root, "wage"), years = val(root, "years");
      if (!isFinite(wage) || !isFinite(years)) {
        clear(root, keys);
        out(root, "yearsLabel", "—");
        return;
      }
      var daily = wage * 3 / 92;
      out(root, "yearsLabel", num(years));
      out(root, "day", won(daily));
      if (years < 1) {
        out(root, "pay", won(0));
        out(root, "tax", won(0));
        out(root, "net", won(0));
        return;
      }
      var pay = r(daily * 30 * years);
      var tax = severanceTax(pay, Math.floor(years));
      out(root, "pay", won(pay));
      out(root, "tax", won(tax));
      out(root, "net", won(pay - tax));
    },

    /* 자동차세 2기분 = 연세액/2 − (연세액/2 × 5%)(차령−2), 지방교육세 30% */
    "car-tax-2nd": function (root) {
      var keys = ["year", "term", "edu", "total"];
      var cc = val(root, "cc"), age = val(root, "age");
      if (!isFinite(cc) || !isFinite(age) || cc <= 0) return clear(root, keys);
      var rate = cc <= 1000 ? 80 : (cc <= 1600 ? 140 : 200);
      var year = cc * rate;
      var n = Math.min(age, 12);
      var term = n < 3 ? year / 2 : year / 2 - (year / 2 * 0.05) * (n - 2);
      var termR = r(term);
      var edu = r(termR * 0.3);
      out(root, "year", won(year));
      out(root, "term", won(termR));
      out(root, "edu", won(edu));
      out(root, "total", won(termR + edu));
    },
  };

  function init(root) {
    var rule = RULES[root.getAttribute("data-calc")];
    if (!rule) return;
    var run = function () { rule(root); };
    root.addEventListener("input", run);
    root.addEventListener("change", run);
    run();
  }

  var widgets = document.querySelectorAll(".calc[data-calc]");
  Array.prototype.forEach.call(widgets, init);
})();
