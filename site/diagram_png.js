// Save the diagram as PNG files.
// The picture is drawn again on a canvas, so it does not depend on the zoom or on
// which part of the diagram is on the screen. Save PNG gives one picture with the
// scripts side by side, as on the page. Save PNG per script gives one picture for
// each script, in a ZIP file. A picture is as sharp as a canvas can be: at most
// 4 pixels for each CSS pixel, with a cap on the size of the picture.
// A picture always has the light colors, because it goes into slides and reports.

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
    if (part.classList.contains('dmarks')) continue;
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
  pngMarks(ctx, box, l + w - (box.classList.contains('rule') ? 18.5 : 10.5), t + h - 9.5);
  ctx.restore();
}

// The check mark and the people in the corner of a box, from right to left.
function pngMarks(ctx, box, x, y) {
  const disc = (fill, letter, color) => {
    ctx.beginPath();
    ctx.arc(x, y, 6.5, 0, 2 * Math.PI);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.font = 'bold 9px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = color;
    ctx.fillText(letter, x, y + 0.5);
    ctx.textAlign = 'left';
    x -= 15;
  };
  if (box.querySelector('.dtick')) disc('#22703a', '✓', '#fff');
  for (const face of [...box.querySelectorAll('.dfaces .face')].reverse()) {  // drawn right to left
    const name = face.getAttribute('aria-label') || '';
    disc(face.querySelector('circle')?.getAttribute('fill') || '#ddd', name.slice(0, 1).toUpperCase(), '#333');
  }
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

// The diagram on a canvas. Without `only`, the scripts stand side by side, as on
// the page. With a list of scripts, they stand one above the other, which is used
// for a picture of one script. Returns the canvas.
const drawDiagramCanvas = only => theme.inLight(() => drawDiagramNow(only));

function drawDiagramNow(only) {
  const world = document.querySelector('.dworld');
  if (!world) throw new Error('The diagram is not on the page.');
  const keys = document.querySelector('.dkeys');
  const bands = [...world.querySelectorAll('.band')].filter(band => !only || only.includes(band)).map(band => {
    const [ox, oy] = pngAt(world, band);
    return { band, ox, oy, w: band.offsetWidth, h: band.offsetHeight };
  });
  const gap = 44;
  const side = !only;  // the whole diagram keeps the layout of the page
  const wide = (side ? world.offsetWidth : Math.max(...bands.map(b => b.w))) + 2 * PNG_MARGIN;
  const scratch = document.createElement('canvas').getContext('2d');
  const legend = pngLegend(scratch, keys, wide, false);
  let y = PNG_MARGIN + legend;
  for (const b of bands) {
    if (side) { b.nx = PNG_MARGIN + b.ox; b.ny = PNG_MARGIN + legend + b.oy; continue; }
    b.nx = PNG_MARGIN; b.ny = y; y += b.h + gap;
  }
  const tall = side ? world.offsetHeight + legend + 2 * PNG_MARGIN : y - gap + PNG_MARGIN;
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
  for (const b of bands) {
    ctx.save();
    ctx.translate(b.nx - b.ox, b.ny - b.oy);  // move the script to its place
    pngTitle(ctx, world, b.band);
    const map = b.band.querySelector('.map');
    pngLines2(ctx, world, map);
    for (const box of map.querySelectorAll('.dbox[data-id]')) pngBox(ctx, world, box);
    ctx.restore();
  }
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

// ---- One PNG for each script, in one ZIP file. Each picture is small enough that
// its text is easy to read when a viewer fits it to the screen.

let pngCrcTable = null;
function pngCrc(bytes) {
  if (!pngCrcTable) {
    pngCrcTable = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let i = 0; i < 8; i++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      pngCrcTable[n] = c >>> 0;
    }
  }
  let crc = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) crc = pngCrcTable[(crc ^ bytes[i]) & 255] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}

// A ZIP file with no compression. A PNG is compressed already.
function pngZip(files) {
  const enc = new TextEncoder();
  const now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1);
  const date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  const parts = [], central = [];
  let offset = 0, centralSize = 0;
  for (const file of files) {
    const name = enc.encode(file.name), size = file.bytes.length, crc = pngCrc(file.bytes);
    const local = new DataView(new ArrayBuffer(30));
    local.setUint32(0, 0x04034b50, true); local.setUint16(4, 20, true); local.setUint16(6, 0x0800, true);
    local.setUint16(10, time, true); local.setUint16(12, date, true); local.setUint32(14, crc, true);
    local.setUint32(18, size, true); local.setUint32(22, size, true); local.setUint16(26, name.length, true);
    parts.push(new Uint8Array(local.buffer), name, file.bytes);
    const entry = new DataView(new ArrayBuffer(46));
    entry.setUint32(0, 0x02014b50, true); entry.setUint16(4, 20, true); entry.setUint16(6, 20, true);
    entry.setUint16(8, 0x0800, true); entry.setUint16(12, time, true); entry.setUint16(14, date, true);
    entry.setUint32(16, crc, true); entry.setUint32(20, size, true); entry.setUint32(24, size, true);
    entry.setUint16(28, name.length, true); entry.setUint32(42, offset, true);
    central.push(new Uint8Array(entry.buffer), name);
    centralSize += 46 + name.length;
    offset += 30 + name.length + size;
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true);
  end.setUint16(10, files.length, true); end.setUint32(12, centralSize, true); end.setUint32(16, offset, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: 'application/zip' });
}

function pngBlob(canvas) {
  return new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
}

function pngSave(blob, name) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}

async function exportDiagramZip(button) {
  const label = button.textContent;
  button.disabled = true;
  try {
    const bands = [...document.querySelectorAll('.dworld .band')];
    const files = [];
    for (const [i, band] of bands.entries()) {
      button.textContent = `Saving ${i + 1} of ${bands.length}…`;
      await new Promise(r => setTimeout(r));  // let the page repaint
      const blob = await pngBlob(drawDiagramCanvas([band]));
      if (!blob) throw new Error('A picture is too large for this browser.');
      const title = band.querySelector('h2').textContent.trim().toLowerCase()
        .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50);
      files.push({ name: `${String(i + 1).padStart(2, '0')}-${title}.png`,
                   bytes: new Uint8Array(await blob.arrayBuffer()) });
    }
    pngSave(pngZip(files), `diagram-${new Date().toISOString().slice(0, 10)}.zip`);
  } catch (error) {
    alert(`The diagram could not be saved: ${error.message}`);
  } finally {
    button.disabled = false;
    button.textContent = label;
  }
}

addEventListener('click', e => {
  const button = e.target.closest?.('[data-dpng]');
  if (button) exportDiagramPng(button);
  const zip = e.target.closest?.('[data-dzip]');
  if (zip) exportDiagramZip(zip);
});
