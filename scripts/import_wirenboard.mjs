/* Библиотека Wiren Board для схем: УГО из базы AutoCAD Electrical (VDV1_*.dwg) → vendor/devices/wirenboard/index.json
   (контур — линии/дуги/окружности, надписи, клеммы: точка подключения X1/X2/X4/X8TERMnn = слева/сверху/справа/снизу, подпись — ближайший текст).
   node scripts/import_wirenboard.mjs <папка wirenboard-autocad-base> */
import fs from 'fs'; import path from 'path';
const src = process.argv[2], out = 'vendor/devices/wirenboard';
const base = path.resolve('vendor/libredwg') + '/';
const m = await import(base + 'dist/libredwg-web.js');
const lib = await m.LibreDwg.create(base + 'wasm/');
fs.mkdirSync(out + '/img', { recursive: true });
const dir = path.join(src, 'wirenboard_acade');
const files = fs.readdirSync(dir).filter(f => /^VDV1_.*\.dwg$/i.test(f));
const imgs = fs.readdirSync(path.join(src, 'IMAGES'));
const norm = s => s.toUpperCase().replace(/^VDV1_|\.DWG$|\.PNG$/g, '').replace(/[\s._-]+/g, '').replace(/^WB(?=MAP12E)/, 'WB').replace(/V\.?(\d)/g, 'V$1');
const SIDE = { 1: 'left', 2: 'top', 4: 'right', 8: 'bottom' };
const lib_ = {};
for (const f of files) {
  const buf = fs.readFileSync(path.join(dir, f));
  let db; try { const dwg = lib.dwg_read_data(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), m.Dwg_File_Type.DWG); db = lib.convert(dwg); } catch (e) { console.log('skip', f, e.message); continue; }
  const E = db.entities || [], P = [], T = [], X = [];
  for (const e of E) {
    if (e.type === 'LINE') P.push(['L', e.startPoint.x, e.startPoint.y, e.endPoint.x, e.endPoint.y]);
    else if (e.type === 'LWPOLYLINE' || e.type === 'POLYLINE2D') { const v = e.vertices || []; for (let i = 1; i < v.length; i++) P.push(['L', v[i - 1].x, v[i - 1].y, v[i].x, v[i].y]); if (e.flag & 1 && v.length > 2) P.push(['L', v[v.length - 1].x, v[v.length - 1].y, v[0].x, v[0].y]); }
    else if (e.type === 'CIRCLE') P.push(['C', e.center.x, e.center.y, e.radius]);
    else if (e.type === 'ARC') P.push(['A', e.center.x, e.center.y, e.radius, e.startAngle, e.endAngle]);
    else if (e.type === 'TEXT' || e.type === 'MTEXT') { const p = e.startPoint || e.insertionPoint || {}; const t = String(e.text || '').replace(/\\P/g, ' ').replace(/\{\\[^;]*;|\}/g, '').trim(); if (t) T.push([t, p.x, p.y, e.textHeight || e.height || 2.5, e.rotation || 0, e.halign || 0]); }
    else if (e.type === 'ATTDEF') { const mm = /^X([1248])TERM(\d+)$/.exec(e.tag || ''); if (mm) X.push({ n: +mm[2], side: SIDE[mm[1]], x: e.text.startPoint.x, y: e.text.startPoint.y }); }
  }
  if (!X.length) { console.log('no terms', f); continue; }
  // подпись клеммы — ближайший текст со стороны корпуса (по оси клеммы)
  const used = new Set();
  const terms = X.sort((a, b) => a.n - b.n).map(t => {
    let best = -1, bd = 1e9;
    T.forEach((q, i) => { if (q[0].length > 8 || used.has(i)) return; const cx = q[1] + q[0].length * q[3] * 0.3 * (q[5] === 1 ? 0 : q[5] === 2 ? -1 : 1);
      const dx = Math.abs(cx - t.x), dy = Math.abs(q[2] - t.y), inward = t.side === 'top' ? t.y - q[2] : t.side === 'bottom' ? q[2] - t.y : t.side === 'left' ? q[1] - t.x : t.x - q[1];
      if (inward < -1 || inward > 20) return; const d = (t.side === 'top' || t.side === 'bottom') ? dx * 3 + dy * 0.3 : dy * 3 + dx * 0.3; if (d < bd && d < 18) { bd = d; best = i; } });
    if (best >= 0) used.add(best);
    return { n: t.n, side: t.side, x: +t.x.toFixed(2), y: +t.y.toFixed(2), label: best >= 0 ? T[best][0] : String(t.n) };
  });
  const xs = [...P.flatMap(p => p[0] === 'L' ? [p[1], p[3]] : [p[1] - p[3], p[1] + p[3]]), ...terms.map(t => t.x)], ys = [...P.flatMap(p => p[0] === 'L' ? [p[2], p[4]] : [p[2] - p[3], p[2] + p[3]]), ...terms.map(t => t.y)];
  const bb = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  const key = f.replace(/^VDV1_/i, '').replace(/\.dwg$/i, '');
  const model = (T.find(q => /^WB|^WIREN|^WBIO/i.test(q[0]) && q[0].length > 4) || [key])[0];
  const nk = norm(/^WB\d$/i.test(key) ? 'WirenBoard' + key.slice(2) : /^WB|^WBIO/i.test(key) ? key : 'WB-' + key);
  const im = imgs.find(i => norm(i) === nk) || imgs.find(i => norm(i) === norm(key)) || imgs.find(i => norm(i).replace(/LV(I|S)$/, 'LV') === nk.replace(/LV(I|S)$/, 'LV')) || imgs.find(i => !/LOGO/i.test(i) && (norm(i).startsWith(nk) || nk.startsWith(norm(i))));
  if (im) fs.copyFileSync(path.join(src, 'IMAGES', im), path.join(out, 'img', im.replace(/\s+/g, '_')));
  const r = v => +v.toFixed(2);
  lib_[key] = { model, file: f, photo: im ? 'wirenboard/img/' + im.replace(/\s+/g, '_') : null, bb: bb.map(r), g: P.map(p => p.map((v, i) => i ? r(v) : v)), t: T.map(q => [q[0], r(q[1]), r(q[2]), r(q[3]), r(q[4]), q[5]]), terms };
  console.log(key, '|', model, '|', terms.length, 'клемм |', im || '-', '|', terms.map(t => t.label + '@' + t.side[0]).join(' '));
}
fs.writeFileSync(out + '/index.json', JSON.stringify(lib_));
console.log('устройств', Object.keys(lib_).length, 'размер', fs.statSync(out + '/index.json').size);
// фото → webp ≤ 520 px по высоте (python3 + Pillow, если есть)
import { execSync } from 'child_process';
try { execSync(`python3 -c "
import json,os
from PIL import Image
d='${out}'; j=json.load(open(d+'/index.json'))
for k,v in j.items():
  p=v.get('photo')
  if not p or p.endswith('.webp'): continue
  f='vendor/devices/'+p; im=Image.open(f).convert('RGBA'); im.thumbnail((520,520)); w=f.rsplit('.',1)[0]+'.webp'; im.save(w,'WEBP',quality=82); v['photo']=p.rsplit('.',1)[0]+'.webp'; v['pw'],v['ph']=im.size
for f in os.listdir(d+'/img'):
  if f.lower().endswith('.png'): os.remove(d+'/img/'+f)
json.dump(j,open(d+'/index.json','w'),ensure_ascii=False)
"`, { stdio: 'inherit' }); } catch (e) { console.log('webp: не получилось', e.message); }
