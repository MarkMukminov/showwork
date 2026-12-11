// The guide on the Tutorial page: one task at a time, with a check mark
// when the reader does it. It uses the globals of app.js.
'use strict';

const PRACTICE_SCRIPT = 'tutorial/ebike';

// official: true leaves test mode first, because sign-offs need official values.
const STEPS = [
  {key: 'avatar', title: 'Claim your character',
    text: 'Click a character, type your name, and click <b>Claim</b>. Then click <b>Next</b>.',
    button: 'Show the characters', show: () => { location.hash = '#/me'; }},
  {key: 'math', title: 'Follow an answer back to its math',
    text: 'In the picture under <b>Answers</b>, click a box. The step opens with its equation and source.',
    show: () => point('.trace:not([hidden]) .map')},
  {key: 'trial', title: 'Try another speed',
    text: 'Change <b>Speed</b> from 20 to 30, then press Tab. This is test mode. The official values stay.',
    show: () => point('input[data-ref="tutorial/ebike:v"]')},
  {key: 'sweep', title: 'Sweep all the speeds at once',
    text: 'Click <b>Run sweep</b>. The chart shows the range at each speed.',
    show: () => point('.sweep [data-run]')},
  {key: 'comment', title: 'Call something out', official: true,
    text: 'Click <b>Comment</b> on the speed, and pick <b>Sus</b>. Point at any icon to see what it means.',
    show: () => point('#in3 [data-comment]')},
  {key: 'judge', title: 'Judge the failed check', official: true,
    text: 'The range does not match a real ride. Click <b>Accept anyway</b> and say why, or <b>Flag</b> a value.',
    show: () => point('#s4 .check')},
  {key: 'signoff', title: 'Sign off on a value', official: true,
    text: 'Click <b>Sign off</b> on gravity, and type your name. Real sign-offs are always optional.',
    show: () => point('#in2 [data-sign]')},
  {key: 'trophy', title: 'Win a trophy',
    text: 'Under <b>Practice quests</b>, click <b>Claim it</b>. Then click <b>I got it</b> and invent a result.',
    show: () => point('#practice-quests .quest')},
  {key: 'version', title: 'Make a new value official',
    text: 'Change a number under <b>Try other values</b>. Then click <b>Make these official</b>.',
    show: () => point('.testbar [data-replace], #trial .boxes')},
  {key: 'end', title: 'That is everything',
    text: 'Below are the chain and the list of icons. The old version is in the archive above them.',
    show: () => point('#practice-map')},
];

// Which step a save belongs to.
const SAVES = {flag: 'judge', accept: 'judge', found: 'trophy'};

// Open everything around an element, scroll to it, and make it blink.
function point(selector) {
  const el = document.querySelector(selector);
  if (!el) return;
  for (let d = el; d; d = d.parentElement)
    if (d.tagName === 'DETAILS') d.open = true;
  el.scrollIntoView({behavior: 'smooth', block: 'center'});
  el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
}

const tour = {
  at: 0,
  done: new Set(),
  closed: false,
  box: null,
  page: '',

  // Call on each page change.
  place(page) {
    this.page = page;
    if (!this.box) {
      if (page !== 'tutorial') return;
      this.box = document.createElement('div');
      this.box.onclick = e => this.click(e.target.closest('button')?.dataset.tour);
      document.body.append(this.box);
    }
    if (me) this.done.add('avatar');
    this.draw();
  },

  click(what) {
    if (what === 'next') this.move(1);
    else if (what === 'back') this.move(-1);
    else if (what === 'show') this.show();
    else if (what === 'close' || what === 'open') {
      this.closed = what === 'close';
      this.draw();
    }
  },

  show() {
    const step = STEPS[this.at];
    if (step.key !== 'avatar' && location.hash !== '#/tutorial') {
      location.hash = '#/tutorial';
      setTimeout(step.show, 400);
    } else step.show();
  },

  move(by) {
    this.at = Math.max(0, Math.min(STEPS.length - 1, this.at + by));
    const away = location.hash !== '#/tutorial';
    if (STEPS[this.at].official && trial[PRACTICE_SCRIPT]) {
      delete trial[PRACTICE_SCRIPT];
      if (!away) redraw();
    }
    this.draw();
    if (away) location.hash = '#/tutorial';
    if (this.at > 0) setTimeout(() => this.show(), away ? 400 : 50);
  },

  // The reader did something. key: a step name, or the type of a save.
  did(key) {
    this.done.add(SAVES[key] || key);
    if (this.box) this.draw();
  },

  draw() {
    const here = this.page === 'tutorial' || (this.page === 'me' && this.at === 0);
    this.box.hidden = !here;
    this.box.className = this.closed ? 'coach small' : 'coach';
    document.body.classList.toggle('touring', here && !this.closed);
    if (this.closed) {
      this.box.innerHTML = '<button data-tour="open">Show the guide</button>';
      return;
    }
    const step = STEPS[this.at];
    const last = this.at === STEPS.length - 1;
    const done = this.done.has(step.key);
    const pips = STEPS.slice(0, -1).map((s, i) =>
      `<i class="${this.done.has(s.key) ? 'done' : ''}${i === this.at ? ' now' : ''}"></i>`).join('');
    this.box.innerHTML =
      `<div class="count">Step ${this.at + 1} of ${STEPS.length}<span class="pips">${pips}</span>` +
      '<button data-tour="close">Hide</button></div>' +
      `<b>${step.title}${done ? ' <span class="yes">✓ Done</span>' : ''}</b><p>${step.text}</p>` +
      '<div class="acts">' +
      (this.at ? '<button data-tour="back">Back</button>' : '') +
      (last ? '<a class="button primary" href="#/">Open the real scripts</a>'
        : `<button data-tour="show">${step.button || 'Show me'}</button>` +
          `<button data-tour="next"${done ? ' class="primary"' : ''}>${done ? 'Next' : 'Skip'}</button>`) +
      '</div>';
  },
};
