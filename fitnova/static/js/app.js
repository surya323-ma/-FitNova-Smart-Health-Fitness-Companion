const csrf = document.querySelector('meta[name=csrf]')?.content;

// theme
const setTheme = (t) => { document.documentElement.dataset.theme = t; };
document.getElementById('themeBtn')?.addEventListener('click', async () => {
  const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(t);
  localStorage.setItem('theme', t);
  fetch('/profile/theme', {method: 'POST', headers: {'X-CSRF-Token': csrf, 'Content-Type': 'application/x-www-form-urlencoded'}, body: 'theme=' + t}).catch(() => {});
});

// mobile menu
const sb = document.querySelector('.sidebar'), ov = document.querySelector('.overlay');
const toggle = () => { sb.classList.toggle('open'); ov.classList.toggle('show'); };
document.getElementById('menuBtn')?.addEventListener('click', toggle);
ov?.addEventListener('click', toggle);

// auto-hide flashes
setTimeout(() => document.querySelectorAll('.flash').forEach(f => { f.style.transition = '.5s'; f.style.opacity = 0; setTimeout(() => f.remove(), 500); }), 5000);

// confirm dangerous forms
document.querySelectorAll('form[data-confirm]').forEach(f => f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

// charts
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
function mkChart(id, type, labels, datasets, extra = {}) {
  const el = document.getElementById(id);
  if (!el || typeof Chart === 'undefined') return;
  Chart.defaults.color = css('--muted');
  return new Chart(el, {type, data: {labels, datasets}, options: Object.assign({responsive: true, maintainAspectRatio: false,
    plugins: {legend: {display: datasets.length > 1}}, scales: {y: {beginAtZero: true, grid: {color: css('--border')}}, x: {grid: {display: false}}}}, extra)});
}
async function loadDashboardCharts() {
  const d = await (await fetch('/api/dashboard')).json();
  mkChart('actChart', 'bar', d.days, [{label: 'Minutes', data: d.minutes, backgroundColor: '#10b981', borderRadius: 8}]);
  mkChart('calChart', 'line', d.days, [
    {label: 'Eaten (kcal)', data: d.eaten, borderColor: '#f59e0b', tension: .35},
    {label: 'Burned (kcal)', data: d.burned, borderColor: '#6366f1', tension: .35}]);
}
async function loadProgressCharts() {
  const d = await (await fetch('/api/progress')).json();
  const ds = [{label: 'Weight (kg)', data: d.weights.values, borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,.15)', fill: true, tension: .3}];
  if (d.target) ds.push({label: 'Target', data: d.weights.values.map(() => d.target), borderColor: '#ef4444', borderDash: [6, 6], pointRadius: 0});
  mkChart('weightChart', 'line', d.weights.labels, ds, {scales: {y: {grid: {color: css('--border')}}, x: {grid: {display: false}}}});
  mkChart('actChart2', 'bar', d.activity.labels, [{label: 'Minutes', data: d.activity.values, backgroundColor: '#6366f1', borderRadius: 8}]);
}
if (document.getElementById('actChart')) loadDashboardCharts();
if (document.getElementById('weightChart')) loadProgressCharts();

// ---- equipment select all / none
document.querySelectorAll('[data-eq]').forEach(b => b.addEventListener('click', () => {
  const on = b.dataset.eq === 'all';
  document.querySelectorAll('.equip input[type=checkbox]').forEach(c => { c.checked = on; });
}));

// ---- rest timer
(function () {
  const face = document.getElementById('tFace'); if (!face) return;
  let total = 60, left = 60, timer = null;
  const fmt = s => String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
  const draw = () => { face.textContent = fmt(left); face.classList.toggle('done', left === 0); };
  const beep = () => { try { const a = new (window.AudioContext || window.webkitAudioContext)(), o = a.createOscillator(); o.connect(a.destination); o.frequency.value = 880; o.start(); setTimeout(() => o.stop(), 400); navigator.vibrate && navigator.vibrate(300); } catch (e) {} };
  document.querySelectorAll('[data-rest]').forEach(b => b.addEventListener('click', () => { total = left = +b.dataset.rest; clearInterval(timer); timer = null; draw(); }));
  document.getElementById('tReset').addEventListener('click', () => { clearInterval(timer); timer = null; left = total; draw(); document.getElementById('tStart').textContent = 'Start'; });
  document.getElementById('tStart').addEventListener('click', e => {
    if (timer) { clearInterval(timer); timer = null; e.target.textContent = 'Resume'; return; }
    if (left === 0) left = total;
    e.target.textContent = 'Pause';
    timer = setInterval(() => { left--; draw(); if (left <= 0) { clearInterval(timer); timer = null; e.target.textContent = 'Start'; beep(); } }, 1000);
  });
  draw();
})();

// ---- animated counters + scroll reveal
document.querySelectorAll('[data-count]').forEach(el => {
  const to = +el.dataset.count; if (!to) return; let n = 0; const step = Math.max(1, Math.ceil(to / 30));
  const t = setInterval(() => { n = Math.min(to, n + step); el.textContent = n; if (n >= to) clearInterval(t); }, 30);
});
if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), {threshold: .12});
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));
} else document.querySelectorAll('.reveal').forEach(el => el.classList.add('in'));

// ---- equipment card highlight fallback (browsers without :has)
document.querySelectorAll('.equip input[type=checkbox]').forEach(c => c.addEventListener('change', () => c.closest('.equip').classList.toggle('on', c.checked)));
