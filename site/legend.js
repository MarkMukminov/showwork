// The map on the left: the numbered parts of the page that is open. It
// follows you as you scroll, and marks the part you are in. Parts that the
// tutorial has not reached yet show in gray.
// It uses the globals of app.js.
'use strict';

const rail = {
  box: null,
  parts: [],

  build() {
    this.box = document.createElement('aside');
    this.box.id = 'rail';
    this.box.setAttribute('aria-label', 'Parts of this page');
    this.box.onclick = e => {
      const a = e.target.closest('a[data-to]');
      if (!a) return;
      e.preventDefault();
      const part = document.getElementById(a.dataset.to);
      if (part && !part.hidden) part.scrollIntoView({behavior: 'smooth', block: 'start'});
    };
    document.body.append(this.box);
    addEventListener('scroll', () => this.mark(), {passive: true});
    addEventListener('resize', () => this.mark());
  },

  // Call after each page is drawn.
  draw() {
    if (!this.box) this.build();
    this.parts = [...view.querySelectorAll('section.stn[data-title]')];
    let n = 0;
    const rows = this.parts.map(part => {
      const later = part.hasAttribute('data-later');
      const numbered = !!part.querySelector(':scope > h2.station') && !part.hidden;
      const mark = later ? '<i class="lock">·</i>' : numbered ? `<i>${++n}</i>` : '<i class="dot"></i>';
      return `<li${later ? ' class="later"' : ''}><a href="#${part.id}" data-to="${part.id}">` +
        `${mark}<span>${esc(part.dataset.title)}</span>${later ? '<em>later</em>' : ''}</a></li>`;
    });
    const shown = this.parts.filter(p => !p.hidden).length;
    this.box.hidden = shown < 2;
    this.box.innerHTML = '<b>On this page</b><ol>' + rows.join('') + '</ol>';
    this.mark();
  },

  // Mark the part that is at the top of the window.
  mark() {
    if (!this.box || this.box.hidden) return;
    let at = null;
    for (const part of this.parts) {
      if (part.hidden) continue;
      if (part.getBoundingClientRect().top <= 140) at = part;
    }
    if (!at) at = this.parts.find(p => !p.hidden);
    // At the very bottom, the last part is the one being read.
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4)
      at = [...this.parts].reverse().find(p => !p.hidden) || at;
    for (const a of this.box.querySelectorAll('a'))
      a.classList.toggle('on', !!at && a.dataset.to === at.id);
  },
};
