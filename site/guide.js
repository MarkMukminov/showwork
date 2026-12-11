// The AI guide: instructions for an AI, and a checker for what it writes.
// It uses the globals of app.js and import.js.
'use strict';

const WAYS = [
  {name: 'convert', title: 'Rewrite the script',
    good: 'Best for new work. showwork traces each equation, and sweeps move every result.',
    steps: ['Copy the instructions.', 'Paste them into an AI, then paste your code under them.',
      'Check the answer below. Then import it.']},
  {name: 'template', title: 'Keep your code as it is',
    good: 'For old code that you do not want to touch. The AI writes a template that sits beside it. ' +
      'showwork runs your code and compares each number.',
    steps: ['Copy the instructions.', 'Paste them into an AI, then paste your code under them.',
      'Check your code with the answer below. Then import both.']},
];

function showGuide() {
  view.innerHTML =
    '<header><h1>AI guide</h1><p class="sub">An AI prepares your script one time. After that, ' +
    'a fixed program reads it. No AI runs on this website.</p></header>' +
    '<div class="ways">' + WAYS.map(w =>
      `<div class="way"><b>${w.title}</b><p>${w.good}</p><ol>${w.steps.map(s => `<li>${s}</li>`).join('')}</ol>` +
      `<div class="acts"><button class="primary" data-way="${w.name}">Copy the instructions</button></div>` +
      `<details class="inner" data-read="${w.name}"><summary>Read the instructions</summary><pre class="code wrap">Loading…</pre></details></div>`).join('') +
    '</div>' +
    '<h2>Check a script</h2><p>Paste the script. The checker lists what to repair, with line numbers.</p>' +
    '<label class="paste">The script (.py)<textarea class="field" id="check-code" rows="8" spellcheck="false"></textarea></label>' +
    '<label class="paste">The template, only for old code (.audit.json)<textarea class="field" id="check-template" rows="4" spellcheck="false"></textarea></label>' +
    '<div class="acts"><button class="primary" data-lint>Check it</button>' +
    '<label class="button">Pick files<input type="file" accept=".py,.json" multiple hidden id="check-files"></label></div>' +
    '<div id="lint-result"></div>' +
    '<p class="cite">An AI that can run commands uses the same checker: <code>python3 lint.py script.py</code></p>';

  loadPrompts().then(() => {
    for (const box of view.querySelectorAll('[data-read]'))
      box.querySelector('pre').textContent = prompts[box.dataset.read];
  }).catch(() => {});
  for (const button of view.querySelectorAll('[data-way]'))
    button.onclick = () => copyPrompt(button, button.dataset.way);

  // What is pasted stays, also after a reload.
  const code = view.querySelector('#check-code');
  const template = view.querySelector('#check-template');
  const saved = store.read(DRAFTS, {}).checker || {};
  code.value = saved.code || '';
  template.value = saved.template || '';
  const keepText = () => store.write(DRAFTS,
    {...store.read(DRAFTS, {}), checker: {code: code.value, template: template.value}});
  code.oninput = template.oninput = keepText;

  view.querySelector('#check-files').onchange = async e => {
    for (const file of e.target.files)
      (file.name.endsWith('.py') ? code : template).value = await file.text();
    keepText();
    runLint();
  };
  view.querySelector('[data-lint]').onclick = runLint;
}

async function runLint() {
  const code = view.querySelector('#check-code').value;
  const template = view.querySelector('#check-template').value;
  const into = view.querySelector('#lint-result');
  if (!code.trim()) {
    into.innerHTML = '<p class="err">Paste the script first.</p>';
    return;
  }
  into.innerHTML = '<p class="cite">Checking…</p>';
  await loadPackages(code);
  const answer = JSON.parse(site.lint(code, template));
  const errors = answer.found.filter(p => p.level === 'ERROR').length;
  const rows = answer.found.map(p =>
    `<li class="${p.level.toLowerCase()}"><b>${p.level}</b>${p.line ? ` line ${p.line}` : ''} · ${esc(p.message)}</li>`).join('');
  into.innerHTML = `<div class="check ${errors ? 'fail' : 'pass'}"><b>` +
    (errors ? 'Not ready. Repair the errors first.' : 'Ready to import.') + '</b></div>' +
    `<ul class="problems">${rows}</ul><div class="acts">` +
    (answer.found.length ? '<button data-send-ai>Copy these problems for the AI</button>' : '') +
    (errors ? '' : '<button class="primary" data-import-it>Import it</button>') + '</div>';
  into.querySelector('[data-send-ai]')?.addEventListener('click', e => {
    const text = 'The showwork checker found these problems. Repair them and give me the ' +
      `complete file again.\n\n${answer.text}`;
    navigator.clipboard?.writeText(text).then(
      () => { e.target.textContent = 'Copied ✓'; }, () => tell('Copy this text', text));
  });
  into.querySelector('[data-import-it]')?.addEventListener('click', () => {
    const files = [{name: 'my_script.py', text: code}];
    if (template.trim()) files.push({name: 'my_script.audit.json', text: template});
    location.hash = '#/import';
    setTimeout(() => importFiles(files), 150);
  });
}
