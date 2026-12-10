import sys, re, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus'); from texts import pm
SITE = sys.argv[1]; S = pd.read_pickle('/home/claude/hplus/S2025.pkl'); dec = json.JSONDecoder()
R = lambda v, k: None if v is None or (isinstance(v, float) and np.isnan(v)) else (int(round(v)) if k == 0 else round(float(v), k))
def rank(col): return S[col].rank(ascending=False, method='first').astype(int)
COLS = {
 'index': ('H', [('pitches', 0), ('dv', 2), ('zcon', 1), ('sq', 1), ('ev90', 1), ('brl', 1), ('Decisions', 2), ('Contact', 2), ('Power', 2), ('H', 2), ('EQ', 2), ('_zero', 0), ('woba', 3), ('xwoba', 3)]),
 'decisions': ('dv', [('pitches', 0), ('dv', 2), ('sw_rel', 2), ('tk_rel', 2), ('heart', 1), ('chase', 1), ('zsw', 1), ('osw', 1), ('_hc', 1), ('_zo', 1), ('dprime', 2), ('tend', 2), ('zD', 2)]),
 'contact': ('Contact', [('pitches', 0), ('swings', 0), ('zcon', 1), ('sq', 1), ('ocon', 1), ('con', 1), ('zZcon', 2), ('zSq', 2), ('zOcon', 2), ('Contact', 2)]),
 'power': ('Power', [('pa', 0), ('bbe', 0), ('avgev', 1), ('maxev', 1), ('ev90', 1), ('brl', 1), ('hh', 1), ('sweet', 1), ('slg', 3), ('xslg', 3), ('iso', 3), ('xiso', 3), ('gb', 1), ('ld', 1), ('fb', 1), ('pu', 1), ('batspeed', 1), ('blast', 1), ('Power', 2)])}
S['_zero'] = 0; S['_hc'] = S.heart.round(1) - S.chase.round(1); S['_zo'] = S.zsw.round(1) - S.osw.round(1)
T = pm(S)
YCSS = 'h1 a.yr{font-size:.8rem;font-weight:600;vertical-align:middle;margin-left:10px;padding:2px 10px;border:1px solid var(--line);border-radius:999px;color:var(--muted);text-decoration:none}h1 a.yr:hover{color:var(--fg)}'
NOTE = ('<br><b>2025 rebuild.</b> These 2025 pages were rebuilt in December 2026 from Statcast pitch data and Savant leaderboards with the same definitions as the 2026 pages. '
        'Run on 2026 data, the rebuild matches the 2026 pages to within rounding for most columns; decision value and the heart and chase swing rates come within a correlation of 0.995 '
        '(typical differences of 0.02 runs per 100 pitches and 0.3&ndash;0.4 points), because a few binning details had to be reconstructed.')
FOOT_OLD = 'pulled Oct 28 &ndash; Nov 3, 2026.'
FOOT_NEW = '2025 regular season; pitch data pulled Dec 10, 2026, leaderboards Nov 16, 2026.'
for f, (rk, cols) in COLS.items():
    src = f'{SITE}/{f}.html'; h = open(src).read()
    i = h.index('const D=') + 8; D, e = dec.raw_decode(h, i); C, e2 = dec.raw_decode(h, e + 3); assert len(C) == len(cols) + 2, (f, len(C), len(cols))
    S['_rk'] = rank(rk); rows = []
    for b, r in S.sort_values('_rk').iterrows():
        rows.append([int(r._rk), r['name']] + [R(r[c], k) for c, k in cols] + [int(r.pool)])
    t = h[:i] + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + t if False else h[:i] + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + h[e:]
    title = re.search(r'<h1>2026 ([^<]+)</h1>', t).group(1)
    t = t.replace(f'<title>2026 {title}</title>', f'<title>2025 {title}</title>')
    t = t.replace(f'<h1>2026 {title}</h1>', f'<h1>2025 {title}<a class="yr" href="{f}.html">2026</a></h1>')
    assert t.count('2026 regular season') == 1; t = t.replace('2026 regular season', '2025 regular season')
    t = t.replace('every 2026 pitch', 'every 2025 pitch')
    t, n = re.subn(r'Pool means \(SD\)[^<]*?\.(?=<|$)', T[f], t, count=1); assert n == 1, f
    if f == 'index':
        t, n1 = re.subn(r'n=\d+\)', T['n'] + ')', t, count=1); t, n2 = re.subn(r'SD among regulars: H\+ [\d.]+, equal-weight [\d.]+\.', T['sd'], t, count=1); assert n1 == n2 == 1
    j = t.index('<div class="explain">'); k = t.index('</div>', j); t = t[:k] + NOTE + t[k:]
    assert t.count(FOOT_OLD) == 1; t = t.replace(FOOT_OLD, FOOT_NEW)
    for p in ('index', 'decisions', 'contact', 'power'): t = t.replace(f'<a href="{p}.html" class', f'<a href="{p}_2025.html" class')
    t = t.replace('</style></head>', YCSS + '</style></head>', 1)
    open(f'{SITE}/{f}_2025.html', 'w').write(t)
    # 2026 page: link to 2025
    h2 = h.replace(f'<h1>2026 {title}</h1>', f'<h1>2026 {title}<a class="yr" href="{f}_2025.html">2025</a></h1>')
    if YCSS not in h2: h2 = h2.replace('</style></head>', YCSS + '</style></head>', 1)
    open(src, 'w').write(h2)
    print(f, len(rows), 'title', title)
