/* =========================================================
   Dentessa Dental Klinik, interactions. Vanilla JS, no libraries.
   Every feature checks for its markup first, so one file serves all pages.
   ========================================================= */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var WA = '905391130001';

  /* ---- Mega menu: open on hover (desktop) and on click/keyboard ---- */
  $$('.has-mega').forEach(function (li) {
    var btn = $('.mega-toggle', li);
    var timer;
    function set(open) { li.classList.toggle('is-open', open); btn.setAttribute('aria-expanded', open ? 'true' : 'false'); }
    btn.addEventListener('click', function () { set(!li.classList.contains('is-open')); });
    li.addEventListener('mouseenter', function () { clearTimeout(timer); set(true); });
    li.addEventListener('mouseleave', function () { timer = setTimeout(function () { set(false); }, 150); });
    li.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') { set(false); btn.focus(); } });
    document.addEventListener('click', function (ev) { if (!li.contains(ev.target)) set(false); });
  });

  /* ---- Mobile drawer ---- */
  var menuBtn = $('.menu-btn'), drawer = $('#drawer');
  if (menuBtn && drawer) {
    var setDrawer = function (open) {
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      drawer.hidden = !open;
      $('.sr-only', menuBtn).textContent = open ? 'Menüyü kapat' : 'Menüyü aç';
    };
    menuBtn.addEventListener('click', function () { setDrawer(drawer.hidden); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !drawer.hidden) { setDrawer(false); menuBtn.focus(); } });
  }

  /* ---- Contact forms: GitHub Pages has no backend, so the form opens WhatsApp with the message filled in ---- */
  $$('[data-wa-form]').forEach(function (form) {
    var err = $('.form-error', form);
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var ad = form.ad.value.trim(), tel = form.tel.value.trim();
      var problems = [];
      if (ad.length < 3) problems.push('adınızı ve soyadınızı');
      if (tel.replace(/\D/g, '').length < 10) problems.push('geçerli bir telefon numarası');
      if (!form.kvkk.checked) problems.push('kişisel veriler onayını');
      if (problems.length) {
        err.textContent = 'Lütfen ' + problems.join(', ') + ' girin.';
        err.hidden = false;
        return;
      }
      err.hidden = true;
      var lines = ['Merhaba, web sitenizden yazıyorum.', 'Ad soyad: ' + ad, 'Telefon: ' + tel];
      if (form.tedavi.value) lines.push('İlgilendiğim tedavi: ' + form.tedavi.value);
      if (form.mesaj.value.trim()) lines.push('Mesajım: ' + form.mesaj.value.trim());
      window.open('https://wa.me/' + WA + '?text=' + encodeURIComponent(lines.join('\n')), '_blank', 'noopener');
    });
  });

  /* ---- FAQ: answer panel on wide screens, live search over questions ---- */
  $$('[data-faq]').forEach(function (faq) {
    var items = $$('.faq-item', faq), panel = $('.faq-panel-body', faq), empty = $('.faq-empty', faq);
    var wide = window.matchMedia('(min-width: 700px)');
    faq.setAttribute('data-ready', '');
    function show(item) {
      items.forEach(function (i) { i.classList.toggle('is-current', i === item); });
      if (!panel || !item) return;
      var h = document.createElement('h3');
      h.textContent = $('summary', item).textContent;
      panel.replaceChildren(h, $('.faq-a', item).cloneNode(true));
    }
    items.forEach(function (item) {
      $('summary', item).addEventListener('click', function (ev) {
        if (wide.matches) { ev.preventDefault(); show(item); }
      });
    });
    show(items[0]);
    var search = $('[data-faq-search]', faq);
    if (search) search.addEventListener('input', function () {
      var q = search.value.toLocaleLowerCase('tr');
      var shown = 0;
      items.forEach(function (i) { var hit = i.textContent.toLocaleLowerCase('tr').indexOf(q) > -1; i.hidden = !hit; if (hit) shown++; });
      empty.hidden = shown > 0;
      var first = items.filter(function (i) { return !i.hidden; })[0];
      if (first) show(first);
    });
  });

  /* ---- Carousels: prev/next buttons scroll one card ---- */
  $$('[data-carousel]').forEach(function (c) {
    var track = $('.carousel-track', c), prev = $('[data-prev]', c), next = $('[data-next]', c);
    function step() { var card = track.firstElementChild; return card ? card.getBoundingClientRect().width + 18 : 300; }
    function update() {
      prev.disabled = track.scrollLeft < 4;
      next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4;
    }
    prev.addEventListener('click', function () { track.scrollBy({ left: -step(), behavior: 'smooth' }); });
    next.addEventListener('click', function () { track.scrollBy({ left: step(), behavior: 'smooth' }); });
    track.addEventListener('scroll', update, { passive: true });
    update();
  });

  /* ---- Implant journey stepper ---- */
  $$('[data-journey]').forEach(function (j) {
    var steps = $$('[data-step]', j), imgs = $$('[data-step-img]', j);
    steps.forEach(function (s) {
      s.addEventListener('click', function () {
        var n = s.getAttribute('data-step');
        steps.forEach(function (x) { var on = x === s; x.classList.toggle('is-active', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
        imgs.forEach(function (i) { i.classList.toggle('is-active', i.getAttribute('data-step-img') === n); });
      });
    });
  });

  /* ---- Clinic gallery ---- */
  $$('[data-gallery]').forEach(function (g) {
    var slides = $$('[data-gal-slide]', g), thumbs = $$('[data-gal-thumb]', g), cur = 0;
    function go(n) {
      cur = (n + slides.length) % slides.length;
      slides.forEach(function (s, i) { s.classList.toggle('is-active', i === cur); });
      thumbs.forEach(function (t, i) { t.classList.toggle('is-active', i === cur); });
    }
    thumbs.forEach(function (t, i) { t.addEventListener('click', function () { go(i); }); });
    $('[data-gal-prev]', g).addEventListener('click', function () { go(cur - 1); });
    $('[data-gal-next]', g).addEventListener('click', function () { go(cur + 1); });
  });

  /* ---- Map facade: the Google iframe (and its cookies) loads only on request ---- */
  $$('[data-map-load]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var box = btn.closest('[data-map]');
      var frame = document.createElement('iframe');
      frame.src = btn.getAttribute('data-map-src');
      frame.title = 'Dentessa Dental Klinik konumu';
      frame.loading = 'lazy';
      frame.referrerPolicy = 'no-referrer-when-downgrade';
      box.replaceChildren(frame);
    });
  });

  /* ---- Blog: category chips + search filter over the article list ---- */
  var list = $('[data-blog-list]');
  if (list) {
    var cards = $$('.post-card', list), chips = $$('[data-blog-chips] .chip'), input = $('[data-blog-search]'), none = $('[data-blog-empty]');
    var cat = 'all';
    var apply = function () {
      var q = (input ? input.value : '').toLocaleLowerCase('tr').trim(), shown = 0;
      cards.forEach(function (c) {
        var ok = (cat === 'all' || c.getAttribute('data-cat') === cat) && (!q || c.getAttribute('data-text').indexOf(q) > -1);
        c.hidden = !ok; if (ok) shown++;
      });
      none.hidden = shown > 0;
    };
    chips.forEach(function (ch) {
      ch.addEventListener('click', function () {
        cat = ch.getAttribute('data-cat');
        chips.forEach(function (x) { var on = x === ch; x.classList.toggle('is-active', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
        apply();
      });
    });
    if (input) input.addEventListener('input', apply);
  }

  /* ---- Table of contents: highlight the section in view ---- */
  var toc = $('[data-toc]');
  if (toc && 'IntersectionObserver' in window) {
    var links = $$('a', toc);
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting && byId[en.target.id]) {
          links.forEach(function (a) { a.classList.remove('is-active'); });
          byId[en.target.id].classList.add('is-active');
        }
      });
    }, { rootMargin: '-20% 0px -70% 0px' });
    Object.keys(byId).forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
  }

  /* ---- Hero: the implant render lifts gently while the hero scrolls away ---- */
  var heroVis = $('[data-hero-visual]');
  if (heroVis && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        var p = Math.min(Math.max(window.scrollY / 700, 0), 1);
        heroVis.style.setProperty('--lift', p.toFixed(3));
        ticking = false;
      });
    }, { passive: true });
  }
})();
