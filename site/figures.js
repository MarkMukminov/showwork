// Put each figure of a script on its page.
'use strict';

function drawFigures(root) {
  for (const card of root.querySelectorAll('.figure')) {
    const into = card.querySelector('.draw');
    if (into.childElementCount) continue;
    const f = JSON.parse(card.querySelector('.figure-data').textContent);
    if (f.kind === 'line') {
      drawChart(into, {...f, untitled: true});
    } else if (f.kind === 'surface' || f.kind === 'path3d') {
      draw3d(into, f);
      into.insertAdjacentHTML('beforeend', table3d(f));
    } else if (f.kind === 'table') {
      into.innerHTML = numberTable(f.columns, f.rows, f.title);
    } else if (f.kind === 'image' && f.source.startsWith('data:image/')) {
      into.innerHTML = `<div class="paper"><img class="picture" alt="${safe(f.title)}" src="${safe(f.source)}"></div>` +
        (f.lines.length ? '<details class="inner"><summary>Show the numbers</summary>' +
          f.lines.map(l => `<p class="cite">${safe(l.name)}</p>` + numberTable(
            [l.x_label, l.y_label], l.x.map((x, i) => [x, l.y[i]]), `${f.title} ${l.name}`)).join('') +
          '</details>' : '');
    }
    if (typeof markWords === 'function') markWords(card, f);
  }
}
