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
        if (flag) { flag.textContent = "—"; flag.classList.add("is-no"); }
        return;
      }
      var week = hours * days;
      var pay = week / 5 * hourly;
      out(root, "week", num(week) + "시간");
      out(root, "pay", won(pay));
      out(root, "month", won(pay * 4));
      if (flag) {
        var ok = week >= 15;
        flag.textContent = ok ? "대상" : "미달";
        flag.classList.toggle("is-no", !ok);
      }
    }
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
