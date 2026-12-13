/* ==========================================================================
   기준노트 — ads.js
   3중 수익화: Google AdSense + 카카오 애드핏(Kakao AdFit) + 쿠팡 파트너스
   --------------------------------------------------------------------------
   * 여기 CONFIG 값만 채우면 사이트 전체 광고가 켜집니다. (HTML 수정 불필요)
   * 광고 슬롯은 CSS에서 높이(--ad-h)를 미리 예약하므로 CLS가 발생하지 않습니다.
   * 애드핏이 광고를 못 채우면(NO-AD) 같은 자리에 AdSense가 자동으로 채워집니다.
   ========================================================================== */
window.BLOG_AD_CONFIG = {
  enabled: true,

  /* 1) Google AdSense -------------------------------------------------- */
  adsense: {
    client: "",                 // 예: "ca-pub-1234567890123456"
    slots: {                    // 광고 단위(data-ad-slot) ID
      top: "",                  // 목록 상단
      inArticle: "",            // 본문 상단
      bottom: "",               // 본문 중간
      articleEnd: "",           // 글 하단
      list: "",                 // 홈/카테고리
      sidebar: ""
    }
  },

  /* 2) 카카오 애드핏 (Kakao AdFit) ------------------------------------- */
  adfit: {
    // 애드핏 콘솔 > 매체 관리 > 광고단위에서 발급된 DAN-xxxxxxx ID
    units: {
      top: "",                  // 권장 320x100 / PC 728x90
      inArticle: "",            // 권장 300x250
      bottom: "",               // 권장 300x250
      articleEnd: "",           // 권장 300x250 (글 하단)
      list: "",                 // 권장 320x100
      sidebar: ""               // 권장 160x600
    },
    sizes: {
      top: [320, 100],
      inArticle: [300, 250],
      bottom: [300, 250],
      articleEnd: [300, 250],
      list: [320, 100],
      sidebar: [160, 600]
    }
  },

  /* 3) 쿠팡 파트너스 --------------------------------------------------- */
  coupang: {
    enabled: true,
    // 제휴 링크는 글 front matter의 recommend[].url 에 넣는 방식을 권장합니다.
    // (build.py가 rel="sponsored nofollow" 와 대가성 문구를 자동으로 붙입니다.)
    partnersId: "",             // 예: "AF1234567" (링크 생성기 ID)
    widgetScript: "",           // 위젯 스크립트 URL을 쓰는 경우에만 입력
    disclosure: "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
  },

  /* 4) 동작 설정 ------------------------------------------------------- */
  options: {
    lazyMargin: "400px",        // 뷰포트 400px 전에 미리 로드
    collapseEmpty: false        // true면 채워지지 않은 슬롯을 숨김(레이아웃 이동 주의)
  }
};

(function () {
  "use strict";

  var CFG = window.BLOG_AD_CONFIG || {};
  var state = { adsenseLoaded: false, adsenseQueue: [], adfitLoaded: false, counter: 0 };

  function qsa(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function markFilled(box) {
    box.classList.add("is-filled");
    box.setAttribute("data-ad-state", "filled");
  }

  function markEmpty(box) {
    box.setAttribute("data-ad-state", "empty");
    if (CFG.options && CFG.options.collapseEmpty) box.style.display = "none";
  }

  /* ---------------------------------------------------------------- AdSense */
  function loadAdsense() {
    if (state.adsenseLoaded) return;
    state.adsenseLoaded = true;
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" +
      encodeURIComponent(CFG.adsense.client);
    s.crossOrigin = "anonymous";
    document.head.appendChild(s);
  }

  function fillAdsense(box, slotKey) {
    if (!CFG.adsense || !CFG.adsense.client) return false;
    var slot = (CFG.adsense.slots || {})[slotKey];
    if (!slot) return false;
    loadAdsense();
    box.innerHTML = "";
    var ins = document.createElement("ins");
    ins.className = "adsbygoogle";
    ins.style.display = "block";
    ins.style.width = "100%";
    ins.style.height = "100%";
    ins.setAttribute("data-ad-client", CFG.adsense.client);
    ins.setAttribute("data-ad-slot", slot);
    ins.setAttribute("data-ad-format", "auto");
    ins.setAttribute("data-full-width-responsive", "false");
    box.appendChild(ins);
    (window.adsbygoogle = window.adsbygoogle || []).push({});
    markFilled(box);
    return true;
  }

  /* ----------------------------------------------------------------- AdFit */
  function loadAdfit() {
    if (state.adfitLoaded) return;
    state.adfitLoaded = true;
    var s = document.createElement("script");
    s.async = true;
    s.type = "text/javascript";
    s.charset = "utf-8";
    s.src = "https://t1.kakaocdn.net/kas/static/ba.min.js";
    document.body.appendChild(s);
  }

  function fillAdfit(box, slotKey) {
    var units = (CFG.adfit && CFG.adfit.units) || {};
    var unit = units[slotKey];
    if (!unit) return false;
    var size = ((CFG.adfit.sizes || {})[slotKey]) || [320, 100];
    var cbName = "__adfitNoAd" + (++state.counter);

    // 애드핏 NO-AD 콜백 → AdSense 폴백
    window[cbName] = function () {
      if (!fillAdsense(box, slotKey)) markEmpty(box);
    };

    var ins = document.createElement("ins");
    ins.className = "kakao_ad_area";
    ins.style.display = "none";
    ins.style.width = "100%";
    ins.setAttribute("data-ad-unit", unit);
    ins.setAttribute("data-ad-width", String(size[0]));
    ins.setAttribute("data-ad-height", String(size[1]));
    ins.setAttribute("data-ad-onfail", cbName);
    box.innerHTML = "";
    box.appendChild(ins);
    loadAdfit();
    markFilled(box);
    return true;
  }

  /* ---------------------------------------------------------------- 슬롯 채우기 */
  function renderSlot(box) {
    if (box.getAttribute("data-ad-state") === "filled") return;
    var slotKey = box.getAttribute("data-slot") || "list";
    if (fillAdfit(box, slotKey)) return;
    if (fillAdsense(box, slotKey)) return;
    // 설정이 비어 있으면 예약된 자리만 유지 (레이아웃 흔들림 없음)
    markEmpty(box);
    box.setAttribute("data-ad-state", "unconfigured");
  }

  /* ---------------------------------------------------------------- 쿠팡 위젯 */
  function renderCoupang() {
    if (!CFG.coupang || !CFG.coupang.enabled || !CFG.coupang.widgetScript) return;
    qsa("[data-coupang-widget]").forEach(function (el) {
      if (el.getAttribute("data-loaded") === "1") return;
      el.setAttribute("data-loaded", "1");
      var s = document.createElement("script");
      s.src = CFG.coupang.widgetScript;
      s.async = true;
      el.appendChild(s);
    });
  }

  /* ---------------------------------------------------------------- 실행 */
  function init() {
    if (!CFG.enabled) return;
    var boxes = qsa(".ad-slot");
    if (!("IntersectionObserver" in window)) {
      boxes.forEach(renderSlot);
      renderCoupang();
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        renderSlot(e.target);
        io.unobserve(e.target);
      });
    }, { rootMargin: (CFG.options && CFG.options.lazyMargin) || "400px" });
    boxes.forEach(function (b) { io.observe(b); });
    renderCoupang();
  }

  window.BLOG_ADS = {
    config: CFG,
    refresh: function () { qsa(".ad-slot").forEach(renderSlot); },
    disclosure: function () { return (CFG.coupang || {}).disclosure || ""; }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
