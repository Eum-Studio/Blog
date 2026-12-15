/* 기준노트 — site.js : 테마 전환 + 목차 하이라이트 */
(function () {
  "use strict";

  var KEY = "gijun.theme.v1";
  var root = document.documentElement;
  var btn = document.getElementById("themeBtn");

  function systemTheme() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function readSaved() {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  }

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    if (!btn) return;
    btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
    btn.setAttribute("aria-label", theme === "dark" ? "라이트 모드로 전환" : "다크 모드로 전환");
    btn.innerHTML = theme === "dark"
      ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"></circle><path d="M12 2.6v2.2M12 19.2v2.2M4.7 4.7l1.6 1.6M17.7 17.7l1.6 1.6M2.6 12h2.2M19.2 12h2.2M4.7 19.3l1.6-1.6M17.7 6.3l1.6-1.6"></path></svg>'
      : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.8 13.2A8.6 8.6 0 1 1 10.8 3.2a6.8 6.8 0 0 0 10 10Z"></path></svg>';
  }

  var theme = readSaved() || systemTheme();
  apply(theme);

  if (btn) {
    btn.addEventListener("click", function () {
      theme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      apply(theme);
      try { localStorage.setItem(KEY, theme); } catch (e) { /* 저장 실패는 무시 */ }
    });
  }

  /* 목차 현재 위치 표시 */
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc a[href^='#']"));
  if (tocLinks.length && "IntersectionObserver" in window) {
    var map = {};
    tocLinks.forEach(function (a) {
      var id = a.getAttribute("href").slice(1);
      var target = document.getElementById(id);
      if (target) map[id] = a;
    });
    var current = null;
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var a = map[e.target.id];
        if (!a || a === current) return;
        if (current) current.removeAttribute("aria-current");
        a.setAttribute("aria-current", "true");
        a.style.borderLeftColor = "";
        current = a;
      });
    }, { rootMargin: "-120px 0px -70% 0px", threshold: 0 });
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) spy.observe(el);
    });
  }

  /* 홈 최신 글 카테고리 필터 */
  var filterWrap = document.querySelector(".filters");
  var list = document.getElementById("postList");
  if (filterWrap && list) {
    var rows = Array.prototype.slice.call(list.querySelectorAll(".post-row"));
    var emptyEl = document.getElementById("filterEmpty");
    filterWrap.addEventListener("click", function (e) {
      var btn = e.target.closest ? e.target.closest(".filter") : null;
      if (!btn) return;
      var f = btn.getAttribute("data-filter");
      Array.prototype.forEach.call(filterWrap.querySelectorAll(".filter"), function (x) {
        var on = x === btn;
        x.classList.toggle("is-active", on);
        x.setAttribute("aria-pressed", on ? "true" : "false");
      });
      var shown = 0;
      rows.forEach(function (r) {
        var ok = f === "all" || r.getAttribute("data-cat") === f;
        r.hidden = !ok;
        if (ok) shown++;
      });
      if (emptyEl) emptyEl.hidden = shown > 0;
    });
  }

  /* 스크롤하면 헤더를 얇게: 폰에서는 카테고리 줄을 접어 본문 자리를 넓힌다 */
  var siteHeader = document.querySelector(".site-header");
  if (siteHeader) {
    var onScroll = function () {
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      siteHeader.classList.toggle("is-scrolled", y > 64);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* 검색 페이지가 아니어도 헤더 검색으로 바로 이동할 수 있게 */
  var heroForm = document.querySelector(".hero-search");
  if (heroForm) {
    heroForm.addEventListener("submit", function () {
      var input = heroForm.querySelector("input[name='q']");
      if (input && !input.value.trim()) {
        input.value = "";
      }
    });
  }
})();
