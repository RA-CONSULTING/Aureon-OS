const cTabs = [...document.querySelectorAll('.cap-tablist [role="tab"]')];
const cPanels = [...document.querySelectorAll('.cap-tabs [role="tabpanel"]')];
function selectCapTab(target) {
  cTabs.forEach((t, i) => {
    const active = t === target;
    t.setAttribute('aria-selected', String(active));
    t.toggleAttribute('focusgroupstart', active);
    if (active) { cPanels[i].removeAttribute('hidden'); cPanels[i].setAttribute('tabindex', '0'); }
    else { cPanels[i].setAttribute('hidden', 'until-found'); cPanels[i].removeAttribute('tabindex'); }
  });
}
cTabs.forEach((t, i) => {
  t.addEventListener('click', () => selectCapTab(t));
  t.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { e.preventDefault(); const n = cTabs[(i + 1) % cTabs.length]; n.focus(); selectCapTab(n); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); const p = cTabs[(i - 1 + cTabs.length) % cTabs.length]; p.focus(); selectCapTab(p); }
  });
});
cPanels.forEach((p, i) => p.addEventListener('beforematch', () => selectCapTab(cTabs[i])));

const searchEl = document.getElementById('cap-search-input');
const divBtns = [...document.querySelectorAll('.cap-div-btn')];
const rows = [...document.querySelectorAll('#cap-tbody tr')];
const cards = [...document.querySelectorAll('#cap-cards article')];
const countEl = document.getElementById('cap-visible-count');
let activeDiv = 'ALL';
function applyFilter() {
  const q = (searchEl?.value || '').trim().toLowerCase();
  let shown = 0;
  rows.forEach((r, idx) => {
    const matchDiv = activeDiv === 'ALL' || r.dataset.division === activeDiv;
    const matchQ = !q || (r.dataset.search || '').includes(q);
    const vis = matchDiv && matchQ;
    r.hidden = !vis;
    if (cards[idx]) cards[idx].hidden = !vis;
    if (vis) shown += 1;
  });
  if (countEl) countEl.textContent = `Showing ${shown} of ${rows.length}`;
}
searchEl?.addEventListener('input', applyFilter);
divBtns.forEach((btn) => btn.addEventListener('click', () => {
  activeDiv = btn.dataset.div || 'ALL';
  divBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
  applyFilter();
}));

const estBoxes = [...document.querySelectorAll('.est-box')];
const teamSlider = document.getElementById('est-team');
const teamVal = document.getElementById('est-team-val');
const estTot = document.getElementById('est-total');
const estCnt = document.getElementById('est-count');
function updateEst() {
  const team = Number(teamSlider?.value || 20);
  const scale = Math.max(0.5, team / 20);
  let sum = 0;
  let cnt = 0;
  estBoxes.forEach((b) => { if (b.checked) { sum += Number(b.dataset.gbp || 0) * scale; cnt += 1; } });
  if (teamVal) teamVal.textContent = String(team);
  if (estTot) estTot.textContent = `£${Math.round(sum).toLocaleString('en-GB')} / yr`;
  if (estCnt) estCnt.textContent = String(cnt);
}
estBoxes.forEach((b) => b.addEventListener('change', updateEst));
teamSlider?.addEventListener('input', updateEst);
updateEst();
