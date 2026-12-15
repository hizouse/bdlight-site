"""Dec 15 refresh of the hitter pages with a fresh Steamer600 pull.
- Every row: Steamer600 OBP/SLG/OPS and team from today's FanGraphs Steamer600 (blank team = unsigned).
- Hitters whose Steamer600 team differs from the page's team: BDL OBP/SLG re-parked (half-park swap, Savant 3-yr factors through 2026,
  Athletics = regressed Sutter Health; no team = neutral), as on Dec 1.
- Blend, Δ OPS, Rk on BDL H Projections; Team/OBP/SLG/OPS/Adj OPS/VORP 20/ranks on 2027 Rankings and FT Hitters (FT row order kept).
- bdl_site_values.csv updated for re-parked hitters. Then rebuild_board.py for the FT board.
usage: python apply_steamer.py SITE STEAMER600_JSON SAVANT_PF_2026_HTML "Dec 15" """
import re, json, sys, subprocess, unicodedata, numpy as np, pandas as pd
SITE, S6F, PFF, DAY = sys.argv[1:5]
norm = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower())
d = json.loads(re.search(r'var data = (\[.*?\]);', open(PFF).read(), re.S).group(1))
CLUB = {'Angels': 'LAA', 'Astros': 'HOU', 'Athletics': 'ATH', 'Blue Jays': 'TOR', 'Braves': 'ATL', 'Brewers': 'MIL', 'Cardinals': 'STL', 'Cubs': 'CHC',
        'D-backs': 'ARI', 'Diamondbacks': 'ARI', 'Dodgers': 'LAD', 'Giants': 'SFG', 'Guardians': 'CLE', 'Mariners': 'SEA', 'Marlins': 'MIA', 'Mets': 'NYM',
        'Nationals': 'WSN', 'Orioles': 'BAL', 'Padres': 'SDP', 'Phillies': 'PHI', 'Pirates': 'PIT', 'Rangers': 'TEX', 'Rays': 'TBR', 'Red Sox': 'BOS',
        'Reds': 'CIN', 'Rockies': 'COL', 'Royals': 'KCR', 'Tigers': 'DET', 'Twins': 'MIN', 'White Sox': 'CHW', 'Yankees': 'NYY'}
PF = {}
for r in d:
    g = lambda k: float(r[k]) / 100
    PF[CLUB[r['name_display_club']]] = (g('index_obp'), .40 * g('index_1b') + .21 * g('index_2b') + .02 * g('index_3b') + .37 * g('index_hr'))
PF['ATH'] = (1.060, 1.097); PF[''] = (1.0, 1.0)
assert len(PF) == 31, sorted(PF)
half = lambda x: 1 + (x - 1) / 2
S = pd.DataFrame(json.load(open(S6F))).dropna(subset=['xMLBAMID']); S['mlbam'] = S.xMLBAMID.astype(int); S['Team'] = S.Team.fillna('').replace({'OAK': 'ATH'})
S['k'] = S.PlayerName.map(norm); S6 = S.drop_duplicates('mlbam').set_index('mlbam')
V = pd.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv'); V['k'] = V.Player.map(norm)
def cd(f):
    h = open(f'{SITE}/{f}', encoding='utf-8').read(); mc = re.search(r'const C=(\[.*?\]);\n', h, re.S); md = re.search(r'const D=(\[.*?\]);\n', h, re.S)
    return h, json.loads(mc.group(1)), json.loads(md.group(1)), md
# ---------- BDL H Projections
h, C, D, md = cd('projections_h.html'); ix = {c['n']: i for i, c in enumerate(C)}
key = {}; moved = []; nosteamer = []; newvals = {}
for r in D:
    nm, tm = r[ix['Player']], r[ix['Team']] or ''
    if r[ix['BDL OBP']] is not None:
        c = V[(V.k == norm(nm)) & np.isclose(V.OBP, r[ix['BDL OBP']]) & np.isclose(V.SLG, r[ix['BDL SLG']])]
    else:
        c = S[S.k == norm(nm)]; c = c[c.Team == tm] if len(c) > 1 else c
    assert len(c) == 1, (nm, len(c)); mid = int(c.mlbam.iloc[0])
    if mid not in S6.index: nosteamer.append(nm); key[(nm, tm)] = (tm, r[ix['Blend OBP']], r[ix['Blend SLG']]); continue
    st = S6.loc[mid]; nt = st.Team if st.Team in PF else ''
    so, ss = round(float(st.OBP), 3), round(float(st.SLG), 3)
    bo, bs = r[ix['BDL OBP']], r[ix['BDL SLG']]
    if bo is not None and nt != tm:
        po, ps = PF.get(tm, (1, 1)); no, ns = PF[nt]
        bo, bs = round(bo * half(no) / half(po), 3), round(bs * half(ns) / half(ps), 3); newvals[mid] = (bo, bs)
        moved.append((nm, tm or 'FA', nt or 'FA', round(bo + bs - r[ix['BDL OPS']], 3)))
    r[ix['Team']] = nt; r[ix['Stmr OBP']], r[ix['Stmr SLG']], r[ix['Stmr OPS']] = so, ss, round(so + ss, 3)
    if bo is not None:
        r[ix['BDL OBP']], r[ix['BDL SLG']], r[ix['BDL OPS']] = bo, bs, round(bo + bs, 3); lo, ls = round((so + bo) / 2, 3), round((ss + bs) / 2, 3)
    else: lo, ls = so, ss
    r[ix['Blend OBP']], r[ix['Blend SLG']], r[ix['Blend OPS']] = lo, ls, round(lo + ls, 3); r[ix['Δ OPS']] = round(round(lo + ls, 3) - round(so + ss, 3), 3)
    key[(nm, tm)] = (nt, lo, ls)
D.sort(key=lambda r: -r[ix['Blend OPS']]); [r.__setitem__(ix['Rk'], i + 1) for i, r in enumerate(D)]
h = h[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[md.end(1):]
h = re.sub(r'Built (Nov|Dec) \d+, 2026', f'Built {DAY}, 2026', h)
h = re.sub(r'Last updated (Nov|Dec) \d+, 2026', f'Last updated {DAY}, 2026', h)
open(f'{SITE}/projections_h.html', 'w', encoding='utf-8').write(h)
print(f'projections: {len(D)} rows; re-parked {len(moved)}; not in Steamer600 now: {nosteamer}')
for m in sorted(moved, key=lambda x: x[3]): print('   ', m)
# ---------- Rankings + FT Hitters
for f in ('scoresheet.html', 'scoresheet_ft_hitters.html'):
    h, C, D, md = cd(f); ix = {c['n']: i for i, c in enumerate(C)}; bad = []; n = 0
    for r in D:
        pos, nm = r[ix['Player']].split(' ', 1); k = (nm, r[ix['Team']] or '')
        if k not in key: bad.append(k); continue
        t, lo, ls = key[k]; r[ix['Team']] = t; r[ix['OBP']] = lo; r[ix['SLG']] = ls; r[ix['OPS']] = round(lo + ls, 3)
        r[ix['Adj OPS']] = round(r[ix['OPS']] + (r[ix['SB adj']] or 0) + (r[ix['Def adj']] or 0), 3); n += 1
    assert not bad, (f, bad[:8])
    rep = {}
    for p in ('C', '1B', '2B', '3B', 'SS', 'OF'):
        v = sorted((r[ix['Adj OPS']] for r in D if r[ix['Pos']] == p), reverse=True); rep[p] = v[min(61 if p == 'OF' else 21, len(v)) - 1]
    rep['DH'] = rep['1B']
    for r in D: r[ix['VORP 20']] = round(r[ix['Adj OPS']] - rep[r[ix['Pos']]], 3)
    pc = {}
    for i, r in enumerate(sorted(D, key=lambda r: -r[ix['Adj OPS']])):
        r[ix['Rk']] = i + 1; pc[r[ix['Pos']]] = pc.get(r[ix['Pos']], 0) + 1; r[ix['Pos Rk']] = pc[r[ix['Pos']]]
    h = h[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[md.end(1):]
    h = re.sub(r'Rankings built (Nov|Dec) \d+, 2026', f'Rankings built {DAY}, 2026', h); h = re.sub(r'Built (Nov|Dec) \d+, 2026', f'Built {DAY}, 2026', h)
    h = re.sub(r'Last updated (Nov|Dec) \d+, 2026', f'Last updated {DAY}, 2026', h)
    open(f'{SITE}/{f}', 'w', encoding='utf-8').write(h); print(f, 'lines updated', n, 'of', len(D))
for m, (o, s_) in newvals.items(): V.loc[V.mlbam == m, ['OBP', 'SLG']] = [o, s_]
V.drop(columns='k').to_csv(f'{SITE}/tools/bdl/bdl_site_values.csv', index=False)
subprocess.run([sys.executable, f'{SITE}/tools/bdl/rebuild_board.py', SITE, DAY], check=True)
