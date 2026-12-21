// Save the whole diagram as one PNG file.
// The picture is drawn again on a canvas, so it does not depend on the zoom or on
// which part of the diagram is on the screen. It is as sharp as a canvas can be:
// at most 4 pixels for each CSS pixel, with a cap on the size of the picture.

const PNG_MARGIN = 32;
const PNG_MAX_SIDE = 16000;       // pixels, the limit of most browsers
const PNG_MAX_PIXELS = 150e6;     // total pixels

function pngFont(cs) {
  return `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
}

function pngRound(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// Break text into lines that fit in a width, like the browser does.
function pngLines(ctx, text, width) {
  const lines = [];
  let line = '';
  for (const word of text.split(/\s+/).filter(Boolean)) {
    const next = line ? `${line} ${word}` : word;
    if (ctx.measureText(next).width <= width || !line && ctx.measureText(word).width <= width) {
      line = next;
      continue;
    }
    if (line) lines.push(line);
    line = '';
    if (ctx.measureText(word).width <= width) { line = word; continue; }
    for (const ch of word) {  // a word wider than the box breaks anywhere
      if (line && ctx.measureText(line + ch).width > width) { lines.push(line); line = ''; }
      line += ch;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function pngDash(cs, scale) {
  const d = cs.strokeDasharray;
  return !d || d === 'none' ? [] : d.split(/[ ,]+/).map(n => parseFloat(n) * scale).filter(n => n > 0);
}

// Where an element is inside the world, whatever the zoom is.
function pngAt(world, el) {
  let l = 0, t = 0;
  for (let n = el; n && n !== world; n = n.offsetParent) { l += n.offsetLeft; t += n.offsetTop; }
  return [l, t];
}

function pngBox(ctx, world, box) {
  const cs = getComputedStyle(box);
  const [l, t] = pngAt(world, box);
  const w = box.offsetWidth, h = box.offsetHeight;
  const bw = parseFloat(cs.borderTopWidth) || 0;
  const radius = parseFloat(cs.borderTopLeftRadius) || 0;
  ctx.save();
  ctx.globalAlpha = Number(cs.opacity);
  if (box.classList.contains('picked')) {  // the yellow ring of a clicked box
    pngRound(ctx, l - 1.5, t - 1.5, w + 3, h + 3, radius + 1.5);
    ctx.strokeStyle = '#f2c230';
    ctx.lineWidth = 3;
    ctx.stroke();
  }
  pngRound(ctx, l, t, w, h, radius);
  ctx.fillStyle = cs.backgroundColor;
  ctx.fill();
  if (bw) {
    pngRound(ctx, l + bw / 2, t + bw / 2, w - bw, h - bw, Math.max(0, radius - bw / 2));
    ctx.strokeStyle = cs.borderTopColor;
    ctx.lineWidth = bw;
    ctx.setLineDash(cs.borderTopStyle === 'dashed' ? [bw * 3, bw * 2] : []);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  pngRound(ctx, l, t, w, h, radius);
  ctx.clip();  // the box hides what does not fit, as on the page
  ctx.textBaseline = 'middle';
  for (const part of box.children) {
    const ps = getComputedStyle(part);
    const size = parseFloat(ps.fontSize);
    const line = parseFloat(ps.lineHeight) || size * 1.25;
    ctx.font = pngFont(ps);
    ctx.fillStyle = ps.color;
    const x = l + bw + part.offsetLeft;
    const y = t + bw + part.offsetTop;
    pngLines(ctx, part.textContent, part.offsetWidth).forEach((text, i) => {
      ctx.fillText(text, x, y + i * line + line / 2);
    });
  }
  ctx.restore();
}

function pngArrow(ctx, d, size) {
  const n = d.match(/-?\d+\.?\d*/g).map(Number);
  const [x, y] = n.slice(-2), [px, py] = n.slice(-4, -2);
  const angle = Math.atan2(y - py, x - px);
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  const s = size / 8;  // the marker is 8 units wide, and its tip is at the end of the line
  ctx.beginPath();
  ctx.moveTo(-8 * s, -4 * s);
  ctx.lineTo(0, 0);
  ctx.lineTo(-8 * s, 4 * s);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function pngLines2(ctx, world, map) {
  const [ml, mt] = pngAt(world, map);
  ctx.save();
  ctx.translate(ml, mt);
  for (const path of map.querySelectorAll('svg path[data-a]')) {
    const cs = getComputedStyle(path);
    const width = parseFloat(cs.strokeWidth) || 1;
    ctx.globalAlpha = Number(cs.opacity);
    ctx.strokeStyle = cs.stroke;
    ctx.lineWidth = width;
    ctx.setLineDash(pngDash(cs, 1));
    ctx.stroke(new Path2D(path.getAttribute('d')));
    ctx.setLineDash([]);
    ctx.fillStyle = '#999';
    pngArrow(ctx, path.getAttribute('d'), 7 * width);
  }
  ctx.restore();
}

function pngTitle(ctx, world, band) {
  const h2 = band.querySelector('h2');
  const link = h2.querySelector('a') || h2;
  const hs = getComputedStyle(h2), ls = getComputedStyle(link);
  const [l, t] = pngAt(world, h2);
  const rule = parseFloat(hs.borderBottomWidth) || 0;
  const inner = h2.offsetHeight - rule - (parseFloat(hs.paddingBottom) || 0);
  ctx.font = pngFont(hs);
  ctx.fillStyle = ls.color;
  ctx.textBaseline = 'middle';
  ctx.fillText(h2.textContent.trim(), l, t + inner / 2);
  if (rule) {
    ctx.fillStyle = hs.borderBottomColor;
    ctx.fillRect(l, t + h2.offsetHeight - rule, h2.offsetWidth, rule);
  }
}

// The key of the colors goes above the diagram. Returns its height.
function pngLegend(ctx, keys, width, draw) {
  if (!keys) return 0;
  const ks = getComputedStyle(keys);
  ctx.font = pngFont(ks);
  ctx.textBaseline = 'middle';
  const row = 24;
  let x = PNG_MARGIN, y = PNG_MARGIN + row / 2;
  for (const item of keys.children) {
    const swatch = item.querySelector('i');
    const text = item.textContent.trim();
    const need = 27 + ctx.measureText(text).width + 18;
    if (x + need > width - PNG_MARGIN && x > PNG_MARGIN) { x = PNG_MARGIN; y += row; }
    if (draw) {
      const ss = getComputedStyle(swatch);
      const bw = parseFloat(ss.borderTopWidth) || 0;
      pngRound(ctx, x, y - 6.5, 22, 13, 4);
      ctx.fillStyle = ss.backgroundColor;
      ctx.fill();
      if (bw) {
        pngRound(ctx, x + bw / 2, y - 6.5 + bw / 2, 22 - bw, 13 - bw, 3);
        ctx.strokeStyle = ss.borderTopColor;
        ctx.lineWidth = bw;
        ctx.setLineDash(ss.borderTopStyle === 'dashed' ? [bw * 3, bw * 2] : []);
        ctx.stroke();
        ctx.setLineDash([]);
      }
      ctx.fillStyle = ks.color;
      ctx.fillText(text, x + 27, y);
    }
    x += need;
  }
  return y + row / 2 - PNG_MARGIN + 8;
}

// The diagram on a canvas. Resolves with the canvas.
function drawDiagramCanvas() {
  const world = document.querySelector('.dworld');
  if (!world) throw new Error('The diagram is not on the page.');
  const keys = document.querySelector('.dkeys');
  const wide = world.offsetWidth + 2 * PNG_MARGIN;
  const scratch = document.createElement('canvas').getContext('2d');
  const legend = pngLegend(scratch, keys, wide, false);
  const tall = world.offsetHeight + 2 * PNG_MARGIN + legend;
  const k = Math.max(0.25, Math.min(4, PNG_MAX_SIDE / Math.max(wide, tall),
    Math.sqrt(PNG_MAX_PIXELS / (wide * tall))));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(wide * k);
  canvas.height = Math.round(tall * k);
  const ctx = canvas.getContext('2d');
  ctx.scale(k, k);
  ctx.fillStyle = getComputedStyle(document.querySelector('.dview')).backgroundColor;
  ctx.fillRect(0, 0, wide, tall);
  pngLegend(ctx, keys, wide, true);
  ctx.save();
  ctx.translate(PNG_MARGIN, PNG_MARGIN + legend);
  for (const band of world.querySelectorAll('.band')) {
    pngTitle(ctx, world, band);
    const map = band.querySelector('.map');
    pngLines2(ctx, world, map);
    for (const box of map.querySelectorAll('.dbox[data-id]')) pngBox(ctx, world, box);
  }
  ctx.restore();
  canvas.dataset.scale = String(k);
  return canvas;
}

function exportDiagramPng(button) {
  const label = button?.textContent;
  if (button) { button.disabled = true; button.textContent = 'Saving…'; }
  const done = () => { if (button) { button.disabled = false; button.textContent = label; } };
  try {
    const canvas = drawDiagramCanvas();
    canvas.toBlob(blob => {
      done();
      if (!blob) { alert('The picture is too large for this browser. Zoom the browser out and try again.'); return; }
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `diagram-${new Date().toISOString().slice(0, 10)}.png`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    }, 'image/png');
  } catch (error) {
    done();
    alert(`The diagram could not be saved as a picture: ${error.message}`);
  }
}

addEventListener('click', e => {
  const button = e.target.closest?.('[data-dpng]');
  if (button) exportDiagramPng(button);
});
