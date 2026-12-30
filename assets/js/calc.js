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

  /* 2026.2.27 개정 근로소득 간이세액표(소득세법 시행령 별표 2) 1인·자녀 0명 —
     비과세 제외 월급여 770천원~10,000천원. 770~1,500천원 5천원, 1,500~3,000천원 10천원,
     3,000~10,000천원 20천원 간격이고 '-'는 0원이다. build.py 의 TAX_TABLE_1 과 같은 값. */
  var NET_PAY_TAX_TABLE = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1040, 1110,
    1180, 1250, 1320, 1390, 1460, 1530, 1600, 1670, 1740, 1810, 1880, 1950, 2020, 2090, 2160, 2230, 2300, 2370, 2440, 2500,
    2570, 2640, 2710, 2780, 2850, 2920, 2990, 3060, 3130, 3200, 3270, 3340, 3410, 3480, 3550, 3620, 3700, 3810, 3910, 4010,
    4120, 4220, 4320, 4430, 4530, 4630, 4740, 4840, 4940, 5050, 5150, 5250, 5360, 5460, 5560, 5670, 5770, 5870, 5980, 6080,
    6180, 6290, 6390, 6490, 6600, 6700, 6800, 6910, 7010, 7110, 7210, 7320, 7420, 7520, 7630, 7730, 7830, 7940, 8040, 8140,
    8250, 8350, 8450, 8560, 8660, 8760, 8920, 9120, 9330, 9540, 9740, 9950, 10160, 10360, 10570, 10780, 10980, 11190, 11400, 11600,
    11810, 12020, 12220, 12430, 12640, 12840, 13050, 13260, 13460, 13670, 13880, 14080, 14290, 14500, 14700, 14910, 15110, 15320, 15530, 15730,
    15940, 16150, 16350, 16560, 16770, 16970, 17180, 17390, 17590, 17800, 18010, 18210, 18420, 18630, 18880, 19200, 19520, 19850, 20170, 20490,
    20810, 21130, 21450, 21770, 22090, 22420, 22740, 23060, 23380, 23700, 24020, 24340, 24660, 24990, 25310, 25630, 25950, 26270, 26590, 26910,
    27240, 27560, 27880, 28200, 28520, 28840, 29160, 29480, 29810, 30130, 30450, 30770, 31090, 31410, 31730, 32050, 32380, 32700, 33020, 33340,
    33660, 33980, 34300, 34630, 34950, 35270, 35600, 35940, 36280, 36630, 36970, 37310, 37650, 38000, 38340, 38830, 39690, 40540, 41400, 42260,
    43110, 43970, 44820, 45680, 46540, 47390, 48250, 49100, 49960, 50810, 51670, 52530, 53380, 54240, 55090, 55950, 56800, 57660, 58520, 59370,
    60230, 61080, 61940, 62790, 63650, 64510, 65360, 66220, 67070, 67930, 68780, 69640, 70500, 71350, 72210, 73060, 74350, 76060, 77770, 79480,
    81190, 82900, 84620, 86330, 88040, 89750, 91460, 93170, 95430, 97880, 100320, 102770, 105210, 107660, 110100, 112550, 114990, 117440, 119880, 122330,
    124770, 127220, 129660, 132110, 134550, 137000, 139440, 141890, 144330, 146780, 149220, 151670, 154110, 156560, 163920, 166590, 169260, 171930, 174600, 177270,
    179940, 182610, 185280, 187950, 190620, 193290, 195960, 198630, 201300, 203970, 206640, 209310, 211980, 214650, 217320, 219990, 222660, 225330, 228000, 230670,
    233340, 236010, 238680, 241350, 244020, 246690, 249360, 252030, 254700, 257370, 260040, 262840, 265650, 268450, 271260, 276560, 279370, 282170, 284980, 287780,
    290590, 293390, 296200, 299000, 301810, 304610, 307420, 310220, 313030, 315830, 318640, 321440, 324250, 327050, 329860, 332660, 335470, 338270, 341080, 343880,
    346690, 349490, 352300, 355100, 357910, 360710, 363520, 366320, 369130, 371930, 374740, 377540, 380350, 383150, 385960, 388760, 391570, 394370, 397180, 399980,
    402790, 405590, 408400, 411200, 414010, 416810, 419620, 422420, 425230, 428030, 430840, 433640, 436450, 439250, 442060, 444860, 447670, 450470, 470380, 475720,
    478690, 483220, 487760, 492300, 496830, 501370, 505900, 510440, 514980, 519510, 524050, 528580, 533120, 537660, 542190, 546730, 551260, 555800, 560340, 564870,
    569410, 573940, 578480, 583020, 587550, 592090, 596620, 601160, 605700, 610230, 614770, 619300, 623840, 628380, 632910, 637450, 641980, 646520, 651060, 655590,
    660130, 664660, 669200, 673740, 678270, 682810, 687340, 691880, 696420, 700950, 705490, 710020, 714560, 719100, 723630, 728170, 732700, 737240, 741780, 746310,
    750850, 755380, 759920, 764460, 768990, 773530, 778060, 782600, 787140, 791670, 796210, 800740, 805280, 809820, 814350, 818890, 823420, 827960, 832500, 837030,
    841570, 846100, 850640, 855180, 859710, 864250, 868780, 873320, 877860, 882390, 886930, 891460, 896000, 900540, 905070, 909610, 914140, 918680, 923220, 927750,
    932290, 936820, 941360, 945900, 950430, 954970, 959500, 964040, 968580, 973110, 977650, 982180, 986720, 991260, 995790, 1000330, 1004860, 1009400, 1013940, 1018470,
    1023010, 1027540, 1032080, 1036740, 1041420, 1046100, 1050780, 1055460, 1060140, 1064820, 1069500, 1074180, 1078860, 1083540, 1088220, 1092900, 1097580, 1102260, 1106940, 1111620,
    1116300, 1120980, 1125660, 1130340, 1135020, 1139700, 1144380, 1149060, 1153740, 1158420, 1163100, 1167780, 1172460, 1177140, 1181820, 1186500, 1191180, 1195860, 1200540, 1205220,
    1209900, 1214580, 1219260, 1223940, 1228620, 1233300, 1237980, 1244640, 1251470, 1258290, 1265120, 1271940, 1278770, 1285590, 1292420, 1299240, 1306070, 1312890, 1319720, 1326540,
    1333370, 1340190, 1347020, 1353840, 1360670, 1367490, 1374320, 1381140, 1387970, 1394790, 1401620, 1408440, 1415270, 1422090, 1428920, 1435740, 1442570, 1449390, 1456220, 1463040,
    1469870, 1476690, 1483520, 1490340, 1497170, 1503990
  ];

  function netPayTax(taxable) {
    if (taxable < 770000) return 0;
    var idx;
    if (taxable < 1500000) idx = Math.floor((taxable - 770000) / 5000);
    else if (taxable < 3000000) idx = 146 + Math.floor((taxable - 1500000) / 10000);
    else idx = 296 + Math.floor((taxable - 3000000) / 20000);
    if (idx >= NET_PAY_TAX_TABLE.length) idx = NET_PAY_TAX_TABLE.length - 1;
    return NET_PAY_TAX_TABLE[idx];
  }

  /* 2026.2.27 개정 간이세액표 공제대상가족 2명·3명 열 — 770천원~2,300천원, netPayTax() 와 같은 인덱스.
     build.py 의 TAX_TABLE_2·TAX_TABLE_3 과 같은 값. */
var TAX_FAMILY_2 = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1060, 1170, 1270, 1370, 1480, 1580,
    1680, 1790, 1890, 1990, 2100, 2200, 2300, 2410, 2510, 2610, 2710, 2820, 2920, 3020, 3130, 3230, 3330, 3440, 3540, 3640,
    3750, 3850, 3950, 4060, 4160, 4260, 4420, 4620, 4830, 5040, 5240, 5450, 5660, 5860, 6070, 6280, 6480, 6690, 6900, 7100,
    7310, 7520, 7720, 7930, 8140, 8340, 8550, 8760, 8960, 9170, 9380, 9580, 9790, 10000, 10200, 10410, 10610, 10820, 11030, 11230,
    11440, 11650, 11850, 12060, 12270, 12470, 12680, 12890, 13090, 13300, 13510, 13710, 13920, 14130, 14330, 14540, 14750, 14950, 15160, 15370,
    15570, 15780, 15990, 16190, 16400, 16600, 16810, 17020, 17220, 17430, 17640, 17840, 18050, 18260, 18460, 18670, 18950, 19270, 19590, 19910,
    20240, 20560, 20880, 21200, 21520, 21840, 22160,
]

var TAX_FAMILY_3 = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 1040, 1240, 1440, 1640, 1830, 2030, 2230, 2430, 2630, 2830, 3020, 3220,
    3420, 3620, 3820, 4020, 4220, 4410, 4610, 4810, 5010, 5210, 5410, 5600, 5800, 6000, 6200, 6400, 6600, 6800, 6990, 7190,
    7390, 7590, 7790, 7990, 8180, 8380, 8580, 8780, 8980, 9180, 9380, 9570, 9770, 9970, 10170, 10370, 10570, 10760, 10960, 11160,
    11360, 11560, 11760, 11960, 12150, 12350, 12550,
]

  function minWageTax(taxable, family) {
    if (taxable < 770000) return 0;
    var idx;
    if (taxable < 1500000) idx = Math.floor((taxable - 770000) / 5000);
    else if (taxable < 3000000) idx = 146 + Math.floor((taxable - 1500000) / 10000);
    else idx = 296 + Math.floor((taxable - 3000000) / 20000);
    var tbl = family === 1 ? NET_PAY_TAX_TABLE : (family === 2 ? TAX_FAMILY_2 : TAX_FAMILY_3);
    if (idx >= tbl.length) idx = tbl.length - 1;
    return tbl[idx];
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

  /* 주택용 전력(저압) 2026년 4분기 — 월 사용량(0.1kWh) → 청구액(원). build.py 의 _kepco_bill() 과 같다. */
  function kepcoBill(t) {
    if (t <= 0) return { base: 0, total: 0 };
    var base = t <= 2000 ? 910 : (t <= 4000 ? 1600 : 7300);
    var b1 = Math.min(t, 2000);
    var b2 = Math.max(0, Math.min(t, 4000) - 2000);
    var b3 = Math.max(0, Math.min(t, 10000) - 4000);
    var b4 = Math.max(0, t - 10000);
    var energy = Math.floor((b1 * 1200 + b2 * 2146 + b3 * 3073 + b4 * 7362) / 100);
    var climate = Math.floor(t * 9 / 10);
    var fuel = Math.floor(t * 5 / 10);
    var subtotal = base + energy + climate + fuel;
    var vat = Math.floor((subtotal * 10 + 50) / 100);
    var fund = Math.floor(subtotal * 27 / 10000) * 10;
    var total = Math.floor((subtotal + vat + fund) / 10) * 10;
    return { base: base, total: total };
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

    /* 2027 연봉 실수령액 — 국민연금 5.0%·건강보험 3.595%·장기요양 13.90%·고용보험 0.9% + 간이세액표 1인 (10원 미만 절사) */
    "net-pay-2027": function (root) {
      var keys = ["month", "taxable", "pension", "health", "ltc", "employ", "insurance",
                  "tax", "local", "net", "annualNet", "net20", "diff20"];
      var annual = val(root, "annual"), meal = val(root, "meal");
      if (!isFinite(annual) || !isFinite(meal) || annual <= 0) return clear(root, keys);
      if (annual > 120000000) annual = 120000000;
      if (meal < 0) meal = 0;
      var month = r(annual / 12);
      function calc(m) {
        var taxable = Math.max(month - m, 0);
        var base = Math.min(Math.max(Math.floor(taxable / 1000) * 1000, 410000), 6590000);
        var pension = Math.floor(base * 5 / 1000) * 10;
        var health = Math.floor(taxable * 3595 / 1000000) * 10;
        var ltc = Math.floor(health * 1390 / 100000) * 10;
        var employ = Math.floor(taxable * 9 / 10000) * 10;
        var insurance = pension + health + ltc + employ;
        var tax = netPayTax(taxable);
        var local = Math.floor(tax * 10 / 1000) * 10;
        var net = month - insurance - tax - local;
        return { taxable: taxable, pension: pension, health: health, ltc: ltc, employ: employ,
                 insurance: insurance, tax: tax, local: local, net: net };
      }
      // Math.min(Math.max(...)) 로 방어
      var a = calc(meal), b = calc(200000);
      out(root, "month", won(month));
      out(root, "taxable", won(a.taxable));
      out(root, "pension", won(a.pension));
      out(root, "health", won(a.health));
      out(root, "ltc", won(a.ltc));
      out(root, "employ", won(a.employ));
      out(root, "insurance", won(a.insurance));
      out(root, "tax", won(a.tax));
      out(root, "local", won(a.local));
      out(root, "net", won(a.net));
      out(root, "annualNet", won(a.net * 12));
      out(root, "net20", won(b.net));
      var d = b.net - a.net;
      out(root, "diff20", (d > 0 ? "+" : "") + won(d));
    },

    /* 전기장판 전기세 — 주택용(저압) 누진 1~3단계 + 기후환경 9.0 + 연료비조정 +5.0 + 부가세 10% + 기금 2.7% */
    "electric-mat-bill": function (root) {
      var keys = ["add", "total", "rate", "basefee", "extra"];
      var w = val(root, "watts"), h = val(root, "hours"), base = val(root, "basekwh");
      if (!isFinite(w) || !isFinite(h) || !isFinite(base) || w < 0 || h < 0 || base < 0) return clear(root, keys);
      if (w > 10000) w = 10000;
      if (h > 24) h = 24;
      if (base > 5000) base = 5000;
      var addT = r(w * h * 30 / 100);
      var baseT = r(base * 10);
      var totalT = baseT + addT;
      var a = kepcoBill(baseT), b = kepcoBill(totalT);
      var rateT = totalT <= 2000 ? 1340 : (totalT <= 4000 ? 2286 : 3213);
      var rate = Math.floor((rateT * 11297 + 50000) / 100000);
      out(root, "add", num(addT / 10) + " kWh");
      out(root, "total", num(totalT / 10) + " kWh");
      out(root, "rate", won(rate));
      out(root, "basefee", a.base === 0 ? "0원 → " + won(b.base)
        : (a.base === b.base ? won(a.base) + " 유지" : won(a.base) + " → " + won(b.base)));
      var extra = b.total - a.total;
      out(root, "extra", (extra > 0 ? "+" : "") + won(extra));
    },

    /* 헬스장 중도해지 환불 — 소비자 귀책: 총 계약금액 − 이용일수 비례 − 10% 위약금 */
    "gym-refund": function (root) {
      var keys = ["stage", "usedamt", "penalty", "refund", "pre", "pct"];
      var contract = val(root, "contract"), totalD = val(root, "total"), usedD = val(root, "used");
      if (!isFinite(contract) || !isFinite(totalD) || !isFinite(usedD) ||
          contract <= 0 || totalD <= 0 || usedD < 0) return clear(root, keys);
      if (contract > 100000000) contract = 100000000;
      if (totalD > 3660) totalD = 3660;
      var total = Math.round(totalD);
      var used = Math.round(usedD);
      if (used > total) used = total;
      var penalty = roundDiv(contract * 10, 100);
      var usedAmt = used <= 0 ? 0 : (used >= total ? Math.round(contract) : roundDiv(contract * used, total));
      var refund = Math.max(Math.round(contract) - usedAmt - penalty, 0);
      var pre = Math.max(Math.round(contract) - penalty, 0);
      var pct = roundDiv(refund * 1000, Math.round(contract)) / 10;
      out(root, "stage", used <= 0 ? "개시 전 해지" : (used >= total ? "계약 기간 경과" : "개시 후 해지"));
      out(root, "usedamt", won(usedAmt));
      out(root, "penalty", won(penalty));
      out(root, "refund", won(refund));
      out(root, "pre", won(pre));
      out(root, "pct", num(pct) + "%");
    },

    /* 연금저축·IRP 세액공제 — 소득세법 제59조의3: 연금저축 600만·합산 900만 원 한도, 15%·12% + 지방소득세 10% */
    "pension-tax-credit": function (root) {
      var keys = ["eligible", "rate", "credit", "local", "total", "excluded"];
      var pension = val(root, "pension"), irp = val(root, "irp"), kind = val(root, "kind"), income = val(root, "income");
      if (!isFinite(pension) || !isFinite(irp) || !isFinite(kind) || !isFinite(income) ||
          pension < 0 || irp < 0 || income < 0) return clear(root, keys);
      if (pension > 100000000) pension = 100000000;
      if (irp > 100000000) irp = 100000000;
      if (income > 1000000000) income = 1000000000;
      pension = r(pension);
      irp = r(irp);
      income = r(income);
      var threshold = Math.round(kind) === 2 ? 45000000 : 55000000;
      var eligible = Math.min(Math.min(pension, 6000000) + irp, 9000000);
      var rate = income <= threshold ? 15 : 12;
      var credit = roundDiv(eligible * rate, 100);
      var local = roundDiv(credit, 10);
      out(root, "eligible", won(eligible));
      out(root, "rate", rate + "%");
      out(root, "credit", won(credit));
      out(root, "local", won(local));
      out(root, "total", won(credit + local));
      out(root, "excluded", won(Math.max(pension + irp - eligible, 0)));
    },

    /* 2027년 실업급여 — 하한 최저임금×시간×80%, 상한 113,500×60%(현행) / 최저임금×8×1.374×60%(개정안·안) */
    "unemployment-2027": function (root) {
      var keys = ["minwage", "lower", "upper", "range", "draftcap", "days", "lowtotal", "maxtotal"];
      var when = val(root, "when"), hours = val(root, "hours"), tenure = val(root, "tenure"), age = val(root, "age");
      if (!isFinite(when) || !isFinite(hours) || !isFinite(tenure) || !isFinite(age)) return clear(root, keys);
      var year = Math.round(when) === 2027 ? 2027 : 2026;
      hours = Math.round(hours);
      if (hours < 1) hours = 1;
      if (hours > 8) hours = 8;
      var minwage = year === 2027 ? 10700 : 10320;
      var lower = roundDiv(minwage * hours * 80, 100);
      var upper = roundDiv(113500 * 60, 100);
      var draftBase = Math.floor(minwage * 8 * 1374 / 1000);
      var draftUpper = Math.floor(draftBase * 60 / 100);
      var idxMap = { 0: 0, 1: 1, 3: 2, 5: 3, 10: 4 };
      var idx = idxMap[Math.round(tenure)];
      if (idx === undefined) idx = 1;
      var daysRow = Math.round(age) === 1 ? [120, 180, 210, 240, 270] : [120, 150, 180, 210, 240];
      var days = daysRow[idx];
      var gap = lower - upper;
      var gapTxt = gap > 0 ? " (하한보다 " + won(gap) + " 낮음)" : (gap < 0 ? " (하한보다 " + won(-gap) + " 높음)" : " (하한과 같음)");
      var rng = lower >= upper ? won(lower) + " (하한만 적용)" : won(lower) + " ~ " + won(upper);
      var draftTxt = year === 2027 ? won(draftUpper) + " (안·공포 전)" : "적용 대상 아님(경과조치)";
      var maxDay = year === 2027 ? draftUpper : upper;
      out(root, "minwage", won(minwage));
      out(root, "lower", won(lower));
      out(root, "upper", won(upper) + gapTxt);
      out(root, "range", rng);
      out(root, "draftcap", draftTxt);
      out(root, "days", days + "일");
      out(root, "lowtotal", won(lower * days));
      out(root, "maxtotal", year === 2027 ? won(maxDay * days) + " (안)" : won(maxDay * days));
    },

    /* 2027년 자동차세 연납 — 지방세법 제128조 제3항·시행령 제125조 제6항: 이자율 5%, 1·3월 일수/365, 6월 제2기분×5%, 9월 제2기분×92/184 */
    "car-tax-prepay": function (root) {
      var keys = ["scope", "annual", "base", "rate", "discount", "paytax", "edu", "total", "saving", "flag"];
      var whenV = val(root, "when"), kindV = val(root, "kind"), ccV = val(root, "cc"), ageV = val(root, "age");
      if (!isFinite(whenV) || !isFinite(kindV)) return clear(root, keys);
      var when = Math.round(whenV), kind = Math.round(kindV);
      if (kind !== 1) {
        if (!isFinite(ccV) || ccV < 0) return clear(root, keys);
        if (ccV > 10000) ccV = 10000;
      } else {
        ccV = 0;
      }
      if (!isFinite(ageV) || ageV < 0) return clear(root, keys);
      if (ageV > 50) ageV = 50;
      var cc = Math.round(ccV), ageI = Math.round(ageV), a, annual;
      if (kind === 1) {
        a = 100000;
        annual = 100000;
      } else {
        var rate = cc <= 1000 ? 80 : (cc <= 1600 ? 140 : 200);
        a = cc * rate;
        var n = Math.min(ageI, 12);
        annual = n < 3 ? a : roundDiv(a * (100 - 5 * (n - 2)), 100);
      }
      var each = roundDiv(annual, 2);
      var base, discount, scope, rateTxt;
      if (when === 1) {
        base = annual; discount = roundDiv(annual * 334 * 5, 36500);
        scope = "연세액 전체(1년 치)"; rateTxt = "약 4.575% (334/365일 × 5%)";
      } else if (when === 3) {
        base = annual; discount = roundDiv(annual * 275 * 5, 36500);
        scope = "연세액 전체(1년 치)"; rateTxt = "약 3.767% (275/365일 × 5%)";
      } else if (when === 6) {
        base = each; discount = roundDiv(each * 5, 100);
        scope = "제2기분(하반기)만 · 제1기분은 6월 정기분"; rateTxt = "제2기분의 5% (연세액의 약 2.5%)";
      } else {
        base = each; discount = roundDiv(each * 92 * 5, 18400);
        scope = "제2기분(하반기)만 · 제1기분은 6월 정기분"; rateTxt = "제2기분의 1.25% (92/184일 × 5%)";
      }
      var paytax = base - discount;
      var edu = roundDiv(paytax * 30, 100);
      var total = paytax + edu;
      var baseline = base + roundDiv(base * 30, 100);
      var flag;
      if (kind === 1 || annual <= 100000) {
        flag = (when === 6 || when === 9) ? "6·9월 연납 대상 아님" : "10만 원 이하 차량";
      } else {
        flag = "표준세율 기준";
      }
      out(root, "scope", scope);
      out(root, "annual", won(annual));
      out(root, "base", won(base));
      out(root, "rate", rateTxt);
      out(root, "discount", won(discount));
      out(root, "paytax", won(paytax));
      out(root, "edu", won(edu));
      out(root, "total", won(total));
      out(root, "saving", won(baseline - total));
      out(root, "flag", flag);
    },

    /* 2027년 최저임금 월급 실수령 — 주 소정근로시간(15~40)·공제대상 가족 수(1~3).
       build.py _min_wage_2027_calc 와 같은 식·같은 끝수 처리(10원 미만 절사). */
    "min-wage-2027": function (root) {
      var keys = ["holiday", "monthHours", "holidayPay", "gross", "pension", "health", "ltc", "employ",
                  "insurance", "tax", "local", "net"];
      var hV = val(root, "hours"), fV = val(root, "family");
      if (!isFinite(hV) || !isFinite(fV)) return clear(root, keys);
      var hours = Math.round(hV), family = Math.round(fV);
      if (hours < 15 || hours > 40 || family < 1 || family > 3) return clear(root, keys);
      var monthHours = Math.floor((146 * hours + 14) / 28);
      var gross = monthHours * 10700;
      var noHolidayHours = Math.floor((730 * hours + 84) / 168);
      var holidayPay = gross - noHolidayHours * 10700;
      var base = Math.min(Math.max(Math.floor(gross / 1000) * 1000, 410000), 6590000);
      var pension = Math.floor(base * 5 / 1000) * 10;
      var health = Math.floor(gross * 3595 / 1000000) * 10;
      var ltc = Math.floor(health * 1390 / 100000) * 10;
      var employ = Math.floor(gross * 9 / 10000) * 10;
      var insurance = pension + health + ltc + employ;
      var tax = minWageTax(gross, family);
      var local = Math.floor(tax * 10 / 1000) * 10;
      var net = gross - insurance - tax - local;
      out(root, "holiday", num(hours / 5) + "시간");
      out(root, "monthHours", monthHours + "시간");
      out(root, "holidayPay", won(holidayPay));
      out(root, "gross", won(gross));
      out(root, "pension", won(pension));
      out(root, "health", won(health));
      out(root, "ltc", won(ltc));
      out(root, "employ", won(employ));
      out(root, "insurance", won(insurance));
      out(root, "tax", won(tax));
      out(root, "local", won(local));
      out(root, "net", won(net));
    },

    /* 2027년 근로장려금 — 조세특례제한법 제100조의5 제1항 법정 산식(2026년 소득분 vs 2027년 소득분).
       build.py _eitc_amount()·_eitc_2027_calc() 와 같은 식·같은 끝수 처리(원 단위 반올림). */
    "eitc-2027": function (root) {
      var keys = ["limit2026", "before2026", "est2026", "flag2026",
                  "limit2027", "before2027", "est2027", "flag2027", "diff"];
      var fV = val(root, "family"), iV = val(root, "income"), pV = val(root, "prop");
      if (!isFinite(fV) || !isFinite(iV) || !isFinite(pV) || iV < 0) return clear(root, keys);
      var family = Math.round(fV), prop = Math.round(pV);
      if (family < 0 || family > 2 || prop < 0 || prop > 2) return clear(root, keys);
      var income = Math.round(Math.min(iV, 200000000));

      function amount(year) {
        var limits = year === 2027 ? [26000000, 37000000, 52000000] : [22000000, 32000000, 44000000];
        var caps = year === 2027 ? [1800000, 3100000, 3600000] : [1650000, 2850000, 3300000];
        var flat = year === 2027
          ? [[4000000, 9000000], [7000000, 14000000], [8000000, 18000000]]
          : [[4000000, 9000000], [7000000, 14000000], [8000000, 17000000]];
        var limit = limits[family], cap = caps[family], lo = flat[family][0], hi = flat[family][1];
        if (income >= limit) return [0, "대상 아님"];
        if (income < lo) return [roundDiv(income * cap, lo), "점증"];
        if (income < hi) return [cap, "최대"];
        return [roundDiv(cap * (limit - income), limit - hi), "점감"];
      }

      function one(year) {
        var res = amount(year);
        var amt = res[0], stage = res[1], finalAmt, flag;
        if (prop === 2) { finalAmt = 0; flag = "대상 아님(재산 2.4억 이상)"; }
        else if (amt === 0) { finalAmt = 0; flag = "대상 아님(소득기준 초과)"; }
        else if (prop === 1) { finalAmt = roundDiv(amt, 2); flag = "재산 50% 감액"; }
        else { finalAmt = amt; flag = stage; }
        var limit = year === 2027 ? [26000000, 37000000, 52000000] : [22000000, 32000000, 44000000];
        return { limit: limit[family], before: amt, est: finalAmt, flag: flag };
      }

      var a = one(2026), b = one(2027);
      var d = b.est - a.est;
      out(root, "limit2026", num(a.limit / 10000) + "만 원 미만");
      out(root, "before2026", won(a.before));
      out(root, "est2026", won(a.est));
      out(root, "flag2026", a.flag);
      out(root, "limit2027", num(b.limit / 10000) + "만 원 미만");
      out(root, "before2027", won(b.before));
      out(root, "est2027", won(b.est));
      out(root, "flag2027", b.flag);
      out(root, "diff", (d >= 0 ? "+" : "-") + won(Math.abs(d)));
    },

    /* 수습·알바 4대보험 가입 판정 — 1개월 소정근로시간·근무 기간(0: 1개월 미만, 1: 1~3개월 미만, 2: 3개월 이상).
       build.py _four_ins_calc() 와 같은 기준(월 60시간·1개월·3개월). */
    "four-insurance": function (root) {
      var keys = ["weekly", "pension", "health", "employ", "industrial", "summary"];
      var hV = val(root, "hours"), pV = val(root, "period");
      if (!isFinite(hV) || !isFinite(pV) || hV < 0) return clear(root, keys);
      var hours = Math.round(Math.min(hV, 744)), period = Math.round(pV);
      if (period < 0 || period > 2) return clear(root, keys);
      var full = hours >= 60, oneMonth = period >= 1, threeMonths = period >= 2;
      var pension, health, employ;
      if (full) {
        pension = oneMonth ? "가입 대상" : "제외(1개월 미만)";
        health = oneMonth ? "가입 대상" : "제외(1개월 미만)";
        employ = "가입 대상";
      } else {
        pension = "제외(월 60시간 미만)";
        health = "제외(월 60시간 미만)";
        employ = threeMonths ? "가입 대상(3개월 이상)" : "제외(월 60시간 미만)";
      }
      var industrial = "가입 대상(1일·1시간부터)";
      var n = (pension.indexOf("가입") === 0 ? 1 : 0) + (health.indexOf("가입") === 0 ? 1 : 0)
              + (employ.indexOf("가입") === 0 ? 1 : 0);
      var summary;
      if (n === 3) summary = "3대 보험 모두 가입 대상";
      else if (n === 1 && full) summary = "고용보험만 가입(1개월 미만)";
      else if (n === 1) summary = "고용보험만 가입(3개월 이상)";
      else summary = "3대 보험 제외·산재만";
      var w = Math.round(hours / 4.345 * 10) / 10;
      var wTxt = Math.abs(w - Math.round(w)) < 0.05
        ? Math.round(w).toLocaleString("ko-KR") : w.toFixed(1);
      out(root, "weekly", "주 약 " + wTxt + "시간");
      out(root, "pension", pension);
      out(root, "health", health);
      out(root, "employ", employ);
      out(root, "industrial", industrial);
      out(root, "summary", summary);
    },

    /* 카톡 사진 묶어보내기·용량 — 사진 수·1장 평균 용량(MB)·1회 한도(300/1024MB).
       build.py _kakao_photo_calc() 와 같은 기준(120개·30장 묶음·20MB 파일·300MB/1GB). */
    "kakao-photo-send": function (root) {
      var keys = ["total", "allowed", "bundles", "limit", "summary"];
      var cV = val(root, "count"), sV = val(root, "size"), pV = val(root, "plan");
      if (!isFinite(cV) || !isFinite(sV) || !isFinite(pV) || cV < 1 || sV <= 0) return clear(root, keys);
      var count = Math.min(Math.round(cV), 9999);
      var size = Math.min(sV, 500);
      var plan = pV >= 1024 ? 1024 : 300;
      var total = count * size;
      var selectRounds = Math.ceil(count / 120 - 1e-9);
      var volumeRounds = total > 0 ? Math.ceil(total / plan - 1e-9) : 1;
      var sends = Math.max(selectRounds, volumeRounds);
      var allowed = count <= 120 ? "1회 선택 가능(120개 이내)" : selectRounds + "회 나눠 선택(120개 한도)";
      var bundles = size >= 20 ? "개별 파일 " + count + "개(20MB 이상)"
                               : Math.ceil(count / 30 - 1e-9) + "묶음(30장씩)";
      var limit = plan === 300 ? "300MB" : "1,024MB(톡클라우드 1GB)";
      var summary = sends === 1 ? "1회 전송 가능" : sends + "회 나눠 전송";
      out(root, "total", num(total) + "MB");
      out(root, "allowed", allowed);
      out(root, "bundles", bundles);
      out(root, "limit", limit);
      out(root, "summary", summary);
    },

    /* 프리랜서 인적용역 원천징수 — 지급액(원)·업종 구분(2: 일반 인적용역 2%, 3: 3% 유지 업종).
       build.py _freelancer_withholding_calc() 와 같은 식·같은 반올림(원 단위, .5는 올림). */
    "freelancer-withholding": function (root) {
      var keys = ["rate", "tax", "local", "total", "net", "saved"];
      var aV = val(root, "amount"), kV = val(root, "kind");
      if (!isFinite(aV) || !isFinite(kV) || aV <= 0) return clear(root, keys);
      var amount = Math.min(Math.round(aV), 100000000);
      var ratePct = Math.round(kV) === 3 ? 3 : 2;
      var tax = r(amount * ratePct / 100);
      var local = r(tax * 10 / 100);
      var total = tax + local;
      var net = amount - total;
      var oldTax = r(amount * 3 / 100);
      var oldLocal = r(oldTax * 10 / 100);
      var saved = oldTax + oldLocal - total;
      out(root, "rate", ratePct === 2 ? "2.2% (소득세 2% + 지방소득세 0.2%)" : "3.3% (3% 유지 업종)");
      out(root, "tax", won(tax));
      out(root, "local", won(local));
      out(root, "total", won(total));
      out(root, "net", won(net));
      out(root, "saved", saved > 0 ? "+" + won(saved) : "0원");
    },
    "durunuri-pension": function (root) {
      var keys = ["eligible", "total", "side", "support", "worker", "old_worker", "diff"];
      var aV = val(root, "amount");
      if (!isFinite(aV) || aV <= 0) return clear(root, keys);
      var amount = Math.min(Math.round(aV), 10000000);
      var eligible = amount < 2700000;
      var side = r(amount * 5 / 100);
      var total = side * 2;
      var each = eligible ? Math.min(r(amount * 5 / 100 * 60 / 100), 69000) : 0;
      var support = each * 2;
      var worker = side - each;
      var oldSide = r(amount * 4.75 / 100);
      var oldEach = eligible ? Math.min(r(amount * 4.75 / 100 * 80 / 100), 87400) : 0;
      var oldWorker = oldSide - oldEach;
      var diff = worker - oldWorker;
      out(root, "eligible", eligible ? "지원 대상(월 보수 270만 원 미만)" : "보수 기준 초과(270만 원 이상, 지원 대상 아님)");
      out(root, "total", won(total));
      out(root, "side", won(side));
      out(root, "support", won(support));
      out(root, "worker", won(worker));
      out(root, "old_worker", won(oldWorker));
      out(root, "diff", diff > 0 ? "+" + won(diff) : "0원");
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
