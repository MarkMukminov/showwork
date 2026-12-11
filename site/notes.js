// The notepad: it stays on the right side of the screen as the page scrolls.
// A person writes what to change, then copies it and the team comments for an AI.
// It uses the globals of app.js and store.js.
'use strict';

const NOTES = 'showwork-notes';  // {script id, or '' for other pages: text, _open: true or false}

const notes = {
  box: null,

  // The script that the notes belong to. Other pages share one pad.
  key() {
    const page = pageName();
    return page === 'script' ? hashPath().slice(3) : page === 'tutorial' ? PRACTICE_SCRIPT : '';
  },

  text() {
    return store.read(NOTES, {})[this.key()] || '';
  },

  isOpen() {
    return !!store.read(NOTES, {})._open;
  },

  // Call on each page change.
  place() {
    if (!this.box) this.build();
    const key = this.key();
    const pad = this.box;
    pad.querySelector('.pad-for').textContent = key ? `scripts/${key}.py` : 'all pages';
    const area = pad.querySelector('textarea');
    // A new page has new notes, even if the box has focus.
    if (this.shownFor !== key || document.activeElement !== area) area.value = this.text();
    this.shownFor = key;
    pad.querySelector('[data-pad=all]').textContent = key ? 'Copy all for an AI' : 'Copy notes and comments';
    pad.querySelector('.pad-msg').textContent = '';
    this.show();
  },

  build() {
    const pad = this.box = document.createElement('aside');
    pad.id = 'pad';
    pad.className = 'pad';
    pad.innerHTML =
      '<button class="pad-tab" data-pad="toggle" aria-expanded="false" ' +
      'data-tip="Open your notes. They stay while you scroll.">📝 Notes<i hidden></i></button>' +
      '<div class="pad-body" hidden><div class="pad-head"><b>Notes</b>' +
      '<span class="cite pad-for"></span>' +
      '<button class="pad-close" data-pad="toggle" aria-label="Close the notes">×</button></div>' +
      '<textarea class="field" rows="7" placeholder="What must change in this script? ' +
      'Write it here. Your notes stay on this computer."></textarea>' +
      '<div class="pad-acts"><button class="small" data-pad="notes">Copy my notes</button>' +
      '<button class="small" data-pad="comments">Copy the comments</button>' +
      '<button class="small primary" data-pad="all">Copy all for an AI</button></div>' +
      '<p class="cite pad-msg" role="status"></p></div>';
    pad.onclick = e => {
      const what = e.target.closest('[data-pad]')?.dataset.pad;
      if (what === 'toggle') this.set(!this.isOpen());
      else if (what) this.copy(what);
    };
    pad.querySelector('textarea').oninput = e => {
      const all = store.read(NOTES, {});
      all[this.key()] = e.target.value;
      store.write(NOTES, all);
      this.mark();
    };
    document.body.append(pad);
  },

  // A dot on the tab shows that this pad has words in it.
  mark() {
    this.box.querySelector('.pad-tab i').hidden = !this.text().trim();
  },

  set(open) {
    store.write(NOTES, {...store.read(NOTES, {}), _open: open});
    this.show();
    if (open) this.box.querySelector('textarea').focus();
  },

  show() {
    const open = this.isOpen();
    this.box.classList.toggle('open', open);
    this.box.querySelector('.pad-body').hidden = !open;
    this.box.querySelector('.pad-tab').setAttribute('aria-expanded', open);
    this.mark();
  },

  say(text) {
    const line = this.box.querySelector('.pad-msg');
    line.textContent = text;
    setTimeout(() => { if (line.textContent === text) line.textContent = ''; }, 4000);
  },

  // What each button copies. It is not an AI. It only gathers the words.
  gather(what) {
    const key = this.key();
    const mine = this.text().trim();
    const comments = () => site.comments_text(key);
    if (what === 'notes') return mine;
    if (what === 'comments') return comments();
    return [
      key ? 'Revise this showwork script. Use my notes and the team comments below.'
        : 'Use my notes and the team comments below to revise the showwork scripts.',
      'Keep the showwork format: Sheet, Equation, Source, sheet.input, sheet.step, ' +
        'and a "why" for each value. Keep each source and each quote.',
      'Never invent a source or a quote. Do not create files in records/.',
      key ? 'Show the whole new script.' : '',
      '', 'MY NOTES', mine || '(none)',
      '', 'TEAM COMMENTS', comments(),
      ...(key ? ['', 'THE SCRIPT', site.script_files(key)] : []),
    ].join('\n');
  },

  copy(what) {
    let text;
    try {
      text = this.gather(what);
    } catch (err) {
      return this.say(why(err));
    }
    if (!text.trim()) return this.say('There is nothing to copy yet.');
    const words = text.trim().split(/\s+/).length;
    const shown = () => tell('Copy this text', text);
    if (!navigator.clipboard) return shown();
    navigator.clipboard.writeText(text).then(
      () => this.say(`Copied ✓ ${words} words`), shown);
    if (what === 'all') tour.did('notes');
  },
};
