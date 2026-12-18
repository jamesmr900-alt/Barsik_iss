"""Перенос базы знаний игры «Найди похожий» (турнир) в общую память аналогов артефакта.

python3 tools/tournament/to_picks.py export.json [learn.json ...]
  export.json — /api/game?op=export («-» — без него) (лог турнира: образец, показанные 4 варианта, выбор);
  learn.json  — необязательно: сохранённая страница /api/learn (все выборы игры и чата, до 5000 последних).
Результат дописывается в data/picks-import.json (события памяти в формате js/analogs.js, from:"site").
Повторы отсекаются: тот же образец + тот же выбор в пределах 15 с. Отменённые ответы (undo) и
слишком быстрые клики (< 3 с после прошлого действия игрока, «ни один» < 5 с) не переносятся.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STOP = {'из', 'на', 'с', 'со', 'и', 'для', 'по', 'под', 'в', 'от', 'odeon', 'light', 'crystal', 'lux', 'arlight', 'loft',
        'design', 'designe', 'maytoni', 'светил', 'модель', 'model'}


def toks(tags, kind=None):  # как ANALOGS.toks в js/analogs.js
    s = ' '.join([t for t in tags if t] + ([kind] if kind else [])).lower().replace('ё', 'е')
    out = []
    for w in re.split(r'[^a-zа-я0-9]+', s):
        if len(w) <= 1: continue
        w = w[:6] if len(w) > 6 else w
        if w in STOP or w in out: continue
        out.append(w)
    return out


def main(exp, learns):
    pool = {('ext:' + p['id']): p for p in json.load(open(ROOT / 'data/ext-pool.json'))}
    for r in json.load(open(ROOT / 'data/ext-refs.json')):
        pool['ext:' + r['id']] = r
    out_p = ROOT / 'data/picks-import.json'
    cur = json.load(open(out_p)) if out_p.exists() else []
    stat = {'было': len(cur), 'турнир': 0, 'отменено': 0, 'быстро': 0, 'нет образца': 0, 'повтор': 0, 'learn': 0}

    ev = []; undone = []
    E = json.load(open(exp)) if exp != '-' else {}
    for day, D in sorted(E.get('days', {}).items()):
        acts = sorted(D.get('log', []), key=lambda e: e['t'])
        keep = []
        for a in acts:
            if a.get('undo'):  # отменяет последнее действие этого игрока за день
                for k in range(len(keep) - 1, -1, -1):
                    if keep[k]['nick'] == a['nick']:
                        u = keep.pop(k); stat['отменено'] += 1
                        if 'choice' in u: undone.append((u['ref'], u['choice'], u['t']))
                        break
                continue
            keep.append(a)
        last = {}
        for a in keep:
            gap = (a['t'] - last[a['nick']]) / 1000 if a['nick'] in last else 99
            last[a['nick']] = a['t']
            if a.get('skip') or 'choice' not in a: continue
            none = a['choice'] in ('-', '', None)
            if gap < 3 or (none and gap < 5):
                stat['быстро'] += 1; continue
            R = pool.get(a['ref'])
            if not R:
                stat['нет образца'] += 1; continue
            e = {'t': a['t'], 'ref': R['name'][:200], 'kind': R.get('kind', ''), 'toks': toks([R['name'], R.get('desc', '')], R.get('kind')),
                 'shown': a.get('shown') or [], 'refArt': a['ref'], 'src': 'game', 'tour': day, 'from': 'site'}
            if none: e['none'] = True
            else:
                e['chosen'] = a['choice']; e['pos'] = a.get('pos', 0)
                if a.get('own'): e['own'] = True
            ev.append(e); stat['турнир'] += 1

    for lp in learns:  # выборы из /api/learn (игра вне турнира, чат на сайте)
        L = json.load(open(lp)); L = L.get('picks', L) if isinstance(L, dict) else L
        for p in L:
            if p and p.get('shown') and not any(p.get('refArt') == r and (p.get('chosen') or '-') == c and abs(p.get('t', 0) - t) < 15000 for r, c, t in undone):
                p = dict(p); p['from'] = 'site'; ev.append(p); stat['learn'] += 1

    cur = [e for e in cur if not any(e.get('refArt') == r and (e.get('chosen') or '-') == c and abs(e.get('t', 0) - t) < 15000 for r, c, t in undone)]
    allv = cur + ev
    allv.sort(key=lambda e: e.get('t', 0))
    res, seen = [], {}
    for e in allv:
        k = (e.get('refArt') or e.get('ref'), e.get('chosen') or ('none' if e.get('none') else ''))
        if k in seen and abs(seen[k] - e.get('t', 0)) < 15000:
            stat['повтор'] += 1; continue
        seen[k] = e.get('t', 0); res.append(e)
    json.dump(res, open(out_p, 'w'), ensure_ascii=False, separators=(',', ':'))
    stat['стало'] = len(res); stat['КБ'] = round(out_p.stat().st_size / 1024)
    print(json.dumps(stat, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
