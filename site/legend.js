// The map on the left: the numbered parts of the page that is open. It
// follows you as you scroll, and marks the part you are in. Parts that the
// tutorial has not reached yet show in gray.
// It uses the globals of app.js.
'use strict';

const rail = {
  box: null,
  parts: [],
  opened: false,  // on a narrow screen: is the list open?

  build() {
    this.box = document.createElement('aside');
    this.box.id = 'rail';
    this.box.setAttribute('aria-label', 'Parts of this page');
    this.box.onclick = e => {
      if (e.target.closest('.rail-tab')) return this.set(!this.opened);
      const a = e.target.closest('a[data-to]');
      if (!a) return;
      e.preventDefault();
      const part = document.getElementById(a.dataset.to);
      if (part && !part.hidden) {
        rampInto(part, {top: true});
        flash(part.querySelector('h2'));
        this.set(false);
      }
    };
    document.body.append(this.box);
    // A click outside, or Escape, closes the list.
    addEventListener('click', e => { if (this.opened && !this.box.contains(e.target)) this.set(false); });
    addEventListener('keydown', e => { if (e.key === 'Escape' && this.opened) this.set(false); });
    addEventListener('scroll', () => this.mark(), {passive: true});
    addEventListener('resize', () => this.mark());
  },

  // On a narrow screen the map is a tab at the left edge. It opens a list.
  set(open) {
    this.opened = open;
    this.box.classList.toggle('open', open);
    this.box.querySelector('.rail-tab')?.setAttribute('aria-expanded', open);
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
      const fresh = part.hasAttribute('data-new');
      return `<li${later ? ' class="later"' : fresh ? ' class="fresh"' : ''}><a href="#${part.id}" data-to="${part.id}">` +
        `${mark}<span>${esc(part.dataset.title)}</span>${later ? '<em>later</em>' : fresh ? '<em>new</em>' : ''}</a></li>`;
    });
    // A page with parts that are not open yet still shows them, in gray.
    this.box.hidden = this.parts.length < 2;
    this.box.innerHTML = `<button class="rail-tab" aria-expanded="${this.opened}" ` +
      'data-tip="The parts of this page">Parts</button>' +
      '<div class="rail-body"><b>On this page</b><ol>' + rows.join('') + '</ol></div>';
    this.box.classList.toggle('open', this.opened);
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
