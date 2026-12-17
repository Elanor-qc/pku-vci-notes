/* 讲义阅读器：目录高亮、搜索、图片放大、数学渲染 */
(function () {
  'use strict';

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* ---------- KaTeX ---------- */
  function renderMath() {
    if (!window.renderMathInElement) return;
    window.renderMathInElement(document.body, {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '\\[', right: '\\]', display: true },
        { left: '$', right: '$', display: false },
        { left: '\\(', right: '\\)', display: false }
      ],
      throwOnError: false,
      strict: false,
      ignoredTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code']
    });
  }

  /* ---------- 侧栏 ---------- */
  function initSidebar() {
    var sidebar = $('.sidebar');
    var toggle = $('#sidebar-toggle');
    if (toggle && sidebar) {
      toggle.addEventListener('click', function () { sidebar.classList.toggle('open'); });
      document.addEventListener('click', function (e) {
        if (!sidebar.classList.contains('open')) return;
        if (sidebar.contains(e.target) || toggle.contains(e.target)) return;
        sidebar.classList.remove('open');
      });
    }
    // 展开当前页所在的章节
    var cur = $('.toc a.current');
    if (cur) {
      var d = cur.closest('details');
      while (d) { d.open = true; d = d.parentElement && d.parentElement.closest('details'); }
    }
  }

  /* ---------- 滚动高亮 ---------- */
  function initScrollSpy() {
    var links = $$('.toc a[href^="#"]');
    if (!links.length) return;
    var map = {};
    var targets = [];
    links.forEach(function (a) {
      var id = decodeURIComponent(a.getAttribute('href').slice(1));
      var el = document.getElementById(id);
      if (el) { map[id] = a; targets.push(el); }
    });
    if (!targets.length) return;

    var ticking = false;
    function update() {
      ticking = false;
      var best = null;
      var top = window.scrollY + 120;
      for (var i = 0; i < targets.length; i++) {
        if (targets[i].offsetTop <= top) best = targets[i];
        else break;
      }
      if (!best) best = targets[0];
      links.forEach(function (a) { a.classList.remove('current'); });
      var a = map[best.id];
      if (a) {
        a.classList.add('current');
        var d = a.closest('details');
        if (d && !d.open) d.open = true;
      }
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }

  /* ---------- 图片放大 ---------- */
  function initLightbox() {
    var box = document.createElement('div');
    box.className = 'lightbox';
    box.innerHTML = '<img alt="">';
    document.body.appendChild(box);
    var img = box.querySelector('img');
    box.addEventListener('click', function () { box.classList.remove('open'); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') box.classList.remove('open');
    });
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (t.tagName === 'IMG' && t.closest('figure')) {
        img.src = t.currentSrc || t.src;
        box.classList.add('open');
      }
    });
  }

  /* ---------- 全文搜索 ---------- */
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function initSearch() {
    var data = window.VCI_SEARCH || [];
    var panel = $('#search-panel');
    if (!panel) return;
    var root = document.body.getAttribute('data-root') || '.';
    var input = $('#search-input');
    var results = $('#search-results');
    var hint = $('#search-hint');

    function open() {
      panel.classList.add('open');
      input.value = '';
      results.innerHTML = '';
      hint.textContent = '输入关键词，支持中文与英文（例如：隐式欧拉、LIC、Fitts）';
      setTimeout(function () { input.focus(); }, 20);
    }
    function close() { panel.classList.remove('open'); }

    function run(q) {
      q = q.trim();
      if (q.length < 1) { results.innerHTML = ''; hint.textContent = '输入关键词…'; return; }
      var lower = q.toLowerCase();
      var hits = [];
      for (var i = 0; i < data.length; i++) {
        var d = data[i];
        var hay = d.text;
        var pos = hay.toLowerCase().indexOf(lower);
        if (pos < 0) continue;
        hits.push({ d: d, pos: pos, score: (d.title.toLowerCase().indexOf(lower) >= 0 ? 0 : 1) });
      }
      hits.sort(function (a, b) { return a.score - b.score || a.pos - b.pos; });
      hits = hits.slice(0, 60);
      if (!hits.length) { results.innerHTML = ''; hint.textContent = '没有找到「' + q + '」'; return; }
      hint.textContent = '找到 ' + hits.length + ' 处';
      results.innerHTML = hits.map(function (h) {
        var d = h.d;
        var start = Math.max(0, h.pos - 40);
        var snip = d.text.slice(start, h.pos + q.length + 60);
        var rel = h.pos - start;
        var html = esc(snip.slice(0, rel)) + '<mark>' + esc(snip.slice(rel, rel + q.length)) + '</mark>' + esc(snip.slice(rel + q.length));
        return '<a class="item" href="' + root + '/' + d.url + '">' +
          '<div class="where">' + esc(d.where) + '</div>' +
          '<div class="snippet">' + (start > 0 ? '…' : '') + html + '…</div></a>';
      }).join('');
    }

    input.addEventListener('input', function () { run(input.value); });
    panel.addEventListener('click', function (e) { if (e.target === panel) close(); });
    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open(); }
      if (e.key === 'Escape' && panel.classList.contains('open')) close();
    });
    var btn = $('#search-open');
    if (btn) btn.addEventListener('click', open);
    $$('[data-search-open]').forEach(function (b) { b.addEventListener('click', open); });
  }

  /* ---------- 启动 ---------- */
  document.addEventListener('DOMContentLoaded', function () {
    renderMath();
    initSidebar();
    initScrollSpy();
    initLightbox();
    initSearch();
  });
})();
