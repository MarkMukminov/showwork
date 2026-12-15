// Click on words that come from a script, and edit them in place.
// Python marks them with data-w (the place), data-old (the words of the script),
// and data-script. See showwork_words.py. No number or equation changes here.
// It uses the globals of app.js, store.js, and manage.js.
'use strict';

const oneLine = text => String(text).replace(/\s+/g, ' ').trim();

// The browser draws the figures, so it marks their words itself.
function markWords(card, figure) {
  if (!figure.words) return;
  for (const el of card.querySelectorAll('.draw th, .draw td, .draw svg text.title, .draw .chart-key span')) {
    const text = el.textContent;
    const hit = figure.words.find(([now]) => text === now || text.startsWith(`${now} (`));
    if (!hit) continue;
    const [now, place, old] = hit;
    Object.assign(el.dataset, {w: place, old, now, script: figure.script});
    el.classList.add('w');
    el.setAttribute('tabindex', '0');
  }
}

const wordsBox = {
  box: null,
  on: null,  // the words that the box edits

  open(el) {
    this.close();
    const on = this.on = {el, place: el.dataset.w, old: el.dataset.old,
      script: el.dataset.script, now: el.dataset.now ?? el.textContent};
    const box = this.box = document.createElement('div');
    box.className = 'words-box';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', 'Edit these words');
    const changed = oneLine(on.now) !== oneLine(on.old);
    box.innerHTML = '<textarea aria-label="Words"></textarea>' +
      (changed ? `<p class="cite">The script says: ${esc(on.old)}</p>` : '') +
      '<p class="err" role="status"></p><div class="acts">' +
      '<button type="button" class="small primary" data-words="save">Save</button>' +
      '<button type="button" class="small" data-words="cancel">Cancel</button>' +
      (changed ? '<button type="button" class="small" data-words="back">Put the original back</button>' : '') +
      '</div><p class="cite">Enter saves. Escape cancels. The script file does not change.</p>';
    const area = box.querySelector('textarea');
    area.value = on.now;
    area.onkeydown = e => {
      if (e.key === 'Enter' && !e.isComposing) {
        e.preventDefault();
        this.save(area.value);
      }
    };
    box.onkeydown = e => {
      if (e.key !== 'Escape') return;
      e.preventDefault();
      e.stopPropagation();
      this.close(true);
    };
    box.onclick = e => {
      const what = e.target.closest('[data-words]')?.dataset.words;
      if (what === 'save') this.save(area.value);
      else if (what === 'back') this.save(on.old);
      else if (what === 'cancel') this.close(true);
    };
    document.body.append(box);

    // Put the box on the words, inside the window.
    const at = el.getBoundingClientRect();
    const wide = document.documentElement.clientWidth;
    const width = Math.min(Math.max(at.width + 60, 300), wide - 16, 560);
    box.style.width = `${width}px`;
    box.style.left = `${Math.max(8, Math.min(at.left - 9, wide - width - 8)) + scrollX}px`;
    box.style.top = `${at.top - 9 + scrollY}px`;
    area.rows = 1;
    area.style.height = `${area.scrollHeight + 2}px`;
    area.focus();
    area.select();
  },

  close(back = false) {
    this.box?.remove();
    if (back && this.on?.el.isConnected) this.on.el.focus({preventScroll: true});
    this.box = this.on = null;
  },

  // An empty box, or the words of the script, put the original back.
  save(typed) {
    const {place, old, script, now} = this.on;
    const text = oneLine(typed) || oneLine(old);
    if (text === oneLine(now)) return this.close(true);
    const reason = place.startsWith('why:');  // a reason has its own record type
    const fields = reason
      ? {item: place.slice(4), text: text === oneLine(old) ? '' : text, name: myName()}
      : {slot: place, old, text, name: myName()};
    let made;
    try {
      made = site.new_record(reason ? 'reason' : 'words', script, JSON.stringify(fields));
    } catch (err) {
      this.box.querySelector('.err').textContent = why(err);
      return;
    }
    this.close();
    // The page draws again. Keep each part that the reader had open.
    const open = [...view.querySelectorAll('details')].map(d => d.open);
    send(made);
    view.querySelectorAll('details').forEach((d, i) => { if (open[i]) d.open = true; });
  },
};

// This runs before the other click handlers. So a click on the words edits them,
// and a click on the rest of the row still opens it. A link stays a link.
function wordsAt(target) {
  const el = target.closest?.('[data-w]');
  return el && view.contains(el) && !el.closest('a') ? el : null;
}

for (const type of ['click', 'keydown'])
  addEventListener(type, e => {
    if (type === 'keydown' && e.key !== 'Enter') return;
    const el = wordsAt(e.target);
    if (!el) return;
    e.preventDefault();
    e.stopPropagation();
    wordsBox.open(el);
  }, true);

// A click somewhere else closes a box that holds no new words.
addEventListener('pointerdown', e => {
  const box = wordsBox.box;
  if (box && !box.contains(e.target) &&
      box.querySelector('textarea').value === wordsBox.on.now) wordsBox.close();
}, true);
addEventListener('hashchange', () => wordsBox.close());
