// Every piece of text is placed with textContent, never as HTML, so nothing typed or generated can run as code.
const $ = s => document.querySelector(s);
const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids.filter(k => k != null)); return e; };
const btn = (text, fn, cls) => { const b = el('button', cls, text); b.type = 'button'; b.onclick = fn; return b; };
let names = { skills: {}, styles: {} }, memory = null, busy = false, plan = [];
try { const p = JSON.parse(localStorage.getItem('plan') || '[]'); if (Array.isArray(p)) plan = p.filter(a => a && typeof a.id == 'string' && Array.isArray(a.steps)); } catch { }
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const levels = k => k.startsWith('group-') ? 'group' : ['self-awareness', 'emotional-regulation', 'self-motivation', 'optimism', 'self-esteem'].includes(k) ? 'individual' : 'interpersonal';

function toast(t) { $('#toast').textContent = t; clearTimeout(toast.t); toast.t = setTimeout(() => $('#toast').textContent = '', 2200); }

/* ---------- plan, kept on this device ---------- */
function savePlan() {
  try { localStorage.setItem('plan', JSON.stringify(plan)); } catch { }
  $('#count').textContent = plan.length; $('#planEmpty').hidden = plan.length > 0; $('#planActions').hidden = !plan.length;
  $('#planList').replaceChildren(...plan.map((a, i) => {
    const move = d => () => { [plan[i], plan[i + d]] = [plan[i + d], plan[i]]; savePlan(); };
    const up = btn('Move up', move(-1)), down = btn('Move down', move(1)); up.disabled = !i; down.disabled = i == plan.length - 1;
    const steps = el('ol', 'steps', ...a.steps.map(s => el('li', '', s)));
    return el('li', '', el('h3', '', `${i + 1}. ${a.title}`), el('p', '', `${a.minutes} minutes, ages ${a.age_group}`), steps, el('div', 'row', up, down, btn('Remove', () => { plan.splice(i, 1); savePlan(); })));
  }));
  document.querySelectorAll('[data-add]').forEach(markAdd);
}
function markAdd(b) { const on = plan.some(a => a.id == b.dataset.add); b.textContent = on ? 'In your plan' : 'Add to plan'; b.classList.toggle('added', on); b.setAttribute('aria-pressed', on); }
function addButton(a) {
  const b = btn('', () => { const i = plan.findIndex(x => x.id == a.id); i < 0 ? plan.push({ id: a.id, title: a.title, minutes: a.minutes, age_group: a.age_group, steps: a.steps }) : plan.splice(i, 1); savePlan(); toast(i < 0 ? 'Added to your plan' : 'Removed from your plan'); });
  b.dataset.add = a.id; markAdd(b); return b;
}
function showPlan(on) { $('#toast').textContent = ''; $('#plan').hidden = !on; $('#openPlan').setAttribute('aria-expanded', on); (on ? $('#closePlan') : $('#openPlan')).focus(); ['#main', '#ask', '.top'].forEach(s => $(s).inert = on); if (!on) $('#openPlan').focus(); }

/* ---------- parts of an answer ---------- */
function prose(md) {
  const box = el('div', 'prose'); let list = null;
  const inline = (p, s) => { for (const x of s.split(/(\*\*[^*]+\*\*|\[[A-Z][\w-]*(?:\s*,\s*[A-Z][\w-]*)*\])/)) if (x) p.append(x.startsWith('**') ? el('strong', '', x.slice(2, -2)) : /^\[[A-Z]/.test(x) ? el('cite', '', x) : x); return p; };
  for (const raw of md.split('\n')) {
    const l = raw.trim().replace(/^#+\s*/, ''), m = l.match(/^(\d+\.|[-*])\s+(.*)/); if (!l) continue;
    if (m) { const k = /\d/.test(m[1]) ? 'OL' : 'UL'; if (list?.tagName != k) box.append(list = el(k.toLowerCase())); list.append(inline(el('li'), m[2])); } else { list = null; box.append(inline(el('p'), l)); }
  } return box;
}
function activity(a, n) {
  const steps = el('ol', 'steps', ...a.steps.map(s => el('li', '', s))); steps.hidden = true;
  const open = btn('Show steps', () => { steps.hidden = !steps.hidden; open.textContent = steps.hidden ? 'Show steps' : 'Hide steps'; open.setAttribute('aria-expanded', !steps.hidden); }); open.setAttribute('aria-expanded', false);
  const tags = el('div', 'tags', ...Object.keys(a.competencies).map(k => el('span', levels(k), names.skills[k] || k)), el('span', 'plain', names.styles[a.strategy] || a.strategy), el('span', 'plain', 'Ages ' + a.age_group));
  const li = el('li', '', el('div', 'mins', String(a.minutes), el('small', '', 'minutes')), el('div', '', el('h3', '', (n ? n + '. ' : '') + a.title), el('p', '', a.summary), tags, el('div', 'row', open, addButton(a))), steps);
  li.openSteps = () => { if (steps.hidden) open.click(); li.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'center' }); }; return li;
}
function activities(d) {
  const items = d.activities.map((a, i) => activity(a, d.program ? i + 1 : 0)), out = [];
  if (d.program) {
    out.push(el('h3', '', `${items.length} sessions, ${d.activities.reduce((s, a) => s + a.minutes, 0)} minutes in total`));
    out.push(el('div', 'strip', ...d.activities.map((a, i) => { const b = btn(String(i + 1), items[i].openSteps); b.style.setProperty('--m', a.minutes); b.title = `${a.title}, ${a.minutes} minutes`; b.setAttribute('aria-label', `Session ${i + 1}: ${a.title}, ${a.minutes} minutes`); return b; })));
    out.push(btn('Add all sessions to plan', () => { d.activities.forEach(a => plan.some(x => x.id == a.id) || plan.push({ id: a.id, title: a.title, minutes: a.minutes, age_group: a.age_group, steps: a.steps })); savePlan(); toast('Added to your plan'); }));
  }
  return [...out, el('ul', 'acts', ...items)];
}
function classPicture(p) {
  const dot = (c, x) => { const i = el('i', c); i.style.left = x + '%'; return i; }, weak = new Set(p.weakest.map(s => s.id));
  const rows = p.scores.flatMap(s => { const j = dot('join', Math.min(s.now, s.before)); j.style.width = Math.abs(s.now - s.before) + '%';
    const tr = el('div', 'track', j, dot('avg', s.others), dot('was', s.before), dot('', s.now)); tr.setAttribute('role', 'img'); tr.setAttribute('aria-label', `${s.name}: now ${s.now}, before ${s.before}, other classes ${s.others}`);
    return [el('span', weak.has(s.id) ? 'weak' : '', weak.has(s.id) ? el('mark', '', s.name) : s.name), tr, el('span', 'v', String(Math.round(s.now)))]; });
  const key = (c, t) => el('span', '', el('span', 'track', el('i', c)), t);
  const fact = (b, t) => el('div', '', el('b', '', b), t);
  return [el('h3', '', `${p.name}: most support needed with ${p.weakest.map(s => s.name.toLowerCase()).join(', ')}`),
    el('div', 'facts', fact(Math.round(p.social.cohesion * 100) + '%', 'of friendship choices are returned'), fact(p.social.not_chosen, `of ${p.social.students} students were chosen by nobody`)),
    el('div', 'chart', ...rows), el('div', 'key', key('', 'Now'), key('was', 'First assessment'), key('avg', 'Other classes')),
    el('p', 'note', 'Scores run from 0 to 100 and come from invented demo data. Use them as a prompt to observe, not a diagnosis. A rise does not prove that an activity caused it.')];
}
function why(d) {
  const dl = rows => el('dl', '', ...rows.flatMap(([a, b]) => [el('dt', '', a), el('dd', '', b)]));
  const ev = Object.entries(d.evidence), ms = d.trace.reduce((s, t) => s + t.ms, 0);
  return el('details', '', el('summary', '', 'Where this comes from'), el('p', '', (d.by_llm ? `Written by ${d.writer}, then checked: ` : 'Built directly from the sources: ') + (d.verified ? 'every source and number matched.' : 'some checks failed, so read it with care.')),
    ev.length ? dl(ev) : null, d.fact ? el('pre', '', d.fact.cypher) : null, el('p', '', `Steps taken (${ms < 1000 ? Math.round(ms) + ' ms' : (ms / 1000).toFixed(1) + ' s'})`), dl(d.trace.map(t => [t.agent, t.note])));
}
function show(box, d) {
  const out = [];
  if (d.caution) out.push(el('div', 'alert', d.caution));
  if (d.status == 'crisis') { const a = prose(d.answer); a.className = 'alert stop'; a.setAttribute('role', 'alert'); out.push(a); }
  else if (d.status != 'ok') out.push(prose(d.answer));
  else {
    if (d.by_llm) out.push(prose(d.answer));
    if (d.profile) out.push(...classPicture(d.profile));
    if (!d.by_llm && d.fact) out.push(el('ul', 'acts', ...d.fact.rows.map(r => el('li', '', el('div', 'mins', String(Object.values(r).at(-1))), el('div', '', el('h3', '', Object.values(r).length > 1 ? String(Object.values(r)[0]) : 'matching activities'))))));
    else if (!d.by_llm) d.passages.forEach(p => out.push(el('div', 'passage', el('h3', '', p.title), el('p', '', p.text))));
    if (d.options.length) out.push(el('h3', '', 'Which of these is closest to what you see?'), el('div', 'options', ...d.options.map(o => { const b = btn('', () => ask(o.name)); b.append(el('b', '', o.name), o.about); return b; })));
    if (d.activities.length) out.push(...activities(d));
    else if (!d.options.length && d.memory) out.push(el('p', '', 'No more activities fit this request. Try another age group or skill.'));
    d.notes.forEach(n => out.push(el('p', 'note', n)));
    out.push(why(d));
  }
  box.replaceChildren(...out);
}
function quick(d) {
  const q = !d || d.status != 'ok' ? [] : d.activities.length ? [['Shorter', 'something shorter'], ['Different ones', 'show me different ones'], ...(d.program ? [] : [['Make it a programme', 'make it a 4 session programme']]), ...['6-8', '9-12', '13-18'].filter(a => a != d.memory?.criteria.age_group).map(a => ['Ages ' + a, 'same for ages ' + a])] : d.profile ? [['Plan activities for this class', 'Build a 5 session programme for the needs of my class']] : [];
  $('#quick').replaceChildren(...q.map(([t, s]) => btn(t, () => ask(s))));
}

/* ---------- asking ---------- */
async function ask(q) {
  q = q.trim(); if (busy || q.length < 2) return;
  busy = true; $('#send').disabled = true; $('#start').hidden = true; quick(null);
  const box = el('div', 'answer', el('p', 'working', 'Looking through the activities')), turn = el('article', 'turn', el('h2', 'said', q), box);
  $('#log').append(turn); turn.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' });
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 150000);
  try {
    const r = await fetch('/api/ask', { method: 'POST', signal: stop.signal, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ question: q, class_id: $('#cls').value || null, previous: memory }) });
    if (!r.ok) throw r.status;
    const d = await r.json(); show(box, d); turn.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' }); if (d.memory) memory = d.memory; quick(d);
  } catch (e) {
    box.replaceChildren(el('p', '', typeof e == 'number' ? `The server could not answer (error ${e}).` : 'No answer from the server. Check that it is still running.'), btn('Try again', () => { turn.remove(); ask(q); }));
  } finally { clearTimeout(timer); busy = false; $('#send').disabled = false; }
}
$('#ask').onsubmit = e => { e.preventDefault(); const v = $('#t').value; if (busy || v.trim().length < 2) return; $('#t').value = ''; $('#t').style.height = ''; ask(v); };
$('#t').onkeydown = e => { if (e.key == 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); $('#ask').requestSubmit(); } };
$('#t').oninput = e => { e.target.style.height = ''; e.target.style.height = e.target.scrollHeight + 2 + 'px'; };
$('#builder').onsubmit = e => { e.preventDefault(); const k = $('#bKind').value, t = $('#bTime').value; memory = null;
  ask(`${$('#bSkill').selectedOptions[0].text} ${k == 'one' ? 'activities' : `in a ${k} session programme`} for ages ${$('#bAge').value}${t ? `, ${t} minutes or less` : ''}`); };
$('#home').onclick = () => { $('#log').replaceChildren(); $('#start').hidden = false; memory = null; quick(null); scrollTo(0, 0); };
$('#cls').onchange = () => { memory = null; };
$('#openPlan').onclick = () => showPlan(true); $('#closePlan').onclick = () => showPlan(false);
document.addEventListener('keydown', e => { if (e.key == 'Escape' && !$('#plan').hidden) showPlan(false); });
$('#clearPlan').onclick = () => { const old = plan; plan = []; savePlan(); toast('Plan cleared'); const u = btn('Undo', () => { plan = old; savePlan(); u.remove(); }); $('#planEmpty').after(u); setTimeout(() => u.remove(), 8000); };
$('#printPlan').onclick = () => print();
$('#copyPlan').onclick = async () => { const t = plan.map((a, i) => `${i + 1}. ${a.title} (${a.minutes} minutes, ages ${a.age_group})\n` + a.steps.map(s => '   - ' + s).join('\n')).join('\n\n'); try { await navigator.clipboard.writeText(t); toast('Copied'); } catch { toast('Copying is blocked in this browser'); } };
savePlan();

const EX = [['Build a 5 session programme for the needs of my class', 'C2', 'Uses the invented class 6B'], ['My 8 year olds throw things and scream when they lose a game', '', 'Describe behaviour, no jargon needed'], ['How is my class doing?', 'C3', 'See a class picture for class 9C'], ['What should I ask students after an activity?', '', 'Ask the handbook']];
$('#examples').append(...EX.map(([q, c, s]) => { const b = btn(q, () => { $('#cls').value = c; memory = null; ask(q); }); b.append(el('small', '', s)); return el('li', '', b); }));
fetch('/api/status').then(r => r.json()).then(s => {
  names = s; $('#bSkill').append(...Object.entries(s.skills).map(([k, v]) => { const o = el('option', '', v.toLowerCase()); o.value = k; return o; })); $('#bSkill').value = 'empathy';
  $('#cls').append(...s.classes.map(c => { const o = el('option', '', `${c.name}, ages ${c.age_group}`); o.value = c.id; return o; }));
}).catch(() => toast('The server is not answering'));
