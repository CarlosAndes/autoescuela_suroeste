(() => {
  const toggle = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.main-nav');
  const header = document.querySelector('.site-header');
  if (!nav || !toggle) return;
  const links = [...nav.querySelectorAll('a[href^="#"]')];
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function setMenu(open) {
    nav.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    const icon = toggle.querySelector('i');
    if (icon) icon.className = open ? 'fa-solid fa-xmark' : 'fa-solid fa-bars';
  }
  function updateOffset() {
    const fixed = header && ['fixed', 'sticky'].includes(getComputedStyle(header).position);
    document.documentElement.style.setProperty('--nav-offset', `${(fixed ? header.getBoundingClientRect().height : 0) + 16}px`);
  }
  function markActive(hash) {
    links.forEach(link => {
      const active = link.getAttribute('href') === hash;
      link.classList.toggle('active', active);
      if (active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  function syncHash() {
    const hash = location.hash || '#inicio';
    if (links.some(link => link.getAttribute('href') === hash)) markActive(hash);
  }
  toggle.addEventListener('click', () => setMenu(!nav.classList.contains('is-open')));
  nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => setMenu(false)));
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const hash = link.getAttribute('href');
    const target = document.getElementById(hash.slice(1));
    if (!target || !links.some(item => item.getAttribute('href') === hash)) return;
    event.preventDefault();
    setMenu(false);
    updateOffset();
    markActive(hash);
    if (location.hash !== hash) history.pushState(null, '', hash);
    const behavior = reducedMotion.matches ? 'instant' : 'smooth';
    if (hash === '#inicio') window.scrollTo({ top: 0, behavior });
    else target.scrollIntoView({ behavior, block: 'start' });
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('is-open')) {
      setMenu(false);
      toggle.focus();
    }
  });
  window.addEventListener('resize', updateOffset);
  window.addEventListener('hashchange', syncHash);
  window.addEventListener('popstate', syncHash);
  if (header && 'ResizeObserver' in window) new ResizeObserver(updateOffset).observe(header);
  updateOffset();
  syncHash();
})();
