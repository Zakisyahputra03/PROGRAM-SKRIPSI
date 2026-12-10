// SIPRIJA - skrip umum
(function () {
  'use strict';
  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const progress = document.getElementById('nav-progress');

  function startProgress() {
    if (!progress) return;
    progress.classList.remove('run');
    void progress.offsetWidth;
    progress.classList.add('run');
  }
  // Bila kembali lewat tombol Back (bfcache), reset indikator
  window.addEventListener('pageshow', function () {
    if (progress) progress.classList.remove('run');
    document.querySelectorAll('[data-loading][data-original]').forEach(function (btn) {
      btn.disabled = false;
      btn.innerHTML = btn.getAttribute('data-original');
    });
  });

  // Konfirmasi sebelum submit form berbahaya (hapus, batal, dll.)
  document.addEventListener('submit', function (ev) {
    const form = ev.target;
    const msg = form.getAttribute('data-confirm');
    if (msg && !window.confirm(msg)) {
      ev.preventDefault();
      return;
    }
    if (ev.defaultPrevented || !form.checkValidity()) return;
    // Indikator loading & cegah submit ganda
    const btn = form.querySelector('[data-loading]');
    if (btn) {
      btn.setAttribute('data-original', btn.innerHTML);
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>' +
        btn.getAttribute('data-loading');
    }
    if (!form.target && !form.hasAttribute('data-no-progress')) startProgress();
  });

  // Garis progres saat berpindah halaman lewat link internal
  document.addEventListener('click', function (ev) {
    const a = ev.target.closest('a[href]');
    if (!a || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    const href = a.getAttribute('href');
    if (!href || href.charAt(0) === '#' || a.target || a.hasAttribute('download') || a.hasAttribute('data-bs-toggle')) return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || /\/(export|unduh|download)|\.(xlsx|pdf|csv)$/i.test(url.pathname)) return;
    startProgress();
  });

  // Validasi sisi klien gaya Bootstrap
  document.querySelectorAll('form.needs-validation').forEach(function (form) {
    form.addEventListener('submit', function (ev) {
      if (!form.checkValidity()) {
        ev.preventDefault();
        ev.stopPropagation();
        const first = form.querySelector(':invalid');
        if (first) first.focus({ preventScroll: false });
      }
      form.classList.add('was-validated');
    }, false);
  });

  // Auto-submit filter select
  document.querySelectorAll('[data-autosubmit]').forEach(function (el) {
    el.addEventListener('change', function () { startProgress(); el.form.submit(); });
  });

  // Tombol lihat/sembunyikan password; input di luar .input-group dibungkus dulu
  document.querySelectorAll('input[type="password"]').forEach(function (inp) {
    if (!inp.parentElement.classList.contains('input-group')) {
      const wrap = document.createElement('div');
      wrap.className = 'input-group has-validation';
      let fb = inp.nextElementSibling;
      while (fb && !fb.classList.contains('invalid-feedback')) fb = fb.nextElementSibling;
      inp.parentNode.insertBefore(wrap, inp);
      wrap.appendChild(inp);
      if (fb) wrap.appendChild(fb);
    }
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'btn btn-eye';
    b.setAttribute('aria-label', 'Tampilkan password');
    b.innerHTML = '<i class="bi bi-eye"></i>';
    b.addEventListener('click', function () {
      const show = inp.type === 'password';
      inp.type = show ? 'text' : 'password';
      b.innerHTML = show ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
      b.setAttribute('aria-label', show ? 'Sembunyikan password' : 'Tampilkan password');
      inp.focus();
    });
    inp.insertAdjacentElement('afterend', b);
  });

  // Notifikasi sukses/info hilang sendiri
  document.querySelectorAll('.alert[data-autohide]').forEach(function (el) {
    if (!/alert-(success|info)/.test(el.className) || !window.bootstrap) return;
    setTimeout(function () { bootstrap.Alert.getOrCreateInstance(el).close(); }, 5000);
  });

  // Sidebar ringkas (desktop), disimpan di browser
  const toggle = document.getElementById('sb-toggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      const mini = document.documentElement.classList.toggle('sb-mini');
      try { localStorage.setItem('siprija.sidebar', mini ? 'mini' : 'full'); } catch (e) { /* abaikan */ }
      window.dispatchEvent(new Event('resize'));
    });
  }

  // Bayangan topbar saat halaman di-scroll
  const topbar = document.getElementById('topbar');
  if (topbar) {
    const onScroll = function () { topbar.classList.toggle('scrolled', window.scrollY > 4); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Tanggal di topbar
  const dateEl = document.getElementById('tb-date');
  if (dateEl) {
    dateEl.textContent = new Date().toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  }

  // Angka statistik naik perlahan (hanya bilangan bulat)
  document.querySelectorAll('[data-count]').forEach(function (el) {
    const raw = el.textContent.trim();
    const target = parseInt(raw.replace(/\./g, ''), 10);
    if (!/^[\d.]+$/.test(raw) || isNaN(target) || target === 0 || reduceMotion) return;
    const fmt = new Intl.NumberFormat('id-ID');
    const dur = 700;
    let t0 = null;
    el.textContent = '0';
    function step(t) {
      if (t0 === null) t0 = t;
      const k = Math.min(1, (t - t0) / dur);
      el.textContent = fmt.format(Math.round(target * (1 - Math.pow(1 - k, 3))));
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  });

  window.SIPRIJA = {
    csrf: function () {
      const m = document.querySelector('meta[name="csrf-token"]');
      return m ? m.content : '';
    },
    colors: { Tinggi: '#c9302c', Sedang: '#e09a12', Rendah: '#2f7d4f', Belum: '#b9b8c2', accent: '#221a5a', yellow: '#f9d300' }
  };
})();
