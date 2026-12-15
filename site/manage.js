// What a person does to a whole page: download its script, upload a new
// version, link it, archive it, or delete it. Also the optional GitHub key.
// It uses the globals of app.js and store.js.
'use strict';

const myName = () => me?.name || remembered();
const nameField = () => `<label>Your name<input name="name" value="${esc(myName())}"></label>`;

// Does the website of the team have this script?
const teamHas = id => [...fromTeam].some(([path, text]) =>
  path === `scripts/${id}.py` || path === `scripts/${id}.audit.json` || path === `scripts/${id}.csv` ||
  (path.startsWith('records/') && recordsIn(text).some(r => r.type === 'upload' && r.script === id)));

// Is there a file of this script that the team does not have yet?
const waiting = id => outbox().some(i => i.path === `scripts/${id}.py` ||
  recordsIn(i.content).some(r => r.type === 'upload' && r.script === id));

// The Python packages that a file needs, before Python runs it.
async function loadNeeds(path, text) {
  if (/^scripts\/.*\.py$/.test(path)) return loadPackages(text);
  if (!path.startsWith('records/')) return;
  for (const r of recordsIn(text))
    if (r.type === 'upload') await loadPackages(r.code);
}

// ---------------------------------------------------------------- download

function saveScripts(version = '') {
  // Before the second chapter, the tutorial gives the script without Sam's part.
  if (!version && onTutorial() && !tour.friendHere())
    return saveAsFile('ebike.py', firstEbike(), 'text/x-python');
  try {
    for (const [name, text] of JSON.parse(site.download(current, version)))
      saveAsFile(name, text, name.endsWith('.py') ? 'text/x-python' : 'application/json');
  } catch (err) {
    tell('Could not download', why(err));
  }
}

// ---------------------------------------------------------------- a new version

// A wide dialog is wide only while it is open.
document.getElementById('dialog').addEventListener('close', e => e.target.classList.remove('wide'));

function uploadDialog(id) {
  const files = JSON.parse(site.download(id));
  const code = files.find(([name]) => name.endsWith('.py'))?.[1] || '';
  const template = files.find(([name]) => /\.(json|csv)$/.test(name));
  const values = template?.[0].endsWith('.csv');
  dialog.classList.add('wide');
  dialog.innerHTML = '<form><h3>Upload a new version</h3>' +
    '<p class="cite">The page keeps its address, links, comments, and place. ' +
    'The old file stays under File versions.</p>' +
    '<label class="drop" id="new-drop"><b>Drop the new file here, or click to pick it</b>' +
    `<span>${values ? '.py, .csv, or both' : template ? '.py, .audit.json, or both' : 'A .py file, and its .csv if it has one'}</span>` +
    '<input type="file" accept=".py,.json,.csv" multiple hidden></label>' +
    '<details class="inner"><summary>Or edit the code here</summary>' +
    '<label>The script<textarea class="field code-box" name="code" rows="14" spellcheck="false"></textarea></label>' +
    `<label${template ? '' : ' hidden'}>${values ? 'The CSV numbers' : 'The template'}` +
    '<textarea class="field code-box" name="template" rows="6" spellcheck="false"></textarea></label>' +
    '</details>' +
    '<label>What changed? (optional)<input name="note" autocomplete="off"></label>' +
    nameField() +
    '<div id="new-preview"></div><p class="err"></p>' +
    '<div class="acts"><button type="button" data-close>Cancel</button>' +
    '<button class="primary">Check it</button></div></form>';
  const form = dialog.querySelector('form');
  const yes = form.querySelector('.primary');
  const preview = form.querySelector('#new-preview');
  const err = form.querySelector('.err');
  const box = name => form.querySelector(`[name=${name}]`);
  box('code').value = code;
  if (template) box('template').value = template[1];
  let checked = '';  // the text that passed the check

  const texts = () => ({code: box('code').value, template: box('template')?.value || ''});
  const reset = () => {
    checked = '';
    yes.textContent = 'Check it';
    preview.innerHTML = err.textContent = '';
  };
  const check = async () => {
    reset();
    const now = texts();
    yes.disabled = true;
    preview.innerHTML = '<p class="cite">Running the new file…</p>';
    try {
      await loadPackages(now.code);
      preview.innerHTML = changesBox(JSON.parse(site.upload_preview(id, now.code, now.template)));
      checked = JSON.stringify(now);
      yes.textContent = 'Use the new file';
      // The button is under the list. Scroll to it with a ramp.
      dialog.scrollTo({top: dialog.scrollHeight, behavior: 'smooth'});
    } catch (e) {
      preview.innerHTML = '';
      err.textContent = why(e);
    }
    yes.disabled = false;
  };
  const take = async files => {
    if (files.some(f => f.size > 400000)) return void (err.textContent = 'That file is too large. The limit is 400 kB.');
    for (const file of files) {
      const into = box(/\.(json|csv)$/.test(file.name) ? 'template' : 'code');
      if (into) into.value = await file.text();
    }
    form.querySelector('#new-drop b').textContent = `Picked: ${files.map(f => f.name).join(', ')}`;
    check();
  };

  const drop = form.querySelector('#new-drop');
  drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = e => { e.preventDefault(); drop.classList.remove('over'); take([...e.dataTransfer.files]); };
  drop.querySelector('input').onchange = e => take([...e.target.files]);
  for (const name of ['code', 'template']) if (box(name)) box(name).oninput = reset;
  form.querySelector('[data-close]').onclick = () => dialog.close();
  form.onsubmit = e => {
    e.preventDefault();
    const now = texts();
    if (checked !== JSON.stringify(now)) return void check();
    try {
      const made = site.new_record('upload', id, JSON.stringify(
        {...now, note: box('note').value, name: box('name').value}));
      remember(box('name').value);
      send(made);
    } catch (e2) {
      err.textContent = why(e2);
    }
  };
  dialog.showModal();
}

// What the new file changes, before a person agrees.
function changesBox(found) {
  const rows = found.answers.map(([label, was, now, bad]) =>
    `<tr><td>${esc(label)}</td><td>${esc(was)}</td><td>→ <b>${esc(now)}</b>` +
    `${bad ? ' (failed a check)' : ''}</td></tr>`).join('');
  const list = (words, names) => names.length ? `<p class="cite">${words}: ${esc(names.join(', '))}</p>` : '';
  return `<div class="check ${found.state === 'accepted' ? 'pass' : found.state}">` +
    `<b>The new file runs. ${esc(found.words)}.</b><table>${rows}</table>` +
    list('New values', found.added) + list('Values that go away', found.removed) +
    '<p class="cite">A sign-off stays only on a value that did not change.</p></div>';
}

function useVersion(key) {
  const files = Object.fromEntries(JSON.parse(site.download(current, key)));
  const code = Object.entries(files).find(([name]) => name.endsWith('.py'))?.[1] || '';
  const template = Object.entries(files).find(([name]) => /\.(json|csv)$/.test(name))?.[1] || '';
  ask('Use this file again?', '<p>The page runs the old file. The file in use now stays in the list.</p>' +
    nameField(), 'Use it', f => {
    const made = site.new_record('upload', current, JSON.stringify(
      {code, template, name: f.name, note: 'An earlier file again'}));
    remember(f.name);
    send(made);
  }, false);
}

// ---------------------------------------------------------------- archive, delete

function archiveDialog(id) {
  const others = JSON.parse(site.script_list()).filter(([i]) => i !== id);
  ask('Archive this page?',
    '<p>It moves to <b>Archived pages</b> on the home page. Links and saves stay. You can restore it.</p>' +
    '<label>Why? (optional)<input name="reason" autocomplete="off" placeholder="For example: we use the new script now"></label>' +
    '<label>Use this page instead (optional)<select name="instead"><option value="">No other page</option>' +
    others.map(([i, title]) => `<option value="${esc(i)}">${esc(title)}</option>`).join('') +
    '</select></label>' + nameField(),
    'Archive it', f => {
      const made = site.new_record('status', id, JSON.stringify({...f, state: 'archived'}));
      remember(f.name);
      send(made);
    }, false);
}

function deleteDialog(id) {
  // A page that only this computer has goes away for good.
  const here = !teamHas(id);
  ask('Delete this page?',
    (here ? '<p>Only this computer has this page. Delete removes it for good.</p>'
      : '<p>It leaves each list. Its files stay in the history of the repository, ' +
        'and you can restore it from the home page.</p>' +
        '<label>Why? (optional)<input name="reason" autocomplete="off"></label>' + nameField()),
    'Delete it', f => {
      // Python refuses if another page takes a number from this one.
      const made = site.new_record('status', id, JSON.stringify(
        {...f, name: f.name || myName() || 'me', state: 'deleted'}));
      if (here) forget(id);
      else {
        remember(f.name);
        send(made);
      }
      dialog.close();
      location.hash = '#/';
    }, false);
}

// Remove each change to a script that the team does not have.
function forget(id) {
  const about = item => item.path === `scripts/${id}.py` || item.path === `scripts/${id}.audit.json` || item.path === `scripts/${id}.csv` ||
    recordsIn(item.content).some(r => r.script === id);
  for (const item of outbox().filter(about)) removeFile(item.path);
  setOutbox(outbox().filter(item => !about(item)));
  delete trial[id];
  saveTrial();
}

function restoreDialog(id) {
  ask('Restore this page?', '<p>It returns to the lists.</p>' + nameField(), 'Restore it', f => {
    const made = site.new_record('status', id, JSON.stringify({...f, state: 'active'}));
    remember(f.name);
    send(made);
  }, false);
}

// ---------------------------------------------------------------- links

// id and symbol: the value that takes a number. Without them, the reader picks.
function linkDialog(id, symbol, row) {
  const targets = id ? [] : JSON.parse(site.link_targets());
  const options = rows => rows.map(([value, words]) =>
    `<option value="${esc(value)}">${esc(words)}</option>`).join('');
  ask('Link two scripts',
    '<p class="cite">The output of one script becomes a starting value of another. ' +
    'Both must have the same unit.</p>' +
    (id ? '' : `<label>Which page needs a number?<select name="target">${options(targets)}</select></label>`) +
    '<label>Which starting value?<select name="item"></select></label>' +
    '<label>Take it from which page?<select name="source"></select></label>' +
    '<label>Which value of that page?<select name="source_item"></select></label>' +
    nameField(),
    'Link them', f => {
      if (!f.source) throw new Error('No other page has a value with the same unit.');
      const made = site.new_record('link', id || f.target, JSON.stringify(f));
      remember(f.name);
      send(made);
      if (row) go(row);  // show where the value is now
    }, false);

  const pick = name => dialog.querySelector(`[name=${name}]`);
  let found;
  const sources = () => {
    const unit = found.inputs.find(v => v.symbol === pick('item').value)?.dims;
    return found.sources.map(s => ({...s, values: s.values.filter(v => v.dims === unit)}))
      .filter(s => s.values.length);
  };
  const fillValues = () => {
    const source = sources().find(s => s.id === pick('source').value);
    pick('source_item').innerHTML = options((source?.values || [])
      .map(v => [v.symbol, `${v.label} = ${v.text}${v.answer ? ' (answer)' : ''}`]));
  };
  const fillSources = () => {
    const list = sources();
    pick('source').innerHTML = list.length ? options(list.map(s => [s.id, s.title]))
      : '<option value="">No page has a value with this unit</option>';
    fillValues();
  };
  const fillItems = () => {
    found = JSON.parse(site.link_choices(id || pick('target').value));
    pick('item').innerHTML = options(found.inputs.map(v => [v.symbol, `${v.label} (now ${v.text})`]));
    if (symbol) pick('item').value = symbol;
    fillSources();
  };
  if (!id) {
    if (!targets.length) return tell('Nothing to link', 'No page has a starting value that can take a number.');
    pick('target').onchange = fillItems;
  }
  pick('item').onchange = fillSources;
  pick('source').onchange = fillValues;
  fillItems();
}

function unlinkDialog(symbol) {
  ask('Remove the link?', '<p>The page uses the number that its own script says.</p>' + nameField(),
    'Remove it', f => {
      const made = site.new_record('link', current, JSON.stringify({...f, item: symbol, source: ''}));
      remember(f.name);
      send(made);
    }, false);
}

// Change the reason text of a value, on the page itself.
function editReason(item, button) {
  const box = button.closest('.reason');
  const row = button.closest('details.step').id;
  const before = box.innerHTML;
  const text = box.querySelector('.why').textContent;
  box.innerHTML = '<textarea rows="3" aria-label="Reason"></textarea><div class="acts">' +
    '<button type="button" class="small primary">Save</button>' +
    '<button type="button" class="small">Cancel</button></div>';
  const area = box.querySelector('textarea');
  const [save, cancel] = box.querySelectorAll('button');
  area.value = text;
  area.focus();
  save.onclick = () => {
    send(site.new_record('reason', current, JSON.stringify({item, text: area.value, name: myName()})));
    go(row);
  };
  cancel.onclick = () => { box.innerHTML = before; };
}

// Move a starting value between the two lists.
function moveValue(item, trivial, row) {
  send(site.new_record('mark', current, JSON.stringify({item, trivial, name: myName()})));
  go(row);  // show where the value went
}

// ---------------------------------------------------------------- the GitHub key

const KEY = 'showwork-key';
const netFetch = window.fetch.bind(window);  // taken before any script runs
const gitHubKey = () => store.read(KEY, '');

const askGitHub = (path, key, options = {}) => netFetch(`https://api.github.com/repos/${config.repo}${path}`, {
  ...options,
  headers: {Accept: 'application/vnd.github+json', Authorization: `Bearer ${key}`},
});

async function useKey() {
  const key = document.getElementById('gh-key').value.trim();
  const say = words => { document.getElementById('key-err').textContent = words; };
  if (!key) return say('Paste the key first.');
  say('Asking GitHub…');
  let answer;
  try {
    answer = await askGitHub('', key);
  } catch {
    return say('Could not reach GitHub. Check your internet.');
  }
  if (answer.status === 401) return say('GitHub does not know that key.');
  if (!answer.ok) return say(`That key cannot see ${config.repo} (${answer.status}).`);
  if (!(await answer.json()).permissions?.push) return say('That key can read, but it cannot save here.');
  store.write(KEY, key);
  showShare();
  toast('The key works. Share now saves with one click.');
}

function dropKey() {
  store.drop(KEY);
  showShare();
}

// One new file in the repository, with no GitHub page.
async function commitFile(path, content) {
  const bytes = new TextEncoder().encode(content);
  let binary = '';
  for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  const answer = await askGitHub(`/contents/${path.split('/').map(encodeURIComponent).join('/')}`,
    gitHubKey(), {method: 'PUT', body: JSON.stringify(
      {message: `Save from the website: ${path}`, content: btoa(binary), branch: config.branch})});
  if (answer.ok) return;
  throw new Error(answer.status === 401 ? 'GitHub does not know the key now. Forget it, and paste a new one.'
    : answer.status === 403 || answer.status === 404 ? 'The key cannot save. Give it Contents: Read and write.'
      : answer.status === 422 ? 'GitHub has this file already. Click Check if it arrived.'
        : `GitHub refused to save (${answer.status}). Try again.`);
}

function keySection() {
  if (gitHubKey())
    return '<h2>One-click save</h2><p>This computer has a GitHub key. <b>Share</b> saves straight to your team.</p>' +
      '<div class="acts"><button data-drop-key>Forget the key</button></div>';
  return '<h2>One-click save</h2><p>Paste a GitHub key one time. Then <b>Share</b> saves with no GitHub pages.</p>' +
    '<details class="inner" id="key-help"><summary>How to make the key</summary><ol>' +
    '<li><b>You own the repository:</b> make a <a href="https://github.com/settings/personal-access-tokens/new" ' +
    'target="_blank" rel="noopener">fine-grained token</a>. Under <b>Repository access</b>, pick only this repository. ' +
    'Under <b>Permissions</b>, set <b>Contents</b> to <b>Read and write</b>.</li>' +
    '<li><b>You are a teammate:</b> GitHub needs a <a href="https://github.com/settings/tokens/new" target="_blank" ' +
    'rel="noopener">classic token</a> with <b>public_repo</b>. That key can write to all of your public repositories.</li>' +
    '</ol></details>' +
    '<div class="acts"><input type="password" class="field" id="gh-key" placeholder="Paste the key" ' +
    'aria-label="GitHub key" autocomplete="off"><button data-save-key>Use this key</button></div>' +
    '<p class="err" id="key-err" role="status"></p>' +
    '<p class="cite">The key stays in this browser. The scripts on this site run in this browser too, ' +
    'so a bad script could read the key. Import only code that you trust.</p>';
}
