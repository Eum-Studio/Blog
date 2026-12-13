/* 기준노트 — search.js : search-index.json 기반 클라이언트 검색 */
(function () {
  "use strict";

  var input = document.getElementById("q");
  var list = document.getElementById("results");
  var count = document.getElementById("count");
  var empty = document.getElementById("empty");
  var data = [];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function highlight(text, terms) {
    var out = esc(text);
    terms.forEach(function (t) {
      if (!t) return;
      var re = new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi");
      out = out.replace(re, '<mark class="hit">$1</mark>');
    });
    return out;
  }

  function score(item, terms) {
    var title = item.t.toLowerCase();
    var desc = (item.d || "").toLowerCase();
    var keys = (item.k || "").toLowerCase();
    var s = 0;
    terms.forEach(function (t) {
      if (!t) return;
      if (title.indexOf(t) >= 0) s += 12;
      if (keys.indexOf(t) >= 0) s += 6;
      if (desc.indexOf(t) >= 0) s += 4;
      if (item.c.toLowerCase().indexOf(t) >= 0) s += 3;
    });
    return s;
  }

  function run() {
    var q = (input.value || "").trim().toLowerCase();
    var terms = q.split(/\s+/).filter(Boolean);
    list.innerHTML = "";
    if (!terms.length) {
      count.textContent = "";
      empty.hidden = false;
      empty.textContent = "검색어를 입력하면 결과가 나옵니다.";
      return;
    }
    var hits = data
      .map(function (it) { return { it: it, s: score(it, terms) }; })
      .filter(function (x) { return x.s > 0; })
      .sort(function (a, b) { return b.s - a.s; });

    count.textContent = hits.length + "건";
    empty.hidden = hits.length > 0;
    empty.textContent = "‘" + q + "’에 해당하는 글이 없습니다. 다른 단어로 찾아보세요.";

    hits.slice(0, 30).forEach(function (h) {
      var it = h.it;
      var li = document.createElement("li");
      li.innerHTML =
        '<a href="' + it.u + '">' +
        '<span class="sr-cat">' + esc(it.c) + "</span>" +
        '<span class="sr-title">' + highlight(it.t, terms) + "</span>" +
        '<span class="sr-desc">' + highlight(it.d || "", terms) + "</span>" +
        "</a>";
      list.appendChild(li);
    });
  }

  fetch("search-index.json")
    .then(function (r) { return r.json(); })
    .then(function (json) {
      data = json;
      var params = new URLSearchParams(location.search);
      var initial = params.get("q");
      if (initial) input.value = initial;
      run();
      input.addEventListener("input", run);
    })
    .catch(function () {
      empty.hidden = false;
      empty.textContent = "검색 색인을 불러오지 못했습니다. 홈에서 카테고리로 찾아보세요.";
    });
})();
