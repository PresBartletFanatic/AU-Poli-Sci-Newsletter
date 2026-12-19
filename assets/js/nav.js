(() => {
  const toggle = document.querySelector('[data-nav-toggle]');
  const nav = document.getElementById('site-nav');
  if (!toggle || !nav) return;

  toggle.addEventListener('click', () => {
    const isOpen = nav.hasAttribute('hidden') === false;
    if (isOpen) {
      nav.setAttribute('hidden', '');
      toggle.setAttribute('aria-expanded', 'false');
    } else {
      nav.removeAttribute('hidden');
      toggle.setAttribute('aria-expanded', 'true');
    }
  });

  // Close the menu when a link is chosen or the viewport widens past mobile.
  nav.addEventListener('click', (e) => {
    if (e.target.tagName === 'A') {
      nav.setAttribute('hidden', '');
      toggle.setAttribute('aria-expanded', 'false');
    }
  });

  const mq = matchMedia('(min-width: 721px)');
  const syncToViewport = () => {
    if (mq.matches) {
      nav.removeAttribute('hidden');
      toggle.setAttribute('aria-expanded', 'false');
    } else {
      nav.setAttribute('hidden', '');
    }
  };
  mq.addEventListener('change', syncToViewport);
  syncToViewport();
})();
