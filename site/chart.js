// Line charts, and the number tables that go with them.
'use strict';

// The colors are in style.css, one set for each theme.
// One hue, in even steps, for a second input from low to high.
const RAMP = ['var(--r1)', 'var(--r2)', 'var(--r3)', 'var(--r4)'];
// Separate things get separate hues, always in this order.
const HUES = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', 'var(--c5)', 'var(--c6)'];

const safe = s => String(s ?? '').replace(/[&<>"]/g, ch =>
  ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[ch]));
const pretty = x => x === null || x === undefined ? '–'
  : typeof x === 'number' ? String(Number(x.toPrecision(4))) : String(x);
const withUnit = (label, unit) => unit ? `${label} (${unit})` : label;

// A table of numbers, with a button that saves it as a CSV file.
function numberTable(head, rows, name) {
  const cell = c => `<td class="n" data-v="${safe(c ?? '')}">${safe(pretty(c))}</td>`;
  return '<div class="data"><div class="data-scroll"><table><thead><tr>' +
    head.map(h => `<th data-v="${safe(h)}">${safe(h)}</th>`).join('') + '</tr></thead><tbody>' +
    rows.map(r => `<tr>${r.map(cell).join('')}</tr>`).join('') +
    `</tbody></table></div><button class="small" data-csv="${safe(name)}">Download CSV</button></div>`;
}

document.addEventListener('click', e => {
  const button = e.target.closest('[data-csv]');
  if (!button) return;
  const quoted = text => {
    // A spreadsheet must not read text as a formula.
    const calm = /^[=+@]/.test(text) ? `'${text}` : text;
    return /[",\n]/.test(calm) ? `"${calm.replaceAll('"', '""')}"` : calm;
  };
  const lines = [...button.closest('.data').querySelectorAll('tr')].map(row =>
    [...row.children].map(c => quoted(c.dataset.v ?? c.textContent)).join(','));
  const url = URL.createObjectURL(new Blob([lines.join('\n')], {type: 'text/csv'}));
  const file = button.dataset.csv.replace(/[^\w -]/g, '').trim().replaceAll(' ', '_') || 'data';
  const a = Object.assign(document.createElement('a'), {href: url, download: `${file}.csv`});
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function ticks(low, high, count) {
  const raw = (high - low) / count;
  const power = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * power).find(s => s >= raw);
  const out = [];
  for (let t = Math.ceil(low / step) * step; t <= high + step * 1e-6; t += step)
    out.push(Number(t.toPrecision(12)));
  return out;
}

// c: {title, x_label, x_unit, x, y_label, y_unit, series: [{name, y}],
//     x_now, y_now, split, dots, untitled}
function drawChart(into, c) {
  const several = c.series.length > 1;
  const colors = c.split ? RAMP : HUES;
  const color = i => colors[i] || 'var(--c-other)';
  const box = document.createElement('div');
  box.className = 'chart';
  const heading = c.title || `${c.y_label} vs. ${c.x_label.toLowerCase()}`;
  const title = c.untitled ? '' : `<h3>${safe(heading)}</h3>`;
  const all = c.series.flatMap(s => s.y).filter(y => y !== null);
  const xs = c.x.filter(x => x !== null);
  if (!all.length || !xs.length) {
    box.innerHTML = `${title}<p class="cite">No real answer in this range.</p>`;
    into.append(box);
    return;
  }

  // Draw at the real width, so that the text stays readable on a phone.
  const W = Math.max(320, Math.min(720, into.clientWidth || 720));
  const H = 300, left = 52, right = 18, top = 22, bottom = 42;
  let low = Math.min(...all), high = Math.max(...all);
  if (low === high) { low -= Math.abs(low) * 0.1 || 1; high += Math.abs(high) * 0.1 || 1; }
  if (low > 0 && low < high * 0.5) low = 0;
  const pad = (high - low) * 0.06;
  high += pad;
  if (low !== 0) low -= pad;
  let first = Math.min(...xs), last = Math.max(...xs);
  if (first === last) { first -= 1; last += 1; }
  const X = x => left + (x - first) / (last - first) * (W - left - right);
  const Y = y => H - bottom - (y - low) / (high - low) * (H - top - bottom);

  let svg = '';
  for (const t of ticks(low, high, 4))
    svg += `<line class="grid" x1="${left}" x2="${W - right}" y1="${Y(t)}" y2="${Y(t)}"/>` +
      `<text x="${left - 8}" y="${Y(t) + 4}" text-anchor="end">${pretty(t)}</text>`;
  for (const t of ticks(first, last, W < 500 ? 4 : 6))
    svg += `<text x="${X(t)}" y="${H - bottom + 17}" text-anchor="middle">${pretty(t)}</text>`;
  svg += `<line class="axis" x1="${left}" x2="${W - right}" y1="${H - bottom}" y2="${H - bottom}"/>`;
  svg += `<text class="title" x="${(left + W - right) / 2}" y="${H - 6}" text-anchor="middle">${safe(withUnit(c.x_label, c.x_unit))}</text>`;
  svg += `<text class="title" x="0" y="10">${safe(withUnit(c.y_label, c.y_unit))}</text>`;

  const nowShown = typeof c.x_now === 'number' && c.x_now >= first && c.x_now <= last;
  if (nowShown)
    svg += `<line class="now" x1="${X(c.x_now)}" x2="${X(c.x_now)}" y1="${top}" y2="${H - bottom}"/>` +
      `<text x="${X(c.x_now) + 5}" y="${top + 9}">now ${safe(pretty(c.x_now))}</text>`;

  c.series.forEach((s, i) => {
    let d = '', pen = 'M';
    s.y.forEach((y, k) => {
      if (y === null || c.x[k] === null) { pen = 'M'; return; }
      if (c.dots) svg += `<circle cx="${X(c.x[k]).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="3.5" fill="${color(i)}"/>`;
      d += `${pen}${X(c.x[k]).toFixed(1)},${Y(y).toFixed(1)}`;
      pen = 'L';
    });
    if (!c.dots) svg += `<path class="line" stroke="${color(i)}" d="${d}"/>`;
  });
  if (nowShown && !several && c.y_now >= low && c.y_now <= high)
    svg += `<circle cx="${X(c.x_now)}" cy="${Y(c.y_now)}" r="4.5" fill="${color(0)}" stroke="var(--page)" stroke-width="2"/>`;
  svg += `<g class="hover"></g><rect class="catch" x="${left}" y="${top}" width="${W - left - right}" height="${H - top - bottom}" fill="transparent"/>`;

  const key = several ? '<div class="chart-key">' + (c.split ? `<b>${safe(c.split)}:</b>` : '') +
    c.series.map((s, i) => `<span><i style="background:${color(i)}"></i>${safe(s.name)}</span>`).join('') + '</div>' : '';
  const head = [withUnit(c.x_label, c.x_unit), ...c.series.map(s =>
    c.split ? `${c.split} ${s.name}` : withUnit(s.name, c.y_unit))];
  const rows = c.x.map((x, k) => [x, ...c.series.map(s => s.y[k])]);
  box.innerHTML = `${title}${key}<svg viewBox="0 0 ${W} ${H}">${svg}</svg>` +
    '<div class="tip" hidden></div>' +
    `<details class="inner"><summary>Show the numbers</summary>${numberTable(head, rows, heading)}</details>`;
  into.append(box);

  const picture = box.querySelector('svg');
  const hover = box.querySelector('.hover');
  const tip = box.querySelector('.tip');
  const area = box.querySelector('.catch');
  // If x only goes up, the nearest x counts. If not, the nearest point counts.
  const forward = c.x.every((x, k) => !k || x >= c.x[k - 1]);
  area.onpointermove = e => {
    const r = picture.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width * W;
    const py = (e.clientY - r.top) / r.height * H;
    let k = -1, best = Infinity;
    c.x.forEach((x, i) => {
      if (x === null) return;
      const d = forward ? Math.abs(X(x) - px) : Math.min(...c.series.map(s =>
        s.y[i] === null ? Infinity : Math.hypot(X(x) - px, Y(s.y[i]) - py)));
      if (d < best) { best = d; k = i; }
    });
    if (k < 0) return;
    const x = X(c.x[k]);
    hover.innerHTML = `<line class="now" x1="${x}" x2="${x}" y1="${top}" y2="${H - bottom}"/>` +
      c.series.map((s, i) => s.y[k] === null ? '' :
        `<circle cx="${x}" cy="${Y(s.y[k])}" r="4" fill="${color(i)}" stroke="var(--page)" stroke-width="2"/>`).join('');
    tip.innerHTML = `<b>${safe(pretty(c.x[k]))} ${safe(c.x_unit)}</b><br>` +
      c.series.map((s, i) => `<i style="background:${color(i)}"></i>${safe(pretty(s.y[k]))} ${safe(c.y_unit)}`).join('<br>');
    tip.hidden = false;
    const at = x / W * r.width;
    tip.style.left = `${at > r.width * 0.65 ? at - tip.offsetWidth - 12 : at + 12}px`;
    tip.style.top = `${picture.offsetTop + 24}px`;
  };
  area.onpointerleave = () => { tip.hidden = true; hover.innerHTML = ''; };
}
