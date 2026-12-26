// The website. Python runs in the browser and does all the work.
// This file moves what Python makes onto the screen.
'use strict';

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.28.3/full/';
const view = document.getElementById('view');
const dialog = document.getElementById('dialog');
let python;        // Python, running in this browser
let site;          // the Python module showwork_site
let me = null;     // who is signed in on this computer: {name, face}
let pick = '';  // the character that is clicked, but not yet claimed
let marks;         // the callout types and flag levels
let config;        // which GitHub repository holds the scripts
let current = '';  // the script on screen
let trial = {};    // test values: {script id: {symbol: number}}. This browser only.

const esc = s => String(s).replace(/[&<>"']/g, c =>
  ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

// The last line of a Python error is the useful one.
const why = e => String(e.message || e).trim().split('\n').pop()
  .replace(/^[\w.]*Error: /, '');

const repoUrl = () => `https://github.com/${config.repo}`;

async function get(path) {
  const r = await fetch(`${path}?t=${Date.now()}`);  // skip the cache
  if (!r.ok) throw new Error(`Could not read ${path} (${r.status})`);
  return r.text();
}

function addScript(src) {
  return new Promise((done, failed) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = done;
    s.onerror = () => failed(new Error('Could not load Python. Check your internet.'));
    document.head.append(s);
  });
}

// The web server lets the browser keep a file for some minutes. The Python files
// are always new, so an old script or stylesheet beside them breaks each page.
// Compare the copy that the browser keeps with the file on the server.
async function oldCode() {
  const files = [...document.querySelectorAll('script[src^="site/"], link[href^="site/"]')]
    .map(e => e.getAttribute('src') || e.getAttribute('href'));
  const same = await Promise.all(files.map(async f => (await (await fetch(f)).text()) === await get(f)));
  return same.includes(false);
}

async function boot() {
  // one reload only, so that a fault here cannot reload without end
  const old = await oldCode().catch(() => false);
  if (old && !sessionStorage.getItem('showwork.reloaded')) {
    sessionStorage.setItem('showwork.reloaded', '1');
    return reloadNew();
  }
  if (!old) sessionStorage.removeItem('showwork.reloaded');
  config = JSON.parse(await get('site/config.json'));
  const listed = await teamList();
  const modules = ['showwork.py', 'showwork_figures.py', 'showwork_legacy.py', 'showwork_marks.py',
    'showwork_characters.py', 'showwork_avatar.py', 'showwork_quests.py', 'showwork_trades.py', 'showwork_page.py',
    'showwork_reports.py', 'showwork_lint.py', 'showwork_notes.py', 'showwork_values.py',
    'showwork_map.py', 'showwork_words.py', 'showwork_design.py', 'showwork_workbook.py',
    'showwork_site.py'];
  const files = [...modules, ...listed];
  const [texts] = await Promise.all(
    [Promise.all(files.map(get)), addScript(PYODIDE + 'pyodide.js')]);
  python = await loadPyodide({indexURL: PYODIDE});
  files.forEach((path, i) => {
    writeFile(path, texts[i]);
    if (i >= modules.length) fromTeam.set(path, texts[i]);
  });
  restoreWork();  // what this person did and did not share yet
  python.runPython("import sys; sys.path.insert(0, '/app')");
  for (const [i, path] of files.entries()) await loadNeeds(path, texts[i]);
  for (const item of outbox()) await loadNeeds(item.path, item.content);
  site = python.pyimport('showwork_site');
  marks = JSON.parse(site.marks());
  setProfile(storedProfile());
  showCount();
  addEventListener('hashchange', route);
  route();
}

async function loadPackages(code) {
  try {
    await python.loadPackagesFromImports(code);
  } catch (e) {
    console.warn(e);  // the script page then shows the Python error
  }
}

function showError(e) {
  view.innerHTML = '<h1>This page did not load</h1>' +
    `<p>${esc(why(e))}</p><details class="inner"><summary>Details</summary>` +
    `<pre class="error">${esc(e.message || e)}</pre></details><p><a href="#/">All scripts</a></p>`;
}

const hashPath = () => decodeURIComponent(location.hash.slice(1)) || '/';
const pageName = () => hashPath().startsWith('/s/') ? 'script'
  : hashPath().startsWith('/source/') ? 'source'
  : hashPath().startsWith('/design') ? 'design' : hashPath().slice(1) || 'home';

function route() {
  const path = hashPath();
  const page = pageName();
  for (const a of document.querySelectorAll('nav a[data-page]'))
    a.classList.toggle('on', a.dataset.page === (page === 'script' ? 'home' : page));
  if (dialog.open) dialog.close();
  document.body.classList.toggle('onmap', page === 'map');
  document.body.classList.toggle('ondiagram', page === 'diagram');
  view.classList.toggle('hide-warnings', page === 'script');  // until a person asks
  try {
    if (page === 'script') {
      const [id, query] = path.slice(3).split('?');  // ?go=v12 opens that value
      showScript(id);
      const go = new URLSearchParams(query || '').get('go');
      if (go) requestAnimationFrame(() => globalThis.go?.(go));
    }
    else if (page === 'source') {  // the raw hash: the quote can hold & and ?
      view.innerHTML = '';
      import('./source.js').then(m => m.showSource(view, location.hash.slice('#/source/'.length)))
        .catch(showError);
    }
    else if (page === 'sources') {
      view.innerHTML = '';
      import('./source.js').then(m => m.listSources(view)).catch(showError);
    }
    else if (page === 'map') location.replace('#/diagram');  // the Diagram page took its place
    else if (page === 'diagram') { dview = null; showDiagram(); }
    else if (page === 'design') showDesign();
    else if (page === 'cad') { view.innerHTML = site.cad_table(); drawReport(view); drawCad(view); }
    else if (page === 'checks') view.innerHTML = site.checks_page();
    else if (page === 'import' || page === 'add') showImport();
    else if (page === 'ai') showGuide();
    else if (page === 'quests') view.innerHTML = site.quests();
    else if (page === 'trades') { view.innerHTML = site.trades(); drawTrades(view); }
    else if (page === 'me') showMe();
    else if (page === 'tutorial') showTutorial();
    else if (page === 'share') showShare();
    else if (page === 'reports') view.innerHTML = site.reports(JSON.stringify(
      outbox().flatMap(i => recordsIn(i.content).map(r => r.id))));
    else {
      view.innerHTML = site.home();
      wireHomeDrop();
    }
  } catch (e) {
    showError(e);
  }
  tour.place(page);
  rail.draw();
  notes.place();
  scrollTo(0, 0);
  document.body.dataset.ready = page;
}

addEventListener('click', e => {
  if (e.target.closest('[data-warnings]')) view.classList.toggle('hide-warnings');
});

// The diagram: click a box to light each value before and after it.
let everyStep = false, hidePassed = false;
function lightChain(box) {
  const all = view.querySelector('.diagram');
  const again = box && box.classList.contains('picked');
  for (const e of all.querySelectorAll('.lit,.picked')) e.classList.remove('lit', 'picked');
  all.classList.toggle('focus', !!box && !again);
  if (!box || again) return;
  box.classList.add('picked');
  const edges = [...all.querySelectorAll('path[data-a]')].map(p => [p.dataset.a, p.dataset.b, p]);
  for (const b of all.querySelectorAll('.dbox[data-from]'))  // across two bands
    edges.push([b.dataset.from, b.dataset.id, null]);
  const lit = new Set([box.dataset.id]);
  for (const [from, to] of [[0, 1], [1, 0]]) {  // forward, then back
    const seen = [box.dataset.id];
    while (seen.length) {
      const id = seen.pop();
      for (const e of edges) if (e[from] === id) {
        e[2]?.classList.add('lit');
        if (!lit.has(e[to])) { lit.add(e[to]); seen.push(e[to]); }
      }
    }
  }
  for (const b of all.querySelectorAll('.dbox[data-id]'))
    if (lit.has(b.dataset.id)) b.classList.add('lit');
}
addEventListener('click', e => {
  if (pageName() !== 'diagram' || e.target.closest('a,label,input,nav,dialog')) return;
  if (!view.querySelector('.diagram')) return;
  const box = e.target.closest('.dbox[data-id]');
  if (e.target.closest('[data-dedit]')) return setEditing(!editing);
  if (editing && box) return editBox(box);
  if (e.target.closest('.dtrial')) return;
  lightChain(box);
});
addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.matches('.dbox[data-id]'))
    editing ? editBox(e.target) : lightChain(e.target);
  if (e.key.toLowerCase() === 's' && e.shiftKey && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    quickShare();
  }
});
document.addEventListener('click', e => {  // a plain click shares. Shift or Cmd opens the page.
  const link = e.target.closest('#share');
  if (!link || e.shiftKey || e.metaKey || e.ctrlKey) return;
  e.preventDefault();
  quickShare();
});
addEventListener('change', e => {
  if (e.target.matches('[data-every-step]')) everyStep = e.target.checked;
  else if (e.target.matches('[data-hide-passed]')) hidePassed = e.target.checked;
  else return;
  showDiagram();
});

// The diagram is one canvas: wheel or pinch to zoom, drag to move, search to
// turn every box gray except the ones that match.
let dview = null, dquery = '', dturn = -1;  // dview: {x, y, k}, the canvas position
const DZOOM = [0.1, 3];

// Escape shows every box again: no key filter, highlight, chain or search.
addEventListener('keydown', e => {
  if (e.key !== 'Escape' || pageName() !== 'diagram' || document.querySelector('dialog[open]')) return;
  const all = view.querySelector('.diagram');
  if (!all) return;
  dshown.clear();
  dunverified = false;
  dquery = '';
  const input = all.querySelector('[data-dsearch]');
  if (input) input.value = '';
  lightChain(null);
  searchDiagram(false);
  filterDiagram();
});

function showDiagram() {
  view.innerHTML = site.diagram(everyStep, false, hidePassed, JSON.stringify(trial));
  const box = view.querySelector('.dview'), world = view.querySelector('.dworld');
  if (!box) return;
  const input = view.querySelector('[data-dsearch]');
  input.value = dquery;
  for (const b of world.querySelectorAll('.dbox[data-id]'))
    b.dataset.text = (b.textContent + ' ' + (b.dataset.tip || '')).toLowerCase();
  trialBar();
  sizeDiagram();
  arrangeDiagram();
  if (!dview) fitDiagram();
  else placeDiagram();
  searchDiagram(false);
  filterDiagram();
  setEditing(editing);
}

// Edit mode: a click on a box opens what a person can do with its value.
let editing = false;
function setEditing(on) {
  editing = on;
  const all = view.querySelector('.diagram');
  if (!all) return;
  if (on) lightChain(null);
  all.classList.toggle('editing', on);
  const button = all.querySelector('[data-dedit]');
  button.setAttribute('aria-pressed', String(on));
  button.textContent = on ? 'Editing: click a box' : 'Edit';
}

// A small menu in the dialog. choices: [words, what to do].
function menu(title, inside, choices) {
  dialog.innerHTML = `<h3>${esc(title)}</h3>${inside}<div class="menu">` +
    choices.map(([words], n) => `<button type="button" class="small" data-n="${n}">${esc(words)}</button>`).join('') +
    '</div><div class="acts"><button type="button" data-close>Cancel</button></div>';
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  for (const b of dialog.querySelectorAll('[data-n]'))
    b.onclick = () => { dialog.close(); choices[Number(b.dataset.n)][1](); };
  if (!dialog.open) dialog.showModal();
}

function editBox(box) {
  const members = JSON.parse(box.dataset.edit);
  if (members.length === 1) return members[0].input ? inlineEdit(box, members[0]) : editValue(members[0]);
  menu('Which value?', '', members.map(m => [`${m.label} = ${m.value}`, () => editValue(m)]));
}

// Put a test value in place and draw the diagram again. A value that breaks the math is undone.
function tryNumber(m, text) {
  const number = text.trim() === '' ? NaN : Number(text);
  if (!Number.isFinite(number)) return tell('Not a number', `“${text}” is not a number.`);
  const before = JSON.stringify(trial);
  trial[m.script] = {...trial[m.script]};
  if (number === m.official) delete trial[m.script][m.item];
  else trial[m.script][m.item] = number;
  if (!Object.keys(trial[m.script]).length) delete trial[m.script];
  try {
    saveTrial();
    showDiagram();
  } catch (err) {
    trial = JSON.parse(before);
    saveTrial();
    showDiagram();
    tell('That value breaks the math', why(err));
  }
}

// In edit mode a click turns the value of a box into a field. Enter keeps it as a test.
function inlineEdit(box, m) {
  if (box.querySelector('.dinput')) return;
  const shown = box.querySelector('b');
  const row = document.createElement('span');
  row.className = 'dedit-row';
  row.innerHTML = `<input class="dinput" inputmode="decimal" aria-label="${esc(m.label)}" value="${m.number}">` +
    `<span>${esc(m.unit === '-' ? '' : m.unit)}</span>` +
    '<button type="button" class="small" data-dmore title="Sign off, mark, or open its page">…</button>';
  shown.hidden = true;
  box.append(row);
  const input = row.querySelector('input');
  const close = () => { row.remove(); shown.hidden = false; };
  input.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.key === 'Enter') { e.preventDefault(); const text = input.value; close(); if (Number(text) !== m.number) tryNumber(m, text); }
    if (e.key === 'Escape') { e.preventDefault(); close(); }
  });
  row.addEventListener('click', e => {
    e.stopPropagation();
    if (e.target.closest('[data-dmore]')) { close(); editValue(m); }
  });
  input.addEventListener('blur', () => setTimeout(() => {
    if (!row.isConnected || row.contains(document.activeElement)) return;
    const text = input.value;
    close();
    if (Number(text) !== m.number) tryNumber(m, text);
  }, 150));
  input.focus();
  input.select();
}

// The test values, at the top of the diagram: save them for the team, or drop them.
function testedValues() {
  const found = new Map();  // "script:item" -> the box member, once
  for (const box of view.querySelectorAll('.dbox[data-edit]'))
    for (const m of JSON.parse(box.dataset.edit))
      if (trial[m.script]?.[m.item] !== undefined) found.set(`${m.script}:${m.item}`, m);
  return [...found.values()];
}

function trialBar() {
  const all = view.querySelector('.diagram');
  const list = all ? testedValues() : [];
  if (!list.length) return;
  const bar = document.createElement('div');
  bar.className = 'dtrial';
  bar.innerHTML = `<b>Testing ${list.length} changed value${list.length === 1 ? '' : 's'}</b> ` +
    '<span>Only this browser sees them.</span> ' +
    list.map(m => `<code>${esc(m.label)}: ${m.official} → ${trial[m.script][m.item]} ${esc(m.unit === '-' ? '' : m.unit)}</code>`).join(' ') +
    ' <button type="button" class="small primary" data-dsave>Save as official…</button>' +
    ' <button type="button" class="small" data-ddrop>Discard</button>';
  all.querySelector('header').prepend(bar);
}

function saveTested() {
  const list = testedValues();
  const scripts = [...new Set(list.map(m => m.script))];
  ask('Save as official values',
    '<p>These replace the official values for the whole team:</p><ul>' +
    list.map(m => `<li>${esc(m.label)}: ${m.official} → <b>${trial[m.script][m.item]}</b> ${esc(m.unit === '-' ? '' : m.unit)}</li>`).join('') +
    '</ul><p class="cite">Each changed page starts a new version. Its sign-offs go to the archive, ' +
    'so you sign them again.</p>' + nameBox() +
    '<label>Why do you change it? (optional)<input name="reason"></label>',
    'Yes, save them', f => {
      remember(f.name);
      const tested = JSON.stringify(trial);
      const made = scripts.map(s => site.new_record('version', s, JSON.stringify(f), tested));
      made.forEach(send);
    }, false);
}

addEventListener('click', e => {
  if (e.target.closest('[data-dsave]')) saveTested();
  else if (e.target.closest('[data-ddrop]')) {
    for (const m of testedValues()) delete trial[m.script];
    saveTrial();
    showDiagram();
  }
});

function editValue(m) {
  menu('Edit a value', `<p><b>${esc(m.label)} = ${esc(m.value)}</b></p>`, [
    ['Sign off…', () => signDialog({item: m.item, label: m.label, value: m.value}, m.script)],
    ...(m.input ? [['Change the value…', () => changeValue(m)]] : []),
    ['Fudge factor…', () => tagDialog(m.script, m.item, m.tag)],
    ['Open on its page', () => { location.hash = `#/s/${m.script}?go=${m.key}`; }],
  ]);
}

function changeValue(m) {
  ask('Change the value',
    `<p><b>${esc(m.label)} = ${esc(m.value)}</b></p>` +
    `<label>New number${m.unit && m.unit !== '-' ? ` (in ${esc(m.unit)})` : ''}` +
    '<input name="number" inputmode="decimal" autocomplete="off"></label>' +
    '<label>Why do you change it?<input name="reason" autocomplete="off"></label>' + nameBox() +
    '<p class="cite">This replaces the official value for the whole team. ' +
    'The sign-offs of its script go to the archive.</p>',
    'Replace the official value',
    f => {
      const number = Number(f.number);
      if (!f.number.trim() || !Number.isFinite(number)) throw new Error('Type a number.');
      if (!f.name.trim()) throw new Error('Type your name.');
      remember(f.name);
      send(site.new_record('version', m.script, JSON.stringify({name: f.name, reason: f.reason}),
        JSON.stringify({[m.script]: {[m.item]: number}})));
    }, false);
}

function sizeDiagram() {
  const box = view.querySelector('.dview');
  if (!box || pageName() !== 'diagram') return;
  box.style.height = `${Math.max(320, innerHeight - (box.getBoundingClientRect().top + scrollY) - 16)}px`;
}
addEventListener('resize', sizeDiagram);

// Pack the bands side by side in rows, not one under another, so the canvas
// fills a wide window. Try several row widths and keep the one that can be
// shown the largest.
function arrangeDiagram() {
  const box = view.querySelector('.dview'), world = view.querySelector('.dworld');
  const bands = [...world.querySelectorAll('.band')];
  if (!bands.length) return;
  const size = bands.map(b => [b.offsetWidth, b.offsetHeight]);
  const gap = 28;
  const pack = (order, limit) => {
    const at = new Map();
    let x = 0, y = 0, row = 0, wide = 0;
    for (const i of order) {
      const [w, h] = size[i];
      if (x > 0 && x + w > limit) { x = 0; y += row + gap; row = 0; }
      at.set(i, [x, y]);
      x += w + gap; row = Math.max(row, h); wide = Math.max(wide, x - gap);
    }
    return { at, wide, tall: y + row };
  };
  const inOrder = bands.map((_, i) => i);
  const tallFirst = [...inOrder].sort((a, b) => size[b][1] - size[a][1]);
  const total = size.reduce((n, [w]) => n + w + gap, 0), most = Math.max(...size.map(z => z[0]));
  let best = null;
  for (const order of [inOrder, tallFirst])
    for (let f = 0; f <= 24; f++) {
      const t = pack(order, most + (total - most) * f / 24);
      const k = Math.min(box.clientWidth / t.wide, box.clientHeight / t.tall);
      if (!best || k > best.k + 1e-9) best = { ...t, k };
    }
  bands.forEach((b, i) => {
    b.style.left = `${best.at.get(i)[0]}px`;
    b.style.top = `${best.at.get(i)[1]}px`;
  });
  world.style.width = `${best.wide}px`;
  world.style.height = `${best.tall}px`;
  world.classList.add('packed');
}

function placeDiagram() {
  const world = view.querySelector('.dworld');
  if (!world) return;
  world.style.transform = `translate(${dview.x}px,${dview.y}px) scale(${dview.k})`;
  // the faces of the people show only when the boxes are large enough to see them
  view.querySelector('.diagram').classList.toggle('near', dview.k >= 0.7);
}

// The key is a filter: the kinds that are on stay, all other boxes turn gray.
const dshown = new Set();  // the selectors of the keys that are on
let dunverified = false;   // orange fill on the values that nobody verified
function filterDiagram() {
  const all = view.querySelector('.diagram');
  if (!all) return;
  for (const key of all.querySelectorAll('[data-dkey]'))
    key.setAttribute('aria-pressed', String(dshown.has(key.dataset.dkey)));
  all.classList.toggle('show-unverified', dunverified);
  const box = all.querySelector('[data-show-unverified]');
  if (box) box.checked = dunverified;
  const pick = [...dshown].join(',');
  const boxes = [...all.querySelectorAll('.dbox[data-id]')];
  for (const b of boxes) b.classList.toggle('keep', !!pick && b.matches(pick));
  all.classList.toggle('filtering', !!pick);
  const count = all.querySelector('[data-dcount]');
  if (!dquery) count.textContent = pick ? `${boxes.filter(b => b.classList.contains('keep')).length} shown` : '';
}
addEventListener('change', e => {
  if (!e.target.matches('[data-show-unverified]')) return;
  dunverified = e.target.checked;
  filterDiagram();
});
addEventListener('click', e => {
  const key = e.target.closest('[data-dkey]');
  if (!key) return;
  const pick = key.dataset.dkey;
  if (e.shiftKey || e.metaKey || e.ctrlKey) {  // add this kind, or take it away
    if (!dshown.delete(pick)) dshown.add(pick);
  } else {  // only this kind. A second click shows all again.
    const again = dshown.size === 1 && dshown.has(pick);
    dshown.clear();
    if (!again) dshown.add(pick);
  }
  filterDiagram();
});

// Show the boxes in `only`, or the whole picture, as large as fits.
function fitDiagram(only) {
  const box = view.querySelector('.dview'), world = view.querySelector('.dworld');
  if (!box) return;
  let x = 0, y = 0, w = world.offsetWidth, h = world.offsetHeight;
  if (only?.length) {
    const at = only.map(b => { let l = 0, t = 0, n = b;  // offset from the world
      for (; n && n !== world; n = n.offsetParent) { l += n.offsetLeft; t += n.offsetTop; }
      return [l, t, l + b.offsetWidth, t + b.offsetHeight]; });
    x = Math.min(...at.map(a => a[0])); y = Math.min(...at.map(a => a[1]));
    w = Math.max(...at.map(a => a[2])) - x; h = Math.max(...at.map(a => a[3])) - y;
  }
  const pad = 24;
  const k = Math.min(Math.max(Math.min((box.clientWidth - 2 * pad) / w, (box.clientHeight - 2 * pad) / h, only?.length ? 1 : 1.5), DZOOM[0]), DZOOM[1]);
  dview = { k, x: (box.clientWidth - w * k) / 2 - x * k, y: (box.clientHeight - h * k) / 2 - y * k };
  placeDiagram();
}

// Zoom by `factor`, keeping the point (cx, cy) of the window where it is.
function zoomDiagram(factor, cx, cy) {
  const box = view.querySelector('.dview');
  if (!box || !dview) return;
  const k = Math.min(Math.max(dview.k * factor, DZOOM[0]), DZOOM[1]);
  if (cx === undefined) { cx = box.clientWidth / 2; cy = box.clientHeight / 2; }
  dview.x = cx - (cx - dview.x) * (k / dview.k);
  dview.y = cy - (cy - dview.y) * (k / dview.k);
  dview.k = k;
  placeDiagram();
}

function searchDiagram(jump) {
  const all = view.querySelector('.diagram');
  if (!all) return;
  const words = dquery.toLowerCase().split(/\s+/).filter(Boolean);
  const hits = [];
  for (const b of all.querySelectorAll('.dbox[data-id]')) {
    const hit = words.length > 0 && words.every(w => b.dataset.text.includes(w));
    b.classList.toggle('hit', hit);
    if (hit) hits.push(b);
  }
  all.classList.toggle('searching', words.length > 0);
  const count = all.querySelector('[data-dcount]');
  count.textContent = words.length ? `${hits.length} found` : '';
  if (!words.length && dshown.size) filterDiagram();
  if (!jump || !hits.length) return;
  dturn = jump === 'next' ? (dturn + 1) % hits.length : -1;
  fitDiagram(jump === 'next' ? [hits[dturn]] : hits);
}

addEventListener('input', e => {
  if (!e.target.matches('[data-dsearch]')) return;
  dquery = e.target.value;
  dturn = -1;
  searchDiagram('all');
});
addEventListener('keydown', e => {
  if (!e.target.matches('[data-dsearch]')) return;
  if (e.key === 'Enter') { e.preventDefault(); searchDiagram('next'); }
  if (e.key === 'Escape') { e.target.value = dquery = ''; searchDiagram(false); }
});
addEventListener('click', e => {
  const b = e.target.closest('[data-dzoom]');
  if (!b) return;
  if (b.dataset.dzoom === 'fit') fitDiagram();
  else zoomDiagram(b.dataset.dzoom === 'in' ? 1.3 : 1 / 1.3);
});
addEventListener('wheel', e => {
  const box = e.target.closest?.('.dview');
  if (!box || !dview) return;
  e.preventDefault();
  const at = box.getBoundingClientRect();
  zoomDiagram(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015)), e.clientX - at.left, e.clientY - at.top);
}, { passive: false });

const touches = new Map();  // pointer id -> last position
let moved = 0, pinch = 0;
addEventListener('pointerdown', e => {
  const box = e.target.closest?.('.dview');
  if (!box || !dview || e.target.closest('a')) return;
  touches.set(e.pointerId, [e.clientX, e.clientY]);
  moved = 0;
  pinch = 0;
  box.classList.add('drag');
});
addEventListener('pointermove', e => {
  if (!touches.has(e.pointerId) || !dview) return;
  const box = view.querySelector('.dview'), at = box.getBoundingClientRect();
  const [px, py] = touches.get(e.pointerId);
  touches.set(e.pointerId, [e.clientX, e.clientY]);
  if (touches.size === 2) {  // two fingers: zoom around their middle
    const [a, b] = [...touches.values()];
    const gap = Math.hypot(a[0] - b[0], a[1] - b[1]);
    if (pinch) zoomDiagram(gap / pinch, (a[0] + b[0]) / 2 - at.left, (a[1] + b[1]) / 2 - at.top);
    pinch = gap;
    moved = 99;
    return;
  }
  moved += Math.abs(e.clientX - px) + Math.abs(e.clientY - py);
  dview.x += e.clientX - px;
  dview.y += e.clientY - py;
  placeDiagram();
});
for (const type of ['pointerup', 'pointercancel'])
  addEventListener(type, e => {
    touches.delete(e.pointerId);
    pinch = 0;
    if (!touches.size) view.querySelector('.dview')?.classList.remove('drag');
  });
addEventListener('click', e => {  // a drag is not a click on the box under it
  if (moved > 5 && e.target.closest?.('.dview')) { e.stopPropagation(); e.preventDefault(); moved = 0; }
}, true);

// The whole map in one window: scale it to the space below the title.
function fitMap() {
  const box = view.querySelector('.chain'), map = box?.querySelector('.map');
  if (!map || pageName() !== 'map') return;
  const wide = parseFloat(map.style.width), tall = parseFloat(map.style.height);
  const room = Math.max(320, innerHeight - (box.getBoundingClientRect().top + scrollY) - 20);
  box.style.height = `${room}px`;  // first: the height can bring a scrollbar
  const across = box.clientWidth;
  const k = Math.min((across - 8) / wide, (room - 8) / tall, 1.8);
  map.style.transform = `scale(${k})`;
  map.style.margin = `${(room - tall * k) / 2}px 0 0 ${(across - wide * k) / 2}px`;
}
addEventListener('resize', fitMap);

// ---------------------------------------------------------------- one script

const onTutorial = () => location.hash === '#/tutorial';

function showScript(id) {
  let html;
  try {
    html = site.script(id, JSON.stringify(trial));  // may raise
  } catch (e) {
    // A script that does not run at all still needs the buttons that repair it.
    if (!JSON.parse(site.all_ids()).includes(id) || runs(id)) throw e;
    html = `<h1>This script did not run</h1><p class="cite">scripts/${esc(id)}.py</p>` +
      `<pre class="error">${esc(why(e))}</pre>` +
      '<p><button class="small" data-download="">Download script</button></p>';
  }
  current = id;
  const state = site.status(id);
  const crumbs = id.startsWith('tutorial/') ? '<a href="#/tutorial">← Tutorial</a>' :
    '<a href="#/">← All scripts</a>' +
    (waiting(id) ? '<a href="#/share">Not shared yet. Share it</a>' : '') +
    (state === 'deleted' ? '' : '<span class="pagebar"><button class="small" data-new-version>Upload a new version…</button>' +
      (state ? '' : '<button class="small" data-archive>Archive…</button>') +
      '<button class="small" data-delete>Delete…</button></span>');
  view.innerHTML = `<div class="crumbs">${crumbs}</div>${html}`;
  drawReport(view);
  const choices = sweepChoices();
  const first = choices.find(c => c.uncertain) || choices[0];
  if (first) addRange(first.ref);
}

// Does a script run with the official values?
function runs(id) {
  try {
    site.script(id, '{}');
    return true;
  } catch {
    return false;
  }
}

function showTutorial() {
  current = PRACTICE_SCRIPT;
  storyFiles();  // before Sam's change, the script has no check from Sam
  if (!practiceDone()) return showFirstImport();
  view.innerHTML = site.tutorial(JSON.stringify(trial), tour.friendHere());
  current = PRACTICE_SCRIPT;
  drawReport(view);
  addRange(`${PRACTICE_SCRIPT}:v`, 10, 35);  // speed makes the best chart
  tour.apply();  // hide the parts that the story has not reached
}

// Show new work on the page that is open, and stay at the same place.
function refresh() {
  if (view.querySelector('.scan')) return;  // news must not stop a scan
  if (pageName() === 'script' || pageName() === 'tutorial') return redraw();
  const y = scrollY;
  route();
  scrollTo(0, y);
}

// Draw the page again and keep what the reader had open.
function redraw() {
  saveTrial();
  const open = [...view.querySelectorAll('details[id][open]')].map(d => d.id);
  const trace = view.querySelector('.result.selected')?.dataset.trace;
  const sweep = view.querySelector('.sweep') && readSweep();
  const y = scrollY;
  if (onTutorial()) showTutorial();
  else showScript(current);
  for (const id of open) {
    const d = document.getElementById(id);
    if (d) d.open = true;
  }
  if (trace) showTrace(trace);
  if (sweep) restoreSweep(sweep);
  rail.draw();
  scrollTo(0, y);
}

function restartTutorial() {
  ask('Start the tutorial again?', '<p>This erases your practice saves. Your real work stays.</p>',
    'Start over', () => {
      store.drop(PRACTICE_BOX);
      store.drop(TOUR);
      store.drop(IMPORTED);
      for (const id of Object.keys(trial))
        if (id.startsWith('tutorial/')) delete trial[id];
      saveTrial();
      location.reload();
    });
}

view.addEventListener('change', e => {
  const file = e.target.closest('input[data-load-work]');
  if (file?.files[0]) loadWork(file.files[0]);
  const box = e.target.closest('input[data-ref]');
  if (!box) return;
  const [script, symbol] = box.dataset.ref.split(':');
  const number = box.value.trim() === '' ? NaN : Number(box.value);
  const before = JSON.stringify(trial);
  trial[script] = trial[script] || {};
  if (!Number.isFinite(number) || number === Number(box.dataset.official))
    delete trial[script][symbol];
  else trial[script][symbol] = number;
  if (!Object.keys(trial[script]).length) delete trial[script];
  const top = box.getBoundingClientRect().top;
  setTimeout(() => {  // after the cursor moves to the next box
    const focus = document.activeElement?.dataset?.ref;
    try {
      redraw();
      if (trial[PRACTICE_SCRIPT]) tour.did('trial');
    } catch (err) {
      trial = JSON.parse(before);
      redraw();
      tell('That value breaks the math', why(err));
    }
    const again = view.querySelector(`input[data-ref="${box.dataset.ref}"]`);
    if (again) scrollBy(0, again.getBoundingClientRect().top - top);
    if (focus) view.querySelector(`input[data-ref="${focus}"]`)?.focus({preventScroll: true});
  }, 0);
});

// A reader turned a 3D plot.
for (const kind of ['pointerdown', 'keydown'])
  view.addEventListener(kind, e => {
    const plot = e.target.closest('.plot3d canvas');
    if (!plot) return;
    tour.did('figures');
    if (plot.closest('#figures .figure:last-of-type')) tour.did('route');  // the last figure
  });

// A reader opened a step.
view.addEventListener('toggle', e => {
  if (e.target.classList.contains('step') && e.target.open) tour.did('math');
}, true);

// A row on the Checks page opens its script at that value.
function openCheck(row) {
  const {open, key} = row.dataset;
  addEventListener('hashchange', () => go(key), {once: true});
  location.hash = `#/s/${open}`;
}

view.addEventListener('click', e => {
  const button = e.target.closest('button');
  if (!button) {
    const row = e.target.closest('[data-open]');
    if (row) {
      e.preventDefault();
      openCheck(row);
    }
    return;
  }
  const about = button.closest('[data-item]')?.dataset;
  const has = name => button.hasAttribute(name);
  if (has('data-sign')) signDialog(about);
  else if (has('data-comment')) commentDialog(about);
  else if (has('data-flag')) flagDialog(about);
  else if (has('data-require')) requireDialog(about?.item);
  else if (has('data-check-edit')) checkDialog(button.dataset);
  else if (has('data-check-drop')) deleteCheck(button.dataset);
  else if (has('data-require-edit'))
    requireDialog(undefined, button.dataset.requireEdit, button.dataset.script ?? current);
  else if (has('data-accept')) acceptDialog(about, button.dataset.accept);
  else if (has('data-resolve'))
    closeDialog(button.dataset.resolve, button.dataset.what, button.dataset.script ?? current);
  else if (has('data-need')) questDialog({script: current, item: about.item, title: about.label});
  else if (has('data-new-quest')) questDialog({});
  else if (has('data-new-trade')) tradeDialog();
  else if (has('data-edit-trade')) tradeDialog(JSON.parse(button.closest('[data-trade]').dataset.trade));
  else if (has('data-edit-found')) editFoundDialog(button.dataset);
  else if (has('data-edit-quest')) editQuestDialog(button.closest('[data-quest]').dataset);
  else if (has('data-comment-quest')) questNoteDialog(button.closest('[data-quest]').dataset);
  else if (has('data-comment-done')) questNoteDialog(button.dataset);
  else if (has('data-claim')) claimDialog(button.closest('[data-quest]').dataset);
  else if (has('data-found')) foundDialog(button.closest('[data-quest]').dataset);
  else if (has('data-try')) tryIt(button.dataset);
  else if (has('data-pick')) choose(button);
  else if (has('data-take')) claimCharacter();
  else if (has('data-share-me')) send(site.new_record('person', '', JSON.stringify(me)));
  else if (has('data-signin')) signIn(button.dataset.signin);
  else if (has('data-signout')) { setProfile(null); pick = ''; showMe(); }
  else if (has('data-restart')) restartTutorial();
  else if (has('data-report')) reportDialog(button.dataset.report);
  else if (has('data-fix')) fixDialog(button.dataset.fix, button.dataset.state);
  else if (has('data-share-all')) shareAll();
  else if (has('data-share-file')) shareFile(button.dataset.shareFile);
  else if (has('data-unkeep')) unkeep(button.dataset.unkeep);
  else if (has('data-check-team')) lookForNews(true);
  else if (has('data-download-work')) downloadWork();
  else if (has('data-reset')) { trial = {}; redraw(); }
  else if (has('data-replace')) replaceDialog();
  else if (has('data-download')) saveScripts(button.dataset.download);
  else if (has('data-new-version')) uploadDialog(current);
  else if (has('data-use-version')) useVersion(button.dataset.useVersion);
  else if (has('data-archive')) archiveDialog(current);
  else if (has('data-delete')) deleteDialog(current);
  else if (has('data-restore')) restoreDialog(button.dataset.restore);
  else if (has('data-link')) linkDialog(current, button.dataset.link, button.closest('details.step').id);
  else if (has('data-unlink')) unlinkDialog(button.dataset.unlink);
  else if (has('data-link-map')) linkDialog();
  else if (has('data-sort'))
    moveValue(button.dataset.sort, !!button.dataset.trivial, button.closest('details.step').id);
  else if (has('data-drop-quest')) dropDialog(button.closest('[data-quest]').dataset);
  else if (has('data-undrop')) bringBack(button.dataset);
  else if (has('data-tag'))
    tagDialog(current, button.dataset.tag, button.dataset.now, button.closest('details.step')?.id);
  else if (has('data-save-key')) useKey();
  else if (has('data-drop-key')) dropKey();
  else if (has('data-add-range')) addRange();
  else if (has('data-drop-range')) { button.closest('.sweep-row').remove(); countRanges(); }
  else if (has('data-run')) runSweep();
});

// ---------------------------------------------------------------- dialogs

// draft false: do not bring back what a person typed the last time.
function ask(title, inside, yes, onYes, draft = true) {
  dialog.innerHTML = `<form><h3>${esc(title)}</h3>${inside}<p class="err"></p>` +
    '<div class="acts"><button type="button" data-close>Cancel</button>' +
    `<button class="primary">${esc(yes)}</button></div></form>`;
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  const form = dialog.querySelector('form');
  const key = [title, current, form.querySelector('p b')?.textContent].join('|');
  if (draft && keepDraft(form, key) && onTutorial()) tour.did('autosave');
  form.onsubmit = e => {
    e.preventDefault();
    try {
      onYes(Object.fromEntries(new FormData(form)));
      dropDraft(key);
    } catch (err) {
      dialog.querySelector('.err').textContent = why(err);
    }
  };
  if (!dialog.open) dialog.showModal();
}

function tell(title, text) {
  dialog.innerHTML = `<h3>${esc(title)}</h3><p>${esc(text)}</p>` +
    '<div class="acts"><button class="primary" data-close>OK</button></div>';
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  dialog.showModal();
}

function remembered() {
  try { return localStorage.getItem('showwork-name') || ''; } catch { return ''; }
}

function remember(name) {
  try { localStorage.setItem('showwork-name', name); } catch { /* private window */ }
}

function signDialog(about, script = current) {
  // The name box holds the signed-in name only. A sign-off stays a choice.
  ask('Sign off',
    '<p>You tell your team that you checked this value:</p>' +
    `<p><b>${esc(about.label)} = ${esc(about.value)}</b></p>` +
    '<p class="cite">A sign-off is optional. Sign only what you checked.</p>' +
    signBox() +
    '<label>What you checked (optional)<input name="note" autocomplete="off"></label>',
    'Sign off',
    f => send(site.new_record('signoff', script,
      JSON.stringify({...f, item: about.item}))));
}

// A row of round buttons. Exactly one is on.
function picks(name, options, chosen) {
  const on = options.some(o => o.key === chosen) ? chosen : options[0].key;
  return '<div class="picks">' + options.map(o =>
    `<label><input type="radio" name="${name}" value="${esc(o.key)}"${o.key === on ? ' checked' : ''}>` +
    `<span>${o.icon}${esc(o.name)}</span></label>`).join('') + '</div>';
}

// A name box. A signed-in person finds their name there, and can change it.
const nameBox = () => `<label>Your name<input name="name" value="${esc(myName())}"></label>`;
// The same for a sign-off: only the signed-in name, never a name that was typed once.
const signBox = () => `<label>Your name<input name="name" autocomplete="off" value="${esc(me?.name || '')}"></label>`;

function commentDialog(about) {
  const isValue = about.value !== undefined;  // only a value can have a prediction
  const kinds = marks.kinds.filter(k => isValue || k.key !== 'expect');
  ask('Add a comment',
    `<p><b>${esc(about.label)}</b>${isValue ? ` = ${esc(about.value)}` : ''}</p>` +
    picks('kind', kinds) +
    '<div class="predict"><label>I expect (number)<input name="low" type="number" step="any"></label>' +
    '<label>up to (optional)<input name="high" type="number" step="any"></label></div>' +
    nameBox() + '<label><span class="hint"></span><textarea name="text" rows="3"></textarea></label>',
    'Post it',
    f => {
      remember(f.name);
      send(site.new_record('comment', current, JSON.stringify({...f, item: about.item})));
    });
  const update = () => {
    const key = dialog.querySelector('[name=kind]:checked').value;
    dialog.querySelector('.predict').hidden = key !== 'expect';
    dialog.querySelector('.hint').textContent = kinds.find(k => k.key === key).hint;
  };
  for (const radio of dialog.querySelectorAll('[name=kind]')) radio.onchange = update;
  update();
}

function flagDialog(about) {
  ask('Raise a flag',
    `<p><b>${esc(about.label)} = ${esc(about.value)}</b></p>` +
    picks('level', marks.flags.map(f => ({key: f.key, icon: f.icon, name: f.quote}))) +
    `<p class="cite">${marks.flags.map(f => `“${esc(f.quote)}” = ${esc(f.meaning)}`).join('<br>')}</p>` +
    nameBox() + '<label>What is wrong?<textarea name="text" rows="3"></textarea></label>',
    'Raise the flag',
    f => {
      remember(f.name);
      send(site.new_record('flag', current, JSON.stringify({...f, item: about.item})));
    });
}

const RULE_WORDS = [['min', 'at least'], ['max', 'at most'],
  ['between', 'between'], ['equal', 'equal to']];

// A limit that a value must keep. item: the value that the person clicked.
// old: the id of the requirement that the person edits.
// tune: a check of the script that the person edits.
function requireDialog(item, old, script = current, tune = null) {
  const data = JSON.parse(site.require_choices(script));
  const was = tune ?? data.rules[old];
  const picked = was?.item ?? item;
  const value = symbol => data.values.find(v => v.symbol === symbol) ?? data.values[0];
  const option = (key, words, on) =>
    `<option value="${esc(key)}"${on ? ' selected' : ''}>${esc(words)}</option>`;
  const units = (v, unit) => v.units.map(u =>
    option(u, u === '-' ? 'no unit' : u, u === unit)).join('');
  const first = value(picked);
  const number = (name, label, start) => `<label class="${name}">${label}` +
    `<input name="${name}" type="number" step="any" value="${esc(start ?? '')}"></label>`;
  ask(tune ? 'Edit the check' : was ? 'Edit the requirement' : 'Add a requirement',
    (tune ? fromScript(tune) : '') +
    (picked ? `<p><b>${esc(first.label)}</b> = ${esc(first.text)} now</p>` +
      `<input type="hidden" name="item" value="${esc(first.symbol)}">`
      : '<label>Value<select name="item">' +
        data.values.map(v => option(v.symbol, `${v.label} = ${v.text}`)).join('') +
        '</select></label>') +
    '<label>It must be<select name="rule">' +
    RULE_WORDS.map(([key, words]) => option(key, words, key === was?.rule)).join('') +
    '</select></label><div class="predict">' +
    number('low', 'Number', was?.low) + number('high', 'and', was?.high) +
    number('tol', 'Allowed difference (%)', was?.tol) +
    `<label>Unit<select name="unit">${units(first, was?.unit ?? first.unit)}</select></label></div>` +
    `<label>Why (optional)<input name="text" value="${esc(was?.text ?? '')}" autocomplete="off"></label>` +
    nameBox(),
    was ? 'Save' : 'Add requirement',
    f => {
      remember(f.name);
      send(tune
        ? site.new_record('tune', script,
          JSON.stringify({...f, check: tune.check, what: 'edit'}))
        : site.new_record('require', script,
          JSON.stringify({...f, replaces: was ? old : ''})));
    }, !was);
  const form = dialog.querySelector('form');
  if (tune) useScriptButton(form, tune, script);
  // "equal to 1.4, 7%" becomes "between 1.3 and 1.5"
  form.rule.addEventListener('change', () => {
    const x = Number(form.low.value), off = Math.abs(x) * Number(form.tol.value) / 100;
    if (form.rule.value === 'between' && !form.high.value && off) {
      form.low.value = Number((x - off).toPrecision(5));
      form.high.value = Number((x + off).toPrecision(5));
    }
  });
  const update = () => {
    form.querySelector('label.high').hidden = form.rule.value !== 'between';
    form.querySelector('label.tol').hidden = form.rule.value !== 'equal';
  };
  form.rule.addEventListener('change', update);
  if (!picked)
    form.item.addEventListener('change', () => {
      form.unit.innerHTML = units(value(form.item.value), value(form.item.value).unit);
    });
  update();
}

const fromScript = tune =>
  `<p class="cite">“${esc(tune.check)}”, a check from the script.</p>`;

// In the edit box of a changed check: go back to what the script says.
function useScriptButton(form, tune, script) {
  if (!tune.edited) return;
  form.querySelector('h3').insertAdjacentHTML('afterend',
    '<p><button type="button" class="small" data-script-numbers>Use the script’s numbers</button></p>');
  form.querySelector('[data-script-numbers]').onclick = () => {
    try {
      send(site.new_record('tune', script, JSON.stringify({item: tune.item, check: tune.check,
        what: 'restore', name: form.querySelector('[name="name"]').value})));
    } catch (e) {
      form.querySelector('.err').textContent = why(e);
    }
  };
}

// Edit a check of the script. One that compares with an equation keeps it.
function checkDialog({item, check, script = current}) {
  const tune = JSON.parse(site.require_choices(script)).checks
    .find(c => c.item === item && c.check === check);
  if (!tune.equation) return requireDialog(item, undefined, script, tune);
  ask('Edit the check',
    fromScript(tune) + `<p><b>${esc(tune.label)}</b> = ${esc(tune.text)} now</p>` +
    '<p class="cite">The script computes the number to compare with from an equation. ' +
    'You can change the allowed difference.</p>' +
    `<label>Allowed difference (%)<input name="tol" type="number" step="any" min="0" value="${esc(tune.tol ?? '')}"></label>` +
    nameBox(),
    'Save',
    f => {
      remember(f.name);
      send(site.new_record('tune', script, JSON.stringify({...f, item, check, what: 'edit'})));
    }, false);
  useScriptButton(dialog.querySelector('form'), tune, script);
}

function deleteCheck({item, check, name, script = current}) {
  ask('Delete this check',
    `<p><b>${esc(name || check)}</b></p>` +
    '<p class="cite">The check leaves the page. The script file does not change.</p>' +
    nameBox() + '<label>Note (optional)<input name="text"></label>',
    'Delete it',
    f => {
      remember(f.name);
      send(site.new_record('tune', script, JSON.stringify({...f, item, check, what: 'remove'})));
    });
}

function acceptDialog(about, check) {
  // Like a sign-off, this must be a choice. Only the signed-in name fills the box.
  ask('Accept anyway',
    `<p>You pass this check on your own judgment:</p><p><b>${esc(check)}</b></p>` +
    '<p class="cite">The result stays on the page, with your name and reason. ' +
    'The check counts again if a number changes.</p>' +
    signBox() +
    '<label>Why is it OK?<textarea name="reason" rows="3"></textarea></label>',
    'Accept it',
    f => send(site.new_record('accept', current,
      JSON.stringify({...f, item: about.item, check}))));
}

const CLOSE = {
  signoff: ['Take back this sign-off', 'Take it back'],
  flag: ['Clear this flag', 'Clear it'],
  accept: ['Undo the accept', 'Undo it'],
  callout: ['Mark as done', 'Done'],
  quest: ['Remove this quest', 'Remove it'],
  claim: ['Drop this claim', 'Drop it'],
  found: ['Reopen this quest', 'Reopen it and take the trophy back'],
  qnote: ['Remove this comment', 'Remove it'],
  trade: ['Remove this trade', 'Remove it'],
  require: ['Delete this requirement', 'Delete it'],
};

function closeDialog(target, what, script) {
  const [title, yes] = CLOSE[what];
  ask(title, nameBox() + '<label>Note (optional)<input name="text"></label>', yes,
    f => {
      remember(f.name);
      send(site.new_record('close', script, JSON.stringify({...f, target})));
    });
}

// ---------------------------------------------------------------- drop and mark

const TAGS = {fudge: 'The value is a fudge factor'};
const options = list => Object.entries(list)
  .map(([value, words]) => `<option value="${value}">${words}</option>`).join('');
const whyBox = '<label>Why (optional)<input name="text"></label>';

function saveTag(script, fields) {
  send(site.new_record('tag', script, JSON.stringify(fields)));
}

// Drop a quest. A quest about a value can also mark the value.
function dropDialog(q) {
  const list = {dropped: 'Only drop this quest', ...(q.item ? TAGS : {})};
  ask('Drop this quest', `<p><b>${esc(q.title)}</b></p>` +
    `<label>What to do<select name="what">${options(list)}</select></label>` + whyBox + nameBox(),
    'Drop it', f => {
      remember(f.name);
      const value = f.what !== 'dropped';
      saveTag(q.script, {tag: f.what, text: f.text, name: f.name,
        ...(value ? {item: q.item} : {quest: q.quest})});
    });
}

function bringBack(d) {
  ask('Bring this quest back', nameBox(), 'Bring it back', f => {
    remember(f.name);
    saveTag(d.script, {tag: '', name: f.name, ...(d.item ? {item: d.item} : {quest: d.undrop})});
  });
}

// Mark a value of a script, or clear its mark.
function tagDialog(script, item, now) {
  const list = {...TAGS, ...(now ? {'': 'No mark: it matters again'} : {})};
  ask('Fudge factor', `<label>Mark<select name="tag">${options(list)}</select></label>` +
    whyBox + nameBox(), 'Save', f => {
      remember(f.name);
      saveTag(script, {item, tag: f.tag, text: f.text, name: f.name});
    }, false);
}

// ---------------------------------------------------------------- bugs and ideas

function reportDialog(what = 'bug') {
  const page = location.hash || '#/';
  const practice = onTutorial();  // from the Tutorial page, it stays there
  ask('Report a bug or an idea',
    picks('what', [
      {key: 'bug', icon: '<span class="emo" data-tip="Bug: something is broken">🐛</span>', name: 'Something is broken'},
      {key: 'idea', icon: '<span class="emo" data-tip="Idea: something new">💡</span>', name: 'I have an idea'},
    ], what) +
    '<label>In a few words<input name="title" maxlength="140" autocomplete="off"></label>' +
    '<label>Details (optional)<textarea name="text" rows="3"></textarea></label>' +
    nameBox() +
    '<label class="tick"><input type="checkbox" name="anonymous"> Post as anonymous</label>' +
    '<p class="cite">Anonymous hides your name on this site. GitHub still records which account saves the file.</p>',
    'Post it',
    f => {
      if (!f.anonymous) remember(f.name);
      send(site.new_record('report', '', JSON.stringify({...f, page, practice})));
    });
}

function fixDialog(report, state) {
  const practice = onTutorial();
  ask(state === 'fixed' ? 'Mark as fixed' : 'Open it again',
    nameBox() + `<label>${state === 'fixed' ? 'What changed?' : 'What still goes wrong?'} (optional)<input name="text"></label>`,
    state === 'fixed' ? 'It is fixed' : 'Open it again',
    f => {
      remember(f.name);
      send(site.new_record('fix', '', JSON.stringify({...f, report, state, practice})));
    });
}

document.getElementById('report-button').onclick = () => reportDialog();

// ---------------------------------------------------------------- quests

function questDialog(about) {
  // From a script page, the script is known. From the quest page, pick one.
  const where = about.script !== undefined ? '' :
    '<label>Which script?<select name="script"><option value="">No script yet</option>' +
    JSON.parse(site.script_list()).map(([id, title]) =>
      `<option value="${esc(id)}">${esc(title)}</option>`).join('') + '</select></label>';
  ask('Add a quest',
    `<label>Which value do we need?<input name="title" value="${esc(about.title || '')}"></label>` +
    where + '<p>How can we get it?</p>' + picks('how', marks.how) +
    '<label>Why do we need it? (optional)<input name="text"></label>' + nameBox(),
    'Post the quest',
    f => {
      remember(f.name);
      send(site.new_record('quest', about.script ?? f.script,
        JSON.stringify({...f, item: about.item || ''})));
    });
}

function editQuestDialog(q) {
  const levels = [['', 'No priority'], ['high', 'High'], ['medium', 'Medium'], ['low', 'Low']];
  ask('Edit this quest',
    `<label>Which value do we need?<input name="title" value="${esc(q.title || '')}"></label>` +
    '<p>How can we get it?</p>' + picks('how', marks.how, q.how) +
    `<label>Why do we need it?<input name="text" value="${esc(q.why || '')}"></label>` +
    '<label>Priority<select name="priority">' + levels.map(([k, name]) =>
      `<option value="${k}"${k === (q.priority || '') ? ' selected' : ''}>${name}</option>`).join('') +
    '</select></label>' + nameBox(),
    'Save the changes',
    f => {
      remember(f.name);
      send(site.new_record('qedit', q.script, JSON.stringify({...f, quest: q.quest})));
    });
}

async function editFoundDialog(d) {
  const box = await sourceBox();
  // Change one part of a result. The page keeps the old value and shows it.
  ask('Edit this result',
    `<p><b>${esc(d.label)}</b></p>` +
    `<label data-got>What you got${d.unit ? ` (in ${esc(d.unit)})` : ''}<input name="got" value="${esc(d.got)}" autocomplete="off"></label>` +
    '<p>How did you get it?</p>' + picks('how', marks.how, d.how) +
    `<label>Proof: the test, the file, or a link<textarea name="text" rows="3">${esc(d.text)}</textarea></label>` +
    box.html + nameBox() + '<p class="cite">The page shows the value before your edit.</p>',
    'Save the edit',
    f => {
      remember(f.name);
      sendWithSource('fedit', d.script, {...f, result: d.result}, box);
    });
  box.wire();
  fillSource(d);
}

function questNoteDialog(q) {
  ask('Comment on this quest',
    `<p><b>${esc(q.title)}</b></p>` +
    '<label>Your comment<textarea name="text" rows="3"></textarea></label>' + nameBox(),
    'Post the comment',
    f => {
      remember(f.name);
      send(site.new_record('qnote', q.script, JSON.stringify({...f, quest: q.quest})));
    });
}

function claimDialog(q) {
  ask('Claim this quest',
    `<p><b>${esc(q.title)}</b></p><p class="cite">Your team sees that you work on it.</p>` + nameBox(),
    'I will get it',
    f => {
      remember(f.name);
      send(site.new_record('claim', q.script, JSON.stringify({...f, quest: q.quest})));
    });
}

// The place where the value comes from. Three kinds, all optional: a value of a script,
// a file of the Sources tab (or a new file), and a link. A result can use more than one.
// The script values and the files have a search box, because the lists are long.
async function sourceBox() {
  const index = await fetch('sources/index.json').then(r => r.json()).catch(() => ({}));
  const rules = JSON.parse(site.upload_rules());
  const files = {...index};
  for (const u of JSON.parse(site.uploaded_sources())) files[u.file] = {title: u.title};
  const lists = {
    ref: JSON.parse(site.trade_choices()).flatMap(([id, title, rows]) =>
      rows.map(([symbol, label, text]) => ({value: `${id}:${symbol}`, label, group: title, text}))),
    file: Object.entries(files).map(([name, s]) => ({value: name, label: s.title || name, group: name, text: ''})),
  };
  const finder = (name, words) =>
    `<div class="srch" data-srch="${name}"><span class="srch-label">${esc(words)}</span>` +
    `<input type="hidden" name="${name}">` +
    '<div class="srch-chosen" hidden><b></b> <button type="button" class="small" data-srch-clear>Remove</button></div>' +
    '<input type="search" class="srch-q" placeholder="Search by name, script or value" autocomplete="off">' +
    '<ul class="srch-list" hidden></ul>' +
    `<button type="button" class="small" data-srch-all>See all (${lists[name].length})</button></div>`;
  const html = '<fieldset class="srcbox"><legend>Where it comes from (optional)</legend>' +
    finder('ref', 'A value of a script') + finder('file', 'A file in the Sources tab') +
    `<label>Or add a new file (up to ${rules.mb} MB)<input type="file" name="upload" ` +
    `accept="${rules.types.map(t => '.' + t).join(',')}"></label>` +
    '<p class="cite">A new file goes into the Sources tab. The repository is public, so everyone can read it. ' +
    'Adding a file needs the GitHub key of the Share page.</p>' +
    '<label>The exact result in that file: text to find<input name="quote" autocomplete="off"></label>' +
    '<label>Its page number (a PDF)<input name="page" inputmode="numeric" autocomplete="off"></label>' +
    '<label>Or a link to a source<input name="url" placeholder="https://" autocomplete="off"></label>' +
    '<label>What to call the source<input name="src" autocomplete="off"></label></fieldset>';

  // Call this after the dialog is on the screen.
  function wire() {
    for (const box of dialog.querySelectorAll('[data-srch]')) {
      const name = box.dataset.srch, items = lists[name];
      const field = box.querySelector('[name]'), q = box.querySelector('.srch-q');
      const list = box.querySelector('.srch-list'), chosen = box.querySelector('.srch-chosen');
      const all = box.querySelector('[data-srch-all]');
      const show = (rows, more) => {
        list.innerHTML = rows.map((i, n) =>
          `<li><button type="button" data-n="${n}">${esc(i.label)}` +
          ` <span class="cite">${esc(i.group)}${i.text ? ' · ' + esc(i.text) : ''}</span></button></li>`).join('') ||
          '<li class="cite">Nothing matches. Try another word.</li>';
        if (more) list.insertAdjacentHTML('beforeend', `<li class="cite">${more}</li>`);
        list.hidden = false;
        list.rows = rows;
      };
      const search = () => {
        const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
        if (!words.length) { list.hidden = true; return; }
        const hits = items.filter(i => {
          const hay = `${i.label} ${i.group} ${i.text}`.toLowerCase();
          return words.every(w => hay.includes(w));
        });
        show(hits.slice(0, 8), hits.length > 8 ? `${hits.length - 8} more. Type more words, or click See all.` : '');
      };
      const choose = item => {
        field.value = item.value;
        if (name === 'ref') liveValue(true);
        chosen.querySelector('b').textContent = item.group ? `${item.label} (${item.group})` : item.label;
        chosen.hidden = false;
        q.hidden = all.hidden = list.hidden = true;
        q.value = '';
      };
      box.choose = value => {
        const item = items.find(i => i.value === value) || {value, label: value, group: ''};
        choose(item);
      };
      q.addEventListener('input', search);
      q.addEventListener('keydown', e => {
        if (e.key !== 'Enter') return;
        e.preventDefault();  // Enter must not save the form
        if (list.rows?.length && !list.hidden) choose(list.rows[0]);
      });
      all.addEventListener('click', () => show(items, ''));
      list.addEventListener('click', e => {
        const b = e.target.closest('button[data-n]');
        if (b) choose(list.rows[Number(b.dataset.n)]);
      });
      box.querySelector('[data-srch-clear]').addEventListener('click', () => {
        field.value = '';
        if (name === 'ref') liveValue(false);
        chosen.hidden = true;
        q.hidden = all.hidden = false;
        q.focus();
      });
      if (field.value) box.choose(field.value);  // a saved draft: show what it holds
    }
  }
  return {html, rules, files, wire};
}

// A value of a script comes from the script, so the person types no number.
function liveValue(on) {
  const got = dialog.querySelector('[data-got]');
  if (!got) return;
  got.hidden = on;
  got.querySelector('input').disabled = on;
  let note = dialog.querySelector('[data-live]');
  if (on && !note) {
    note = Object.assign(document.createElement('p'), {className: 'cite'});
    note.dataset.live = '1';
    note.textContent = 'The number comes from the script. It changes when the script changes.';
    got.after(note);
  }
  if (note) note.hidden = !on;
}

// Fill the source box with what a result has now.
function fillSource(d) {
  for (const key of ['ref', 'file']) {
    const box = dialog.querySelector(`[data-srch="${key}"]`);
    if (box && d[key]) box.choose(d[key]);
  }
  for (const key of ['quote', 'page', 'url', 'src']) {
    const input = dialog.querySelector(`[name="${key}"]`);
    if (input && d[key]) input.value = d[key];
  }
}

// Save a record with its source. A new file goes to GitHub first.
function sendWithSource(kind, script, f, box) {
  const upload = f.upload instanceof File && f.upload.size ? f.upload : null;
  delete f.upload;
  const save = () => send(site.new_record(kind, script, JSON.stringify(f)));
  if (!upload) return save();
  uploadSource(upload, f, box.rules, box.files).then(name => { f.file = name; save(); })
    .catch(err => { dialog.querySelector('.err').textContent = why(err); });
}

// A file name that is safe in a link: "My Sheet (1).xlsx" becomes "My-Sheet-1.xlsx".
const sourceName = name => name.replace(/[^\w.-]+/g, '-').replace(/-+\./g, '.').replace(/^[^A-Za-z0-9_]+/, '');

// Put a new file into sources/ of the repository, and list it in the Sources tab.
async function uploadSource(file, f, rules, taken) {
  const name = sourceName(file.name);
  if (file.size > rules.mb * 1024 * 1024)
    throw new Error(`The file is ${(file.size / 1048576).toFixed(1)} MB. The limit is ${rules.mb} MB.`);
  if (taken[name]) throw new Error('A file with this name is there already. Rename your file.');
  if (!gitHubKey())
    throw new Error('Adding a file needs the GitHub key. Open the Share page, paste the key, and try again.');
  // Python checks the name, the size and the person first. It throws before anything is sent.
  const result = site.new_record('srcfile', '', JSON.stringify(
    {file: name, size: file.size, title: f.src || name, name: f.name, link: f.link}));
  await commitBytes(`sources/${name}`, new Uint8Array(await file.arrayBuffer()));
  send(result);
  return name;
}

async function foundDialog(q) {
  // This is a sign-off. Only the signed-in name fills the box.
  const box = await sourceBox();
  const label = q.number !== '1' ? 'What you got, with units'
    : `The number you got${q.unit ? ` (in ${q.unit})` : ''}`;
  ask('Turn in the quest',
    `<p><b>${esc(q.title)}</b></p>` +
    `<label data-got>${esc(label)}<input name="got" autocomplete="off"></label>` +
    '<p>How did you get it?</p>' + picks('how', marks.how, q.how) +
    '<label>Proof: the test, the file, or a link<textarea name="text" rows="3"></textarea></label>' +
    box.html +
    signBox() +
    '<p class="cite">Your name is your sign-off. Sign only what you checked.</p>',
    'Sign off and get my trophy',
    f => sendWithSource('found', q.script, {...f, quest: q.quest}, box));
  box.wire();
}

// Put the number from a quest into test mode.
function tryIt(d) {
  const before = JSON.stringify(trial);
  trial[d.script] = {...trial[d.script], [d.item]: Number(d.try)};
  try {
    site.script(d.script, JSON.stringify(trial));
  } catch (err) {
    trial = JSON.parse(before);
    tell('That value breaks the math', why(err));
    return;
  }
  saveTrial();
  const here = location.hash === `#/s/${d.script}` ||
    (onTutorial() && d.script === PRACTICE_SCRIPT);
  if (here) {
    redraw();
    go('trial');
  } else location.hash = `#/s/${d.script}`;
}

function replaceDialog() {
  let next;
  try {
    next = JSON.parse(site.new_record('version', current, '{}', JSON.stringify(trial))).record;
  } catch (err) {
    tell('Not replaced', why(err));
    return;
  }
  const changes = next.changes.map(([label, was, now]) =>
    `<li>${esc(label)}: ${esc(was)} → <b>${esc(now)}</b></li>`).join('');
  const old = next.archive.version;
  const signed = next.archive.signoffs.length;
  ask('Are you sure?',
    `<p>This replaces official values for the whole team:</p><ul>${changes}</ul>` +
    `<p>Version ${old} goes to the archive with its list of ` +
    `${signed} sign-off${signed === 1 ? '' : 's'}. ` +
    `Version ${old + 1} starts with nothing signed off.</p>` +
    `<label>Your name (optional)<input name="name" value="${esc(myName())}"></label>` +
    '<label>Why do you change it? (optional)<input name="reason"></label>',
    'Yes, replace them',
    f => send(site.new_record('version', current, JSON.stringify(f), JSON.stringify(trial))));
}

// ---------------------------------------------------------------- sign in

function storedProfile() {
  try { return JSON.parse(localStorage.getItem('showwork-me')); } catch { return null; }
}

// Sign in (a profile) or out (null).
function setProfile(profile) {
  me = profile?.name ? profile : null;
  try {
    if (me) {
      localStorage.setItem('showwork-me', JSON.stringify(me));
      remember(me.name);
    } else {
      localStorage.removeItem('showwork-me');
      localStorage.removeItem('showwork-name');
    }
  } catch { /* private window: it lasts until the reload */ }
  site.set_me(JSON.stringify(me || {}));
  const link = document.getElementById('me');
  link.innerHTML = me ? `${site.face_of(me.name)}<span>${esc(me.name)}</span>` : 'Sign in';
}

function showMe() {
  view.innerHTML = site.me_page();
  const card = pick && view.querySelector(`[data-pick="${pick}"]`);
  if (card) choose(card);
}

function meSays(text) {
  document.getElementById('me-err').textContent = text;
}

// A click on a character.
function choose(card) {
  const typed = document.getElementById('myname').value.trim();
  const holder = card.dataset.holder;
  if (holder && holder.toLowerCase() !== typed.toLowerCase()) {
    meSays(`${holder} has ${card.dataset.name}. Pick another one.`);
    return;
  }
  pick = card.dataset.pick;
  view.querySelectorAll('.pick').forEach(c => c.classList.toggle('on', c === card));
  view.querySelector('[data-take]').textContent = `Claim ${card.dataset.name}`;
  meSays('');
}

function claimCharacter() {
  const box = document.getElementById('myname');
  const name = box.value.trim();
  if (!pick) return meSays('Click a character first.');
  if (!name) { box.focus(); return meSays('Type your name.'); }
  const claim = {name, character: pick};
  let result;
  try {
    result = site.new_record('person', '', JSON.stringify(claim));  // is it free?
  } catch (err) {
    return meSays(why(err));
  }
  setProfile(claim);
  pick = '';
  send(result);
  meSays('It is yours.');
  tour.did('avatar');
}

function signIn(name) {
  setProfile({name, character: site.character_of(name)});
  showMe();
  tour.did('avatar');
}

// ---------------------------------------------------------------- sweeps

function sweepChoices() {
  const data = view.querySelector('.sweep-inputs');
  return data ? JSON.parse(data.textContent) : [];
}

function addRange(ref, low, high) {
  const rows = view.querySelector('.sweep-rows');
  const all = sweepChoices();
  const used = new Set([...rows.querySelectorAll('select')].map(s => s.value));
  const pick = all.find(c => c.ref === ref) || all.find(c => !used.has(c.ref));
  if (!pick) return;
  const row = document.createElement('div');
  row.className = 'sweep-row';
  row.innerHTML = '<select>' +
    all.map(c => `<option value="${esc(c.ref)}">${esc(c.label)}</option>`).join('') +
    '</select> from <input type="number" step="any" class="low"> to ' +
    '<input type="number" step="any" class="high"><span class="unit"></span>' +
    '<button data-drop-range title="Remove">✕</button>';
  const select = row.querySelector('select');
  const fill = () => {
    const c = all.find(x => x.ref === select.value);
    row.querySelector('.low').value = c.low;
    row.querySelector('.high').value = c.high;
    row.querySelector('.unit').textContent = c.unit;
  };
  select.value = pick.ref;
  select.onchange = fill;
  fill();
  if (low !== undefined) row.querySelector('.low').value = low;
  if (high !== undefined) row.querySelector('.high').value = high;
  rows.append(row);
  countRanges();
}

function countRanges() {
  const rows = view.querySelectorAll('.sweep-row');
  view.querySelector('.check-line').hidden = rows.length < 2;
  for (const row of rows)
    row.querySelector('[data-drop-range]').hidden = rows.length < 2;
}

const rows = box => box.querySelectorAll('.sweep-row').length;

function readSweep() {
  const box = view.querySelector('.sweep');
  const number = input => input.value.trim() === '' ? null : Number(input.value);
  return {
    output: box.querySelector('select[name=output]').value,
    shape: rows(box) < 2 ? '' : box.querySelector('select[name=shape]').value,
    points: number(box.querySelector('input[name=points]')),
    ranges: [...box.querySelectorAll('.sweep-row')].map(r => ({
      ref: r.querySelector('select').value,
      low: number(r.querySelector('.low')),
      high: number(r.querySelector('.high')),
    })),
    drawn: box.querySelector('.charts').childElementCount > 0,
  };
}

function restoreSweep(was) {
  const box = view.querySelector('.sweep');
  if (!box) return;  // a new file can take the sweep away
  box.querySelector('.sweep-rows').innerHTML = '';
  for (const r of was.ranges) addRange(r.ref, r.low, r.high);
  box.querySelector('select[name=output]').value = was.output;
  box.querySelector('input[name=points]').value = was.points ?? '';
  if (was.shape) box.querySelector('select[name=shape]').value = was.shape;
  if (was.drawn) runSweep();
}

function runSweep() {
  const box = view.querySelector('.sweep');
  const charts = box.querySelector('.charts');
  const err = box.querySelector('.err');
  charts.innerHTML = '';
  err.textContent = '';
  const request = readSweep();
  if (request.ranges.some(r => r.low === null || r.high === null)) {
    err.textContent = 'Type both ends of each range.';
    return;
  }
  try {
    const answer = JSON.parse(site.sweep(current, JSON.stringify(trial), JSON.stringify(request)));
    if (answer.bad)
      charts.innerHTML = '<div class="check fail"><b>This answer uses a value that failed a check. Do not design with these numbers.</b></div>';
    for (const chart of answer.charts) {
      if (chart.kind !== 'surface') { drawChart(charts, chart); continue; }
      charts.insertAdjacentHTML('beforeend', `<h3>${esc(chart.title)}</h3>`);
      draw3d(charts, chart);
      charts.insertAdjacentHTML('beforeend', table3d(chart));
    }
    tour.did('sweep');
  } catch (e) {
    err.textContent = why(e);
  }
}

boot().catch(showError);
