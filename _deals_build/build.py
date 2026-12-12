"""Rebuilds deals/index.html (the property-search front page) from the six live dashboards.

It does no research of its own: it reads the dashboards' HTML exactly as the weekly runs
published them and re-summarizes it, so the front page always matches the dashboards.

Usage (from the repo root):
  python3 _deals_build/build.py bmf=bmf.html bres=bres.html bcom=bcom.html mres=mres.html mmf=mmf.html mcom=mcom.html
Each file is that dashboard's current HTML (e.g. saved from read_artifact). Writes deals/index.html.
Owner names, tax balances and anything in parentheses stay on the dashboards only."""
import re, sys, html, json, datetime, os

D = [
 dict(k='bmf', region='Boston', kind='Multi-family', title='Boston Multi-Family', url='https://claude.ai/artifact/3ZN4abAd8KFHoyZuo15DKJ', scope='2+ units inside Route 128, $900K–$3M'),
 dict(k='bres', region='Boston', kind='Residential', title='Boston Residential', url='https://claude.ai/artifact/7vEccPfmRRTgE8qUtU54rS', scope='Condos and houses inside Route 128, $400K–$1.5M'),
 dict(k='bcom', region='Boston', kind='Commercial', title='Greater Boston Commercial', url='https://claude.ai/artifact/M5ktZUFYsS9fkTRscF18Dy', scope='Income commercial inside I-495, $500K–$3M'),
 dict(k='mres', region='Maine', kind='Residential', title='Maine Residential', url='https://claude.ai/artifact/Dtdzq5pWVAYWKm3GT33DCA', scope='Land, houses and condos, $50K–$1.5M'),
 dict(k='mmf', region='Maine', kind='Multi-family', title='Maine Multi-Family', url='https://claude.ai/artifact/XQvARRXQkyHq4h9iBqT741', scope='2+ units, $500K–$3M'),
 dict(k='mcom', region='Maine', kind='Commercial', title='Maine Commercial', url='https://claude.ai/artifact/SmLmeE3iSo2xymFdZ5HmhC', scope='Income commercial incl. 5+ units, $500K–$3M'),
]
files = dict(a.split('=', 1) for a in sys.argv[1:])
assert set(files) == {d['k'] for d in D}, 'pass all six dashboards: ' + ', '.join(d['k'] for d in D)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
today = datetime.date.today()

def txt(s): return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s))).strip()
def clean(s): return re.sub(r'\s+([,.;])', r'\1', re.sub(r'\s*\([^()]*\)', '', s)).strip()   # drop parentheticals (names, balances)
def vclass(v):
    v = v.lower()
    return 'Pursue' if v.startswith('pursue') else 'Negotiate' if v.startswith(('negotiate', 'verify', 'bid')) else 'Pass'
def money(s):
    m = re.search(r'\$([\d.,]+)\s*([MK])', s)
    return int(float(m.group(1).replace(',', '')) * (1e6 if m.group(2) == 'M' else 1e3)) if m else None

MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
DATE = re.compile(r'(?:(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*,?\s+)?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\.?\s+(\d{1,2})(?:\s*[–-]\s*(\d{1,2}))?(?:,\s*(20\d\d))?(?:,?\s*(\d{1,2})(?::(\d\d))?\s*(AM|PM))?')
def when(m):
    mo, day = MON.index(m.group(2)) + 1, int(m.group(3))
    yr = int(m.group(5)) if m.group(5) else today.year
    if not m.group(5) and datetime.date(yr, mo, day) < today - datetime.timedelta(days=60): yr += 1
    hh = int(m.group(6)) % 12 + (12 if m.group(8) == 'PM' else 0) if m.group(6) else None
    iso = f'{yr}-{mo:02d}-{day:02d}' + (f'T{hh:02d}:{m.group(7) or "00"}' if hh is not None else '')
    lab = (m.group(1) + ' ' if m.group(1) else '') + f'{MON[mo-1]} {day}' + (f'–{m.group(4)}' if m.group(4) else '') + \
          (f', {m.group(6)}' + (f':{m.group(7)}' if m.group(7) and m.group(7) != '00' else '') + f' {m.group(8)}' if m.group(6) else '')
    return iso, lab

props, auctions, nodate = [], [], []
for d in D:
    h = open(files[d['k']], encoding='utf-8').read()
    d['n'] = 0; d['cnt'] = {'Pursue': 0, 'Negotiate': 0, 'Pass': 0}
    for cid, body in re.findall(r'<details class="pc"[^>]*id="(o\d+)"[^>]*>(.*?)</details>', h, re.S):
        summ = re.search(r'<summary>(.*?)</summary>', body, re.S).group(1)
        name = txt(re.search(r'<b>(.*?)</b>', summ, re.S).group(1))
        sub = txt(re.search(r'<span class="mut small">(.*?)</span>', summ, re.S).group(1))
        vt = txt(re.findall(r'<span class="vd[^"]*">(.*?)</span>', summ, re.S)[-1])
        rest = txt(body.split('</summary>', 1)[1])
        cap = re.search(r'([\d.]+)%\s*(?:cap )?on ask', rest)
        tgt = re.search(r'Target offer\s*(.+?)\s*(?:Legal risk|Owner|Insurance|Risk|Taxes|Assessed|$)', rest)
        why = clean(re.split(r'(?<=[.!?])\s', rest.replace('U.S.', 'U§S§'), maxsplit=1)[0].replace('U§S§', 'U.S.'))[:220]
        town = ''
        if ',' in name and d['region'] == 'Maine': name, town = [x.strip() for x in name.rsplit(',', 1)]
        if not town: town = sub.split(' · ')[0]
        desc = clean(' · '.join(p for p in sub.split(' · ') if p != town and not p.startswith(('$', 'target'))))
        vc = vclass(vt); d['n'] += 1; d['cnt'][vc] += 1
        t = tgt.group(1).strip()[:60] if tgt else ''
        props.append(dict(d=d['k'], r=d['region'], t=d['kind'], name=name, town=town, desc=desc, price=money(sub),
                          cap=float(cap.group(1)) if cap else None, v=vc, vt=vt, tgt='' if t.lower().startswith('n/a') else t,
                          why=why, href=f"{d['url']}#{cid}"))
    # auctions from the dashboard's own "Foreclosures and distressed" section
    sec = re.search(r'id="distressed".*?</section>', h, re.S)
    if not sec: continue
    sec = sec.group(0)
    for it in re.findall(r'<details.*?</details>', sec, re.S) + re.findall(r'<div class="box">.*?</div>', sec, re.S):
        t = re.search(r'<b>(.*?)</b>|<h3>(.*?)</h3>', it, re.S)
        if not t: continue
        name = clean(txt(next(g for g in t.groups() if g)))
        body = txt(it)
        if 'auction' not in body.lower() or re.search(r'\bheld\b|Recent result|No active', body): continue
        m = next((m for m in DATE.finditer(body) if m.group(1) or m.group(4)), None)
        vd = re.search(r'<span class="vd[^"]*"[^>]*>(.*?)</span>', it, re.S)
        it_ = re.search(r'<i>(.*?)</i>', it, re.S)
        call = txt(vd.group(1)) if vd else (txt(it_.group(1)).split(':')[0] if it_ else 'Look')
        call = call.split(':')[0]; call = ' '.join(call.split()[:2]) if len(call) > 12 else call
        if not m:
            if re.match(r'\d', name): nodate.append(dict(name=name, what='auction date not posted yet', href=d['url'] + '#distressed'))
            continue
        iso, lab = when(m)
        if datetime.date.fromisoformat(iso[:10]) < today - datetime.timedelta(days=4): continue
        price = re.search(r'<dt>Price</dt><dd>(.*?)</dd>', it, re.S)
        if price: what = txt(price.group(1))
        else:
            segs = [txt(x) for x in re.split(r'<br\s*/?>', (re.search(r'<p>(.*?)</p>', it, re.S) or re.search('()', '')).group(1))]
            what = segs[1] if len(segs) > 1 else ''
        what = '; '.join(c for c in re.split(r';\s*', clean(what)) if not re.search(r'owned by|owner|heirs|estate of', c, re.I))[:110]
        auctions.append(dict(at=iso, when=lab, name=name, what=what, call=call[:20], href=d['url'] + '#distressed', dash=d['title']))

# same building on two Maine dashboards: keep the multi-family card
mf = {p['name'] for p in props if p['d'] == 'mmf'}
props = [p for p in props if not (p['d'] == 'mcom' and re.sub(r'\s*\(.*\)$', '', p['name']) in mf)]
# same auction on two dashboards: keep the first
seen, A = set(), []
for a in sorted(auctions, key=lambda a: a['at']):
    key = re.match(r'[\d-]+\s*\w+', a['name']).group(0) if re.match(r'\d', a['name']) else a['name']
    if key in seen: continue
    seen.add(key); A.append(a)
nd, seen = [], {a['name'] for a in A}
for x in nodate:
    if x['name'] not in seen: seen.add(x['name']); nd.append(x)

dashes = [dict(k=d['k'], title=d['title'], region=d['region'], kind=d['kind'], scope=d['scope'], url=d['url'],
               n=d['n'], P=d['cnt']['Pursue'], N=d['cnt']['Negotiate']) for d in D]
DATA = json.dumps(dict(updated=today.isoformat(), props=props, auctions=A, nodate=nd, dashes=dashes), ensure_ascii=False).replace('</', '<\\/')
page = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read().replace('/*DATA*/null', DATA)
os.makedirs(os.path.join(ROOT, 'deals'), exist_ok=True)
open(os.path.join(ROOT, 'deals', 'index.html'), 'w', encoding='utf-8').write(page)
print(f"{len(props)} properties, {sum(p['v']=='Pursue' for p in props)} pursue, {len(A)} upcoming auctions, {len(nd)} without a date")
for d in dashes: print(f"  {d['title']}: {d['n']} ({d['P']} pursue, {d['N']} negotiate)")
if not props: sys.exit('no property cards found: did a dashboard change its layout?')
