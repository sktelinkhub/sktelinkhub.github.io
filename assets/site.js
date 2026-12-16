/* AI Link 공통 스크립트 (scripts/build.py 가 모든 페이지 <head>에 defer 로 넣는다)
 * - 오늘 날짜·상단 바 최신 호(data/meta/site.json)
 * - 헤더 검색 미리보기, 검색 페이지, 분야 페이지 유형 필터
 * - 지난 호 보기: index.html?date=YYYY-MM-DD (data/YYYY-MM-DD.json 을 읽어 그린다)
 * - Global Business Trend 호 넘기기·?date=, 목록 검색·필터·정렬·페이지 나눔
 * - 기사: 공유, 카카오톡, 유용해요, 조회 기록, 관련·최신 소식
 * - 북마크(스크랩)와 읽음 표시: 브라우저 localStorage (서버 저장 없음)
 */
(function () {
  'use strict';
  var me = document.currentScript || document.querySelector('script[src*="assets/site.js"]');
  var ROOT = me ? me.src.replace(/assets\/site\.js.*$/, '') : '/';
  var WD = '일월화수목금토';
  function $(s, el) { return (el || document).querySelector(s); }
  function $$(s, el) { return [].slice.call((el || document).querySelectorAll(s)); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function lsGet(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  function kdate(iso) { var p = iso.split('-').map(Number), dt = new Date(Date.UTC(p[0], p[1] - 1, p[2])); return p[0] + '년 ' + p[1] + '월 ' + p[2] + '일 (' + WD[dt.getUTCDay()] + ')'; }
  function md(s) { var m = String(s).match(/(\d+)[\/.-](\d+)$/); return m ? (+m[1]) + '/' + (+m[2]) : s; }
  /* 기사 주소: articles/YYYY/MM/<id>.html (id 는 YYYY-MM-DD-로 시작) */
  function ap(id) { id = String(id); return 'articles/' + id.slice(0, 4) + '/' + id.slice(5, 7) + '/' + id + '.html'; }
  function param(n) { try { return new URLSearchParams(location.search).get(n); } catch (e) { return null; } }

  var confP = null, idxP = null;
  function conf() { return confP || (confP = fetch(ROOT + 'data/meta/site.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).catch(function () { return {}; })); }
  function index() { return idxP || (idxP = fetch(ROOT + 'search-index.json').then(function (r) { return r.json(); }).catch(function () { return []; })); }
  function hay(x) { return [x.t, x.s, x.y, x.r, x.m, x.p].join(' ').toLowerCase(); }

  /* ---------- 읽음 표시 ---------- */
  var READ_K = 'ailink:read', BM_K = 'ailink:bm';
  function readSet() { var a = lsGet(READ_K, []); var o = {}; a.forEach(function (i) { o[i] = 1; }); return o; }
  function markRead(root) {
    var R = readSet();
    $$('a[href*="articles/"]', root).forEach(function (a) {
      if (a.protocol.indexOf('http') !== 0 || a.host !== location.host || a.closest('.drop,.share') || a.matches('.hero-main,.pcard,.ncard,.monthly')) return;  // 큰 카드는 읽음 표시 제외
      var m = a.pathname.match(/\/articles\/(?:\d{4}\/\d{2}\/)?([\w-]+)\.html$/);  // 새 경로·옛 경로 모두
      if (m && R[m[1]]) a.classList.add('is-read');
    });
  }
  function addRead(id) { var a = lsGet(READ_K, []); if (a.indexOf(id) < 0) { a.push(id); if (a.length > 3000) a = a.slice(-3000); lsSet(READ_K, a); } }

  /* ---------- 상단 바 ---------- */
  function topbar() {
    var td = $('#today');
    if (td) { try { var p = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', year: 'numeric', month: 'numeric', day: 'numeric', weekday: 'short' }).formatToParts(new Date()); var g = function (t) { return (p.find(function (x) { return x.type === t; }) || {}).value || ''; }; td.textContent = g('year') + '년 ' + g('month') + '월 ' + g('day') + '일 (' + g('weekday') + ')'; } catch (e) { } }
    conf().then(function (c) {
      var L = c.latest, el = $('.top .latest');
      if (L && el) el.innerHTML = '· 최신 <a class="u" href="' + ROOT + 'index.html">제' + esc(L.issue) + '호</a> ' + md(L.date) + ' 발행';
    });
    bmCount();
  }
  function bmCount() { var n = lsGet(BM_K, []).length, el = $('.top .bm-n'); if (el) el.textContent = n ? n : ''; }

  /* ---------- 헤더 검색 미리보기 ---------- */
  function headerSearch() {
    var f = $('form.search'); if (!f) return;
    var q = f.querySelector('input'), dr = f.querySelector('.drop');
    function run() {
      var v = q.value.trim().toLowerCase(); if (!v) { dr.classList.remove('on'); return; }
      index().then(function (d) {
        var h = d.filter(function (x) { return hay(x).indexOf(v) > -1; }).slice(0, 8);
        dr.innerHTML = h.length ? h.map(function (x) { return '<a href="' + ROOT + esc(ap(x.id)) + '">' + esc(x.t) + '<small>' + esc(x.s) + (x.y ? ' · ' + esc(x.y) : '') + ' · ' + esc(x.d) + '</small></a>'; }).join('') + '<a href="' + ROOT + 'search.html?q=' + encodeURIComponent(q.value.trim()) + '"><small>전체 결과 보기 →</small></a>' : '<p>검색 결과가 없습니다</p>';
        dr.classList.add('on');
      });
    }
    q.addEventListener('input', run);
    document.addEventListener('click', function (e) { if (!f.contains(e.target)) dr.classList.remove('on'); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') dr.classList.remove('on'); });
  }

  /* ---------- 검색 페이지 ---------- */
  function searchPage() {
    var f = $('[data-searchpage]'); if (!f) return;
    var q = $('#sq'), ss = $('#ss'), st = $('#st'), out = $('#out'), cnt = $('#cnt'), D = [];
    q.value = param('q') || '';
    function run() {
      var v = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      var h = D.filter(function (x) { var t = hay(x); return v.every(function (w) { return t.indexOf(w) > -1; }) && (!ss.value || x.s === ss.value) && (!st.value || x.y === st.value); });
      cnt.textContent = h.length + '건';
      out.innerHTML = h.map(function (x) { return '<li><span class="d">' + esc(x.d) + '</span><div><span class="kick s">' + esc(x.s) + (x.y ? ' · ' + esc(x.y) : '') + (x.r ? ' · ' + esc(x.r) : '') + '</span><h3><a class="t" href="' + ROOT + esc(ap(x.id)) + '">' + esc(x.t) + '</a></h3>' + (x.m ? '<p>' + esc(x.m) + '</p>' : '') + '</div></li>'; }).join('') || '<li><span></span><p class="empty-msg">검색 결과가 없습니다</p></li>';
      markRead(out);
    }
    index().then(function (j) { D = j; run(); }).catch(function () { cnt.textContent = '검색 데이터를 불러오지 못했습니다'; });
    [q, ss, st].forEach(function (e) { e.addEventListener('input', run); });
  }

  /* ---------- 분야 페이지 유형 필터 ---------- */
  function typeFilter() {
    /* 분야 페이지: 유형 필터 + 페이지 나눔(5/10/20개씩, ‹ 번호 ›) */
    var w = $('[data-seclist]'); if (!w) return;
    var b = $$('[data-typefilter] button', w), li = $$('#lst>li', w), sel = $('select', w), pager = $('.bz-pager', w);
    var f = '', page = 1, size = 10;
    try { var v = localStorage.getItem('secSize'); if (v) size = +v; } catch (e) { }
    if (sel) sel.value = String(size);
    function btn(label, p, dis, cur, aria) {
      var x = document.createElement('button'); x.type = 'button'; x.textContent = label;
      if (aria) x.setAttribute('aria-label', aria); if (dis) x.disabled = true; if (cur) { x.className = 'on'; x.setAttribute('aria-current', 'page'); }
      x.onclick = function () { page = p; draw(); w.scrollIntoView({ block: 'start', behavior: 'smooth' }); }; pager.appendChild(x);
    }
    function draw() {
      var h = li.filter(function (l) { return !f || l.dataset.type === f; });
      var pages = Math.max(1, Math.ceil(h.length / size)); if (page > pages) page = pages;
      li.forEach(function (l) { l.hidden = true; }); h.slice((page - 1) * size, page * size).forEach(function (l) { l.hidden = false; });
      pager.innerHTML = ''; if (pages < 2) return;
      btn('‹', page - 1, page === 1, false, '이전 페이지');
      var a = Math.max(1, page - 2), z = Math.min(pages, a + 4); a = Math.max(1, z - 4);
      for (var i = a; i <= z; i++) btn(String(i), i, false, i === page);
      btn('›', page + 1, page === pages, false, '다음 페이지');
    }
    b.forEach(function (x) { x.addEventListener('click', function () { b.forEach(function (y) { y.setAttribute('aria-pressed', y === x); }); f = x.dataset.f; page = 1; draw(); }); });
    if (sel) sel.addEventListener('change', function () { size = +sel.value; page = 1; try { localStorage.setItem('secSize', sel.value); } catch (e) { } draw(); });
    draw();
  }

  /* ---------- 지난 호 보기 (index.html?date=) ---------- */
  function tagline(a) { return [a.sec, a.type, a.region].filter(Boolean).join(' · '); }
  function nvParts(v) { return String(v).match(/[0-9][0-9.,]*|[^0-9]+/g) || []; }
  function nvSize(v) { var w = 0; nvParts(v).forEach(function (t) { if (/^[0-9]/.test(t)) { for (var i = 0; i < t.length; i++) w += ',.'.indexOf(t[i]) > -1 ? 0.3 : 0.62; } else { for (var j = 0; j < t.length; j++) { var c = t.charCodeAt(j); w += 0.5 * (c > 0x2E80 ? 1 : (t[j] === ' ' ? 0.3 : 0.6)); } } }); return w <= 5.4 ? '' : (w <= 7 ? ' m' : ' s'); }
  function nvHtml(v) { return nvParts(v).map(function (t) { return /^[0-9]/.test(t) ? esc(t) : '<small class="unit">' + esc(t) + '</small>'; }).join(''); }
  var SECTORS = [['ICT/통신', 'ict'], ['미디어', 'media'], ['AI/빅데이터', 'ai-data'], ['모빌리티', 'mobility'], ['로봇', 'robot'], ['헬스케어', 'health'], ['소비재', 'consumer'], ['금융', 'finance'], ['제조·에너지', 'industry'], ['공공·정책', 'policy']];
  function renderIssue(d) {
    var R = ROOT, P = (d.picks || []).map(function (p, i) { return { id: d.date + '-p' + (i + 1), n: i + 1, p: p }; });
    var O = (d.others || []).map(function (o, j) { return { id: d.date + '-' + (j + 1 < 10 ? '0' : '') + (j + 1), o: o }; });
    var picks = '';
    if (P.length) {
      var a = P[0].p;
      picks = '<div class="hero"><a class="hero-main" id="pick-1" href="' + R + esc(ap(P[0].id)) + '"><span class="kick"><span class="num big1">1</span>' + esc(a.sec) + ' · ' + esc(a.type) + '</span><h2 class="t">' + esc(a.title).replace(/…/g, '…<wbr>') + '</h2><ul class="pts">' + (a.points || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul><p class="why"><b>왜 중요한가</b>' + esc(a.why) + '</p><span class="meta">' + esc(a.region) + ' · ' + md(a.date) + ' · 출처 ' + (a.sources || []).length + '건</span></a>';
      picks += '<ol class="side">' + P.slice(1).map(function (x) { var a = x.p; return '<li><a id="pick-' + x.n + '" href="' + R + esc(ap(x.id)) + '"><span class="num">' + x.n + '</span><span><span class="kick">' + esc(a.sec) + ' · ' + esc(a.type) + '</span><strong class="t">' + esc(a.title) + '</strong><span class="meta">' + esc(a.region) + ' · ' + md(a.date) + '</span></span></a></li>'; }).join('') + '</ol></div>';
    }
    var ids = {}; P.forEach(function (x) { ids['p' + x.n] = x.id; }); O.forEach(function (x) { ids[x.id.slice(-2)] = x.id; });
    var nums = (d.numbers || []).filter(function (nb) { return ids[nb.ref]; }).map(function (nb) { return '<a class="ncard" href="' + R + esc(ap(ids[nb.ref])) + '"><strong class="nv' + nvSize(nb.value) + '">' + nvHtml(nb.value) + '</strong><span class="nl">' + esc(nb.label) + '</span><span class="ns">' + esc(nb.source || '') + ' · <span class="u">관련 기사 →</span></span></a>'; }).join('');
    if (nums) picks += '<div class="label"><h2>숫자로 보는 오늘</h2></div><div class="ngrid">' + nums + '</div>';
    var secs = '<div class="grid lgrid">' + SECTORS.map(function (s) {
      var its = O.filter(function (x) { return x.o.sec === s[0]; });
      return '<section class="sec-card" id="sec-' + s[1] + '"><header><a href="' + R + 'sectors/' + s[1] + '.html">' + esc(s[0]) + '</a><span>' + its.length + '건</span></header><ul>' + (its.map(function (x) { return '<li class="lc"><a href="' + R + esc(ap(x.id)) + '"><span class="t">' + esc(x.o.title) + '</span><small>' + esc(x.o.summary) + '</small></a></li>'; }).join('') || '<li class="empty">해당 기간 주요 소식 없음</li>') + '</ul></section>';
    }).join('') + '</div>';
    return { picks: picks, secs: secs };
  }
  function pastIssue() {
    var w = $('#issue'); if (!w) return;
    var want = param('date'), latest = w.dataset.date, ban = $('.iss-past', w);
    if (!want || want === latest) return;
    function banner(html) { ban.innerHTML = html; ban.hidden = false; }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(want)) { banner('<p>날짜 형식이 올바르지 않아 최신 호를 보여드립니다.</p>'); return; }
    Promise.all([fetch(ROOT + 'data/' + want + '.json').then(function (r) { if (!r.ok) throw r.status; return r.json(); }), conf()]).then(function (res) {
      var d = res[0], c = res[1], r = renderIssue(d), list = c.issues || [], k = -1;
      list.forEach(function (x, i) { if (x[0] === d.date) k = i; });
      var prv = k > 0 ? list[k - 1] : null, nxt = k > -1 && k < list.length - 1 ? list[k + 1] : null;
      $('.iss-picks', w).innerHTML = r.picks; $('.iss-secs', w).innerHTML = r.secs;
      $('.iss-meta', w).textContent = '제' + d.issue + '호 · ' + kdate(d.date) + ' · 수집 범위 ' + (d.range || '');
      var bz = $('.iss-biz', w); if (bz) bz.hidden = true;
      $('#picks h2', w).textContent = "Today's Pick";
      banner('<span class="kick s">지난 호</span><strong>제' + esc(d.issue) + '호 · ' + esc(kdate(d.date)) + '</strong>' +
        '<span class="iss-nav">' + (prv ? '<a href="?date=' + prv[0] + '">‹ 제' + prv[1] + '호</a>' : '') + (nxt && nxt[0] !== latest ? '<a href="?date=' + nxt[0] + '">제' + nxt[1] + '호 ›</a>' : '') +
        '<a class="u" href="' + ROOT + 'index.html">최신 호 보기 ›</a></span>');
      document.title = '제' + d.issue + '호 · AI Link';
      markRead(w);
      if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
    }).catch(function () {
      banner('<p>' + esc(want.replace(/-/g, '.')) + '에 발행된 Daily Letter가 없어 최신 호를 보여드립니다. <a class="u" href="' + ROOT + 'letters.html">지난 호 목록 ›</a></p>');
    });
  }

  /* ---------- Global Business Trend: 호 넘기기 + ?date= ---------- */
  function bizIssues() {
    $$('[data-issues]').forEach(function (w) {
      var ps = $$('.bz-ipane', w), i = ps.length - 1, pv = $('[data-go="-1"]', w), nx = $('[data-go="1"]', w), dp = $('.bz-dpick', w), msg = $('.bz-dmsg', w);
      if (!ps.length) return;
      function show(push) {
        ps.forEach(function (p, j) { p.hidden = j !== i; }); var p = ps[i];
        $('.bz-ititle h2', w).textContent = p.getAttribute('data-title');
        $('.bz-ititle>span', w).textContent = '수집 범위 ' + p.getAttribute('data-range');
        dp.value = p.getAttribute('data-date'); pv.disabled = i === 0; nx.disabled = i === ps.length - 1;
        if (push) try { history.replaceState(null, '', i === ps.length - 1 ? location.pathname : '?date=' + p.getAttribute('data-date')); } catch (e) { }
      }
      function go(v, push) {
        var j = -1; for (var k = ps.length - 1; k >= 0; k--) { if (ps[k].getAttribute('data-date') <= v) { j = k; break; } }
        if (j < 0) j = 0; var hit = ps[j].getAttribute('data-date') === v; i = j; show(push);
        msg.hidden = hit; if (!hit) msg.textContent = v.replace(/-/g, '.') + '에는 발행된 호가 없어 ' + (ps[j].getAttribute('data-date') < v ? '가장 가까운 이전 호' : '첫 호') + '를 보여드립니다.';
      }
      pv.onclick = function () { if (i > 0) { i--; msg.hidden = true; show(true); } };
      nx.onclick = function () { if (i < ps.length - 1) { i++; msg.hidden = true; show(true); } };
      $('.bz-date', w).onclick = function () { try { dp.showPicker(); } catch (e) { dp.focus(); dp.click(); } };
      dp.addEventListener('change', function () { if (dp.value) go(dp.value, true); });
      var want = param('date');
      if (want && /^\d{4}-\d{2}-\d{2}$/.test(want)) go(want, false); else show(false);
    });
  }

  /* ---------- Global Business Trend 목록: 검색·필터·정렬·페이지 ---------- */
  function bizLists() {
    $$('[data-bzlist]').forEach(function (w) {
      var ul = $('.bz-list', w), rows = $$('.bz-list>li', w); if (!rows.length) { $('.bz-tool', w).hidden = true; return; }
      var inp = $('input', w), sel = $('select:not([data-sort]):not([data-theme]):not([data-country])', w), sortS = $('[data-sort]', w), thS = $('[data-theme]', w), coS = $('[data-country]', w),
        pager = $('.bz-pager', w), none = $('.bz-none', w), page = 1, size = 5;
      try { var v = localStorage.getItem('bzSize'); if (v) { size = +v; sel.value = v; } } catch (e) { }
      function sorted() {
        if (!sortS) return rows; var k = sortS.value, r = rows.slice();
        r.sort(function (a, b) {
          if (k === 'name') return a.dataset.name.localeCompare(b.dataset.name, 'ko');
          if (k === 'last') return b.dataset.last.localeCompare(a.dataset.last) || (+b.dataset.n - +a.dataset.n);
          return (+b.dataset.n - +a.dataset.n) || b.dataset.last.localeCompare(a.dataset.last);
        });
        r.forEach(function (x) { ul.appendChild(x); }); return r;
      }
      function hits() {
        var q = inp.value.trim().toLowerCase().split(/\s+/).filter(Boolean), th = thS ? thS.value : '', co = coS ? coS.value : '';
        return sorted().filter(function (r) {
          var h = r.getAttribute('data-q');
          return q.every(function (t) { return h.indexOf(t) > -1; }) && (!th || (r.dataset.themes || '').split('|').indexOf(th) > -1) && (!co || r.dataset.country === co);
        });
      }
      function btn(label, p, dis, cur, aria) {
        var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
        if (aria) b.setAttribute('aria-label', aria); if (dis) b.disabled = true; if (cur) { b.className = 'on'; b.setAttribute('aria-current', 'page'); }
        b.onclick = function () { page = p; draw(); w.scrollIntoView({ block: 'start', behavior: 'smooth' }); }; pager.appendChild(b);
      }
      function draw() {
        var h = hits(), pages = Math.max(1, Math.ceil(h.length / size)); if (page > pages) page = pages;
        rows.forEach(function (r) { r.hidden = true; }); h.slice((page - 1) * size, page * size).forEach(function (r) { r.hidden = false; });
        none.hidden = h.length > 0; pager.innerHTML = ''; if (pages < 2) return;
        btn('‹', page - 1, page === 1, false, '이전 페이지');
        var a = Math.max(1, page - 2), b = Math.min(pages, a + 4); a = Math.max(1, b - 4);
        for (var i = a; i <= b; i++) btn(String(i), i, false, i === page);
        btn('›', page + 1, page === pages, false, '다음 페이지');
      }
      inp.addEventListener('input', function () { page = 1; draw(); });
      $('form', w).addEventListener('submit', function (e) { e.preventDefault(); page = 1; draw(); });
      sel.addEventListener('change', function () { size = +sel.value; page = 1; try { localStorage.setItem('bzSize', sel.value); } catch (e) { } draw(); });
      [sortS, thS, coS].forEach(function (s) { if (s) s.addEventListener('change', function () { page = 1; draw(); }); });
      draw();
    });
  }

  /* ---------- 기사 페이지: 공유·유용해요·조회·관련/최신 ---------- */
  function share() {
    if (navigator.share && matchMedia('(pointer:coarse)').matches) $$('.sh-native').forEach(function (b) { b.hidden = false; b.addEventListener('click', function () { navigator.share({ title: b.dataset.title, url: b.dataset.url }).catch(function () { }); }); });
    $$('.sh-copy').forEach(function (b) {
      b.addEventListener('click', function () {
        var u = b.dataset.text || b.dataset.url, m = b.parentNode.querySelector('.sh-msg');
        function done(ok) { m.textContent = ok ? (b.dataset.text ? '제목과 링크를 복사했습니다' : '링크를 복사했습니다') : '복사하지 못했습니다. 주소창의 링크를 이용해 주세요'; clearTimeout(b._t); b._t = setTimeout(function () { m.textContent = ''; }, 2500); }
        function fallback() { var ok = false; try { var t = document.createElement('textarea'); t.value = u; t.style.position = 'fixed'; t.style.opacity = '0'; document.body.appendChild(t); t.select(); ok = document.execCommand('copy'); t.remove(); } catch (e) { } done(ok); }
        if (navigator.clipboard) navigator.clipboard.writeText(u).then(function () { done(true); }, fallback); else fallback();
      });
    });
    var kb = $$('.sh-kakao'); if (!kb.length) return;
    conf().then(function (c) {
      if (!c.kakao_key) return;
      var s = document.createElement('script'); s.src = 'https://t1.kakaocdn.net/kakao_js_sdk/2.8.4/kakao.min.js'; s.crossOrigin = 'anonymous'; s.async = true;
      s.onload = function () {
        try {
          Kakao.isInitialized() || Kakao.init(c.kakao_key);
          kb.forEach(function (b) { b.hidden = false; b.addEventListener('click', function () { var x = b.dataset.title + '\n\n' + b.dataset.desc; if (x.length > 195) x = x.slice(0, 194) + '…'; Kakao.Share.sendDefault({ objectType: 'text', text: x, link: { webUrl: b.dataset.url, mobileWebUrl: b.dataset.url }, buttonTitle: '기사 보기' }); }); });
        } catch (e) { }
      };
      document.head.appendChild(s);
    });
  }
  function article() {
    var art = $('article.post[data-aid]'); if (!art) return;
    var id = art.dataset.aid, idate = id.slice(0, 10);
    addRead(id);
    conf().then(function (c) {
      var url = c.hit_url; if (!url) return;
      try { var k = 'v:' + id + ':' + new Date().toISOString().slice(0, 10); if (!localStorage.getItem(k)) { localStorage.setItem(k, '1'); new Image().src = url + '?a=hit&id=' + id + '&t=' + Date.now(); } } catch (e) { }
      var lk = $('.like'), b = lk && $('.like-btn', lk); if (!b) return; lk.hidden = false;
      var on = function () { b.setAttribute('aria-pressed', 'true'); b.disabled = true; $('.lb', b).textContent = '고마워요!'; };
      try { if (localStorage.getItem('like:' + id)) { on(); $('.lb', b).textContent = '유용했어요'; } } catch (e) { }
      b.addEventListener('click', function () { try { localStorage.setItem('like:' + id, '1'); } catch (e) { } new Image().src = url + '?a=like&id=' + id + '&t=' + Date.now(); on(); });
    });
    var rel = $('[data-related]'), lat = $('[data-latest]');
    if (!rel && !lat) return;
    index().then(function (D) {
      var daily = D.filter(function (x) { return x.y !== 'Global Business Trend' && x.id !== id; });
      if (rel) {
        var sec = rel.getAttribute('data-related'), r = daily.filter(function (x) { return x.s === sec; }).slice(0, 4);
        rel.innerHTML = r.map(function (x) { return '<li data-type="' + esc(x.y) + '"><span class="d">' + esc(x.d) + '</span><div><span class="kick s">' + (/-p\d$/.test(x.id) ? '<em class="pick">Pick</em>' : '') + esc([x.s, x.y, x.r].filter(Boolean).join(' · ')) + '</span><h3><a class="t" href="' + ROOT + esc(ap(x.id)) + '">' + esc(x.t) + '</a></h3><p>' + esc(x.m) + '</p></div></li>'; }).join('') || '<li><span></span><p>아직 다른 소식이 없습니다.</p></li>';
      }
      if (lat) {
        var l = daily.filter(function (x) { return !(x.id.indexOf(idate + '-p') === 0); }).slice(0, 6);
        lat.innerHTML = l.map(function (x) { return '<li><a href="' + ROOT + esc(ap(x.id)) + '"><span><span class="t">' + esc(x.t) + '</span><small>' + esc(x.s) + ' · ' + md(x.d) + '</small></span></a></li>'; }).join('');
      }
      markRead(document);
    });
  }

  /* ---------- 북마크 ---------- */
  function bookmarks() {
    function has(id) { return lsGet(BM_K, []).some(function (x) { return x.id === id; }); }
    $$('.bm-btn').forEach(function (b) {
      var id = b.dataset.id, lab = $('span', b);
      function paint() { var on = has(id); b.setAttribute('aria-pressed', on); lab.textContent = on ? '북마크됨' : '북마크'; }
      b.addEventListener('click', function () {
        var a = lsGet(BM_K, []);
        if (has(id)) a = a.filter(function (x) { return x.id !== id; });
        else a.unshift({ id: id, t: b.dataset.title, s: b.dataset.sec, d: b.dataset.date, at: Date.now() });
        if (!lsSet(BM_K, a)) { lab.textContent = '저장할 수 없음'; return; }
        paint(); bmCount();
      });
      paint();
    });
    var list = $('#bm-list'); if (!list) return;
    function draw() {
      var a = lsGet(BM_K, []);
      $('#bm-empty').hidden = a.length > 0;
      list.innerHTML = a.map(function (x) { return '<li><span class="d">' + esc((x.d || '').replace(/-/g, '.')) + '</span><div><span class="kick s">' + esc(x.s) + '</span><h3><a class="t" href="' + ROOT + esc(ap(x.id)) + '">' + esc(x.t) + '</a></h3><button type="button" class="bm-del" data-id="' + esc(x.id) + '">북마크 해제</button></div></li>'; }).join('');
      $$('.bm-del', list).forEach(function (b) { b.onclick = function () { lsSet(BM_K, lsGet(BM_K, []).filter(function (x) { return x.id !== b.dataset.id; })); draw(); bmCount(); }; });
      markRead(list);
      var n = lsGet(READ_K, []).length; $('#read-n').textContent = '읽은 기사 ' + n + '건';
    }
    $('#read-clear').onclick = function () { lsSet(READ_K, []); $$('.is-read').forEach(function (a) { a.classList.remove('is-read'); }); draw(); };
    draw();
  }

  /* ---------- 화면 모드(자동/밝게/어둡게) ---------- */
  function themeToggle() {
    var b = $('.top-theme'); if (!b) return;
    var order = ['', 'light', 'dark'], label = { '': '자동', light: '밝게', dark: '어둡게' }, d = document.documentElement;
    function cur() { return d.getAttribute('data-theme') || ''; }
    function paint() { $('b', b).textContent = label[cur()]; b.title = '화면 모드: ' + label[cur()] + ' (누르면 바뀜)'; }
    b.addEventListener('click', function () {
      var n = order[(order.indexOf(cur()) + 1) % order.length];
      if (n) d.setAttribute('data-theme', n); else d.removeAttribute('data-theme');
      try { if (n) localStorage.setItem('ailink:theme', n); else localStorage.removeItem('ailink:theme'); } catch (e) { }
      paint();
    });
    paint();
  }

  /* ---------- 맨 위로 ---------- */
  function toTop() {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'to-top'; b.setAttribute('aria-label', '맨 위로'); b.title = '맨 위로';
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
    b.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); var h = $('.logo'); if (h) h.focus({ preventScroll: true }); });
    document.body.appendChild(b);
    var tick = false;
    function upd() { tick = false; b.classList.toggle('on', window.scrollY > window.innerHeight * 0.9); }
    window.addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(upd); } }, { passive: true });
    upd();
  }

  /* ---------- 기사 글자 크기(보통/크게) ---------- */
  function fontSize() {
    var act = $('article.post[data-aid]') && $('.post-head .pm-act'); if (!act) return;
    var d = document.documentElement, g = document.createElement('div');
    g.className = 'fs-grp'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', '글자 크기');
    g.innerHTML = '<span>글자</span><button type="button" data-fs="">보통</button><button type="button" data-fs="lg">크게</button>';
    function paint() { var v = d.getAttribute('data-fs') || ''; $$('button', g).forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.fs === v); }); }
    $$('button', g).forEach(function (x) {
      x.addEventListener('click', function () {
        if (x.dataset.fs) d.setAttribute('data-fs', 'lg'); else d.removeAttribute('data-fs');
        try { if (x.dataset.fs) localStorage.setItem('ailink:fs', 'lg'); else localStorage.removeItem('ailink:fs'); } catch (e) { }
        paint();
      });
    });
    act.insertBefore(g, act.firstChild); paint();
  }

  /* ---------- 접힘 상태 기억 (details[data-remember]) ---------- */
  function rememberDetails() {
    $$('details[data-remember]').forEach(function (d) {
      var k = 'ailink:fold:' + d.getAttribute('data-remember');
      try { if (localStorage.getItem(k) === '1') d.open = false; } catch (e) { }
      d.addEventListener('toggle', function () { try { if (d.open) localStorage.removeItem(k); else localStorage.setItem(k, '1'); } catch (e) { } });
    });
  }

  function init() {
    rememberDetails();
    themeToggle(); toTop(); fontSize();
    topbar(); headerSearch(); searchPage(); typeFilter(); pastIssue(); bizIssues(); bizLists(); share(); article(); bookmarks(); markRead(document);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
