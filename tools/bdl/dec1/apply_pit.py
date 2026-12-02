"""Pitchers, Dec 1: BDL ERA for team changers (fresh Steamer ERA + new team defense); FT Pitchers page Steamer/Steamer600 refreshed for every row."""
import json, re, pandas as pd, numpy as np
SITE = '/home/claude/bdlight-site'
Pm = {int(k): v for k, v in json.load(open('/home/claude/proj/pit_movers.json')).items()}
f = f'{SITE}/tools/bdl/pitching/bdl_pitcher_era_2027.csv'; E = pd.read_csv(f)
TD = pd.read_csv(f'{SITE}/tools/bdl/pitching/team_defense_2027.csv').set_index('team').def_r9
for i, r in E.iterrows():
    if pd.isna(r.mlbam) or int(r.mlbam) not in Pm: continue
    m = Pm[int(r.mlbam)]; E.at[i, 'Team'] = m['new']; E.at[i, 'steamer_ERA'] = m['sERA']; E.at[i, 'BDL_ERA'] = m['ERA']
    E.at[i, 'adj_defense'] = round(m['ERA'] - m['sERA'] - r.adj_stuff - r.adj_shrink, 2)
E.to_csv(f, index=False); print('ERA csv: updated', len(Pm), 'team changers')
# ---- FT Pitchers page
pf = pd.read_csv('/home/claude/proj/BL_Players_2026.tsv', sep='\t').set_index('SSBB')
def load(t): return {int(x['xMLBAMID']): x for x in json.load(open(f'/home/claude/proj/pit_{t}.json')) if x.get('xMLBAMID')}
S, S6 = load('steamer'), load('steamer600')
EE = {int(r.mlbam): r for r in E.itertuples() if not pd.isna(r.mlbam)}
cur = {}
for k, v in Pm.items(): cur[k] = v['new']
p = f'{SITE}/scoresheet_ft_pitchers.html'; h = open(p, encoding='utf-8').read()
C = json.loads(re.search(r'const C=(\[.*?\]);\n', h, re.S).group(1)); D = json.loads(re.search(r'const D=(\[.*?\]);\n', h, re.S).group(1))
PIN = json.loads(re.search(r'const PIN=(\[.*?\]);', h, re.S).group(1)); PROT = json.loads(re.search(r'const PROT=(\[.*?\]);', h, re.S).group(1))
I = {c['n']: i for i, c in enumerate(C)}; ch = []
for r, pn in zip(D, PIN):
    m = pf.loc[pn].MLBAM if pn in pf.index else None
    if m is None or pd.isna(m): continue
    m = int(m); s, s6 = S.get(m), S6.get(m)
    if s is None or s6 is None: continue
    old = r[I['Avg RA9-WAR']]
    r[I['IP']] = round(s['IP']); r[I['FIP']] = round(s['FIP'], 2); r[I['WHIP']] = round(s['WHIP'], 2); r[I['K%']] = round(s['K%'] * 100, 1); r[I['BB%']] = round(s['BB%'] * 100, 1)
    r[I['WAR']] = round(s['WAR'], 1); r[I['RA9-WAR']] = round(s['RA9-WAR'], 1); r[I['S600 IP']] = round(s6['IP']); r[I['S600 RA9-WAR']] = round(s6['RA9-WAR'], 1)
    r[I['Avg RA9-WAR']] = round((s['RA9-WAR'] + s6['RA9-WAR']) / 2, 2)
    r[I['ERA*']] = round(float(EE[m].BDL_ERA), 2) if m in EE else round(s['ERA'], 2)
    if m in cur: r[I['Team']] = cur[m]
    if old is not None and abs(r[I['Avg RA9-WAR']] - old) >= 0.3: ch.append((r[I['Player']], old, r[I['Avg RA9-WAR']]))
o = sorted(range(len(D)), key=lambda i: -(D[i][I['Avg RA9-WAR']] or -9)); D = [D[i] for i in o]; PIN = [PIN[i] for i in o]; PROT = [PROT[i] for i in o]
for k, r in enumerate(D, 1): r[I['Rk']] = k
def put(pat, val):
    global h
    mm = re.search(pat, h, re.S); h = h[:mm.start(1)] + val + h[mm.end(1):]
put(r'const D=(\[.*?\]);\n', json.dumps(D, ensure_ascii=False, separators=(',', ':'))); put(r'const PIN=(\[.*?\]);', json.dumps(PIN)); put(r'const PROT=(\[.*?\]);', json.dumps(PROT))
h = h.replace('<b>Bryce Miller</b> (traded to Kansas City) uses Steamer&rsquo;s updated Nov 21 projection; everyone else is from the Nov 14 pull, to be refreshed the day before the draft. ',
              'Steamer and Steamer600 pulled Dec 1. Pitchers who changed teams since Nov 20 have a fresh BDL ERA (Steamer ERA with the new team&rsquo;s projected defense). ')
h = re.sub(r'pulled from FanGraphs Nov 14', 'pulled from FanGraphs Dec 1', h)
open(p, 'w', encoding='utf-8').write(h)
print('FT pitchers rows', len(D), '; Avg RA9-WAR moved 0.3+:', ch)
