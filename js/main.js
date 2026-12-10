(function () {
  'use strict';

  try{var _l=(document.documentElement.lang||'').slice(0,2); if(_l==='ja'||_l==='ko') localStorage.setItem('mi_lang',_l);}catch(_){}

  // Liquid-glass refraction is desktop Chromium only. The filter lives in the
  // shared template; pages generated before that still get it from here.
  (function mountLiquidGlass() {
    if (!document.getElementById('liquid-refraction')) {
      var holder = document.createElement('div');
      holder.innerHTML = '<svg class="liquid-defs" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" width="0" height="0"><filter id="liquid-refraction" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.015 0.025" numOctaves="2" seed="4" result="noise"></feTurbulence><feGaussianBlur in="noise" stdDeviation="1.2" result="soft"></feGaussianBlur><feDisplacementMap in="SourceGraphic" in2="soft" scale="5" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap></filter></svg>';
      if (holder.firstChild) document.body.insertBefore(holder.firstChild, document.body.firstChild);
    }
    var wide = window.matchMedia('(min-width: 900px)');
    var reduceT = window.matchMedia('(prefers-reduced-transparency: reduce)');
    function applyRefraction() {
      var blurOk = window.CSS && CSS.supports && (CSS.supports('backdrop-filter', 'blur(8px)') || CSS.supports('-webkit-backdrop-filter', 'blur(8px)'));
      var ua = navigator.userAgent || '';
      var chromium = /Chrome|Chromium|Edg\//.test(ua) && !/OPR\//.test(ua) && !/Firefox/.test(ua) && !/iPhone|iPad|iPod/.test(ua);
      if (wide.matches && blurOk && chromium && !reduceT.matches) {
        document.documentElement.classList.add('liquid-refract');
      } else {
        document.documentElement.classList.remove('liquid-refract');
      }
    }
    applyRefraction();
    if (wide.addEventListener) {
      wide.addEventListener('change', applyRefraction);
      reduceT.addEventListener('change', applyRefraction);
    }
  })();

  // ── Hamburger / Mobile Nav ─────────────────────────────────────────────────
  const hamburger = document.getElementById('hamburger-btn');
  const mobileNav = document.getElementById('mobile-nav');
  const navOverlay = document.getElementById('nav-overlay');

  function closeNav() {
    hamburger && hamburger.classList.remove('open');
    mobileNav && mobileNav.classList.remove('open');
    navOverlay && navOverlay.classList.remove('open');
    document.body.style.overflow = '';
  }

  function toggleNav() {
    const isOpen = mobileNav && mobileNav.classList.contains('open');
    if (isOpen) {
      closeNav();
    } else {
      hamburger && hamburger.classList.add('open');
      mobileNav && mobileNav.classList.add('open');
      navOverlay && navOverlay.classList.add('open');
      document.body.style.overflow = 'hidden';
    }
  }

  if (hamburger) hamburger.addEventListener('click', toggleNav);
  if (navOverlay) navOverlay.addEventListener('click', closeNav);

  // Close nav on link tap
  if (mobileNav) {
    mobileNav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', closeNav);
    });
  }

  // ── Cookie Banner ──────────────────────────────────────────────────────────
  const cookieBanner = document.getElementById('cookie-banner');
  const cookieAccept = document.getElementById('cookie-accept');
  const COOKIE_KEY = 'mi_cookie_consent';

  function setCookieConsent() {
    try {
      localStorage.setItem(COOKIE_KEY, '1');
    } catch (_) {}
    if (cookieBanner) cookieBanner.classList.remove('show');
  }

  if (cookieBanner) {
    try {
      const hasConsent = localStorage.getItem(COOKIE_KEY);
      if (!hasConsent) {
        setTimeout(function () {
          cookieBanner.classList.add('show');
        }, 800);
      }
    } catch (_) {}
  }

  if (cookieAccept) cookieAccept.addEventListener('click', setCookieConsent);

  // ── Intersection Observer – animate-on-scroll ──────────────────────────────
  var ioOptions = { threshold: 0.1, rootMargin: '0px 0px -40px 0px' };

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, ioOptions);

  document.querySelectorAll('.animate-on-scroll').forEach(function (el) {
    observer.observe(el);
  });

  // Stagger parent containers
  var staggerObserver = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        staggerObserver.unobserve(entry.target);
      }
    });
  }, { threshold: 0.05 });

  document.querySelectorAll('.stagger-children').forEach(function (el) {
    staggerObserver.observe(el);
  });

  // ── Contact form (no-op handler) ───────────────────────────────────────────
  var contactForm = document.getElementById('contact-form');
  if (contactForm) {
    contactForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var btn = contactForm.querySelector('.submit-btn');
      if (btn) {
        btn.textContent = btn.getAttribute('data-success') || 'Sent';
        btn.disabled = true;
      }
    });
  }

  // ── PWA: service worker + install prompt ───────────────────────────────────
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('../sw.js').catch(function () {});
    });
  }

  var deferredPrompt = null;
  var isKo = (document.documentElement.lang || 'ko').indexOf('ja') !== 0;
  var INSTALL_LABEL = isKo ? '📲 앱 설치' : '📲 アプリをインストール';

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferredPrompt = e;
    showInstallButton();
  });

  function showInstallButton() {
    if (document.getElementById('pwa-install-btn')) return;
    var btn = document.createElement('button');
    btn.id = 'pwa-install-btn';
    btn.className = 'pwa-install-btn';
    btn.textContent = INSTALL_LABEL;
    btn.addEventListener('click', function () {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      deferredPrompt.userChoice.finally(function () {
        deferredPrompt = null;
        btn.remove();
      });
    });
    document.body.appendChild(btn);
  }

  window.addEventListener('appinstalled', function () {
    var b = document.getElementById('pwa-install-btn');
    if (b) b.remove();
  });
})();
