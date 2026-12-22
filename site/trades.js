// The Trades page: show or hide sources, and the form that makes or edits a trade.
// The form is plain DOM. A row has a label and one cell for each option. A cell
// holds a value of a script, or a value that a person types.

const SOURCES_KEY = 'showwork-trade-sources';

// Search: a trade stays when its title, options, rows and sources hold each word.
let tradeQuery = '';
function searchTrades(root) {
  const count = root.querySelector('[data-tcount]');
  if (!count) return;
  const words = tradeQuery.toLowerCase().split(/\s+/).filter(Boolean);
  let shown = 0;
  for (const group of root.querySelectorAll('.tradegroup')) {
    let some = false;
    for (const card of group.querySelectorAll('.trade')) {
      const text = [...card.querySelectorAll('h3, :scope > .cite, .winner, table')]
        .map(e => e.textContent).join(' ').toLowerCase();
      card.hidden = !words.every(w => text.includes(w));
      if (!card.hidden) { some = true; shown++; }
    }
    group.hidden = !some;
  }
  count.textContent = !words.length ? '' : shown ? `${shown} found` : 'No trade matches.';
}
addEventListener('input', e => {
  if (!e.target.matches('[data-tsearch]')) return;
  tradeQuery = e.target.value;
  searchTrades(e.target.closest('.trades'));
});

function drawTrades(root) {
  const find = root.querySelector('[data-tsearch]');
  if (find) { find.value = tradeQuery; searchTrades(root); }
  const box = root.querySelector('[data-trade-sources]');
  if (!box) return;
  let on = true;
  try { on = localStorage.getItem(SOURCES_KEY) !== '0'; } catch { /* private window */ }
  const apply = () => root.querySelector('.trades').classList.toggle('no-sources', !box.checked);
  box.checked = on;
  apply();
  box.onchange = () => {
    apply();
    try { localStorage.setItem(SOURCES_KEY, box.checked ? '1' : '0'); } catch { /* private window */ }
  };
}

function tradeCellHtml(index, option) {
  return `<fieldset class="tcell" data-cell="${index}"><legend>${esc(option)}</legend>` +
    '<select data-mode><option value="script">A value from a script</option>' +
    '<option value="typed">A value that I type</option></select>' +
    '<div data-script-part><select data-script><option value="">Pick a script…</option></select>' +
    '<select data-symbol><option value="">Pick a value…</option></select></div>' +
    '<div data-typed-part hidden><input data-text placeholder="Value, with units" autocomplete="off">' +
    '<input data-source placeholder="Source (paper, datasheet, person)" autocomplete="off">' +
    '<input data-url placeholder="Link to the source (optional)" autocomplete="off"></div></fieldset>';
}

function tradeRowHtml(options) {
  return '<div class="trow"><label>Row name<input data-label autocomplete="off" ' +
    'placeholder="Leave empty to use the name of a script value"></label>' +
    options.map((o, i) => tradeCellHtml(i, o)).join('') +
    '<label class="tdecide"><input type="checkbox" data-decided> This row decided the trade</label>' +
    '<button type="button" class="small" data-drop-row>Remove this row</button></div>';
}

function tradeSetCell(cell, choices, data) {
  const scripts = cell.querySelector('[data-script]');
  const symbols = cell.querySelector('[data-symbol]');
  const mode = cell.querySelector('[data-mode]');
  scripts.innerHTML = '<option value="">Pick a script…</option>' + choices.map(([id, title]) =>
    `<option value="${esc(id)}">${esc(title)}</option>`).join('');
  const fill = () => {
    const found = choices.find(c => c[0] === scripts.value);
    symbols.innerHTML = '<option value="">Pick a value…</option>' + (found ? found[2] : []).map(
      ([symbol, label, text]) =>
        `<option value="${esc(symbol)}">${esc(label)} = ${esc(text)}</option>`).join('');
  };
  const show = () => {
    cell.querySelector('[data-script-part]').hidden = mode.value !== 'script';
    cell.querySelector('[data-typed-part]').hidden = mode.value !== 'typed';
  };
  scripts.onchange = fill;
  mode.onchange = show;
  if (data?.ref) {
    const [script, symbol] = [data.ref.split(':')[0], data.ref.split(':').slice(1).join(':')];
    scripts.value = script;
    fill();
    // A saved value must always show again, even if the list no longer has it.
    if (![...symbols.options].some(o => o.value === symbol)) {
      symbols.insertAdjacentHTML('beforeend',
        `<option value="${esc(symbol)}">${esc(symbol)} (saved earlier)</option>`);
    }
    symbols.value = symbol;
  } else if (data) {
    mode.value = 'typed';
    cell.querySelector('[data-text]').value = data.text || '';
    cell.querySelector('[data-source]').value = data.source || '';
    cell.querySelector('[data-url]').value = data.url || '';
  }
  show();
}

function tradeRead(form) {
  const all = [...form.querySelectorAll('[data-option]')].map(i => i.value.trim());
  let count = all.length;  // the third and fourth options are optional
  while (count > 2 && !all[count - 1]) count -= 1;
  const names = all.slice(0, count);
  const blank = row => !row.querySelector('[data-label]').value.trim() &&
    [...row.querySelectorAll('.tcell')].every(cell => cell.querySelector('[data-mode]').value === 'script'
      ? !cell.querySelector('[data-symbol]').value
      : !cell.querySelector('[data-text]').value.trim());
  const rows = [...form.querySelectorAll('.trow')].filter(row => !blank(row)).map(row => ({
    label: row.querySelector('[data-label]').value.trim(),
    decided: row.querySelector('[data-decided]').checked,
    cells: [...row.querySelectorAll('.tcell')].slice(0, names.length).map(cell => {
      if (cell.querySelector('[data-mode]').value === 'script') {
        const script = cell.querySelector('[data-script]').value;
        const symbol = cell.querySelector('[data-symbol]').value;
        if (!script || !symbol) throw new Error('Pick a script and a value, or switch to a typed value.');
        return {ref: `${script}:${symbol}`};
      }
      return {text: cell.querySelector('[data-text]').value,
        source: cell.querySelector('[data-source]').value,
        url: cell.querySelector('[data-url]').value};
    }),
  }));
  return {title: form.querySelector('[data-title]').value, options: names, rows,
    winner: form.querySelector('[data-winner]').value,
    why: form.querySelector('[data-why]').value};
}

function tradeDialog(old) {
  const choices = JSON.parse(site.trade_choices());
  const options = old?.options || ['', '', '', ''];
  ask(old ? 'Edit this trade' : 'New trade',
    '<label>Title<input data-title autocomplete="off" placeholder="Fuel, injector, material…"></label>' +
    '<div class="topts"><label>Option 1<input data-option autocomplete="off" placeholder="IPA"></label>' +
    '<label>Option 2<input data-option autocomplete="off" placeholder="Ethanol"></label>' +
    '<label>Option 3 (optional)<input data-option autocomplete="off" placeholder="Methanol"></label>' +
    '<label>Option 4 (optional)<input data-option autocomplete="off"></label></div>' +
    '<div class="topts"><label>Winner<select data-winner><option value="">Not decided yet</option>' +
    '<option value="0"></option><option value="1"></option><option value="2"></option><option value="3"></option></select></label>' +
    '<label>Why it won (optional)<input data-why autocomplete="off" ' +
    'placeholder="The key number, in words"></label></div>' +
    '<div data-rows></div>' +
    '<button type="button" data-add-row>Add a row</button>' + nameBox(),
    old ? 'Save the trade' : 'Add the trade',
    () => {
      const form = dialog.querySelector('form');
      const fields = tradeRead(form);
      const name = form.querySelector('[name=name]').value.trim();
      remember(name);
      send(site.new_record('trade', '', JSON.stringify({...fields, name, trade: old?.key || ''})));
    }, false);
  dialog.classList.add('wide');
  dialog.addEventListener('close', () => dialog.classList.remove('wide'), {once: true});
  const form = dialog.querySelector('form');
  const rows = form.querySelector('[data-rows]');
  const names = () => [...form.querySelectorAll('[data-option]')].map(i => i.value.trim() || 'this option');
  const add = data => {
    rows.insertAdjacentHTML('beforeend', tradeRowHtml(names()));
    const row = rows.lastElementChild;
    row.querySelector('[data-label]').value = data?.label || '';
    row.querySelector('[data-decided]').checked = !!data?.decided;
    row.querySelectorAll('.tcell').forEach((cell, i) => tradeSetCell(cell, choices, data?.cells[i]));
  };
  form.querySelector('[data-title]').value = old?.title || '';
  form.querySelectorAll('[data-option]').forEach((input, i) => { input.value = options[i] || ''; });
  const pick = form.querySelector('[data-winner]');
  const nameWinner = () => [...form.querySelectorAll('[data-option]')].forEach((input, i) => {
    pick.options[i + 1].textContent = input.value.trim() || `Option ${i + 1}`;
  });
  nameWinner();
  pick.value = old?.winner == null ? '' : String(old.winner);
  form.querySelector('[data-why]').value = old?.why || '';
  form.querySelectorAll('[data-option]').forEach((input, i) => {
    input.oninput = () => {
      nameWinner();
      rows.querySelectorAll('.tcell').forEach(cell => {
        if (Number(cell.dataset.cell) === i) cell.querySelector('legend').textContent = input.value.trim() || 'this option';
      });
    };
  });
  for (const row of old?.rows || [{}]) add(row.cells ? row : undefined);
  form.querySelector('[data-add-row]').onclick = () => add();
  form.addEventListener('click', e => {
    const box = e.target.closest('[data-decided]');
    if (box && box.checked) rows.querySelectorAll('[data-decided]').forEach(o => { if (o !== box) o.checked = false; });
    const drop = e.target.closest('[data-drop-row]');
    if (drop && rows.children.length > 1) drop.closest('.trow').remove();
  });
}
