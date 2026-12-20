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

  /* 정수 나눗셈의 원 단위 반올림(.5는 올림) — 부동소수 오차 없이 계산한다. */
  function roundDiv(n, d) {
    var q = Math.floor(n / d);
    if ((n - q * d) * 2 >= d) q += 1;
    return q;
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

    /* 2026 기초연금 = 선정기준액 − 소득인정액(하한 기준연금액 10%·부부 20%) */
    "basic-pension": function (root) {
      var keys = ["single", "singleFlag", "couple", "coupleFlag", "coupleTotal"];
      var s = val(root, "s");
      if (!isFinite(s)) return clear(root, keys);
      var LIMIT = 2470000, BASE = 349700;
      var single, sFlag;
      if (s > LIMIT) { single = 0; sFlag = "대상 아님"; }
      else {
        var d1 = LIMIT - s;
        if (d1 >= BASE) { single = BASE; sFlag = "전액"; }
        else if (d1 <= BASE * 0.1) { single = 34970; sFlag = "하한"; }
        else { single = r(d1); sFlag = "감액"; }
      }
      var CLIMIT = 3952000, EACH = 279760, TOTAL_CAP = EACH * 2;
      var total, cFlag;
      if (s > CLIMIT) { total = 0; cFlag = "대상 아님"; }
      else {
        var d2 = CLIMIT - s;
        if (d2 >= TOTAL_CAP) { total = TOTAL_CAP; cFlag = "전액"; }
        else if (d2 <= 69940) { total = 69940; cFlag = "하한"; }
        else { total = r(d2); cFlag = "감액"; }
      }
      var per = total > 0 ? r(total / 2) : 0;
      if (total > 0 && per < 34970) per = 34970;
      out(root, "single", won(single));
      out(root, "singleFlag", sFlag);
      out(root, "couple", won(per));
      out(root, "coupleFlag", cFlag);
      out(root, "coupleTotal", won(per * 2));
      var f1 = root.querySelector('[data-out="singleFlag"]');
      var f2 = root.querySelector('[data-out="coupleFlag"]');
      if (f1) f1.classList.toggle("is-no", sFlag === "대상 아님");
      if (f2) f2.classList.toggle("is-no", cFlag === "대상 아님");
    },

    /* 평균임금 = (3개월 급여 + (상여+연차수당)×3/12) ÷ 92, 퇴직금 = ×30×근속 */
    "severance-average": function (root) {
      var keys = ["day", "pay", "base", "diff"];
      var w = val(root, "wage"), b = val(root, "bonus"), l = val(root, "leave"), y = val(root, "years");
      if (!isFinite(w) || !isFinite(b) || !isFinite(l) || !isFinite(y)) return clear(root, keys);
      var day = (w * 3 + (b + l) * 3 / 12) / 92;
      out(root, "day", won(day));
      if (y < 1) {
        out(root, "pay", won(0));
        out(root, "base", won(0));
        out(root, "diff", won(0));
        return;
      }
      var pay = r(day * 30 * y);
      var base = r((w * 3 / 92) * 30 * y);
      out(root, "pay", won(pay));
      out(root, "base", won(base));
      out(root, "diff", won(pay - base));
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

    /* 2027 건강보험료 = 보수월액 × 3.595%(7.19% ÷ 2), 장기요양 = 건강보험료 × 13.90%(0.9994 ÷ 7.19) */
    "health-insurance-2027": function (root) {
      var keys = ["health", "ltc", "total2026", "total", "diff"];
      var wage = val(root, "wage");
      if (!isFinite(wage) || wage <= 0) return clear(root, keys);
      var health = r(wage * 0.03595);
      var ltc = roundDiv(health * 9994, 71900);
      var ltc26 = roundDiv(health * 9448, 71900);
      var total = health + ltc;
      var total26 = health + ltc26;
      out(root, "health", won(health));
      out(root, "ltc", won(ltc));
      out(root, "total2026", won(total26));
      out(root, "total", won(total));
      out(root, "diff", "+" + won(total - total26));
    },

    /* 월세 세액공제 = min(연간 월세, 한도) × 공제율 — 2026 한도 1,000만 vs 2027 한도 1,400만 */
    "rent-tax-credit": function (root) {
      var keys = ["cap2026", "credit2026", "cap2027", "credit2027", "diff"];
      var rent = val(root, "rent"), rate = val(root, "rate");
      if (!isFinite(rent) || !isFinite(rate) || rent < 0) return clear(root, keys);
      var cap26 = Math.min(rent, 10000000);
      var cap27 = Math.min(rent, 14000000);
      var credit26 = roundDiv(cap26 * rate, 100);
      var credit27 = roundDiv(cap27 * rate, 100);
      var diff = credit27 - credit26;
      out(root, "cap2026", won(cap26));
      out(root, "credit2026", won(credit26));
      out(root, "cap2027", won(cap27));
      out(root, "credit2027", won(credit27));
      out(root, "diff", (diff >= 0 ? "+" : "") + won(diff));
    },

    /* 국민연금 = 기준소득월액(천 원 미만 절사·상하한 410만~659만) × 2027년 5.0% / 2026년 4.75% */
    "national-pension-2027": function (root) {
      var keys = ["base", "employee2026", "employee", "diff", "total", "local"];
      var income = val(root, "income");
      if (!isFinite(income) || income < 0) return clear(root, keys);
      var base = Math.min(Math.max(Math.floor(income / 1000) * 1000, 410000), 6590000);
      var emp26 = roundDiv(base * 475, 10000);
      var emp27 = roundDiv(base * 5, 100);
      var total = emp27 * 2;
      var local = roundDiv(base * 10, 100);
      out(root, "base", won(base));
      out(root, "employee2026", won(emp26));
      out(root, "employee", won(emp27));
      out(root, "diff", "+" + won(emp27 - emp26));
      out(root, "total", won(total));
      out(root, "local", won(local));
    },

    /* 혼인세액공제 = 1인 min(종합소득산출세액, 50만 원) + 지방소득세 10% */
    "marriage-tax-credit": function (root) {
      var keys = ["mineCredit", "spouseCredit", "local", "total"];
      var mine = val(root, "mine"), spouse = val(root, "spouse");
      if (!isFinite(mine) || !isFinite(spouse) || mine < 0 || spouse < 0) return clear(root, keys);
      var mc = Math.min(500000, mine);
      var sc = Math.min(500000, spouse);
      var local = roundDiv(mc + sc, 10);
      out(root, "mineCredit", won(mc));
      out(root, "spouseCredit", won(sc));
      out(root, "local", won(local));
      out(root, "total", won(mc + sc + local));
    },

    /* 전세대출 보증기관 책임액 = 대출금 × 보증비율 — 2026년 비율과 2027년 1월 1일 비율 비교 */
    "jeonse-guarantee-ratio": function (root) {
      var keys = ["r26", "r27", "g26", "g27", "b26", "b27", "diff"];
      var loan = val(root, "loan"), kind = val(root, "type");
      if (!isFinite(loan) || !isFinite(kind) || loan < 0) return clear(root, keys);
      var table = { 1: [80, 70], 2: [90, 80], 3: [80, 80], 4: [90, 90] };
      var pair = table[Math.round(kind)] || [80, 70];
      var r26 = pair[0], r27 = pair[1];
      var g26 = roundDiv(loan * r26, 100);
      var g27 = roundDiv(loan * r27, 100);
      out(root, "r26", String(r26));
      out(root, "r27", String(r27));
      out(root, "g26", won(g26));
      out(root, "g27", won(g27));
      out(root, "b26", won(loan - g26));
      out(root, "b27", won(loan - g27));
      out(root, "diff", won(g27 - g26));
    },

    /* 유류세 인하 절감액 = 주유량 × 리터당 인하액(부가세 포함) — 휘발유 122·경유 145·부탄 51원 */
    "fuel-tax-cut": function (root) {
      var keys = ["before", "after", "rate", "cut", "save", "revert"];
      var fuel = val(root, "fuel"), liters = val(root, "liters");
      if (!isFinite(fuel) || !isFinite(liters) || liters < 0) return clear(root, keys);
      var table = { 1: [820, 698, 15], 2: [581, 436, 25], 3: [203, 152, 25] };
      var row = table[Math.round(fuel)] || [820, 698, 15];
      var before = row[0], after = row[1], rate = row[2];
      var cut = before - after;
      var save = Math.floor(liters) * cut;
      out(root, "before", won(before));
      out(root, "after", won(after));
      out(root, "rate", String(rate));
      out(root, "cut", won(cut));
      out(root, "save", won(save));
      out(root, "revert", "+" + won(save));
      out(root, "literslabel", num(liters));
    },

    /* 신용카드 등 소득공제 — 최저사용금액 25%, 공제율, 제10항 자녀 수 기본한도, 제11항 추가공제 */
    "card-income-deduction": function (root) {
      var keys = ["threshold", "kidlabel", "basecap", "raw", "extra", "total", "capflag"];
      var salary = val(root, "salary"), kids = val(root, "kids"), card = val(root, "card");
      var debit = val(root, "debit"), market = val(root, "market"), culture = val(root, "culture");
      if (!isFinite(salary) || !isFinite(kids) || !isFinite(card) || !isFinite(debit) ||
          !isFinite(market) || !isFinite(culture) || salary < 0 || card < 0 || debit < 0 || market < 0 || culture < 0) {
        return clear(root, keys);
      }
      var k = Math.round(kids);
      if (k < 0) k = 0;
      if (k > 2) k = 2;
      var over70 = salary > 70000000;
      var th = roundDiv(salary * 25, 100);
      if (over70) culture = 0;
      var totalUse = card + debit + market + culture;
      var baseCap = (over70 ? [2500000, 2750000, 3000000] : [3000000, 3500000, 4000000])[k];
      var extraCap = over70 ? 2000000 : 3000000;
      var raw = 0;
      if (totalUse > th) {
        var thDed;
        if (th <= card) {
          thDed = roundDiv(th * 15, 100);
        } else if (th <= card + debit + culture) {
          thDed = roundDiv(card * 15, 100) + roundDiv((th - card) * 30, 100);
        } else {
          thDed = roundDiv(card * 15, 100) + roundDiv((debit + culture) * 30, 100)
                + roundDiv((th - card - debit - culture) * 40, 100);
        }
        var gross = roundDiv(market * 40, 100) + roundDiv(culture * 30, 100)
                  + roundDiv(debit * 30, 100) + roundDiv(card * 15, 100);
        raw = Math.max(gross - thDed, 0);
      }
      var base = Math.min(raw, baseCap);
      var extra = 0;
      if (raw > baseCap) {
        var extraSrc = Math.min(roundDiv(market * 40, 100) + roundDiv(culture * 30, 100), extraCap);
        extra = Math.min(raw - baseCap, extraSrc);
      }
      out(root, "threshold", won(th));
      out(root, "kidlabel", k === 0 ? "없음" : (k === 1 ? "1명" : "2명 이상"));
      out(root, "basecap", won(baseCap));
      out(root, "raw", won(raw));
      out(root, "extra", won(extra));
      out(root, "total", won(base + extra));
      out(root, "capflag", raw < baseCap ? "한도 이내" : "한도 적용");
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
