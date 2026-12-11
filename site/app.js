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
let trial = {};    // test values: {script id: {symbol: number}}. Never saved.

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

async function boot() {
  config = JSON.parse(await get('site/config.json'));
  const listed = JSON.parse(await get('files.json'))
    .map(p => p.replace(/^\//, ''))
    .filter(p => /^(scripts\/.*\.py|records\/.*\.json)$/.test(p));
  const files = ['showwork.py', 'showwork_marks.py', 'showwork_characters.py',
    'showwork_avatar.py', 'showwork_quests.py', 'showwork_page.py', 'showwork_site.py', ...listed];
  const [texts] = await Promise.all(
    [Promise.all(files.map(get)), addScript(PYODIDE + 'pyodide.js')]);
  python = await loadPyodide({indexURL: PYODIDE});
  files.forEach((path, i) => {
    const full = '/app/' + path;
    python.FS.mkdirTree(full.slice(0, full.lastIndexOf('/')));
    python.FS.writeFile(full, texts[i]);
  });
  python.runPython("import sys; sys.path.insert(0, '/app')");
  site = python.pyimport('showwork_site');
  marks = JSON.parse(site.marks());
  setProfile(storedProfile());
  addEventListener('hashchange', route);
  route();
}

function showError(e) {
  view.innerHTML = '<h1>This page did not load</h1>' +
    `<p>${esc(why(e))}</p><details class="inner"><summary>Details</summary>` +
    `<pre class="error">${esc(e.message || e)}</pre></details><p><a href="#/">All scripts</a></p>`;
}

function route() {
  const path = decodeURIComponent(location.hash.slice(1)) || '/';
  const page = path.startsWith('/s/') ? 'script' : path.slice(1) || 'home';
  for (const a of document.querySelectorAll('nav a[data-page]'))
    a.classList.toggle('on', a.dataset.page === (page === 'script' ? 'home' : page));
  if (dialog.open) dialog.close();
  try {
    if (page === 'script') showScript(path.slice(3));
    else if (page === 'map') view.innerHTML = site.chain_map();
    else if (page === 'add') showAdd();
    else if (page === 'quests') view.innerHTML = site.quests();
    else if (page === 'me') showMe();
    else if (page === 'tutorial') showTutorial();
    else view.innerHTML = site.home();
  } catch (e) {
    showError(e);
  }
  tour.place(page);
  scrollTo(0, 0);
  document.body.dataset.ready = page;
}

// ---------------------------------------------------------------- one script

const onTutorial = () => location.hash === '#/tutorial';

function showScript(id) {
  const html = site.script(id, JSON.stringify(trial));  // may raise
  current = id;
  const file = `scripts/${id}.py`;
  const crumbs = id.startsWith('tutorial/') ? '<a href="#/tutorial">← Tutorial</a>' :
    '<a href="#/">← All scripts</a>' +
    `<a href="${esc(`${repoUrl()}/edit/${config.branch}/${file}`)}" target="_blank" rel="noopener">Edit on GitHub</a>` +
    `<a href="${esc(`${repoUrl()}/commits/${config.branch}/${file}`)}" target="_blank" rel="noopener">Change history</a>`;
  view.innerHTML = `<div class="crumbs">${crumbs}</div>${html}`;
  drawReport(view);
  const choices = sweepChoices();
  const first = choices.find(c => c.uncertain) || choices[0];
  if (first) addRange(first.ref);
}

function showTutorial() {
  view.innerHTML = site.tutorial(JSON.stringify(trial));
  current = PRACTICE_SCRIPT;
  drawReport(view);
  addRange(`${PRACTICE_SCRIPT}:v`, 10, 35);  // speed makes the best chart
}

// Draw the page again and keep what the reader had open.
function redraw() {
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
  scrollTo(0, y);
}

view.addEventListener('change', e => {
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

// A reader opened a step.
view.addEventListener('toggle', e => {
  if (e.target.classList.contains('step') && e.target.open) tour.did('math');
}, true);

view.addEventListener('click', e => {
  const button = e.target.closest('button');
  if (!button) return;
  const about = button.closest('[data-item]')?.dataset;
  const has = name => button.hasAttribute(name);
  if (has('data-sign')) signDialog(about);
  else if (has('data-comment')) commentDialog(about);
  else if (has('data-flag')) flagDialog(about);
  else if (has('data-accept')) acceptDialog(about, button.dataset.accept);
  else if (has('data-resolve'))
    closeDialog(button.dataset.resolve, button.dataset.what, button.dataset.script ?? current);
  else if (has('data-need')) questDialog({script: current, item: about.item, title: about.label});
  else if (has('data-new-quest')) questDialog({});
  else if (has('data-claim')) claimDialog(button.closest('[data-quest]').dataset);
  else if (has('data-found')) foundDialog(button.closest('[data-quest]').dataset);
  else if (has('data-try')) tryIt(button.dataset);
  else if (has('data-pick')) choose(button);
  else if (has('data-take')) claimCharacter();
  else if (has('data-share-me')) send(site.new_record('person', '', JSON.stringify(me)));
  else if (has('data-signin')) signIn(button.dataset.signin);
  else if (has('data-signout')) { setProfile(null); pick = ''; showMe(); }
  else if (has('data-restart')) location.reload();
  else if (has('data-reset')) { trial = {}; redraw(); }
  else if (has('data-replace')) replaceDialog();
  else if (has('data-add-range')) addRange();
  else if (has('data-drop-range')) { button.closest('.sweep-row').remove(); countRanges(); }
  else if (has('data-run')) runSweep();
  else if (has('data-copy')) copyPrompt(button);
  else if (has('data-upload')) {
    const folder = document.getElementById('folder').value;
    window.open(`${repoUrl()}/upload/${config.branch}/scripts/${folder}`, '_blank', 'noopener');
  } else if (has('data-new')) {
    const name = document.getElementById('newname').value.trim() || 'new-folder/my_script.py';
    window.open(`${repoUrl()}/new/${config.branch}?filename=${encodeURIComponent('scripts/' + name)}`,
      '_blank', 'noopener');
  }
});

// ---------------------------------------------------------------- dialogs

function ask(title, inside, yes, onYes) {
  dialog.innerHTML = `<form><h3>${esc(title)}</h3>${inside}<p class="err"></p>` +
    '<div class="acts"><button type="button" data-close>Cancel</button>' +
    `<button class="primary">${esc(yes)}</button></div></form>`;
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  dialog.querySelector('form').onsubmit = e => {
    e.preventDefault();
    try {
      onYes(Object.fromEntries(new FormData(e.target)));
    } catch (err) {
      dialog.querySelector('.err').textContent = why(err);
    }
  };
  dialog.showModal();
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

function signDialog(about) {
  // The name box starts empty. A sign-off must be a choice, not one click.
  ask('Sign off',
    '<p>You tell your team that you checked this value:</p>' +
    `<p><b>${esc(about.label)} = ${esc(about.value)}</b></p>` +
    '<p class="cite">A sign-off is optional. Sign only what you checked.</p>' +
    '<label>Your name<input name="name" autocomplete="off"></label>' +
    '<label>What you checked (optional)<input name="note" autocomplete="off"></label>',
    'Sign off',
    f => send(site.new_record('signoff', current,
      JSON.stringify({...f, item: about.item}))));
}

// A row of round buttons. Exactly one is on.
function picks(name, options, chosen) {
  const on = options.some(o => o.key === chosen) ? chosen : options[0].key;
  return '<div class="picks">' + options.map(o =>
    `<label><input type="radio" name="${name}" value="${esc(o.key)}"${o.key === on ? ' checked' : ''}>` +
    `<span>${o.icon}${esc(o.name)}</span></label>`).join('') + '</div>';
}

const nameBox = () => `<label>Your name<input name="name" value="${esc(remembered())}"></label>`;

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

function acceptDialog(about, check) {
  // Like a sign-off, this must be a choice. The name box starts empty.
  ask('Accept anyway',
    `<p>You pass this check on your own judgment:</p><p><b>${esc(check)}</b></p>` +
    '<p class="cite">The result stays on the page, with your name and reason. ' +
    'The check counts again if a number changes.</p>' +
    '<label>Your name<input name="name" autocomplete="off"></label>' +
    '<label>Why is it OK?<textarea name="reason" rows="3"></textarea></label>',
    'Accept it',
    f => send(site.new_record('accept', current,
      JSON.stringify({...f, item: about.item, check}))));
}

const CLOSE = {
  flag: ['Clear this flag', 'Clear it'],
  accept: ['Undo the accept', 'Undo it'],
  callout: ['Mark as done', 'Done'],
  quest: ['Remove this quest', 'Remove it'],
  claim: ['Drop this claim', 'Drop it'],
  found: ['Reopen this quest', 'Reopen it and take the trophy back'],
};

function closeDialog(target, what, script) {
  const [title, yes] = CLOSE[what];
  ask(title, nameBox() + '<label>Note (optional)<input name="text"></label>', yes,
    f => {
      remember(f.name);
      send(site.new_record('close', script, JSON.stringify({...f, target})));
    });
}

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

function claimDialog(q) {
  ask('Claim this quest',
    `<p><b>${esc(q.title)}</b></p><p class="cite">Your team sees that you work on it.</p>` + nameBox(),
    'I will get it',
    f => {
      remember(f.name);
      send(site.new_record('claim', q.script, JSON.stringify({...f, quest: q.quest})));
    });
}

function foundDialog(q) {
  // This is a sign-off. The name box starts empty.
  const label = q.number !== '1' ? 'What you got, with units'
    : `The number you got${q.unit ? ` (in ${q.unit})` : ''}`;
  ask('Turn in the quest',
    `<p><b>${esc(q.title)}</b></p>` +
    `<label>${esc(label)}<input name="got" autocomplete="off"></label>` +
    '<p>How did you get it?</p>' + picks('how', marks.how, q.how) +
    '<label>Proof: the test, the file, or a link<textarea name="text" rows="3"></textarea></label>' +
    '<label>Your name<input name="name" autocomplete="off"></label>' +
    '<p class="cite">Your name is your sign-off. Sign only what you checked.</p>',
    'Sign off and get my trophy',
    f => send(site.new_record('found', q.script, JSON.stringify({...f, quest: q.quest}))));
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
    tell('Nothing to replace', why(err));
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
    `<label>Your name (optional)<input name="name" value="${esc(remembered())}"></label>` +
    '<label>Why do you change it? (optional)<input name="reason"></label>',
    'Yes, replace them',
    f => send(site.new_record('version', current, JSON.stringify(f), JSON.stringify(trial))));
}

// Practice saves stay in this browser, and show at once.
function practiceSave(path, content, record) {
  const full = '/app/' + path;
  python.FS.mkdirTree(full.slice(0, full.lastIndexOf('/')));
  python.FS.writeFile(full, content);
  if (record.type === 'version') delete trial[record.script];
  dialog.close();
  redraw();
  tour.did(record.type);
}

// GitHub saves the file. The person commits it with their own account.
function send(result) {
  const {path, content, record} = JSON.parse(result);
  if (path.startsWith('records/tutorial/')) {
    practiceSave(path, content, record);
    return;
  }
  const empty = `${repoUrl()}/new/${config.branch}?filename=${encodeURIComponent(path)}`;
  let url = `${empty}&value=${encodeURIComponent(content)}`;
  const long = url.length > 7000;  // GitHub refuses a longer address
  if (long) {
    url = empty;
    navigator.clipboard?.writeText(content).catch(() => {});
  }
  window.open(url, '_blank', 'noopener');
  if (!dialog.open) dialog.showModal();
  dialog.innerHTML = '<h3>One more step on GitHub</h3><ol>' +
    (long ? '<li>Paste the text below into the empty box.</li>' : '') +
    '<li>Click <b>Commit changes</b>.</li>' +
    '<li>Wait about 1 minute. Then reload this page.</li></ol>' +
    `<p class="cite">Nothing is saved before you commit. <a href="${esc(url)}" target="_blank" rel="noopener">Open GitHub again</a></p>` +
    (long ? `<textarea rows="6" readonly>${esc(content)}</textarea>` : '') +
    '<div class="acts"><button class="primary" data-close>Done</button></div>';
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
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
  try {
    site.new_record('person', '', JSON.stringify(claim));  // is it still free?
  } catch (err) {
    return meSays(why(err));
  }
  setProfile(claim);
  pick = '';
  showMe();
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

function readSweep() {
  const box = view.querySelector('.sweep');
  const number = input => input.value.trim() === '' ? null : Number(input.value);
  return {
    output: box.querySelector('select[name=output]').value,
    together: box.querySelector('input[name=together]').checked,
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
  box.querySelector('.sweep-rows').innerHTML = '';
  for (const r of was.ranges) addRange(r.ref, r.low, r.high);
  box.querySelector('select[name=output]').value = was.output;
  box.querySelector('input[name=together]').checked = was.together;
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
    for (const chart of answer.charts) drawChart(charts, chart);
    tour.did('sweep');
  } catch (e) {
    err.textContent = why(e);
  }
}

// ---------------------------------------------------------------- add a script

let prompt_ = '';

function showAdd() {
  const folders = JSON.parse(site.folders());
  get('site/ai_prompt.txt').then(t => { prompt_ = t; });
  view.innerHTML =
    '<header><h1>Add a script</h1><p class="sub">No AI is needed if the file ' +
    'already uses showwork. Fixed code reads it and builds the page.</p></header>' +
    '<ol class="steps-list">' +
    '<li><b>Make sure the file uses showwork.</b> If it does not, give your code ' +
    'and this prompt to an AI one time.<div class="acts"><button data-copy>Copy the prompt</button></div></li>' +
    '<li><b>Put the file in a folder.</b><div class="acts">' +
    `<select class="field" id="folder">${folders.map(f => `<option>${esc(f)}</option>`).join('')}</select>` +
    '<button data-upload>Upload to this folder</button></div>' +
    '<div class="acts"><input class="field" id="newname" placeholder="new-folder/my_script.py" size="28">' +
    '<button data-new>Write it in a new folder</button></div></li>' +
    '<li><b>Click Commit changes on GitHub.</b> Reload this page after about 1 minute.</li></ol>' +
    '<h2>Change a script</h2><p>Open the script and click <b>Edit on GitHub</b>. ' +
    'Or upload a file with the same name.</p>' +
    '<h2>Invite a teammate</h2><p>Anyone can read this site. Only invited people can ' +
    `save to it. <a href="${esc(repoUrl())}/settings/access" target="_blank" rel="noopener">Invite them on GitHub</a>.</p>`;
}

function copyPrompt(button) {
  navigator.clipboard.writeText(prompt_).then(
    () => { button.textContent = 'Copied'; },
    () => tell('Copy this prompt', prompt_));
}

boot().catch(showError);
