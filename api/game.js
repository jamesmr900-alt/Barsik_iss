// Vercel: рейтинг игры «Найди похожий» — участники, баллы, проценты «ответили так же», Match.
// Хранилище — тот же Upstash Redis, что и /api/learn (UPSTASH_REDIS_REST_URL/TOKEN или KV_REST_API_URL/TOKEN).
// Ключи:  g:nick  hash  ник(нижний регистр) → {"nick","name"}
//         g:ans:<образец>  hash  ник → выбор (артикул Maytoni или "-" = «ни один не похож»)
//         g:usr:<ник>      hash  образец → выбор
//         g:lb, g:lb:<день>  zset  ник → баллы;   g:cnt, g:cnt:<день>  hash  ник → число ответов
// Баллы: выбор из 4 — 1, свой вариант — 3, «ни один» — 0; +2, если ответили ≥3 других и больше половины из них выбрали то же.
// Один образец засчитывается человеку один раз (первый ответ).
// ТУРНИР (с T_START, по будням МСК, день 00:00–24:00; первый день — с 11:00): набор дня 40 образцов (+3 запасных на пропуски),
//   одинаковый для всех (t:set:<день> — список, первым присылает клиент). Сразу — только 1 / 3 / 0, бонус +2 — в конце дня всем
//   одинаково (ленивое подведение итогов при первом запросе следующего дня). Ключи t:*: t:ans:<день>:<обр> (ник → выбор),
//   t:usr:<день>:<ник> (обр → выбор | ~skip), t:skip:<день>, t:lb, t:lb:<день>, t:cnt, t:cnt:<день>, t:bon:<день>, t:fin:<день>,
//   t:log:<день> (все ответы — для выгрузки в Excel; {undo:1} — отмена предыдущего действия игрока), t:undo:<день> (ник → число отмен), t:fix:<id>, t:days. «Вне турнира» — прежние g:lb (сюда же — тренировка в выходные).
const URL_ = process.env.UPSTASH_REDIS_REST_URL || process.env.KV_REST_API_URL;
const TOKEN = process.env.UPSTASH_REDIS_REST_TOKEN || process.env.KV_REST_API_TOKEN;
const cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type', 'content-type': 'application/json' };
const J = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: cors });
const pipe = async cmds => {
  if (!cmds.length) return [];
  const r = await fetch(URL_ + '/pipeline', { method: 'POST', headers: { authorization: 'Bearer ' + TOKEN, 'content-type': 'application/json' }, body: JSON.stringify(cmds) });
  if (!r.ok) throw new Error('redis ' + r.status);
  return (await r.json()).map(x => x.result);
};
const day = (t = Date.now()) => new Date(t).toLocaleDateString('sv-SE', { timeZone: 'Europe/Moscow' });   // 2026-12-03 по Москве
const T_START = Date.parse(process.env.T_START || '2026-12-10T11:00:00+03:00'), T_END = Date.parse(process.env.T_END || '2026-12-17T18:00:00+03:00');   // окончание — решение организатора: 17.12.2026 18:00 МСК
const N_DAY = 40, N_SKIP = 3, N_PHOTO = 7;   // + до 7 замен «фото не загрузилось» (не тратят пропуски)
const SERVICE = v => v === '~skip' || v === '~photo';
const wd = (t = Date.now()) => new Date(t + 3 * 3600e3).getUTCDay();   // день недели по Москве: 0 — вс, 6 — сб
function tour(t = Date.now()) {
  const d = day(t);
  if (t < T_START) return { active: false, reason: 'before', day: d, start: T_START, end: T_END };
  if (t >= T_END) return { active: false, reason: 'after', day: d, end: T_END };
  if (wd(t) === 0 || wd(t) === 6) return { active: false, reason: 'weekend', day: d, end: T_END };
  return { active: true, day: d, friday: wd(t) === 5, end: T_END, lastDay: day(T_END) === d };
}
// итоги прошедших турнирных дней: +2 тем, чей выбор совпал с большинством (≥3 других ответивших, больше половины — то же)
async function finalize() {
  const today = day(); const [days] = await pipe([['SMEMBERS', 't:days']]);
  for (const d of (days || []).filter(x => x < today || Date.now() >= T_END).sort()) {   // после окончания турнира подводится и последний день
    const [lock] = await pipe([['SET', 't:fin:' + d, Date.now(), 'NX']]); if (!lock) continue;
    const [raw] = await pipe([['GET', 't:set:' + d]]); let set = []; try { set = JSON.parse(raw) || []; } catch (e) { }
    const bon = {};
    for (let i = 0; i < set.length; i += 50) {
      const res = await pipe(set.slice(i, i + 50).map(r => ['HGETALL', `t:ans:${d}:${r}`]));
      res.forEach(a => { const P = pairs(a), L = Object.entries(P);
        for (const [n, c] of L) { if (c === '-' || SERVICE(c)) continue; const oth = L.filter(([m, v]) => m !== n && !SERVICE(v)); const same = oth.filter(([, v]) => v === c).length;
          if (oth.length >= 3 && same / oth.length > 0.5) bon[n] = (bon[n] || 0) + 2; } });
    }
    const cmds = []; for (const n in bon) cmds.push(['ZINCRBY', 't:lb', bon[n], n], ['ZINCRBY', 't:lb:' + d, bon[n], n], ['HSET', 't:bon:' + d, n, bon[n]]);
    if (cmds.length) await pipe(cmds);
  }
}
// «Вернуться к предыдущему»: отменить последнее действие игрока за день (ответ, пропуск, замену фото).
// Ищем по t:log:<день> с конца; запись {undo:1} гасит предыдущее действие того же игрока. Баллы откатываются, образец снова не пройден.
const N_UNDO = 3, UNDO_MS = 120e3;   // до 3 отмен в день, только последнее действие и не позже 2 минут
async function lastAct(d, me, ref) {
  const [raw] = await pipe([['LRANGE', 't:log:' + d, 0, -1]]); let pend = 0;
  for (let i = (raw || []).length - 1; i >= 0; i--) {
    let e; try { e = JSON.parse(raw[i]); } catch (x) { continue; } if (e.nick !== me) continue;
    if (e.undo) { pend++; continue; } if (pend) { pend--; continue; }
    if (!ref || e.ref === ref) return e;
  }
  return null;
}
async function undoAct(d, me, e, why) {
  const cmds = [['HDEL', `t:usr:${d}:${me}`, e.ref], ['RPUSH', 't:log:' + d, JSON.stringify({ nick: me, ref: e.ref, undo: 1, why: why || '', t: Date.now() })]];
  if (e.skip) cmds.push(['HINCRBY', 't:skip:' + d, me, -1]);
  else if (e.photo) cmds.push(['HINCRBY', 't:photo:' + d, me, -1]);
  else {
    cmds.push(['HDEL', `t:ans:${d}:${e.ref}`, me], ['ZINCRBY', 't:lb', -(+e.pts || 0), me], ['ZINCRBY', 't:lb:' + d, -(+e.pts || 0), me], ['HINCRBY', 't:cnt', me, -1], ['HINCRBY', 't:cnt:' + d, me, -1]);
    const [g] = await pipe([['HGET', 'g:usr:' + me, e.ref]]);
    if (g === e.choice) cmds.push(['HDEL', 'g:usr:' + me, e.ref], ['HDEL', 'g:ans:' + e.ref, me]);     // Match: только если записано этим ответом турнира
  }
  await pipe(cmds);
  return { ref: e.ref, kind: e.skip ? 'skip' : e.photo ? 'photo' : 'answer', points: e.skip || e.photo ? 0 : -(+e.pts || 0) };
}
// разовые исправления по просьбе организатора (выполняются один раз, замок t:fix:<id>)
const FIXES = [{ id: '2026-12-10:kukuruznik', d: '2026-12-10', nick: 'кукурузник', ref: 'ext:odeonlightrussia-35329af7', why: 'ошибочный клик, откат по просьбе организатора' }];
async function fixes() {
  for (const f of FIXES) {
    const [lock] = await pipe([['SET', 't:fix:' + f.id, Date.now(), 'NX']]); if (!lock) continue;
    const e = await lastAct(f.d, f.nick, f.ref); if (e && !e.undo) await undoAct(f.d, f.nick, e, f.why);
  }
}
const key = s => String(s || '').trim().toLowerCase().slice(0, 24);
const pairs = a => { const o = {}; for (let i = 0; a && i < a.length; i += 2) o[a[i]] = a[i + 1]; return o; };
const NICK = /^[A-Za-zА-Яа-яЁё0-9_.\- ]{2,24}$/, NAME = /^[A-Za-zА-Яа-яЁё\-' ]{2,40}$/;

async function profiles(nicks) {
  if (!nicks.length) return {};
  const [raw] = await pipe([['HMGET', 'g:nick', ...nicks]]);
  const o = {}; nicks.forEach((n, i) => { try { o[n] = JSON.parse(raw[i]); } catch (e) { o[n] = { nick: n, name: '' }; } }); return o;
}
async function board(z, c, me) {
  // места «плотные»: у равных баллов одно место (может быть два первых, три вторых…)
  const [all] = await pipe([['ZREVRANGE', z, 0, -1, 'WITHSCORES']]);
  const L = []; let place = 0, prev = null;
  for (let i = 0; i < (all || []).length; i += 2) { const sc = +all[i + 1]; if (sc !== prev) { place++; prev = sc; } L.push({ n: all[i], s: sc, place }); }
  const top = L.slice(0, 10), mine = me ? L.find(x => x.n === me) : null;
  const ids = [...new Set([...top.map(x => x.n), ...(mine ? [me] : [])])];
  const [cnt] = ids.length ? await pipe([['HMGET', c, ...ids]]) : [[]];
  const cn = {}; ids.forEach((n, i) => cn[n] = +cnt[i] || 0);
  const pr = await profiles(ids);
  const row = x => ({ place: x.place, nick: pr[x.n].nick, name: pr[x.n].name, points: x.s, answers: cn[x.n], me: x.n === me });
  const third = L.find(x => x.place === 3) || null;
  return { top: top.map(row), me: mine ? row(mine) : null, third: third ? third.s : null, players: L.length };
}

export async function OPTIONS() { return new Response(null, { headers: cors }); }

export async function GET(req) {
  if (!URL_ || !TOKEN) return J({ storage: false });
  const q = new URL(req.url).searchParams, me = key(q.get('nick'));
  try {
    await finalize(); await fixes();
    if (q.get('op') === 'day') {     // состояние турнира для игрока: набор дня, что уже пройдено, пропуски, бонус за прошлый турнирный день
      const T = tour(), d = T.day;
      const [setRaw, mineRaw, skips, days, swaps] = await pipe([['GET', 't:set:' + d], ['HGETALL', `t:usr:${d}:${me || '~'}`], ['HGET', 't:skip:' + d, me || '~'], ['SMEMBERS', 't:days'], ['HGET', 't:photo:' + d, me || '~']]);
      const last = (days || []).filter(x => x < d).sort().pop(); let lastBon = null;
      if (last && me) { const [b, pts] = await pipe([['HGET', 't:bon:' + last, me], ['ZSCORE', 't:lb:' + last, me]]); lastBon = { day: last, bonus: +b || 0, points: pts == null ? null : +pts }; }
      const M = pairs(mineRaw);
      const undos = me ? +((await pipe([['HGET', 't:undo:' + d, me]]))[0]) || 0 : 0;
      return J({ tour: T, undos, nUndo: N_UNDO, set: setRaw ? JSON.parse(setRaw) : null, done: Object.keys(M), answered: Object.values(M).filter(v => !SERVICE(v)).length, skips: +skips || 0, swaps: +swaps || 0, nDay: N_DAY, nSkip: N_SKIP, nPhoto: N_PHOTO, last: lastBon });
    }
    if (q.get('op') === 'final') {     // итоговая таблица турнира целиком (после окончания; до него — текущее положение)
      const [all] = await pipe([['ZREVRANGE', 't:lb', 0, -1, 'WITHSCORES']]); const L = []; let place = 0, prev = null;
      for (let i = 0; i < (all || []).length; i += 2) { const sc = +all[i + 1]; if (sc !== prev) { place++; prev = sc; } L.push({ n: all[i], s: sc, place }); }
      const ids = L.map(x => x.n), [cnt] = ids.length ? await pipe([['HMGET', 't:cnt', ...ids]]) : [[]], pr = await profiles(ids);
      return J({ tour: tour(), end: T_END, rows: L.map((x, i) => ({ place: x.place, nick: pr[x.n].nick, name: pr[x.n].name, points: x.s, answers: +cnt[i] || 0, me: x.n === me })) });
    }
    if (q.get('op') === 'export') {    // выгрузка для организатора: все действия турнира по дням (ответ, пропуск, замена фото, отмена) + профили
      const K = process.env.EXPORT_KEY || process.env.FEEDBACK_KEY; if (K && q.get('key') !== K) return J({ error: 'нужен ключ' }, 403);
      const [days] = await pipe([['SMEMBERS', 't:days']]); const D = (days || []).sort(), out = {};
      for (const d of D) { const [log, set, bon] = await pipe([['LRANGE', 't:log:' + d, 0, -1], ['GET', 't:set:' + d], ['HGETALL', 't:bon:' + d]]);
        out[d] = { log: (log || []).map(x => { try { return JSON.parse(x); } catch (e) { return null; } }).filter(Boolean), set: set ? JSON.parse(set) : [], bonus: pairs(bon) }; }
      // до 14.12 показанные варианты в лог турнира не писались — берём их из памяти аналогов (тот же ответ: образец, выбор, время ±15 с)
      const [lr] = await pipe([['LRANGE', 'maytoni:analog_picks', 0, 49999]]); const G = {};
      for (const x of lr || []) { let p; try { p = JSON.parse(x); } catch (e) { continue; } if (p.src !== 'game' || !p.refArt || !Array.isArray(p.shown)) continue; (G[p.refArt] || (G[p.refArt] = [])).push(p); }
      for (const d in out) for (const e of out[d].log) { if (e.undo || e.skip || e.photo || e.shown) continue;
        const c = (G[e.ref] || []).filter(p => (p.chosen || '-') === e.choice && Math.abs((p.t || 0) - e.t) < 15000).sort((a, b) => Math.abs(a.t - e.t) - Math.abs(b.t - e.t))[0];
        if (c) { e.shown = c.shown.slice(0, 4); const i = e.choice && e.choice !== '-' && !e.own ? e.shown.indexOf(e.choice) : -1; e.pos = i >= 0 ? i + 1 : 0; e.shownFrom = 'learn'; } }
      const nicks = [...new Set(Object.values(out).flatMap(o => o.log.map(e => e.nick)))], pr = await profiles(nicks);
      return J({ end: T_END, days: out, players: pr });
    }
    if (q.get('op') === 'done') {    // какие из образцов (набор дня) человек уже оценил — прогресс не теряется при смене устройства / очистке браузера
      const refs = String(q.get('refs') || '').split(',').filter(Boolean).slice(0, 40);
      if (!me || !refs.length) return J({ done: [] });
      const [v] = await pipe([['HMGET', 'g:usr:' + me, ...refs]]);
      return J({ done: refs.filter((r, i) => v[i] != null) });
    }
    if (q.get('op') === 'match') {
      if (!me) return J({ match: [] });
      const [mine] = await pipe([['HGETALL', 'g:usr:' + me]]);
      const M = pairs(mine), refs = Object.keys(M).slice(-1500), T = {};
      for (let i = 0; i < refs.length; i += 200) {
        const res = await pipe(refs.slice(i, i + 200).map(r => ['HGETALL', 'g:ans:' + r]));
        res.forEach((a, j) => { const ref = refs[i + j], P = pairs(a); for (const n in P) { if (n === me) continue; const t = T[n] || (T[n] = [0, 0]); t[0]++; if (P[n] === M[ref]) t[1]++; } });
      }
      const L = Object.entries(T).filter(([, t]) => t[0] >= 10).sort((a, b) => b[1][1] / b[1][0] - a[1][1] / a[1][0] || b[1][0] - a[1][0]).slice(0, 3);
      const pr = await profiles(L.map(x => x[0]));
      return J({ mine: refs.length, match: L.map(([n, t]) => ({ nick: pr[n].nick, name: pr[n].name, common: t[0], same: t[1], pct: Math.round(t[1] * 100 / t[0]) })) });
    }
    const T = tour(), d = T.day; const [days] = await pipe([['SMEMBERS', 't:days']]);
    const td = (days || []).filter(x => x <= d).sort().pop() || d;     // в выходные «Сегодня» — последний турнирный день
    const [today, all, out] = await Promise.all([board('t:lb:' + td, 't:cnt:' + td, me), board('t:lb', 't:cnt', me), board('g:lb', 'g:cnt', me)]);
    return J({ day: d, tour: T, todayDay: td, today, all, out });
  } catch (e) { return J({ error: e.message }, 502); }
}

export async function POST(req) {
  if (!URL_ || !TOKEN) return J({ ok: false, storage: false }, 501);
  let b; try { b = await req.json(); } catch (e) { return J({ ok: false }, 400); }
  try {
    await finalize(); await fixes();
    if (b.op === 'set') {      // набор дня: первый присланный список становится общим для всех
      const T = tour(); if (!T.active) return J({ ok: false, tour: T });
      const L = (Array.isArray(b.set) ? b.set : []).map(x => String(x).slice(0, 80)).slice(0, N_DAY + N_SKIP + N_PHOTO);
      if (L.length < 10) return J({ ok: false }, 400);
      await pipe([['SET', 't:set:' + T.day, JSON.stringify(L), 'NX'], ['SADD', 't:days', T.day]]);
      const [raw] = await pipe([['GET', 't:set:' + T.day]]); return J({ ok: true, set: JSON.parse(raw) });
    }
    if (b.op === 'tundo') {     // «Вернуться к предыдущему»
      const T = tour(), d = T.day, me = key(b.nick);
      if (!T.active) return J({ ok: false, error: 'Турнир сейчас не идёт' }, 409);
      const [prof, used] = await pipe([['HGET', 'g:nick', me], ['HGET', 't:undo:' + d, me]]);
      if (!prof) return J({ ok: false, error: 'Сначала представьтесь' }, 403);
      if ((+used || 0) >= N_UNDO) return J({ ok: false, error: 'Возвраты на сегодня закончились' }, 409);
      const e = await lastAct(d, me);
      if (!e) return J({ ok: false, error: 'Нечего возвращать' }, 409);
      if (Date.now() - (+e.t || 0) > UNDO_MS) return J({ ok: false, error: 'Вернуться можно только к последнему образцу и в течение 2 минут' }, 409);
      const r = await undoAct(d, me, e, 'кнопка');
      const [u] = await pipe([['HINCRBY', 't:undo:' + d, me, 1]]);
      return J(Object.assign({ ok: true, undos: +u }, r));
    }
    if (b.op === 'tans' || b.op === 'tskip' || b.op === 'tswap') {      // ответ / пропуск / замена образца без фото
      const T = tour(), d = T.day, me = key(b.nick), ref = String(b.ref || '').slice(0, 80);
      if (!T.active) return J({ ok: false, tour: T, error: 'Турнир сейчас не идёт' }, 409);
      const [prof, setRaw, mineRaw, skips, swaps] = await pipe([['HGET', 'g:nick', me], ['GET', 't:set:' + d], ['HGETALL', `t:usr:${d}:${me}`], ['HGET', 't:skip:' + d, me], ['HGET', 't:photo:' + d, me]]);
      if (!prof) return J({ ok: false, error: 'Сначала представьтесь' }, 403);
      let set = []; try { set = JSON.parse(setRaw) || []; } catch (e) { }
      if (!set.includes(ref)) return J({ ok: false, error: 'Образца нет в наборе дня' }, 400);
      const M = pairs(mineRaw), answered = Object.values(M).filter(v => !SERVICE(v)).length;
      if (M[ref] != null) return J({ ok: true, repeat: true, points: 0, answered, skips: +skips || 0 });
      if (b.op === 'tswap') {
        if ((+swaps || 0) >= N_PHOTO) return J({ ok: false, error: 'Замены закончились — используйте «Пропустить»', swaps: N_PHOTO }, 409);
        const r = await pipe([['HSET', `t:usr:${d}:${me}`, ref, '~photo'], ['HINCRBY', 't:photo:' + d, me, 1], ['RPUSH', 't:log:' + d, JSON.stringify({ nick: me, ref, photo: 1, t: Date.now() })]]);
        return J({ ok: true, swaps: +r[1], answered, skips: +skips || 0 });
      }
      if (b.op === 'tskip') {
        if ((+skips || 0) >= N_SKIP) return J({ ok: false, error: 'Пропуски закончились', skips: N_SKIP }, 409);
        const r = await pipe([['HSET', `t:usr:${d}:${me}`, ref, '~skip'], ['HINCRBY', 't:skip:' + d, me, 1], ['RPUSH', 't:log:' + d, JSON.stringify({ nick: me, ref, skip: 1, t: Date.now() })]]);
        return J({ ok: true, skips: +r[1], answered });
      }
      if (answered >= N_DAY) return J({ ok: false, error: 'Набор дня пройден', answered }, 409);
      const none = !b.choice || b.choice === '-', choice = none ? '-' : String(b.choice).slice(0, 40), own = !!b.own && !none;
      const [others] = await pipe([['HGETALL', `t:ans:${d}:${ref}`]]);
      const O = pairs(others); delete O[me]; const ov = Object.values(O).filter(v => !SERVICE(v));
      const n = ov.length, same = ov.filter(v => v === choice).length, pts = none ? 0 : own ? 3 : 1;
      const res = await pipe([['HSET', `t:ans:${d}:${ref}`, me, choice], ['HSET', `t:usr:${d}:${me}`, ref, choice],
        ['ZINCRBY', 't:lb', pts, me], ['ZINCRBY', 't:lb:' + d, pts, me], ['HINCRBY', 't:cnt', me, 1], ['HINCRBY', 't:cnt:' + d, me, 1], ['SADD', 't:days', d],
        ['HSETNX', 'g:ans:' + ref, me, choice], ['HSETNX', 'g:usr:' + me, ref, choice],      // для Match
        ['RPUSH', 't:log:' + d, JSON.stringify({ nick: me, ref, choice, own: own ? 1 : 0, pts, t: Date.now(), shown: Array.isArray(b.shown) ? b.shown.slice(0, 4).map(x => String(x).slice(0, 40)) : undefined, pos: b.pos != null ? +b.pos || 0 : undefined })]]);
      return J({ ok: true, points: pts, others: n, same, total: +res[2], answered: answered + 1, skips: +skips || 0 });
    }
    if (b.op === 'reg') {      // ник уникален; тот же ник + то же имя — вход с другого устройства
      const nick = String(b.nick || '').trim(), name = String(b.name || '').trim().replace(/\s+/g, ' ');
      if (!NICK.test(nick) || !NAME.test(name) || name.split(' ').length < 2) return J({ ok: false, error: 'Нужны имя, фамилия и ник (2–24 знака)' }, 400);
      const k = key(nick), [set] = await pipe([['HSETNX', 'g:nick', k, JSON.stringify({ nick, name })]]);
      if (!set) { const [cur] = await pipe([['HGET', 'g:nick', k]]); const c = JSON.parse(cur); if (c.name.toLowerCase() !== name.toLowerCase()) return J({ ok: false, error: `Ник «${c.nick}» уже занят — придумайте другой` }, 409); return J({ ok: true, nick: c.nick, name: c.name, back: true }); }
      return J({ ok: true, nick, name });
    }
    if (b.op === 'ans') {
      if (tour().active) return J({ ok: true, training: true, points: 0 });     // во время турнира свободная игра — тренировка без баллов
      const me = key(b.nick), ref = String(b.ref || '').slice(0, 80), none = !b.choice || b.choice === '-', choice = none ? '-' : String(b.choice).slice(0, 40);
      if (!me || !ref) return J({ ok: false }, 400);
      const d = day(), [prof, prev, others] = await pipe([['HGET', 'g:nick', me], ['HGET', 'g:usr:' + me, ref], ['HGETALL', 'g:ans:' + ref]]);
      if (!prof) return J({ ok: false, error: 'Сначала представьтесь' }, 403);
      const O = pairs(others); delete O[me];
      const n = Object.keys(O).length, same = Object.values(O).filter(v => v === choice).length;
      if (prev != null) return J({ ok: true, repeat: true, points: 0, others: n, same });
      const base = none ? 0 : b.own ? 3 : 1, bonus = !none && n >= 3 && same / n > 0.5 ? 2 : 0, pts = base + bonus;
      const cmds = [['HSET', 'g:ans:' + ref, me, choice], ['HSET', 'g:usr:' + me, ref, choice], ['HINCRBY', 'g:cnt', me, 1], ['HINCRBY', 'g:cnt:' + d, me, 1], ['EXPIRE', 'g:cnt:' + d, 172800],
        ['ZINCRBY', 'g:lb', pts, me], ['ZINCRBY', 'g:lb:' + d, pts, me], ['EXPIRE', 'g:lb:' + d, 172800]];
      const res = await pipe(cmds);
      return J({ ok: true, points: pts, base, bonus, others: n, same, total: +res[5] });
    }
    return J({ ok: false }, 400);
  } catch (e) { return J({ ok: false, error: e.message }, 502); }
}
