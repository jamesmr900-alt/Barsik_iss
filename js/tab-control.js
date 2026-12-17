/* Вкладка «Управление»: подбор способа управления и оборудования (драйверы, диммеры, контроллеры, блоки питания, DALI, ZigBee, Wi-Fi, RF, TRIAC)
   на движке конфигуратора управления Maytoni (aurivio.github.io/smart-led). Источники берутся из КП или рабочего варианта. */
(function () {
  'use strict';
  const { $, esc, rub } = MTUI;
  const CB = window.MaytoniCtl;
  const el = document.querySelector('section[data-p="ctl"]'); if (!el) return;
  const E = window.MaytoniEngine; if (!E) { el.innerHTML = '<div class="card">Модуль управления не загрузился.</div>'; return; }
  /* Протоколы: подбор по одному протоколу; «не знаю» — окно с наводящими вопросами, по ответам — рекомендуемый протокол. */
  const PROTOS = [['ZIGBEE', 'ZigBee'], ['WIFI', 'Wi-Fi'], ['DALI', 'DALI'], ['TRIAC', 'TRIAC'], ['RF', 'RF (пульт)'], ['PUSH', 'Push-dim (кнопка)']];
  const PNAME = Object.fromEntries(PROTOS.concat([['BT', 'Bluetooth']]));
  const COST = ['TRIAC', 'PUSH', 'RF', 'WIFI', 'ZIGBEE', 'DALI'];       // от дешёвого к дорогому — при равенстве рекомендуется самый бюджетный
  el.innerHTML = `
  <div class="card"><h3>Протокол управления</h3>
    <div class="row" style="align-items:flex-end;gap:12px">
      <label style="min-width:280px">Протокол<select id="ctProto"><option value="">не знаю — подобрать по вопросам</option>${PROTOS.map(([k, t]) => `<option value="${k}">${t}</option>`).join('')}</select></label>
      <button class="b ghost" id="ctAsk">Ответить на вопросы</button>
      <span class="mute" id="ctRec"></span>
    </div>
    <div class="mute" style="margin-top:6px">Bluetooth подключается сам для треков 48 В MIX (Axity, Basity, Radity Dim Smart), если остальное — на Wi-Fi. Протокол можно поменять и после подбора.</div></div>
  <div class="card"><h3>Источники света</h3>
    <div class="row" style="margin-bottom:8px"><button class="b ghost" id="ctFromKp">Взять из КП / рабочего варианта</button><span class="mute" id="ctMsg">Светильники, ленты и треки группируются по помещениям. Тип питания берётся из таблицы драйверов: CC — драйвер тока; CV 12/24 В — диммер или блок питания DALI/TRIAC, а не драйвер; DOB (драйвер на плате) — диммируется TRIAC, если это указано в характеристиках, иначе только вкл/выкл реле нужного протокола.</span></div>
    <div class="scroll" style="max-height:none"><table class="t" id="ctTab"></table></div>
    <div class="row" style="margin-top:10px"><button class="b" id="ctGo">Подобрать управление</button></div></div>
  <div id="ctOut"></div>
  <div id="ctQ" style="position:fixed;inset:0;z-index:9000;background:rgba(20,20,20,.45);display:none;align-items:center;justify-content:center">
    <div class="card" style="max-width:560px;width:calc(100% - 32px);margin:0;max-height:90vh;overflow:auto">
      <div class="row" style="justify-content:space-between"><span class="mute" id="ctQn"></span><button class="b ghost sm" id="ctQx">✕</button></div>
      <div id="ctQb"></div>
      <div class="row" style="margin-top:12px;justify-content:space-between"><button class="b ghost" id="ctQback">← Назад</button><span><button class="b ghost" id="ctQskip">Пропустить</button> <button class="b" id="ctQnext">Дальше</button></span></div>
    </div></div>`;
  let sources = [], rooms = [], tracks = [], eqRows = [], DRV = {};
  fetch('data/drivers.json?v=' + (window.ASSET_V || '')).then(r => r.ok ? r.json() : {}).then(d => { DRV = d; CB.setDrivers(d); }).catch(() => {});
  const fromRows = rows => { const r = CB.fromRows(rows); sources = r.sources; rooms = r.rooms; };
  const optionFor = k => CB.optionFor(k, params(k)), pushify = eq => CB.pushify(eq);
  const FEAT = [['dim', 'яркость'], ['cct', 'оттенок белого'], ['rgb', 'цвет']];
  function drawSrc() {
    if (!sources.length) { $('#ctTab').innerHTML = '<tr><td class="mute">Нажмите «Взять из КП» — или сначала соберите КП на других вкладках.</td></tr>'; return; }
    let h = '<tr><th>Помещение</th><th>Источник</th><th>Тип</th><th class="num">Шт / м</th><th class="num">Вт на шт / Вт/м</th><th class="num">Ток, мА</th><th>Что регулировать</th></tr>';
    let compHead = false;
    sources.forEach((s, i) => {
      const isStrip = s.kind.startsWith('strip_');
      if (s.kind === 'comp') {
        if (!compHead) { compHead = true; h += `<tr><td colspan="7" style="background:#f6f4ef"><b>Комплектующие</b> — не светятся (шинопроводы, крепления, заглушки, профили, коннекторы…): управление к ним не подбирается. Если позиция светится — смените тип.</td></tr>`; }
        h += `<tr class="mute"><td>${esc(s.room)}</td><td>${MTUI.img(MT.get(s.a), 30)} ${esc(s.name)}</td>
        <td><select data-i="${i}" data-f="kind">${Object.entries(E.KINDS).map(([k, v]) => `<option value="${k}"${k === s.kind ? ' selected' : ''}>${esc(v.label)}</option>`).join('')}</select></td>
        <td class="num">${s.units}</td><td class="num">—</td><td class="num">—</td><td>—</td></tr>`;
        return;
      }
      h += `<tr><td>${esc(s.room)}</td><td>${MTUI.img(MT.get(s.a), 30)} ${esc(s.name)}</td>
        <td><select data-i="${i}" data-f="kind">${Object.entries(E.KINDS).map(([k, v]) => `<option value="${k}"${k === s.kind ? ' selected' : ''}>${esc(v.label)}</option>`).join('')}</select></td>
        <td class="num"><input data-i="${i}" data-f="${isStrip ? 'length' : 'units'}" value="${isStrip ? s.length : s.units}" style="width:60px">${s.kind === 'track24' ? `<div class="mute" style="font-size:11px">линий: <input data-i="${i}" data-f="lines" value="${s.lines || 1}" style="width:34px"></div>` : ''}</td>
        <td class="num"><input data-i="${i}" data-f="${isStrip ? 'wpm' : 'unitPower'}" value="${isStrip ? s.wpm : s.unitPower}" style="width:60px"></td>
        <td class="num">${isStrip ? '—' : `<input data-i="${i}" data-f="current" value="${s.current}" style="width:60px" placeholder="?">`}</td>
        <td>${FEAT.map(([k, t]) => `<label style="flex-direction:row;align-items:center;gap:3px;color:var(--ink);display:inline-flex;margin-right:6px"><input type="checkbox" data-i="${i}" data-feat="${k}" ${s.features.includes(k) ? 'checked' : ''} style="width:auto">${t}</label>`).join('')}</td></tr>`;
    });
    if (tracks.length) h += `<tr><td colspan="7" style="background:#f6f4ef"><b>Трековые системы в проекте</b> — светильники на них учтены выше строками «трек»: ${tracks.map(t => `${esc(t.room)}: ${esc(t.c.replace(/^Магнитная трековая система\s*/i, ''))}${t.m ? ' — шинопровод ' + +t.m.toFixed(1) + ' м' : ''}${t.n ? ', светильников ' + t.n : ''}`).join('; ')}${sources.some(s => s.analogs) ? '. Светильники Exility / Exility X при управлении DALI или ZigBee заменяются на управляемые аналоги (DD2 — DALI, DSZ — ZigBee).' : ''}</td></tr>`;
    $('#ctTab').innerHTML = h;
    $('#ctTab').querySelectorAll('[data-f]').forEach(x => x.onchange = () => { const s = sources[+x.dataset.i]; s[x.dataset.f] = x.value;
      if (x.dataset.f === 'kind') { if (x.value === 'comp') s.features = []; else if (!s.features.length) s.features = (E.KINDS[x.value].feats || ['onoff']).filter(f => f === 'onoff' || f === 'dim'); drawSrc(); } });
    $('#ctTab').querySelectorAll('[data-feat]').forEach(x => x.onchange = () => { const s = sources[+x.dataset.i]; s.features = ['onoff', ...FEAT.map(f => f[0]).filter(k => k === x.dataset.feat ? x.checked : s.features.includes(k))]; });
  }
  /* ---------- Вопросы для «не знаю протокол» ---------- */
  let ans = {}, rec = null, recWhy = '', cur = null;
  /** Чем управляют (галочки): DALI — панели / смартфон / голос; ZigBee — панели (хаб и приложение есть всегда). По умолчанию ничего не отмечено — только то, что человек выбрал сам (в анкете или галочкой). */
  let dl = null;
  const dlInit = () => { const h = ans.how || []; dl = { wall: h.includes('wall'), phone: h.includes('phone') || h.includes('auto'), voice: h.includes('voice') }; return dl; };
  const dlControls = () => { const d = dl || dlInit(); return ['wall', 'phone', 'voice'].filter(k => d[k]); };
  /** Что даёт выбор: ничего → только исполнительные устройства; только панели → 721008; только смартфон → 721010; голос или панели + смартфон → 721008 + 721005 на каждое помещение (+ блок 24 В). */
  const dlText = () => { const d = dl || dlInit(); return !d.wall && !d.phone && !d.voice ? 'только исполнительные устройства — мастер-контроллер и панели не подбираются' : d.voice || (d.wall && d.phone) ? '721008 + конвертер 721005 на каждое помещение (с блоком 24 В 821027)' : d.phone ? 'SMART 721010 (+ блок 821015) — только приложение' : '721008 + настенные панели DALI'; };
  const zgText = () => (dl || dlInit()).wall ? 'хаб + настенные панели ZigBee DRC035 + исполнительные устройства' : 'хаб + исполнительные устройства (управление из приложения); панели — по галочке';
  const Q = [
    { id: 'how', multi: true, q: 'Как вы хотите включать и регулировать свет каждый день?', hint: 'Можно выбрать несколько.',
      o: [['wall', 'Выключатель или поворотный диммер на стене'], ['remote', 'Пульт'], ['phone', 'Смартфон'], ['voice', 'Голосом (Алиса, Маруся, Siri…)'], ['auto', 'Автоматически: датчики, расписание']] },
    { id: 'eco', q: 'Есть ли уже умный дом или умная колонка?',
      o: [['yandex', 'Яндекс (Алиса)'], ['sber', 'Сбер (Салют)'], ['apple', 'Apple Home'], ['ha', 'Home Assistant'], ['pro', 'Система от интегратора (KNX, Wiren Board и т. п.)'], ['none', 'Нет']],
      skip: () => !smartWanted() },
    { id: 'wires', q: 'Можно ли ещё проложить провода в стенах и потолке?', hint: 'DALI нужны 2 дополнительных провода к каждому светильнику или блоку питания.',
      o: [['yes', 'Да, стены открыты'], ['no', 'Нет, ремонт готов']] },
    { id: 'scale', q: 'Сколько света нужно управлять?', o: [['room', 'Одна комната, 1–3 группы'], ['flat', 'Квартира'], ['house', 'Большой дом, много групп']] },
    { id: 'group', q: 'Сколько светильников будет включаться и регулироваться вместе, одной группой?', hint: 'Группа — светильники, которые всегда горят одинаково: например, все споты в гостиной.',
      o: [['s', 'До 10'], ['m', '10–64'], ['l', 'Больше 64']] },
    { id: 'color', q: 'Нужно ли менять цвет света?', o: [['dim', 'Нет, только яркость'], ['cct', 'Тёплый ↔ холодный белый'], ['rgb', 'Цветной (RGB)']] },
    { id: 'offline', q: 'Свет должен работать без интернета?', o: [['must', 'Обязательно'], ['want', 'Желательно'], ['any', 'Неважно']], skip: () => !smartWanted() },
    { id: 'scenes', q: 'Нужны ли сценарии: «Кино», «Ночь», «Всё выключить» одной кнопкой?', o: [['yes', 'Да'], ['no', 'Нет']], skip: () => smartWanted() },
    { id: 'who', q: 'Кто будет настраивать систему?', hint: 'DALI настраивает специалист: адреса, группы, сцены.', o: [['self', 'Сам, через приложение'], ['pro', 'Электрик или интегратор']],
      skip: () => !alive().includes('DALI') },
    { id: 'budget', q: 'Бюджет на управление?', o: [['low', 'Как можно дешевле'], ['mid', 'Средний'], ['high', 'Неважно, нужно лучшее']], skip: () => close2().length < 2 },
  ];
  const smartWanted = () => (ans.how || []).some(x => ['phone', 'voice', 'auto'].includes(x));
  /** Оценки протоколов по ответам: null — не подходит. */
  function scores() {
    const S = { TRIAC: 1, PUSH: 1, RF: 1, WIFI: 2, ZIGBEE: 3, DALI: 2 }, why = {}, out = (k, r) => { if (S[k] !== null) { S[k] = null; why[k] = r; } }, add = (k, v) => { if (S[k] !== null) S[k] += v; };
    const how = ans.how || [];
    if (smartWanted()) { ['TRIAC', 'PUSH', 'RF'].forEach(k => out(k, 'нет смартфона и голоса')); }
    else if (how.length) {
      if (how.includes('wall')) { add('TRIAC', 3); add('PUSH', 2); add('DALI', 1); } else { out('TRIAC', 'только с настенного диммера'); out('PUSH', 'только с настенной кнопки'); }
      if (how.includes('remote')) { add('RF', 3); add('ZIGBEE', 1); } else add('RF', -1);
      add('WIFI', -2); add('ZIGBEE', -1);
    }
    const eco = ans.eco; if (eco === 'yandex' || eco === 'sber' || eco === 'apple') { add('ZIGBEE', 2); add('WIFI', 1); } else if (eco === 'ha') { add('ZIGBEE', 2); add('DALI', 1); } else if (eco === 'pro') add('DALI', 3);
    if (ans.wires === 'no') out('DALI', 'провода уже не проложить'); else if (ans.wires === 'yes') add('DALI', 1);
    if (ans.scale === 'room') add('DALI', -2); else if (ans.scale === 'house') { add('DALI', 2); add('WIFI', -2); }
    if (ans.group === 'm' || ans.group === 'l') { out('TRIAC', 'больше 10 светильников в группе'); out('RF', 'больше 10 светильников в группе'); add('WIFI', -2); }
    if (ans.group === 'm') add('PUSH', -1); if (ans.group === 'l') { out('PUSH', 'больше 64 светильников на кнопку'); add('DALI', 1); }
    if (ans.color === 'cct' || ans.color === 'rgb') { out('TRIAC', 'TRIAC меняет только яркость'); out('PUSH', 'кнопка push-dim меняет только яркость'); }
    if (ans.offline === 'must') out('WIFI', 'Wi-Fi зависит от интернета'); else if (ans.offline === 'want') add('WIFI', -2);
    if (ans.scenes === 'yes') { out('TRIAC', 'нет сценариев'); out('PUSH', 'нет сценариев'); add('RF', -1); }
    if (ans.who === 'self') add('DALI', -2); else if (ans.who === 'pro') add('DALI', 1);
    // светильники из КП: протокол, который не управляет частью источников, — ниже
    if (sources.length) for (const k of Object.keys(S)) { if (S[k] === null) continue; try { const r = E.check(params(k === 'PUSH' ? 'DALI' : k), k === 'PUSH' ? 'DALI' : k); if (r.zones.some(z => z.status === 'decide')) add(k, -2); } catch (e) { } }
    return { S, why };
  }
  const alive = () => { const { S } = scores(); return Object.keys(S).filter(k => S[k] !== null); };
  const close2 = () => { const { S } = scores(), ks = Object.keys(S).filter(k => S[k] !== null), b = Math.max(...ks.map(k => S[k])); return ks.filter(k => S[k] >= b - 1); };
  function decide() {
    const { S, why } = scores(); let ks = Object.keys(S).filter(k => S[k] !== null);
    if (!ks.length) return { p: 'ZIGBEE', why: 'Ни один протокол не подошёл по всем ответам — ближе всего ZigBee.' };
    const b = Math.max(...ks.map(k => S[k])), tol = ans.budget === 'high' ? 0 : ans.budget === 'low' ? 2 : 1;
    const near = ks.filter(k => S[k] >= b - tol).sort((x, y) => ans.budget === 'high' ? S[y] - S[x] || COST.indexOf(y) - COST.indexOf(x) : COST.indexOf(x) - COST.indexOf(y));
    const p = near[0];
    const R = { ZIGBEE: 'управление со смартфона и голосом, сценарии, работает без облака через хаб', WIFI: 'смартфон и голос без хаба — для небольшого числа групп', DALI: 'проводная система для большого объекта: надёжно, без интернета, много групп и сцен',
      TRIAC: 'простой поворотный диммер на стене, только яркость — самый бюджетный', RF: 'пульт и настенные панели без проводов управления', PUSH: 'обычная кнопка на стене: нажатие — вкл/выкл, удержание — яркость; хорошее диммирование без контроллера' };
    const alt = near.slice(1).map(k => PNAME[k]); const gone = Object.entries(why).slice(0, 3).map(([k, r]) => PNAME[k] + ' — ' + r);
    return { p, why: R[p] + (alt.length ? '. Подходит и ' + alt.join(', ') + ', но ' + PNAME[p] + (ans.budget === 'high' ? ' лучше по ответам' : ' дешевле') : '') + (gone.length ? '. Не подошли: ' + gone.join('; ') + '.' : '.') };
  }
  let qi = 0; const qs = () => Q.filter(q => !(q.skip && q.skip()));
  function qOpen() { qi = 0; $('#ctQ').style.display = 'flex'; qDraw(); }
  function qClose() { $('#ctQ').style.display = 'none'; }
  function qDraw() {
    const list = qs(); if (qi >= list.length) return qFinish();
    const q = list[qi]; q.pre = '';
    // подсказка из КП: самая большая группа, есть ли «тёплый/холодный»
    if (sources.length && q.id === 'group') { const g = sources.filter(x => !String(x.kind).startsWith('strip_') && x.kind !== 'comp').sort((a, b) => b.units - a.units)[0];
      if (g) { q.pre = `По КП самая большая группа — ${g.units} шт. (${g.room}: ${g.a}).`; if (ans.group === undefined) ans.group = g.units > 64 ? 'l' : g.units > 10 ? 'm' : 's'; } }
    if (sources.length && q.id === 'color') { const c = sources.filter(x => x.features.includes('cct')).length, rg = sources.filter(x => x.features.includes('rgb')).length;
      if (c || rg) { q.pre = `В КП ${c ? 'с изменением оттенка белого — ' + c + ' поз.' : ''}${c && rg ? ', ' : ''}${rg ? 'цветных — ' + rg + ' поз.' : ''}`; if (ans.color === undefined) ans.color = rg ? 'rgb' : 'cct'; } }
    const v = ans[q.id];
    $('#ctQn').textContent = `Вопрос ${qi + 1} из ${list.length}`;
    $('#ctQb').innerHTML = `<h3 style="margin:8px 0 4px">${esc(q.q)}</h3>${q.hint ? `<div class="mute" style="margin-bottom:8px">${esc(q.hint)}</div>` : ''}
      ${q.pre ? `<div class="note" style="margin-bottom:8px">${esc(q.pre)}</div>` : ''}
      <div style="display:flex;flex-direction:column;gap:6px">${q.o.map(([k, t]) => `<label style="flex-direction:row;align-items:center;gap:8px;color:var(--ink);border:1px solid var(--line,#ddd);border-radius:8px;padding:8px 10px;cursor:pointer">
        <input type="${q.multi ? 'checkbox' : 'radio'}" name="ctq" value="${k}" ${q.multi ? ((v || []).includes(k) ? 'checked' : '') : v === k ? 'checked' : ''} style="width:auto">${esc(t)}</label>`).join('')}</div>`;
    $('#ctQback').style.visibility = qi ? 'visible' : 'hidden';
    if (!q.multi) $('#ctQb').querySelectorAll('input').forEach(i => i.onclick = () => { ans[q.id] = i.value; qi++; setTimeout(qDraw, 120); });
  }
  function qTake() { const list = qs(), q = list[qi]; if (!q) return; const sel = [...$('#ctQb').querySelectorAll('input:checked')].map(i => i.value); if (q.multi) { if (sel.length) ans[q.id] = sel; else delete ans[q.id]; } else if (sel.length) ans[q.id] = sel[0]; }
  function qFinish() {
    qClose(); dl = null; const d = decide(); rec = d.p; recWhy = d.why; cur = rec;
    $('#ctRec').innerHTML = `Рекомендуется: <b>${esc(PNAME[rec])}</b>`;
    if (sources.length || MTUI.kp.get().rows.length) $('#ctGo').click();
  }
  /** Параметры движка для протокола (без старых полей «стадия», «сцены» и т. п. — они выводятся из ответов). */
  function params(proto) {
    const how = proto === 'PUSH' ? ['wall'] : ans.how || [], controls = proto === 'DALI' ? dlControls() : proto === 'ZIGBEE' ? ['phone', ...(dlControls().filter(k => k !== 'phone'))] : how.length ? [...new Set(how.map(x => x === 'auto' ? 'phone' : x))]
      : proto === 'TRIAC' || proto === 'PUSH' ? ['wall'] : proto === 'RF' ? ['remote', 'wall'] : ['wall', 'phone'];
    const sc = ans.scenes === 'no' ? 'unknown' : '1-4';
    return { object: ans.scale === 'room' ? 'room' : ans.scale === 'house' ? 'house' : 'apartment', stage: ans.wires === 'no' && proto !== 'PUSH' ? 'finished' : 'before', bus: ans.wires === 'no' && proto !== 'PUSH' ? 'no' : 'approved',
      internet: 'yes', budget: ans.budget === 'low' ? 'low' : ans.budget === 'high' ? 'high' : 'medium', controls, extras: sc === 'unknown' ? ['none'] : ['scenes'], scenes: sc, rooms, sources };
  }
  const project = () => params(cur || 'ZIGBEE');
  /** Рабочий вариант + то, что добавлено в КП сверх него (например, треки из «Комплектов»). */
  function allRows() {
    const kp = MTUI.kp.get().rows; if (!(window.PROJECT && PROJECT.data)) return kp;
    const pr = PROJECT.data.rows, have = new Map(); pr.forEach(r => { const k = (r.room || '') + '|' + r.a; have.set(k, (have.get(k) || 0) + (+r.qty || 0)); });
    const extra = []; kp.forEach(r => { const k = (r.room || '') + '|' + r.a, n = (+r.qty || 0) - (have.get(k) || 0); if (n > 0) { extra.push({ room: r.room, a: r.a, qty: n, note: '' }); have.set(k, (have.get(k) || 0) + n); } });
    return pr.concat(extra);
  }
  function trackSummary(rows) {
    const sys = new Map();
    rows.forEach(r => { const x = MT.get(r.a); if (!x) return; const k = MT.kind(x); if (!['шинопровод', 'трековый', 'трековый подвесной'].includes(k)) return;
      const key = (r.room || 'Помещение') + '|' + (x.c || 'трековая система'); const o = sys.get(key) || { room: r.room || 'Помещение', c: x.c || 'трековая система', m: 0, n: 0 };
      if (k === 'шинопровод') o.m += (+r.qty || 0) * ((x.l || 1000) / 1000); else o.n += +r.qty || 0; sys.set(key, o); });
    return [...sys.values()];
  }
  $('#ctFromKp').onclick = () => { const rows = allRows(); fromRows(rows); tracks = trackSummary(rows); drawSrc(); const nc = sources.filter(s => s.kind === 'comp').length; $('#ctMsg').textContent = `Источников света: ${sources.length - nc} в ${rooms.length} помещениях${nc ? `, комплектующих: ${nc} (без управления)` : ''}${window.PROJECT && PROJECT.data ? ` (рабочий вариант «${PROJECT.data.variant}»)` : ' (из КП)'}.`; };
  $('#ctProto').onchange = () => { const v = $('#ctProto').value; if (!v) { qOpen(); return; } ans = {}; dl = null; rec = v; recWhy = 'выбран вручную'; cur = v; $('#ctRec').innerHTML = ''; if (sources.length) $('#ctGo').click(); };
  $('#ctAsk').onclick = () => { $('#ctProto').value = ''; qOpen(); };
  $('#ctQx').onclick = qClose; $('#ctQ').onclick = e => { if (e.target.id === 'ctQ') qClose(); };
  $('#ctQnext').onclick = () => { qTake(); qi++; qDraw(); };
  $('#ctQskip').onclick = () => { const q = qs()[qi]; if (q) delete ans[q.id]; qi++; qDraw(); };
  $('#ctQback').onclick = () => { qTake(); qi = Math.max(0, qi - 1); qDraw(); };
  $('#ctGo').onclick = () => {
    if (!sources.length) $('#ctFromKp').click();
    if (!sources.length) return;
    if (!cur) { const v = $('#ctProto').value; if (v) { rec = v; cur = v; } else { qOpen(); return; } }
    zv = {}; render();
  };
  const li = arr => (arr || []).filter(Boolean).map(x => `<li>${esc(x)}</li>`).join('');
  // обычный блок питания 24 В (не управляемый): его заменяет блок DALI / TRIAC, если выбран вариант «управляемый блок»
  const plainPSU = (x, v) => x && MT.kind(x) === 'блок питания' && new RegExp('(^|\\D)' + (v || 24) + '\\s*[ВV]', 'i').test(x.n || '') && !/DALI|TRIAC|диммир|ZigBee|Wi-?Fi|DSZ|DD2|Smart|-DD-|-DS-/i.test((x.n || '') + ' ' + x.a);
  const managedV = v => v && (/^Источник напряжения .*(DALI|TRIAC)|диммируемый блок|управляемый блок/i.test((v.title || '') + ' ' + ((v.items || [])[0] || {}).type) || (v.items || []).some(it => it.managed));
  let zv = {};      // выбранный вариант по зонам: { zoneId: index }
  function itemRow(it, room, fl = {}) {
    const sku = (it.skus || []).find(a => MT.get(a)) || (it.skus || [])[0], x = sku && MT.get(sku);
    if (sku && !it.generic) eqRows.push({ room: room || '', a: sku, qty: it.qty || 1, note: it.type, replace: it.replace || null, psu: /^Блок питания \d/.test(it.type || ''), managed: !!(fl.managed || it.managed), zone: fl.zone || null, volt: fl.volt || null });
    return `<tr><td>${esc(room || 'Весь объект')}</td><td>${esc(it.type)}</td><td>${sku ? `<b>${esc(sku)}</b>${it.skus.length > 1 ? `<div class="mute">или ${esc(it.skus.slice(1, 4).join(', '))}</div>` : ''}` : '<span class="mute">по месту</span>'}</td>
      <td>${x ? esc((x.n || '').slice(0, 70)) : ''}</td><td class="num">${it.qty || 1}</td><td class="num">${x ? rub(x.p) : '—'}</td>
      <td class="mute">${esc([...(it.notes || []), ...(it.pending || [])].join(' '))}${it.issue ? `<div style="color:var(--bad)">${esc(it.issue)}</div>` : ''}</td></tr>`;
  }
  function render() {
    const { r, p } = optionFor(cur), o = r.option;
    const stat = Object.fromEntries(PROTOS.map(([k]) => { try { const x = k === cur ? r : E.check(params(k), k === 'PUSH' ? 'DALI' : k); return [k, x.blocks.map(b => b.reason)]; } catch (e) { return [k, []]; } }));
    let h = '<div class="card"><h3>Протокол</h3><div class="row" style="flex-wrap:wrap;gap:8px">' + PROTOS.map(([k, t]) => `<button class="b ${k === cur ? '' : 'ghost'}" data-pr="${k}" title="${esc(stat[k].join(' '))}" style="${stat[k].length && k !== cur ? 'opacity:.55' : ''}">${esc(t)}${k === rec ? ' · <b>рекомендуется</b>' : ''}</button>`).join('') + '</div>';
    if (rec && recWhy && cur === rec && recWhy !== 'выбран вручную') h += `<div class="mute" style="margin-top:6px">${esc(PNAME[rec])}: ${esc(recWhy)}</div>`;
    if (cur === 'DALI' || cur === 'ZIGBEE') { const d = dl || dlInit(), opts = cur === 'DALI' ? [['wall', 'Панели DALI'], ['phone', 'Управление со смартфона'], ['voice', 'Управление голосом']] : [['wall', 'Панели ZigBee'], ['voice', 'Управление голосом']];
      h += `<div class="row" style="margin-top:10px;gap:16px;flex-wrap:wrap;align-items:center"><b>Управление ${cur === 'DALI' ? 'DALI' : 'ZigBee'}:</b>${opts.map(([k, t]) => `<label style="display:flex;gap:6px;align-items:center;color:var(--ink)"><input type="checkbox" data-dl="${k}" ${d[k] ? 'checked' : ''} style="width:auto">${t}</label>`).join('')}</div><div class="mute" style="margin-top:4px">→ ${esc(cur === 'DALI' ? dlText() : zgText())}</div>`; }
    const fixed = r.zones.filter(z => z.status === 'fixed'), dec = r.zones.filter(z => z.status === 'decide');
    const msgs = [...r.blocks.map(b => '⛔ ' + b.reason), ...r.warnings.map(w => '⚠ ' + w.text + (w.hint ? ' — ' + w.hint : '')), ...r.infos.map(i => i.text + (i.hint ? ' — ' + i.hint : '')), ...r.pendings.map(x => 'Уточнить: ' + x.text)];
    if (fixed.length) msgs.push('Не управляются по ' + PNAME[cur] + ', поэтому отдельно: ' + fixed.map(z => z.name + ' — ' + (PNAME[z.method] || E.TITLES[z.method] || z.method)).join('; '));
    if (dec.length) msgs.push('⚠ Без решения: ' + dec.map(z => z.name + ' (' + z.reason + ')').join('; '));
    if (msgs.length) h += `<ul style="margin:8px 0 0;padding-left:18px;font-size:13px">${li(msgs)}</ul>`;
    let eq; try { eq = E.buildEquipment(p, o); if (cur === 'PUSH') eq = pushify(eq); } catch (e) { $('#ctOut').innerHTML = h + `<div class="note">Ошибка подбора оборудования: ${esc(e.message)}</div></div>`; return; }
    eqRows = []; const zoneRoom = {}, zoneMan = {}, zoneVolt = {};
    let t = '<table class="t" style="margin-top:12px"><tr><th>Помещение</th><th>Что</th><th>Артикул</th><th>Наименование</th><th class="num">Кол-во</th><th class="num">РРЦ</th><th>Примечание</th></tr>';
    (eq.project || []).forEach(it => { t += itemRow(it, ''); });
    (eq.rooms || []).forEach(r => {
      (r.zones || []).forEach(z => { t += `<tr><td colspan="7" style="background:#f6f4ef"><b>${esc(r.name)}</b> · ${esc(z.name)} — ${esc(z.method || '')}${(z.pending || []).length ? ` <span class="mute">(${esc(z.pending.join(' '))})</span>` : ''}</td></tr>`;
        if ((z.notes || []).length) t += `<tr><td></td><td colspan="6" class="mute" style="font-size:12px">${esc(z.notes.join(' '))}</td></tr>`;
        if ((z.items || []).some(it => /^Блок питания/.test(it.type || ''))) { zoneRoom[z.id] = r.name; zoneMan[z.id] = (z.items || []).some(it => it.managed); zoneVolt[z.id] = z.voltage || 24; }
        (z.items || []).forEach(it => { t += itemRow(it, r.name, { zone: z.id, volt: z.voltage || 24 }); });
        if ((z.variants || []).length) {
          const vi = Math.min(zv[z.id] || 0, z.variants.length - 1), v = z.variants[vi], man = managedV(v);
          t += `<tr><td></td><td colspan="6">${z.variants.length > 1 ? `<select data-zv="${esc(z.id)}">${z.variants.map((w, i) => `<option value="${i}"${i === vi ? ' selected' : ''}>${esc(w.title)}</option>`).join('')}</select>` : `<span class="mute">${esc(v.title)}</span>`}
            <span class="mute">${man ? ' — блок питания 24 В из КП будет заменён этим блоком' : ' — блок питания из КП остаётся (если его нет — добавим)'}</span></td></tr>`;
          zoneRoom[z.id] = r.name; zoneMan[z.id] = man; zoneVolt[z.id] = z.voltage || 24;
          (v.items || []).forEach(it => { t += itemRow(it, r.name, { zone: z.id, managed: man, volt: z.voltage || 24 }); }); } });
      (r.roomItems || []).forEach(it => { t += itemRow(it, r.name); });
    });
    t += '</table>';
    if (eq.dali) { const D = eq.dali; t += `<div class="note" style="margin-top:8px"><b>DALI:</b> адресов ${D.total}${D.unknown && D.unknown.length ? ` (+ не известно для: ${esc(D.unknown.join(', '))})` : ''}, групп ${D.groups} из ${D.glimit}. ` +
      (D.mode === 'repeater' && D.reps && D.reps.length ? `Ретрансляторы 721013: ${D.reps.map(r => `${esc(r.room)} — ${r.n} шт. на ${r.count} × «${esc(r.type)}»`).join('; ')}. Адресов после пересчёта: ${D.mainAfter} из ${D.limit} на мастер-контроллер.`
        : D.mode === 'lines' && D.lines.length > 1 ? `Линий DALI: ${D.lines.length} (${D.lines.map(l => l.rooms.join(', ') + ' — ' + l.addr + ' адр.').join('; ')}).` : D.over ? 'Превышен лимит 64 адресов / 16 групп.' : `В пределах ${D.limit} адресов на мастер-контроллер.`) + '</div>'; }
    h += t + `<div class="row" style="margin-top:10px"><button class="b" id="ctToKp">Оборудование управления → в КП</button><span class="mute">Позиции «по месту» и «уточнить» в КП не добавляются.</span></div></div>`;
    $('#ctOut').innerHTML = h;
    $('#ctOut').querySelectorAll('[data-pr]').forEach(d => d.onclick = () => { cur = d.dataset.pr; zv = {}; render(); });
    $('#ctOut').querySelectorAll('[data-dl]').forEach(x => x.onchange = () => { (dl || dlInit())[x.dataset.dl] = x.checked; render(); });
    $('#ctOut').querySelectorAll('[data-zv]').forEach(sel => sel.onchange = () => { zv[sel.dataset.zv] = +sel.value; render(); });
    $('#ctToKp').onclick = e => { const all = eqRows.filter(r => MT.get(r.a)), repl = all.filter(r => r.replace); let rows = all.filter(r => !r.replace);
      // Блоки питания 24 В. Управляемый блок (DALI / TRIAC) ставится ВМЕСТО обычного блока из КП; диммер / контроллер — вместе с блоком из КП.
      const K0 = MTUI.kp.get(), rk = r => String(r || '').trim().toLowerCase() || 'помещение';
      const psuIn = (room, v) => K0.rows.filter(x => rk(x.room) === rk(room) && plainPSU(MT.get(x.a), v));
      const groups = [...new Set(Object.keys(zoneRoom).map(id => zoneRoom[id] + '|' + zoneVolt[id]))]; let removed = 0; const kept = [];
      for (const g of groups) {
        const [room, vs] = g.split('|'), v = +vs, zs = Object.keys(zoneRoom).filter(id => zoneRoom[id] === room && zoneVolt[id] === v), man = zs.filter(id => zoneMan[id]);
        const have = psuIn(room, v);
        if (man.length && man.length === zs.length && have.length) {      // все линии этого напряжения в помещении — на управляемых блоках: обычные блоки убираем
          const drop = new Set(have.map(x => x.a));
          for (let i = K0.rows.length - 1; i >= 0; i--) if (rk(K0.rows[i].room) === rk(room) && drop.has(K0.rows[i].a)) { MTUI.kp.remove(i); removed++; }
          if (window.PROJECT && PROJECT.data) PROJECT.data.rows = PROJECT.data.rows.filter(x => !(rk(x.room) === rk(room) && drop.has(x.a)));
        } else if (man.length && have.length) kept.push(room);
        // вариант «диммер / контроллер + блок»: блок из КП остаётся, второй не добавляем
        if (have.length) rows = rows.filter(r => !(r.psu && rk(r.room) === rk(room) && !r.managed && (r.volt || 24) === v));
      }
      // замена светильников Exility на управляемые аналоги — в КП и рабочем варианте
      const K = MTUI.kp.get(); let nr = 0;
      repl.forEach(r => { K.rows.forEach((x, i) => { if (x.a === r.replace && (x.room || 'Помещение') === (r.room || 'Помещение')) { MTUI.kp.update(i, { a: r.a }); nr++; } });
        if (window.PROJECT && PROJECT.data) PROJECT.data.rows.forEach(x => { if (x.a === r.replace && (x.room || 'Помещение') === (r.room || 'Помещение')) { x.a = r.a; x.note = (x.note ? x.note + '; ' : '') + 'управляемый аналог'; } }); });
      // позиции управления — в то же помещение, рядом с его светильниками (а не в конец списка)
      MTUI.kp.add(rows.map(r => ({ room: r.room, a: r.a, qty: r.qty, note: r.note })));
      if (window.PROJECT && PROJECT.data) { const PR = PROJECT.data.rows; rows.forEach(r => { const room = r.room ? MTUI.sameRoom(PR, r.room) : 'Весь объект'; const ex = PR.find(x => x.room === room && x.a === r.a && x.group === 'Управление');
        if (ex) ex.qty = (+ex.qty || 0) + (+r.qty || 1); else MTUI.insertByRoom(PR, { room, a: r.a, qty: r.qty, note: r.note, group: 'Управление' }); }); try { localStorage.setItem('maytoni_project_v1', JSON.stringify(PROJECT.data)); } catch (er) { } }
      e.target.textContent = `Добавлено: ${rows.length} поз.` + (nr ? `, заменено светильников: ${nr}` : '') + (removed ? `, убрано обычных блоков питания: ${removed} (их заменили управляемые)` : '');
      if (kept.length) MTUI.toast && MTUI.toast('В помещениях ' + kept.join(', ') + ' часть зон на управляемых блоках, часть — с диммером: обычные блоки питания оставлены, проверьте их количество.'); };
  }
  drawSrc();
  window.addEventListener('tab-shown', e => { if (e.detail === 'ctl' && !sources.length && (MTUI.kp.get().rows.length || (window.PROJECT && PROJECT.data))) $('#ctFromKp').click(); });
})();
