/* Мост к движку управления: из строк КП (помещение, артикул, кол-во) — источники для MaytoniEngine; подбор по одному протоколу; Push-dim.
   Общий для вкладки «Управление» Барсика и для Maytoni Studio (копируется scripts/sync_barsik.py). Нужны window.MT (каталог) и window.MaytoniEngine. */
(function (root) {
  'use strict';
  const E = root.MaytoniEngine, MT = root.MT;
  let DRVD = {};
  const drv = () => DRVD;
  /** Данные драйверов (data/drivers.json): тип питания, ток, мощность — для разбора светильников. */
  function setDrivers(d) { DRVD = d || {}; root.MT_DRIVERS = DRVD; }
  const is48 = c => /магнит|48|низковольт/i.test(c || '') || MT.catalog.some(p => MT.kind(p) === 'блок питания' && String(p.comp || '').split(/;\s*/).includes(c) && /48/.test(p.n || ''));
  const isExility = x => /EXILITY/i.test(x && x.c || '');
  // низковольтные 24 В системы (питание от блока 24 В): Flarity, Arity, Levity — трек 24 В (Basity — 48 В)
  const is24 = c => /(^|\s)(FLARITY|ARITY|LEVITY)(\s|$)/i.test(c || '');
  // 48 В MIX: Basity, Axity, Radity Dim Smart (…-4-…WTW, «Dim Smart»); Parity и обычные Radity — без диммирования
  const isRadity = x => /RADITY/i.test(x.c || '') || /\bRadity\b/.test(x.n || '');
  const mix48 = x => /BASITY|AXITY/i.test(x.c || '') && /светильник/i.test(x.t || x.n || '') || isRadity(x) && /Dim Smart/i.test(x.n || '');
  const nodim48 = x => /светильник/i.test(x.t || x.n || '') && (/PARITY/i.test(x.c || '') || isRadity(x) && !/Dim Smart/i.test(x.n || ''));
  const lowv24 = x => /Shelf/i.test(x.c || '') || /линейные светильники/i.test(x.se || '') || /собственного производства/i.test(x.c || '') && /линейн/i.test(x.n || '');
  /** Управляемый аналог светильника Exility / Exility X: та же серия (TR030…), мощность и цвет, с DSZ (ZigBee) или DD2 (DALI) в артикуле. */
  function ctlAnalog(a, tag) {
    if (new RegExp('-' + tag + '(-|$)').test(a)) return a;
    const m = a.match(/^(TR\d{3})-\d+-(\d+)W/); if (!m) return null;
    const col = (a.match(/-([A-Z]{1,3})$/) || [])[1], zoom = /-Z(-|$)/.test(a);
    const c = MT.catalog.filter(p => p.a.startsWith(m[1] + '-') && new RegExp('-' + tag + '(-|$)').test(p.a));
    if (!c.length) return null;
    const w = p => +((p.a.match(/^TR\d{3}-\d+-(\d+)W/) || [])[1] || 0);
    c.sort((p, q) => (Math.abs(w(p) - +m[2]) - Math.abs(w(q) - +m[2])) || ((p.a.endsWith('-' + col) ? 0 : 1) - (q.a.endsWith('-' + col) ? 0 : 1)) || ((/-Z(-|$)/.test(p.a) === zoom ? 0 : 1) - (/-Z(-|$)/.test(q.a) === zoom ? 0 : 1)));
    return c[0].a;
  }
  function fromRows(rows) {
    const DRV = drv();
    const rmap = new Map(), src = new Map(), feeds = new Map();
    for (const r of rows) {
      const x = MT.get(r.a); if (!x || x.g === 'Voltum') continue;
      const k = MT.kind(x), f = MT.features(x), room = r.room || 'Помещение';
      // вводы питания трековой системы (коннектор / ввод питания, подвес или основание с вводом) — число линий для диммеров Flarity / Arity
      if (!MT.lights(x) && /(ввод|коннектор)[а-яё]*\s+питани|подвод[а-яё]*\s+питани/i.test(x.n || '')) feeds.set(room + '|' + (x.c || ''), (feeds.get(room + '|' + (x.c || '')) || 0) + r.qty);
      if (MT.cls(x) === 'source' || ['блок питания', 'контроллер', 'диммер', 'пульт', 'шлюз', 'датчик', 'драйвер', 'панель управления', 'реле', 'усилитель', 'конвертер'].includes(k)) continue;
      if (!rmap.has(room)) rmap.set(room, 'r' + (rmap.size + 1));
      const key = room + '|' + r.a; let s = src.get(key);
      if (!s) {
        s = { id: 's' + (src.size + 1), roomId: rmap.get(room), room, a: x.a, name: `${x.a} · ${(x.n || '').slice(0, 50)}`, units: 0, unitPower: '', current: '', driversPer: '', ledV: '', voltage: '', length: '', wpm: '', features: ['onoff', 'dim'], phaseDim: 'unknown', neutral: 'unknown', wet: MT.normFor(room).id === 'bath' ? 'yes' : 'no', trackLamp: 'led', multiCct: '' };
        const lum = E.LUMS[x.a];
        // не светится — «комплектующие»: шинопровод, крепления, заглушки, профиль, коннекторы, токопроводящая лента… — управление не подбирается
        if (!MT.lights(x)) { s.kind = 'comp'; s.features = []; s.name = `${x.a} · ${(x.n || '').slice(0, 60)}`; }
        else if (k === 'лента') {
          const m = f.mode || 'mono'; s.kind = m === 'MIX' ? 'strip_cct' : m === 'RGB' ? 'strip_rgb' : m === 'RGBW' ? 'strip_rgbw' : 'strip_mono';
          if (m === 'MIX') s.features = ['onoff', 'dim', 'cct']; if (m === 'RGB' || m === 'RGBW') s.features = ['onoff', 'dim', 'rgb'];
          s.wpm = x.w || ''; s.voltage = f.volt ? f.volt.lo : 24; if (E.STRIPS[x.a]) s.stripSku = x.a; s._reel = (x.l || 5000) / 1000;
          const ml = String(r.note || '').match(/([\d.]+)\s*м/); s._len = ml ? +ml[1] : 0;
        } else if (mix48(x)) { s.kind = 'cct48'; s.unitPower = x.w || ''; s.system = x.c || ''; s.features = ['onoff', 'dim', 'cct']; s.name += ' · 48 В MIX (ШИМ, ЦТ направлением тока)'; }
        else if (nodim48(x)) { s.kind = 'track48nd'; s.unitPower = x.w || ''; s.system = x.c || ''; s.features = ['onoff']; s.name += ' · 48 В, только вкл/выкл'; }
        else if (k === 'трековый' || k === 'трековый подвесной') { s.kind = is24(x.c) ? 'track24' : is48(x.c) ? 'track48' : 'track230'; s.unitPower = x.w || ''; s.system = x.c || '';
          if (isExility(x)) { s.analogs = { DALI: ctlAnalog(x.a, 'DD2'), ZIGBEE: ctlAnalog(x.a, 'DSZ') }; s.name += ' · ' + (/EXILITY X/i.test(x.c) ? 'Exility X' : 'Exility'); } }
        // светильники 24 В без своего драйвера: Shelf, линейные светильники собственного производства (ССП) — как лента: блок питания / блок DALI
        else if (lowv24(x)) { s.kind = 'lowv'; s.voltage = 24; s.unitPower = x.w || ''; s.name += ' · 24 В — блок питания или управляемый блок, не драйвер'; }
        else if (DRV[x.a] && DRV[x.a].t !== 'CC') {
          const d = DRV[x.a];
          if (d.t === 'AC') {   // DOB: драйвер на плате, заменить нельзя
            const triac = x.dim === '+' || /triac|диммир/i.test(x.n + ' ' + (x.d || ''));
            if (triac) { s.kind = 'lamp'; s.phaseDim = 'yes'; s.name += ' · DOB, диммируется TRIAC'; }
            else { s.kind = 'led_fixed'; s.features = ['onoff']; s.name += ' · DOB — только вкл/выкл через реле'; }
            s.unitPower = d.w || x.w || '';
          } else { s.kind = 'lowv'; s.voltage = +d.t.slice(2); s.unitPower = d.w || x.w || ''; s.name += ` · питание CV ${s.voltage} В — диммер/блок питания, не драйвер`; }
        }
        else if (lum) { s.kind = lum.fixed ? 'led_fixed' : 'led_repl'; s.current = lum.i || ''; s.unitPower = lum.w || ''; s.driversPer = lum.n || 1; s.ledV = lum.v ? [].concat(lum.v).join('-') : ''; s.lumSku = x.a; }
        else if (f.cap) { s.kind = 'lamp'; s.unitPower = 8; s._nl = f.nl || 1; }
        else if (DRV[x.a]) { const d = DRV[x.a]; s.kind = 'led_repl'; s.current = d.ma || ''; s.unitPower = d.w || x.w || ''; s.driversPer = d.n || 1; s.ledV = d.v ? d.v.join('-') : ''; }
        else { s.kind = 'led_repl'; s.unitPower = x.w || ''; }
        src.set(key, s);
      }
      if (s.kind && s.kind.startsWith('strip_')) s.length = +(s._len || (+s.length || 0) + r.qty * s._reel).toFixed(1); else s.units += r.qty * (s._nl || 1);
    }
    const rooms = [...rmap.entries()].map(([name, id]) => ({ id, name }));
    const sources = [...src.values()];
    for (const s of sources) if (s.kind === 'track24') s.lines = feeds.get(s.room + '|' + (s.system || '')) || 1;
    sources.sort((a, b) => (a.kind === 'comp') - (b.kind === 'comp'));   // комплектующие — в конце таблицы
    return { sources, rooms };
  }
  /** Подбор по одному протоколу: зоны, которые им не управляются, — на местное управление (RF / TRIAC / выключатель); Wi-Fi + треки 48 В MIX — Bluetooth. */
  function optionFor(k, p) {
    const base = k === 'PUSH' ? 'DALI' : k; p.zoneFix = {}; const sources = p.sources || [];
    if (k === 'WIFI') sources.forEach(s => { if (s.kind === 'cct48' && s.features.some(f => f === 'dim' || f === 'cct')) p.zoneFix[s.id] = 'BT'; });
    let r = E.check(p, base);
    r.zones.filter(z => z.status === 'decide').forEach(z => { const c = (z.choices || []).find(c => c.type === 'local'); if (c) p.zoneFix[z.id] = c.value; });
    if (Object.keys(p.zoneFix).length) r = E.check(p, base);
    return { r, p };
  }
  // Push-dim: те же драйверы и управляемые блоки, что у DALI, но без мастер-контроллера и шины — кнопка с самовозвратом на клеммы DA (≤ 20 драйверов на кнопку)
  const PUSH_OK = /^(721019|721029|721030|721031|725007|725009|220210|020210|811003|721001|771004|771005)$/;
  function pushify(eq) {
    eq.project = (eq.project || []).filter(it => !/Мастер-контроллер|Конвертер Wi-Fi \/ RF – DALI|Релейный модуль DALI/.test(it.type));
    eq.project.unshift({ type: 'Кнопка без фиксации (звонковая клавиша) — по одной на группу', skus: [], qty: 1, generic: true, notes: ['Короткое нажатие — вкл/выкл, удержание — яркость. Фаза L через кнопку на клемму DA (Push L). Провод от кнопки ≤ 20 м, не рядом с силовыми.'], pending: [] });
    (eq.rooms || []).forEach(r => {
      r.roomItems = (r.roomItems || []).filter(it => !/Ретранслятор DALI/.test(it.type));
      (r.zones || []).forEach(z => {
        z.method = 'Push-dim'; z.items = (z.items || []).map(it => /^Канал релейного модуля DALI/.test(it.type) ? { type: 'Обычный настенный выключатель', skus: [], qty: 1, generic: true, notes: ['Только вкл/выкл — push-dim здесь нет.'], pending: [] } : it);
        const all = (z.items || []).concat(...(z.variants || []).map(v => v.items || []));
        all.forEach(it => { const sku = (it.skus || [])[0]; if (sku && /DALI|DT6|DT8|драйвер|Источник напряжения|блок питания DALI/i.test(it.type) && !PUSH_OK.test(sku)) it.issue = 'Уточните вход push-dim 220 В у ' + sku + ' (есть у 721029/721030/721031, 725007/725009, 721019).'; });
        const n = all.filter(it => /драйвер|DALI|DT6|DT8|Источник напряжения/i.test(it.type)).reduce((a, it) => a + (it.qty || 1), 0);
        if (n > 20) { r.roomItems.push({ type: 'Источник питания шины DALI — для кнопок на ' + n + ' устройств', skus: ['721012'], qty: 1, notes: ['На одну кнопку push-dim — не больше 20 драйверов; больше — через конвертер кнопок 721047.'], pending: [] },
          { type: 'Конвертер кнопок PD → DALI (4 входа)', skus: ['721047'], qty: Math.ceil(n / 64), notes: ['До 64 устройств на конвертер, кнопки — на входы K1–K4.'], pending: [] }); }
        z.notes = (z.notes || []).concat(['Управление кнопкой push-dim: до 20 драйверов на кнопку.']); });
    });
    eq.dali = null; return eq;
  }
  root.MaytoniCtl = { fromRows, optionFor, pushify, setDrivers, ctlAnalog, PUSH_OK };
})(this);
