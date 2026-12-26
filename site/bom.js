// The Bill of materials page: what a person opens or hides, and the CSV file.
'use strict';

const bomOpen = new Set();  // the ids that the reader opened
let bomHide = false;        // hide the decided parts

function showBom() {
  view.innerHTML = site.bom();
  const root = view.querySelector('.bom');
  const boxes = [...root.querySelectorAll('details')];
  const hide = root.querySelector('[data-bom-hide]');
  const all = root.querySelector('[data-bom-all]');

  const label = () => { all.textContent = boxes.every(d => d.open) ? 'Close all' : 'Open all'; };
  const filter = () => {
    for (const row of root.querySelectorAll('.bom-row')) row.hidden = bomHide && !row.classList.contains('todo');
    for (const group of root.querySelectorAll('.bom-group'))
      group.hidden = ![...group.querySelectorAll('.bom-row')].some(row => !row.hidden);
  };
  for (const box of boxes) {
    box.open = bomOpen.has(box.id);  // new work from the team draws the page again
    box.addEventListener('toggle', () => {
      if (box.open) bomOpen.add(box.id);
      else bomOpen.delete(box.id);
      label();
    });
  }
  hide.checked = bomHide;
  hide.onchange = () => { bomHide = hide.checked; filter(); };
  all.onclick = () => {
    const open = !boxes.every(d => d.open);
    for (const box of boxes) box.open = open;
  };
  root.querySelector('[data-bom-csv]').onclick = () => saveAsFile('rde-bom.csv', site.bom_csv(), 'text/csv');
  root.addEventListener('click', e => {  // a name in "Check before you order" opens its row
    const to = e.target.closest('[data-bom-go]');
    if (!to) return;
    const row = document.getElementById(to.dataset.bomGo);
    row.closest('.bom-group').open = true;
    row.open = true;
    rampInto(row);  // report.js: scroll with a ramp
    flash(row);
  });
  label();
  filter();
}
