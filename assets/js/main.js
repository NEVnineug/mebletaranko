/* Meble Taranko — site interactions (no dependencies) */
(function () {
  'use strict';
  var d = document, w = window, body = d.body;
  var ROOT = body.getAttribute('data-root') || '';
  var REDUCED = w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, c) { return (c || d).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };
  w.dataLayer = w.dataLayer || [];
  function track(ev, data) { var o = { event: ev }; for (var k in data) o[k] = data[k]; w.dataLayer.push(o); }

  /* ---------- analytics: only on the production domain ---------- */
  (function () {
    var id = body.getAttribute('data-gtm');
    if (!id || !/(^|\.)mebletaranko\.ua$/.test(location.hostname)) return;
    w.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });
    var s = d.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtm.js?id=' + id;
    d.head.appendChild(s);
  })();

  d.addEventListener('click', function (e) {
    var a = e.target.closest('[data-track]');
    if (a) track(a.getAttribute('data-track') + '_click', { href: a.getAttribute('href') || '' });
  });

  /* ---------- header ---------- */
  var header = $('#header'), mbar = $('[data-mbar]');
  function onScroll() {
    var y = w.scrollY || w.pageYOffset;
    if (header) header.classList.toggle('is-scrolled', y > 8);
    if (mbar) mbar.classList.toggle('is-visible', y > 420);
  }
  w.addEventListener('scroll', onScroll, { passive: true }); onScroll();

  /* mega menu */
  $$('[data-mega]').forEach(function (item) {
    var link = $('.nav__link', item), t;
    function open() { clearTimeout(t); item.classList.add('is-open'); link.setAttribute('aria-expanded', 'true'); }
    function close() { t = setTimeout(function () { item.classList.remove('is-open'); link.setAttribute('aria-expanded', 'false'); }, 120); }
    item.addEventListener('mouseenter', function () { if (w.matchMedia('(hover:hover)').matches) open(); });
    item.addEventListener('mouseleave', close);
    link.addEventListener('click', function (e) {
      if (!w.matchMedia('(hover:hover)').matches || e.detail === 0) {
        if (!item.classList.contains('is-open')) { e.preventDefault(); open(); }
      }
    });
    link.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' || e.key === ' ') { e.preventDefault(); open(); var f = $('.mega a, .mega button', item); f && f.focus(); }
    });
    item.addEventListener('focusout', function (e) { if (!item.contains(e.relatedTarget)) close(); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && item.classList.contains('is-open')) { item.classList.remove('is-open'); link.setAttribute('aria-expanded', 'false'); link.focus(); } });
  });

  /* drawer */
  var drawer = $('#drawer'), lastFocus;
  function drawerOpen() {
    lastFocus = d.activeElement; drawer.classList.add('is-open'); drawer.setAttribute('aria-hidden', 'false');
    body.style.overflow = 'hidden'; $$('[data-drawer-open]').forEach(function (b) { b.setAttribute('aria-expanded', 'true'); });
    setTimeout(function () { var b = $('[data-drawer-close].icon-btn', drawer); b && b.focus(); }, 50);
  }
  function drawerClose() {
    drawer.classList.remove('is-open'); drawer.setAttribute('aria-hidden', 'true'); body.style.overflow = '';
    $$('[data-drawer-open]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
    lastFocus && lastFocus.focus && lastFocus.focus();
  }
  if (drawer) {
    $$('[data-drawer-open]').forEach(function (b) { b.addEventListener('click', drawerOpen); });
    $$('[data-drawer-close]', drawer).forEach(function (b) { b.addEventListener('click', drawerClose); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && drawer.classList.contains('is-open')) drawerClose(); });
    $$('a', drawer).forEach(function (a) { a.addEventListener('click', function () { setTimeout(drawerClose, 50); }); });
  }

  /* ---------- dialogs ---------- */
  function openDialog(dlg) {
    if (!dlg) return;
    if (drawer && drawer.classList.contains('is-open')) drawerClose();
    if (typeof dlg.showModal === 'function') { if (!dlg.open) dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    body.style.overflow = 'hidden';
  }
  function closeDialog(dlg) {
    if (!dlg || !dlg.open) return;
    dlg.classList.add('is-closing');
    setTimeout(function () { dlg.classList.remove('is-closing'); dlg.close ? dlg.close() : dlg.removeAttribute('open'); }, REDUCED ? 0 : 180);
  }
  $$('dialog.modal').forEach(function (dlg) {
    dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.closest('[data-close]')) closeDialog(dlg); });
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); closeDialog(dlg); });
    dlg.addEventListener('close', function () { if (!$('dialog.modal[open]')) body.style.overflow = ''; });
  });

  /* ---------- lead modal ---------- */
  var leadModal = $('#lead-modal');
  function openLead(ctx, imgSrc) {
    if (!leadModal) return;
    var wrap = $('[data-form-wrap]', leadModal), form = $('form', leadModal);
    wrap.classList.remove('is-sent'); form.reset(); clearErrors(form);
    $('input[name=context]', form).value = ctx || 'Заявка';
    var box = $('[data-context]', form);
    if (ctx && /Колекція|Модуль|Галерея|Стаття/.test(ctx)) {
      box.innerHTML = (imgSrc ? '<img src="' + imgSrc + '" alt="">' : '') + '<span>Запит щодо: <b></b></span>';
      $('b', box).textContent = ctx.replace(/^(Колекція|Модуль|Галерея|Стаття):?\s*/, function (m) { return /Модуль/.test(m) ? '' : m; });
      box.hidden = false;
    } else { box.hidden = true; box.innerHTML = ''; }
    openDialog(leadModal);
    track('lead_form_open', { context: ctx || '' });
    setTimeout(function () { var i = $('input[name=phone]', form); i && i.focus(); }, 60);
  }
  d.addEventListener('click', function (e) {
    var t = e.target.closest('[data-lead]');
    if (!t) return;
    e.preventDefault();
    var qv = t.closest('#qv-modal'); if (qv) closeDialog(qv);
    openLead(t.getAttribute('data-lead'), t.getAttribute('data-lead-img'));
  });

  /* ---------- forms ---------- */
  function digits(v) { return (v || '').replace(/\D/g, ''); }
  function formatPhone(v) {
    var x = digits(v);
    if (!x) return '';
    if (/^\s*\+38/.test(v) || x.indexOf('380') === 0 || (x.indexOf('38') === 0 && x.length > 10)) x = x.slice(2);
    if (!x) return '+38 (0';
    if (x.indexOf('00') === 0) x = x.slice(1); // prefilled "+38 (0" + user typing 050…
    if (x.length && x[0] !== '0') x = '0' + x;
    x = x.slice(0, 10);
    var out = '+38';
    if (x.length > 0) out += ' (' + x.slice(0, 3);
    if (x.length >= 3) out += ')';
    if (x.length > 3) out += ' ' + x.slice(3, 6);
    if (x.length > 6) out += '-' + x.slice(6, 8);
    if (x.length > 8) out += '-' + x.slice(8, 10);
    return out;
  }
  function phoneOk(v) { var x = digits(v); if (x.indexOf('38') === 0) x = x.slice(2); return /^0\d{9}$/.test(x); }
  function clearErrors(form) { $$('.field.is-invalid', form).forEach(function (f) { f.classList.remove('is-invalid'); }); var s = $('[data-status]', form); if (s) { s.className = 'form-status'; s.innerHTML = ''; } }

  $$('input[type=tel]').forEach(function (inp) {
    inp.addEventListener('focus', function () { if (!inp.value) inp.value = '+38 (0'; });
    inp.addEventListener('blur', function () { if (digits(inp.value).length <= 3) inp.value = ''; });
    inp.addEventListener('input', function () {
      var atEnd = inp.selectionStart === inp.value.length;
      inp.value = formatPhone(inp.value);
      if (atEnd) inp.setSelectionRange(inp.value.length, inp.value.length);
      if (phoneOk(inp.value)) inp.closest('.field').classList.remove('is-invalid');
    });
  });

  $$('[data-lead-form]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      clearErrors(form);
      var phone = $('input[name=phone]', form);
      if (!phoneOk(phone.value)) { phone.closest('.field').classList.add('is-invalid'); phone.focus(); return; }
      if ($('input[name=website]', form).value) return; // honeypot
      var btn = $('button[type=submit]', form), wrap = form.closest('[data-form-wrap]');
      var fd = new FormData(form);
      fd.append('page', location.href);
      fd.append('page_title', d.title);
      btn.disabled = true; btn.classList.add('is-loading');
      var endpoint = body.getAttribute('data-endpoint') || 'send.php';
      var ctrl = 'AbortController' in w ? new AbortController() : null;
      var timer = setTimeout(function () { ctrl && ctrl.abort(); }, 15000);
      fetch(endpoint, { method: 'POST', body: fd, headers: { Accept: 'application/json' }, signal: ctrl ? ctrl.signal : undefined })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !j.ok) throw new Error('send'); return j; }); })
        .then(function () {
          wrap.classList.add('is-sent');
          track('lead_submit', { context: fd.get('context') || '' });
        })
        .catch(function () { fallback(form, fd); })
        .then(function () { clearTimeout(timer); btn.disabled = false; btn.classList.remove('is-loading'); });
    });
  });

  function fallback(form, fd) {
    // The site is static: when the PHP mailer is unavailable, hand the lead over by e-mail / phone.
    var email = 'mebletaranko.ua@gmail.com';
    var text = 'Заявка з сайту\n\nІм’я: ' + (fd.get('name') || '-') + '\nТелефон: ' + fd.get('phone') + '\nЗапит: ' + (fd.get('context') || '-') +
      '\nКоментар: ' + (fd.get('message') || '-') + '\nСторінка: ' + location.href;
    var href = 'mailto:' + email + '?subject=' + encodeURIComponent('Заявка з сайту: ' + (fd.get('context') || '')) + '&body=' + encodeURIComponent(text);
    var s = $('[data-status]', form);
    s.className = 'form-status is-error';
    s.innerHTML = 'Не вдалося надіслати заявку автоматично. <a href="' + href + '">Надіслати її листом</a> або зателефонуйте: <a href="tel:+380500539888">(050) 053-98-88</a>.';
    track('lead_submit_fallback', { context: fd.get('context') || '' });
  }

  /* ---------- search ---------- */
  var searchModal = $('#search-modal'), searchIndex = null, sInput = $('[data-search-input]'), sRes = $('[data-search-results]'), sActive = -1;
  var TR = { а: 'a', б: 'b', в: 'v', г: 'g', ґ: 'g', д: 'd', е: 'e', є: 'e', ж: 'zh', з: 'z', и: 'i', і: 'i', ї: 'i', й: 'i', к: 'k', л: 'l', м: 'm', н: 'n', о: 'o', п: 'p', р: 'r', с: 's', т: 't', у: 'u', ф: 'f', х: 'h', ц: 'c', ч: 'ch', ш: 'sh', щ: 'sh', ь: '', ю: 'iu', я: 'ia', ы: 'i', э: 'e', ё: 'e', ъ: '', '’': '', "'": '' };
  function norm(s) {
    s = (s || '').toLowerCase().replace(/[а-яіїєґёыэъ’']/g, function (c) { return TR[c] != null ? TR[c] : c; });
    s = s.replace(/ł/g, 'l').replace(/[ęé]/g, 'e').replace(/[ąà]/g, 'a').replace(/ó/g, 'o').replace(/[śš]/g, 's').replace(/[żźž]/g, 'z').replace(/ć/g, 'c').replace(/ń/g, 'n');
    s = s.replace(/ts/g, 'c').replace(/sz/g, 'sh').replace(/cz/g, 'ch').replace(/w/g, 'v').replace(/[yj]/g, 'i').replace(/x/g, 'ks').replace(/q/g, 'k');
    s = s.replace(/(.)\1+/g, '$1');
    return s.replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function loadIndex() {
    if (searchIndex) return Promise.resolve(searchIndex);
    return fetch(ROOT + 'assets/search.json?v=' + body.getAttribute('data-ver')).then(function (r) { return r.json(); }).then(function (j) {
      j.forEach(function (it) { it.n = norm(it.t + ' ' + (it.k === 'm' ? it.s : '')); it.nt = norm(it.t); });
      return (searchIndex = j);
    });
  }
  function renderSearch(q) {
    var nq = norm(q);
    if (!nq) { sRes.innerHTML = '<p>Почніть вводити назву колекції, модуля або статті.</p>'; sActive = -1; return; }
    var words = nq.split(' ');
    var res = [];
    searchIndex.forEach(function (it) {
      var ok = words.every(function (wd) { return it.n.indexOf(wd) > -1; });
      if (!ok) return;
      var sc = { c: 0, p: 1, m: 2, n: 3 }[it.k] * 10;
      if (it.nt.indexOf(nq) === 0) sc -= 5;
      res.push({ it: it, sc: sc });
    });
    res.sort(function (a, b) { return a.sc - b.sc; });
    res = res.slice(0, 24);
    if (!res.length) { sRes.innerHTML = '<p>Нічого не знайдено. Спробуйте іншу назву або <a href="#" data-lead="Пошук: ' + q.replace(/[<>"&]/g, '') + '" style="color:var(--blue);font-weight:600">запитайте консультанта</a>.</p>'; sActive = -1; return; }
    sRes.innerHTML = res.map(function (r, i) {
      var it = r.it;
      return '<a href="' + ROOT + it.u + '"' + (i === 0 ? ' class="is-active"' : '') + '>' +
        (it.i ? '<img src="' + ROOT + it.i + '" alt="" loading="lazy">' : '<span class="search-res__ph" style="width:64px;height:48px;border-radius:3px;background:var(--paper-2)"></span>') +
        '<span><b></b><small></small></span><span class="arr">→</span></a>';
    }).join('');
    $$('a', sRes).forEach(function (a, i) { $('b', a).textContent = res[i].it.t; $('small', a).textContent = res[i].it.s; });
    sActive = 0;
  }
  function openSearch() {
    openDialog(searchModal);
    setTimeout(function () { sInput.focus(); sInput.select(); }, 50);
    loadIndex().then(function () { renderSearch(sInput.value); }).catch(function () { sRes.innerHTML = '<p>Пошук тимчасово недоступний.</p>'; });
  }
  if (searchModal) {
    d.addEventListener('click', function (e) { if (e.target.closest('[data-search]')) { e.preventDefault(); openSearch(); } });
    d.addEventListener('keydown', function (e) {
      if ((e.key === '/' && !/input|textarea/i.test(d.activeElement.tagName)) || ((e.ctrlKey || e.metaKey) && e.key === 'k')) { e.preventDefault(); openSearch(); }
    });
    var st;
    sInput.addEventListener('input', function () { clearTimeout(st); st = setTimeout(function () { if (searchIndex) renderSearch(sInput.value); }, 80); });
    sInput.addEventListener('keydown', function (e) {
      var links = $$('a[href]', sRes); if (!links.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); links[sActive] && links[sActive].classList.remove('is-active');
        sActive = (sActive + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
        links[sActive].classList.add('is-active'); links[sActive].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter' && links[sActive]) { e.preventDefault(); location.href = links[sActive].href; }
    });
  }

  /* ---------- lightbox ---------- */
  var lb = $('#lightbox'), lbList = [], lbI = 0, lbCtx = '';
  function lbShow(i) {
    lbI = (i + lbList.length) % lbList.length;
    var st = $('[data-lb-stage]', lb);
    st.innerHTML = '<img alt="">'; $('img', st).src = lbList[lbI];
    $('[data-lb-count]', lb).textContent = (lbI + 1) + ' / ' + lbList.length;
    var many = lbList.length > 1; $('[data-lb-prev]', lb).hidden = !many; $('[data-lb-next]', lb).hidden = !many;
  }
  function lbOpen(list, i, ctx) {
    lbList = list; lbCtx = ctx || ''; lb.hidden = false; lb.classList.add('is-open'); body.style.overflow = 'hidden'; lbShow(i || 0);
    $('[data-lb-close]', lb).focus();
  }
  function lbClose() { lb.classList.remove('is-open'); lb.hidden = true; body.style.overflow = ''; }
  if (lb) {
    $('[data-lb-close]', lb).addEventListener('click', lbClose);
    $('[data-lb-prev]', lb).addEventListener('click', function () { lbShow(lbI - 1); });
    $('[data-lb-next]', lb).addEventListener('click', function () { lbShow(lbI + 1); });
    $('[data-lb-lead]', lb).addEventListener('click', function () { lbClose(); openLead(lbCtx || ('Фото: ' + d.title.split('|')[0].trim()), lbList[lbI]); });
    lb.addEventListener('click', function (e) { if (e.target === lb || e.target.hasAttribute('data-lb-stage')) lbClose(); });
    d.addEventListener('keydown', function (e) {
      if (!lb.classList.contains('is-open')) return;
      if (e.key === 'Escape') lbClose(); else if (e.key === 'ArrowLeft') lbShow(lbI - 1); else if (e.key === 'ArrowRight') lbShow(lbI + 1);
    });
    swipe($('[data-lb-stage]', lb), function (dir) { lbShow(lbI + dir); });
    d.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-lb]'); if (!a) return;
      e.preventDefault();
      var group = $$('a[data-lb="' + a.getAttribute('data-lb') + '"]');
      var h1 = $('h1');
      lbOpen(group.map(function (x) { return x.href; }), group.indexOf(a), h1 ? h1.firstChild.textContent.trim() : '');
    });
  }
  function swipe(el, cb) {
    if (!el) return; var x0 = null, y0 = null;
    el.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    el.addEventListener('touchend', function (e) {
      if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) cb(dx < 0 ? 1 : -1); x0 = null;
    }, { passive: true });
  }

  /* ---------- collection gallery ---------- */
  $$('[data-gallery]').forEach(function (g) {
    var big = JSON.parse(g.getAttribute('data-gallery') || '[]'), main = $('[data-gal-main]', g), slides = $$('.gal__slide', g), thumbs = $$('[data-gal-thumbs] button', g), cur = 0;
    function show(i) {
      cur = (i + slides.length) % slides.length;
      slides.forEach(function (s, k) { s.hidden = k !== cur; });
      thumbs.forEach(function (t, k) { if (k === cur) { t.setAttribute('aria-current', 'true'); t.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } else t.removeAttribute('aria-current'); });
    }
    thumbs.forEach(function (t, k) { t.addEventListener('click', function () { show(k); }); });
    var p = $('[data-gal-prev]', g), n = $('[data-gal-next]', g);
    p && p.addEventListener('click', function (e) { e.stopPropagation(); show(cur - 1); });
    n && n.addEventListener('click', function (e) { e.stopPropagation(); show(cur + 1); });
    main.addEventListener('click', function () { var h1 = $('h1'); lbOpen(big, cur, 'Колекція ' + (h1 ? h1.firstChild.textContent.trim() : '')); });
    main.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); main.click(); } if (e.key === 'ArrowRight') show(cur + 1); if (e.key === 'ArrowLeft') show(cur - 1); });
    if (slides.length > 1) swipe(main, function (dir) { show(cur + dir); });
  });

  /* ---------- sub navigation scrollspy ---------- */
  var subnav = $('[data-subnav]');
  if (subnav && 'IntersectionObserver' in w) {
    var links = $$('a[href^="#"]', subnav), map = {};
    links.forEach(function (a) { var s = $(a.getAttribute('href')); if (s) map[s.id] = a; });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        if (en.isIntersecting) {
          links.forEach(function (a) { a.classList.remove('is-active'); });
          var a = map[en.target.id]; if (a) { a.classList.add('is-active'); a.scrollIntoView({ block: 'nearest', inline: 'center' }); }
        }
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    Object.keys(map).forEach(function (id) { io.observe(d.getElementById(id)); });
  }

  /* ---------- modules: filter, more, quick view ---------- */
  var modsWrap = $('[data-mods]');
  if (modsWrap) {
    var cards = $$('.mod', modsWrap), moreBtn = $('[data-mods-more]'), mInput = $('[data-mods-input]'), mEmpty = $('[data-mods-empty]');
    var expanded = false;
    function applyMods() {
      var q = mInput ? norm(mInput.value) : '', shown = 0;
      cards.forEach(function (c, i) {
        var match = !q || norm(c.getAttribute('data-name')).indexOf(q) > -1;
        var vis = match && (expanded || q || i < 12);
        c.hidden = !vis; if (vis) shown++;
      });
      if (mEmpty) mEmpty.hidden = shown > 0;
      if (moreBtn) moreBtn.parentNode.hidden = expanded || !!q;
    }
    moreBtn && moreBtn.addEventListener('click', function () { expanded = true; applyMods(); });
    mInput && mInput.addEventListener('input', applyMods);
    var data = JSON.parse(($('#mods-data') || {}).textContent || '{"m":[]}'), qvModal = $('#qv-modal'), qv = $('[data-qv]');
    function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
    modsWrap.addEventListener('click', function (e) {
      var b = e.target.closest('[data-qv-open]'); if (!b) return;
      var m = data.m[+b.getAttribute('data-qv-open')]; if (!m) return;
      var dims = m.d.map(function (x) { return '<div><small>' + esc(x[0]) + '</small><b>' + esc(x[1]) + '</b></div>'; }).join('');
      var specs = m.s.map(function (x) { return '<div><dt>' + esc(x[0]) + '</dt><dd>' + esc(x[1]) + '</dd></div>'; }).join('');
      qv.innerHTML = '<div class="qv__media">' + (m.i ? '<img src="' + m.i + '" alt="' + esc(m.t) + '">' : '') + '</div>' +
        '<div class="qv__body"><p class="eyebrow">Колекція ' + esc(data.c) + '</p><h2 class="qv__title">' + esc(m.t) + '</h2>' +
        (dims ? '<div class="qv__dims">' + dims + '</div>' : '') + (specs ? '<dl class="specs">' + specs + '</dl>' : '') +
        '<button class="btn btn--lg btn--block" type="button" data-lead="Модуль: ' + esc(m.t) + ' (колекція ' + esc(data.c) + ')" data-lead-img="' + esc(m.i) + '">Дізнатися ціну</button>' +
        '<a class="btn btn--ghost btn--block" href="tel:+380500539888" data-track="phone">(050) 053-98-88</a></div>';
      openDialog(qvModal);
      track('module_view', { module: m.t });
    });
  }

  /* ---------- catalog name filter ---------- */
  var fInput = $('[data-filter-input]'), fList = $('[data-filter-list]');
  if (fInput && fList) {
    var items = $$('[data-name]', fList), cnt = $('[data-count]'), empty = $('[data-empty]');
    fInput.addEventListener('input', function () {
      var q = norm(fInput.value), n = 0;
      items.forEach(function (it) { var ok = !q || norm(it.getAttribute('data-name')).indexOf(q) > -1; it.hidden = !ok; if (ok) n++; });
      if (cnt) cnt.textContent = n; if (empty) empty.hidden = n > 0;
    });
  }

  /* ---------- rails ---------- */
  $$('[data-rail]').forEach(function (rail) {
    var sec = rail.closest('section'), prev = $('[data-rail-prev]', sec), next = $('[data-rail-next]', sec);
    function step() { var c = rail.firstElementChild; return c ? c.getBoundingClientRect().width + 24 : 300; }
    function upd() { if (!prev) return; prev.disabled = rail.scrollLeft < 8; next.disabled = rail.scrollLeft + rail.clientWidth > rail.scrollWidth - 8; }
    prev && prev.addEventListener('click', function () { rail.scrollBy({ left: -step(), behavior: REDUCED ? 'auto' : 'smooth' }); });
    next && next.addEventListener('click', function () { rail.scrollBy({ left: step(), behavior: REDUCED ? 'auto' : 'smooth' }); });
    rail.addEventListener('scroll', upd, { passive: true }); w.addEventListener('resize', upd); upd();
  });

  /* ---------- hero slideshow ---------- */
  var hero = $('[data-hero]');
  if (hero) {
    var hs = $$('.hero__slide', hero), dots = $$('[data-hero-dots] button'), label = $('[data-hero-label]'), hi = 0, timer;
    function setLabel() {
      var s = hs[hi], l = s.getAttribute('data-label');
      if (label) { if (l && s.getAttribute('data-link')) { label.href = s.getAttribute('data-link'); $('span', label).textContent = l; label.removeAttribute('aria-hidden'); label.tabIndex = 0; } else { label.setAttribute('aria-hidden', 'true'); label.tabIndex = -1; } }
    }
    function go(i) {
      hs[hi].classList.remove('is-active'); dots[hi] && dots[hi].removeAttribute('aria-current');
      hi = (i + hs.length) % hs.length;
      hs[hi].classList.add('is-active'); dots[hi] && dots[hi].setAttribute('aria-current', 'true'); setLabel();
    }
    function play() { if (REDUCED) return; clearInterval(timer); timer = setInterval(function () { go(hi + 1); }, 6000); }
    dots.forEach(function (b, i) { b.addEventListener('click', function () { go(i); play(); }); });
    hero.addEventListener('mouseenter', function () { clearInterval(timer); });
    hero.addEventListener('mouseleave', play);
    swipe(hero, function (dir) { go(hi + dir); play(); });
    setLabel(); play();
    d.addEventListener('visibilitychange', function () { if (d.hidden) clearInterval(timer); else play(); });
  }

  /* ---------- maps (lazy) ---------- */
  function loadMap(m, src) {
    var f = $('iframe', m);
    if (!f) { f = d.createElement('iframe'); f.loading = 'lazy'; f.title = 'Карта'; f.referrerPolicy = 'no-referrer-when-downgrade'; f.setAttribute('allowfullscreen', ''); m.appendChild(f); }
    f.src = src || m.getAttribute('data-src');
    var b = $('[data-map-load]', m); if (b) b.remove();
  }
  $$('[data-map]').forEach(function (m) {
    var b = $('[data-map-load]', m); b && b.addEventListener('click', function () { loadMap(m); });
    if ('IntersectionObserver' in w) {
      var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { loadMap(m); io.disconnect(); } }, { rootMargin: '200px' });
      io.observe(m);
    }
  });
  $$('[data-map-tab]').forEach(function (t) {
    t.addEventListener('click', function () {
      $$('[data-map-tab]').forEach(function (x) { x.classList.remove('is-active'); x.setAttribute('aria-selected', 'false'); });
      t.classList.add('is-active'); t.setAttribute('aria-selected', 'true');
      var m = t.closest('section').querySelector('[data-map]'); loadMap(m, t.getAttribute('data-map-tab'));
    });
  });

  /* ---------- SEO text ---------- */
  $$('[data-seo-toggle]').forEach(function (b) {
    b.addEventListener('click', function () {
      var s = b.closest('[data-seo]'), o = s.classList.toggle('is-open');
      b.setAttribute('aria-expanded', o ? 'true' : 'false'); b.firstChild.textContent = o ? 'Згорнути ' : 'Читати повністю ';
    });
  });

  /* ---------- reveal on scroll ---------- */
  var rev = $$('.reveal');
  if ('IntersectionObserver' in w && !REDUCED) {
    var ro = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-in'); ro.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
    rev.forEach(function (el) { ro.observe(el); });
  } else rev.forEach(function (el) { el.classList.add('is-in'); });
})();
