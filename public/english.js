/* StepL · курс английского: «Сегодня», программа, занятия недели, карточки, прогресс.
   Вход — общий с главной страницей, записи — свои (/api/en/state), материалы — protected/english/.
   Голос: озвучка и распознавание браузера; записи голоса остаются на устройстве (IndexedDB). */
'use strict';

/* ---------- окружение ---------- */
const API = (window.PBQ_API_URL ?? 'https://python-backend-quest-api.onrender.com').replace(/\/+$/, '');
const REMOTE = /^https?:$/.test(location.protocol) && !!API;
const MAIN = 'dinmukhamad_python_roadmap_44_v1';
const readJson = k => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
const AUTH = readJson(MAIN + '_auth');
const LOGIN = AUTH?.login || 'local';
const KEY = 'stepl_en_v1:' + LOGIN;
const THEME = (readJson(MAIN + '_ui') || {}).theme;
if (THEME === 'light' || THEME === 'dark') document.documentElement.setAttribute('data-theme', THEME);
const toLogin = () => location.replace('./#courses'); // вход и регистрация — на главной

/* ---------- мелочи ---------- */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const byId = id => document.getElementById(id);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const md = v => esc(v).replace(/\[([^\]]+)\]\((https:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
  .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\*([^*]+)\*/g, '<i>$1</i>');
const icon = id => `<svg class="i" aria-hidden="true"><use href="#i-${id}"/></svg>`;
/* the account badge, as on the main page; the account card itself opens there (./#account) */
{
  const a = document.getElementById('acctLink');
  if (a && AUTH?.login) {
    const p = String(AUTH.login).split(/[._-]+/).filter(Boolean);
    a.textContent = ((p.length > 1 ? p[0][0] + p[1][0] : String(AUTH.login).slice(0, 1)) || '?').toUpperCase();
    a.title = 'Аккаунт ' + AUTH.login; a.setAttribute('aria-label', 'Аккаунт ' + AUTH.login); a.hidden = false;
  }
}
const plural = (n, a, b, c) => { const m = n % 10, h = n % 100; return m === 1 && h !== 11 ? a : m >= 2 && m <= 4 && (h < 12 || h > 14) ? b : c; };
const TZ = 'Asia/Qyzylorda'; // как у Python-курса
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const addDays = (s, n) => { const d = new Date(s + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const fmtDay = s => new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short', timeZone: 'UTC' }).format(new Date(s + 'T12:00:00Z'));
const weekName = n => 'w' + String(n).padStart(2, '0');
const countWords = s => (String(s || '').match(/[A-Za-zА-Яа-яЁё0-9'’-]+/g) || []).length;
function hash(s) { let h = 2166136261; for (const c of s) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }
function toast(text) {
  const t = document.createElement('div');
  t.className = 'toast'; t.textContent = text;
  byId('toasts').append(t);
  setTimeout(() => t.remove(), 4500);
}

/* ---------- записи ---------- */
const initial = () => ({ version: 1, start: today(), steps: {}, cards: {}, errors: {}, time: {}, settings: { rate: 0.9, upd: 0 } });
const stored = readJson(KEY);
const box = { rev: stored?.rev || 0, dirty: !!stored?.dirty, state: { ...initial(), ...(stored?.state || {}) } };
let state = box.state;
function persist() { try { localStorage.setItem(KEY, JSON.stringify(box)); } catch (e) { toast('Не получается сохранить на этом устройстве.'); } }
function save() { box.dirty = true; persist(); schedulePush(); }
const rec = key => state.steps[key] || {};
function setRec(key, patch) { state.steps[key] = { ...rec(key), ...patch, upd: Date.now() }; save(); return state.steps[key]; }
function resetRec(key) { state.steps[key] = { upd: Date.now() }; save(); }

/* объединение с базой: у каждой записи свой upd, побеждает более поздняя; минуты — большее */
const newer = (a, b) => !a ? b : !b ? a : (b.upd || 0) > (a.upd || 0) ? b : a;
const mergeMap = (a = {}, b = {}) => Object.fromEntries([...new Set([...Object.keys(a), ...Object.keys(b)])].map(k => [k, newer(a[k], b[k])]));
function merge(local, remote) {
  if (!remote) return local;
  const time = { ...(remote.time || {}) };
  for (const [d, m] of Object.entries(local.time || {})) time[d] = Math.max(m, time[d] || 0);
  return {
    ...remote, ...local, version: 1, time,
    start: local.start < (remote.start || local.start) ? local.start : remote.start || local.start,
    steps: mergeMap(local.steps, remote.steps), cards: mergeMap(local.cards, remote.cards),
    errors: mergeMap(local.errors, remote.errors), settings: newer(local.settings, remote.settings)
  };
}

/* ---------- сервер ---------- */
async function api(path, { method = 'GET', body, timeout = 90000 } = {}) {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), timeout);
  try {
    const res = await fetch(API + path, {
      method, signal: stop.signal, cache: 'no-store',
      headers: { Authorization: 'Bearer ' + (AUTH?.token || ''), ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined
    });
    const data = await res.json().catch(() => null);
    if (res.status === 401) toLogin();
    return { ok: res.ok, status: res.status, data };
  } catch (e) {
    return { ok: false, status: 0, data: null };
  } finally { clearTimeout(timer); }
}
const errorText = r => typeof r.data?.detail === 'string' ? r.data.detail
  : 'Нет связи с сервером. Бесплатный сервер просыпается до минуты — попробуй ещё раз.';
async function ai(path, body, button) {
  if (!REMOTE) { toast('ИИ работает на сайте после входа.'); return null; }
  const label = button?.innerHTML;
  if (button) { button.disabled = true; button.textContent = 'Думаю…'; }
  const r = await api('/api/en/' + path, { method: 'POST', body });
  if (button?.isConnected) { button.disabled = false; button.innerHTML = label; }
  if (!r.ok) { toast(errorText(r)); return null; }
  return r.data;
}

let pushTimer = 0, pushing = null, syncError = '';
const syncText = () => !REMOTE ? 'Записи только в этом браузере.' : syncError ? `Записи пока только на этом устройстве: ${syncError}`
  : box.dirty ? 'Есть изменения, ещё не отправленные в базу.' : box.rev ? `Всё сохранено в базе (версия ${box.rev}).` : 'В базе записей пока нет.';
function paintSync() { const el = byId('sync'); if (el) el.textContent = syncText(); }
function schedulePush() { if (!REMOTE) return; clearTimeout(pushTimer); pushTimer = setTimeout(() => push(), 1500); }
function adopt(remote, rev) { box.state = state = merge(state, remote); box.rev = rev || 0; persist(); }
async function push(tries = 0) {
  if (!REMOTE || !box.dirty) return;
  if (pushing) { await pushing; return push(tries); }
  const sent = JSON.stringify(box.state);
  pushing = api('/api/en/state', { method: 'PUT', body: { state: JSON.parse(sent), base_revision: box.rev } });
  const r = await pushing;
  pushing = null;
  if (r.ok) { syncError = ''; box.rev = r.data.revision; box.dirty = JSON.stringify(box.state) !== sent; persist(); if (box.dirty) schedulePush(); }
  else if (r.status === 409 && tries < 3) { adopt(r.data?.detail?.state, r.data?.detail?.revision); return push(tries + 1); }
  else if (r.status !== 401) {
    syncError = r.status === 409 ? 'другое устройство сохраняет одновременно.' : r.status >= 500 ? `ошибка сервера (${r.status}).` : errorText(r);
    clearTimeout(pushTimer); pushTimer = setTimeout(() => push(), 60000); // записи не теряются: попытка ещё раз через минуту
  }
  paintSync();
}
async function pull() {
  if (!REMOTE) return;
  const r = await api('/api/en/state');
  syncError = r.ok ? '' : r.status >= 500 ? `ошибка сервера (${r.status}).` : errorText(r);
  paintSync();
  if (r.ok && r.data && r.data.revision !== box.rev) {
    const before = JSON.stringify(state);
    adopt(r.data.state, r.data.revision);
    const busy = recorder || listening || /TEXTAREA|INPUT/.test(document.activeElement?.tagName);
    if (JSON.stringify(state) !== before && !busy) render();
  }
  if (box.dirty) push();
}

/* ---------- материалы ---------- */
const files = {};
function content(name) {
  return files[name] ||= fetch(REMOTE ? `${API}/api/content/english/${name}.json` : `protected/english/${name}.json`,
    { cache: 'no-cache', headers: REMOTE ? { Authorization: 'Bearer ' + AUTH.token } : {} })
    .then(r => { if (r.status === 401) toLogin(); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .catch(e => { delete files[name]; throw e; });
}

/* ---------- озвучка ---------- */
const synth = window.speechSynthesis;
let voices = [], unlocked = false, utterance = null; // последняя фраза: Chrome теряет фразу без ссылки на неё и не сообщает, что она кончилась
const VOICES = [['Samantha', 'Google US English', 'Aria', 'Jenny', 'Ava', 'Allison'], ['Alex', 'Aaron', 'Guy', 'Evan', 'Tom']];
function loadVoices() { voices = (synth?.getVoices() || []).filter(v => /^en[-_]US/i.test(v.lang)); }
if (synth) { loadVoices(); synth.addEventListener?.('voiceschanged', loadVoices); }
const voice = i => VOICES[i].map(name => voices.find(v => v.name.includes(name))).find(Boolean);
let dialogRun = 0;
function say(text, { slow = false, who = 0, onend, dialog = false } = {}) {
  if (!synth) { toast('Этот браузер не умеет озвучивать текст.'); onend?.(); return; }
  unlocked = true;
  if (!dialog) dialogRun++; // своя фраза останавливает диалог, который читается вслух
  if (synth.speaking || synth.pending) synth.cancel(); // лишний cancel прямо перед speak в Safari иногда глушит и новую фразу
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'en-US';
  u.rate = slow ? 0.65 : state.settings.rate || 0.9;
  const v = voice(who) || voice(0);
  if (v) u.voice = v;
  if (who === 1 && !voice(1)) u.pitch = 0.7;
  if (onend) { u.onend = onend; u.onerror = onend; }
  utterance = u;
  synth.speak(u);
}
/* iPhone разрешает голос только после касания: если касание ничего не озвучило, оно «будит» озвучку для ответа ИИ */
function unlockSpeech() { if (unlocked || !synth) return; unlocked = true; synth.speak(new SpeechSynthesisUtterance(' ')); }
function playDialog(lines, slow) {
  const names = [...new Set(lines.map(l => l[0]))], run = ++dialogRun;
  let i = 0;
  const next = () => {
    if (run !== dialogRun || i >= lines.length) return;
    const [who, text] = lines[i++];
    say(text, { who: names.indexOf(who) % 2, slow, dialog: true, onend: () => setTimeout(next, 250) });
  };
  next();
}

/* ---------- распознавание речи ---------- */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const STANDALONE = navigator.standalone === true || window.matchMedia?.('(display-mode: standalone)').matches;
const ANDROID = /Android/i.test(navigator.userAgent);
const CAN_LISTEN = !!SR && !(IOS && STANDALONE);
const KEYBOARD = 'Нажми на поле и говори через микрофон на клавиатуре (нужна клавиатура English).';
let listening = null;
const MIC_ERRORS = { 'not-allowed': 'Нет доступа к микрофону.', 'service-not-allowed': 'Нет доступа к микрофону.',
  'audio-capture': 'Микрофон не найден.', network: 'Распознаванию речи нужен интернет.' };
function dictate(field, button) {
  if (listening) { listening.stop = true; listening.r.stop(); return; }
  let kept = field.value.trim(), now = '', heard = false, restarts = 0; // kept — текст до этого сеанса распознавания
  const r = new SR();
  r.lang = 'en-US'; r.interimResults = true; r.continuous = !ANDROID;
  const watchdog = setTimeout(() => {
    if (heard || listening?.r !== r) return;
    listening.stop = true; r.abort(); toast('Микрофон ничего не передал. ' + KEYBOARD);
  }, 15000);
  r.onresult = e => {
    heard = true;
    // каждый раз весь список: Safari присылает уже готовые фразы повторно, и сложение с resultIndex удваивает слова
    let fin = '', interim = '';
    for (let i = 0; i < e.results.length; i++) {
      const t = e.results[i][0].transcript;
      if (e.results[i].isFinal) fin += t + ' '; else interim += t + ' ';
    }
    now = fin.trim();
    field.value = [kept, now, interim.trim()].filter(Boolean).join(' ').slice(0, 500);
  };
  r.onerror = e => {
    const why = MIC_ERRORS[e.error];
    if (!why) return; // no-speech и aborted — сеанс просто закончится
    heard = true;
    if (listening?.r === r) listening.stop = true;
    toast(why + ' ' + KEYBOARD);
  };
  r.onend = () => {
    kept = [kept, now].filter(Boolean).join(' '); now = '';
    if (ANDROID && listening?.r === r && !listening.stop && heard && restarts++ < 8) { try { r.start(); return; } catch (e) { /* закончить */ } }
    clearTimeout(watchdog);
    if (listening?.r === r) listening = null;
    if (button.isConnected) { button.classList.remove('rec'); button.innerHTML = `${icon('mic')} Сказать`; }
  };
  listening = { r, stop: false };
  button.classList.add('rec'); button.innerHTML = `${icon('stop')} Стоп`;
  try { r.start(); } catch (e) { listening = null; button.classList.remove('rec'); toast(KEYBOARD); }
}

/* ---------- запись голоса: только на этом устройстве ---------- */
function audioDb() {
  return new Promise((ok, no) => {
    const r = indexedDB.open('stepl-en-audio', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('rec');
    r.onsuccess = () => ok(r.result);
    r.onerror = () => no(r.error);
  });
}
async function audioPut(key, value) {
  const db = await audioDb();
  await new Promise((ok, no) => {
    const t = db.transaction('rec', 'readwrite');
    t.objectStore('rec').put(value, LOGIN + ':' + key);
    t.oncomplete = ok;
    t.onerror = () => no(t.error);
  });
  db.close();
}
async function audioGet(key) {
  try {
    const db = await audioDb();
    const value = await new Promise((ok, no) => {
      const q = db.transaction('rec').objectStore('rec').get(LOGIN + ':' + key);
      q.onsuccess = () => ok(q.result);
      q.onerror = () => no(q.error);
    });
    db.close();
    return value || null;
  } catch (e) { return null; }
}
let recorder = null, opening = false;
async function record(key, button, seconds, onDone) {
  if (recorder) { recorder.stop(); return; }
  if (opening) return; // второе касание, пока браузер спрашивает микрофон, не начинает вторую запись
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { toast('Этот браузер не умеет записывать звук.'); return; }
  let stream;
  opening = true;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) { toast('Разреши доступ к микрофону.'); return; }
  finally { opening = false; }
  // mp4 первым: его записывает и проигрывает и Safari на iPhone, webm — для остальных браузеров
  const type = ['audio/mp4', 'audio/webm;codecs=opus', 'audio/webm'].find(t => MediaRecorder.isTypeSupported?.(t));
  const mr = new MediaRecorder(stream, type ? { mimeType: type } : undefined), chunks = [], started = Date.now(), label = button.innerHTML;
  const tick = setInterval(() => {
    const left = seconds - Math.round((Date.now() - started) / 1000);
    button.innerHTML = `${icon('stop')} Стоп · ${Math.max(0, left)} с`;
    if (left <= 0 && mr.state === 'recording') mr.stop();
  }, 500);
  mr.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
  mr.onstop = async () => {
    clearInterval(tick);
    stream.getTracks().forEach(t => t.stop());
    recorder = null;
    button.classList.remove('rec'); button.innerHTML = label;
    const length = Math.round((Date.now() - started) / 1000);
    try { await audioPut(key, { blob: new Blob(chunks, { type: mr.mimeType || type }), at: today(), seconds: length }); }
    catch (e) { toast('Запись не сохранилась на устройстве.'); return; }
    showAudio(key);
    onDone?.(length);
  };
  recorder = mr;
  button.classList.add('rec'); button.innerHTML = `${icon('stop')} Стоп · ${seconds} с`;
  mr.start();
}
async function showAudio(key) {
  const value = await audioGet(key), el = byId('aud-' + key);
  if (!el || !value) return;
  el.innerHTML = `<audio controls src="${URL.createObjectURL(value.blob)}"></audio>
    <p class="small muted">Запись ${fmtDay(value.at)} · ${value.seconds} с — хранится на этом устройстве.</p>`;
}
const recordButton = (key, seconds, text, extra = '') =>
  `<button class="btn" data-act="record" data-key="${esc(key)}" data-seconds="${seconds}"${extra}>${icon('mic')} ${text}</button>`;

/* ---------- карточки и банк ошибок ---------- */
const INTERVALS = [1, 3, 7, 14, 30, 60];
function addCard(en, ru, from) {
  const id = 'c' + hash(String(en).toLowerCase().trim());
  if (!en || !ru || state.cards[id]) return false;
  state.cards[id] = { en, ru, from, step: 0, due: addDays(today(), 1), upd: Date.now() };
  save();
  return true;
}
function addError(m, from) {
  if (!m?.said || !m?.better || m.said === m.better) return;
  state.errors['e' + hash(m.said + '>' + m.better)] = { said: m.said, better: m.better, why: m.why || '', kind: m.kind || '', from, at: today(), upd: Date.now() };
  addCard(m.better, 'Исправь: ' + m.said, from);
  save();
}
const dueCards = () => Object.entries(state.cards).filter(([, c]) => c.due <= today()).sort((a, b) => a[1].due.localeCompare(b[1].due));
function answerCard(id, knew) {
  const c = state.cards[id];
  if (!c) return;
  const step = knew ? Math.min(c.step + 1, INTERVALS.length - 1) : 0;
  state.cards[id] = { ...c, step, due: addDays(today(), INTERVALS[step]), upd: Date.now() };
  save();
}
const flashes = {};
function startFlash(id, ids) { flashes[id] = { queue: ids, shown: false, done: 0, again: {} }; paintFlash(id); }
function paintFlash(id) {
  const el = byId(id), s = flashes[id];
  if (!el || !s) return;
  const card = state.cards[s.queue[0]];
  if (!card) { el.innerHTML = `<div class="note ok">${s.done ? `Повторено карточек: ${s.done}.` : 'Сегодня повторять нечего.'}</div>`; return; }
  el.innerHTML = `<div class="flash"><span class="small muted">Осталось ${s.queue.length}</span><div class="big">${esc(card.ru)}</div>
    ${s.shown
    ? `<div class="big">${esc(card.en)}</div><button class="say" data-act="say" data-text="${esc(card.en)}" aria-label="Прослушать">${icon('sound')}</button>
       <div class="row"><button class="btn" data-act="flashNo" data-flash="${id}">Ещё раз</button><button class="btn btn-main" data-act="flashYes" data-flash="${id}">Знаю</button></div>`
    : `<p class="small muted">Скажи вслух по-английски и проверь себя.</p><button class="btn btn-main" data-act="flashShow" data-flash="${id}">Показать</button>`}</div>`;
}
function answerFlash(id, knew) {
  const s = flashes[id], card = s.queue.shift();
  if (!s.again[card]) answerCard(card, knew); // забытая карточка, показанная ещё раз, остаётся на завтра, а не уходит на 3 дня
  if (!knew && !s.again[card]) { s.again[card] = true; s.queue.push(card); }
  s.done++; s.shown = false;
  paintFlash(id);
}

/* ---------- время и серия ---------- */
let lastInput = Date.now();
['pointerdown', 'keydown', 'touchstart', 'scroll'].forEach(ev => addEventListener(ev, () => { lastInput = Date.now(); }, { passive: true }));
setInterval(() => {
  const playing = $$('video, audio').some(m => !m.paused) || !!recorder;
  if (document.visibilityState !== 'visible' || (!playing && Date.now() - lastInput > 180000)) return;
  const d = today();
  state.time[d] = (state.time[d] || 0) + 1;
  box.dirty = true; persist();
  if (state.time[d] % 3 === 0) schedulePush();
  const clock = byId('clock');
  if (clock) clock.textContent = state.time[d];
}, 60000);
function activeDays() {
  const days = new Set(Object.entries(state.time).filter(([, m]) => m >= 30).map(([d]) => d));
  for (const [k, v] of Object.entries(state.steps)) if (k.endsWith(':complete') && v.at) days.add(v.at);
  return days;
}
/* серия: один пропущенный день подряд (отдых) её не обрывает */
function streak() {
  const days = activeDays();
  let d = today(), n = 0, gap = 0;
  if (!days.has(d)) d = addDays(d, -1);
  while (gap <= 1) { if (days.has(d)) { n++; gap = 0; } else gap++; d = addDays(d, -1); }
  return n;
}
const level = () => { const l = rec('w0:writing').result?.level; return !l ? 'A1' : l === 'A0' ? 'A1' : l === 'C1' ? 'B2' : l; };

/* ---------- занятия ---------- */
const REQUIRED = {
  lesson: ['warm', 'listen', 'speak', 'talk', 'write', 'final'],
  review: ['replay', 'quiz', 'fluency', 'talk', 'write', 'final'],
  boss: ['talk', 'write', 'listen', 'grade'],
  light: ['final']
};
const STEP = {
  warm: ['Повторение', 8], listen: ['Слушаю', 17], speak: ['Произношу', 7], talk: ['Говорю', 15], write: ['Пишу', 10], final: ['Итог', 3],
  replay: ['Слушаю без текста', 15], quiz: ['Вопросы по неделе', 5], fluency: ['Беглость: 90 → 60 → 45', 10], grade: ['Оценка', 2]
};
const KIND = { lesson: 'Урок', review: 'Живая речь', boss: 'Босс', light: 'Лёгкий день' };
const doneSteps = d => REQUIRED[d.kind].filter(s => rec(`${d.id}:${s}`).done).length;
const dayDone = d => doneSteps(d) === REQUIRED[d.kind].length;
let ctx = null; // открытое занятие
const painters = {};
function markDone(key) {
  if (!rec(key).done) setRec(key, { done: true, at: today() });
  paintProgress();
}
function paintProgress() {
  if (!ctx?.day) return;
  const d = ctx.day, bar = byId('bar');
  if (bar) bar.innerHTML = REQUIRED[d.kind].map(s => `<a href="#" data-act="jump" data-step="${s}" class="${rec(`${d.id}:${s}`).done ? 'done' : ''}" aria-label="${STEP[s][0]}"></a>`).join('');
  REQUIRED[d.kind].forEach((s, k) => {
    const el = byId('st-' + s);
    if (!el) return;
    const done = !!rec(`${d.id}:${s}`).done;
    el.classList.toggle('done', done);
    $('.step-num', el).innerHTML = done ? icon('check') : k + 1;
  });
  if (dayDone(d) && !rec(d.id + ':complete').done) {
    setRec(d.id + ':complete', { done: true, at: today() });
    toast('Занятие сделано!');
  }
}

/* вопрос с вариантами: отвечают один раз */
function choiceHtml(key, i, q, chosen, why = true) {
  const answered = chosen !== undefined;
  return `<div class="q"><b>${esc(q.q)}</b>${q.opts.map((o, j) =>
    `<button class="opt ${answered ? (j === q.a ? 'right' : j === chosen ? 'wrong' : '') : ''}" data-act="choose" data-key="${esc(key)}" data-i="${i}" data-j="${j}"${answered ? ' disabled' : ''}>${esc(o)}</button>`).join('')}
    ${answered && why && q.why ? `<p class="small muted">${esc(q.why)}</p>` : ''}</div>`;
}

/* диктант: сравнение по словам (наибольшая общая последовательность) */
const wordsOf = s => String(s).toLowerCase().replace(/[’‘`]/g, "'").replace(/[^a-z0-9'\s]/g, ' ').split(/\s+/).map(w => w.replace(/^'+|'+$/g, '')).filter(Boolean);
function align(expected, typed) {
  const a = wordsOf(expected), b = wordsOf(typed);
  const L = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const hit = new Array(a.length).fill(false);
  for (let i = 0, j = 0; i < a.length && j < b.length;) {
    if (a[i] === b[j]) { hit[i] = true; i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) i++; else j++;
  }
  const good = hit.filter(Boolean).length;
  return { words: a, hit, score: a.length ? good / Math.max(a.length, b.length) : 0 };
}
function dictationHtml(key, lines, results, { once = false, who = () => 0 } = {}) {
  return lines.map((line, i) => {
    const typed = results?.[i]?.typed, checked = typed !== undefined, r = checked ? align(line, typed) : null;
    return `<div class="dict"><div class="dict-line">
      <button class="say" data-act="say" data-text="${esc(line)}" data-who="${who(line)}" aria-label="Прослушать">${icon('sound')}</button>
      <button class="btn btn-sm" data-act="say" data-text="${esc(line)}" data-who="${who(line)}" data-slow="1">Медленно</button></div>
      <div class="dict-line"><input type="text" id="d-${esc(key)}-${i}" data-enter="checkDict" value="${esc(typed || '')}" placeholder="Что слышишь?" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" lang="en"${checked && once ? ' disabled' : ''}>
      <button class="btn btn-sm" data-act="checkDict" data-key="${esc(key)}" data-i="${i}"${checked && once ? ' disabled' : ''}>Проверить</button></div>
      ${checked ? `<p class="diff">${r.words.map((w, k) => `<span class="${r.hit[k] ? 'ok' : 'miss'}">${esc(w)}</span>`).join(' ')} <span class="badge ${r.score >= 0.99 ? 'ok' : 'now'}">${Math.round(r.score * 100)}%</span></p><p class="small muted">${esc(line)}</p>` : ''}</div>`;
  }).join('');
}
/* перерисовка части занятия не стирает то, что уже набрано в других полях */
function repaint(el, html) {
  const typed = new Map($$('input[type=text]', el).map(x => [x.id, x.value]));
  el.innerHTML = html;
  $$('input[type=text]', el).forEach(x => { if (!x.value && typed.get(x.id)) x.value = typed.get(x.id); });
}

/* разговор с ИИ */
const talks = {}, sending = {}; // sending: реплика, которая сейчас у ИИ, — переживает перерисовку страницы
function talkShell(el, key, talk, { boss = false, lvl = level() } = {}) {
  talks[key] = { talk, boss, lvl };
  el.innerHTML = `<div class="note"><b>${esc(talk.title)}.</b> ${esc(talk.goal)}</div>
    ${talk.hints && !boss ? `<details><summary>Фразы-подсказки</summary><div class="chips">${talk.hints.map(h => `<button class="chip" data-act="hint" data-key="${esc(key)}" data-text="${esc(h)}">${esc(h)}</button>`).join('')}</div></details>` : ''}
    <div class="chat" id="chat-${esc(key)}"></div>
    <div class="compose"><textarea id="say-${esc(key)}" rows="2" maxlength="500" data-enter="send" data-key="${esc(key)}" lang="en" placeholder="Ответь по-английски"></textarea>
      <div class="row">${CAN_LISTEN ? `<button class="btn" data-act="mic" data-key="${esc(key)}">${icon('mic')} Сказать</button>` : ''}
        <button class="btn btn-main" data-act="send" data-key="${esc(key)}">Отправить</button><span class="spacer"></span>
        <button class="btn btn-link" data-act="restartTalk" data-key="${esc(key)}">Начать заново</button></div>
      ${CAN_LISTEN ? '' : `<p class="small muted">${KEYBOARD}</p>`}</div>
    <div id="after-${esc(key)}" class="stack"></div>`;
  painters[key] = () => paintTalk(key);
  paintTalk(key);
}
const talkLog = key => rec(key).log?.length ? rec(key).log : [{ who: 'ai', text: talks[key].talk.opening, ru: talks[key].talk.opening_ru }];
function paintTalk(key, follow = false) {
  const chat = byId('chat-' + key), after = byId('after-' + key), t = talks[key], pending = sending[key];
  if (!chat || !t) return;
  const log = talkLog(key), r = rec(key), mine = log.filter(m => m.who === 'me').length;
  chat.innerHTML = log.map((m, i) => m.who === 'me' ? `<div class="bubble me">${esc(m.text)}</div>`
    : `<div class="bubble"><span>${esc(m.text)}</span><span class="tools"><button class="say" data-act="say" data-text="${esc(m.text)}" aria-label="Прослушать">${icon('sound')}</button>
       ${m.ru ? `<button class="btn btn-link small" data-act="translate" data-i="${i}">перевод</button>` : ''}</span>${m.ru ? `<span class="ru" id="ru-${esc(key)}-${i}" hidden>${esc(m.ru)}</span>` : ''}</div>`).join('')
    + (pending ? `<div class="bubble me">${esc(pending)}</div><div class="bubble"><span class="muted">…</span></div>` : '');
  const need = t.boss ? 4 : 3;
  let html = `<p class="small muted">Твоих реплик: ${mine}${t.talk.turns ? ` из примерно ${t.talk.turns}` : ''}${r.goal_done ? ' · цель выполнена' : ''}</p>`;
  if (mine >= need) {
    html += t.boss
      ? (r.done ? '<span class="badge ok">разговор засчитан</span>' : `<div class="row"><button class="btn btn-main" data-act="done" data-key="${esc(key)}">Разговор окончен</button></div>`)
      : `<div class="row"><button class="btn ${r.report ? '' : 'btn-main'}" data-act="report" data-key="${esc(key)}">${r.report ? 'Разобрать ещё раз' : 'Закончить и разобрать'}</button></div>`;
  } else html += `<p class="small muted">Разбор откроется после ${need} реплик.</p>`;
  if (r.report) html += reportHtml(r.report);
  after.innerHTML = html;
  if (follow) chat.lastElementChild?.scrollIntoView?.({ block: 'nearest' }); // только за новой репликой, не при открытии страницы
}
const fixHtml = m => `<div class="fix"><span><s>${esc(m.said)}</s> → <b>${esc(m.better)}</b></span><span class="small muted">${esc(m.why || '')}${m.kind ? ` · ${esc(m.kind)}` : ''}</span></div>`;
function reportHtml(r) {
  return `<div class="stack"><p>${esc(r.summary)}</p>
    ${r.mistakes.length ? `<h3>Ошибки</h3>${r.mistakes.map(fixHtml).join('')}` : '<div class="note ok">Серьёзных ошибок нет.</div>'}
    ${r.phrases.length ? `<h3>Можно сказать естественнее</h3>${r.phrases.map(p => `<div class="line"><button class="say" data-act="say" data-text="${esc(p.en)}" aria-label="Прослушать">${icon('sound')}</button><span>${esc(p.en)} <span class="muted">— ${esc(p.ru)}</span></span></div>`).join('')}` : ''}
    <p class="small"><b>Дальше:</b> ${esc(r.next_step)}</p>
    <p class="small muted">Ошибки и новые слова добавлены в карточки.</p></div>`;
}
async function send(key) {
  const t = talks[key], field = byId('say-' + key), text = field?.value.trim();
  if (!text || sending[key] !== undefined) return;
  if (listening) { listening.stop = true; listening.r.abort(); }
  const history = [...talkLog(key), { who: 'me', text }];
  sending[key] = text;
  paintTalk(key, true);
  field.value = '';
  const data = await ai('talk', { level: t.lvl, scenario: t.talk.role, goal: t.talk.goal, history: history.slice(-40).map(({ who, text }) => ({ who, text: text.slice(0, 800) })) });
  delete sending[key];
  if (!data) { const input = byId('say-' + key); if (input && !input.value) input.value = text; paintTalk(key); return; }
  setRec(key, { log: [...history, { who: 'ai', text: data.reply, ru: data.reply_ru }], goal_done: data.done || rec(key).goal_done });
  if (!byId('chat-' + key)) return; // пока ждали ответ, ушли со страницы: реплика сохранена, вслух не читаем
  paintTalk(key, true);
  say(data.reply);
}
async function report(key, button) {
  const t = talks[key];
  const data = await ai('report', { level: t.lvl, goal: t.talk.goal, history: talkLog(key).slice(-60).map(({ who, text }) => ({ who, text: text.slice(0, 800) })) }, button);
  if (!data) return;
  setRec(key, { report: data, done: true, at: today() });
  data.mistakes.forEach(m => addError(m, key));
  [...data.words, ...data.phrases].forEach(p => addCard(p.en, p.ru, key));
  paintTalk(key);
  paintProgress();
}

/* письмо: сначала только места ошибок, после исправлений — разбор */
const writings = {};
function writeShell(el, key, writing, { boss = false, lvl = level() } = {}) {
  writings[key] = { writing, boss, lvl };
  el.innerHTML = `<div class="note">${esc(writing.task)}</div>
    <textarea id="text-${esc(key)}" data-input="write" data-key="${esc(key)}" maxlength="3000" lang="en" spellcheck="false">${esc(rec(key).draft || '')}</textarea>
    <div class="row"><span class="small muted" id="count-${esc(key)}"></span><span class="spacer"></span><button class="btn btn-link" data-act="restartWrite" data-key="${esc(key)}">Начать заново</button></div>
    <div id="wfb-${esc(key)}" class="stack"></div>`;
  painters[key] = () => paintWrite(key);
  paintWrite(key);
}
function countWrite(key) {
  const w = writings[key], el = byId('count-' + key), n = countWords(byId('text-' + key)?.value);
  if (!w || !el) return n;
  el.textContent = `${n} ${plural(n, 'слово', 'слова', 'слов')} · нужно от ${w.writing.min_words}`;
  $$(`[data-needs-words="${CSS.escape(key)}"]`).forEach(b => { b.disabled = n < w.writing.min_words; });
  return n;
}
function markedHtml(text, issues) {
  const spans = [];
  issues.forEach((issue, n) => {
    let at = text.indexOf(issue.fragment);
    while (at >= 0 && spans.some(s => at < s.end && at + issue.fragment.length > s.at)) at = text.indexOf(issue.fragment, at + 1);
    if (at >= 0) spans.push({ at, end: at + issue.fragment.length, n });
  });
  spans.sort((a, b) => a.at - b.at);
  let out = '', last = 0;
  for (const s of spans) { out += esc(text.slice(last, s.at)) + `<mark>${esc(text.slice(s.at, s.end))}<sup>${s.n + 1}</sup></mark>`; last = s.end; }
  return out + esc(text.slice(last));
}
function paintWrite(key) {
  const w = writings[key], el = byId('wfb-' + key), r = rec(key);
  if (!el || !w) return;
  const button = (act, text) => `<div class="row"><button class="btn btn-main" data-act="${act}" data-key="${esc(key)}" data-needs-words="${esc(key)}">${text}</button></div>`;
  let html = '';
  if (w.boss) html = r.done ? '<span class="badge ok">текст сдан</span>' : button('done', 'Сдать текст');
  else if (r.final) {
    const f = r.final;
    html = `<h3>Исправленный вариант</h3><p class="quote">${esc(f.corrected)}</p>
      <h3>Как естественнее</h3><p class="quote">${esc(f.natural)}</p>
      ${f.mistakes.length ? `<h3>Ошибки для повторения</h3>${f.mistakes.map(fixHtml).join('')}` : ''}
      <p class="small">${esc(f.comment)}</p>`;
  } else if (r.marks) {
    html = `<div class="note ok">${esc(r.marks.praise)}</div>
      ${r.marks.issues.length ? `<p class="quote">${markedHtml(r.marks.text, r.marks.issues)}</p><ol>${r.marks.issues.map(i => `<li><b>${esc(i.kind)}:</b> ${esc(i.hint)}</li>`).join('')}</ol><p class="small muted">Исправь прямо в поле выше.</p>`
        : '<p>Ошибок не нашлось.</p>'}
      ${button('writeFinal', r.marks.issues.length ? 'Проверить исправления' : 'Показать разбор')}`;
  } else html = button('writeMark', 'Проверить');
  el.innerHTML = html;
  const area = byId('text-' + key);
  if (area) area.readOnly = !!(w.boss && r.done); // сданный текст босса уже не правится: оценка идёт по нему
  countWrite(key);
}
async function writeMark(key, btn) {
  const w = writings[key], text = byId('text-' + key).value.trim();
  const data = await ai('write', { stage: 'mark', level: w.lvl, task: w.writing.task, text }, btn);
  if (!data) return;
  setRec(key, { draft: byId('text-' + key)?.value ?? text, marks: { praise: data.praise, issues: data.issues, text } });
  paintWrite(key);
}
async function writeFinal(key, btn) {
  const w = writings[key], text = byId('text-' + key).value.trim();
  const data = await ai('write', { stage: 'final', level: w.lvl, task: w.writing.task, text, first: rec(key).marks?.text || '' }, btn);
  if (!data) return;
  setRec(key, { final: data, done: true, at: today() });
  data.mistakes.forEach(m => addError(m, key));
  paintWrite(key);
  paintProgress();
}

/* тренажёр звука: какое из двух слов прозвучало */
const drills = {};
const DRILL_ROUNDS = 6;
function paintDrill(id) {
  const s = drills[id], el = byId(id);
  if (!el || !s) return;
  if (s.round >= DRILL_ROUNDS) {
    el.innerHTML = `<div class="note ok">Угадано ${s.ok} из ${DRILL_ROUNDS}.</div><div class="row"><button class="btn btn-sm" data-act="drillRestart" data-drill="${id}">Ещё раз</button></div>`;
    return;
  }
  if (!s.current) s.current = { pair: s.pairs[Math.floor(Math.random() * s.pairs.length)], i: Math.random() < 0.5 ? 0 : 1 };
  const { pair, i } = s.current, answered = s.answer !== undefined;
  el.innerHTML = `<p class="small muted">Какое слово звучит? ${s.round + 1} из ${DRILL_ROUNDS}</p><div class="row">
    <button class="btn" data-act="say" data-text="${esc(pair[i])}">${icon('sound')} Послушать</button>
    ${pair.map((w, j) => `<button class="btn ${answered && j === i ? 'btn-main' : ''}" data-act="drillPick" data-drill="${id}" data-j="${j}"${answered ? ' disabled' : ''}>${esc(w)}</button>`).join('')}
    ${answered ? `<span class="badge ${s.answer === i ? 'ok' : 'now'}">${s.answer === i ? 'верно' : `это было ${esc(pair[i])}`}</span><button class="btn btn-sm" data-act="drillNext" data-drill="${id}">Дальше</button>` : ''}</div>`;
}

/* части занятия */
const sayLine = (line, who = 0) => `<button class="say" data-act="say" data-text="${esc(line)}" data-who="${who}" aria-label="Прослушать">${icon('sound')}</button>`;
const transcriptHtml = lines => {
  const names = [...new Set(lines.map(l => l[0]))];
  return lines.map(([who, line]) => `<div class="line"><b>${esc(who)}</b><span class="spacer">${esc(line)}</span>${sayLine(line, names.indexOf(who) % 2)}</div>`).join('');
};
const doneButton = (key, text = 'Готово') => `<div class="row"><button class="btn btn-main" data-act="done" data-key="${esc(key)}">${text}</button></div>`;
const BUILD = {
  warm(d, week, el, key) {
    el.innerHTML = `${d.warmup ? `<div class="note">${esc(d.warmup)}</div>` : ''}<div id="warm-cards"></div>${doneButton(key)}`;
    startFlash('warm-cards', dueCards().slice(0, 10).map(([id]) => id));
  },
  listen(d, week, el, key) {
    el.innerHTML = `<video controls playsinline preload="metadata" src="${esc(d.voa.video)}"></video>
      <div class="row"><span class="small muted">Скорость</span>${[0.75, 1].map(v => `<button class="btn btn-sm" data-act="rate" data-rate="${v}">${v}×</button>`).join('')}<span class="spacer"></span>
      <a class="small" href="${esc(d.voa.page)}" target="_blank" rel="noopener">Урок на сайте VOA</a></div>
      <p class="small muted">Первый раз смотри без субтитров. ${esc(week.credit)}</p><div class="stack" id="listen-body"></div>`;
    painters[key] = () => {
      const r = rec(key), ans = r.ans || {}, body = byId('listen-body');
      let html = choiceHtml(key, 'gist', d.gist, ans.gist);
      if (ans.gist !== undefined) {
        html += `<details id="transcript"${r.shown ? ' open' : ''}><summary>Текст диалога — открой на втором просмотре</summary><div class="stack">${transcriptHtml(d.transcript)}</div></details>`;
        html += d.questions.map((q, i) => choiceHtml(key, i, q, ans[i])).join('');
        html += `<h3>Диктант</h3><p class="small muted">Нажми на динамик и напиши, что слышишь.</p>${dictationHtml(key, d.dictation, r.dict)}`;
      }
      repaint(body, html);
      byId('transcript')?.addEventListener('toggle', e => { if (e.target.open && !rec(key).shown) setRec(key, { shown: true }); });
      const complete = ans.gist !== undefined && d.questions.every((_, i) => ans[i] !== undefined) && d.dictation.every((_, i) => r.dict?.[i]);
      if (complete && !r.done) {
        const added = d.phrases.filter(p => addCard(p.en, p.ru, d.id)).length;
        markDone(key);
        if (added) toast(`Фразы урока добавлены в карточки: ${added}.`);
      }
    };
    painters[key]();
  },
  speak(d, week, el, key) {
    el.innerHTML = `<p class="small muted">Включай по строке и повторяй сразу за голосом, копируя ритм и интонацию.</p>
      <details><summary>Строки диалога</summary><div class="stack">${transcriptHtml(d.transcript)}</div></details>
      <details data-video="${esc(d.voa.pron)}"><summary>Видео VOA: произношение</summary></details>
      <details data-video="${esc(d.voa.speaking)}"><summary>Видео VOA: разговорная практика</summary></details>
      <h3>${esc(week.sound.title)}</h3><p class="small">${esc(week.sound.tip)}</p><div id="drill"></div>
      <h3>Запиши себя</h3><p class="small muted">Прочитай диалог за обе роли и послушай.</p>
      <div class="row">${recordButton(d.id + ':read', 90, 'Записать')}</div><div class="stack" id="aud-${esc(d.id)}:read"></div>${doneButton(key)}`;
    $$('details[data-video]', el).forEach(det => det.addEventListener('toggle', () => {
      if (det.open && !det.querySelector('video')) det.insertAdjacentHTML('beforeend', `<video controls playsinline src="${esc(det.dataset.video)}"></video>`);
    }));
    drills.drill = { pairs: week.sound.pairs, round: 0, ok: 0 };
    paintDrill('drill');
    showAudio(d.id + ':read');
  },
  talk(d, week, el, key) { talkShell(el, key, d.talk, { boss: d.kind === 'boss', lvl: level() }); },
  write(d, week, el, key) { writeShell(el, key, d.writing, { boss: d.kind === 'boss', lvl: level() }); },
  final(d, week, el, key) {
    el.innerHTML = `<p>${esc(d.final)}</p><div class="row">${recordButton(d.id + ':diary', 60, 'Записать минуту')}</div>
      <div class="stack" id="aud-${esc(d.id)}:diary"></div>
      ${d.external && d.kind === 'light' ? `<div class="row"><a class="btn" href="${esc(d.external.url)}" target="_blank" rel="noopener">${esc(d.external.title)}</a></div>` : ''}
      ${doneButton(key, 'Занятие сделано')}`;
    showAudio(d.id + ':diary');
  },
  replay(d, week, el, key) {
    const lessons = week.days.filter(x => x.kind === 'lesson' && d.replay.includes(x.voa.n));
    el.innerHTML = `<p class="small muted">Без текста. После каждого диалога скажи по-английски одним предложением, о чём он.</p>
      ${lessons.map(x => `<div class="stack"><b>Урок ${x.voa.n} · ${esc(x.title)}</b><audio controls preload="none" src="${esc(x.voa.audio)}"></audio></div>`).join('')}
      <div class="row"><a class="btn" href="${esc(d.external.url)}" target="_blank" rel="noopener">${esc(d.external.title)}</a></div>${doneButton(key)}`;
  },
  quiz(d, week, el, key) {
    painters[key] = () => {
      const ans = rec(key).ans || {};
      el.innerHTML = d.questions.map((q, i) => choiceHtml(key, i, q, ans[i])).join('');
      if (d.questions.every((_, i) => ans[i] !== undefined) && !rec(key).done) markDone(key);
    };
    painters[key]();
  },
  fluency(d, week, el, key) {
    el.innerHTML = `<p>${esc(d.fluency.task)}</p><p class="small muted">Один и тот же рассказ три раза, каждый раз быстрее.</p>
      ${d.fluency.seconds.map((s, i) => `<div class="stack"><div class="row">${recordButton(`${d.id}:f${i}`, s, `Рассказать за ${s} секунд`, ` data-fluency="${esc(key)}" data-i="${i}" data-total="${d.fluency.seconds.length}"`)}</div><div class="stack" id="aud-${esc(d.id)}:f${i}"></div></div>`).join('')}
      <div class="row"><button class="btn btn-link" data-act="done" data-key="${esc(key)}">Всё рассказано вслух без записи</button></div>`;
    d.fluency.seconds.forEach((_, i) => showAudio(`${d.id}:f${i}`));
  },
  bossListen(d, week, el, key) {
    const names = [...new Set(d.listening.lines.map(l => l[0]))];
    const who = line => { const at = d.listening.lines.find(l => l[1].includes(line)); return at ? names.indexOf(at[0]) % 2 : 0; };
    el.innerHTML = `<p class="small muted">Новый диалог без текста. Слушать можно сколько угодно, отвечать — один раз.</p>
      <div class="row"><button class="btn" data-act="playDialog">${icon('play')} Прослушать диалог</button><button class="btn btn-sm" data-act="playDialog" data-slow="1">Медленнее</button></div>
      <div class="stack" id="boss-listen"></div>`;
    painters[key] = () => {
      const r = rec(key), ans = r.ans || {};
      repaint(byId('boss-listen'), d.listening.questions.map((q, i) => choiceHtml(key, i, q, ans[i], false)).join('')
        + `<h3>Диктант</h3>${dictationHtml(key, d.listening.dictation, r.dict, { once: true, who })}`);
      if (d.listening.questions.every((_, i) => ans[i] !== undefined) && d.listening.dictation.every((_, i) => r.dict?.[i]) && !r.done) markDone(key);
    };
    painters[key]();
  },
  grade(d, week, el, key) {
    painters[key] = () => {
      const r = rec(key), ready = ['talk', 'write', 'listen'].every(s => rec(`${d.id}:${s}`).done);
      if (r.result) {
        const x = r.result;
        el.innerHTML = `<h2>${x.total} из 100</h2>
          <p>${x.total >= 80 ? 'Неделя пройдена: дальше.' : x.total >= 60 ? 'Можно дальше, а слабое — в повторения.' : 'Пройди неделю ещё раз.'}</p>
          <div class="chips"><span class="chip">Разговор ${x.speaking} из 40</span><span class="chip">Письмо ${x.writing} из 30</span><span class="chip">Аудирование ${x.listening} из 30</span></div>
          <p>${esc(x.feedback)}</p><p class="small"><b>Дальше:</b> ${esc(x.next_step)}</p>
          ${x.mistakes.map(fixHtml).join('')}
          <div class="row"><button class="btn btn-sm" data-act="retakeBoss">Пересдать</button></div>`;
      } else {
        el.innerHTML = ready ? `<p>Разговор, письмо и аудирование сделаны.</p>${`<div class="row"><button class="btn btn-main" data-act="gradeBoss">Сдать босса</button></div>`}`
          : '<p class="muted">Сначала разговор, письмо и аудирование.</p>';
      }
    };
    painters[key]();
  }
};

async function gradeBoss(button) {
  const { day: d, week } = ctx;
  const talk = rec(d.id + ':talk'), write = rec(d.id + ':write'), listen = rec(d.id + ':listen');
  const data = await ai('boss', {
    level: level(), goal: d.talk.goal, task: d.writing.task, text: (write.draft || '').slice(0, 3000),
    week_phrases: week.days.flatMap(x => x.phrases || []).map(p => p.en).join('\n').slice(0, 3000),
    history: (talk.log || []).slice(-60).map(({ who, text }) => ({ who, text: text.slice(0, 800) }))
  }, button);
  if (!data) return;
  const q = d.listening.questions, right = q.filter((x, i) => listen.ans?.[i] === x.a).length;
  const heard = d.listening.dictation.reduce((sum, line, i) => sum + align(line, listen.dict?.[i]?.typed || '').score, 0) / d.listening.dictation.length;
  const speaking = data.speaking_task + data.speaking_fluency + data.speaking_accuracy + data.speaking_phrases;
  const writing = data.writing_task + data.writing_accuracy + data.writing_coherence;
  const listening = Math.round(15 * right / q.length + 15 * heard);
  setRec(d.id + ':grade', { done: true, at: today(), result: { speaking, writing, listening, total: speaking + writing + listening, feedback: data.feedback, next_step: data.next_step, mistakes: data.mistakes } });
  data.mistakes.forEach(m => addError(m, d.id));
  painters[d.id + ':grade']();
  paintProgress();
}

/* ---------- сценарии второго часа: поездка и работа ---------- */
const PRACTICE = {
  airport: { group: 'Поездка', title: 'Регистрация на рейс', turns: 8, goal: 'Зарегистрируйся на рейс: паспорт, куда летишь, багаж, место у окна.',
    role: 'You are a check-in agent at an airport. Check the passenger in: ask for the passport, the destination, bags, and window or aisle seat. Speak simply.',
    opening: 'Good morning! May I see your passport, please?', opening_ru: 'Доброе утро! Можно ваш паспорт?', hints: ['Here you are.', "I'm flying to …", 'I have one bag.', 'Can I have a window seat?', 'Thank you!'] },
  hotel: { group: 'Поездка', title: 'Заселение в отель', turns: 8, goal: 'Заселись: назови имя, спроси про завтрак и пароль Wi-Fi.',
    role: 'You are a hotel receptionist. Check the guest in: ask their name and how many nights, give a room number. Answer questions about breakfast and Wi-Fi.',
    opening: 'Hello, welcome! Do you have a reservation?', opening_ru: 'Здравствуйте! У вас есть бронь?', hints: ['Yes, I have a reservation.', 'My name is …', 'What time is breakfast?', "What's the Wi-Fi password?", 'Thank you!'] },
  cafe: { group: 'Поездка', title: 'Заказ в кафе', turns: 8, goal: 'Закажи еду и напиток, спроси цену и попроси счёт.',
    role: 'You are a waiter in a small cafe. Take the order, offer one extra thing, say the price when asked, bring the check.',
    opening: 'Hi there! What can I get you?', opening_ru: 'Здравствуйте! Что вам принести?', hints: ['Can I have a …, please?', 'How much is it?', 'No, thank you.', 'Can I get the check?', 'Here you are.'] },
  directions: { group: 'Поездка', title: 'Как пройти', turns: 6, goal: 'Спроси дорогу до метро и переспроси, если непонятно.',
    role: 'You are a person on the street. The student asks the way to the subway station. Give very simple directions: go straight, turn left, it is on the right.',
    opening: 'Hi! You look a little lost. Can I help you?', opening_ru: 'Привет! Вы, кажется, заблудились. Помочь?', hints: ['Excuse me, where is the subway?', 'Is it far?', 'Can you say that again, please?', 'Left or right?', 'Thanks a lot!'] },
  team: { group: 'Работа', title: 'Первый день в команде', turns: 8, goal: 'Представься команде: имя, чем занимаешься, что умеешь.',
    role: "You are Alex, a friendly team lead at a small IT company. It is the student's first day. Ask their name, where they are from, what they can do and what they are learning.",
    opening: "Hi! Welcome to the team. I'm Alex. Tell me about yourself!", opening_ru: 'Привет! Добро пожаловать в команду. Я Алекс. Расскажи о себе!', hints: ['Hi, Alex!', 'My name is …', "I'm a student.", "I'm learning Python.", 'Nice to meet you!'] },
  standup: { group: 'Работа', title: 'Мини-стендап', turns: 6, goal: 'Скажи, что было вчера, что будет сегодня и нужна ли помощь.',
    role: 'You are a team lead running a very short stand-up meeting. Ask what the student did yesterday, what they will do today and if they need help. Use very simple English.',
    opening: 'Good morning! What did you do yesterday?', opening_ru: 'Доброе утро! Что было вчера?', hints: ['Yesterday I …', 'Today I will …', 'I need help with …', 'No problems.', 'Thanks!'] }
};

/* ---------- страницы ---------- */
const TABS = [['today', 'Сегодня', 'tent'], ['program', 'Программа', 'map'], ['cards', 'Карточки', 'recall'], ['progress', 'Прогресс', 'chart']];
function drawTabs(route) {
  const current = TABS.some(t => t[0] === route) ? route : 'today';
  const tab = (id, name, ic) => `<a class="tab" href="#${id}"${current === id ? ' aria-current="page"' : ''}>${ic ? icon(ic) : ''} ${name}</a>`;
  byId('tabs').innerHTML = TABS.map(([id, name]) => tab(id, name)).join('');
  byId('dock').innerHTML = TABS.map(([id, name, ic]) => tab(id, name, ic)).join('');
}
const crumbs = (href, text) => `<div class="crumbs"><a href="${href}">${icon('left')} ${text}</a></div>`;
const stepsBar = d => `<div class="steps-bar">${REQUIRED[d.kind].map(s => `<a class="${rec(`${d.id}:${s}`).done ? 'done' : ''}" href="#${d.id}" aria-label="${STEP[s][0]}"></a>`).join('')}</div>`;

async function viewToday(main, token) {
  const week = await content('w01');
  if (token !== view) return;
  const placed = ['efset', 'writing', 'vocab'].some(k => rec('w0:' + k).done);
  const started = Object.keys(state.steps).some(k => k.startsWith('w1'));
  const next = week.days.find(d => !dayDone(d)), due = dueCards().length, n = streak(), minutes = state.time[today()] || 0;
  const num = next ? week.days.indexOf(next) + 1 : 0;
  main.innerHTML = `<div class="head">${crumbs('./#courses', 'Мои курсы')}<h1>English</h1>
      <p class="lead">Сегодня <b class="clock" id="clock">${minutes}</b>&nbsp;мин из&nbsp;60–120 · серия&nbsp;${n}&nbsp;${plural(n, 'день', 'дня', 'дней')}</p></div>
    ${!placed && !started ? `<section class="tile"><span class="eyebrow now">Начни отсюда</span><h2>Неделя 0 · Точка отсчёта</h2>
      <p>Тест, три записи голоса, короткий текст и 40 слов. Так будет видно, откуда начинаешь и насколько вырастешь.</p>
      <div class="row"><a class="btn btn-main" href="#start">Замерить уровень</a><a class="btn" href="#${week.days[0].id}">Сразу к неделе 1</a></div></section>` : ''}
    ${next ? `<section class="tile"><span class="eyebrow${placed || started ? ' now' : ''}">Неделя 1 · день ${num} · ${KIND[next.kind]}</span><h2>${esc(next.title)}</h2>
      <p class="muted">${esc(next.ru)}</p>${stepsBar(next)}
      <p class="small muted">${REQUIRED[next.kind].map(s => `${rec(`${next.id}:${s}`).done ? '✓ ' : ''}${STEP[s][0]}`).join(' · ')}</p>
      <div class="row"><a class="btn ${placed || started ? 'btn-main' : ''}" href="#${next.id}">${doneSteps(next) ? 'Продолжить' : 'Начать'}</a><a class="btn" href="#week1">Вся неделя</a></div></section>`
      : `<section class="tile"><span class="eyebrow">Неделя 1 пройдена</span><h2>Дальше — неделя 2</h2><p>Она появится на сайте, когда будет собрана. Пока — карточки и сценарии ниже.</p></section>`}
    <section class="tile"><div class="row"><h2>Карточки</h2><span class="spacer"></span><span class="badge ${due ? 'now' : 'ok'}">${due ? `${due} на сегодня` : 'всё повторено'}</span></div>
      <p class="small muted">Фразы из уроков и твои ошибки возвращаются через 1, 3, 7, 14 и 30 дней.</p>
      <div class="row"><a class="btn" href="#cards">${icon('recall')} Повторить</a></div></section>
    <section class="tile"><h2>Второй час: поездка и работа</h2><p class="small muted">Разговор с ИИ по ситуации, после него разбор.</p>
      ${['Поездка', 'Работа'].map(g => `<div class="stack"><span class="eyebrow">${g}</span><div class="row">${Object.entries(PRACTICE).filter(([, p]) => p.group === g).map(([id, p]) => `<a class="btn btn-sm" href="#practice-${id}">${p.title}</a>`).join('')}</div></div>`).join('')}</section>`;
}

async function viewWeek(main, token, n) {
  if (n !== 1) { location.hash = 'program'; return; }
  const week = await content(weekName(n));
  if (token !== view) return;
  main.innerHTML = `<div class="head">${crumbs('#today', 'Сегодня')}<h1>Неделя ${n} · ${esc(week.title)}</h1></div>
    ${week.days.map((d, i) => `<section class="tile"><div class="row"><span class="eyebrow">День ${i + 1} · ${KIND[d.kind]}</span><span class="spacer"></span>
      <span class="badge ${dayDone(d) ? 'ok' : ''}">${dayDone(d) ? 'сделано' : `${doneSteps(d)} из ${REQUIRED[d.kind].length}`}</span></div>
      <h2>${esc(d.title)}</h2><p class="muted">${esc(d.ru)}</p><div class="row"><a class="btn" href="#${d.id}">Открыть</a></div></section>`).join('')}`;
}

async function viewDay(main, token, n, i) {
  if (n !== 1) { location.hash = 'program'; return; }
  const week = await content(weekName(n));
  if (token !== view) return;
  const d = week.days[i - 1];
  if (!d) { location.hash = 'week' + n; return; }
  ctx = { week, day: d };
  main.innerHTML = `<div class="head">${crumbs('#week' + n, 'Неделя ' + n)}<span class="eyebrow">День ${i} · ${KIND[d.kind]}</span><h1>${esc(d.title)}</h1>
      <p class="lead">${esc(d.ru)}</p><div class="steps-bar" id="bar"></div></div>
    ${REQUIRED[d.kind].map((s, k) => `<section class="tile step" id="st-${s}"><div class="step-head"><span class="step-num">${k + 1}</span><h2>${STEP[s][0]}</h2><span class="spacer"></span><span class="small muted">${STEP[s][1]} мин</span></div><div class="stack" id="body-${s}"></div></section>`).join('')}
    <div class="row">${i > 1 ? `<a class="btn" href="#w${n}d${i - 1}">Предыдущий день</a>` : ''}<span class="spacer"></span>${i < week.days.length ? `<a class="btn btn-main" href="#w${n}d${i + 1}">Следующий день</a>` : ''}</div>`;
  for (const s of REQUIRED[d.kind]) BUILD[d.kind === 'boss' && s === 'listen' ? 'bossListen' : s](d, week, byId('body-' + s), `${d.id}:${s}`);
  paintProgress();
}

async function viewStart(main, token) {
  const w0 = await content('w00');
  if (token !== view) return;
  ctx = null;
  main.innerHTML = `<div class="head">${crumbs('#today', 'Сегодня')}<span class="eyebrow">Неделя 0</span><h1>Точка отсчёта</h1>
      <p class="lead">Три вечера или один длинный. Не готовься и не подглядывай: нужен настоящий уровень.</p></div>
    <section class="tile"><h2>1. Тест EF SET</h2><p>Чтение и аудирование, 50 минут, бесплатно. Потом впиши балл (0–100).</p>
      <div class="row"><a class="btn" href="${esc(w0.efset.url)}" target="_blank" rel="noopener">Открыть тест</a></div>
      <label class="field">Балл<input type="number" id="efset" min="0" max="100" inputmode="numeric" value="${rec('w0:efset').score ?? ''}"></label>
      <div class="row"><button class="btn btn-sm" data-act="saveEfset">Сохранить балл</button></div></section>
    <section class="tile"><h2>2. Три записи голоса</h2><p class="small muted">По минуте на вопрос. Записи остаются на этом устройстве — на 32-й неделе ответишь на те же вопросы и сравнишь.</p>
      ${w0.speaking.map(q => `<div class="stack"><div class="line">${sayLine(q.en)}<span><b>${esc(q.en)}</b> <span class="muted">${esc(q.ru)}</span></span></div>
        <details><summary>Начала фраз</summary><p class="small">${q.help.map(esc).join(' · ')}</p></details>
        <div class="row">${recordButton('w0:' + q.id, q.seconds, 'Записать ответ')}</div><div class="stack" id="aud-w0:${q.id}"></div></div>`).join('')}</section>
    <section class="tile"><h2>3. Письмо</h2><div id="w0-write" class="stack"></div></section>
    <section class="tile"><h2>4. Сорок слов</h2><p class="small muted">Из списка разговорной лексики <a href="${esc(w0.vocab_source.url)}" target="_blank" rel="noopener">${esc(w0.vocab_source.name)}</a>. Не угадывай: «не знаю» честнее.</p><div id="vocab" class="stack"></div></section>
    <section class="tile" id="w0-result"></section>`;
  w0.speaking.forEach(q => showAudio('w0:' + q.id));
  writings['w0:writing'] = { writing: w0.writing };
  byId('w0-write').innerHTML = `<p>${esc(w0.writing.ru)}</p><p class="small muted">Тема: <i>${esc(w0.writing.task)}</i></p>
    <textarea id="text-w0:writing" data-input="write" data-key="w0:writing" maxlength="3000" lang="en" spellcheck="false">${esc(rec('w0:writing').draft || '')}</textarea>
    <span class="small muted" id="count-w0:writing"></span>
    <div class="row"><button class="btn" data-act="placement" data-needs-words="w0:writing">Оценить уровень письма</button></div><div id="w0-feedback" class="stack"></div>`;
  countWrite('w0:writing');
  ctx = { w0 };
  paintPlacement();
}
function efLevel(score, bands) { return bands.find(([top]) => score <= top)?.[1] || 'C1'; }
function vocabEstimate(w0, ans) {
  const share = w0.vocab_bands.map((band, b) => {
    const items = w0.vocab.map((v, i) => [v, i]).filter(([v]) => v.b === b);
    let right = 0, wrong = 0;
    for (const [v, i] of items) { if (ans[i] === v.a) right++; else if (ans[i] >= 0) wrong++; }
    return Math.max(0, (right - wrong / 2) / items.length);
  });
  const core = 100 * Math.min(1, share[0] + 0.3); // первые 100 слов — служебные
  return Math.round(core + w0.vocab_bands.reduce((sum, band, b) => sum + share[b] * (band.to - band.from + 1), 0));
}
function paintVocab() {
  const w0 = ctx.w0, el = byId('vocab'), r = rec('w0:vocab'), ans = r.ans || {};
  if (!el) return;
  const i = w0.vocab.findIndex((_, k) => ans[k] === undefined);
  if (i < 0) {
    el.innerHTML = `<div class="note ok">Ты знаешь примерно <b>${r.estimate}</b> из ${w0.vocab_source.size}&nbsp;${plural(w0.vocab_source.size, 'слова', 'слов', 'слов')} разговорного ядра (оценка по 40 словам).</div>
      <div class="row"><button class="btn btn-sm" data-act="vocabAgain">Пройти заново</button></div>`;
    return;
  }
  const v = w0.vocab[i];
  el.innerHTML = `<div class="flash"><span class="small muted">${i + 1} из ${w0.vocab.length}</span><div class="big">${esc(v.w)}</div>
    <div class="row">${v.opts.map((o, j) => `<button class="btn" data-act="vocab" data-i="${i}" data-j="${j}">${esc(o)}</button>`).join('')}<button class="btn btn-link" data-act="vocab" data-i="${i}" data-j="-1">не знаю</button></div></div>`;
}
function paintPlacement() {
  paintVocab();
  const w0 = ctx.w0, result = rec('w0:writing').result, feedback = byId('w0-feedback'), summary = byId('w0-result');
  if (!summary) return;
  feedback.innerHTML = result ? `<div class="note ok">Уровень письма: <b>${esc(result.level)}</b>. ${esc(result.comment)}</div>
    <p class="small"><b>Сильное:</b> ${result.strengths.map(esc).join('; ')}</p><p class="small"><b>Слабое:</b> ${result.weaknesses.map(esc).join('; ')}</p>${result.mistakes.map(fixHtml).join('')}` : '';
  const ef = rec('w0:efset').score, vocab = rec('w0:vocab').estimate;
  const levels = [ef !== undefined ? efLevel(ef, w0.efset.bands) : null, result?.level].filter(Boolean);
  const order = ['A0', 'A1', 'A2', 'B1', 'B2', 'C1'];
  const low = levels.sort((a, b) => order.indexOf(a) - order.indexOf(b))[0];
  summary.innerHTML = `<h2>Итог замера</h2>
    <div class="chips"><span class="chip">EF SET: ${ef !== undefined ? `${ef} · ${efLevel(ef, w0.efset.bands)}` : '—'}</span><span class="chip">Письмо: ${result ? esc(result.level) : '—'}</span><span class="chip">Слова: ${vocab ? `≈${vocab} из ${w0.vocab_source.size}` : '—'}</span></div>
    ${low ? `<p>${order.indexOf(low) <= 1 ? 'Начинай с недели 1 и чаще бери второй час.' : low === 'A2' ? 'Начинай с недели 1; первый мир можно пройти вдвое быстрее.' : 'По плану тебе сразу в мир 4 — скажи, и соберу его раньше.'}</p>` : '<p class="muted">Пройди тест и письмо — здесь появится, с чего начинать.</p>'}
    <div class="row"><a class="btn btn-main" href="#w1d1">К неделе 1</a></div>`;
}

async function viewProgram(main, token) {
  const program = await content('program');
  if (token !== view) return;
  main.innerHTML = `<div class="head"><h1>Программа</h1><p class="lead">32 недели, 6 миров. Открыты недели 0 и 1, остальные добавляются по мере прохождения.</p></div>
    <section class="tile"><div class="row"><h2>Неделя 0 · Точка отсчёта</h2><span class="spacer"></span><a class="btn btn-sm" href="#start">Открыть</a></div></section>
    ${program.worlds.map(w => `<section class="tile"><span class="eyebrow">Мир ${w.n}${w.level ? ' · ' + esc(w.level) : ''}</span><h2>${esc(w.title)}</h2>
      <p class="small">После него: ${md(w.can)}.</p>${w.intro.length ? `<p class="small muted">${md(w.intro.join(' '))}</p>` : ''}
      ${w.gate ? `<p class="small"><b>Ворота:</b> ${md(w.gate)}</p>` : ''}
      <div class="week-list">${w.weeks.map(week => `<details><summary>Неделя ${week.n} · ${esc(week.title)} ${week.ready ? '<span class="badge ok">открыта</span>' : ''}</summary>
        <dl>${week.items.map(it => `<dt>${esc(it.k)}</dt><dd>${md(it.v)}</dd>`).join('')}</dl>
        ${week.ready ? `<div class="row"><a class="btn btn-sm btn-main" href="#week${week.n}">Открыть неделю</a></div>` : ''}</details>`).join('')}</div></section>`).join('')}`;
}

function viewCards(main) {
  const all = Object.values(state.cards);
  main.innerHTML = `<div class="head"><h1>Карточки</h1><p class="lead">Сначала скажи вслух по-английски, потом проверь себя.</p></div>
    <section class="tile"><div id="flash"></div></section>
    <section class="tile"><h2>Своя фраза</h2><p class="small muted">То, что захотелось сказать по-английски, но не получилось.</p>
      <label class="field">По-английски<input type="text" id="own-en" maxlength="200" lang="en"></label>
      <label class="field">По-русски<input type="text" id="own-ru" maxlength="200" data-enter="ownCard"></label>
      <div class="row"><button class="btn btn-sm" data-act="ownCard">Добавить</button></div></section>
    <section class="tile"><h2>Все карточки · ${all.length}</h2>${all.length ? all.sort((a, b) => a.due.localeCompare(b.due)).slice(0, 100).map(c =>
      `<div class="line">${sayLine(c.en)}<span class="spacer">${esc(c.en)} <span class="muted">— ${esc(c.ru)}</span></span><span class="small muted">${fmtDay(c.due)}</span></div>`).join('') : '<p class="muted">Карточки появятся после первого занятия.</p>'}</section>`;
  startFlash('flash', dueCards().slice(0, 30).map(([id]) => id));
}

async function viewProgress(main, token) {
  const week = await content('w01');
  if (token !== view) return;
  const days = [...Array(7)].map((_, k) => addDays(today(), k - 6)), top = Math.max(60, ...days.map(d => state.time[d] || 0));
  const total = Object.values(state.time).reduce((a, b) => a + b, 0), errors = Object.values(state.errors).sort((a, b) => b.upd - a.upd);
  main.innerHTML = `<div class="head"><h1>Прогресс</h1><p class="lead">Всего ${Math.round(total / 6) / 10} ч · серия ${streak()} ${plural(streak(), 'день', 'дня', 'дней')} · занятий ${week.days.filter(dayDone).length} из ${week.days.length}</p></div>
    <section class="tile"><h2>Минуты за неделю</h2><div class="bars">${days.map(d => `<div><span style="height:${Math.round((state.time[d] || 0) / top * 70)}px"></span>${state.time[d] || 0}<br>${fmtDay(d)}</div>`).join('')}</div></section>
    <section class="tile"><h2>Тогда и сейчас</h2><p class="small muted">Записи недели 0 хранятся на устройстве, где сделаны.</p>
      ${['q1', 'q2', 'q3'].map((q, i) => `<div class="stack" id="aud-w0:${q}"><p class="small muted">Вопрос ${i + 1}: записи пока нет.</p></div>`).join('')}
      <div class="row"><a class="btn btn-sm" href="#start">Неделя 0</a></div></section>
    <section class="tile"><h2>Банк ошибок · ${errors.length}</h2>${errors.length ? errors.slice(0, 30).map(fixHtml).join('') : '<p class="muted">Ошибки из разговоров и писем появятся здесь.</p>'}</section>
    <section class="tile"><h2>Голос озвучки</h2><label class="field">Скорость: <b id="rate-value">${state.settings.rate}</b><input type="range" min="0.6" max="1.1" step="0.05" value="${state.settings.rate}" data-input="rate"></label>
      <div class="row"><button class="btn btn-sm" data-act="say" data-text="Nice to meet you. Where are you from?">Прослушать пример</button></div></section>
    <p class="small muted" id="sync">${esc(syncText())}</p>`;
  ['q1', 'q2', 'q3'].forEach(q => showAudio('w0:' + q));
}

function viewPractice(main, id) {
  const p = PRACTICE[id];
  if (!p) { location.hash = 'today'; return; }
  ctx = null;
  main.innerHTML = `<div class="head">${crumbs('#today', 'Сегодня')}<span class="eyebrow">${p.group}</span><h1>${p.title}</h1></div><section class="tile"><div class="stack" id="body-practice"></div></section>`;
  talkShell(byId('body-practice'), 'practice:' + id, p);
}

/* ---------- переходы ---------- */
let view = 0;
function stopAll() {
  dialogRun++;
  synth?.cancel();
  if (listening) { listening.stop = true; listening.r.abort(); }
  if (recorder?.state === 'recording') recorder.stop();
}
async function render() {
  const token = ++view, route = location.hash.slice(1) || 'today', main = byId('main');
  stopAll();
  drawTabs(route);
  const day = route.match(/^w(\d+)d(\d)$/);
  try {
    if (day) await viewDay(main, token, +day[1], +day[2]);
    else if (route === 'start') await viewStart(main, token);
    else if (route === 'program') await viewProgram(main, token);
    else if (route === 'cards') viewCards(main);
    else if (route === 'progress') await viewProgress(main, token);
    else if (route.startsWith('practice-')) viewPractice(main, route.slice(9));
    else if (/^week\d+$/.test(route)) await viewWeek(main, token, +route.slice(4));
    else await viewToday(main, token);
  } catch (e) {
    console.error(e);
    if (token === view) main.innerHTML = '<div class="note bad">Не получилось открыть страницу. Проверь интернет и обнови.</div>';
  }
}

/* ---------- действия ---------- */
const ACTS = {
  say: el => say(el.dataset.text, { slow: !!el.dataset.slow, who: Number(el.dataset.who || 0) }),
  jump: el => byId('st-' + el.dataset.step)?.scrollIntoView({ behavior: 'smooth', block: 'start' }),
  done: el => { markDone(el.dataset.key); painters[el.dataset.key]?.(); if (ctx?.day?.kind === 'boss') painters[ctx.day.id + ':grade']?.(); },
  choose: el => { const k = el.dataset.key; setRec(k, { ans: { ...(rec(k).ans || {}), [el.dataset.i]: Number(el.dataset.j) } }); painters[k]?.(); bossReady(); },
  checkDict: el => {
    const k = el.dataset.key, input = byId(`d-${k}-${el.dataset.i}`);
    if (!input.value.trim()) { toast('Напиши, что слышишь.'); return; }
    setRec(k, { dict: { ...(rec(k).dict || {}), [el.dataset.i]: { typed: input.value.trim() } } });
    painters[k]?.();
    bossReady();
  },
  rate: el => {
    const video = el.closest('.step').querySelector('video');
    video.playbackRate = Number(el.dataset.rate);
    $$('[data-rate]', el.parentElement).forEach(b => b.classList.toggle('btn-main', b === el));
  },
  record: el => record(el.dataset.key, el, Number(el.dataset.seconds), seconds => {
    if (el.dataset.key.startsWith('w0:q')) setRec(el.dataset.key, { done: true, at: today(), seconds });
    if (el.dataset.fluency) {
      const k = el.dataset.fluency, took = { ...(rec(k).took || {}), [el.dataset.i]: seconds };
      setRec(k, { took });
      if (Object.keys(took).length >= Number(el.dataset.total)) markDone(k);
    }
  }),
  drillPick: el => { const s = drills[el.dataset.drill]; s.answer = Number(el.dataset.j); if (s.answer === s.current.i) s.ok++; paintDrill(el.dataset.drill); },
  drillNext: el => { const id = el.dataset.drill, s = drills[id]; s.round++; delete s.current; delete s.answer; paintDrill(id); if (s.current) say(s.current.pair[s.current.i]); },
  drillRestart: el => { const s = drills[el.dataset.drill]; Object.assign(s, { round: 0, ok: 0 }); delete s.current; delete s.answer; paintDrill(el.dataset.drill); },
  flashShow: el => { flashes[el.dataset.flash].shown = true; paintFlash(el.dataset.flash); const c = state.cards[flashes[el.dataset.flash].queue[0]]; if (c) say(c.en); },
  flashYes: el => answerFlash(el.dataset.flash, true),
  flashNo: el => answerFlash(el.dataset.flash, false),
  hint: el => { const field = byId('say-' + el.dataset.key); field.value = el.dataset.text.replace(/\s*…\s*$/, ' '); field.focus(); },
  mic: el => dictate(byId('say-' + el.dataset.key), el),
  send: el => send(el.dataset.key),
  translate: el => { const ru = el.closest('.bubble').querySelector('.ru'); ru.hidden = !ru.hidden; },
  restartTalk: el => { if (sending[el.dataset.key] !== undefined) return; resetRec(el.dataset.key); paintTalk(el.dataset.key); paintProgress(); },
  report: el => report(el.dataset.key, el),
  writeMark: el => writeMark(el.dataset.key, el),
  writeFinal: el => writeFinal(el.dataset.key, el),
  restartWrite: el => { const k = el.dataset.key; resetRec(k); byId('text-' + k).value = ''; paintWrite(k); paintProgress(); },
  playDialog: el => playDialog(ctx.day.listening.lines, !!el.dataset.slow),
  gradeBoss: el => gradeBoss(el),
  retakeBoss: () => { for (const s of REQUIRED.boss) resetRec(`${ctx.day.id}:${s}`); resetRec(ctx.day.id + ':complete'); render(); },
  saveEfset: () => {
    const value = Number(byId('efset').value);
    if (byId('efset').value === '' || !(value >= 0 && value <= 100)) { toast('Балл EF SET — число от 0 до 100.'); return; }
    setRec('w0:efset', { score: Math.round(value), done: true, at: today() });
    paintPlacement();
  },
  placement: async el => {
    const text = byId('text-w0:writing').value.trim();
    const data = await ai('placement', { text, efset: rec('w0:efset').score ?? null }, el);
    if (!data) return;
    setRec('w0:writing', { draft: text, result: data, done: true, at: today() });
    data.mistakes.forEach(m => addError(m, 'w0'));
    if (ctx?.w0) paintPlacement();
  },
  vocab: el => {
    const ans = { ...(rec('w0:vocab').ans || {}), [el.dataset.i]: Number(el.dataset.j) };
    const done = Object.keys(ans).length >= ctx.w0.vocab.length;
    setRec('w0:vocab', { ans, ...(done ? { done: true, at: today(), estimate: vocabEstimate(ctx.w0, ans) } : {}) });
    paintPlacement();
  },
  vocabAgain: () => { resetRec('w0:vocab'); paintPlacement(); },
  ownCard: () => {
    const en = byId('own-en').value.trim(), ru = byId('own-ru').value.trim();
    if (!en || !ru) { toast('Нужны обе строки.'); return; }
    if (!addCard(en, ru, 'own')) { toast('Такая карточка уже есть.'); return; }
    toast('Добавлено. Вернётся завтра.');
    viewCards(byId('main'));
  }
};
function bossReady() { if (ctx?.day?.kind === 'boss') painters[ctx.day.id + ':grade']?.(); }

function boot() {
  document.addEventListener('click', e => {
    const el = e.target.closest('[data-act]');
    if (!el) return;
    if (el.tagName === 'A') e.preventDefault();
    ACTS[el.dataset.act]?.(el);
    unlockSpeech(); // после действия: если оно само ничего не озвучило
  });
  document.addEventListener('input', e => {
    const el = e.target.closest('[data-input]');
    if (!el) return;
    if (el.dataset.input === 'write') { setRec(el.dataset.key, { draft: el.value }); countWrite(el.dataset.key); }
    if (el.dataset.input === 'rate') {
      state.settings = { rate: Number(el.value), upd: Date.now() };
      byId('rate-value').textContent = el.value;
      save();
    }
  });
  document.addEventListener('keydown', e => {
    const el = e.target.closest('[data-enter]');
    if (!el || e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
    if (el.tagName === 'TEXTAREA' && !window.matchMedia('(pointer: fine)').matches) return; // на телефоне Enter — новая строка
    e.preventDefault();
    if (el.dataset.enter === 'send') send(el.dataset.key);
    else if (el.dataset.enter === 'checkDict') el.parentElement.querySelector('[data-act="checkDict"]')?.click();
    else ACTS[el.dataset.enter]?.(el);
  });
  addEventListener('hashchange', () => { render(); window.scrollTo(0, 0); });
  addEventListener('online', () => push());
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') pull(); else push(); });
  if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
  render();
  pull();
}

if (REMOTE && !AUTH?.token) toLogin();
else boot();
