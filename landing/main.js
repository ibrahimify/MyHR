document.documentElement.classList.add('js-enabled');

const themeToggle = document.querySelector('.theme-toggle');
const themeColor = document.querySelector('meta[name="theme-color"]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const themeIcons = { sun: themeToggle.querySelector('.sun-icon'), moon: themeToggle.querySelector('.moon-icon') };
let themeIconAnimations = [];
function updateThemeControl() {
  const dark = document.documentElement.dataset.theme === 'dark';
  themeToggle.setAttribute('aria-label', dark ? 'Use light theme' : 'Use dark theme');
  themeToggle.title = dark ? 'Use light theme' : 'Use dark theme';
  themeColor.content = dark ? '#050505' : '#062f28';
}
function animateThemeIcon(toDark) {
  themeIconAnimations.forEach(animation => animation.cancel());
  themeIconAnimations = [];
  if (reducedMotion.matches || !themeIcons.sun.animate) return;
  const outgoing = toDark ? themeIcons.sun : themeIcons.moon;
  const incoming = toDark ? themeIcons.moon : themeIcons.sun;
  const timing = { duration: 420, easing: 'cubic-bezier(.22,.8,.2,1)' };
  themeIconAnimations = [
    outgoing.animate([{ opacity: 1, transform: 'rotate(0deg) scale(1)' }, { opacity: 0, transform: 'rotate(90deg) scale(.55)' }], timing),
    incoming.animate([{ opacity: 0, transform: 'rotate(-90deg) scale(.55)' }, { opacity: 1, transform: 'rotate(0deg) scale(1)' }], timing),
  ];
}
reducedMotion.addEventListener('change', () => {
  if (reducedMotion.matches) {
    themeIconAnimations.forEach(animation => animation.cancel());
    themeIconAnimations = [];
  }
});
themeToggle.addEventListener('click', () => {
  const dark = document.documentElement.dataset.theme !== 'dark';
  if (dark) document.documentElement.dataset.theme = 'dark';
  else delete document.documentElement.dataset.theme;
  animateThemeIcon(dark);
  try { localStorage.setItem('myhr-landing-theme', dark ? 'dark' : 'light'); } catch { /* The theme still works when storage is disabled. */ }
  updateThemeControl();
});
updateThemeControl();

const backToTop = document.querySelector('.back-to-top');
const footer = document.querySelector('footer');
function updateBackToTop() { backToTop.hidden = window.scrollY < 500 || footer.getBoundingClientRect().top < window.innerHeight - 16; }
window.addEventListener('scroll', updateBackToTop, { passive: true });
backToTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' }));
updateBackToTop();

const toggle = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#mobile-nav');
const mobile = window.matchMedia('(max-width: 767px)');
const menuTiming = { duration: 220, easing: 'cubic-bezier(.2,.8,.2,1)' };
let menuAnimation;
let menuRevision = 0;

async function setMenu(open, immediate = false) {
  const revision = ++menuRevision;
  menuAnimation?.cancel();
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  navigation.inert = !open;
  if (open) navigation.hidden = false;
  if (!immediate && !reducedMotion.matches && navigation.animate && !navigation.hidden) {
    const keyframes = open
      ? [{ opacity: 0, transform: 'translateY(-8px)' }, { opacity: 1, transform: 'translateY(0)' }]
      : [{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(-6px)' }];
    menuAnimation = navigation.animate(keyframes, { ...menuTiming, duration: open ? 220 : 160 });
    try { await menuAnimation.finished; } catch { /* A newer menu action replaced this one. */ }
  }
  if (revision === menuRevision && !open) navigation.hidden = true;
}

toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
navigation.addEventListener('click', event => { if (event.target.closest('a')) setMenu(false); });
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') { setMenu(false); toggle.focus(); }
});
document.addEventListener('click', event => { if (!event.target.closest('.topbar') && !navigation.hidden) setMenu(false); });
document.querySelector('.topbar').addEventListener('focusout', event => {
  if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget) && !navigation.hidden) setMenu(false);
});
function updateLayout() {
  if (!mobile.matches) setMenu(false, true);
  document.querySelector('.actions').prepend(document.querySelector(mobile.matches ? '.web-action' : '.download-action'));
}
mobile.addEventListener('change', updateLayout);
updateLayout();

const viewer = document.querySelector('.image-viewer');
const viewerImage = document.querySelector('.viewer-image');
document.querySelectorAll('[data-viewer]').forEach(link => link.addEventListener('click', event => {
  if (!viewer.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  document.querySelector('#viewer-title').textContent = `MyHR | ${link.dataset.viewer}`;
  viewerImage.src = link.href;
  viewerImage.alt = link.querySelector('img').alt;
  viewer.showModal();
  document.querySelector('.viewer-scroll').scrollTo(0, 0);
}));
document.querySelector('.viewer-close').addEventListener('click', () => viewer.close());
viewer.addEventListener('click', event => {
  if (event.target === viewer) {
    const rect = viewer.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) viewer.close();
  }
});

if ('IntersectionObserver' in window) {
  if (!reducedMotion.matches) document.documentElement.classList.add('motion-enabled');
  const reveal = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) {
      entry.target.classList.add('in-view');
      reveal.unobserve(entry.target);
    }
  }, { threshold: 0.06 });
  document.querySelectorAll('.reveal').forEach(section => reveal.observe(section));

  const links = [...document.querySelectorAll('.pill a')];
  const activeSection = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) links.forEach(link => {
      if (link.hash === `#${entry.target.id}`) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }, { rootMargin: '-15% 0px -55% 0px' });
  document.querySelectorAll('main section[id]').forEach(section => activeSection.observe(section));

  // Read only visible product sections, once per native scroll frame.
  // Touch layouts and reduced-motion mode never attach this listener.
  const desktopMotion = window.matchMedia('(min-width: 1051px) and (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
  const hero = document.querySelector('.hero-stage');
  const hierarchy = document.querySelector('.wide-shot');
  const performance = document.querySelector('.split');
  const visible = new Set();
  let pendingFrame = 0;
  const clamp = value => Math.max(0, Math.min(1, value));
  function drawScrollMotion() {
    pendingFrame = 0;
    if (!desktopMotion.matches || document.hidden) return;
    if (visible.has(hero)) {
      const bounds = hero.getBoundingClientRect();
      const progress = clamp((innerHeight - bounds.top) / (innerHeight + bounds.height));
      hero.style.setProperty('--hero-shift', `${(-14 * progress).toFixed(2)}px`);
    }
    if (visible.has(hierarchy)) {
      const bounds = hierarchy.getBoundingClientRect();
      const progress = clamp((innerHeight - bounds.top) / (innerHeight + bounds.height));
      hierarchy.style.setProperty('--hierarchy-shift', `${(-8 * progress).toFixed(2)}px`);
    }
    if (visible.has(performance)) {
      const bounds = performance.getBoundingClientRect();
      const progress = clamp((innerHeight - bounds.top) / (innerHeight + bounds.height));
      performance.style.setProperty('--performance-shift', `${(-18 * progress).toFixed(2)}px`);
    }
  }
  function queueScrollMotion() {
    if (!pendingFrame && visible.size && desktopMotion.matches) pendingFrame = requestAnimationFrame(drawScrollMotion);
  }
  const visibleProducts = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.add(entry.target);
      else visible.delete(entry.target);
    }
    queueScrollMotion();
  });
  visibleProducts.observe(hero);
  visibleProducts.observe(performance);
  visibleProducts.observe(hierarchy);
  function setScrollMotion() {
    window.removeEventListener('scroll', queueScrollMotion);
    window.removeEventListener('resize', queueScrollMotion);
    cancelAnimationFrame(pendingFrame);
    pendingFrame = 0;
    document.documentElement.classList.toggle('scroll-motion', desktopMotion.matches);
    if (desktopMotion.matches) {
      window.addEventListener('scroll', queueScrollMotion, { passive: true });
      window.addEventListener('resize', queueScrollMotion, { passive: true });
      queueScrollMotion();
    } else {
      hero.style.removeProperty('--hero-shift');
      hierarchy.style.removeProperty('--hierarchy-shift');
      performance.style.removeProperty('--performance-shift');
    }
  }
  desktopMotion.addEventListener('change', setScrollMotion);
  setScrollMotion();
}
reducedMotion.addEventListener('change', () => {
  document.documentElement.classList.toggle('motion-enabled', !reducedMotion.matches);
  if (reducedMotion.matches) setMenu(toggle.getAttribute('aria-expanded') === 'true', true);
});
