// مدونة حسان الضويحي: الوضع الليلي، البحث، التصنيف، المحتويات
(function () {
  var root = document.documentElement;

  // الوضع الليلي والنهاري
  var mode = document.querySelector('.mode');
  function setLabel() {
    if (mode) mode.setAttribute('aria-label', root.classList.contains('n') ? 'التبديل إلى الوضع النهاري' : 'التبديل إلى الوضع الليلي');
  }
  setLabel();
  if (mode) mode.addEventListener('click', function () {
    var dark = root.classList.toggle('n');
    try { localStorage.setItem('s24blog-theme', dark ? 'dark' : 'light'); } catch (e) {}
    setLabel();
  });

  // الصفحة الأولى: التصنيف والبحث
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  if (cards.length || chips.length) {
    var params = new URLSearchParams(location.search);
    var cat = params.get('c') || 'الكل';
    var input = document.querySelector('.search.big input');
    var count = document.querySelector('.count');
    var empty = document.querySelector('.empty');
    if (input && params.get('q')) input.value = params.get('q');

    function label(n) {
      if (n === 0) return 'لا كتابات';
      if (n === 1) return 'كتابة واحدة';
      if (n === 2) return 'كتابتان';
      if (n <= 10) return n + ' كتابات';
      return n + ' كتابة';
    }
    function norm(s) {
      return (s || '').toLowerCase()
        .replace(/[\u064B-\u0652\u0640]/g, '')
        .replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
    }
    function apply() {
      var q = norm(input ? input.value.trim() : '');
      var shown = 0;
      cards.forEach(function (c) {
        var ok = (cat === 'الكل' || c.getAttribute('data-cat') === cat) &&
          (!q || norm(c.getAttribute('data-text')).indexOf(q) !== -1);
        c.hidden = !ok;
        if (ok) shown++;
      });
      chips.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-cat') === cat ? 'true' : 'false'); });
      document.querySelectorAll('.sections a').forEach(function (a) {
        var u = new URL(a.href, location.href);
        var on = (u.searchParams.get('c') || 'الكل') === cat && u.pathname === location.pathname;
        a.classList.toggle('on', on);
        if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
      });
      if (count) count.textContent = label(shown);
      if (empty) empty.hidden = shown !== 0;
    }
    chips.forEach(function (b) {
      b.addEventListener('click', function () {
        cat = b.getAttribute('data-cat');
        var u = new URL(location.href);
        if (cat === 'الكل') u.searchParams.delete('c'); else u.searchParams.set('c', cat);
        history.replaceState(null, '', u);
        apply();
      });
    });
    if (input) {
      input.addEventListener('input', apply);
      input.form.addEventListener('submit', function (e) { e.preventDefault(); apply(); });
    }
    apply();
  }

  // صفحة الكتابة: إبراز القسم الحالي في المحتويات
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.toc-side a'));
  if (tocLinks.length) {
    var heads = tocLinks.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); }).filter(Boolean);
    var ticking = false;
    function mark() {
      ticking = false;
      var cur = heads[0];
      heads.forEach(function (h) { if (h.getBoundingClientRect().top < 180) cur = h; });
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) cur = heads[heads.length - 1];
      tocLinks.forEach(function (a) { a.classList.toggle('on', !!cur && a.getAttribute('href') === '#' + cur.id); });
    }
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(mark); } }, { passive: true });
    mark();
  }
})();
