// A 3D surface or a 3D path on a canvas. Drag it to turn it.
'use strict';

const START_VIEW = {turn: -0.65, tilt: 0.45};  // radians

// f: {kind: 'surface' | 'path3d', title, x, y, z,
//     x_label, x_unit, y_label, y_unit, z_label, z_unit, dots}
function draw3d(into, f) {
  const surface = f.kind === 'surface';
  const points = surface
    ? f.y.flatMap((y, j) => f.x.map((x, i) => [x, y, f.z[j][i]]))
    : f.x.map((x, i) => [x, f.y[i], f.z[i]]);
  const real = p => p.every(n => n !== null);
  const box = document.createElement('div');
  box.className = 'chart plot3d';
  if (!points.some(real)) {
    box.innerHTML = '<p class="cite">No real answer in this range.</p>';
    into.append(box);
    return;
  }
  const range = axis => {
    const all = points.map(p => p[axis]).filter(n => n !== null);
    let a = Math.min(...all), b = Math.max(...all);
    if (a === b) { a -= 1; b += 1; }
    return [a, b];
  };
  const R = [range(0), range(1), range(2)];
  const unit = (v, axis) => (v - R[axis][0]) / (R[axis][1] - R[axis][0]) * 2 - 1;

  const W = Math.max(300, Math.min(720, into.clientWidth || 720));
  const H = Math.round(Math.max(270, Math.min(420, W * 0.6)));
  const size = Math.min(W / 3.9, H / 2.9);
  box.innerHTML =
    `<canvas tabindex="0" role="img" aria-label="${safe(f.title || '3D plot')}. Drag or use the arrow keys to turn it."></canvas>` +
    '<div class="tip" hidden></div><div class="plot3d-bar"><span class="cite">Drag to turn it. ' +
    'Point at it to read the numbers.</span><button class="small">Reset view</button></div>';
  into.append(box);
  const canvas = box.querySelector('canvas');
  const sharp = window.devicePixelRatio || 1;
  canvas.width = W * sharp;
  canvas.height = H * sharp;
  canvas.style.aspectRatio = `${W} / ${H}`;
  const g = canvas.getContext('2d');
  const tip = box.querySelector('.tip');
  let {turn, tilt} = START_VIEW;
  let marked = null;

  // A point in the cube (-1..1) gives [screen x, screen y, distance].
  const put = (x, y, z) => {
    const across = x * Math.cos(turn) - y * Math.sin(turn);
    const away = x * Math.sin(turn) + y * Math.cos(turn);
    const high = z * 0.75;
    return [W / 2 + across * size,
      H / 2 - (high * Math.cos(tilt) + away * Math.sin(tilt)) * size,
      away * Math.cos(tilt) - high * Math.sin(tilt)];
  };
  const at = p => put(unit(p[0], 0), unit(p[1], 1), unit(p[2], 2));

  // A canvas cannot use the names of style.css, so draw() reads their values.
  let paint = {}, low = [], high = [];
  function readColors() {
    const css = getComputedStyle(document.documentElement);
    for (const name of ['line-3', 'line-5', 'ink', 'ink-2', 'ink-5', 'page', 'mesh', 'c1', 'low', 'high'])
      paint[name] = css.getPropertyValue(`--${name}`).trim();
    [low, high] = [paint.low, paint.high].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
  }
  // One hue from low to high. High is far from the color of the page.
  const shade = t => {
    const a = low, b = high;
    return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',')})`;
  };

  const line = (a, b, color, width = 1) => {
    g.beginPath();
    g.moveTo(a[0], a[1]);
    g.lineTo(b[0], b[1]);
    g.strokeStyle = color;
    g.lineWidth = width;
    g.stroke();
  };
  // side: 1 puts the text to the right of p, -1 to the left, 0 centers it.
  const words = (text, p, color = paint['ink-5'], bold = false, side = 0) => {
    g.font = `${bold ? '600 ' : ''}11.5px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
    const wide = g.measureText(text).width;
    g.fillStyle = color;
    g.fillText(text, Math.max(2, Math.min(W - wide - 2, p[0] - wide * (1 - side) / 2)),
      Math.max(11, Math.min(H - 3, p[1] + 4)));
  };

  function axes() {
    for (const t of ticks(...R[0], 4)) line(put(unit(t, 0), -1, -1), put(unit(t, 0), 1, -1), paint['line-3']);
    for (const t of ticks(...R[1], 4)) line(put(-1, unit(t, 1), -1), put(1, unit(t, 1), -1), paint['line-3']);
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    corners.forEach(([x, y], i) => {
      const [u, v] = corners[(i + 1) % 4];
      line(put(x, y, -1), put(u, v, -1), paint['line-5']);
    });
  }

  // The labels go on the edges that are nearest to the reader.
  function labels() {
    const yAt = put(0, -1, -1)[1] > put(0, 1, -1)[1] ? -1 : 1;
    const xAt = put(-1, 0, -1)[1] > put(1, 0, -1)[1] ? -1 : 1;
    const middle = put(0, 0, -1);
    const out = (p, by) => {
      const dx = p[0] - middle[0], dy = p[1] - middle[1], long = Math.hypot(dx, dy) || 1;
      return [p[0] + dx / long * by, p[1] + dy / long * by];
    };
    const [zx, zy] = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
      .reduce((best, c) => put(...c, 0)[0] < put(...best, 0)[0] ? c : best);
    for (const t of ticks(...R[0], 4)) words(pretty(t), out(put(unit(t, 0), yAt, -1), 13));
    for (const t of ticks(...R[1], 4)) words(pretty(t), out(put(xAt, unit(t, 1), -1), 13));
    for (const [text, edge] of [[withUnit(f.x_label, f.x_unit), put(0, yAt, -1)],
      [withUnit(f.y_label, f.y_unit), put(xAt, 0, -1)]]) {
      const p = out(edge, 28);
      const side = Math.abs(p[0] - middle[0]) < 40 ? 0 : Math.sign(p[0] - middle[0]);
      words(text, [p[0], p[1] + 14], paint['ink-2'], true, side);
    }
    line(put(zx, zy, -1), put(zx, zy, 1), paint['line-5']);
    for (const t of ticks(...R[2], 4)) {
      const p = put(zx, zy, unit(t, 2));
      line(p, [p[0] - 4, p[1]], paint['line-5']);
      words(pretty(t), [p[0] - 22, p[1]]);
    }
    const top = put(zx, zy, 1);
    words(withUnit(f.z_label, f.z_unit), [top[0], top[1] - 16], paint['ink-2'], true);
  }

  function shape() {
    if (surface) {
      const quads = [];
      const wide = f.x.length;
      for (let j = 0; j + 1 < f.y.length; j++)
        for (let i = 0; i + 1 < wide; i++) {
          const four = [j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i]
            .map(k => points[k]);
          if (!four.every(real)) continue;
          const on = four.map(at);
          quads.push({
            on, far: on.reduce((s, p) => s + p[2], 0),
            color: shade(four.reduce((s, p) => s + (unit(p[2], 2) + 1) / 2, 0) / 4)});
        }
      quads.sort((a, b) => b.far - a.far);  // the far ones first
      for (const q of quads) {
        g.beginPath();
        q.on.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](p[0], p[1]));
        g.closePath();
        g.fillStyle = q.color;
        g.fill();
        g.strokeStyle = paint.mesh;
        g.lineWidth = 0.6;
        g.stroke();
      }
      return;
    }
    const good = points.filter(real);
    // A shadow on the floor shows where each part of the path is.
    good.forEach((p, i) => {
      if (i) line(put(unit(good[i - 1][0], 0), unit(good[i - 1][1], 1), -1),
        put(unit(p[0], 0), unit(p[1], 1), -1), paint['line-5'], 1.5);
    });
    good.forEach((p, i) => {
      const here = at(p);
      if (f.dots) {
        g.beginPath();
        g.arc(here[0], here[1], 3.5, 0, 7);
        g.fillStyle = paint.c1;
        g.fill();
      } else if (i) line(at(good[i - 1]), here, paint.c1, 2.5);
    });
    if (!f.dots) {
      words('start', [at(good[0])[0] + 6, at(good[0])[1] - 16], paint['ink-2'], true, 1);
      words('end', [at(good.at(-1))[0] + 6, at(good.at(-1))[1] - 10], paint['ink-2'], true, 1);
    }
  }

  function draw() {
    readColors();
    g.setTransform(sharp, 0, 0, sharp, 0, 0);
    g.clearRect(0, 0, W, H);
    axes();
    shape();
    labels();
    if (marked) {
      const p = at(marked);
      g.beginPath();
      g.arc(p[0], p[1], 4.5, 0, 7);
      g.fillStyle = paint.ink;
      g.fill();
      g.strokeStyle = paint.page;
      g.lineWidth = 2;
      g.stroke();
    }
  }

  function turnBy(across, up) {
    turn += across;
    tilt = Math.max(0, Math.min(1.45, tilt + up));
    draw();
  }

  let from = null;
  canvas.onpointerdown = e => {
    from = [e.clientX, e.clientY];
    canvas.setPointerCapture?.(e.pointerId);
    tip.hidden = true;
    marked = null;
  };
  canvas.onpointerup = () => { from = null; };
  canvas.onpointercancel = () => { from = null; };
  canvas.onpointermove = e => {
    if (from) {
      turnBy((e.clientX - from[0]) * 0.01, (e.clientY - from[1]) * 0.008);
      from = [e.clientX, e.clientY];
      return;
    }
    const r = canvas.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width * W, py = (e.clientY - r.top) / r.height * H;
    let found = null, nearest = 16, far = Infinity;
    for (const p of points) {
      if (!real(p)) continue;
      const s = at(p);
      const d = Math.hypot(s[0] - px, s[1] - py);
      // Of two points under the pointer, take the one in front.
      if (d < nearest - 4 || (d < nearest + 4 && s[2] < far)) {
        if (d > 16) continue;
        found = p;
        nearest = Math.min(nearest, d);
        far = s[2];
      }
    }
    marked = found;
    draw();
    tip.hidden = !found;
    if (!found) return;
    tip.innerHTML = [[f.x_label, f.x_unit], [f.y_label, f.y_unit], [f.z_label, f.z_unit]]
      .map(([label, u], i) => `${safe(label)}: <b>${safe(pretty(found[i]))} ${safe(u)}</b>`).join('<br>');
    const x = at(found)[0] / W * r.width, y = at(found)[1] / H * r.height;
    tip.style.left = `${x > r.width * 0.55 ? x - tip.offsetWidth - 12 : x + 12}px`;
    tip.style.top = `${y + 8}px`;
  };
  canvas.onpointerleave = () => { tip.hidden = true; marked = null; draw(); };
  canvas.onkeydown = e => {
    const move = {ArrowLeft: [-0.12, 0], ArrowRight: [0.12, 0],
      ArrowUp: [0, -0.08], ArrowDown: [0, 0.08]}[e.key];
    if (!move) return;
    e.preventDefault();
    turnBy(...move);
  };
  box.querySelector('button').onclick = () => { ({turn, tilt} = START_VIEW); draw(); };
  draw();
  document.addEventListener('theme', function again() {
    if (canvas.isConnected) draw();
    else document.removeEventListener('theme', again);
  });
}

// The numbers of a 3D plot, one point in each row.
function table3d(f) {
  const rows = f.kind === 'surface'
    ? f.y.flatMap((y, j) => f.x.map((x, i) => [x, y, f.z[j][i]]))
    : f.x.map((x, i) => [x, f.y[i], f.z[i]]);
  const head = [withUnit(f.x_label, f.x_unit), withUnit(f.y_label, f.y_unit),
    withUnit(f.z_label, f.z_unit)];
  return `<details class="inner"><summary>Show the numbers</summary>${
    numberTable(head, rows, f.title || 'surface')}</details>`;
}
