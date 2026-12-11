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
