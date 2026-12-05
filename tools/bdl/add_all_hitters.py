"""Add every hitter with a 2026 MLB plate appearance to projections_h.html (Dec 5, 2026).
Rows already on the page (the Rankings set: Steamer600 1.0+ WAR) are left exactly as they are. New rows get:
  Steamer600 OBP/SLG and team (current FanGraphs Steamer600), BDL OBP/SLG (tools/bdl/bdl_site_values.csv), blend = average,
  Pos = positions with 20+ games in the field in 2026, else the most-played field position, else DH (FanGraphs fielding),
  Age = age on June 30, 2027 (Chadwick register), PA/wOBA/xwOBA 2026 and 2025 (Baseball Savant custom leaderboard).
usage: python add_all_hitters.py SITE_DIR RAW_DIR PEOPLE_GLOB
  RAW_DIR holds fg_bat_2026.json, fg_fld_2026.json, steamer600_now.json, sv_custom_2025.csv, sv_custom_2026.csv"""
import re, json, sys, glob, datetime, unicodedata, pandas as pd, numpy as np
SITE, RAW, PEOPLE = sys.argv[1], sys.argv[2], sys.argv[3]
norm = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower())
f = f'{SITE}/projections_h.html'; h = open(f, encoding='utf-8').read()
mc = re.search(r'const C=(\[.*?\]);\n', h, re.S); md = re.search(r'const D=(\[.*?\]);\n', h, re.S)
C = json.loads(mc.group(1)); D = json.loads(md.group(1)); ix = {c['n']: i for i, c in enumerate(C)}; n0 = len(D)
vals = pd.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv'); vals['k'] = vals.Player.map(norm); V = vals.set_index('mlbam')
# ids of rows already on the page (name + BDL OBP, as refresh_projections.py matches them)
have = set(); names = {}
for r in D:
    names.setdefault(norm(r[ix['Player']]), []).append(r)
    c = vals[vals.k == norm(r[ix['Player']])]
    if r[ix['BDL OBP']] is not None and len(c) > 1: c = c[(c.OBP - r[ix['BDL OBP']]).abs() < 0.0015]
    if len(c) == 1: have.add(int(c.mlbam.iloc[0]))
fg = pd.DataFrame(json.load(open(f'{RAW}/fg_bat_2026.json'))['data']); fg = fg[(fg.position != 'P') & fg.xMLBAMID.notna() & (fg.PA > 0)].copy()
fg['mlbam'] = fg.xMLBAMID.astype(int); fg = fg.groupby('mlbam').agg(Name=('PlayerName', 'first')).reset_index()
s6 = pd.DataFrame(json.load(open(f'{RAW}/steamer600_now.json'))).dropna(subset=['xMLBAMID']); s6['mlbam'] = s6.xMLBAMID.astype(int); S6 = s6.drop_duplicates('mlbam').set_index('mlbam')
fl = json.load(open(f'{RAW}/fg_fld_2026.json')); fl = pd.DataFrame(fl['data'] if isinstance(fl, dict) else fl); fl = fl[fl.xMLBAMID.notna()].copy()
fl['mlbam'] = fl.xMLBAMID.astype(int); fl['P'] = fl.Pos.replace({'LF': 'OF', 'CF': 'OF', 'RF': 'OF'}); fl = fl[fl.P.isin(['C', '1B', '2B', '3B', 'SS', 'OF'])]
G = fl.groupby(['mlbam', 'P']).G.sum()
ORDER = ['C', '1B', '2B', '3B', 'SS', 'OF']
def pos(m):
    if m not in G.index.get_level_values(0): return 'DH'
    g = G.loc[m]; p20 = [p for p in ORDER if g.get(p, 0) >= 20]
    return '/'.join(p20) if p20 else g.idxmax()
ppl = pd.concat([pd.read_csv(x, usecols=['key_mlbam', 'birth_year', 'birth_month', 'birth_day'], low_memory=False) for x in glob.glob(PEOPLE)])
ppl = ppl.dropna(subset=['key_mlbam', 'birth_year']).astype({'key_mlbam': int}).drop_duplicates('key_mlbam').set_index('key_mlbam')
def age(m):
    if m not in ppl.index: return None
    b = ppl.loc[m]; y, mo, d = int(b.birth_year), int(b.birth_month) if pd.notna(b.birth_month) else 7, int(b.birth_day) if pd.notna(b.birth_day) else 1
    return 2027 - y - ((mo, d) > (6, 30))
sv = {y: pd.read_csv(f'{RAW}/sv_custom_{y}.csv', encoding='utf-8-sig').drop_duplicates('player_id').set_index('player_id') for y in (2025, 2026)}
def svv(y, m):
    if m not in sv[y].index: return None, None, None
    r = sv[y].loc[m]; return int(r.pa), (None if pd.isna(r.woba) else round(float(r.woba), 3)), (None if pd.isna(r.xwoba) else round(float(r.xwoba), 3))
new = []; skipped = []; namesake = []
for r in fg.itertuples():
    m = r.mlbam
    if m in have: continue
    if m not in S6.index or m not in V.index: skipped.append((r.Name, 'no Steamer600' if m not in S6.index else 'no BDL')); continue
    st = S6.loc[m]; so, ss = round(float(st.OBP), 3), round(float(st.SLG), 3); bo, bs = round(float(V.loc[m, 'OBP']), 3), round(float(V.loc[m, 'SLG']), 3)
    lo, ls = round((so + bo) / 2, 3), round((ss + bs) / 2, 3)
    p26, w26, x26 = svv(2026, m); p25, w25, x25 = svv(2025, m)
    nm = st.PlayerName if isinstance(st.PlayerName, str) else r.Name
    if norm(nm) in names: namesake.append(nm)
    row = [None] * len(C)
    row[ix['Player']] = nm; row[ix['Team']] = st.Team if isinstance(st.Team, str) else ''; row[ix['Age']] = age(m); row[ix['Pos']] = pos(m)
    row[ix['Stmr OBP']], row[ix['Stmr SLG']], row[ix['Stmr OPS']] = so, ss, round(so + ss, 3)
    row[ix['BDL OBP']], row[ix['BDL SLG']], row[ix['BDL OPS']] = bo, bs, round(bo + bs, 3)
    row[ix['Blend OBP']], row[ix['Blend SLG']], row[ix['Blend OPS']] = lo, ls, round(lo + ls, 3)
    row[ix['Δ OPS']] = round(round(lo + ls, 3) - round(so + ss, 3), 3)
    row[ix['PA 26']], row[ix['wOBA 26']], row[ix['xwOBA 26']] = p26, w26, x26
    row[ix['PA 25']], row[ix['wOBA 25']], row[ix['xwOBA 25']] = p25, w25, x25
    new.append(row)
D += new; D.sort(key=lambda r: -r[ix['Blend OPS']]); [r.__setitem__(ix['Rk'], i + 1) for i, r in enumerate(D)]
C[ix['Pos']]['t'] = 'Positions with a line on the Scoresheet Rankings (20+ games in the field in 2026); for hitters below the Rankings cutoff, 2026 positions with 20+ games, else the most-played field position, else DH'
C[ix['Team']]['t'] = 'Steamer team (blank = free agent)'
h = h[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[md.end(1):]
h = h[:mc.start(1)] + json.dumps(C, ensure_ascii=False) + h[mc.end(1):]
old_sub = re.search(r'<p class="sub">Steamer600, BDL, and their 50/50 blend · \d+ hitters</p>', h); assert old_sub
h = h.replace(old_sub.group(0), f'<p class="sub">Steamer600, BDL, and their 50/50 blend · {len(D)} hitters: everyone with a 2026 MLB plate appearance, plus prospects on the Scoresheet Rankings</p>')
open(f, 'w', encoding='utf-8').write(h)
print(f'rows {n0} -> {len(D)} (added {len(new)}); skipped {skipped}; names also on page before: {namesake}')
