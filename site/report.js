// What a reader can do on a script page: open, trace, and follow links.
'use strict';

// Scroll with a ramp, so the reader sees which way the page goes.
let ramp = 0;
function rampTo(y) {
  cancelAnimationFrame(ramp);
  const end = Math.round(Math.max(0, Math.min(y, document.documentElement.scrollHeight - innerHeight)));
  const from = scrollY, by = end - from;
  const put = top => scrollTo({top, behavior: 'instant'});
  if (Math.abs(by) < 2 || matchMedia('(prefers-reduced-motion: reduce)').matches) return put(end);
  const takes = Math.min(1100, 400 + Math.abs(by) * 0.3);  // milliseconds
  let began;
  const move = now => {
    began ??= now;
    const t = Math.min(1, (now - began) / takes);
    put(from + by * (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2));  // slow, fast, slow
    if (t < 1) ramp = requestAnimationFrame(move);
  };
  ramp = requestAnimationFrame(move);
}

// Bring a part into view. If all of it already shows, do not move.
// top: put it at the top. under: the height that something covers at the bottom.
function rampInto(el, {top = false, under = 0} = {}) {
  const r = el.getBoundingClientRect(), room = innerHeight - under;
  if (!top && r.top >= 60 && r.bottom <= room - 20) return;
  rampTo(scrollY + (top || r.height > room * 0.7 ? r.top - 70 : r.top + r.height / 2 - room / 2));
}

// The reader's own scroll wins.
for (const type of ['wheel', 'touchstart', 'pointerdown', 'keydown'])
  addEventListener(type, () => cancelAnimationFrame(ramp), {passive: true});

// A short yellow light on the part that just opened.
function flash(el) {
  if (!el) return;
  el.classList.remove('flash');
  void el.offsetWidth;  // start the light again
  el.classList.add('flash');
  setTimeout(() => el.classList.remove('flash'), 2400);
}

function drawMath(root) {
  for (const el of root.querySelectorAll('.tex')) {
    if (window.katex) {
      katex.render(el.dataset.tex, el,
        {displayMode: 'block' in el.dataset, throwOnError: false});
    } else {
      el.textContent = el.dataset.tex;  // no internet: show the LaTeX text
    }
  }
}

// Call this after new HTML arrives.
function drawReport(root) {
  drawMath(root);
  if (typeof drawFigures === 'function') drawFigures(root);
  for (const node of root.querySelectorAll('.node')) {
    const map = node.parentElement;
    node.onmouseenter = () => {
      const chain = new Set(node.dataset.chain.split(' '));
      for (const n of map.querySelectorAll('.node'))
        n.classList.toggle('lit', chain.has(n.dataset.id));
      for (const p of map.querySelectorAll('path'))
        p.classList.toggle('lit', chain.has(p.dataset.a) && chain.has(p.dataset.b));
      map.classList.add('focus');
    };
    node.onmouseleave = () => map.classList.remove('focus');
  }
}

function go(id) {
  const target = document.getElementById(id);
  if (!target) return;
  for (let el = target; el; el = el.parentElement)
    if (el.tagName === 'DETAILS') el.open = true;
  rampInto(target, {top: true});
  flash(target);
}

function showTrace(id) {
  for (const t of document.querySelectorAll('.trace'))
    t.hidden = t.dataset.for !== id;
  for (const r of document.querySelectorAll('.result'))
    r.classList.toggle('selected', r.dataset.trace === id);
}

// A small label that says what an icon or symbol is.
// It shows on hover, on keyboard focus, and on a tap.
const bubble = document.createElement('div');
bubble.className = 'bubble';  // the charts use the name 'tip'
bubble.setAttribute('role', 'tooltip');
bubble.hidden = true;

// Lines that start with these words get a color.
const TIP_KINDS = [['Not verified', 'warn'], ['Signed off by', 'ok'], ['Quest', 'quest'],
  ['Fudge factor', 'warn'], ['Where from', 'soft']];
const TIP_ROWS = 12;  // a longer list ends with a count

// A tip of one line is plain. In a longer one each line is a fact, and a line
// with a tab is a name and its value. Only text goes in, never HTML.
function fillTip(text) {
  const lines = text.split('\n').filter(l => l.trim());
  const rich = lines.length > 1 || text.includes('\t');
  bubble.classList.toggle('rich', rich);
  bubble.textContent = rich ? '' : text;
  if (!rich) return;
  const add = (into, tag, words, kind = '') => {
    const el = Object.assign(document.createElement(tag), {textContent: words, className: kind});
    into.append(el);
    return el;
  };
  const rows = lines.filter(l => l.includes('\t'));
  for (const line of rows.slice(0, TIP_ROWS)) {
    const [name, value] = line.split('\t');
    const row = add(bubble, 'div', '', 'tip-row');
    add(row, 'span', name);
    add(row, 'b', value, value.startsWith('✗') ? 'bad' : value.startsWith('✓') ? 'ok' : '');
  }
  if (rows.length > TIP_ROWS) add(bubble, 'div', `and ${rows.length - TIP_ROWS} more`, 'tip-line soft');
  for (const line of lines.filter(l => !l.includes('\t'))) {
    const [lead, kind] = TIP_KINDS.find(([words]) => line.startsWith(words)) || ['', ''];
    const el = add(bubble, 'div', '', `tip-line ${kind}`);
    if (lead) add(el, 'b', lead);
    el.append(line.slice(lead.length));
  }
}

function showTip(target) {
  const el = target.closest?.('[data-tip]');
  if (!el) { bubble.hidden = true; return; }
  (el.closest('dialog') || document.body).append(bubble);  // above a dialog too
  fillTip(el.getAttribute('data-tip'));
  bubble.hidden = false;
  const at = el.getBoundingClientRect();
  const size = bubble.getBoundingClientRect();
  const left = at.left + at.width / 2 - size.width / 2;
  bubble.style.left = `${Math.max(8, Math.min(left, innerWidth - size.width - 8))}px`;
  const above = at.top - size.height - 8;
  bubble.style.top = `${above < 8 ? at.bottom + 8 : above}px`;
  document.dispatchEvent(new Event('tip-shown'));
}

document.addEventListener('pointerover', e => showTip(e.target));
document.addEventListener('focusin', e => showTip(e.target));
addEventListener('scroll', () => { bubble.hidden = true; }, true);
addEventListener('hashchange', () => { bubble.hidden = true; });

document.addEventListener('click', e => {
  // The reader opens a part: light it, so the reader sees what is new.
  const summary = e.target.closest('summary');
  if (summary && !summary.parentElement.open) flash(summary.parentElement);
  const card = e.target.closest('[data-trace]');
  if (card) {
    showTrace(card.dataset.trace);
    flash(document.querySelector('.trace:not([hidden])'));
    return;
  }
  const el = e.target.closest('[data-go]');
  const inner = e.target.closest('button');  // a button on the line has its own job
  if (el && !e.target.closest('a[href]') && !(inner && inner !== el && el.contains(inner))) {
    e.preventDefault();
    go(el.dataset.go);
    return;
  }
  if (e.target.id === 'all') {
    const open = e.target.textContent === 'Open all';
    for (const d of document.querySelectorAll('#walk .group, #walk .step'))
      d.open = open;
    e.target.textContent = open ? 'Close all' : 'Open all';
  }
});
