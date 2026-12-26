// The Design page: what is frozen, what to settle, and what a change moves.
// Python draws it (showwork_design.py). This file keeps parts open, searches,
// freezes, and reports what changed since "Mark as seen".
// It uses the globals of app.js.
'use strict';

const DZ_BASE = 'showwork-design-base';  // the page at the last "Mark as seen", in this browser
const dzOpen = new Set();    // ids of the parts that are open
const dzTicked = new Set();  // refs of the ticked values
let dzQuery = '';
let dzTimer = 0;

const dzRows = () => [...view.querySelectorAll('tr.dz-row')];
const dzKey = row => row.nextElementSibling.id;  // one for each row, also of the same value

// One row for each value. The row in a group comes before the row in "Before we order".
function dzValues() {
  const found = new Map();
  for (const row of dzRows()) {
    const kept = found.get(row.dataset.ref);
    if (!kept || kept.closest('#dz-order')) found.set(row.dataset.ref, row);
  }
  return [...found.values()];
}
const dzFind = ref => dzValues().find(r => r.dataset.ref === ref);

function showDesign() {
  const target = new URLSearchParams(hashPath().split('?')[1] || '').get('v');
  if (!view.querySelector('.design')) {  // a new visit starts closed
    dzOpen.clear();
    dzTicked.clear();
    dzQuery = '';
  }
  view.innerHTML = site.design();
  for (const d of view.querySelectorAll('.design details[id]')) d.open = dzOpen.has(d.id);
  const ticked = new Set();
  for (const row of dzRows()) {
    if (dzOpen.has(dzKey(row))) dzExpand(row, true);
    const box = row.querySelector('input');
    if (box && dzTicked.has(row.dataset.ref)) { box.checked = true; ticked.add(row.dataset.ref); }
  }
  dzTicked.clear();  // a row that is frozen now cannot stay ticked
  for (const ref of ticked) dzTicked.add(ref);
  view.querySelector('[data-dz-search]').value = dzQuery;
  dzSearch();
  dzBar();
  dzChanged();
  if (target) {  // a copied link: go to that value one time
    history.replaceState(null, '', '#/design');
    setTimeout(() => dzGoTo(target));  // after route() scrolls to the top
  }
}

// Level 3 of a value.
function dzExpand(row, on) {
  row.nextElementSibling.hidden = !on;
  row.querySelector('.dz-name').setAttribute('aria-expanded', String(on));
  if (on) dzOpen.add(dzKey(row));
  else dzOpen.delete(dzKey(row));
}

// Open each part around an element.
function dzReveal(el) {
  for (let part = el.closest('details'); part; part = part.parentElement.closest('details')) {
    part.open = true;
    dzOpen.add(part.id);
  }
}

// Open the group and the value, and show it.
function dzGoTo(ref) {
  const row = dzFind(ref);
  if (!row) return tell('Not on this page', 'The Design page does not list that value now.');
  dzReveal(row);
  dzExpand(row, true);
  rampInto(row, {top: true});  // the details open below the row
  flash(row);
}

function dzGoPart(id) {
  const part = document.getElementById(id);
  if (!part) return;
  part.open = true;
  dzOpen.add(id);
  rampInto(part, {top: true});
  flash(part);
}

// "Can I change…?": the values with that name or symbol. The exact symbol comes first.
function dzSearch() {
  const list = view.querySelector('.dz-hits');
  if (!list) return;
  const words = dzQuery.toLowerCase().split(/\s+/).filter(Boolean);
  list.hidden = !words.length;
  if (!words.length) return;
  const rank = r => r.dataset.symbol.toLowerCase() === words.join(' ') ? 0 :
    r.dataset.label.toLowerCase().startsWith(words[0]) ? 1 : 2;
  const hits = dzValues().filter(r => words.every(w => r.dataset.find.includes(w)))
    .sort((a, b) => rank(a) - rank(b));
  list.innerHTML = hits.slice(0, 8).map(r => {
    const why = r.querySelector('.dz-why').textContent;
    const state = r.querySelector('.dz-state').textContent;
    return `<li><button type="button" data-dz-go="${esc(r.dataset.ref)}">` +
      `<b>${esc(r.dataset.label)}</b><code>${esc(r.dataset.symbol)}</code><span>${esc(r.dataset.num)}</span>` +
      `<span class="dz-state ${r.dataset.state}">${esc(state)}</span>` +
      `<span class="cite">${esc(r.dataset.group)}${why ? ` · ${esc(why)}` : ''}</span></button></li>`;
  }).join('') +
    (hits.length > 8 ? `<li class="cite">${hits.length - 8} more. Type more of the name.</li>` : '') +
    (hits.length ? '' : '<li class="cite">No value on this page has that name.</li>');
}

// The bar for the ticked rows. It shows only when a row is ticked.
function dzBar() {
  const bar = view.querySelector('.dz-bar');
  if (!bar) return;
  bar.hidden = !dzTicked.size;
  bar.querySelector('b').textContent = `${dzTicked.size} ticked`;
}

// "ref|check" of each check that fails now.
function dzFails() {
  const found = new Map();
  for (const row of dzValues())
    for (const name of JSON.parse(row.dataset.failing))
      found.set(`${row.dataset.ref}|${name}`, {ref: row.dataset.ref, name});
  for (const li of view.querySelectorAll('li[data-dz-check]'))
    found.set(li.dataset.dzCheck, {ref: li.dataset.dzCheck.split('|')[0], name: li.dataset.name});
  return found;
}

// What is different from the page at the last "Mark as seen".
function dzChanged() {
  const rows = dzValues();
  const snapshot = row => ({n: row.dataset.num, f: row.dataset.freeze || '',
    s: JSON.parse(row.dataset.signed).map(([id]) => id)});
  const fails = dzFails();
  const now = {at: new Date().toLocaleDateString('en-CA'), fails: [...fails.keys()],
    values: Object.fromEntries(rows.map(r => [r.dataset.ref, snapshot(r)]))};
  const base = store.read(DZ_BASE, null) || now;
  const news = [];
  for (const row of rows) {
    const {ref, label, num} = row.dataset;
    const was = base.values[ref];
    if (!was) { base.values[ref] = now.values[ref]; continue; }  // new on the page
    const say = words => news.push({ref, label, words});
    if (was.n !== num) say(`${esc(was.n)} → <b>${esc(num)}</b>`);
    const freeze = row.dataset.freeze || '';
    if (freeze !== was.f) say(freeze ? `frozen by ${esc(row.dataset.name)}`
      : `unfrozen by ${esc(JSON.parse(row.dataset.unfrozen)[was.f] || 'a teammate')}`);
    for (const [id, name] of JSON.parse(row.dataset.signed))
      if (!was.s.includes(id)) say(`signed off by ${esc(name)}`);
  }
  for (const [key, {ref, name}] of fails)
    if (!base.fails.includes(key)) news.push({ref, label: name, words: 'now fails'});
  store.write(DZ_BASE, base);
  const box = view.querySelector('.dz-changed');
  box.classList.toggle('dz-alert', news.length > 0);
  box.innerHTML = !news.length ? `<p class="cite">No change since ${esc(base.at)}.</p>`
    : `<h4>Changed since ${esc(base.at)}</h4><ul>` + news.map(({ref, label, words}) =>
      `<li>${rows.some(r => r.dataset.ref === ref)
        ? `<button type="button" class="dz-link" data-dz-go="${esc(ref)}">${esc(label)}</button>`
        : esc(label)}: ${words}</li>`).join('') +
      '</ul><button type="button" class="small" data-dz-seen>Mark as seen</button>';
}

const dzAbout = row => ({
  script: row.dataset.script, item: row.dataset.item, seen: row.dataset.num, label: row.dataset.label,
  fails: JSON.parse(row.dataset.fails), trades: JSON.parse(row.dataset.trades),
  unverified: row.dataset.unverified === '1',
});

// One confirm dialog for one value or for many. A freeze is a choice, like a sign-off.
function dzFreeze(rows) {
  if (!rows.length) return;
  const list = rows.map(dzAbout);
  const one = list.length === 1;
  ask(one ? 'Freeze this value' : `Freeze ${list.length} values`,
    `<p>You tell your team that ${one ? 'this number does' : 'these numbers do'} not change now:</p>` +
    '<ul class="dz-confirm">' + list.map(v =>
      `<li><b>${esc(v.label)} = ${esc(v.seen)}</b>` +
      (v.unverified ? ' <em class="tag warn">not verified</em>' : '') +
      v.trades.map(t => `<span class="dz-bad">Trade open: ${esc(t)}</span>`).join('') +
      v.fails.map(f => `<span class="dz-bad">Check fails: ${esc(f)}</span>`).join('') + '</li>').join('') +
    '</ul><p class="cite">A freeze is not a sign-off. You can unfreeze it later.</p>' +
    signBox() + '<label>Note (optional)<input name="note" autocomplete="off"></label>',
    one ? 'Freeze it' : 'Freeze them',
    f => {
      const made = site.freeze_batch(
        JSON.stringify(list.map(({script, item, seen}) => ({script, item, seen}))), JSON.stringify(f));
      for (const v of list) dzTicked.delete(`${v.script}:${v.item}`);
      send(made);
    }, false);
}

function dzUnfreeze(row) {
  ask('Unfreeze this value',
    `<p><b>${esc(row.dataset.label)} = ${esc(row.dataset.num)}</b></p>` +
    `<p class="cite">${esc(row.dataset.by)}</p>` + nameBox() +
    '<label>Why (optional)<input name="text" autocomplete="off"></label>',
    'Unfreeze it',
    f => {
      remember(f.name);
      send(site.new_record('close', row.dataset.script, JSON.stringify({...f, target: row.dataset.freeze})));
    }, false);
}

async function dzCopy(button) {
  const url = `${location.origin}${location.pathname}#/design?v=${button.dataset.dzCopy}`;
  try {
    await navigator.clipboard.writeText(url);
    button.textContent = 'Copied';
    setTimeout(() => { button.textContent = 'Copy link'; }, 1500);
  } catch {
    tell('Copy this link', url);
  }
}

// Open "Try other values" on the script page, at the box of this value.
function dzTry(script, ref) {
  addEventListener('hashchange', () => {  // runs after route() draws the script page
    const box = view.querySelector(`#trial input[data-ref="${ref}"]`);
    if (!box) return;
    for (let part = box.closest('details'); part; part = part.parentElement.closest('details'))
      part.open = true;
    rampInto(box);
    box.focus({preventScroll: true});
    box.select();
    flash(box.closest('label'));
  }, {once: true});
  location.hash = `#/s/${script}`;
}

// Open the Diagram with the box of this value lit, and the boxes that feed it.
function dzShowOnDiagram(script, item) {
  const has = b => JSON.parse(b.dataset.edit).some(m => m.script === script && m.item === item);
  const find = () => {
    const boxes = [...view.querySelectorAll('.dbox[data-edit]')];
    return boxes.find(b => !b.dataset.from && has(b)) || boxes.find(has);  // not a copy, if possible
  };
  addEventListener('hashchange', () => {
    let box = find();
    if (!box && !everyStep) { everyStep = true; showDiagram(); box = find(); }
    if (!box) return tell('Not on the Diagram', 'The Diagram does not show this value.');
    lightChain(box);
    fitDiagram([box]);
  }, {once: true});
  dquery = '';
  dshown.clear();
  location.hash = '#/diagram';
}

// The number of moved values, on the Design link. store.js asks after each change.
function designBadge() {
  clearTimeout(dzTimer);
  dzTimer = setTimeout(() => {
    const link = document.querySelector('nav a[data-page="design"]');
    if (!link || !site) return;
    let n = 0;
    try { n = site.design_moved(); } catch (e) { console.warn(e); }
    link.innerHTML = n ? `Design <b class="count">${n}</b>` : 'Design';
    if (n) link.dataset.tip = `${n} frozen value${n === 1 ? '' : 's'} moved`;
    else delete link.dataset.tip;
  }, 100);
}

addEventListener('click', e => {
  if (!e.target.closest('.design')) return;
  const go = e.target.closest('[data-dz-go]');
  if (go) return dzGoTo(go.dataset.dzGo);
  const part = e.target.closest('[data-dz-open]');
  if (part) return dzGoPart(part.dataset.dzOpen);
  const copy = e.target.closest('[data-dz-copy]');
  if (copy) return dzCopy(copy);
  const map = e.target.closest('[data-dz-diagram]');
  if (map) return dzShowOnDiagram(map.dataset.script, map.dataset.item);
  const test = e.target.closest('[data-dz-try]');
  if (test) return dzTry(test.dataset.script, test.dataset.dzTry);
  if (e.target.closest('[data-dz-freeze-checked]')) return dzFreeze(dzValues().filter(r => dzTicked.has(r.dataset.ref)));
  if (e.target.closest('[data-dz-clear]')) {
    dzTicked.clear();
    for (const box of view.querySelectorAll('tr.dz-row input')) box.checked = false;
    return dzBar();
  }
  if (e.target.closest('[data-dz-seen]')) {
    store.drop(DZ_BASE);
    return dzChanged();
  }
  const row = e.target.closest('tr.dz-row');
  if (!row) return;
  if (e.target.closest('[data-dz-sign]'))
    return signDialog({item: row.dataset.item, label: row.dataset.label, value: row.dataset.text},
      row.dataset.script);
  if (e.target.closest('[data-dz-freeze]')) return dzFreeze([row]);
  if (e.target.closest('[data-dz-unfreeze]')) return dzUnfreeze(row);
  if (e.target.closest('input, a, .dz-tick')) return;
  dzExpand(row, row.nextElementSibling.hidden);
});
addEventListener('change', e => {
  const row = e.target.closest('.design tr.dz-row');
  if (!row) return;
  const {ref} = row.dataset;
  if (e.target.checked) dzTicked.add(ref);
  else dzTicked.delete(ref);
  for (const other of dzRows()) {  // the same value in another place
    const box = other.dataset.ref === ref && other.querySelector('input');
    if (box) box.checked = e.target.checked;
  }
  dzBar();
});
addEventListener('input', e => {
  if (!e.target.matches('[data-dz-search]')) return;
  dzQuery = e.target.value;
  dzSearch();
});
addEventListener('keydown', e => {
  if (!e.target.matches('[data-dz-search]')) return;
  if (e.key === 'Enter') { e.preventDefault(); view.querySelector('.dz-hits [data-dz-go]')?.click(); }
  if (e.key === 'Escape') { e.target.value = dzQuery = ''; dzSearch(); }
});
document.addEventListener('toggle', e => {  // a toggle does not go up the page, so catch it here
  const part = e.target;
  if (!part.matches?.('.design details[id]')) return;
  if (part.open) dzOpen.add(part.id);
  else dzOpen.delete(part.id);
}, true);
