// The guide on the Tutorial page: one task at a time, with a check mark
// when the reader does it. It uses the globals of app.js.
'use strict';

const PRACTICE_SCRIPT = 'tutorial/ebike';

// official: true leaves test mode first, because sign-offs need official values.
// page: the step happens on that page, not on the Tutorial page.
const STEPS = [
  {key: 'import', title: 'Import the e-bike script',
    text: 'Click <b>Download ebike.py</b>. Drop the file in the box, and watch showwork read it. Then click <b>Open the page</b>.',
    button: 'Show me', show: () => point('.steps-list a, #drop')},
  {key: 'avatar', title: 'Claim your character', page: 'me',
    text: 'Click a character, type your name, and click <b>Claim</b>. Then click <b>Next</b>.',
    button: 'Show the characters', show: () => point('.roster')},
  {key: 'math', title: 'Follow an answer back to its math',
    text: 'In the picture under <b>Answers</b>, click a box. The step opens with its equation and source.',
    show: () => point('.trace:not([hidden]) .map')},
  {key: 'figures', title: 'Turn a 3D plot',
    text: 'Under <b>Figures</b>, drag the blue surface to turn it. Point at it to read a number. Each figure has its table.',
    show: () => point('#figures .plot3d canvas')},
  {key: 'trial', title: 'Try another speed',
    text: 'Change <b>Speed</b> from 20 to 30, then press Tab. This is test mode. The official values stay.',
    show: () => point('input[data-ref="tutorial/ebike:v"]')},
  {key: 'sweep', title: 'Sweep all the speeds at once',
    text: 'Click <b>Run sweep</b>. For a 3D sweep, add another input and pick <b>a 3D surface</b>.',
    show: () => point('.sweep [data-run]')},
  {key: 'comment', title: 'Call something out', official: true,
    text: 'Click <b>Comment</b> on the speed, and pick <b>Sus</b>. Point at any icon to see what it means.',
    show: () => point('#in3 [data-comment]')},
  {key: 'autosave', title: 'Test autosave', official: true,
    text: 'Click <b>Comment</b> on gravity, and type a note. Do not save it. Click <b>Reload the page</b>. Then click <b>Comment</b> again. Your note is back.',
    extra: {key: 'reload', label: 'Reload the page'}, show: () => point('#in2 [data-comment]')},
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
  {key: 'report', title: 'Report a bug',
    text: 'Under <b>Practice reports</b>, click <b>Report a bug</b>. You can post as yourself or as anonymous.',
    show: () => point('#practice-reports [data-report]')},
  {key: 'notes', title: 'Write notes for an AI',
    text: 'Click <b>Notes</b> at the right edge. Type what you would change. Click <b>Copy all for an AI</b>. You get your notes, the team comments, and the code.',
    button: 'Open the notes', show: () => { notes.set(true); point('#pad textarea'); }},
  {key: 'end', title: 'That is everything',
    text: 'On the real pages, your work saves by itself. The yellow <b>Share</b> button at the top sends it all to your team.',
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
  at: Math.min(store.read(TOUR, {}).at || 0, STEPS.length - 1),
  done: new Set(store.read(TOUR, {}).done || []),
  closed: !!store.read(TOUR, {}).closed,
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
    else if (what === 'reload') location.reload();
    else if (what === 'close' || what === 'open') {
      this.closed = what === 'close';
      this.draw();
    }
  },

  show() {
    const step = STEPS[this.at];
    const target = `#/${step.page || 'tutorial'}`;
    if (location.hash !== target) {
      location.hash = target;
      setTimeout(step.show, 400);
    } else step.show();
  },

  move(by) {
    // Skip on the first step loads a ready copy of the e-bike script.
    if (by > 0 && STEPS[this.at].key === 'import') store.write(IMPORTED, true);
    this.at = Math.max(0, Math.min(STEPS.length - 1, this.at + by));
    const step = STEPS[this.at];
    const target = `#/${step.page || 'tutorial'}`;
    const away = location.hash !== target;
    if (step.official && trial[PRACTICE_SCRIPT]) {
      delete trial[PRACTICE_SCRIPT];
      if (!away) redraw();
    }
    this.draw();
    if (away) location.hash = target;
    setTimeout(() => this.show(), away ? 400 : 50);
  },

  // The reader did something. key: a step name, or the type of a save.
  did(key) {
    this.done.add(SAVES[key] || key);
    if (this.box) this.draw();
  },

  draw() {
    store.write(TOUR, {at: this.at, done: [...this.done], closed: this.closed});
    const here = this.page === 'tutorial' || this.page === STEPS[this.at].page;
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
          (step.extra ? `<button data-tour="${step.extra.key}">${step.extra.label}</button>` : '') +
          `<button data-tour="next"${done ? ' class="primary"' : ''}>${done ? 'Next' : 'Skip'}</button>`) +
      '</div>';
  },
};
