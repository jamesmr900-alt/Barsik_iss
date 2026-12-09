/* Светильники на трек: несколько моделей на одном шинопроводе.
   TRACKFX.editor(el, {system, color, list:[{a,qty}], onChange}) — таблица «фото · модель · кол-во · ✕» + «＋ модель» с поиском по светильникам системы.
   TRACKFX.open({system, color, list}) → Promise<[{a,qty}] | null> — то же в окне.
   TRACKFX.text(list) — «TR010… × 6, TR020… × 2». */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let css = false;
  function addCss() {
    if (css) return; css = true; const st = document.createElement('style');
    st.textContent = `.tfx table{border-collapse:collapse;width:100%}.tfx td{padding:3px 4px;border-bottom:1px solid #eee;vertical-align:middle;font-size:13px}
.tfx img{width:40px;height:40px;object-fit:contain;background:#f6f6f6;border-radius:6px}.tfx .nm{color:#555;font-size:12px;max-width:260px}
.tfx input.q{width:52px;padding:3px;text-align:center}.tfx .add{position:relative;margin-top:6px}.tfx .add input{width:100%;padding:5px 8px;border:1px solid #bbb;border-radius:8px;box-sizing:border-box}
.tfx .sug{position:absolute;left:0;right:0;top:100%;background:#fff;border:1px solid #ccc;border-radius:8px;max-height:300px;overflow:auto;z-index:9700;box-shadow:0 6px 20px rgba(0,0,0,.15)}
.tfx .sug div{display:flex;gap:8px;align-items:center;padding:4px 6px;cursor:pointer;font-size:12px}.tfx .sug div:hover{background:#f3f3f3}.tfx .sug img{width:34px;height:34px}
.tfx .sum{color:#555;font-size:12px;margin-top:4px}
.tfx-ov{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:9600;display:flex;align-items:center;justify-content:center}
.tfx-box{background:#fff;border-radius:14px;padding:16px 18px;width:min(640px,94vw);max-height:90vh;overflow:auto;box-shadow:0 10px 40px rgba(0,0,0,.25)}.tfx-box h3{margin:0 0 8px;font-size:17px}`;
    document.head.appendChild(st);
  }
  const img = a => { const x = MT.get(a); return x && MT.imgOf ? MT.imgOf(x) : ''; };
  /** Светильники системы: сначала того же цвета, в прайсе. */
  function pool(system, color, q) {
    const all = MT.catalog.concat(MT.extra || []);
    let L = all.filter(x => MT.kind(x) === 'трековый' && (!system || x.c === system));
    if (!L.length && system) L = all.filter(x => MT.kind(x) === 'трековый');
    const words = String(q || '').toLowerCase().split(/\s+/).filter(Boolean);
    if (words.length) L = L.filter(x => { const s = (x.a + ' ' + (x.n || '') + ' ' + (x.se || '') + ' ' + (x.col || '')).toLowerCase(); return words.every(w => s.includes(w)); });
    const col = String(color || '').toLowerCase().slice(0, 4);
    const score = x => (MT.inPrice && MT.inPrice(x) ? 0 : 10) + (col && String(x.col || '').toLowerCase().startsWith(col) ? 0 : 5);
    return L.sort((a, b) => score(a) - score(b) || (a.p || 0) - (b.p || 0)).slice(0, 40);
  }
  const text = list => (list || []).filter(f => f.a && f.qty > 0).map(f => `${f.a} × ${f.qty}`).join(', ');
  function editor(el, o) {
    addCss(); let list = (o.list || []).map(f => ({ a: f.a, qty: +f.qty || 1 }));
    const fire = () => o.onChange && o.onChange(list.filter(f => f.a && f.qty > 0));
    function draw() {
      const W = list.reduce((t, f) => t + ((MT.get(f.a) || {}).w || 0) * f.qty, 0), N = list.reduce((t, f) => t + f.qty, 0);
      el.innerHTML = `<div class="tfx"><table>${list.map((f, i) => { const x = MT.get(f.a) || {};
        return `<tr><td><img src="${esc(img(f.a))}" alt=""></td><td><b>${esc(f.a)}</b><div class="nm">${esc(x.n || 'нет в каталоге')}${x.w ? ` · ${x.w} Вт` : ''}${x.p ? ` · ${x.p.toLocaleString('ru')} ₽` : ''}</div></td>
          <td><input class="q" type="number" min="0" data-q="${i}" value="${f.qty}"> шт</td><td><button class="b ghost sm" data-x="${i}" title="Убрать">✕</button></td></tr>`; }).join('') || '<tr><td class="mute">Светильников пока нет — добавьте модель.</td></tr>'}</table>
        <div class="add"><input placeholder="＋ модель: артикул, серия или «спот черный 3000»" data-s><div class="sug" hidden></div></div>
        ${N ? `<div class="sum">Всего ${N} шт${W ? `, ${Math.round(W)} Вт` : ''}</div>` : ''}</div>`;
      el.querySelectorAll('[data-q]').forEach(x => x.onchange = () => { list[+x.dataset.q].qty = Math.max(0, Math.round(+x.value || 0)); fire(); setTimeout(draw, 0); });
      el.querySelectorAll('[data-x]').forEach(x => x.onclick = () => { list.splice(+x.dataset.x, 1); fire(); draw(); });
      const inp = el.querySelector('[data-s]'), sug = el.querySelector('.sug');
      const show = () => { const L = pool(o.system, o.color, inp.value); sug.hidden = !L.length;
        sug.innerHTML = L.map(x => `<div data-a="${esc(x.a)}"><img src="${esc(img(x.a))}" alt=""><span><b>${esc(x.a)}</b> ${esc((x.n || '').slice(0, 70))}${x.w ? ` · ${x.w} Вт` : ''}${x.p ? ` · ${x.p.toLocaleString('ru')} ₽` : ''}</span></div>`).join('');
        sug.querySelectorAll('[data-a]').forEach(d => d.onmousedown = e => { e.preventDefault(); const a = d.dataset.a, f = list.find(v => v.a === a); if (f) f.qty++; else list.push({ a, qty: 1 }); fire(); setTimeout(draw, 0); }); };
      inp.oninput = show; inp.onfocus = show; inp.onblur = () => setTimeout(() => { sug.hidden = true; }, 150);
      inp.onkeydown = e => { if (e.key === 'Enter') { const x = MT.get(inp.value.trim()); if (x) { list.push({ a: x.a, qty: 1 }); fire(); setTimeout(draw, 0); } } };
    }
    draw();
    return { get: () => list.filter(f => f.a && f.qty > 0), set: v => { list = (v || []).slice(); draw(); } };
  }
  function open(o = {}) {
    addCss();
    return new Promise(res => {
      const ov = document.createElement('div'); ov.className = 'tfx-ov';
      ov.innerHTML = `<div class="tfx-box"><h3>Светильники на трек${o.system ? ` · ${esc(o.system)}` : ''}</h3><div data-ed></div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px"><button class="b ghost" data-c>Отмена</button><button class="b" data-ok>Готово</button></div></div>`;
      document.body.appendChild(ov);
      const ed = editor(ov.querySelector('[data-ed]'), o);
      const done = v => { ov.remove(); document.removeEventListener('keydown', key); res(v); };
      const key = e => { if (e.key === 'Escape') done(null); };
      document.addEventListener('keydown', key);
      ov.querySelector('[data-c]').onclick = () => done(null);
      ov.querySelector('[data-ok]').onclick = () => done(ed.get());
      ov.onclick = e => { if (e.target === ov) done(null); };
    });
  }
  window.TRACKFX = { editor, open, text, pool };
})();
