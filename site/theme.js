// The light theme and the dark sepia theme. This runs in the head of the page,
// before the first paint, so a dark page never flashes white.
// The site follows the computer until a person clicks the switch. The choice stays
// in this browser. A choice that is the same as the computer's follows it again.
'use strict';

const theme = {
  KEY: 'showwork-theme',
  system: matchMedia('(prefers-color-scheme: dark)'),

  now() {
    let chosen = null;
    try { chosen = localStorage.getItem(this.KEY); } catch { /* private window */ }
    return chosen === 'dark' || chosen === 'light' ? chosen : this.system.matches ? 'dark' : 'light';
  },

  // The colors come from style.css. A canvas has no CSS, so it listens for "theme".
  show(name = this.now()) {
    document.documentElement.dataset.theme = name;
    const button = document.getElementById('theme');
    if (button) {
      const words = name === 'dark' ? 'Use the light theme' : 'Use the dark sepia theme';
      button.dataset.tip = words;
      button.setAttribute('aria-label', words);
    }
    document.dispatchEvent(new Event('theme'));
  },

  flip() {
    const next = this.now() === 'dark' ? 'light' : 'dark';
    try {
      if ((next === 'dark') === this.system.matches) localStorage.removeItem(this.KEY);
      else localStorage.setItem(this.KEY, next);
    } catch { /* private window: it lasts until the reload */ }
    this.show(next);
  },

  // Run something with the light colors, for a picture that goes into a report.
  // Nothing shows on the screen, because the browser paints only after it ends.
  inLight(work) {
    const root = document.documentElement, before = root.dataset.theme;
    root.dataset.theme = 'light';
    try { return work(); } finally { root.dataset.theme = before; }
  },
};

theme.show();
theme.system.addEventListener('change', () => theme.show());
addEventListener('storage', e => { if (e.key === theme.KEY) theme.show(); });  // another tab
document.addEventListener('DOMContentLoaded', () => {
  theme.show();  // now the button is there, and can say what it does
  document.getElementById('theme').onclick = () => theme.flip();
});
