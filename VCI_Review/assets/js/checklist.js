/* 知识清单：勾选状态、筛选、进度统计、导入导出 */
(function () {
  'use strict';

  var KP = window.VCI_KP || [];
  var CHAPTERS = window.VCI_CHAPTERS || [];
  var STORE_KEY = 'vci-review-progress-v1';
  var FILTERS_KEY = 'vci-review-filters-v1';

  var state = { done: {} };
  var filters = {
    q: '',
    levels: { S: true, A: true, B: true, C: true },
    mastery: '',
    undoneOnly: false
  };

  /* ---------- 存储（localStorage + window.name 兜底） ---------- */
  function readStore() {
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) { /* file:// 下可能被禁用 */ }
    try {
      if (window.name && window.name.indexOf('VCI-PROGRESS:') === 0) {
        return JSON.parse(window.name.slice('VCI-PROGRESS:'.length));
      }
    } catch (e) { /* ignore */ }
    return null;
  }

  function writeStore() {
    var payload = { v: 1, updated: new Date().toISOString(), done: state.done };
    var s = JSON.stringify(payload);
    try { window.localStorage.setItem(STORE_KEY, s); } catch (e) { /* ignore */ }
    try { window.name = 'VCI-PROGRESS:' + s; } catch (e) { /* ignore */ }
  }

  function readFilters() {
    try {
      var raw = window.localStorage.getItem(FILTERS_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) { /* ignore */ }
    return null;
  }
  function writeFilters() {
    try { window.localStorage.setItem(FILTERS_KEY, JSON.stringify(filters)); } catch (e) { /* ignore */ }
  }

  /* ---------- 工具 ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* ---------- 渲染 ---------- */
  var root = $('#ck-root');

  function chapterById(cid) {
    for (var i = 0; i < CHAPTERS.length; i++) if (CHAPTERS[i].id === cid) return CHAPTERS[i];
    return null;
  }

  function matches(kp) {
    if (filters.q) {
      var q = filters.q.toLowerCase();
      var hay = (kp.name + ' ' + kp.core + ' ' + (kp.topic || '') + ' ' + (kp.possible_exam || '') +
        ' ' + (kp.teacher_note || '') + ' ' + (kp.id || '')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    if (!filters.levels[kp.level]) return false;
    if (filters.mastery && (kp.mastery || []).indexOf(filters.mastery) < 0) return false;
    if (filters.undoneOnly && state.done[kp.id]) return false;
    return true;
  }

  function render() {
    var html = '';
    var visibleTotal = 0;
    CHAPTERS.forEach(function (ch) {
      var items = KP.filter(function (k) { return k.chapter === ch.id && matches(k); });
      if (!items.length) return;
      visibleTotal += items.length;
      var doneCount = items.filter(function (k) { return state.done[k.id]; }).length;
      var pct = Math.round(doneCount / items.length * 100);
      html += '<details class="ck-chapter" data-ch="' + esc(ch.id) + '" open>' +
        '<summary><span>' + esc(ch.num + ' ' + ch.title) + '</span>' +
        '<span class="ch-prog">' + doneCount + '/' + items.length +
        '<span class="ck-bar"><i style="width:' + pct + '%"></i></span></span></summary>';

      var lastTopic = null;
      items.forEach(function (kp) {
        if (kp.topic && kp.topic !== lastTopic) {
          lastTopic = kp.topic;
          html += '<div class="ck-topic">' + esc(kp.topic) + '</div>';
        }
        var done = !!state.done[kp.id];
        var ppt = (kp.ppt || []).map(function (p) {
          return esc(p.file) + ' p.' + esc(p.pages);
        }).join('；');
        var tr = (kp.transcript || []).map(function (t) {
          return esc(t.file) + (t.loc ? ' @' + esc(t.loc) : '');
        }).join('；');
        html += '<div class="ck-item' + (done ? ' done' : '') + '" data-id="' + esc(kp.id) + '">' +
          '<input type="checkbox" id="cb-' + esc(kp.id) + '"' + (done ? ' checked' : '') + '>' +
          '<label class="title" for="cb-' + esc(kp.id) + '">' +
          '<span class="name">' + esc(kp.name) + '</span>' +
          '<span class="badge badge-' + esc(kp.level) + '">' + esc(kp.level) + '</span>' +
          '<span class="tag">' + esc((kp.mastery || []).join('、')) + '</span>' +
          '</label>' +
          '<div class="meta">' +
          (kp.core ? '<span class="row core">' + esc(kp.core) + '</span>' : '') +
          (ppt ? '<span class="row"><span class="k">课件：</span>' + ppt + '</span>' : '') +
          (tr ? '<span class="row"><span class="k">讲稿：</span>' + tr + '</span>' : '') +
          (kp.teacher_note ? '<span class="row"><span class="k">教师强调：</span>' + esc(kp.teacher_note) + '</span>' : '') +
          '<span class="row"><span class="k">考查：</span>' + esc(kp.exam_record || '未提供往年试卷') +
          (kp.possible_exam ? '；' + esc(kp.possible_exam) : '') + '</span>' +
          '<span class="row"><a class="goto" href="' + esc(ch.file) + '#' + esc(kp.anchor || kp.id) + '">→ 查看讲义</a></span>' +
          '</div></div>';
      });
      html += '</details>';
    });
    if (!visibleTotal) html = '<p class="ck-summary">没有符合当前筛选条件的知识点。</p>';
    root.innerHTML = html;
    updateProgress();
    bindItems();
  }

  function bindItems() {
    $$('.ck-item input[type="checkbox"]', root).forEach(function (cb) {
      cb.addEventListener('change', function () {
        var id = cb.closest('.ck-item').getAttribute('data-id');
        if (cb.checked) state.done[id] = true; else delete state.done[id];
        cb.closest('.ck-item').classList.toggle('done', cb.checked);
        writeStore();
        updateProgress();
        if (filters.undoneOnly) render();
      });
    });
  }

  /* ---------- 进度统计 ---------- */
  function updateProgress() {
    var total = KP.length;
    var done = KP.filter(function (k) { return state.done[k.id]; }).length;
    var pct = total ? Math.round(done / total * 100) : 0;
    var bar = $('#ck-total-bar');
    if (bar) bar.style.width = pct + '%';

    function setText(id, v) { var el = $(id); if (el) el.textContent = v; }
    setText('#ck-total-text', done + ' / ' + total + '（' + pct + '%）');

    ['S', 'A'].forEach(function (lv) {
      var sub = KP.filter(function (k) { return k.level === lv; });
      var d = sub.filter(function (k) { return state.done[k.id]; }).length;
      setText('#ck-lv-' + lv, d + ' / ' + sub.length);
      var b = $('#ck-lv-' + lv + '-bar');
      if (b) b.style.width = (sub.length ? Math.round(d / sub.length * 100) : 0) + '%';
    });

    // 各章节进度（按全部知识点统计，不受筛选影响）
    CHAPTERS.forEach(function (ch) {
      var sub = KP.filter(function (k) { return k.chapter === ch.id; });
      var d = sub.filter(function (k) { return state.done[k.id]; }).length;
      setText('#ck-ch-' + ch.id, d + ' / ' + sub.length);
      var b = $('#ck-ch-' + ch.id + '-bar');
      if (b) b.style.width = (sub.length ? Math.round(d / sub.length * 100) : 0) + '%';
    });

    // 列表里每个章节标题上的计数只在 render() 时算过，勾选后要跟着刷新
    $$('.ck-chapter', root).forEach(function (el) {
      var cid = el.getAttribute('data-ch');
      var items = KP.filter(function (k) { return k.chapter === cid && matches(k); });
      var p = el.querySelector('.ch-prog');
      if (!p || !items.length) return;
      var d = items.filter(function (k) { return state.done[k.id]; }).length;
      p.firstChild.nodeValue = d + '/' + items.length;
      var bar = p.querySelector('.ck-bar i');
      if (bar) bar.style.width = Math.round(d / items.length * 100) + '%';
    });
  }

  /* ---------- 筛选控件 ---------- */
  function initFilters() {
    var saved = readFilters();
    if (saved) {
      filters.q = saved.q || '';
      filters.mastery = saved.mastery || '';
      filters.undoneOnly = !!saved.undoneOnly;
      if (saved.levels) filters.levels = saved.levels;
    }
    var q = $('#ck-q');
    if (q) { q.value = filters.q; q.addEventListener('input', function () { filters.q = q.value; writeFilters(); render(); }); }

    $$('[data-level]').forEach(function (cb) {
      var lv = cb.getAttribute('data-level');
      cb.checked = !!filters.levels[lv];
      cb.addEventListener('change', function () {
        filters.levels[lv] = cb.checked; writeFilters(); render();
      });
    });

    var ms = $('#ck-mastery');
    if (ms) {
      ms.value = filters.mastery;
      ms.addEventListener('change', function () { filters.mastery = ms.value; writeFilters(); render(); });
    }

    var un = $('#ck-undone');
    if (un) {
      un.checked = filters.undoneOnly;
      un.addEventListener('change', function () { filters.undoneOnly = un.checked; writeFilters(); render(); });
    }

    var expand = $('#ck-expand');
    if (expand) expand.addEventListener('click', function () {
      var open = expand.getAttribute('data-state') !== 'open';
      $$('.ck-chapter', root).forEach(function (d) { d.open = open; });
      expand.setAttribute('data-state', open ? 'open' : 'closed');
      expand.textContent = open ? '全部折叠' : '全部展开';
    });

    var reset = $('#ck-reset');
    if (reset) reset.addEventListener('click', function () {
      filters.q = '';
      filters.mastery = '';
      filters.undoneOnly = false;
      filters.levels = { S: true, A: true, B: true, C: true };
      writeFilters();
      if (q) q.value = '';
      if (ms) ms.value = '';
      if (un) un.checked = false;
      $$('[data-level]').forEach(function (cb) { cb.checked = true; });
      render();
    });
  }

  /* ---------- 导入导出 ---------- */
  function download(name, text) {
    var blob = new Blob([text], { type: 'application/json;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 100);
  }

  function initIO() {
    var exp = $('#ck-export');
    if (exp) exp.addEventListener('click', function () {
      download('vci-progress-' + new Date().toISOString().slice(0, 10) + '.json',
        JSON.stringify({ v: 1, updated: new Date().toISOString(), done: state.done }, null, 1));
    });

    var imp = $('#ck-import');
    var file = $('#ck-file');
    if (imp && file) {
      imp.addEventListener('click', function () { file.click(); });
      file.addEventListener('change', function () {
        var f = file.files[0];
        if (!f) return;
        var r = new FileReader();
        r.onload = function () {
          try {
            var obj = JSON.parse(r.result);
            var done = obj.done || obj;
            if (typeof done !== 'object') throw new Error('格式不对');
            state.done = {};
            var ids = {};
            KP.forEach(function (k) { ids[k.id] = true; });
            var n = 0;
            Object.keys(done).forEach(function (k) { if (done[k] && ids[k]) { state.done[k] = true; n++; } });
            writeStore();
            render();
            alert('已导入 ' + n + ' 个已完成知识点。');
          } catch (e) {
            alert('导入失败：' + e.message);
          }
          file.value = '';
        };
        r.readAsText(f);
      });
    }

    var clear = $('#ck-clear');
    if (clear) clear.addEventListener('click', function () {
      if (!confirm('确定清空全部勾选记录？此操作不可撤销。')) return;
      state.done = {};
      writeStore();
      render();
    });
  }

  /* ---------- 启动 ---------- */
  var saved = readStore();
  if (saved && saved.done) state.done = saved.done;

  // 丢弃已不存在的 ID
  (function prune() {
    var ids = {};
    KP.forEach(function (k) { ids[k.id] = true; });
    Object.keys(state.done).forEach(function (k) { if (!ids[k]) delete state.done[k]; });
  })();

  initFilters();
  initIO();
  render();
  window.addEventListener('beforeunload', writeStore);
})();
