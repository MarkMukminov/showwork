// What a reader can do on a script page: open, trace, and follow links.
'use strict';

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
  const head = target.querySelector('summary') || target;
  head.scrollIntoView({behavior: 'smooth', block: 'start'});
  head.classList.remove('flash'); void head.offsetWidth; head.classList.add('flash');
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

function showTip(target) {
  const el = target.closest?.('[data-tip]');
  if (!el) { bubble.hidden = true; return; }
  (el.closest('dialog') || document.body).append(bubble);  // above a dialog too
  bubble.textContent = el.getAttribute('data-tip');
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
  const card = e.target.closest('[data-trace]');
  if (card) { showTrace(card.dataset.trace); return; }
  const el = e.target.closest('[data-go]');
  if (el) { e.preventDefault(); go(el.dataset.go); return; }
  if (e.target.id === 'all') {
    const open = e.target.textContent === 'Open all';
    for (const d of document.querySelectorAll('#walk .group, #walk .step'))
      d.open = open;
    e.target.textContent = open ? 'Close all' : 'Open all';
  }
});
