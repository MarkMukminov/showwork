// The Import page: bring in a script and watch showwork read it.
// It uses the globals of app.js and store.js.
'use strict';

const prompts = {};  // the instructions for an AI, by name

async function loadPrompts() {
  for (const name of ['convert', 'template', 'sheet'])
    prompts[name] ??= await get(`site/prompt_${name}.txt`);
}

// Copy the instructions for an AI. With code, the script goes after them.
function copyPrompt(button, name, code) {
  const text = prompts[name] +
    (code ? `\n----- THE SCRIPT: ${code.name} -----\n${code.text}` : '');
  const shown = () => tell('Copy this text', text);
  if (!navigator.clipboard) return shown();
  navigator.clipboard.writeText(text).then(() => { button.textContent = 'Copied ✓'; }, shown);
}

const DROP =
  '<label class="drop" id="drop"><b>Drop your files here, or click to pick them</b>' +
  '<span>A showwork script (.py), with its .csv if it has one. ' +
  'Or an old script with its template (.py and .audit.json). ' +
  'Or a spreadsheet (.xlsx), or a source such as a paper (.pdf).</span>' +
  '<input type="file" id="files" accept=".py,.json,.csv,.xlsx,.pdf,.txt,.out,.png,.jpg,.jpeg" multiple hidden></label>' +
  '<p class="cite">The code runs in your browser. Import only code that you trust.</p>' +
  '<div id="import-result"></div>';

// The practice scripts are files of the site. A person can download them.
const practiceFile = name =>
  `<a class="button small" href="scripts/tutorial/${name}" download="${name}">Download ${name}</a>`;

// The e-bike script as the reader first wrote it: before Sam's change.
const firstEbike = () => site.first_version(fromTeam.get(`scripts/${PRACTICE_SCRIPT}.py`) || '');

// Has this reader done the first practice import? (Or passed that step.)
const practiceDone = () => store.read(IMPORTED, false) || tour.at > 0;

function wireDrop() {
  const drop = view.querySelector('#drop');
  drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = e => {
    e.preventDefault();
    drop.classList.remove('over');
    readFiles([...e.dataTransfer.files]);
  };
  view.querySelector('#files').onchange = e => readFiles([...e.target.files]);
}

// The first page of the tutorial. The e-bike page does not exist until the
// reader brings the script in, as they bring in their own code.
function showFirstImport() {
  view.innerHTML =
    '<header><h1>Import the e-bike script</h1><p class="sub">This is a new script. ' +
    'Bring it into showwork, as you do with your own code.</p></header>' +
    '<ol class="steps-list"><li>Download the practice script. ' +
    `<a class="button small" href="${URL.createObjectURL(new Blob([firstEbike()], {type: 'text/x-python'}))}" ` +
    'download="ebike.py">Download ebike.py</a></li>' +
    '<li>Drop the file in the box, or click the box to pick it.</li></ol>' +
    DROP +
    '<p class="cite">This is practice. Your team never sees it. ' +
    '<button class="small" data-builtin>Cannot download? Use a built-in copy</button></p>';
  wireDrop();
  view.querySelector('[data-builtin]').onclick = () => importFiles(
    [{name: 'ebike.py', text: firstEbike()}]);
}

// The id of a practice script, if these files are exact copies of one.
function practiceId(code, template) {
  const same = (a, b) => a !== undefined &&
    a.replace(/\r\n/g, '\n').trim() === b.replace(/\r\n/g, '\n').trim();
  for (const [path, text] of fromTeam) {
    // The e-bike script also comes as it was before Sam's change.
    if (!path.startsWith('scripts/tutorial/') || !path.endsWith('.py') ||
        !(same(text, code.text) || same(site.first_version(text), code.text)))
      continue;
    const id = path.slice('scripts/'.length, -'.py'.length);
    const old = fromTeam.get(`scripts/${id}.audit.json`);
    if (!old === !template && (!old || same(old, template.text))) return id;
  }
  return '';
}

// Files that a person dropped on the main page. The import page reads them.
let pendingFiles = null;

function wireHomeDrop() {
  const drop = view.querySelector('#home-drop');
  if (!drop) return;
  const take = files => {
    if (!files.length) return;
    pendingFiles = files;
    location.hash = '#/import';
  };
  drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = e => {
    e.preventDefault();
    drop.classList.remove('over');
    take([...e.dataTransfer.files]);
  };
  drop.querySelector('input').onchange = e => take([...e.target.files]);
}

function showImport() {
  loadPrompts();
  const library = JSON.parse(site.library())
    .filter(([, , kind]) => kind !== 'practice' || practiceDone());
  view.innerHTML =
    '<header><h1>Import code</h1><p class="sub">showwork reads your script, finds each ' +
    'number, source, equation, and check, and builds its page. No AI does this part.</p></header>' +
    '<h2>From your computer</h2>' + DROP +
    '<p class="cite">To change a page that exists, open it and click <b>Upload a new version</b>.</p>' +
    '<h2>Sources</h2><p>Add a paper, a report, a photo or a run output. Your scripts and quests can cite it, ' +
    'and the <a href="#/sources">Sources</a> tab lists it.</p>' +
    '<div class="acts"><button data-add-source>Add a source…</button></div>' +
    '<h2>Google Sheets and Excel</h2><p>Keep the original where the team can open it, and turn it into a page.</p>' +
    '<ol class="steps-list"><li>In Google Sheets, click <b>File → Download → Microsoft Excel (.xlsx)</b>. ' +
    'This keeps the formulas. A CSV file does not.</li>' +
    '<li><button class="small" data-add-sheet>Add the spreadsheet…</button></li>' +
    '<li>Click <b>Turn it into a script</b>. You get a prompt for an AI, with each cell and formula in it.</li></ol>' +
    '<ul class="library" id="sheets"></ul><div id="sheet-result"></div>' +
    '<h2>Files to practice with</h2><p>Download them, then drop them in the box above. ' +
    'Your team never sees a practice import.</p><ul class="library">' +
    '<li><div><b>The e-bike script</b><span class="cite">It already uses showwork.</span></div>' +
    practiceFile('ebike.py') + '</li>' +
    '<li><div><b>An old charger script</b><span class="cite">It does not use showwork. ' +
    'Drop its template with it, both files at one time.</span></div><span class="acts">' +
    practiceFile('old_charger.py') + practiceFile('old_charger.audit.json') + '</span></li></ul>' +
    '<h2>From the library</h2><ul class="library">' +
    library.map(([id, title, kind]) =>
      `<li data-lib="${esc(id)}"><div><b>${esc(title)}</b><span class="cite">scripts/${esc(id)}.py` +
      `${kind ? ` · ${esc(kind)}` : ''}</span></div><button class="small" data-scan="${esc(id)}">Scan it</button></li>`).join('') +
    '</ul>' +
    '<h2>Is your script not ready?</h2><p>The <a href="#/ai">AI guide</a> tells an AI how to ' +
    'prepare it. You can keep your old code as it is.</p>' +
    '<h2>Invite a teammate</h2><p>Anyone can read this site. Only invited people can save to it. ' +
    `<a href="${esc(repoUrl())}/settings/access" target="_blank" rel="noopener">Invite them on GitHub</a>.</p>`;
  wireDrop();
  for (const button of view.querySelectorAll('[data-scan]'))
    button.onclick = () => showScan(button.dataset.scan, view.querySelector('#import-result'));
  view.querySelector('[data-add-source]').onclick = () => addFileDialog();
  view.querySelector('[data-add-sheet]').onclick = () => addFileDialog(null, true);
  listSheets();
  if (pendingSheet) {
    const name = pendingSheet;
    pendingSheet = null;
    sheetToScript(name);
  }
  if (pendingFiles) {
    const files = pendingFiles;
    pendingFiles = null;
    readFiles(files);
  }
}

async function readFiles(files) {
  // A spreadsheet or a source has its own form. The rest is code.
  if (!files.some(f => /\.(py|json)$/i.test(f.name))) {
    const other = files.find(f => !/\.csv$/i.test(f.name));
    if (other && files.length > 1) return say('Add sources and spreadsheets one at a time.');
    if (other) return addFileDialog(other);
  }
  if (files.some(f => f.size > 400000))
    return say('That file is too large. The limit is 400 kB.');
  importFiles(await Promise.all(files.slice(0, 4).map(async f => ({name: f.name, text: await f.text()}))));
}

function say(text) {
  view.querySelector('#import-result').innerHTML = `<div class="check warn">${esc(text)}</div>`;
}

const cleanName = name => name.toLowerCase().replace(/(\.audit)?\.(py|json)$/, '')
  .replace(/[^a-z0-9_-]+/g, '_').replace(/^_+|_+$/g, '') || 'script';

// A name that does not cover a different script.
function freeName(base, code) {
  const ids = JSON.parse(site.all_ids());
  const plain = text => text.replace(/\r\n/g, '\n').trimEnd();
  const taken = name => {
    if (!ids.includes(`rde/${name}`)) return false;
    const there = JSON.parse(site.download(`rde/${name}`))[0]?.[1];
    return there === undefined || plain(there) !== plain(code);
  };
  let name = base;
  for (let n = 2; taken(name); n++) name = `${base}_${n}`;
  return name;
}

// The second file of a script is a template (.json), or a CSV file of numbers that
// starts with name,value. A CSV file of data is neither one.
const secondFile = f => f.name.endsWith('.json') ||
  (f.name.endsWith('.csv') && /^\s*"?name"?\s*,\s*"?value/i.test(f.text.replace(/^\uFEFF/, '')));
const notUsed = names => `showwork did not use ${names}. A CSV file of numbers ` +
  'starts with the line name,value,unit,source.';

const plainCode = text => text.replace(/\r\n/g, '\n').trimEnd();

// The page that already holds this script: the same file name, or the same title.
function samePage(code) {
  const stem = name => name.replace(/_\d+$/, '');
  const title = /\bSheet\(\s*(["'])(.*?)\1/.exec(code.text)?.[2];
  const pages = JSON.parse(site.library()).filter(([id, name, kind]) => kind !== 'practice' &&
    (stem(id.split('/').pop()) === stem(cleanName(code.name)) || name === title));
  const same = ([id]) => plainCode(JSON.parse(site.download(id))[0]?.[1] || '') === plainCode(code.text);
  const exact = pages.find(same);
  const page = exact || pages.find(([id]) => id.startsWith('rde/')) || pages[0];
  return page && {id: page[0], title: page[1], exact: !!exact};
}

// A person decides between a new version and a second page.
function askSecond(there, files) {
  const into = view.querySelector('#import-result');
  into.innerHTML = `<div class="check warn"><b>You already have this page: ${esc(there.title)}.</b>` +
    `<p class="cite">scripts/${esc(there.id)}.py</p><div class="acts">` +
    '<button class="primary" data-version>Make this a new version of it</button>' +
    '<button class="small" data-second>Make a second page</button></div></div>';
  into.querySelector('[data-version]').onclick = () => uploadDialog(there.id,
    files.map(f => ({name: f.name, size: f.text.length, text: async () => f.text})));
  into.querySelector('[data-second]').onclick = () => importFiles(files, true);
}

// files: [{name, text}]. second: the person wants a second page.
async function importFiles(files, second = false) {
  const into = view.querySelector('#import-result');
  const code = files.find(f => f.name.endsWith('.py'));
  const template = files.find(secondFile);
  const others = files.filter(f => f.name.endsWith('.csv') && !secondFile(f)).map(f => f.name);
  if (!code)
    return say(template ? 'Pick the old script (.py) too. Select both files at one time.'
      : 'Pick a Python file (.py).');
  if (!template && !/^[ \t]*(from|import)[ \t]+showwork\b/m.test(code.text))
    return notReady(code);
  // An exact copy of a practice script stays practice. It is never shared.
  const practice = practiceId(code, template);
  const there = !practice && !second && samePage(code);
  if (there && !there.exact) return askSecond(there, files);
  const id = practice || (there ? there.id : `rde/${freeName(cleanName(code.name), code.text)}`);
  into.innerHTML = '<p class="cite">Reading the file…</p>';
  await loadPackages(code.text);
  let added = null;  // the record that holds the new script
  try {
    if (!practice && !JSON.parse(site.all_ids()).includes(id)) {
      added = JSON.parse(site.new_record('upload', id, JSON.stringify(
        {code: code.text, template: template?.text || '', name: myName()})));
      writeFile(added.path, added.content);
    }
    site.scan(id);
  } catch (err) {
    if (added) removeFile(added.path);
    const last = String(err.message || err).trim().split('\n').pop();
    const missing = /No module named '([\w.]+)'/.exec(last);
    if (missing) {
      const rows = /these rows: (.*)/.exec(last);
      return needsCsv(code, missing[1].split('.')[0], rows?.[1].trim() || '');
    }
    into.innerHTML = `<div class="check fail"><b>showwork could not read ${esc(code.name)}.</b>` +
      `<pre class="code">${esc(String(err.message || err).trim().split('\n').slice(-4).join('\n'))}</pre>` +
      '<p>The <a href="#/ai">AI guide</a> has a checker that lists each problem.</p></div>';
    return;
  }
  if (added) keep(added.path, added.content);
  if (id === PRACTICE_SCRIPT) { store.write(IMPORTED, true); tour.did('import:drop'); }
  showScan(id, into);
  if (others.length)
    into.insertAdjacentHTML('afterbegin', `<p class="note">${esc(notUsed(others.join(', ')))}</p>`);
}

// The browser cannot run a module of the script. The person runs the script on
// their computer, and imports a CSV file of its numbers. An AI can help.
function needsCsv(code, module, rows) {
  const into = view.querySelector('#import-result');
  const stem = code.name.replace(/\.py$/, '');
  const prompt = `My script ${code.name} uses ${module}, which my browser cannot run.\n` +
    `Help me make ${stem}.csv from a run on my own computer. Change no math.\n\n` +
    'Format: a header line "name,value,unit,source", then one line for each row below.\n' +
    '- name: exactly as below, without the [unit].\n' +
    '- value: the number from the run. A "table title | column" row has its values with ";" between them.\n' +
    '- unit: the unit in [ ] below. Leave it empty for a table column.\n' +
    '- source: what computed it, with its version, input files, and date.\n' +
    'If the run uses a different starting value, add a row for it: symbol, value, unit.\n' +
    'Give me code that writes the file when I run it. Do not invent a number.\n\n' +
    `Rows:\n${rows.split('; ').join('\n') || '(each sheet.from_code() value and each table)'}\n\n` +
    `With the showwork folder, this also writes the file: python3 run.py --csv ${code.name}\n` +
    `\n----- THE SCRIPT: ${code.name} -----\n${code.text}`;
  into.innerHTML = `<div class="check warn"><b>Your browser cannot run ${esc(module)}.</b>` +
    '<p>Run the script on your computer, and import its numbers as a CSV file.</p><ol>' +
    '<li><button class="small" data-copy>Copy the prompt for an AI</button></li>' +
    `<li>Make <b>${esc(stem)}.csv</b> with it.</li>` +
    `<li>Drop <b>${esc(code.name)}</b> and <b>${esc(stem)}.csv</b> in the box above, together.</li></ol></div>`;
  const button = into.querySelector('[data-copy]');
  button.onclick = () => {
    const shown = () => tell('Copy this text', prompt);
    if (!navigator.clipboard) return shown();
    navigator.clipboard.writeText(prompt).then(() => { button.textContent = 'Copied ✓'; }, shown);
  };
}

// A script that does not use showwork, and has no template.
function notReady(code) {
  const into = view.querySelector('#import-result');
  into.innerHTML = `<div class="check warn"><b>${esc(code.name)} does not use showwork yet.</b>` +
    '<p><b>Keep your code as it is.</b> An AI writes a template that goes beside it.</p><ol>' +
    '<li><button class="small" data-prompt="template">Copy the instructions and your code</button></li>' +
    '<li>Paste them into an AI.</li>' +
    '<li>Paste its answer here.<textarea class="field" id="answer" rows="4" placeholder="{ &quot;showwork_template&quot;: 1, … }"></textarea>' +
    '<button class="small" data-use>Use this answer</button></li></ol>' +
    '<p><b>Or let the AI rewrite your code</b> to use showwork. ' +
    '<button class="small" data-prompt="convert">Copy those instructions</button></p></div>';
  for (const button of into.querySelectorAll('[data-prompt]'))
    button.onclick = () => copyPrompt(button, button.dataset.prompt, code);
  into.querySelector('[data-use]').onclick = () => {
    // An AI often puts words around the answer. Take only the object.
    const answer = into.querySelector('#answer').value;
    const text = answer.slice(answer.indexOf('{'), answer.lastIndexOf('}') + 1);
    try {
      JSON.parse(text);
    } catch {
      return tell('That is not the template', 'Paste the whole answer, from the first { to the last }.');
    }
    importFiles([code, {name: 'answer.audit.json', text}]);
  };
}

// ---------------------------------------------------------------- sources and spreadsheets

let pendingSheet = null;      // a spreadsheet to turn into a script, from its source page
const freshFiles = new Map();  // name -> File: added now, before the website has it

// Add a file to the Sources tab. file: what the person dropped, or null.
async function addFileDialog(file = null, sheet = /\.xlsx$/i.test(file?.name || '')) {
  const index = await fetch('sources/index.json').then(r => r.json()).catch(() => ({}));
  const taken = {...index};
  for (const u of JSON.parse(site.uploaded_sources())) taken[u.file] = u;
  const rules = JSON.parse(site.upload_rules());
  const types = sheet ? ['xlsx'] : rules.types;
  ask(sheet ? 'Add a spreadsheet' : 'Add a source',
    `<label>The file (${types.join(', ')}, up to ${rules.mb} MB)<input type="file" name="upload" required ` +
    `accept="${types.map(t => '.' + t).join(',')}"></label>` +
    '<label>What to call it<input name="src" autocomplete="off"></label>' +
    (sheet ? '<label>Link to the Google Sheet (optional)<input name="link" autocomplete="off" ' +
      'placeholder="https://docs.google.com/spreadsheets/…"></label>' +
      '<p class="cite">The link opens only for people that the sheet is shared with.</p>' : '') +
    nameBox() + '<p class="cite">The repository is public, so everyone can read the file and the link. ' +
    (gitHubKey() ? '' : '<b>Adding a file needs the GitHub key of the <a href="#/share">Share</a> page.</b>') + '</p>',
    'Add it', f => {
      const button = dialog.querySelector('button.primary');
      const error = dialog.querySelector('.err');
      if (sheet && !/\.xlsx$/i.test(f.upload.name)) throw new Error('Pick the .xlsx file.');
      remember(f.name);
      error.textContent = '';
      button.disabled = true;
      button.textContent = 'Adding…';
      uploadSource(f.upload, f, rules, taken).then(name => {
        freshFiles.set(name, f.upload);
        if (sheet && pageName() === 'import') sheetToScript(name);
      }).catch(err => {
        error.textContent = why(err);
        button.disabled = false;
        button.textContent = 'Add it';
      });
    }, false);
  if (file) {
    const box = new DataTransfer();
    box.items.add(file);
    dialog.querySelector('[name=upload]').files = box.files;
  }
}

const savedSheets = () => JSON.parse(site.uploaded_sources()).filter(u => /\.xlsx$/i.test(u.file));

function listSheets() {
  const list = view.querySelector('#sheets');
  list.innerHTML = savedSheets().map(u =>
    `<li><div><b>${esc(u.title)}</b><span class="cite">${esc(u.file)} · added by ${esc(u.name)} on ${esc(u.date)}</span></div>` +
    '<span class="acts">' +
    (u.link ? `<a class="button small" href="${esc(u.link)}" target="_blank" rel="noopener">Google Sheet</a>` : '') +
    `<a class="button small" href="#/source/${encodeURIComponent(u.file)}">View</a>` +
    `<a class="button small" href="sources/${encodeURIComponent(u.file)}" download="${esc(u.file)}">Download</a>` +
    `<button class="small" data-to-script="${esc(u.file)}">Turn it into a script</button></span></li>`).join('');
  for (const button of list.querySelectorAll('[data-to-script]'))
    button.onclick = () => sheetToScript(button.dataset.toScript);
}

const MOST_CELLS = 4000;  // lines of a spreadsheet in the prompt

// The prompt that turns a spreadsheet into a script, with each cell in it.
function sheetPrompt(name, about, cells) {
  const lines = cells.trimEnd().split('\n');
  const py = v => JSON.stringify(v || '');
  return prompts.sheet + prompts.convert.replace(/\s*MY CODE\s*$/, '') +
    '\n\nTHE SOURCE OF THIS SCRIPT (use it as it is)\n' +
    `SHEET = Source(${py(about?.title || name)}, ${py(`Team spreadsheet ${name}, added by ${about?.name || 'the team'} on ${about?.date || 'an unknown date'}.`)},\n` +
    `               file=${py('sources/' + name)}${about?.link ? `, url=${py(about.link)}` : ''})\n` +
    `\n----- THE SPREADSHEET: ${name} -----\n` + lines.slice(0, MOST_CELLS).join('\n') +
    (lines.length > MOST_CELLS ? `\n(${lines.length - MOST_CELLS} more lines are not here. ` +
      'Tell me that the text is not complete, and ask me for the part that you need.)' : '') + '\n';
}

async function sheetToScript(name) {
  listSheets();
  const into = view.querySelector('#sheet-result');
  into.innerHTML = '<p class="cite">Reading the spreadsheet…</p>';
  rampInto(into, {top: true});
  let cells;
  try {
    let file = freshFiles.get(name);
    if (!file) {
      const answer = await fetch(`sources/${encodeURIComponent(name)}`);
      if (!answer.ok) throw new Error('The website does not have this file yet. Try again in some minutes.');
      file = await answer.blob();
    }
    const {base64} = await import('./source.js');
    cells = site.workbook_text(await base64(file));
    await loadPrompts();
  } catch (err) {
    into.innerHTML = `<div class="check fail">${esc(why(err))}</div>`;
    return;
  }
  const about = savedSheets().find(u => u.file === name);
  const text = sheetPrompt(name, about, cells);
  const count = cells.split('\n').filter(l => /![A-Z]+\d+: /.test(l)).length;
  const formulas = cells.split('\n').filter(l => /![A-Z]+\d+: (=|\(the formula)/.test(l)).length;
  into.innerHTML = `<div class="check warn"><b>Turn ${esc(about?.title || name)} into a script</b>` +
    `<p>showwork read ${count} cells, and ${formulas} of them are formulas.</p><ol>` +
    '<li><button class="small" data-copy>Copy the prompt and the cells</button></li>' +
    '<li>Paste it into an AI. Answer its questions about units.</li>' +
    '<li>Paste the script here.<textarea class="field" rows="6" spellcheck="false" ' +
    'placeholder="from showwork import Equation, Sheet, Source …"></textarea>' +
    '<button class="small" data-use>Import this script</button></li></ol>' +
    '<p class="cite">Then compare the page with the sheet. The script has a check for each result.</p>' +
    '<details class="inner"><summary>Read the prompt</summary><pre class="code wrap"></pre></details></div>';
  into.querySelector('pre').textContent = text;
  const copy = into.querySelector('[data-copy]');
  copy.onclick = () => {
    const shown = () => { into.querySelector('details').open = true; };
    if (!navigator.clipboard) return shown();
    navigator.clipboard.writeText(text).then(() => { copy.textContent = 'Copied ✓'; }, shown);
  };
  into.querySelector('[data-use]').onclick = () => {
    // An AI often puts words around the script. Take only the code block.
    const answer = into.querySelector('textarea').value;
    const code = /```(?:python|py)?[ \t]*\n([\s\S]*?)```/.exec(answer)?.[1] ?? answer;
    if (!code.trim()) return tell('Nothing to import', 'Paste the script of the AI first.');
    importFiles([{name: `${cleanName(name.replace(/\.xlsx$/i, ''))}.py`, text: code}]);
    rampInto(view.querySelector('#import-result'), {top: true});
  };
}

// ---------------------------------------------------------------- the scan

const FOUND = {input: 'Starting value', step: 'Equation', code: 'From the code',
  check: 'Check', figure: 'Figure', answer: 'Answer'};

// Read the code from top to bottom and show each thing as showwork finds it.
function showScan(id, into) {
  let s;
  try {
    s = JSON.parse(site.scan(id));
  } catch (err) {
    into.innerHTML = `<div class="check fail">${esc(why(err))}</div>`;
    return;
  }
  const lines = s.code.replace(/\n$/, '').split('\n');
  into.innerHTML = `<div class="scan"><div class="scan-head"><b>Scanning ${esc(s.file)}</b>` +
    '<span class="cite scan-count"></span><button class="small" data-skip>Skip</button></div>' +
    '<div class="scan-body"><pre class="scan-code">' +
    lines.map((t, i) => `<span><i>${i + 1}</i>${esc(t) || ' '}</span>`).join('') +
    '</pre><ol class="scan-found"></ol></div><div class="scan-done" hidden></div></div>';
  const box = into.querySelector('.scan');
  const code = box.querySelector('.scan-code');
  const list = box.querySelector('.scan-found');
  let line = 0, next = 0, timer = 0;

  const show = f => {
    const item = document.createElement('li');
    item.className = `k-${f.what}`;
    item.innerHTML = `<small>${FOUND[f.what]}${f.line ? ` · line ${f.line}` : ''}</small>${esc(f.words)}`;
    list.append(item);
    list.scrollTop = list.scrollHeight;
    code.children[f.line - 1]?.classList.add('hit', `k-${f.what}`);
    box.querySelector('.scan-count').textContent = `${list.childElementCount} found`;
  };
  const finish = () => {
    clearInterval(timer);
    while (next < s.found.length) show(s.found[next++]);
    code.querySelector('.reading')?.classList.remove('reading');
    box.querySelector('.scan-head b').textContent = `Scanned ${s.file}`;
    box.querySelector('[data-skip]')?.remove();
    const mine = waiting(id);
    const done = box.querySelector('.scan-done');
    done.hidden = false;
    done.innerHTML = `<p><b>Found:</b> ${esc(s.summary)}</p><div class="acts">` +
      `<a class="button primary" href="${id === PRACTICE_SCRIPT ? '#/tutorial' : `#/s/${esc(id)}`}">Open the page</a>` +
      (mine ? '<a class="button" href="#/share">Share it with the team</a>' : '') + '</div>' +
      (id.startsWith('tutorial/')
        ? '<p class="cite">This was practice. Your own script would now wait on this computer. ' +
          'It would go to your team when you click <b>Share</b>.</p>' : '');
    // On the Tutorial page, the link goes where the reader already is.
    const open = done.querySelector('a.primary');
    // In the tutorial, the guide stays on its step until the reader clicks Next.
    open.onclick = e => {
      if (id === PRACTICE_SCRIPT && tour.step().key === 'import') {
        e.preventDefault();
        tour.openPage();
      } else if (location.hash === open.getAttribute('href')) route();
    };
  };

  // The clock sets the pace, so a slow or hidden tab still ends on time.
  const takes = Math.min(7000, 1500 + lines.length * 35);  // milliseconds
  const began = performance.now();
  timer = setInterval(() => {
    if (!box.isConnected) return clearInterval(timer);
    const reach = Math.min(lines.length,
      Math.ceil((performance.now() - began) / takes * lines.length));
    while (line < reach) {
      line++;
      while (next < s.found.length && s.found[next].line && s.found[next].line <= line)
        show(s.found[next++]);
    }
    if (!line) return;
    code.querySelector('.reading')?.classList.remove('reading');
    const row = code.children[line - 1];
    row.classList.add('reading');
    code.scrollTop = row.offsetTop - code.clientHeight / 2;
    if (line >= lines.length) finish();
  }, 55);
  box.querySelector('[data-skip]').onclick = finish;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) finish();
  rampInto(into, {top: true});
}
