const $ = id => document.getElementById(id);
const root = document.documentElement;
root.dataset.theme = localStorage.getItem('theme') || 'dark';
if ($('theme')) $('theme').onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('theme', root.dataset.theme);
};
document.querySelectorAll('.eye').forEach(b => b.onclick = () => {
  const i = b.previousElementSibling; i.type = i.type === 'password' ? 'text' : 'password';
});
if ($('theme') === null) root.dataset.theme = 'dark';
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  let last = 0;
  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse' || Date.now() - last < 60) return;
    last = Date.now();
    const d = document.createElement('b'); d.className = 'spark';
    d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px';
    document.body.append(d); setTimeout(() => d.remove(), 700);
  });
}
async function ask(mode, text, lang, image) {
  const r = await fetch('/api/' + mode, {method: 'POST', headers: {'Content-Type': 'application/json',
    'X-CSRFToken': document.querySelector('[name=csrf]').content}, body: JSON.stringify({text, lang, image})});
  const d = await r.json().catch(() => ({error: 'Request failed. Reload the page.'}));
  if (!r.ok) throw new Error(d.error || 'Request failed.');
  return d.result;
}
if ($('bot')) {
  const add = t => { const p = document.createElement('p'); p.textContent = t; $('log').append(p); p.scrollIntoView(); };
  $('bot').onclick = () => $('chat').hidden = !$('chat').hidden;
  $('clear').onclick = () => $('log').replaceChildren();
  $('send').onclick = async () => {
    const t = $('msg').value.trim(); if (!t) return;
    add('You: ' + t); $('msg').value = ''; $('send').disabled = true;
    try { add('Assistant: ' + await ask('chat', t)); } catch (e) { add(e.message); }
    $('send').disabled = false;
  };
}
