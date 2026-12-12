// The tutorial: a short story on the e-bike script, one step at a time.
// You import your script, read your answer, and send it to a friend. Two days
// later the friend says the range looks wrong, and you find out why.
//
// Each step dims the page, except the part to look at, and puts its words
// beside that part. A thin bar at the top shows how far you are. The parts of
// the page open one by one, as the story reaches them.
// It uses the globals of app.js, store.js, and notes.js.
'use strict';

const PRACTICE_SCRIPT = 'tutorial/ebike';
const PRACTICE_FILE = `scripts/${PRACTICE_SCRIPT}.py`;
const TOUR_VERSION = 2;  // a save of an older tutorial starts over

const CHAPTERS = ['Your script', 'Two days later', 'Find out why', 'Wrap up'];

// key: what the reader must do (tour.did). chapter: an index in CHAPTERS.
// target: what the step points at (CSS selectors, the first one found wins).
// unlock: the parts of the page (section ids) that open at this step.
// todo: the things to do, as [key, words, where, optional]. Each one checks itself off when the
//   reader does it. When all of them are done, the guide moves on by itself after a short pause.
//   An optional one shows, but the step does not wait for it.
// free: there is nothing to do, so Next is the main button.
// explore: no pointing until the reader asks for a hint.
// official: leave test mode first. page: the step is on that page.
const STEPS = [
  // ---------------------------------------------------------------- 1
  {key: 'import', todo: [['import:download', 'Download ebike.py', ['.steps-list a[download]']],
      ['import:drop', 'Drop the file in the box', ['#drop']],
      ['import:open', 'Click <b>Open the page</b>', ['.scan-done .acts']]], chapter: 0, title: 'Import your e-bike script',
    text: 'You wrote <b>ebike.py</b> to see if your e-bike gets you to class and back. ' +
      'Download it, and drop it in the box. Watch showwork read it. Then click <b>Open the page</b>.',
    target: ['.scan-done .acts', '.scan', '.steps-list', '#drop']},
  {key: 'answer', chapter: 0, free: true, unlock: ['answers'], title: 'Read your answer',
    text: 'One charge takes you about <b>73 km</b>. That is 4.5 round trips to class. ' +
      'Each answer is a button.',
    target: ['#answers .results']},
  {key: 'math', todo: [['math', 'Click a box in the map']], chapter: 0, unlock: ['steps'], title: 'Where does 73 km come from?',
    text: 'The map shows what feeds the range. Click a box. Its step opens with the equation and its source.',
    target: ['.trace:not([hidden]) .map']},
  {key: 'figures', todo: [['figures', 'Drag the 3D surface to turn it']], chapter: 0, unlock: ['figures'], title: 'Turn a 3D plot',
    text: 'Under <b>Figures</b>, drag the surface to turn it. Point at it to read a number. ' +
      'Each figure has a table of its numbers.',
    target: ['#figures .plot3d']},
  {key: 'trial', todo: [['trial', 'Change Speed to 30']], chapter: 0, unlock: ['experiment'], title: 'Would a faster ride still make it?',
    text: 'Change <b>Speed</b> from 20 to 30, and press Tab. Each answer moves. ' +
      'This is test mode: the official values stay as they are.',
    target: ['input[data-ref="tutorial/ebike:v"]']},
  {key: 'send', chapter: 0, free: true, title: 'Send it to a friend',
    text: 'Your page is done. On the real pages, the yellow <b>Share</b> button sends your work to ' +
      'your team. Say that you sent this page to your friend Sam.',
    next: 'Send it to Sam'},
  // ---------------------------------------------------------------- 2
  {key: 'friend', chapter: 1, free: true, official: true, unlock: ['summary', 'talk'],
    title: 'Two days later, Sam writes back', next: 'Open my page'},
  {key: 'callout', todo: [['callout', 'Click <b>Sus</b>']], chapter: 1, title: 'Read what Sam left on your page',
    text: 'The page now says that a check failed. Under it are Sam’s callouts. ' +
      'Click <b>Sus</b> to jump to the range.',
    target: ['#summary .callouts', '#summary']},
  // ---------------------------------------------------------------- 3
  {key: 'check', todo: [['check', 'Open the failed check']], chapter: 2, explore: true, title: 'What did Sam’s check find?',
    text: 'Sam’s check compares your range with a real ride. How far apart are they?',
    hint: 'The red line at the top names the check. Click it, and read the numbers.',
    target: ['#summary .verdict']},
  {key: 'assume', chapter: 2, explore: true, free: true, title: 'Is the math wrong, or the picture?',
    text: 'Each step computes what its equation says. So what does the script assume that a real ' +
      'ride to class does not do?',
    hint: 'Open a step and read its <b>Assumes</b> line. Then look at the last figure: the route.',
    target: ['#figures .figure:last-of-type']},
  {key: 'sweep', todo: [['sweep', 'Run a sweep']], chapter: 2, explore: true, title: 'What would give 50 km?',
    text: 'Sam got about 50 km. Which speed, mass, or tire factor would give that?',
    hint: 'Open <b>Sweep</b>, keep the range as the answer, and click <b>Run sweep</b>. ' +
      'For a 3D surface, add a second input.',
    target: ['.sweep [data-run]', '#sweep']},
  {key: 'reply', todo: [['autosave', 'Type a comment, reload the page, and see your text come back', null, true],
      ['reply', 'Save the comment']], chapter: 2, explore: true, official: true, title: 'Answer Sam',
    text: 'Write Sam a reply on the range. Before you save it, reload the page. Your text is not lost.',
    hint: 'Open the range step, and click <b>Comment</b>. Type, then click <b>Reload the page</b>. ' +
      'Click <b>Comment</b> again: your text is back. Now save it.',
    extra: {key: 'reload', label: 'Reload the page'},
    target: ['#walk #s4 [data-comment]', '#walk #s4']},
  {key: 'judge', todo: [['judge', 'Accept the check, or flag a value']], chapter: 2, explore: true, official: true, title: 'Decide about the failed check',
    text: 'Is the script wrong, or is the check unfair for a flat-road model? Say so on the page.',
    hint: 'Click <b>Accept anyway</b> on the check and give your reason. Or click <b>Flag</b> on a ' +
      'value that you no longer trust.',
    target: ['#walk #s4 .check', '#walk #s4']},
  {key: 'quest', todo: [['claim', 'Claim the quest', ['#practice-quests [data-claim]']],
      ['found', 'Give a result', ['#practice-quests [data-found]']]], chapter: 2, explore: true, unlock: ['practice-quests'],
    title: 'Measure a guess instead',
    text: 'The rolling resistance is only a guess. The team can ask for a real number, and you can bring it.',
    hint: 'Under <b>Practice quests</b>, click <b>Claim it</b>. Then click <b>I got it</b>, and invent ' +
      'a coast-down result.',
    target: ['#practice-quests .quest', '#practice-quests']},
  {key: 'version', todo: [['version', 'Make the new value official']], chapter: 2, explore: true, unlock: ['versions'], title: 'Make your number official',
    text: 'Put your measured number in the script, and replace the official values.',
    hint: 'Click <b>Try it in the script</b> on your result, or change a number under ' +
      '<b>Try other values</b>. Then click <b>Make these official</b>.',
    target: ['.testbar [data-replace]', '#practice-quests [data-try]', '#trial']},
  {key: 'signoff', todo: [['signoff', 'Sign off on gravity']], chapter: 2, explore: true, official: true, title: 'Sign off on what you checked',
    text: 'You checked gravity yourself. Put your name on it. Sign-offs are always optional.',
    hint: 'Open gravity under <b>Starting values</b>, and click <b>Sign off</b>.',
    target: ['#walk #in2 [data-sign]', '#walk #in2']},
  {key: 'notes', todo: [['notes', 'Click <b>Copy all for an AI</b>']], chapter: 2, title: 'Write what the script needs',
    text: 'The next fix is for the code: hills and stops. Write it in <b>Notes</b>. ' +
      'Then click <b>Copy all for an AI</b>. You get your notes, the comments, and the code.',
    target: ['#pad textarea', '#pad'], show: () => notes.set(true)},
  {key: 'report', todo: [['report', 'Post a bug report']], chapter: 2, unlock: ['practice-reports'], title: 'Report a bug in showwork',
    text: 'If showwork itself does something wrong, click <b>Report a bug</b>. ' +
      'You can post as yourself or as anonymous.',
    target: ['#practice-reports [data-report]']},
  // ---------------------------------------------------------------- 4
  {key: 'avatar', todo: [['avatar', 'Claim a character']], chapter: 3, page: 'me', title: 'Last: claim your character',
    text: 'Your name and character show on each comment and sign-off. Click a character, type ' +
      'your name, and click <b>Claim</b>.',
    target: ['.roster']},
  {key: 'end', chapter: 3, free: true, unlock: ['data', 'practice-map', 'icons'], title: 'That is the whole loop',
    text: 'You ran a script, shared it, got checked, found out why, and fixed it. On the real ' +
      'pages your work saves by itself, and the yellow <b>Share</b> button sends it to your team. ' +
      'At the bottom: how scripts feed each other, and what each icon means.',
    target: ['#practice-map']},
];

// Which step a save belongs to.
const SAVES = {flag: 'judge', accept: 'judge', comment: 'reply'};

// The parts of a page that the tutorial opens one by one. Others always show.
const STAGED = new Set(STEPS.flatMap(s => s.unlock || []));

// ---------------------------------------------------------------- the script on disk

// Before Sam's change, the reader's copy of the script has no check from Sam.
let written = null;
function storyFiles() {
  const full = fromTeam.get(PRACTICE_FILE);
  if (full === undefined || typeof site === 'undefined' || !site) return;
  const want = tour.friendHere() ? full : site.first_version(full);
  if (want !== written) {
    writeFile(PRACTICE_FILE, want);
    written = want;
  }
}

// ---------------------------------------------------------------- where to point

function visible(el) {
  if (!el || !el.isConnected || el.closest('[hidden]')) return false;
  const r = el.getBoundingClientRect();
  return r.width > 0 || r.height > 0;
}

function findTarget(step) {
  // The first thing on the list that is not done has its own target.
  const next = (step.todo || []).find(([key]) => !tour.done.has(key));
  for (const selector of [...(next?.[2] || []), ...(step.target || [])]) {
    const el = [...document.querySelectorAll(selector)].find(visible);
    if (el) return el;
  }
  return null;
}

// Open everything around an element, and scroll to it.
function bringIntoView(el) {
  for (let d = el; d; d = d.parentElement)
    if (d.tagName === 'DETAILS') d.open = true;
  const r = el.getBoundingClientRect();
  if (r.top < 70 || r.bottom > innerHeight - 40)
    el.scrollIntoView({behavior: 'smooth', block: r.height > innerHeight * 0.6 ? 'start' : 'center'});
}

// ---------------------------------------------------------------- the guide

const tour = {
  at: 0,
  done: new Set(),
  closed: false,
  all: false,        // the reader asked to see the whole page
  hinted: false,     // the reader asked for a hint on this step
  counting: -1,      // the step that is about to move on by itself
  stay: false,       // the reader asked to stay on that step
  timer: 0,
  page: '',
  card: null, spot: null, bar: null,

  load() {
    const saved = store.read(TOUR, {});
    if (saved.v !== TOUR_VERSION) return;
    this.at = Math.max(0, Math.min(saved.at || 0, STEPS.length - 1));
    this.done = new Set(saved.done || []);
    this.closed = !!saved.closed;
    this.all = !!saved.all;
  },

  save() {
    store.write(TOUR, {v: TOUR_VERSION, at: this.at, done: [...this.done],
      closed: this.closed, all: this.all});
  },

  step() { return STEPS[this.at]; },
  friendHere() { return this.step().chapter >= 1; },
  last() { return this.at === STEPS.length - 1; },

  build() {
    this.card = document.createElement('div');
    this.card.className = 'coach';
    this.card.onclick = e => this.click(e.target.closest('[data-tour]')?.dataset.tour);
    this.spot = document.createElement('div');
    this.spot.className = 'spot';
    this.spot.hidden = true;
    this.bar = document.createElement('div');
    this.bar.className = 'tour-bar';
    this.bar.innerHTML = CHAPTERS.map(() => '<span><i></i></span>').join('');
    document.body.append(this.spot, this.card, this.bar);
    addEventListener('keydown', e => {
      if (e.key === 'Escape' && !dialog.open && this.here() && !this.closed) this.click('close');
    });
    requestAnimationFrame(() => this.frame());
  },

  here() {
    return this.page === 'tutorial' || this.page === this.step().page;
  },

  // Call on each page change.
  place(page) {
    this.page = page;
    if (!this.card) {
      if (page !== 'tutorial') return;
      this.build();
    }
    if (me && !this.done.has('avatar')) this.did('avatar');
    this.apply();
    this.draw();
  },

  // Show the parts of the page that the story reached. Hide the rest.
  apply() {
    if (!onTutorial()) return;
    const open = new Set();
    for (const s of STEPS.slice(0, this.at + 1)) for (const id of s.unlock || []) open.add(id);
    for (const part of view.querySelectorAll('section.stn')) {
      const shut = !this.all && STAGED.has(part.id) && !open.has(part.id);
      part.hidden = shut;
      part.toggleAttribute('data-later', shut);
    }
    rail.draw();
  },

  click(what) {
    if (what === 'next') this.move(1);
    else if (what === 'back') this.move(-1);
    else if (what === 'stay') {
      clearTimeout(this.timer);
      this.stay = true;
      this.counting = -1;
      this.draw();
    }
    else if (what === 'show') this.show();
    else if (what === 'hint') { this.hinted = true; this.draw(); this.show(); }
    else if (what === 'reload') location.reload();
    else if (what === 'all') { this.all = !this.all; this.apply(); this.draw(); }
    else if (what === 'close' || what === 'open') {
      this.closed = what === 'close';
      this.draw();
    }
  },

  // Go to the page of the step, and point at its target.
  show() {
    const step = this.step();
    const target = `#/${step.page || 'tutorial'}`;
    const go = () => {
      step.show?.();
      const el = findTarget(step);
      if (el) bringIntoView(el);
    };
    if (location.hash !== target) {
      location.hash = target;
      setTimeout(go, 400);
    } else setTimeout(go, 30);
  },

  move(by) {
    clearTimeout(this.timer);
    this.counting = -1;
    this.stay = false;
    const before = this.step();
    // Moving on from the first step brings in a copy of the script.
    if (by > 0 && before.key === 'import') store.write(IMPORTED, true);
    this.at = Math.max(0, Math.min(STEPS.length - 1, this.at + by));
    this.hinted = false;
    const step = this.step();
    if (this.last()) this.all = true;
    const target = `#/${step.page || 'tutorial'}`;
    const away = location.hash !== target;
    // Sam's change comes in with chapter 2, and goes out again on Back.
    let again = (before.chapter >= 1) !== (step.chapter >= 1) || !!view.querySelector('#drop, .scan');
    if (step.official && trial[PRACTICE_SCRIPT]) {
      delete trial[PRACTICE_SCRIPT];
      again = true;
    }
    this.save();
    if (away) location.hash = target;
    else if (again && onTutorial()) {
      redraw();
      this.apply();
    } else this.apply();
    this.draw();
    if (step.target && (!step.explore || this.hinted)) this.show();
    else if (!away) scrollTo({top: 0, behavior: 'smooth'});
  },

  // The reader did something. key: a thing on a todo list, or the type of a save.
  did(key) {
    key = SAVES[key] || key;
    const step = this.step();
    const was = this.done.has(step.key);
    this.done.add(key);
    if (key === 'import:drop') this.done.add('import:download');  // the reader had the file
    for (const s of STEPS)
      if (s.todo && s.todo.every(([k, , , optional]) => optional || this.done.has(k))) this.done.add(s.key);
    this.save();
    // The last thing on the list is done: move on by itself, after a short pause.
    if (!was && this.done.has(step.key) && !step.free && this.card && this.here()) this.auto();
    else if (this.card) this.draw();
  },

  // Show that the step is done, then go to the next one.
  auto() {
    clearTimeout(this.timer);
    this.stay = false;
    this.counting = this.at;
    this.pause = this.step().key === 'import' ? 1300 : 2600;  // milliseconds
    const go = () => {
      if (this.counting !== this.at || this.stay) return;
      if (dialog.open) { this.timer = setTimeout(go, 600); return; }  // wait until it closes
      this.move(1);
    };
    this.timer = setTimeout(go, this.pause);
    this.draw();
  },

  // The words of the friend step: Sam's message, and Sam's change to the code.
  friendText() {
    const full = fromTeam.get(PRACTICE_FILE) || '';
    let change = '';
    try { change = site.sams_change(full); } catch { /* only the message */ }
    return '<div class="sam"><div class="sam-msg">' + site.face_of('Sam') +
      '<p><b>Sam:</b> I rode your bike to class all week. The battery died after about 50 km, ' +
      'not 73. Something looks sus. I added a check to your script and left notes on your page.</p></div>' +
      (change ? '<p class="cite">Sam’s change to ebike.py:</p>' +
        `<pre class="sam-code">${esc(change)}</pre>` : '') + '</div>';
  },

  draw() {
    if (!this.card) return;
    this.save();
    const here = this.here();
    const step = this.step();
    this.card.hidden = !here;
    this.bar.hidden = !here;
    document.body.classList.toggle('touring', here && !this.closed);

    // The bar at the top: one part for each chapter.
    const parts = this.bar.querySelectorAll('i');
    CHAPTERS.forEach((_, c) => {
      const all = STEPS.map((s, i) => [s, i]).filter(([s]) => s.chapter === c);
      const gone = all.filter(([s, i]) => i < this.at || (i === this.at && this.done.has(s.key))).length;
      parts[c].style.width = `${100 * gone / all.length}%`;
      parts[c].parentElement.classList.toggle('now', c === step.chapter);
    });

    if (this.closed) {
      this.card.className = 'coach small';
      this.card.innerHTML = '<button data-tour="open">Show the guide</button>';
      return;
    }
    const done = this.done.has(step.key);
    const ready = done || step.free;
    const pointing = step.target && (!step.explore || this.hinted);
    const words = step.key === 'friend' ? this.friendText() : `<p>${step.text}</p>`;
    const hint = step.hint && this.hinted ? `<p class="hint"><b>Hint:</b> ${step.hint}</p>` : '';
    const list = step.todo
      ? '<ul class="todo">' + step.todo.map(([k, t, , optional]) =>
        `<li class="${this.done.has(k) ? 'yes' : ''}"><i></i><span>${t}${optional && !this.done.has(k) ? ' <em>(optional)</em>' : ''}</span></li>`).join('') + '</ul>'
      : '';
    const going = this.counting === this.at;
    const status = going
      ? '<p class="going"><b>✓ Step done.</b> The next step starts in a moment.</p>' +
        `<div class="auto"><i style="animation-duration:${this.pause}ms"></i></div>`
      : '';
    const next = this.last() ? '<a class="button primary" href="#/">Open the real scripts</a>'
      : ready ? `<button data-tour="next" class="primary">${going ? 'Next step now' : (step.next || 'Next step')} →</button>`
      : '<button data-tour="next" class="skip">Skip this step</button>';
    this.card.className = 'coach' + (this.card.classList.contains('beside') ? ' beside' : '');
    this.card.innerHTML =
      `<div class="count"><span>Chapter ${step.chapter + 1} of ${CHAPTERS.length} · ${CHAPTERS[step.chapter]}</span>` +
      `<span class="n">${this.at + 1} / ${STEPS.length}</span>` +
      '<button data-tour="close" data-tip="Hide the guide. Esc does the same.">Hide</button></div>' +
      `<b class="title">${step.title}${done ? ' <span class="yes">✓ Done</span>' : ''}</b>${words}${list}${hint}${status}` +
      '<div class="acts">' +
      (this.at ? '<button data-tour="back">Back</button>' : '') +
      (step.hint && !this.hinted ? '<button data-tour="hint">Need a hint?</button>' : '') +
      (pointing ? '<button data-tour="show">Show me</button>' : '') +
      (step.extra ? `<button data-tour="${step.extra.key}">${step.extra.label}</button>` : '') +
      (going ? '<button data-tour="stay">Stay here</button>' : '') +
      next + '</div>' +
      (this.page === 'tutorial' && !this.last()
        ? `<button class="tour-all" data-tour="all">${this.all ? 'Hide the parts that come later' : 'Show the whole page'}</button>` : '');
  },

  // Each frame: dim the page around the target, and put the card beside it.
  frame() {
    requestAnimationFrame(() => this.frame());
    const card = this.card;
    if (card.hidden || this.closed || dialog.open) {
      this.spot.hidden = true;
      card.classList.remove('beside');
      card.style.left = card.style.top = '';
      return;
    }
    const step = this.step();
    const el = (!step.explore || this.hinted) && findTarget(step);
    const r = el && el.getBoundingClientRect();
    const seen = r && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
    this.spot.hidden = !seen;
    if (!seen) {
      card.classList.remove('beside');
      card.style.left = card.style.top = '';
      return;
    }
    const pad = 6;
    Object.assign(this.spot.style, {left: `${r.left - pad}px`, top: `${r.top - pad}px`,
      width: `${r.width + 2 * pad}px`, height: `${r.height + 2 * pad}px`});
    // Right, left, below, above. If none fits, the card stays at the bottom.
    const w = card.offsetWidth, h = card.offsetHeight, m = 16, top = 12;
    const clampX = x => Math.max(m, Math.min(x, innerWidth - w - m));
    const clampY = y => Math.max(top + m, Math.min(y, innerHeight - h - m));
    const spots = [
      [r.right + pad + m, clampY(r.top), r.right + pad + m + w <= innerWidth - m],
      [r.left - pad - m - w, clampY(r.top), r.left - pad - m - w >= m],
      [clampX(r.left), r.bottom + pad + m, r.bottom + pad + m + h <= innerHeight - m],
      [clampX(r.left), r.top - pad - m - h, r.top - pad - m - h >= top + m],
    ];
    const fit = spots.find(s => s[2]);
    card.classList.toggle('beside', !!fit);
    if (fit) {
      card.style.left = `${Math.round(fit[0])}px`;
      card.style.top = `${Math.round(fit[1])}px`;
    } else card.style.left = card.style.top = '';
  },
};

tour.load();

// Clicks that finish a step, with no save behind them.
document.addEventListener('click', e => {
  if (!onTutorial()) return;
  if (e.target.closest('a[download="ebike.py"]')) tour.did('import:download');
  if (e.target.closest('#summary .callouts .chip')) tour.did('callout');
  if (e.target.closest('#summary .verdict li')) tour.did('check');
});
