// The CAD table: mark each value as a dimension or not. The choice stays on this computer.
const CAD_KEY = 'showwork-cad';

function drawCad(root) {
  const marks = store.read(CAD_KEY, {});
  const rows = [...root.querySelectorAll('tr[data-cad]')];
  const only = root.querySelector('[data-cad-only]');
  const count = root.querySelector('[data-cad-count]');
  const marked = row => row.querySelector('input').checked;

  const refresh = () => {
    for (const row of rows) row.hidden = only.checked && !marked(row);
    for (const group of root.querySelectorAll('tbody')) {  // a script with no shown row hides
      group.hidden = ![...group.querySelectorAll('tr[data-cad]')].some(r => !r.hidden);
    }
    count.textContent = `${rows.filter(marked).length} of ${rows.length} values are dimensions`;
  };
  for (const row of rows) {
    const key = row.dataset.cad;
    row.querySelector('input').checked = key in marks ? marks[key] : row.dataset.default === '1';
  }
  root.addEventListener('change', e => {
    const row = e.target.closest('tr[data-cad]');
    if (row) {
      marks[row.dataset.cad] = e.target.checked;
      store.write(CAD_KEY, marks);
    }
    if (row || e.target === only) refresh();
  });

  // One line for each marked value, for a spreadsheet or a CAD parameter table.
  const lines = () => rows.filter(marked).map(row => {
    const cells = row.querySelectorAll('td');
    const mm = cells[3].dataset.mm, inch = cells[4].textContent;
    const script = row.closest('tbody').querySelector('.cad-script a').textContent;
    return [script, cells[1].textContent, row.dataset.cad.split(':')[1],
      mm ?? cells[3].dataset.plain, mm ? inch : '', mm ? 'mm' : ''];
  });
  const head = ['Script', 'Name', 'Symbol', 'Value', 'Inches', 'Unit'];
  root.querySelector('[data-cad-copy]').onclick = async e => {
    await navigator.clipboard.writeText([head, ...lines()].map(l => l.join('\t')).join('\n'));
    e.target.textContent = 'Copied';
    setTimeout(() => { e.target.textContent = 'Copy for CAD'; }, 1500);
  };
  root.querySelector('[data-cad-csv]').onclick = () => {
    const quote = s => `"${String(s).replace(/"/g, '""')}"`;
    saveAsFile('cad-dimensions.csv', [head, ...lines()].map(l => l.map(quote).join(',')).join('\n'), 'text/csv');
  };
  refresh();
}
