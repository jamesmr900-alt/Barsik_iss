/* Окно «Трек / Подсветка»: плавающая панель (перетаскивается за заголовок, сворачивается, не закрывает чертёж).
   LINEWIN.open({item, rooms:[имена], pickRoom(cb), measure(cb), scale:{text, calibrate()}, onSave(item), onClose()})
   item: {kind:'track'|'strip', room, shape, sides, count, ceiling, system, color, mount, fixtures[], purpose, profile, cct, wpm}
   Расчёт состава — KITS.lineKit (тот же, что в «КП Maytoni» и у Барсика). */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const SHAPES = {
    'линия': { s: ['длина'], p: 'M4 14H36' },
    'Г': { s: ['вертикаль', 'низ'], p: 'M8 4V24H36' },
    'П': { s: ['левая', 'верх', 'правая'], p: 'M6 26V4H34V26' },
    'прямоугольник': { s: ['верх и низ', 'бока'], p: 'M5 5H35V24H5Z' },
    'Т': { s: ['левая часть', 'правая часть', 'ножка'], p: 'M4 5H36M20 5V26' },
    'крест': { s: ['верх', 'право', 'низ', 'лево'], p: 'M20 2V27M5 14H35' },
    'круг': { s: ['диаметр, мм'], p: 'M20 3A11 11 0 1 1 19.9 3Z' },
  };
  const PURPOSES = ['световая линия в потолке', 'парящий потолок', 'контурная подсветка', 'закарнизная', 'ниша', 'настенная', 'мебельная', 'ступени', 'другое'];
  const CEIL = ['натяжной', 'ГКЛ 12,5', 'ГКЛ 9,5', 'другой'];
  let css = false, cur = null;
  function addCss() {
    if (css) return; css = true; const st = document.createElement('style');
    st.textContent = `.lw{position:fixed;right:18px;top:90px;width:430px;max-width:94vw;max-height:84vh;display:flex;flex-direction:column;background:#fff;border:1px solid #bbb;border-radius:12px;box-shadow:0 10px 36px rgba(0,0,0,.25);z-index:9400;font-size:13px}
.lw.min{max-height:none}.lw.min .lw-b{display:none}
.lw-h{display:flex;align-items:center;gap:6px;padding:8px 10px;background:#111;color:#fff;border-radius:11px 11px 0 0;cursor:move;user-select:none}.lw-h b{flex:1;font-size:14px}
.lw-h button{background:transparent;border:1px solid #666;color:#fff;border-radius:6px;padding:1px 7px;cursor:pointer}
.lw-b{overflow:auto;padding:10px 12px}.lw .seg{display:flex;gap:4px;flex-wrap:wrap;margin:4px 0 8px}.lw .seg button{padding:4px 9px;border:1px solid #ccc;border-radius:8px;background:#fff;cursor:pointer;font-size:12px}
.lw .seg button.on{background:#111;color:#fff;border-color:#111}.lw .seg button:disabled{opacity:.35;cursor:not-allowed}
.lw .shp button{padding:3px}.lw .shp svg{width:40px;height:30px;display:block}.lw .shp button.on svg path{stroke:#fff}
.lw label.f{display:block;margin:6px 0 2px;color:#555;font-size:12px}.lw select,.lw input[type=text],.lw input[type=number]{padding:4px 6px;border:1px solid #bbb;border-radius:6px;font-size:13px;box-sizing:border-box}
.lw .sides{display:grid;grid-template-columns:auto 80px auto;gap:4px 6px;align-items:center}.lw .sides input{width:80px}
.lw .sc{background:#f3f7ff;border:1px solid #cfe0fb;border-radius:8px;padding:4px 8px;margin:6px 0;font-size:12px}
.lw .pgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;max-height:300px;overflow:auto;margin-top:4px}
.lw .pc{border:1px solid #ddd;border-radius:8px;padding:4px;cursor:pointer;font-size:11px;line-height:1.25}.lw .pc.on{border:2px solid #111;padding:3px}
.lw .pc img{width:100%;height:62px;object-fit:contain;background:#f6f6f6;border-radius:6px}.lw .pc b{display:block;font-size:11px}
.lw table.kit{width:100%;border-collapse:collapse;margin-top:4px}.lw table.kit td{border-bottom:1px solid #eee;padding:2px 3px;font-size:12px;vertical-align:top}
.lw .warn{color:#a15c00;font-size:12px;margin:2px 0}.lw .foot{display:flex;gap:8px;justify-content:flex-end;padding:8px 12px;border-top:1px solid #eee}.lw.min .foot{display:none}`;
    document.head.appendChild(st);
  }
  const img = a => { const x = MT.get(a); return x && MT.imgOf ? MT.imgOf(x) : ''; };
  function defaults(it) {
    const sys = KITS.trackSystems(), ex = sys.find(s => /23мм EXILITY$/.test(s)) || sys[0];
    return Object.assign({ kind: 'track', room: '', shape: 'линия', sides: '', count: 1, ceiling: 'натяжной', system: ex, color: 'черн', mount: 'авто', fixtures: [], purpose: 'световая линия в потолке', profile: 'авто', cct: 3000, wpm: '' }, it || {});
  }
  function open(o = {}) {
    addCss(); if (cur) cur.close(true);
    const it = defaults(JSON.parse(JSON.stringify(o.item || {})));
    const box = document.createElement('div'); box.className = 'lw';
    const pos = open.pos; if (pos) { box.style.left = pos.x + 'px'; box.style.top = pos.y + 'px'; box.style.right = 'auto'; }
    box.innerHTML = `<div class="lw-h"><b></b><button data-min title="Свернуть / развернуть">▁</button><button data-x title="Закрыть без сохранения">✕</button></div><div class="lw-b"></div>
      <div class="foot"><button class="b ghost sm" data-cancel>Отмена</button><button class="b sm" data-save>${o.item && o.item.id ? 'Сохранить' : 'Добавить'}</button></div>`;
    document.body.appendChild(box);
    const B = box.querySelector('.lw-b'), H = box.querySelector('.lw-h');
    // перетаскивание за заголовок
    H.onpointerdown = e => { if (e.target.tagName === 'BUTTON') return; const r = box.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top; H.setPointerCapture(e.pointerId);
      H.onpointermove = ev => { const x = Math.max(0, Math.min(innerWidth - 80, ev.clientX - dx)), y = Math.max(0, Math.min(innerHeight - 40, ev.clientY - dy)); box.style.left = x + 'px'; box.style.top = y + 'px'; box.style.right = 'auto'; open.pos = { x, y }; };
      H.onpointerup = () => { H.onpointermove = null; H.onpointerup = null; }; };
    box.querySelector('[data-min]').onclick = () => box.classList.toggle('min');
    const close = (silent) => { box.remove(); document.removeEventListener('keydown', key); if (cur && cur.box === box) cur = null; if (!silent && o.onClose) o.onClose(); };
    const key = e => { if (e.key === 'Escape' && !e.defaultPrevented && document.activeElement && box.contains(document.activeElement)) close(); };
    document.addEventListener('keydown', key);
    box.querySelector('[data-x]').onclick = () => close(); box.querySelector('[data-cancel]').onclick = () => close();
    box.querySelector('[data-save]').onclick = () => { const sides = sideVals(); if (!sides.some(v => v > 0)) { msg('Впишите длины сторон.'); return; } if (!it.room) { msg('Выберите помещение.'); return; }
      it.sides = sides.filter(v => v > 0).join(', '); if (o.onSave) o.onSave(it); close(true); };
    let timer = null, fxEd = null;
    const msg = t => { const m = B.querySelector('[data-msg]'); if (m) { m.textContent = t; m.hidden = !t; } };
    const sideVals = () => { const n = SHAPES[it.shape].s.length, s = String(it.sides || '').split(/[,;\s]+/).map(v => parseFloat(String(v).replace(',', '.'))); return Array.from({ length: n }, (_, i) => s[i] > 0 ? s[i] : 0); };
    function shapesFor() {
      if (it.kind === 'strip') return ['линия', 'Г', 'П', 'прямоугольник', 'круг'];
      const c = KITS.trackCaps(it.system); return Object.keys(SHAPES).filter(k => k === 'линия' || (['Г', 'П', 'прямоугольник'].includes(k) && c.L) || (k === 'Т' && c.T) || (k === 'крест' && c.X) || (k === 'круг' && c.circles.length));
    }
    function render() {
      box.querySelector('.lw-h b').textContent = (it.kind === 'track' ? 'Трек' : 'Подсветка') + (it.room ? ' · ' + it.room : '');
      const ok = shapesFor(); if (!ok.includes(it.shape)) it.shape = 'линия';
      const sv = sideVals(), rooms = (o.rooms || []).slice(); if (it.room && !rooms.includes(it.room)) rooms.unshift(it.room);
      let h = `<div class="seg">${['track', 'strip'].map(k => `<button data-kind="${k}" class="${it.kind === k ? 'on' : ''}">${k === 'track' ? 'Трек' : 'Подсветка'}</button>`).join('')}</div>
        <label class="f">Помещение</label><div class="row" style="gap:6px"><select data-k="room" style="flex:1"><option value="">— выберите —</option>${rooms.map(r => `<option${r === it.room ? ' selected' : ''}>${esc(r)}</option>`).join('')}</select>
          ${o.pickRoom ? '<button class="b ghost sm" data-pick title="Щёлкните по помещению на чертеже">⌖ на плане</button>' : ''}<input type="text" data-newroom placeholder="или новое" style="width:110px"></div>
        <label class="f">Потолок</label><div class="seg">${CEIL.map(c => `<button data-ceil="${c}" class="${it.ceiling === c ? 'on' : ''}">${c}</button>`).join('')}</div>`;
      if (it.kind === 'track') {
        h += `<label class="f">Система</label><select data-k="system" style="width:100%">${KITS.trackSystems().map(s => `<option${s === it.system ? ' selected' : ''}>${esc(s)}</option>`).join('')}</select>
          <div class="row" style="gap:10px;margin-top:4px"><label>Цвет <select data-k="color">${[['черн', 'чёрный'], ['бел', 'белый']].map(([v, t]) => `<option value="${v}"${v === it.color ? ' selected' : ''}>${t}</option>`).join('')}</select></label>
          <label>Монтаж <select data-k="mount">${['авто', 'накладной', 'подвесной', 'встраиваемый', 'натяжной'].map(v => `<option${v === it.mount ? ' selected' : ''}>${v}</option>`).join('')}</select></label></div>`;
      } else {
        h += `<label class="f">Назначение</label><select data-k="purpose" style="width:100%">${PURPOSES.map(p => `<option${p === it.purpose ? ' selected' : ''}>${p}</option>`).join('')}</select>`;
      }
      h += `<label class="f">Форма</label><div class="seg shp">${Object.keys(SHAPES).map(k => `<button data-shape="${k}" class="${it.shape === k ? 'on' : ''}" title="${k}"${ok.includes(k) ? '' : ' disabled'}><svg viewBox="0 0 40 30"><path d="${SHAPES[k].p}" fill="none" stroke="#111" stroke-width="2.4"/></svg></button>`).join('')}</div>
        ${o.scale ? `<div class="sc">Масштаб листа: ${esc(o.scale.text())} <button class="b ghost sm" data-cal>${/не задан/.test(o.scale.text()) ? 'задать' : 'изменить'}</button></div>` : ''}
        <div class="sides">${SHAPES[it.shape].s.map((lab, i) => `<span>${lab}${it.shape === 'круг' ? '' : ', м'}</span><input type="text" data-side="${i}" value="${sv[i] || ''}">${o.measure ? `<button class="b ghost sm" data-meas="${i}" title="Щёлкните начало и конец этой стороны на чертеже">📏 снять</button>` : '<span></span>'}`).join('')}
          <span>одинаковых линий</span><input type="number" min="1" data-k="count" value="${it.count || 1}"><span></span></div>`;
      if (it.kind === 'track') h += `<label class="f">Светильники на шинопроводе</label><div data-fx></div>`;
      else {
        h += `<label class="f">Лента</label><div class="row" style="gap:8px"><label>Tцв <select data-k="cct">${[2700, 3000, 4000].map(v => `<option${+it.cct === v ? ' selected' : ''}>${v}</option>`).join('')}</select></label>
          <label>Вт/м <input type="number" data-k="wpm" value="${it.wpm || ''}" placeholder="авто" style="width:64px"></label></div>
          <label class="f">Профиль</label><div class="seg"><button data-prof="авто" class="${it.profile === 'авто' ? 'on' : ''}">подобрать</button><button data-prof="none" class="${it.profile === 'none' ? 'on' : ''}" title="Профиля нет или его делают потолочники: в КП только лента, блок и управление">без профиля</button>
          ${it.profile !== 'авто' && it.profile !== 'none' ? `<button class="on">${esc(it.profile)}</button>` : ''}</div>`;
        if (it.profile !== 'none') h += `<input type="text" data-psearch placeholder="поиск: «скрытый фланец ГКЛ», «угловой», 50x35…" style="width:100%"><div class="pgrid" data-pgrid></div>`;
      }
      h += `<div class="warn" data-msg hidden></div><label class="f">Состав (так уйдёт в КП)</label><div data-kit class="mute">…</div>`;
      B.innerHTML = h; bind(); kit();
    }
    function profiles(q) {
      const PDB = window.MT_PROFILES || {}, ceil = /натяж/i.test(it.ceiling) ? 'натяжной' : /гкл/i.test(it.ceiling) ? 'ГКЛ' : 'другой';
      let L;
      if (q) { const w = q.toLowerCase().replace(/[×х]/g, 'x').split(/\s+/).filter(Boolean);
        L = Object.keys(PDB).map(a => MT.get(a)).filter(Boolean).filter(x => { const r = PDB[x.a], s = (x.a + ' ' + x.n + ' ' + r.pur.join(' ') + ' ' + r.base.join(' ') + ' фланец ' + r.fl + ' ' + r.se + ' ' + (x.col || '')).toLowerCase().replace(/[×х]/g, 'x');
          return w.every(t => s.includes(t.replace(/гкл/, 'гкл')) || (t === 'скрытый' && /скрыт/.test(s))); }); }
      else L = KITS.profilesFor({ purpose: it.purpose, ceiling: ceil }, []);
      return L.sort((a, b) => (a.p || 0) - (b.p || 0)).slice(0, 30);
    }
    function drawProfiles() {
      const g = B.querySelector('[data-pgrid]'); if (!g) return; const q = (B.querySelector('[data-psearch]') || {}).value || '';
      const PDB = window.MT_PROFILES || {}, L = profiles(q.trim());
      g.innerHTML = L.map(x => { const r = PDB[x.a] || {}; return `<div class="pc${it.profile === x.a ? ' on' : ''}" data-pa="${esc(x.a)}" title="${esc(x.n)}"><img src="${esc(img(x.a))}" alt=""><b>${esc(x.a)}</b>${esc((x.col || '') + (r.fl && r.fl !== '—' ? ', фланец ' + r.fl : ''))}<br>лента до ${r.mw || '?'} мм · ${x.p ? x.p.toLocaleString('ru') + ' ₽' : ''}</div>`; }).join('') || '<span class="mute">Ничего не найдено.</span>';
      g.querySelectorAll('[data-pa]').forEach(d => d.onclick = () => { it.profile = it.profile === d.dataset.pa ? 'авто' : d.dataset.pa; render(); });
    }
    function bind() {
      B.querySelectorAll('[data-kind]').forEach(b => b.onclick = () => { it.kind = b.dataset.kind; render(); });
      B.querySelectorAll('[data-ceil]').forEach(b => b.onclick = () => { it.ceiling = b.dataset.ceil; render(); });
      B.querySelectorAll('[data-shape]').forEach(b => b.onclick = () => { it.shape = b.dataset.shape; it.sides = ''; render(); });
      B.querySelectorAll('[data-prof]').forEach(b => b.onclick = () => { it.profile = b.dataset.prof; render(); });
      B.querySelectorAll('select[data-k],input[data-k]').forEach(x => x.onchange = () => { it[x.dataset.k] = x.type === 'number' ? (x.value === '' ? '' : +x.value) : x.value; if (['system', 'purpose', 'room'].includes(x.dataset.k)) render(); else kit(); });
      B.querySelectorAll('[data-side]').forEach(x => x.oninput = () => { const v = sideVals(); v[+x.dataset.side] = parseFloat(x.value.replace(',', '.')) || 0; it.sides = v.join(', '); kitSoon(); });
      const nr = B.querySelector('[data-newroom]'); if (nr) nr.onchange = () => { const v = nr.value.trim(); if (v) { it.room = v; render(); } };
      const pk = B.querySelector('[data-pick]'); if (pk) pk.onclick = () => { msg('Щёлкните по помещению на чертеже.'); o.pickRoom(name => { if (name) { it.room = name; render(); } else msg('Здесь помещение не найдено — выберите из списка.'); }); };
      const cal = B.querySelector('[data-cal]'); if (cal) cal.onclick = () => { msg('Щёлкните начало и конец любого размера на чертеже.'); o.scale.calibrate(() => render()); };
      B.querySelectorAll('[data-meas]').forEach(b => b.onclick = () => { msg('Щёлкните начало и конец стороны на чертеже.'); o.measure(m => { if (m == null) { msg('Сначала задайте масштаб листа.'); return; }
        const v = sideVals(); v[+b.dataset.meas] = it.shape === 'круг' ? Math.round(m * 1000) : +m.toFixed(2); it.sides = v.join(', '); render(); }); });
      const fx = B.querySelector('[data-fx]'); if (fx) fxEd = TRACKFX.editor(fx, { system: it.system, color: it.color, list: it.fixtures, onChange: l => { it.fixtures = l; kitSoon(); } });
      const ps = B.querySelector('[data-psearch]'); if (ps) { ps.oninput = () => { clearTimeout(ps._t); ps._t = setTimeout(drawProfiles, 200); }; drawProfiles(); }
    }
    const kitSoon = () => { clearTimeout(timer); timer = setTimeout(kit, 250); };
    function kit() {
      const K = B.querySelector('[data-kit]'); if (!K) return;
      const sv = sideVals(); if (!sv.some(v => v > 0)) { K.innerHTML = '<span class="mute">Впишите или снимите с чертежа длины сторон.</span>'; return; }
      const r = KITS.lineKit(Object.assign({}, it, { sides: sv.join(', ') }));
      if (r.error) { K.innerHTML = `<div class="warn">${esc(r.error)}</div>`; return; }
      const sum = r.rows.reduce((t, x) => t + (x.p || (MT.get(x.a) || {}).p || 0) * x.qty, 0);
      K.innerHTML = `<table class="kit">${r.rows.map(x => `<tr><td><b>${esc(x.a)}</b> × ${x.qty}<div class="mute">${esc((x.n || '').slice(0, 70))}</div></td><td class="mute">${esc(x.note || '')}</td></tr>`).join('')}</table>
        <div class="mute" style="margin-top:3px">Итого ≈ ${Math.round(sum).toLocaleString('ru')} ₽</div>${(r.warn || []).map(w => `<div class="warn">• ${esc(w)}</div>`).join('')}`;
    }
    render();
    cur = { box, close, item: it, rerender: render };
    return cur;
  }
  window.LINEWIN = { open, SHAPES, PURPOSES, get current() { return cur; },
    label: it => `${it.kind === 'track' ? 'Трек' : 'Подсветка'} ${it.shape}${+it.count > 1 ? ' ×' + it.count : ''}: ${String(it.sides || '').replace(/,\s*/g, ' + ')}${it.shape === 'круг' ? ' мм' : ' м'}` +
      (it.kind === 'track' ? (it.fixtures && it.fixtures.length ? ` · ${it.fixtures.reduce((t, f) => t + +f.qty, 0)} св.` : '') : ` · ${it.purpose}${it.profile === 'none' ? ', без профиля' : it.profile && it.profile !== 'авто' ? ', ' + it.profile : ''}`) };
})();
