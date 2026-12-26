// Work stays in this browser until a person shares it with the team.
// A reload, a closed tab, or a wrong click loses nothing.
// It uses the globals of app.js.
'use strict';

const OUTBOX = 'showwork-outbox';      // changes that the team does not have yet
const PRACTICE_BOX = 'showwork-practice';  // saves on the Tutorial page
const DRAFTS = 'showwork-drafts';      // text that is typed but not saved
const TRIAL = 'showwork-trial';        // test values
const TOUR = 'showwork-tour';          // how far the tutorial is
const IMPORTED = 'showwork-imported';  // the reader did the first practice import

const store = {
  warned: false,
  read(key, empty) {
    try { return JSON.parse(localStorage.getItem(key)) ?? empty; } catch { return empty; }
  },
  write(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      if (!this.warned) toast('This browser cannot keep your work. Share it before you close the tab.');
      this.warned = true;
    }
  },
  drop(key) {
    try { localStorage.removeItem(key); } catch { /* private window */ }
  },
};

// ---------------------------------------------------------------- files

const fromTeam = new Map();  // path -> text, as the website has it

function writeFile(path, content) {
  const full = '/app/' + path;
  python.FS.mkdirTree(full.slice(0, full.lastIndexOf('/')));
  python.FS.writeFile(full, content);
}

function removeFile(path) {
  if (fromTeam.has(path)) writeFile(path, fromTeam.get(path));
  else try { python.FS.unlink('/app/' + path); } catch { /* not there */ }
}

// The records inside one file. A bundle holds many.
function recordsIn(text) {
  try {
    const data = JSON.parse(text);
    return data.type === 'bundle' ? data.records || [] : [data];
  } catch {
    return [];
  }
}

const teamIds = () => new Set([...fromTeam]
  .filter(([path]) => path.startsWith('records/'))
  .flatMap(([, text]) => recordsIn(text).map(r => r.id)));

// ---------------------------------------------------------------- the outbox

const outbox = () => store.read(OUTBOX, []);

function setOutbox(items) {
  store.write(OUTBOX, items);
  showCount();
}

// Keep one new file until the team has it.
function keep(path, content) {
  setOutbox([...outbox().filter(i => i.path !== path), {path, content, sent: 0}]);
}

// Forget what the website has by now.
function dropShared() {
  const ids = teamIds();
  const before = outbox();
  const left = before.filter(item => item.path.startsWith('records/')
    ? !recordsIn(item.content).every(r => ids.has(r.id))
    : fromTeam.get(item.path)?.trim() !== item.content.trim());
  setOutbox(left);
  return before.length - left.length;
}

// Call once, after the files of the website are in Python.
function restoreWork() {
  dropShared();
  for (const item of [...outbox(), ...store.read(PRACTICE_BOX, [])])
    writeFile(item.path, item.content);
  trial = store.read(TRIAL, {});
}

const saveTrial = () => store.write(TRIAL, trial);

function showCount() {
  const link = document.getElementById('share');
  const items = outbox();
  const fresh = items.filter(i => !i.sent).length;
  link.hidden = false;  // always there, so the hotkey has a place
  link.classList.toggle('idle', !items.length);
  link.innerHTML = fresh ? `Share <b class="count">${fresh}</b>` : 'Share';
  globalThis.designBadge?.();  // a change can move a frozen value
}

function toast(html) {
  let box = document.getElementById('toast');
  if (!box) {
    box = document.createElement('div');
    box.id = 'toast';
    box.setAttribute('role', 'status');
    document.body.append(box);
  }
  box.innerHTML = html;
  box.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { box.hidden = true; }, 7000);
}

// Something a person did. It counts at once, and waits here to be shared.
function send(result) {
  const {path, content, record} = JSON.parse(result);
  const practice = path.startsWith('records/tutorial/');
  writeFile(path, content);
  if (practice) {
    store.write(PRACTICE_BOX, [...store.read(PRACTICE_BOX, []), {path, content}]);
  } else {
    // Only the last character claim of a person counts.
    if (record.type === 'person')
      setOutbox(outbox().filter(i => !recordsIn(i.content).some(r =>
        r.type === 'person' && r.name === record.name)));
    keep(path, content);
  }
  if (record.type === 'version') {
    delete trial[record.script];
    saveTrial();
  }
  if (dialog.open) dialog.close();
  if (record.type === 'upload') route();  // a new file can change each part
  else refresh();
  tour.did(record.type);
  if (!practice) toast('Saved on this computer. <a href="#/share">Share it with your team</a>');
}

// ---------------------------------------------------------------- GitHub

// Open GitHub with a new file filled in. The person commits it there.
function openGitHub(path, content) {
  const empty = `${repoUrl()}/new/${config.branch}?filename=${encodeURIComponent(path)}`;
  let url = `${empty}&value=${encodeURIComponent(content)}`;
  const long = url.length > 7000;  // GitHub refuses a longer address
  if (long) {
    url = empty;
    navigator.clipboard?.writeText(content).catch(() => {});
  }
  window.open(url, '_blank', 'noopener');
  dialog.innerHTML = '<h3>One more step on GitHub</h3><ol>' +
    (long ? '<li>Paste into the empty box. The text is on your clipboard.</li>' : '') +
    '<li>Click <b>Commit changes</b>, then <b>Commit changes</b> again.</li>' +
    '<li>Come back here. Your team sees it in about 1 minute.</li></ol>' +
    `<p class="cite">Your copy stays here until GitHub has it. <a href="${esc(url)}" target="_blank" rel="noopener">Open GitHub again</a></p>` +
    (long ? `<textarea rows="6" readonly>${esc(content)}</textarea>` : '') +
    '<div class="acts"><button class="primary" data-close>Done</button></div>';
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  if (!dialog.open) dialog.showModal();
}

const stamp = () => new Date().toISOString().replace(/[-:]/g, '').replace('T', '-').slice(0, 15) +
  '-' + Math.random().toString(16).slice(2, 6);

const bundleOf = items => JSON.stringify(
  {type: 'bundle', records: items.flatMap(i => recordsIn(i.content))}, null, 1) + '\n';

// All new records go in one file, so one commit shares everything.
async function shareAll(stay = false) {
  const records = outbox().filter(i => i.path.startsWith('records/'));
  if (!records.length) return;
  const one = records.length === 1;
  await shareTo(one ? records[0].path : `records/inbox/${stamp()}-bundle.json`,
    one ? records[0].content : bundleOf(records), records.map(i => i.path), stay);
}

// The Share button and its hotkey (Ctrl+Shift+S): share every change at once,
// and stay on this page. A file of code still needs the Share page.
function quickShare() {
  const items = outbox();
  if (!items.length) return toast('Nothing waits to be shared.');
  if (items.some(i => !i.path.startsWith('records/'))) { location.hash = '#/share'; return; }
  shareAll(true);
}

// With a key, the website saves. Without one, GitHub opens with the file.
async function shareTo(path, content, paths, stay = false) {
  const after = () => stay && pageName() !== 'share' ? showCount() : showShare();
  const mark = () => setOutbox(outbox().map(i => paths.includes(i.path) ? {...i, sent: Date.now()} : i));
  if (!gitHubKey()) {
    openGitHub(path, content);
    mark();
    return after();
  }
  for (const button of view.querySelectorAll('[data-share-all], [data-share-file]')) button.disabled = true;
  try {
    await commitFile(path, content);
  } catch (err) {
    tell('Not saved', why(err));
    return after();
  }
  mark();
  after();
  toast('Saved. Your team sees it in about 1 minute.');
  setTimeout(() => lookForNews(), 80000);
}

function shareFile(path) {
  const item = outbox().find(i => i.path === path);
  if (item) shareTo(path, item.content, [path]);
}

function saveAsFile(name, text, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const a = Object.assign(document.createElement('a'), {href: url, download: name});
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// A teammate without a GitHub account can send a file instead.
function downloadWork() {
  const items = outbox();
  const scripts = Object.fromEntries(items.filter(i => i.path.startsWith('scripts/'))
    .map(i => [i.path, i.content]));
  const records = items.flatMap(i => i.path.startsWith('records/') ? recordsIn(i.content) : []);
  saveAsFile(`showwork-changes-${stamp()}.json`,
    JSON.stringify({type: 'bundle', records, scripts}, null, 1));
}

async function loadWork(file) {
  let data;
  try {
    data = JSON.parse(await file.text());
    if (data.type !== 'bundle') throw new Error();
  } catch {
    tell('That is not a changes file', 'Pick a file that "Download my changes" made.');
    return;
  }
  const have = teamIds();
  let added = 0;
  for (const r of data.records || []) {
    if (!r?.id || !/^[\w-]+$/.test(r.id) || have.has(r.id)) continue;
    const path = `records/inbox/${r.id}-${String(r.type).replace(/\W/g, '')}.json`;
    const content = JSON.stringify(r, null, 1) + '\n';
    await loadNeeds(path, content);
    writeFile(path, content);
    keep(path, content);
    added++;
  }
  for (const [path, text] of Object.entries(data.scripts || {})) {
    if (!isScriptPath(path) || typeof text !== 'string') continue;
    await loadNeeds(path, text);
    writeFile(path, text);
    keep(path, text);
    added++;
  }
  showShare();
  toast(`Loaded ${added} change${added === 1 ? '' : 's'}.`);
}

const isScriptPath = path =>
  /^scripts\/[\w-]+(\/[\w-]+)*\.(py|audit\.json|csv)$/.test(path);

// ---------------------------------------------------------------- the page

const WORDS = {signoff: 'Sign-off', comment: 'Comment', flag: 'Flag', accept: 'Accepted check',
  close: 'Closed an item', version: 'New official values', quest: 'New quest',
  claim: 'Quest claim', found: 'Quest result',
  qedit: 'Quest edit', fedit: 'Result edit', srcfile: 'Source file', qnote: 'Quest comment', trade: 'Trade', person: 'Character claim',
  report: 'Bug or request', fix: 'Report update', upload: 'Script file',
  link: 'Link between scripts', status: 'Page',
  mark: 'Value moved in the list', require: 'Requirement',
  tune: 'Check from the script', words: 'Edited words', reason: 'Reason', freeze: 'Freeze'};

function describe(item) {
  if (item.path.startsWith('scripts/'))
    return `<b>Script file</b> ${esc(item.path)}`;
  return recordsIn(item.content).map(r => {
    const state = r.state === 'active' ? 'restored' : r.state;
    const about = [r.label || r.title || r.item, r.limit, r.shown, state, r.script, r.name].filter(Boolean);
    const more = r.text || r.reason || r.note || '';
    return `<b>${esc(WORDS[r.type] || r.type)}</b> ${esc(about.join(' · '))}` +
      (more ? `<span class="cite">${esc(String(more).slice(0, 140))}</span>` : '');
  }).join('<br>');
}

function showShare() {
  const items = outbox();
  const records = items.filter(i => i.path.startsWith('records/'));
  const rows = items.map(i =>
    `<li><div>${describe(i)}${i.sent ? '<em class="tag">sent, not on the site yet</em>' : ''}</div>` +
    (i.path.startsWith('scripts/') ? `<button class="small" data-share-file="${esc(i.path)}">Add on GitHub</button>` : '') +
    `<button class="small" data-unkeep="${esc(i.path)}">Remove</button></li>`).join('');
  view.innerHTML = '<h1>Share your work</h1>' +
    '<p class="sub">Your work is saved on this computer. Your team sees it after you share it.</p>' +
    (items.length ? `<ul class="outbox">${rows}</ul>` : '<p>Everything is shared. Nothing waits here.</p>') +
    '<div class="acts">' +
    (records.length ? `<button class="primary" data-share-all>Share ${records.length === 1 ? 'it' : `all ${records.length}`} with the team</button>` : '') +
    (items.length ? '<button data-check-team>Check if it arrived</button>' : '') + '</div>' +
    keySection() +
    '<h2>No GitHub account?</h2>' +
    '<p>Send a file to a teammate who has one. They load it here and share it. ' +
    'A file can hold code, so load files only from people that you trust.</p>' +
    '<div class="acts">' + (items.length ? '<button data-download-work>Download my changes</button>' : '') +
    '<label class="button">Load a teammate\'s file<input type="file" accept=".json" data-load-work hidden></label></div>';
}

function unkeep(path) {
  ask('Remove this change?', '<p>It goes away from this computer. You cannot get it back.</p>',
    'Remove it', () => {
      removeFile(path);
      setOutbox(outbox().filter(i => i.path !== path));
      dialog.close();
      showShare();
    });
}

// ---------------------------------------------------------------- the team

const REPO_FILE = /^(scripts\/.*\.(py|audit\.json|csv)|scripts\/(numbers|design|bom)\.json|records\/.*\.json)$/;

async function teamList() {
  return JSON.parse(await get('files.json'))
    .map(p => p.replace(/^\//, ''))
    .filter(p => REPO_FILE.test(p));
}

// ---------------------------------------------------------------- how old this page is

// The web server gives each file the time of the last publish. The top left
// shows the time of the page that is open, so a person sees if it is old.
const loaded = new Date(document.lastModified);

function showStamp(newer = false) {
  const stamp = document.getElementById('stamp');
  const day = loaded.toDateString() === new Date().toDateString() ? 'today' :
    loaded.toLocaleDateString([], {month: 'short', day: 'numeric'});
  stamp.textContent = `Updated ${day} ${loaded.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'})}`;
  stamp.dataset.tip = 'The last time that the site changed, for the page that you see.';
  if (!newer) return;
  const button = document.createElement('button');
  button.textContent = 'Newer version: reload';
  button.onclick = reloadNew;
  stamp.append(button);
}

async function checkVersion() {
  const r = await fetch(`${location.pathname}?t=${Date.now()}`, {method: 'HEAD'});
  showStamp(new Date(r.headers.get('last-modified')) - loaded > 1000);
}

// The browser keeps old files for some minutes. Get them again, then reload.
async function reloadNew() {
  const files = [...document.querySelectorAll('script[src^="site/"], link[href^="site/"]')]
    .map(e => e.getAttribute('src') || e.getAttribute('href'));
  await Promise.all([location.pathname, ...files]
    .map(f => fetch(f, {cache: 'reload'}).catch(() => {})));
  location.reload();
}

showStamp();

// Look for new work from the team, with no reload.
let lastLook = Date.now();

async function lookForNews(asked = false) {
  lastLook = Date.now();
  checkVersion().catch(() => {});  // no internet: the time on screen stays
  let changed = 0;
  try {
    // A record never changes, so read only new ones. A script can change.
    const paths = (await teamList()).filter(p => !fromTeam.has(p) || p.startsWith('scripts/'));
    const texts = await Promise.all(paths.map(get));
    const mine = new Set(outbox().map(i => i.path));
    for (const [i, path] of paths.entries())
      if (fromTeam.get(path) !== texts[i]) await loadNeeds(path, texts[i]);
    paths.forEach((path, i) => {
      if (fromTeam.get(path) === texts[i]) return;
      fromTeam.set(path, texts[i]);
      if (!mine.has(path) || path.startsWith('records/')) writeFile(path, texts[i]);
      changed++;
    });
  } catch {
    if (asked) toast('Could not reach the website. Try again in a minute.');
    return;
  }
  const arrived = dropShared();
  const busy = dialog.open || /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
  if (changed && !busy) refresh();
  if (pageName() === 'share' && !busy) showShare();
  if (arrived) toast('Your team has your changes now.');
  else if (changed) toast('New work from your team is on the page.');
  else if (asked) toast('Not there yet. GitHub takes about 1 minute after you commit.');
}

setInterval(() => { if (!document.hidden && site) lookForNews(); }, 180000);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && site && Date.now() - lastLook > 30000) lookForNews();
});
addEventListener('pagehide', () => { if (site) saveTrial(); });

// ---------------------------------------------------------------- drafts

// Keep what a person types in a dialog. Names are not kept: a sign-off must
// be a choice each time.
// Returns true if typed text came back from an earlier visit.
function keepDraft(form, key) {
  const saved = store.read(DRAFTS, {})[key] || {};
  let back = false;
  for (const el of form.elements) {
    // A file box cannot take a saved value. To set one throws, and the dialog never opens.
    if (!el.name || el.name === 'name' || el.type === 'file' || saved[el.name] === undefined) continue;
    if (el.type === 'radio') el.checked = el.value === saved[el.name];
    else if (el.type === 'checkbox') el.checked = !!saved[el.name];
    else {
      el.value = saved[el.name];
      if (/^(text|textarea)$/.test(el.type) && String(saved[el.name]).trim()) back = true;
    }
  }
  form.addEventListener('input', () => store.write(DRAFTS,
    {...store.read(DRAFTS, {}), [key]: Object.fromEntries(new FormData(form))}));
  return back;
}

function dropDraft(key) {
  const all = store.read(DRAFTS, {});
  delete all[key];
  store.write(DRAFTS, all);
}
