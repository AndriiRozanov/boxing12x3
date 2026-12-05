#!/usr/bin/env python3
"""Adds the "Коли вмикати" / "When to tune in" block above the fighter comparison card of upcoming fight pages.
Source: the page's own .broadcast rows (data-utc, data-q), so no new data to maintain. Times are computed from UTC
(UA: Kyiv; EN: ET with PT and GMT). Night note (00:00-08:00 Kyiv) is UA only. Idempotent: the block lives between
<!-- tunein:start --> and <!-- tunein:end -->; finished and cancelled fights get no block (an old one is removed)."""
import re, os, glob, html
from datetime import datetime
from zoneinfo import ZoneInfo

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UTC = ZoneInfo('UTC'); KYIV = ZoneInfo('Europe/Kyiv'); ET = ZoneInfo('America/New_York')
PT = ZoneInfo('America/Los_Angeles'); GMT = ZoneInfo('Europe/London')
MON_UA = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
MON_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
START, END = '<!-- tunein:start -->', '<!-- tunein:end -->'

CSS = ('<style>.tune{background:var(--card);border:0.5px solid var(--border);border-radius:var(--r);padding:14px 18px;margin-bottom:10px}'
       '.tune h2{font-size:15px;font-weight:700;margin-bottom:6px}'
       '.tune-r{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:9px 0;border-bottom:0.5px solid var(--border)}'
       '.tune-r:last-of-type{border-bottom:none}'
       '.tune-l{font-size:13px;color:var(--muted)}'
       '.tune-v{font-size:14px;font-weight:700;text-align:right}'
       '.tune-v small{display:block;font-size:11px;font-weight:500;color:var(--muted)}'
       '.tune-n{margin-top:8px;font-size:12.5px;line-height:1.4;color:var(--text);background:#f0ede8;border:0.5px solid var(--border);border-radius:8px;padding:8px 10px}'
       '.tune-w{margin-top:8px;font-size:12px;line-height:1.4;color:var(--muted)}</style>')

def hm(d, ampm):
    if ampm:
        h = d.hour % 12 or 12
        return f'{h}:{d.minute:02d} {"AM" if d.hour < 12 else "PM"}'
    return f'{d.hour:02d}:{d.minute:02d}'

def row(label, v, small=''):
    s = f'<small>{html.escape(small)}</small>' if small else ''
    return f'<div class="tune-r"><span class="tune-l">{html.escape(label)}</span><span class="tune-v">{html.escape(v)}{s}</span></div>'

def when(utc, lang, q):
    """Returns (main value, small line, Kyiv hour)."""
    u = datetime.strptime(utc, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC)
    k = u.astimezone(KYIV)
    if lang == 'ua':
        t = hm(k, False)
        t = {'approx': f'близько {t}', 'notbefore': f'не раніше {t}'}.get(q, t)
        day = f'{k.day} {MON_UA[k.month - 1]}'
        if q is None: return f'{day} · {t}', 'за Києвом', k.hour
        if q == 'approx': return t, f'{day}, за Києвом · час оціночний', k.hour
        return t, f'{day}, за Києвом', k.hour
    e, p, g = u.astimezone(ET), u.astimezone(PT), u.astimezone(GMT)
    def tt(x, ref, z):
        s = f'{hm(x, True)} {z}'
        return s + (f' ({MON_EN[x.month - 1]} {x.day})' if (x.day, x.month) != (ref.day, ref.month) else '')
    rest = f'{tt(p, e, "PT")} / {tt(g, e, "GMT")}'
    day = f'{MON_EN[e.month - 1]} {e.day}'
    t = hm(e, True) + ' ET'
    t = {'approx': f'approx. {t}', 'notbefore': f'not before {t}'}.get(q, t)
    if q is None: return f'{day} · {t}', rest, k.hour
    return t, f'{day} · {rest}' + (' · estimate' if q == 'approx' else ''), k.hour

def night(h): return 0 <= h < 8

def build(rows, lang):
    ua = lang == 'ua'
    out, hrs, warn, kind = [], {}, '', 'start'
    if not rows: return None
    for lab, utc, q, txt in rows:
        low = (lab or '').lower() + ' ' + txt.lower()
        if not utc:  # no time yet
            if 'скасов' in low or 'cancel' in low: return None
            day = txt.split(' · ')[0].strip()
            out.append(row('Дата' if ua else 'Date', day, 'час початку уточнюється' if ua else 'start time to be confirmed'))
            warn = 'Ми оновимо блок, щойно з\'являться дані.' if ua else 'We will update this block as soon as there is data.'
            continue
        v, s, h = when(utc, lang, q)
        if q == 'approx':
            out.append(row('Головний бій' if ua else 'Main event', v, s)); hrs['main'] = h
        elif q == 'notbefore':
            if 'карду' in low or 'card start' in low:
                out.append(row('Початок карду' if ua else 'Card start', v, s))
                warn = ('Це початок всього вечора, а не цього бою. Час бою з\'явиться, коли його оголосять.' if ua
                        else 'This is the start of the whole card, not of this fight. The fight time will appear once announced.')
            else:
                kind = 'fight'
                out.append(row('Цей бій' if ua else 'This fight', v, s))
                warn = ('Точний час бою залежить від попередніх боїв карду.' if ua
                        else 'The exact time depends on the earlier fights on the card.')
            hrs['start'] = h
        else:
            out.append(row('Початок трансляції' if ua else 'Broadcast start', v, s)); hrs['start'] = h
    note = ''
    if ua and hrs:
        s_n, m_n = night(hrs['start']) if 'start' in hrs else None, night(hrs['main']) if 'main' in hrs else None
        if s_n and m_n: note = 'Нічна трансляція за Києвом (00:00–08:00). Головний бій ближче до ранку.'
        elif m_n and s_n is None: note = 'Головний бій припадає на ніч за Києвом (00:00–08:00).'
        elif m_n: note = 'Головний бій припадає на ніч за Києвом (00:00–08:00).'
        elif s_n: note = ('Бій припадає на ніч за Києвом (00:00–08:00).' if kind == 'fight' else 'Початок припадає на ніч за Києвом (00:00–08:00).')
    body = ''.join(out)
    if note: body += f'<div class="tune-n">{note}</div>'
    if warn: body += f'<div class="tune-w">{html.escape(warn)}</div>'
    return f'{START}\n{CSS}\n<div class="tune"><h2>{"Коли вмикати" if ua else "When to tune in"}</h2>{body}</div>\n{END}\n\n'

n = 0
for lang in ('ua', 'en'):
    for p in sorted(glob.glob(f'{R}/{lang}/*.html')):
        t = open(p, encoding='utf-8').read()
        if '<!-- Fight card -->' not in t: continue
        base = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n\n', '', t, flags=re.S)
        m = re.search(r'<div class="broadcast" data-bc.*?\n</div>', base, re.S)
        blk = None
        if m and 'EventCompleted' not in base:
            rows = []
            for r in re.findall(r'<div class="broadcast-row">(.*?)\n  </div>', m.group(0), re.S):
                lab = re.search(r'broadcast-label">(.*?)</span>', r)
                tm = re.search(r'<span class="broadcast-time"([^>]*)>(.*?)</span>', r, re.S)
                if not tm: continue
                u = re.search(r'data-utc="([^"]+)"', tm.group(1)); q = re.search(r'data-q="([^"]+)"', tm.group(1))
                rows.append((lab.group(1) if lab else '', u.group(1) if u else None, q.group(1) if q else None, tm.group(2)))
            blk = build(rows, lang)
        t2 = base if not blk else base.replace('<!-- Fight card -->', blk + '<!-- Fight card -->', 1)
        if t2 != t: open(p, 'w', encoding='utf-8').write(t2); n += 1
print('pages updated:', n)
