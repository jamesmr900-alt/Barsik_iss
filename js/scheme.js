/* Схемы подключения в стиле sPlan инженера Maytoni: устройства (лицевые панели из vendor/devices), клеммы, провода по цветам, рамки, примечания, штамп.
   MT_SCHEME.render(spec) → { sheets: [{ title, svg }], errors, devices }; MT_SCHEME.pdf(spec) — многостраничный PDF (A4 альбом). */
(function () {
  'use strict';
  const DEV = window.MT_DEV || {}, DT = window.MT_DEV_TERMS || {};
  const BASE = 'vendor/devices/';
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const FONT = "Arial, 'DejaVu Sans', sans-serif";
  let ARL = null;   // библиотека Arlight: артикул → файл (только по прямой просьбе)
  fetch(BASE + 'index.json').then(r => r.json()).then(j => { ARL = j.arlight || {}; }).catch(() => { ARL = {}; });
  // Wiren Board: УГО из базы AutoCAD Electrical производителя (scripts/import_wirenboard.mjs) — точные клеммы, рядом фото модуля
  let WB = null; const WBA = {};
  const wbn = s => String(s || '').toUpperCase().replace(/^WIREN\s*BOARD\s*/, 'WB').replace(/[\s._\/-]+/g, '');
  fetch(BASE + 'wirenboard/index.json').then(r => r.json()).then(j => { WB = j; for (const [k, v] of Object.entries(j)) for (const n of [k, v.model]) { const a = wbn(n); if (!WBA[a]) WBA[a] = k; const b = a.replace(/V\d+(\d|\.\d+)*$/, ''); if (b !== a && !WBA[b]) WBA[b] = k; } }).catch(() => { WB = {}; });
  const wbKey = art => { if (!WB || !art) return null; const a = wbn(art); return WBA[a] || WBA[a.replace(/V\d+(\d|\.\d+)*$/, '')] || (/^WB|^WBIO/.test(a) ? null : WBA['WB' + a]) || null; };
  const SIZES = {};   // размеры картинок лицевых панелей
  function faceSize(file) {
    if (SIZES[file]) return SIZES[file];
    const im = new Image(); im.onload = () => { SIZES[file] = [im.naturalWidth, im.naturalHeight]; }; im.src = BASE + file;
    return null;
  }
  Object.values(DEV).forEach(d => faceSize(d.face));
  ['rotary-white', 'rotary-black', 'keypad-white'].forEach(p => faceSize('parts/' + p + '.png'));
  const KNOWN_WH = { 'maytoni/721008.png': [521, 536], 'maytoni/721010.png': [539, 543], 'maytoni/721012.png': [725, 367], 'maytoni/721013.png': [726, 391], 'maytoni/721017.png': [682, 314],
    'maytoni/721018.png': [156, 584], 'maytoni/721019.png': [578, 520], 'maytoni/721021.png': [530, 521], 'maytoni/721047.png': [691, 527], 'maytoni/725006.png': [1100, 98], 'maytoni/725015.png': [1100, 149],
    'maytoni/734006.png': [725, 305], 'maytoni/742002.png': [1044, 457], 'maytoni/771001.png': [721, 391], 'maytoni/821015.png': [325, 323], 'maytoni/MD003.png': [656, 479], 'maytoni/MD004.png': [656, 474],
    'maytoni/MSN002.png': [475, 343], 'parts/rotary-white.png': [600, 590], 'parts/rotary-black.png': [600, 631], 'parts/keypad-white.png': [480, 504] };
  const wh = f => SIZES[f] || KNOWN_WH[f] || [400, 300];
  const PHOTOS = {};   // артикул светильника → data URL фото (preload)

  /* ---------- цвета проводов ---------- */
  const COL = { L: '#8b4513', Lout: '#e53935', push: '#22b14c', rsA: '#e0b000', rsB: '#8d8d8d', N: '#1565c0', PE: '#2e7d32', da1: '#ff4fa3', da2: '#26b5f0', plus: '#e53935', minus: '#111', p48: '#e0a800', cw: '#4fc3f7', ww: '#ff9800',
    r: '#e53935', g: '#43a047', b: '#1e88e5', w: '#9e9e9e', data: '#2e7d32', clk: '#1565c0', eth: '#607d8b', ctl: '#ff8c00', other: '#555' };
  const KIND_RU = { L: 'L', Lout: 'L out (на нагрузку)', push: 'Push L (от кнопки)', rsA: 'RS-485 A', rsB: 'RS-485 B', N: 'N', PE: 'PE', da1: 'DALI', da2: 'DALI', plus: '+', minus: '−', p48: '+48В', cw: 'CW', ww: 'WW', data: 'DATA', clk: 'CLK', eth: 'Ethernet', ctl: 'управление' };
  function kindOf(label, idx) {
    const s = String(label || '').toUpperCase().replace(/\s/g, '');
    if (/^OUT\d?$|^LOUT$|^L-?OUT$/.test(s)) return 'Lout';
    if (/^PUSHL$|^PUSH$/.test(s)) return 'push';
    if (/^(AC-?)?L\d?$|^R\d[AB]$|^L\d$/.test(s)) return 'L';
    if (/^(AC-?)?N\d?$/.test(s)) return 'N';
    if (/^(PE|G|GND-PE|⏚)$/.test(s)) return 'PE';
    if (/^DA[+]?$|^DA1$|^DA3$|^DALI\+?$/.test(s)) return idx % 2 ? 'da2' : 'da1';
    if (/^DA[-2]$|^DA4$/.test(s)) return 'da2';
    if (/48V?\+|^\+48/.test(s)) return 'p48';
    if (/^(V\+|\+V|\+|\+24V|24V?\+|LED\+|DC\+|\+12V|DC48V\+)$/.test(s)) return 'plus';
    if (/^(V-|-V|-|−|GND|0V|24V?-|LED-|DC-|DC48V-|48V?-)$/.test(s)) return 'minus';
    if (/^CW-?$/.test(s)) return 'cw'; if (/^WW-?$/.test(s)) return 'ww';
    if (/^R-?$/.test(s)) return 'r'; if (/^G-$/.test(s)) return 'g'; if (/^B-?$/.test(s)) return 'b'; if (/^W-?$/.test(s)) return 'w';
    if (/DATA|^DI$|^DO$|^FDI$|^FDO$/.test(s)) return /^F/.test(s) ? 'clk' : 'data';
    if (/CLK/.test(s)) return 'clk';
    if (/ETH|ETHERNET|RJ45|LAN/.test(s)) return 'eth';
    if (/^(K\d|S\d|COM|PUSHN|SW|IN\d?)$/.test(s)) return 'ctl';
    return 'other';
  }

  /* ---------- устройство → геометрия ---------- */
  const GEN_W = { mains: 120, arrow: 150, luminaire: 90, strip: 300, neon: 300, button: 70, breaker: 60, contactor: 90, router: 150, tablet: 120, track: 340, box: 180, sensor: 90, psu: 200 };
  function termsFrom(spec) {   // ["L","N"] или {top:[…],…} → [{id,label,side,at}]
    if (!spec) return [];
    const out = [], used = {};
    const push = (side, list) => list.forEach((t, i) => { const label = typeof t === 'string' ? t : t.label || t.id; let id = typeof t === 'string' ? t : t.id || t.label;
      used[id] = (used[id] || 0) + 1; if (used[id] > 1) id = id + used[id];
      out.push({ id, label, side, at: (i + 1) / (list.length + 1) }); });
    if (Array.isArray(spec)) push('bottom', spec); else for (const s of ['top', 'bottom', 'left', 'right']) if (spec[s]) push(s, spec[s]);
    // повторяющиеся подписи (DA, DA) получают id DA и DA2 — плюс синонимы DA1
    return out;
  }
  function makeDevice(d, opts, errors) {
    const art = String(d.article || '').trim(), up = art.toUpperCase();
    const cat = art && window.MT && MT.get ? MT.get(art) : null;
    const lib = DEV[up] || DEV[art], gen = DT[up] || DT[art];
    const RU = { luminaire: 'Светильник', strip: 'Лента', neon: 'Неон', track: 'Трек', psu: 'Блок питания', button: 'Кнопка', breaker: 'Автомат', contactor: 'Контактор', sensor: 'Датчик', module: 'Модуль' };
    const o = { id: d.id, art, d, label: d.label || (lib && lib.title) || (gen && gen.title) || (cat && cat.n) || RU[d.type] || '', terms: [], brand: d.brand || 'MAYTONI' };
    const wk = !lib && wbKey(art);
    if (wk && (!d.type || d.type === 'module' || d.type === 'box')) {
      const S = WB[wk], sc = d.scale || 3.2, [x0, y0, x1, y1] = S.bb;
      Object.assign(o, { type: 'wbsym', sym: S, sc, w: Math.round((x1 - x0) * sc), h: Math.round((y1 - y0) * sc), art: S.model, label: d.label || '', brand: 'Wiren Board' });
      const used = {};
      o.terms = S.terms.map(t => { let id = t.label; used[id] = (used[id] || 0) + 1; if (used[id] > 1) id = id + '#' + used[id];
        const at = t.side === 'top' || t.side === 'bottom' ? (t.x - x0) / (x1 - x0) : (y1 - t.y) / (y1 - y0); const L = t.label.toUpperCase(), k = /^A(\/L)?$/.test(L) ? 'rsA' : /^B(\/H)?$/.test(L) ? 'rsB' : /^V\+$|^VIN$|^VOUT$|^5VOUT$|^5V$/.test(L) ? 'plus' : /^I?GND$/.test(L) ? 'minus' : /^L\d?$|^COM\d?$|^C\d?$/.test(L) ? 'L' : /^N\d?$/.test(L) ? 'N' : L === 'PE' ? 'PE' : /^(K|O|NO|NC)\d*$/.test(L) ? 'Lout' : null;
        return { id, label: t.label, side: t.side, at, n: t.n, k }; });
      if (S.photo && d.photo !== false) { const ph = Math.min(o.h, 260), pw = Math.round(ph * (S.pw || 400) / (S.ph || 560)); o.ph = { w: pw, h: ph, href: BASE + S.photo }; }
      o.count = +d.count || 1; return o;
    }
    let type = d.type || (lib ? 'face' : gen ? (gen.panel ? 'panel' : gen.sensor ? 'sensor' : gen.psu ? 'psu' : 'module') : '');
    if (!type && cat) { const k = window.MT.kind ? MT.kind(cat) : ''; type = /блок питания/.test(k) ? 'psu' : /лента/.test(k) ? 'strip' : /трековый|шинопровод/.test(k) ? 'luminaire' : /светильник|встраиваем|накладн|подвес|настен|потолоч|прожектор|линейн/.test(k + ' ' + (cat.n || '').toLowerCase()) ? 'luminaire' : 'module'; }
    if (!type) type = 'box';
    // Arlight — только если разрешено
    if (type === 'module' && !lib && ARL && ARL[art] && opts.allow_arlight) { type = 'face'; o.face = ARL[art].file.replace(BASE, ''); o.brand = 'Arlight'; }
    if (/^arlight$/i.test(o.brand) && !opts.allow_arlight) { errors.push(`${d.id}: устройства Arlight — только по прямой просьбе (allow_arlight)`); o.brand = 'MAYTONI'; }
    o.type = type;
    if (type === 'face') {
      o.face = o.face || lib.face; const [iw, ih] = wh(o.face); o.w = d.w || (lib && lib.w) || 220; o.h = Math.round(o.w * ih / iw);
      o.terms = lib ? lib.terms.map(t => Object.assign({ label: t.id }, t)) : termsFrom(d.terms);
    } else if (type === 'panel') {
      o.face = 'parts/' + ((gen && gen.panel) || d.panel || 'rotary-white') + '.png'; o.w = d.w || 120; const [iw, ih] = wh(o.face); o.h = Math.round(o.w * ih / iw);
      o.terms = termsFrom(d.terms || gen.terms);
    } else {
      o.w = d.w || GEN_W[type] || 190;
      o.h = d.h || ({ mains: 80, arrow: 40, luminaire: 90, strip: 26, neon: 30, button: 70, breaker: 80, contactor: 90, router: 70, tablet: 90, track: 26, sensor: 70 }[type] || 0);
      const defTerms = { mains: { right: ['L', 'N', 'PE'] }, arrow: { left: ['in'] }, luminaire: { top: ['L', 'N'] }, strip: { left: ['+', '-'] }, neon: { left: ['L', 'N'] }, button: { bottom: ['1', '2'] },
        breaker: { top: ['1'], bottom: ['2'] }, contactor: { top: ['A1', '1'], bottom: ['A2', '2'] }, router: { bottom: ['ETH1', 'ETH2'] }, tablet: { bottom: [] }, track: { left: ['L', 'N', 'PE'] },
        sensor: { bottom: ['DA', 'DA'] }, psu: { left: ['L', 'N', 'G'], right: ['+', '-'] }, module: { bottom: ['L', 'N'] }, box: { bottom: [] } }[type] || { bottom: [] };
      o.terms = termsFrom(d.terms || (gen && gen.terms) || defTerms);
      if (['strip', 'neon', 'track'].includes(type)) { const n = Math.max(...['left', 'right'].map(s => o.terms.filter(t => t.side === s).length), 1); o.h = Math.max(o.h, n * 18 + 8); }
      if (!o.h) { const n = Math.max(...['left', 'right'].map(s => o.terms.filter(t => t.side === s).length), 2); o.h = Math.max(90, n * 22 + 30); }
      if (type === 'module' || type === 'psu') { const n = Math.max(...['top', 'bottom'].map(s => o.terms.filter(t => t.side === s).length), 0); o.w = Math.max(o.w, n * 30 + 30); }
      { const lw = Math.max(0, ...['top', 'bottom'].map(sd => o.terms.filter(t => t.side === sd).reduce((a, t) => a + Math.max(26, String(t.label).length * 7.5 + 10), 0))); if (!d.w) o.w = Math.max(o.w, lw + 16); }
      o.spec = d.spec || (gen && gen.spec) || '';
    }
    if (type === 'luminaire' && art && PHOTOS[art] && d.photo !== false) { o.photo = PHOTOS[art]; o.w = d.w || 130; o.h = d.h || 130; o.terms = termsFrom(d.terms || { top: ['L', 'N'] }); }
    o.count = +d.count || 1;
    return o;
  }
  const TERM = 13, STUB = 18;
  function termPos(o, t) {   // точка подключения провода (снаружи клеммы)
    const x = o.x, y = o.y;
    if (t.side === 'top') return { x: x + o.w * t.at, y: y - TERM, dir: [0, -1] };
    if (t.side === 'bottom') return { x: x + o.w * t.at, y: y + o.h + TERM, dir: [0, 1] };
    if (t.side === 'left') return { x: x - TERM, y: y + o.h * t.at, dir: [-1, 0] };
    return { x: x + o.w + TERM, y: y + o.h * t.at, dir: [1, 0] };
  }
  function findTerm(o, ref) {
    const r = String(ref || '').trim(), R = r.toUpperCase();
    return o.terms.find(t => t.id === r) || o.terms.find(t => t.id.toUpperCase() === R) || o.terms.find(t => String(t.label).toUpperCase() === R)
      || (/^DA1$/.test(R) && o.terms.find(t => t.id === 'DA')) || (/^DA2$/.test(R) && o.terms.filter(t => /^DA/i.test(t.label)).slice(1)[0])
      || (/^(L|N)$/.test(R) && o.terms.find(t => String(t.label).toUpperCase() === 'AC-' + R)) || (R === 'PE' && o.terms.find(t => /^G$/i.test(t.id)))
      || (/^\+/.test(R) && o.terms.find(t => kindOf(t.label) === 'plus')) || (/^-/.test(R) && o.terms.find(t => kindOf(t.label) === 'minus'));
  }

  /* ---------- отрисовка устройств ---------- */
  function wrap(s, n) { const w = String(s).split(/\s+/), out = []; let cur = ''; for (const x of w) { if ((cur + ' ' + x).trim().length > n && cur) { out.push(cur); cur = x; } else cur = (cur + ' ' + x).trim(); } if (cur) out.push(cur); return out; }
  function drawDevice(o) {
    const { x, y, w, h } = o; let g = '';
    const shadow = o.count > 1 ? [2, 1].map(k => `<rect x="${x + k * 8}" y="${y - k * 8}" width="${w}" height="${h}" fill="#ddd" stroke="#999"/>`).join('') : '';
    g += shadow;
    if (o.type === 'wbsym') {
      const S = o.sym, sc = o.sc, [x0, , , y1] = S.bb, X = v => (x + (v - x0) * sc).toFixed(1), Y = v => (y + (y1 - v) * sc).toFixed(1);
      let d = '';
      for (const p of S.g) {
        if (p[0] === 'L') d += `M${X(p[1])} ${Y(p[2])}L${X(p[3])} ${Y(p[4])}`;
        else if (p[0] === 'C') g += `<circle cx="${X(p[1])}" cy="${Y(p[2])}" r="${(p[3] * sc).toFixed(1)}" fill="none" stroke="#222" stroke-width="1.2"/>`;
        else if (p[0] === 'A') { const [, cx, cy, r, a0, a1] = p; let da = a1 - a0; if (da < 0) da += 2 * Math.PI; const sx = cx + r * Math.cos(a0), sy = cy + r * Math.sin(a0), ex = cx + r * Math.cos(a1), ey = cy + r * Math.sin(a1);
          g += `<path d="M${X(sx)} ${Y(sy)}A${(r * sc).toFixed(1)} ${(r * sc).toFixed(1)} 0 ${da > Math.PI ? 1 : 0} 0 ${X(ex)} ${Y(ey)}" fill="none" stroke="#222" stroke-width="1.2"/>`; }
      }
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#fff"/><path d="${d}" fill="none" stroke="#222" stroke-width="1.2" stroke-linecap="round"/>`;
      for (const t of S.t) { const fs = Math.max(8, Math.min(18, t[3] * sc * 0.95)), rot = t[4] ? ` transform="rotate(${(-t[4] * 180 / Math.PI).toFixed(1)} ${X(t[1])} ${Y(t[2])})"` : '';
        g += `<text x="${X(t[1])}" y="${Y(t[2])}" font-size="${fs.toFixed(1)}"${t[5] === 1 ? ' text-anchor="middle"' : t[5] === 2 ? ' text-anchor="end"' : ''}${rot} fill="#111"${/^WB|^WIREN|^WBIO/i.test(t[0]) ? ' font-weight="bold"' : ''}>${esc(t[0])}</text>`; }
      for (const t of o.terms) { const p = termPos(o, t); g += `<circle cx="${(p.x - p.dir[0] * TERM).toFixed(1)}" cy="${(p.y - p.dir[1] * TERM).toFixed(1)}" r="2.6" fill="#222"/><path d="M${(p.x - p.dir[0] * TERM).toFixed(1)} ${(p.y - p.dir[1] * TERM).toFixed(1)}L${p.x.toFixed(1)} ${p.y.toFixed(1)}" stroke="#222" stroke-width="1.2"/>`; }
      if (o.ph) g += `<image href="${o.ph.href}" x="${x + w + 18}" y="${y}" width="${o.ph.w}" height="${o.ph.h}" preserveAspectRatio="xMidYMid meet"/>`;
      return g;
    }
    if (o.face) g += `<image href="${BASE + o.face}" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="none"/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none" stroke="#222" stroke-width="1"/>`;
    else if (o.type === 'module' || o.type === 'box' && o.art) {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3" fill="#111" stroke="#000"/>`;
      g += `<text x="${x + w - 8}" y="${y + 16}" fill="#fff" font-size="12" font-weight="bold" text-anchor="end" letter-spacing="1">${esc(o.brand === 'Arlight' ? 'Arlight' : 'MAYTONI')}</text>`;
      const lines = [o.art, ...wrap(o.label, Math.max(14, Math.floor(w / 7.5))).slice(0, 3), o.spec].filter(Boolean);
      lines.forEach((l, i) => g += `<text x="${x + 8}" y="${y + 34 + i * 14}" fill="#fff" font-size="${i ? 10.5 : 12}" ${i ? '' : 'font-weight="bold"'}>${esc(l)}</text>`);
    } else if (o.type === 'psu') {
      const v = /48/.test(o.d.voltage || (DT[o.art] || {}).psu || o.label) ? '48' : o.d.voltage || '24';
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3" fill="#fafafa" stroke="#333" stroke-width="1.3"/>`;
      g += `<text x="${x + w / 2}" y="${y + h / 2 - 6}" font-size="13" font-weight="bold" text-anchor="middle">БЛОК ПИТАНИЯ DC${esc(v)}V</text>`;
      g += `<text x="${x + w / 2}" y="${y + h / 2 + 12}" font-size="11" text-anchor="middle">${esc(o.art || '')}${o.d.power ? ' · ' + esc(o.d.power) + ' Вт' : ''}</text>`;
      g += `<text x="${x + w - 6}" y="${y + 13}" font-size="9" text-anchor="end" letter-spacing="1" fill="#555">MAYTONI</text>`;
    } else if (o.type === 'luminaire' && o.photo) {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="#fff" stroke="#ccc"/><image href="${o.photo}" x="${x + 4}" y="${y + 4}" width="${w - 8}" height="${h - 8}" preserveAspectRatio="xMidYMid meet"/>`;
    } else if (o.type === 'luminaire') {
      const cx = x + w / 2, cy = y + h / 2, r = Math.min(w, h) / 2 - 6;
      g += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#fff8e1" stroke="#333" stroke-width="1.5"/><path d="M${cx - r * .7} ${cy - r * .7}L${cx + r * .7} ${cy + r * .7}M${cx + r * .7} ${cy - r * .7}L${cx - r * .7} ${cy + r * .7}" stroke="#333" stroke-width="1.5"/>`;
    } else if (o.type === 'strip' || o.type === 'neon' || o.type === 'track') {
      const fill = o.type === 'track' ? '#222' : o.type === 'neon' ? '#ffe9b0' : 'url(#stripG)';
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${o.type === 'neon' ? h / 2 : 3}" fill="${fill}" stroke="#333"/>`;
      if (o.type === 'strip') for (let i = x + 12; i < x + w - 6; i += 16) g += `<rect x="${i}" y="${y + h / 2 - 4}" width="8" height="8" fill="#fff59d" stroke="#bfa400" stroke-width=".6"/>`;
      if (o.d.length) g += `<text x="${x + w / 2}" y="${y + h + 26}" font-size="11" text-anchor="middle">${esc(o.d.length)}</text>`;
    } else if (o.type === 'button') {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="#fff" stroke="#666"/><rect x="${x + 12}" y="${y + 12}" width="${w - 24}" height="${h - 24}" rx="4" fill="#f2f2f2" stroke="#999"/>`;
    } else if (o.type === 'breaker') {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#fff" stroke="#333"/><path d="M${x + w / 2} ${y}V${y + h * .35}L${x + w * .8} ${y + h * .62}M${x + w / 2} ${y + h * .7}V${y + h}" stroke="#333" stroke-width="1.6" fill="none"/>`;
      g += `<text x="${x + w + 4}" y="${y + h / 2}" font-size="11">${esc(o.d.rating || 'QF')}</text>`;
    } else if (o.type === 'contactor') {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#fff" stroke="#333"/><rect x="${x + 10}" y="${y + h * .35}" width="${w * .35}" height="${h * .3}" fill="none" stroke="#333"/>`;
      g += `<path d="M${x + w * .7} ${y + 6}V${y + h * .38}L${x + w * .86} ${y + h * .6}M${x + w * .7} ${y + h * .68}V${y + h - 6}" stroke="#333" stroke-width="1.4" fill="none"/><text x="${x + w / 2}" y="${y + h - 4}" font-size="10" text-anchor="middle">KM</text>`;
    } else if (o.type === 'router') {
      g += `<rect x="${x}" y="${y + 18}" width="${w}" height="${h - 18}" rx="6" fill="#eceff1" stroke="#455a64"/><path d="M${x + 20} ${y + 18}V${y}M${x + w - 20} ${y + 18}V${y}" stroke="#455a64" stroke-width="3"/>`;
      g += `<text x="${x + w / 2}" y="${y + h / 2 + 14}" font-size="12" text-anchor="middle">Роутер</text>`;
    } else if (o.type === 'tablet') {
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="#263238"/><rect x="${x + 8}" y="${y + 8}" width="${w - 16}" height="${h - 16}" rx="3" fill="#90caf9"/><text x="${x + w / 2}" y="${y + h / 2 + 4}" font-size="11" text-anchor="middle">Maytoni Smart</text>`;
    } else if (o.type === 'sensor') {
      g += `<circle cx="${x + w / 2}" cy="${y + h / 2}" r="${h / 2 - 2}" fill="#fff" stroke="#333"/><circle cx="${x + w / 2}" cy="${y + h / 2}" r="${h / 4}" fill="#e0e0e0" stroke="#777"/>`;
    } else if (o.type === 'mains') {
      g += `<text x="${x + w - 40}" y="${y - 8}" font-size="17" font-weight="bold" text-anchor="end">~230В</text>`;
      o.terms.forEach(t => { const p = termPos(o, t); g += `<path d="M${x} ${p.y}H${p.x - 4}" stroke="${COL[kindOf(t.label)] || '#333'}" stroke-width="2.5"/><text x="${x - 6}" y="${p.y + 5}" font-size="15" font-weight="bold" text-anchor="end">${esc(t.label)}</text>`; });
      g += `<path d="M${x + 4} ${y}V${y + h}" stroke="#333" stroke-width="2"/>`;
      return g;
    } else if (o.type === 'arrow') {
      const p = termPos(o, o.terms[0]);
      g += `<path d="M${x} ${y + h / 2}H${x + w - 14}" stroke="#333" stroke-width="2"/><path d="M${x + w - 16} ${y + h / 2 - 7}L${x + w} ${y + h / 2}L${x + w - 16} ${y + h / 2 + 7}Z" fill="#333"/>`;
      wrap(o.label, 26).slice(0, 3).forEach((l, i) => g += `<text x="${x + w + 6}" y="${y + h / 2 + 4 + i * 13}" font-size="11.5">${esc(l)}</text>`);
      return g;
    } else {   // box без артикула
      g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="#fff" stroke="#333"/>`;
      wrap(o.label, Math.floor(w / 7)).slice(0, 4).forEach((l, i) => g += `<text x="${x + w / 2}" y="${y + 22 + i * 14}" font-size="11" text-anchor="middle">${esc(l)}</text>`);
    }
    // клеммы
    for (const t of o.terms) {
      const p = termPos(o, t), hz = t.side === 'left' || t.side === 'right';
      const cx = hz ? (t.side === 'left' ? o.x - TERM : o.x + o.w) : p.x - TERM / 2, cy = hz ? p.y - TERM / 2 : (t.side === 'top' ? o.y - TERM : o.y + o.h);
      if (!o.face) g += `<rect x="${cx}" y="${cy}" width="${TERM}" height="${TERM}" fill="#3c9a3c" stroke="#1b5e20"/><circle cx="${cx + TERM / 2}" cy="${cy + TERM / 2}" r="3" fill="#cfd8dc" stroke="#455a64" stroke-width=".7"/>`;
      else g += `<rect x="${cx + 2}" y="${cy + 2}" width="${TERM - 4}" height="${TERM - 4}" fill="#9e9e9e" stroke="#424242"/>`;
      {
        const lx = t.side === 'left' ? cx - 3 : t.side === 'right' ? cx + TERM + 3 : p.x, ly = t.side === 'top' ? cy - 3 : t.side === 'bottom' ? cy + TERM + 10 : p.y - 6;
        const anchor = t.side === 'left' ? 'end' : t.side === 'right' ? 'start' : 'middle';
        const same = o.terms.filter(z => z.side === t.side).length, span = (t.side === 'left' || t.side === 'right' ? o.h : o.w) / (same + 1), fs = Math.max(9, Math.min(12, span * 0.7));
        g += `<text x="${lx}" y="${ly}" font-size="${fs.toFixed(1)}" font-weight="bold" text-anchor="${anchor}" fill="#333" ${HALO.replace('5', '3')}>${esc(t.label)}</text>`;
      }
    }
    return g;
  }
  /* ---------- подписи устройств ---------- */
  const tw = (s, fs, bold) => String(s || '').length * fs * (bold ? 0.6 : 0.55);   // ширина текста (оценка)
  function headLines(o) {
    if (['arrow', 'mains'].includes(o.type)) return [];
    let title = o.d.title || (['router', 'tablet', 'box', 'luminaire'].includes(o.type) && !o.d.title ? '' : o.label) || '';
    const art = o.art || '';
    if (art && title.toUpperCase().startsWith(art.toUpperCase())) title = title.slice(art.length).replace(/^[\s·:—-]+/, '');   // «721019 721019 …» — артикул один раз
    if (o.type === 'luminaire' && !o.d.title) return [];   // у светильника подпись снизу (name)
    const one = [art, title].filter(Boolean).join('  ');
    if (!one) return [];
    if (tw(one, 15, true) <= Math.max(o.w * 1.25, 230) || !art || !title) return [one];
    return [art, ...wrap(title, Math.max(22, Math.floor(o.w * 1.3 / 8.5))).slice(0, 2)];
  }
  function headOf(o) {
    const lines = headLines(o), topT = o.terms.filter(t => t.side === 'top'), leftTop = topT.filter(t => t.at < 0.5);
    const ox = o.x || 0, oy = o.y || 0, x = topT.length ? ox + o.w * Math.max(...topT.map(t => t.at)) + 22 : ox;   // над клеммами сверху подпись не ставим — провода уходят вверх
    const base = oy - (topT.length ? 40 : 12), w = Math.max(0, ...lines.map((l, i) => tw(l, i ? 13.5 : 15, true)));
    return { lines, x, y: base, w, h: lines.length * 18 };
  }
  function nameLines(o) {   // подпись под устройством: «светильник + драйвер» в две строки, крупно «N шт»
    const out = []; const nm = String(o.d.name || '').trim();
    if (nm) nm.split(/\s+\+\s+|\n/).forEach((p, i, a) => wrap(p + (i < a.length - 1 ? ' +' : ''), 26).forEach(l => out.push(l)));
    return out.slice(0, 4);
  }
  function nameOf(o) {
    const lines = nameLines(o), cnt = o.type === 'luminaire' && o.count > 1 ? o.count + ' шт' : '';
    const y0 = (o.y || 0) + o.h + (o.terms.some(t => t.side === 'bottom') ? 40 : 24);
    const w = Math.max(0, ...lines.map(l => tw(l, 14, true)), tw(cnt, 22, true));
    return { lines, cnt, y: y0, w, h: lines.length * 19 + (cnt ? 30 : 0) + (o.d.range ? 20 : 0) };
  }
  function deviceHead(o) {
    const hd = headOf(o), nm = nameOf(o);
    let s = '';
    hd.lines.forEach((l, i) => s += `<text x="${hd.x}" y="${hd.y - (hd.lines.length - 1 - i) * 18}" font-size="${i ? 13.5 : 15}" font-weight="bold">${esc(l)}</text>`);
    const cx = o.x + o.w / 2;
    nm.lines.forEach((l, i) => s += `<text x="${cx}" y="${nm.y + i * 19}" font-size="14" font-weight="bold" text-anchor="middle">${esc(l)}</text>`);
    if (nm.cnt) s += `<text x="${cx}" y="${nm.y + nm.lines.length * 19 + 14}" font-size="22" font-weight="bold" text-anchor="middle">${esc(nm.cnt)}</text>`;
    if (o.count > 1 && o.type !== 'luminaire') s += `<g><rect x="${o.x + o.w - 30}" y="${o.y + o.h - 9}" width="56" height="18" rx="9" fill="#c62828"/><text x="${o.x + o.w - 2}" y="${o.y + o.h + 4}" font-size="11.5" font-weight="bold" fill="#fff" text-anchor="middle">× ${o.count}</text></g>`;
    if (o.d.range) s += `<text x="${cx}" y="${nm.y + nm.h - 4}" font-size="13" font-weight="bold" text-anchor="middle" fill="#c62828">${esc(o.d.range)}</text>`;
    return s;
  }
  function boxesOf(o) {   // занятые прямоугольники устройства с подписями (для проводов и подписей проводов)
    const hd = headOf(o), nm = nameOf(o), cx = o.x + o.w / 2, ts = sd => o.terms.some(t => t.side === sd) ? TERM + 5 : 4;
    const out = [{ x0: o.x - ts('left'), y0: o.y - ts('top'), x1: o.x + o.w + ts('right'), y1: o.y + o.h + ts('bottom') }];   // с клеммами: провод не идёт вплотную по концам клемм
    if (o.ph) out.push({ x0: o.x + o.w + 12, y0: o.y - 4, x1: o.x + o.w + 24 + o.ph.w, y1: o.y + o.ph.h + 4 });
    if (hd.lines.length) out.push({ x0: hd.x - 4, y0: hd.y - hd.h - 2, x1: hd.x + hd.w + 4, y1: hd.y + 5 });
    if (nm.h) out.push({ x0: cx - nm.w / 2 - 4, y0: nm.y - 16, x1: cx + nm.w / 2 + 4, y1: nm.y + nm.h - 10 });
    return out;
  }

  /* ---------- раскладка ---------- */
  const BUS_STEP = 34;
  function layout(devs, busRows) {
    const anyPos = devs.some(o => o.d.x != null && o.d.y != null);
    const rows = {};
    devs.forEach((o, i) => { const r = o.d.row != null ? +o.d.row : anyPos ? 0 : Math.floor(i / 4); o.row = r; (rows[r] = rows[r] || []).push(o); });
    const padX = o => (o.terms.some(t => t.side === 'left') ? 70 : 24) + (o.type === 'mains' ? 50 : 0), padR = o => (o.terms.some(t => t.side === 'right') ? 70 : 24) + (o.type === 'arrow' ? 190 : 0) + (o.ph ? o.ph.w + 30 : 0);
    const slot = o => { const hd = headOf(o), nm = nameOf(o); return Math.max(padX(o) + o.w + padR(o), hd.w + (hd.x - (o.x || 0)) + padX(o) + 30, nm.w + 50); };
    let y = 150; const widths = [];
    const keys = Object.keys(rows).map(Number).sort((a, b) => a - b);
    for (const r of keys) { const list = rows[r].sort((a, b) => (a.d.col ?? 0) - (b.d.col ?? 0)); widths.push(list.reduce((s, o) => s + slot(o) + 70, 0)); }
    // сетка колонок: col одинаковый в разных рядах — устройства друг под другом (дробный col — между колонками)
    const grid = devs.some(o => o.d.col != null) && !anyPos;
    let colX = null;
    if (grid) {
      keys.forEach(r => { let nx = Math.max(-1, ...rows[r].filter(o => o.d.col != null).map(o => Math.ceil(+o.d.col))); rows[r].forEach(o => { o.col = o.d.col != null ? +o.d.col : ++nx; }); });
      const cw = {}; devs.forEach(o => { const c = Math.round(o.col); if (Math.abs(o.col - c) < 0.01) cw[c] = Math.max(cw[c] || 0, slot(o) + 60); });
      const maxC = Math.max(0, ...devs.map(o => Math.ceil(o.col))), start = [], ctr = []; let acc = 0;
      for (let c = 0; c <= maxC; c++) { const w = cw[c] || 140; start[c] = acc; ctr[c] = acc + w / 2; acc += w; }
      colX = c => { const a = Math.floor(c), b = Math.ceil(c); return a === b ? ctr[a] : ctr[a] + (ctr[b] - ctr[a]) * (c - a); };
      widths.length = 0; widths.push(acc);
    }
    const W = Math.max(1500, ...widths);
    const busY = {};
    keys.forEach((r, k) => {
      const list = rows[r]; let x = 60 + Math.max(0, (W - widths[k]) / 2);
      const lanes = busRows[r] || 0;
      if (lanes) { y += 20; busY[r] = []; for (let i = 0; i < lanes; i++) { busY[r].push(y); y += BUS_STEP; } y += 30; }
      const top = Math.max(...list.map(o => { const hd = headOf(o); return (o.terms.some(t => t.side === 'top') ? 46 : 18) + hd.h; })), hmax = Math.max(...list.map(o => o.h));
      for (const o of list) {
        if (o.d.x != null && o.d.y != null) { o.x = +o.d.x; o.y = +o.d.y; continue; }
        if (grid) { o.x = 60 + Math.max(0, (W - widths[0]) / 2) + colX(o.col) - o.w / 2 + (padX(o) - padR(o)) / 2; o.y = y + top + (hmax - o.h) / 2; continue; }
        const s = slot(o), base = padX(o) + o.w + padR(o);
        o.x = x + padX(o) + Math.max(0, (s - base) / 2); o.y = y + top + (hmax - o.h) / 2; x += s + 70;
      }
      const below = Math.max(...list.map(o => { const nm = nameOf(o); return (o.terms.some(t => t.side === 'bottom') ? 40 : 24) + nm.h; }));
      y += top + hmax + below + 110;
    });
    return { W: W + 120, H: y, busY };
  }

  /* ---------- провода ---------- */
  function route(a, b, k) {
    const off = (k % 7) * 7;
    const A = { x: a.x + a.dir[0] * (STUB + off), y: a.y + a.dir[1] * (STUB + off) }, B = { x: b.x + b.dir[0] * (STUB + off), y: b.y + b.dir[1] * (STUB + off) };
    const pts = [a, A];
    const va = a.dir[0] === 0, vb = b.dir[0] === 0;
    if (va && vb) { const ym = (A.y + B.y) / 2 + off; pts.push({ x: A.x, y: ym }, { x: B.x, y: ym }); }
    else if (!va && !vb) { const xm = (A.x + B.x) / 2 + off; pts.push({ x: xm, y: A.y }, { x: xm, y: B.y }); }
    else if (va) pts.push({ x: A.x, y: B.y }); else pts.push({ x: B.x, y: A.y });
    pts.push(B, b);
    return pts;
  }
  /* Трассировка по сетке (A*): провода огибают устройства и подписи; разные цепи не идут друг по другу и держат зазор ≥ 2 клеток,
     пересекаются только поперёк; провода одной цепи (одна клемма, одна шина) могут сливаться. */
  function makeRouter(boxes, W, H) {
    const C = 8, gw = Math.ceil(W / C) + 4, gh = Math.ceil(H / C) + 4, N = gw * gh;
    const block = new Uint8Array(N), oH = new Int32Array(N).fill(-1), oV = new Int32Array(N).fill(-1);   // -1 свободно, -2 несколько цепей
    const cell = (x, y) => [Math.max(0, Math.min(gw - 1, Math.round(x / C))), Math.max(0, Math.min(gh - 1, Math.round(y / C)))];
    for (const b of boxes) { const [x0, y0] = cell(b.x0, b.y0), [x1, y1] = cell(b.x1, b.y1); for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) block[j * gw + i] = 1; }
    const occ = (arr, c, net) => arr[c] !== -1 && arr[c] !== net;
    const mark = (arr, c, net) => { arr[c] = arr[c] === -1 || arr[c] === net ? net : -2; };
    const DX = [1, 0, -1, 0], DY = [0, 1, 0, -1];
    function markPath(P, net) {
      for (let i = 0; i < P.length - 1; i++) { const [ax, ay] = cell(P[i].x, P[i].y), [bx, by] = cell(P[i + 1].x, P[i + 1].y);
        if (ay === by) for (let x = Math.min(ax, bx); x <= Math.max(ax, bx); x++) mark(oH, ay * gw + x, net);
        else if (ax === bx) for (let y = Math.min(ay, by); y <= Math.max(ay, by); y++) mark(oV, y * gw + ax, net); }
    }
    function go(a, b, net, bus) {
      const A = { x: a.x + a.dir[0] * STUB, y: a.y + a.dir[1] * STUB };
      const [sx, sy] = cell(A.x, A.y), S = sy * gw + sx;
      let tx, ty, T = -1, inT, h;
      if (bus) { ty = cell(0, bus.y)[1]; const bx0 = cell(bus.x0, 0)[0], bx1 = cell(bus.x1, 0)[0];
        inT = c => ((c / gw) | 0) === ty && c % gw >= bx0 && c % gw <= bx1;
        h = c => { const x = c % gw; return Math.abs(((c / gw) | 0) - ty) + Math.max(0, bx0 - x, x - bx1); }; }
      else { const B = { x: b.x + b.dir[0] * STUB, y: b.y + b.dir[1] * STUB }; [tx, ty] = cell(B.x, B.y); T = ty * gw + tx; inT = c => c === T; h = c => Math.abs(c % gw - tx) + Math.abs(((c / gw) | 0) - ty); }
      const d0 = a.dir[0] === 1 ? 0 : a.dir[1] === 1 ? 1 : a.dir[0] === -1 ? 2 : 3;
      const G = new Float32Array(N * 4).fill(1e9), from = new Int32Array(N * 4).fill(-1);
      const heap = [], push = (k, f) => { heap.push([f, k]); let i = heap.length - 1; while (i > 0) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
      const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
      G[S * 4 + d0] = 0; push(S * 4 + d0, h(S));
      let end = -1, it = 0;
      while (heap.length && it++ < 600000) {
        const [f, k] = pop(), c = k >> 2, d = k & 3, g = G[k]; if (f - h(c) > g + 1e-3) continue;
        if (inT(c)) { end = k; break; }
        const cx = c % gw, cy = (c / gw) | 0;
        for (let nd = 0; nd < 4; nd++) {
          if (nd === ((d + 2) & 3)) continue;
          const nx = cx + DX[nd], ny = cy + DY[nd]; if (nx < 1 || ny < 1 || nx >= gw - 1 || ny >= gh - 1) continue;
          const nc = ny * gw + nx; if (block[nc] && !inT(nc)) continue;
          const hz = nd === 0 || nd === 2, same = hz ? oH : oV, cross = hz ? oV : oH;
          let cost = 1;
          if (nd !== d) { cost += 6; if (occ(oH, c, net) || occ(oV, c, net)) cost += 60; }   // поворот на чужом проводе — слияние
          if (occ(same, nc, net)) cost += 400;                                                // по чужому проводу — нельзя
          else if (same[nc] === net) cost += 0.1;
          if (occ(cross, nc, net)) cost += 4;                                                 // пересечение поперёк
          // зазор: соседние клетки поперёк хода, занятые чужой цепью вдоль того же направления
          for (const e of [1, 2]) for (const sg of [-1, 1]) { const q = hz ? nc + sg * e * gw : nc + sg * e; if (q >= 0 && q < N && occ(same, q, net)) cost += e === 1 ? 30 : 7; }
          const nk = nc * 4 + nd, ng = g + cost; if (ng < G[nk]) { G[nk] = ng; from[nk] = k; push(nk, ng + h(nc)); }
        }
      }
      if (end < 0) return null;
      const cells = []; for (let k = end; k >= 0; k = from[k]) cells.push(k >> 2); cells.reverse();
      const P = cells.map(c => ({ x: (c % gw) * C, y: ((c / gw) | 0) * C }));
      const pts = [a, { x: A.x, y: A.y }];
      const first = P[0]; if (a.dir[0] === 0) pts.push({ x: A.x, y: first.y }); else pts.push({ x: first.x, y: A.y });
      pts.push(...P);
      const lastP = P[P.length - 1];
      if (bus) pts.push({ x: lastP.x, y: bus.y });
      else { const B = { x: b.x + b.dir[0] * STUB, y: b.y + b.dir[1] * STUB }; if (b.dir[0] === 0) pts.push({ x: B.x, y: lastP.y }); else pts.push({ x: lastP.x, y: B.y }); pts.push({ x: B.x, y: B.y }, b); }
      const out = [pts[0]];
      for (let i = 1; i < pts.length - 1; i++) { const p = out[out.length - 1], q = pts[i], r = pts[i + 1];
        if ((Math.abs(p.x - q.x) < .01 && Math.abs(q.x - r.x) < .01) || (Math.abs(p.y - q.y) < .01 && Math.abs(q.y - r.y) < .01)) continue; if (Math.abs(p.x - q.x) < .01 && Math.abs(p.y - q.y) < .01) continue; out.push(q); }
      out.push(pts[pts.length - 1]);
      markPath(out, net);
      return out;
    }
    return { go, markPath };
  }
  /* путь с дугами-обходами: горизонтальный участок перепрыгивает вертикальные провода другой цепи того же цвета */
  function pathHops(pts, hops) {
    const R = 6; let d = `M${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`;
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i - 1], q = pts[i];
      if (Math.abs(p.y - q.y) < .01 && Math.abs(p.x - q.x) > 2 * R) {
        const dir = q.x > p.x ? 1 : -1, xs = hops.filter(v => v.y0 < p.y - 1 && v.y1 > p.y + 1 && (v.x - p.x) * dir > R + 1 && (q.x - v.x) * dir > R + 1).map(v => v.x)
          .sort((a, b) => (a - b) * dir).filter((x, j, arr) => !j || Math.abs(x - arr[j - 1]) > 2 * R + 2);
        for (const x of xs) d += `L${(x - dir * R).toFixed(1)} ${p.y.toFixed(1)}A${R} ${R} 0 0 ${dir > 0 ? 1 : 0} ${(x + dir * R).toFixed(1)} ${p.y.toFixed(1)}`;
      }
      d += `L${q.x.toFixed(1)} ${q.y.toFixed(1)}`;
    }
    return d;
  }
  const pathD = pts => 'M' + pts.map(p => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join('L');
  const HALO = 'stroke="#fff" stroke-width="5" stroke-linejoin="round" paint-order="stroke"';

  /* ---------- лист ---------- */
  function sheetSVG(sh, n, total, spec, opts, errors) {
    const devs = (sh.devices || []).map((d, i) => makeDevice(Object.assign({ id: d.id || 'D' + (i + 1) }, d), opts, errors));
    const byId = {}; devs.forEach(o => byId[o.id] = o);
    // шины-шлейфы: горизонтальные магистрали над рядом устройств, отводы к клеммам
    const buses = (sh.buses || []).map((b, i) => Object.assign({ id: String(b.id || 'B' + (i + 1)), kind: b.kind || 'L', row: b.row != null ? +b.row : 1, label: b.label || '', arrow: b.arrow }, {}));
    const busById = {}; buses.forEach(b => busById[b.id] = b);
    devs.forEach((o, i) => { if (o.d.row == null && !devs.some(z => z.d.x != null)) o.d.row = Math.floor(i / 4); });
    const busRows = {}; buses.forEach(b => { b.lane = busRows[b.row] || 0; busRows[b.row] = b.lane + 1; });
    const box = layout(devs, busRows);
    buses.forEach(b => { b.y = (box.busY[b.row] || [])[b.lane] ?? 120; });
    // разбор проводов
    const ends = [], parsed = [];
    const endOf = s => { const str = String(s || ''); if (/^bus:/i.test(str)) { const id = str.slice(4); return busById[id] ? { bus: busById[id] } : { err: 'нет шины ' + id }; }
      if (busById[str]) return { bus: busById[str] };
      const [a, t] = str.split('.'); const o = byId[a]; if (!o) return { err: 'нет устройства ' + a }; const tm = findTerm(o, t);
      return tm ? { o, t: tm } : { err: `нет клеммы ${t} у ${a} (есть: ${o.terms.map(z => z.id).join(', ')})` }; };
    (sh.wires || []).forEach((w, k) => {
      let A = endOf(w.from), B = endOf(w.to);
      if (A.err || B.err) { errors.push(`лист ${n}: провод ${w.from} → ${w.to}: ${A.err || B.err}`); return; }
      if (A.bus && B.bus) { errors.push(`лист ${n}: провод ${w.from} → ${w.to}: шина с шиной не соединяется`); return; }
      if (A.bus) [A, B] = [B, A];
      let kind = w.kind || A.t.k || (B.t && B.t.k) || kindOf(A.t.label);
      if (kind === 'other') kind = kindOf(A.t.id);
      if (kind === 'other' && B.t) kind = kindOf(B.t.label) === 'other' ? kindOf(B.t.id) : kindOf(B.t.label);
      if (kind === 'other' && B.bus) kind = B.bus.kind;
      if (/^da/.test(kind) && !w.kind) { const ix = A.o.terms.filter(t => /^DA/i.test(t.label) || /^DA/i.test(t.id)).indexOf(A.t); kind = ix >= 0 ? (ix % 2 ? 'da2' : 'da1') : kind; }
      parsed.push({ w, k, A, B, kind, col: w.color || COL[kind] || COL.other });
    });
    // цепи: провода, сходящиеся на одной клемме или одной шине, — одна цепь
    const par = {}, fnd = x => par[x] === undefined || par[x] === x ? (par[x] = x) : (par[x] = fnd(par[x])), uni = (a, b) => { par[fnd(a)] = fnd(b); };
    const key = e => e.bus ? 'bus:' + e.bus.id : e.o.id + '.' + e.t.id;
    parsed.forEach(p => uni(key(p.A), key(p.B)));
    const netIds = {}; let nn = 0; const netOf = k => { const r = fnd(k); return netIds[r] ?? (netIds[r] = nn++); };
    parsed.forEach(p => { p.net = netOf(key(p.A)); });
    buses.forEach(b => { b.net = netOf('bus:' + b.id); b.col = COL[b.kind] || COL.other;
      const xs = parsed.filter(p => p.B.bus === b).map(p => termPos(p.A.o, p.A.t).x); if (!xs.length) { b.skip = true; return; }
      b.x0 = Math.min(...xs) - 24; b.x1 = Math.max(...xs) + 24 + (b.arrow ? 120 : 0); });
    // препятствия: устройства и их подписи, рамки-заголовки
    const boxes = []; devs.forEach(o => boxes.push(...boxesOf(o)));
    const Wd = Math.max(box.W, 1500);
    const router = makeRouter(boxes, Wd + 200, box.H + 200);
    buses.filter(b => !b.skip).forEach(b => router.markPath([{ x: b.x0, y: b.y }, { x: b.x1, y: b.y }], b.net));
    // отводы клемм заняты своей цепью заранее — чужой провод не пройдёт вплотную к клемме
    parsed.forEach(p => [p.A, p.B].forEach(e => { if (!e.t) return; const q = termPos(e.o, e.t); router.markPath([q, { x: q.x + q.dir[0] * (STUB + 8), y: q.y + q.dir[1] * (STUB + 8) }], p.net); }));
    // порядок: сначала отводы к шинам, затем короткие провода
    const order = parsed.slice().sort((p, q) => (q.B.bus ? 1 : 0) - (p.B.bus ? 1 : 0) || len(p) - len(q));
    function len(p) { const a = termPos(p.A.o, p.A.t), b = p.B.bus ? { x: a.x, y: p.B.bus.y } : termPos(p.B.o, p.B.t); return Math.abs(a.x - b.x) + Math.abs(a.y - b.y); }
    order.forEach(p => {
      const pa = termPos(p.A.o, p.A.t);
      if (p.B.bus) { if (p.B.bus.skip) return; p.pts = router.go(pa, null, p.net, p.B.bus) || [pa, { x: pa.x, y: p.B.bus.y }]; p.tap = p.pts[p.pts.length - 1]; }
      else { const pb = termPos(p.B.o, p.B.t); p.pts = router.go(pa, pb, p.net) || route(pa, pb, p.k); }
    });
    // дуги: горизонтальные участки перепрыгивают вертикальные провода ДРУГОЙ цепи того же цвета
    const verts = [];
    parsed.forEach(p => { if (!p.pts) return; for (let i = 1; i < p.pts.length; i++) { const a = p.pts[i - 1], b = p.pts[i]; if (Math.abs(a.x - b.x) < .01 && Math.abs(a.y - b.y) > 1) verts.push({ x: a.x, y0: Math.min(a.y, b.y), y1: Math.max(a.y, b.y), net: p.net, col: p.col }); } });
    let wires = '';
    const segs = [];   // все отрезки — для подписей
    buses.filter(b => !b.skip).forEach(b => {
      const hops = verts.filter(v => v.col === b.col && v.net !== b.net);
      const pts = [{ x: b.x0, y: b.y }, { x: b.x1, y: b.y }];
      const dash = b.kind === 'PE' ? ' stroke-dasharray="10 5"' : '';
      const taps = parsed.filter(p => p.B.bus === b && p.pts).map(p => p.pts[p.pts.length - 1].x.toFixed(1)).join(',');   // для Visio: точки подключения отводов
      wires += `<path data-bus="${esc(b.id)}" data-taps="${taps}" d="${pathHops(pts, hops)}" fill="none" stroke="${b.col}" stroke-width="3"${dash}/>`;
      if (b.kind === 'PE') wires += `<path data-bus="${esc(b.id)}" data-overlay="1" d="${pathHops(pts, hops)}" fill="none" stroke="#f9d71c" stroke-width="1.4" stroke-dasharray="10 5" stroke-dashoffset="10"/>`;
      if (b.arrow) wires += `<path d="M${b.x1 - 16} ${b.y - 8}L${b.x1 + 2} ${b.y}L${b.x1 - 16} ${b.y + 8}" fill="none" stroke="${b.col}" stroke-width="3"/>`;
      segs.push({ x0: b.x0, y0: b.y, x1: b.x1, y1: b.y });
    });
    parsed.forEach(p => {
      if (!p.pts) return;
      const hops = verts.filter(v => v.col === p.col && v.net !== p.net), d = pathHops(p.pts, hops);
      const dash = p.kind === 'PE' ? ' stroke-dasharray="10 5"' : p.w.dashed ? ' stroke-dasharray="7 5"' : '';
      const da = `data-a="${esc(p.A.o.id + '.' + p.A.t.id)}" data-b="${esc(p.B.bus ? 'bus:' + p.B.bus.id : p.B.o.id + '.' + p.B.t.id)}"`;   // для Visio: провод приклеен к клеммам
      wires += `<path ${da} d="${d}" fill="none" stroke="${p.col}" stroke-width="${p.kind === 'eth' ? 3.5 : 2.4}" stroke-linejoin="round"${dash}/>`;
      if (p.kind === 'PE') wires += `<path ${da} data-overlay="1" d="${d}" fill="none" stroke="#f9d71c" stroke-width="1.3" stroke-dasharray="10 5" stroke-dashoffset="10"/>`;
      wires += `<circle data-dot="1" cx="${p.pts[0].x}" cy="${p.pts[0].y}" r="2.8" fill="${p.col}"/>`;
      const e = p.pts[p.pts.length - 1]; wires += p.tap ? `<circle data-tap="${esc(p.B.bus.id)}" cx="${e.x}" cy="${e.y}" r="4.5" fill="${p.B.bus.col}"/>` : `<circle data-dot="1" cx="${e.x}" cy="${e.y}" r="2.8" fill="${p.col}"/>`;
      for (let i = 1; i < p.pts.length; i++) segs.push({ x0: Math.min(p.pts[i - 1].x, p.pts[i].x), y0: Math.min(p.pts[i - 1].y, p.pts[i].y), x1: Math.max(p.pts[i - 1].x, p.pts[i].x), y1: Math.max(p.pts[i - 1].y, p.pts[i].y) });
    });
    // подписи проводов и шин: жирные, с белой подложкой, без наложений на устройства, подписи и чужие провода
    const placed = boxes.slice(), hit = (r, s) => !(r.x1 < s.x0 || r.x0 > s.x1 || r.y1 < s.y0 || r.y0 > s.y1);
    let labels = '';
    function putLabel(text, cands) {
      const lines = wrap(text, 34), w = Math.max(...lines.map(l => tw(l, 13, true))) + 6, hgt = lines.length * 16;
      let best = null, bs = 1e9;
      for (const c of cands) {
        const x0 = c.anchor === 'end' ? c.x - w : c.anchor === 'middle' ? c.x - w / 2 : c.x, r = { x0, y0: c.y - 13, x1: x0 + w, y1: c.y - 13 + hgt };
        const sc = placed.filter(b => hit(r, b)).length * 10 + segs.filter(s => hit(r, s)).length * 3 + (c.pen || 0);
        if (sc < bs) { bs = sc; best = { c, r }; } if (!sc) break;
      }
      if (!best) return; placed.push(best.r);
      lines.forEach((l, i) => labels += `<text x="${best.r.x0 + 3}" y="${best.c.y + i * 16}" font-size="13" font-weight="bold" fill="#333" ${HALO}>${esc(l)}</text>`);
    }
    buses.filter(b => !b.skip && b.label).forEach(b => { const cands = []; for (const f of [0.02, 0.3, 0.55, 0.8]) { const x = b.x0 + (b.x1 - b.x0) * f; cands.push({ x, y: b.y - 9 }, { x, y: b.y + 22, pen: 1 }); } if (b.arrow) cands.unshift({ x: b.x1 + 10, y: b.y + 5, pen: -1 }); putLabel(b.label, cands); });
    parsed.forEach(p => {
      if (!p.w.label || !p.pts) return;
      const cands = [], ss = [];
      for (let j = 1; j < p.pts.length; j++) ss.push([p.pts[j - 1], p.pts[j]]);
      ss.sort((a, b) => (Math.abs(b[0].x - b[1].x) + Math.abs(b[0].y - b[1].y)) - (Math.abs(a[0].x - a[1].x) + Math.abs(a[0].y - a[1].y)));
      ss.slice(0, 3).forEach(([a, b]) => { const hz = Math.abs(a.y - b.y) < .01;
        for (const f of [0.5, 0.25, 0.75]) { const x = a.x + (b.x - a.x) * f, y = a.y + (b.y - a.y) * f;
          if (hz) cands.push({ x, y: y - 9, anchor: 'middle' }, { x, y: y + 22, anchor: 'middle' }); else cands.push({ x: x + 8, y: y + 4 }, { x: x - 8, y: y + 4, anchor: 'end' }); } });
      putLabel(p.w.label, cands);
    });
    let frames = '';
    (sh.frames || []).forEach(f => {
      const list = (f.devices || []).map(id => byId[id]).filter(Boolean); if (!list.length) return;
      const bb = list.flatMap(boxesOf);
      const x0 = Math.min(...bb.map(b => b.x0)) - 40, y0 = Math.min(...bb.map(b => b.y0)) - 40, x1 = Math.max(...bb.map(b => b.x1)) + 40, y1 = Math.max(...bb.map(b => b.y1)) + 30;
      frames += `<rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" fill="none" stroke="${f.color || '#7b1fa2'}" stroke-width="1.8" stroke-dasharray="12 6" rx="6"/><text x="${x0 + 10}" y="${y0 + 22}" font-size="15" font-weight="bold" fill="${f.color || '#7b1fa2'}">${esc(f.title || '')}</text>`;
    });
    let devG = devs.map(o => `<g data-dev="${esc(o.id)}" data-box="${[o.x, o.y, o.w, o.h].map(v => (+v).toFixed(1)).join(',')}" data-terms="${esc(o.terms.map(t => { const q = termPos(o, t); return encodeURIComponent(t.id) + ':' + q.x.toFixed(1) + ':' + q.y.toFixed(1); }).join('|'))}">` + drawDevice(o) + deviceHead(o) + '</g>').join('');   // группа устройства с точками клемм — для Visio
    // примечания, итоги, легенда, штамп
    const W = Wd, stampH = 160;
    const noteLines = [...(sh.warnings || []).map(t => ['w', t]), ...(sh.notes || []).map(t => ['n', t])].flatMap(([k, t]) => wrap(t, 120).map((l, i) => [k, l, i]));
    const sumH = (sh.summary || []).length ? sh.summary.length * 20 + 20 : 0, notesH = noteLines.length * 20 + sumH + 20;
    let H = Math.max(box.H + notesH + 40, box.H + stampH + 40, Math.round(W / 1.414));
    let foot = '', ny = box.H + 10;
    noteLines.forEach(([k, l]) => { foot += `<text x="60" y="${ny}" font-size="14.5" ${k === 'w' ? 'font-style="italic" fill="#c62828"' : 'fill="#222"'}>${esc(l)}</text>`; ny += 20; });
    if (sumH) { const h = sh.summary.length * 20 + 16, w = Math.max(...sh.summary.map(s => tw(s, 14.5, true))) + 36;
      foot += `<rect x="60" y="${ny}" width="${w}" height="${h}" fill="#fff59d" stroke="#f9a825"/>` + sh.summary.map((s, i) => `<text x="76" y="${ny + 22 + i * 20}" font-size="14.5" font-weight="bold">${esc(s)}</text>`).join(''); ny += h + 10; }
    if (ny + 20 > H - stampH - 30 && ny > box.H + 10 && 60 + 700 > W - 580) H = ny + stampH + 50;
    // легенда цветов
    const usedCols = new Set([...parsed.filter(p => p.pts).map(p => p.col), ...buses.filter(b => !b.skip).map(b => b.col)]);
    const legend = Object.entries(COL).filter(([k, c]) => usedCols.has(c) && KIND_RU[k]).filter((v, i, a) => a.findIndex(z => z[1] === v[1]) === i);
    let lx = 60, leg = '';
    legend.forEach(([k, c]) => { leg += `<path d="M${lx} 112H${lx + 34}" stroke="${c}" stroke-width="3.5"${k === 'PE' ? ' stroke-dasharray="10 5"' : ''}/><text x="${lx + 40}" y="117" font-size="13.5" font-weight="bold">${esc(KIND_RU[k])}</text>`; lx += 60 + tw(KIND_RU[k], 13.5, true); });
    const st = Object.assign({}, spec.stamp || {}), sx = W - 580, sy = H - stampH - 20;
    const fld = [['Объект:', st.object || spec.title || ''], [`Часть ${n}.`, sh.title || ''], ['Город:', st.city || ''], ['Клиент:', st.client || ''], ['Подготовил:', st.author || ''], ['Должность:', st.position || ''], ['Контакты:', st.contacts || '']];
    let stamp = `<rect x="${sx}" y="${sy}" width="560" height="${stampH}" fill="#eeeeee" stroke="#9e9e9e"/>` + fld.map(([k, v], i) => `<text x="${sx + 12}" y="${sy + 24 + i * 20}" font-size="13.5" font-weight="bold" fill="#8b1a1a">${esc(k)}</text><text x="${sx + 115}" y="${sy + 24 + i * 20}" font-size="13.5" font-style="italic">${esc(v)}</text>`).join('')
      + `<text x="${sx + 548}" y="${sy + stampH - 8}" font-size="10.5" text-anchor="end" fill="#777">Лист ${n} из ${total}</text>`;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="${FONT}">
<defs><linearGradient id="stripG" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fffde7"/><stop offset="1" stop-color="#ffe082"/></linearGradient></defs>
<rect width="${W}" height="${H}" fill="#fff"/>
<text x="60" y="62" font-size="26" font-weight="bold">${esc(sh.title || spec.title || 'Схема подключения')}</text>
${sh.subtitle ? `<text x="60" y="90" font-size="15" fill="#555">${esc(sh.subtitle)}</text>` : ''}${leg}
${frames}<g>${wires}</g>${devG}${labels}${foot}${stamp}</svg>`;
    return { title: sh.title || '', svg, devices: devs.map(o => ({ id: o.id, article: o.art || undefined, look: o.face ? 'лицевая панель из библиотеки' : o.photo ? 'фото светильника' : o.type, terminals: o.terms.map(t => t.id) })) };
  }

  function render(spec, opts = {}) {
    const errors = [], sheets = (spec.sheets || []).map((sh, i, a) => sheetSVG(sh, i + 1, a.length, spec, Object.assign({ allow_arlight: !!spec.allow_arlight }, opts), errors));
    return { sheets, errors };
  }

  /* ---------- PDF / PNG ---------- */
  const dataUrlCache = {};
  async function inlineImages(svg) {
    const hrefs = [...new Set((svg.match(/href="(vendor\/devices\/[^"]+)"/g) || []).map(s => s.slice(6, -1)))];
    for (const h of hrefs) if (!dataUrlCache[h]) {
      const b = await (await fetch(h)).blob();
      dataUrlCache[h] = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(b); });
    }
    return svg.replace(/href="(vendor\/devices\/[^"]+)"/g, (m, h) => `href="${dataUrlCache[h]}"`);
  }
  async function toCanvas(svg, scale = 2) {
    const full = await inlineImages(svg), m = full.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/), W = +m[1], H = +m[2];
    const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(full);
    await img.decode();
    const c = document.createElement('canvas'); c.width = W * scale; c.height = H * scale; const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
    return c;
  }
  async function pdf(spec, name) {
    if (!window.jspdf) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'vendor/jspdf.umd.min.js'; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
    try { await preload(spec); } catch (e) { }
    const r = render(spec), doc = new window.jspdf.jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
    for (let i = 0; i < r.sheets.length; i++) {
      const c = await toCanvas(r.sheets[i].svg, 2), k = Math.min(297 / c.width, 210 / c.height), w = c.width * k, h = c.height * k;
      if (i) doc.addPage('a4', 'landscape');
      doc.addImage(c.toDataURL('image/jpeg', 0.92), 'JPEG', (297 - w) / 2, (210 - h) / 2, w, h);
    }
    const fn = (name || spec.title || 'Схема подключения').replace(/[\\/:*?"<>|]/g, '_') + '.pdf', blob = doc.output('blob');
    if (window.MTUI && MTUI.saveFile && await MTUI.saveFile(fn, blob)) return;
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = fn; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  async function png(svg, name) {
    const c = await toCanvas(svg, 2), blob = await new Promise(ok => c.toBlob(ok, 'image/png')), fn = (name || 'Схема').replace(/[\\/:*?"<>|]/g, '_') + '.png';
    if (window.MTUI && MTUI.saveFile && await MTUI.saveFile(fn, blob)) return;
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = fn; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  function library(opts = {}) {
    const out = Object.entries(DEV).map(([a, d]) => ({ article: a, title: d.title, look: 'лицевая панель', terminals: d.terms.map(t => t.id + (t.label && t.label !== t.id ? `(${t.label})` : '') + '@' + t.side) }))
      .concat(Object.entries(DT).map(([a, d]) => ({ article: a, title: d.title, look: d.panel ? 'панель' : 'чёрный модуль MAYTONI', terminals: termsFrom(d.terms).map(t => t.id + '@' + t.side) })));
    if (WB && (opts.wirenboard || opts.all)) Object.values(WB).forEach(S => { const u = {}; out.push({ article: S.model, look: 'УГО Wiren Board + фото', terminals: S.terms.map(t => { u[t.label] = (u[t.label] || 0) + 1; return t.label + (u[t.label] > 1 ? '#' + u[t.label] : '') + '@' + t.side; }) }); });
    else if (WB) out.push({ wirenboard: Object.keys(WB).length + ' модулей Wiren Board (УГО производителя, точные клеммы): ' + [...new Set(Object.values(WB).map(S => S.model))].join(', ') + ' — клеммы: scheme_library {wirenboard: true}' });
    if (opts.allow_arlight && ARL) out.push({ arlight: Object.keys(ARL).length + ' лицевых панелей Arlight (артикул → картинка); клеммы задавай в terms' });
    return out;
  }
  /** Фото светильников (каталог Maytoni) — подгружаются заранее и кешируются data URL (годятся и для PDF/PNG). true — что-то новое загрузилось. */
  async function preload(spec) {
    if (!window.ANALOGS || !ANALOGS.photo) return false;
    const arts = [...new Set((spec.sheets || []).flatMap(sh => (sh.devices || []).filter(d => d.article && d.photo !== false && (d.type === 'luminaire' || (!d.type && window.MT && MT.get && MT.get(d.article) && /светильник|встраиваем|накладн|подвес|трековый/i.test(MT.kind ? MT.kind(MT.get(d.article)) : '')))).map(d => String(d.article).trim())))].filter(a => !(a in PHOTOS));
    let got = false;
    await Promise.all(arts.map(async a => { PHOTOS[a] = null; try { const u = await ANALOGS.photo(a); if (!u) return; const b = await (await fetch(u)).blob(); if (!/^image\//.test(b.type) && b.size < 200) return;
      PHOTOS[a] = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(b); }); got = true; } catch (e) { } }));
    for (const a of arts) if (!PHOTOS[a]) delete PHOTOS[a];
    return got;
  }
  window.MT_SCHEME = { render, pdf, png, library, preload, kindOf, COL };
})();
