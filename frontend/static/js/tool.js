let mode = $('tool').dataset.mode, image = null, source = '';
const isChart = () => mode.includes('flowchart');
const say = t => $('status').textContent = t;
const clean = t => t.replace(/^```[\w+]*\n?|```\s*$/g, '').trim();
function save(url, name) { const a = document.createElement('a'); a.href = url; a.download = name; a.click(); }
const blob = (t, type) => URL.createObjectURL(new Blob([t], {type}));
async function draw(code) {
  try {
    mermaid.initialize({startOnLoad: false, securityLevel: 'strict', theme: 'neutral', htmlLabels: false, flowchart: {htmlLabels: false}});
    const {svg} = await mermaid.render('c' + Date.now(), code);
    $('diagram').innerHTML = svg; source = code;
  } catch { say('Could not draw this chart. Edit the text and redraw.'); }
}
async function work(fn) { say('Working…'); try { say(''); await fn(); } catch (e) { say(e.message); } }
document.querySelectorAll('.tab').forEach(b => b.onclick = () => {
  mode = b.dataset.mode;
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('dark', t !== b));
});
$('run').onclick = () => work(async () => {
  $('run').disabled = true; say('Working…');
  try {
    const out = clean(await ask(mode, $('input').value, $('lang').value, mode === 'code' ? image : null));
    $('output').value = out; say('');
    if (isChart()) await draw(out);
  } finally { $('run').disabled = false; }
});
if ($('file')) $('file').onchange = () => {
  const f = $('file').files[0]; image = null; $('preview').hidden = true;
  if (!f) return;
  if (f.size > 4e6) return say('Image must be under 4 MB.');
  const r = new FileReader();
  r.onload = () => { $('preview').src = r.result; $('preview').hidden = false; image = {mime: f.type, data: r.result.split(',')[1]}; };
  r.readAsDataURL(f);
};
if ($('explain')) $('explain').onclick = () => work(async () => { say('Working…'); $('note').textContent = await ask('explain', $('output').value); say(''); });
if ($('tochart')) $('tochart').onclick = () => work(async () => { say('Working…'); const c = clean(await ask('flowchart', $('output').value)); say(''); await draw(c); });
$('draw').onclick = () => draw(isChart() ? $('output').value : source);
$('copy').onclick = () => navigator.clipboard.writeText($('output').value);
$('save').onclick = () => {
  const ext = isChart() ? 'mmd' : mode === 'fix' ? 'txt' : {Python: 'py', Java: 'java', C: 'c', 'C++': 'cpp', JavaScript: 'js'}[$('lang').value];
  if ($('output').value) save(blob($('output').value, 'text/plain'), 'output.' + ext);
};
document.querySelectorAll('[data-x]').forEach(b => b.onclick = () => {
  const el = $('diagram').querySelector('svg');
  if (!el) return say('Generate a flowchart first.');
  const {width: w, height: h} = el.viewBox.baseVal, copy = el.cloneNode(true);
  copy.setAttribute('width', w); copy.setAttribute('height', h);
  const xml = new XMLSerializer().serializeToString(copy);
  if (b.dataset.x === 'svg') return save(blob(xml, 'image/svg+xml'), 'flowchart.svg');
  const img = new Image();
  img.onload = () => {
    const c = document.createElement('canvas'); c.width = w * 2; c.height = h * 2;
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
    const png = c.toDataURL('image/png');
    if (b.dataset.x === 'png') return save(png, 'flowchart.png');
    const pdf = new jspdf.jsPDF({orientation: w > h ? 'l' : 'p', unit: 'px', format: [w, h]});
    pdf.addImage(png, 'PNG', 0, 0, pdf.internal.pageSize.getWidth(), pdf.internal.pageSize.getHeight()); pdf.save('flowchart.pdf');
  };
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
});
$('mic').onclick = () => {
  const S = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!S) return say('Speech is not supported here. Please type.');
  const s = new S();
  s.lang = $('speech') ? $('speech').value : 'en-IN';
  s.onresult = e => { $('input').value += ' ' + e.results[0][0].transcript; say('Check the text, then press Generate.'); };
  s.onerror = e => say('Microphone error: ' + e.error);
  s.start(); say('Listening…');
};
document.querySelector('[data-mic]')?.addEventListener('click', () => $('mic').click());
