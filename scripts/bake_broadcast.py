#!/usr/bin/env python3
"""Adds data-bc (platforms by country) to the .broadcast block of upcoming fight and card pages
and loads js/broadcast-country.js. Source: data/broadcast.json. Idempotent."""
import json, re, html, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = '<script src="/js/broadcast-country.js" defer></script>'
D = json.load(open(f'{R}/data/broadcast.json', encoding='utf-8'))
D.pop('_readme', None)
KEYS = ('UA', 'GB', 'US', 'XX')

def entry(k):
    v = D[k]
    return D[v[1:]] if isinstance(v, str) else v

def flat(e, lang):
    out = {}
    for c in KEYS + tuple(x for x in ('NL', 'AE') if e.get(x)):
        v = e.get(c)
        out[c] = (v.get('uk' if lang == 'ua' else 'en') if isinstance(v, dict) else v)
    out['xg'] = 1 if e.get('xg') else 0
    return out

n = 0
for k in D:
    e = entry(k)
    for lang in ('ua', 'en'):
        for p in (f'{R}/{lang}/{k}.html', f'{R}/{lang}/cards/{k}.html'):
            if not os.path.exists(p): continue
            t = open(p, encoding='utf-8').read()
            if '<div class="broadcast"' not in t: continue
            attr = html.escape(json.dumps(flat(e, lang), ensure_ascii=False, separators=(',', ':')), quote=True)
            t2 = re.sub(r'<div class="broadcast"(?: data-bc="[^"]*")?>', f'<div class="broadcast" data-bc="{attr}">', t, count=1)
            if SCRIPT not in t2: t2 = t2.replace('</body>', SCRIPT + '\n</body>', 1)
            if t2 != t: open(p, 'w', encoding='utf-8').write(t2); n += 1
print('pages updated:', n)
