"""Write index/decisions/contact/power pages for older seasons from the 2025 pages as templates, and put links to every season in each page's title.
usage: python gen_years.py SITE 2024 2023   (needs /home/claude/hplus/S{Y}.pkl from build_year.build(Y) and q{Y-3..Y}.pkl from pers1.prep for DV')"""
import sys, re, json, subprocess, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus'); from texts import pm; from pers3 import prior, score
SITE = sys.argv[1]; YEARS = [int(y) for y in sys.argv[2:]]; ALL = [2026, 2025] + sorted(YEARS, reverse=True)
PAGES = ('index', 'decisions', 'contact', 'power'); dec = json.JSONDecoder()
R = lambda v, k: None if v is None or (isinstance(v, float) and np.isnan(v)) else (int(round(v)) if k == 0 else round(float(v), k))
COLS = {
 'index': ('H', [('pitches', 0), ('dv', 2), ('zcon', 1), ('sq', 1), ('ev90', 1), ('brl', 1), ('Decisions', 2), ('Contact', 2), ('Power', 2), ('H', 2), ('EQ', 2), ('_zero', 0), ('woba', 3), ('xwoba', 3)]),
 'decisions': ('dv', [('pitches', 0), ('dv', 2), ('dvp', 2), ('sw_rel', 2), ('tk_rel', 2), ('heart', 1), ('chase', 1), ('zsw', 1), ('osw', 1), ('_hc', 1), ('_zo', 1), ('_zhc', 2), ('dprime', 2), ('tend', 2), ('zD', 2)]),
 'contact': ('Contact', [('pitches', 0), ('swings', 0), ('zcon', 1), ('sq', 1), ('ocon', 1), ('con', 1), ('zZcon', 2), ('zSq', 2), ('zOcon', 2), ('Contact', 2)]),
 'power': ('Power', [('pa', 0), ('bbe', 0), ('avgev', 1), ('maxev', 1), ('ev90', 1), ('brl', 1), ('hh', 1), ('sweet', 1), ('slg', 3), ('xslg', 3), ('iso', 3), ('xiso', 3), ('gb', 1), ('ld', 1), ('fb', 1), ('pu', 1), ('batspeed', 1), ('blast', 1), ('Power', 2)])}
fn = lambda p, y: f'{p}.html' if y == 2026 else f'{p}_{y}.html'
def links(p, y): return ''.join(f'<a class="yr" href="{fn(p, o)}">{o}</a>' for o in ALL if o != y)
def table(Y):
    S = pd.read_pickle(f'/home/claude/hplus/S{Y}.pkl').copy()
    nosq = S.Contact.isna(); S.loc[nosq, 'Contact'] = S.zZcon[nosq]       # no bat-tracking squared-up: Contact = z Z-contact alone
    S['H'] = S.Decisions + 2 * S.Contact + 3 * S.Power; S['EQ'] = 2 * (S.Decisions + S.Contact + S.Power)
    s = score(Y, prior(Y), 1000, 'cap'); S['dvp'] = S.dv + (s.skill - s.L).reindex(S.index).fillna(0)
    S['_zero'] = 0; S['_hc'] = S.heart.round(1) - S.chase.round(1); S['_zo'] = S.zsw.round(1) - S.osw.round(1)
    P = S[S.pool == 1]; hr, cr = S.heart.round(1), S.chase.round(1)
    S['_zhc'] = (hr - hr[S.pool == 1].mean()) / hr[S.pool == 1].std() - 2 * (cr - cr[S.pool == 1].mean()) / cr[S.pool == 1].std()
    return S, int(nosq.sum()), int((nosq & (S.pool == 1)).sum())
for Y in YEARS:
    S, nosq, nosq_pool = table(Y); T = pm(S)
    for f in PAGES:
        rk, cols = COLS[f]; h = open(f'{SITE}/{f}_2025.html').read()
        i = h.index('const D=') + 8; D, e = dec.raw_decode(h, i); C, e2 = dec.raw_decode(h, e + 3); assert len(C) == len(cols) + 2, (f, len(C))
        S['_rk'] = S[rk].rank(ascending=False, method='first').astype(int)
        rows = [[int(r._rk), r['name']] + [R(r[c], k) for c, k in cols] + [int(r.pool)] for _, r in S.sort_values('_rk').iterrows()]
        t = h[:i] + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + h[e:]
        title = re.search(r'<title>2025 ([^<]+)</title>', t).group(1)
        t = t.replace(f'<title>2025 {title}</title>', f'<title>{Y} {title}</title>')
        t = re.sub(r'<h1>2025 [^<]+(<a class="yr"[^>]*>\d+</a>)+</h1>', f'<h1>{Y} {title}{links(f, Y)}</h1>', t, count=1)
        assert t.count('2025 regular season') == 2, (f, t.count('2025 regular season')); t = t.replace('2025 regular season', f'{Y} regular season')
        t = t.replace('every 2025 pitch', f'every {Y} pitch').replace('<b>2025 rebuild.</b> These 2025 pages', f'<b>{Y} rebuild.</b> These {Y} pages')
        if Y == 2023:
            t = t.replace('because a few binning details had to be reconstructed.',
                          'because a few binning details had to be reconstructed. Bat tracking began partway through 2023, so 2023 squared-up rates cover about half the season; '
                          f'{nosq} hitters ({nosq_pool} with 1,000+ pitches) have none, and their Contact score uses Z-contact alone.')
        t = t.replace('pitch data pulled Dec 10, 2026, leaderboards Nov 16, 2026.', 'pitch data and leaderboards pulled Dec 16, 2026.')
        t = t.replace('from 2022&ndash;24 (his', f'from {Y-3}&ndash;{str(Y-1)[2:]} (his')
        t, n = re.subn(r'Pool means \(SD\)[^<]*?\.(?=<|$)', T[f], t, count=1); assert n == 1, f
        if f == 'index':
            t, n1 = re.subn(r'n=\d+\)', T['n'] + ')', t, count=1); t, n2 = re.subn(r'SD among regulars: H\+ [\d.]+, equal-weight [\d.]+\.', T['sd'], t, count=1); assert n1 == n2 == 1
        for p in PAGES: t = t.replace(f'href="{p}_2025.html" class', f'href="{p}_{Y}.html" class')
        open(f'{SITE}/{f}_{Y}.html', 'w').write(t)
        js = '\n'.join(re.findall(r'<script>(.*?)</script>', t, re.S)); open('/tmp/chk.js', 'w').write(js)
        rc = subprocess.run(['node', '--check', '/tmp/chk.js'], capture_output=True, text=True).returncode
        print(Y, f, len(rows), 'rows; js', 'ok' if rc == 0 else 'ERROR')
# year links on the 2026 and 2025 pages
for y in (2026, 2025):
    for f in PAGES:
        p = f'{SITE}/{fn(f, y)}'; h = open(p).read()
        h, n = re.subn(r'(<h1>' + str(y) + r' [^<]+)(<a class="yr"[^>]*>\d+</a>)+</h1>', lambda m: m.group(1) + links(f, y) + '</h1>', h, count=1); assert n == 1, p
        open(p, 'w').write(h)
print('year links updated')
