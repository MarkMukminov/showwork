// The source viewer: #/source/<file>?q=<quote>&page=<n>
// It opens a file of sources/ and highlights the quote. A match ignores spaces
// and line breaks. showwork_lint.py uses the same rules.

const PDFJS = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38';

// The text without spaces, and for each character its place in the text.
function plain(text, dropHyphens) {
  let out = '';
  const at = [];
  for (let i = 0; i < text.length; i++) {
    let c = text[i].normalize('NFKC')
      .replace(/[‐-―−]/g, '-')
      .replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
      .replace(/[\s­]/g, '');
    if (dropHyphens) c = c.replace(/-/g, '');
    for (const one of c) { out += one; at.push(i); }
  }
  return {out, at};
}

// [start, end) of the quote in the text, or null.
function findQuote(text, quote) {
  for (const drop of [false, true]) {
    const hay = plain(text, drop), needle = plain(quote, drop).out;
    const i = needle ? hay.out.indexOf(needle) : -1;
    if (i >= 0) return [hay.at[i], hay.at[i + needle.length - 1] + 1];
  }
  return null;
}

// The page moves with the ramp of the other pages, so the reader can follow.
const show = el => rampTo(el.getBoundingClientRect().top + scrollY - innerHeight / 2);

const note = (into, words) => {
  into.querySelector('.source-note').textContent = words;
};

async function showText(into, url, quote) {
  const text = await (await fetch(url)).text();
  const pre = document.createElement('pre');
  pre.className = 'source-text';
  const found = quote && findQuote(text, quote);
  if (found) {
    const mark = document.createElement('mark');
    mark.textContent = text.slice(...found);
    pre.append(text.slice(0, found[0]), mark, text.slice(found[1]));
  } else pre.textContent = text;
  into.querySelector('.source-body').append(pre);
  if (found) show(pre.querySelector('mark'));
  return !!found;
}

async function showPdf(into, url, name, quote, wantPage) {
  const pdfjs = await import(`${PDFJS}/build/pdf.min.mjs`);
  pdfjs.GlobalWorkerOptions.workerSrc = `${PDFJS}/build/pdf.worker.min.mjs`;
  const index = await (await fetch(`sources/index.json`)).json();
  const kept = index[name]?.pages, of = index[name]?.of;
  const doc = await pdfjs.getDocument({url, cMapUrl: `${PDFJS}/cmaps/`, cMapPacked: true,
    standardFontDataUrl: `${PDFJS}/standard_fonts/`}).promise;
  const body = into.querySelector('.source-body');
  let target = null, hit = false;
  for (let n = 1; n <= doc.numPages; n++) {
    const page = await doc.getPage(n);
    if (!body.isConnected) return false;  // the reader left
    const wide = Math.min(body.clientWidth, 900);
    const scale = wide / page.getViewport({scale: 1}).width;
    const view = page.getViewport({scale});
    const real = kept ? kept[n - 1] : n;
    const sheet = document.createElement('figure');
    sheet.className = 'source-page';
    sheet.innerHTML = `<figcaption>Page ${real}${of ? ` of ${of} in the full document` : ''}` +
      `</figcaption><div style="width:${view.width}px;height:${view.height}px"><canvas></canvas></div>`;
    body.append(sheet);
    const canvas = sheet.querySelector('canvas'), ratio = window.devicePixelRatio || 1;
    canvas.width = view.width * ratio;
    canvas.height = view.height * ratio;
    canvas.style.width = `${view.width}px`;
    await page.render({canvasContext: canvas.getContext('2d'), viewport: view,
      transform: ratio === 1 ? null : [ratio, 0, 0, ratio, 0, 0]}).promise;
    if (wantPage === real && !target) target = sheet;
    if (!quote || hit) continue;
    const items = (await page.getTextContent()).items.filter(i => i.str);
    let text = '';
    const starts = items.map(i => { const at = text.length; text += `${i.str} `; return at; });
    const found = findQuote(text, quote);
    if (!found) continue;
    hit = true;
    for (let k = 0; k < items.length; k++) {
      const item = items[k], from = starts[k], to = from + item.str.length;
      const a = Math.max(found[0], from), b = Math.min(found[1], to);
      if (a >= b) continue;
      const m = pdfjs.Util.transform(view.transform, item.transform);
      const tall = Math.hypot(m[2], m[3]), long = item.width * scale;
      const box = document.createElement('div');
      box.className = 'source-hit';
      box.style.left = `${m[4] + long * (a - from) / item.str.length}px`;
      box.style.width = `${long * (b - a) / item.str.length}px`;
      box.style.top = `${m[5] - tall * 0.9}px`;
      box.style.height = `${tall * 1.2}px`;
      sheet.querySelector('div').append(box);
    }
    target = sheet.querySelector('.source-hit') || sheet;
  }
  if (target) show(target);
  return hit;
}

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

// The page that lists every file of sources/.
export async function listSources(into) {
  const index = await (await fetch('sources/index.json')).json();
  for (const u of JSON.parse(site.uploaded_sources()))
    index[u.file] = {title: u.title, by: u.name, date: u.date, size: u.size};
  const rows = Object.entries(index).map(([name, s]) => {
    if (s.by) return `<tr><td><a href="#/source/${encodeURIComponent(name)}">${esc(s.title || name)}</a></td>` +
      `<td>${esc(name)}</td><td>whole file, ${(s.size / 1048576).toFixed(1)} MB, added by ${esc(s.by)} on ${esc(s.date)}</td></tr>`;
    const kept = s.pages ? `${s.pages.length} of ${s.of} pages kept (${s.pages.join(', ')})` : 'whole file';
    return `<tr><td><a href="#/source/${encodeURIComponent(name)}">${s.title || name}</a></td>` +
      `<td>${name}</td><td>${kept}</td></tr>`;
  }).join('');
  into.innerHTML = '<div class="source-view"><h1>Sources</h1><p class="source-note">Copies of the files ' +
    'that the scripts cite. A PDF keeps only its title page and the cited pages. ' +
    'Open one to read it.</p><table class="lookup"><tr><th>File</th><th>Name</th><th>Kept</th></tr>' +
    rows + '</table></div>';
}

export async function showSource(into, path) {
  const [file, query] = path.split('?');
  const name = decodeURIComponent(file);
  const params = new URLSearchParams(query || '');
  const quote = params.get('q') || '', page = Number(params.get('page')) || 0;
  into.innerHTML = '<div class="source-view"><header><h1></h1><p><a class="button" href="#" ' +
    'data-back>← Back</a> <a data-file target="_blank" rel="noopener">Open the file</a></p>' +
    '<p class="source-quote"></p><p class="source-note">Opening the file…</p></header>' +
    '<div class="source-body"></div></div>';
  const view = into.firstChild;
  view.querySelector('h1').textContent = name;
  view.querySelector('[data-back]').onclick = e => { e.preventDefault(); history.back(); };
  const csv = /^scripts\/[\w-]+\/[\w.-]+\.csv$/.test(name);  // the numbers of a script
  if (!csv && !/^\w[\w.-]*$/.test(name)) return note(view, 'This is not a file of sources/.');
  const url = csv ? name : `sources/${name}`;
  view.querySelector('[data-file]').href = url;
  if (quote) view.querySelector('.source-quote').textContent = `“${quote}”`;
  try {
    const there = await fetch(url, {method: 'HEAD'});
    if (!there.ok) return note(view, `The file ${url} is missing.`);
    const found = name.endsWith('.pdf') ? await showPdf(view, url, name, quote, page)
      : await showText(view, url, quote);
    note(view, !quote ? 'No exact location is recorded for this value yet.'
      : found ? 'The quote is highlighted in yellow.'
      : 'The quote was not found in this file.');
  } catch (e) {
    note(view, `The file did not open: ${e.message || e}`);
  }
}
