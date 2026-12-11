// Draw one sweep chart: lines, a "now" marker, a hover readout, and a table.
'use strict';

const ONE_LINE = ['#257de0'];
// One hue, light to dark, for a second input from low to high.
const LINES = ['#7fb0ee', '#3f8ae4', '#1f63b8', '#0f3d75'];

function ticks(low, high, count) {
  const raw = (high - low) / count;
  const power = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * power).find(s => s >= raw);
  const out = [];
  for (let t = Math.ceil(low / step) * step; t <= high + step * 1e-6; t += step)
    out.push(Number(t.toPrecision(12)));
  return out;
}

function drawChart(into, c) {
  const safe = s => String(s).replace(/[&<>"]/g, ch =>
    ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[ch]));
  const pretty = x => x === null ? '–' : String(Number(x.toPrecision(4)));
  const withUnit = (label, unit) => unit ? `${label} (${unit})` : label;
  const many = c.series.length > 1;
  const colors = many ? LINES : ONE_LINE;
  const box = document.createElement('div');
  box.className = 'chart';
  const title = `<h3>${safe(c.y_label)} vs. ${safe(c.x_label.toLowerCase())}</h3>`;
  const all = c.series.flatMap(s => s.y).filter(y => y !== null);
  if (!all.length) {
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
  const first = c.x[0], last = c.x[c.x.length - 1];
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

  const nowShown = c.x_now >= first && c.x_now <= last;
  if (nowShown)
    svg += `<line class="now" x1="${X(c.x_now)}" x2="${X(c.x_now)}" y1="${top}" y2="${H - bottom}"/>` +
      `<text x="${X(c.x_now) + 5}" y="${top + 9}">now ${safe(pretty(c.x_now))}</text>`;

  c.series.forEach((s, i) => {
    let d = '', pen = 'M';
    s.y.forEach((y, k) => {
      if (y === null) { pen = 'M'; return; }
      d += `${pen}${X(c.x[k]).toFixed(1)},${Y(y).toFixed(1)}`;
      pen = 'L';
    });
    svg += `<path class="line" stroke="${colors[i]}" d="${d}"/>`;
  });
  if (nowShown && !many && c.y_now >= low && c.y_now <= high)
    svg += `<circle cx="${X(c.x_now)}" cy="${Y(c.y_now)}" r="4.5" fill="${colors[0]}" stroke="#fff" stroke-width="2"/>`;
  svg += `<g class="hover"></g><rect class="catch" x="${left}" y="${top}" width="${W - left - right}" height="${H - top - bottom}" fill="transparent"/>`;

  const key = many ? `<div class="chart-key"><b>${safe(c.split)}:</b>` + c.series.map((s, i) =>
    `<span><i style="background:${colors[i]}"></i>${safe(s.name)}</span>`).join('') + '</div>' : '';
  const head = `<tr><td><b>${safe(withUnit(c.x_label, c.x_unit))}</b></td>` +
    c.series.map(s => `<td><b>${safe(many ? `${c.split} ${s.name}` : withUnit(s.name, c.y_unit))}</b></td>`).join('') + '</tr>';
  const rows = c.x.map((x, k) => k % 4 ? '' :
    `<tr><td class="n">${pretty(x)}</td>` +
    c.series.map(s => `<td class="n">${pretty(s.y[k])}</td>`).join('') + '</tr>').join('');
  box.innerHTML = `${title}${key}<svg viewBox="0 0 ${W} ${H}">${svg}</svg>` +
    '<div class="tip" hidden></div>' +
    `<details class="inner"><summary>Show the numbers</summary><table>${head}${rows}</table></details>`;
  into.append(box);

  const picture = box.querySelector('svg');
  const hover = box.querySelector('.hover');
  const tip = box.querySelector('.tip');
  const area = box.querySelector('.catch');
  area.onmousemove = e => {
    const r = picture.getBoundingClientRect();
    const at = (e.clientX - r.left) / r.width * W;
    const k = Math.max(0, Math.min(c.x.length - 1,
      Math.round((at - left) / (W - left - right) * (c.x.length - 1))));
    const x = X(c.x[k]);
    hover.innerHTML = `<line class="now" x1="${x}" x2="${x}" y1="${top}" y2="${H - bottom}"/>` +
      c.series.map((s, i) => s.y[k] === null ? '' :
        `<circle cx="${x}" cy="${Y(s.y[k])}" r="4" fill="${colors[i]}" stroke="#fff" stroke-width="2"/>`).join('');
    tip.innerHTML = `<b>${safe(pretty(c.x[k]))} ${safe(c.x_unit)}</b><br>` +
      c.series.map((s, i) => `<i style="background:${colors[i]}"></i>${safe(pretty(s.y[k]))} ${safe(c.y_unit)}`).join('<br>');
    tip.hidden = false;
    const px = x / W * r.width;
    tip.style.left = `${px > r.width * 0.65 ? px - tip.offsetWidth - 12 : px + 12}px`;
    tip.style.top = `${picture.offsetTop + 24}px`;
  };
  area.onmouseleave = () => { tip.hidden = true; hover.innerHTML = ''; };
}
