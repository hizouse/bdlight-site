"""Dec 1 update for players who changed MLB teams since the BDL run:
 hitters: BDL OBP/SLG re-parked (new home park replaces old in the projection's half-park term), Steamer600 OBP/SLG refreshed;
 pitchers: Steamer ERA refreshed and the team-defense term re-based to the new team.
Current teams from FanGraphs RosterResource (pages cached by tools/depth_charts.py in /tmp/rr)."""
import json, re, glob, sys, os
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/bdlight-site/tools')
from depth_charts import SLUG
SITE = '/home/claude/bdlight-site'
inv = {v: k for k, v in SLUG.items()}
cur = {}
for f in glob.glob('/tmp/rr/*.html'):
    t = open(f, encoding='utf-8').read(); d = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S).group(1))
    q = [x for x in d['props']['pageProps']['dehydratedState']['queries'] if x['queryKey'][0] == 'depth-charts-all'][0]['state']['data']
    tm = inv[os.path.basename(f)[:-5]]
    for r in q['dataRoster']:
        if r.get('mlbamid'): cur[int(r['mlbamid'])] = tm
print('RosterResource players with team:', len(cur))

# Savant park factors, 3-yr rolling through 2026 (same construction as build_data.py)
d = json.loads(re.search(r'var data = (\[.*?\]);', open('/home/claude/proj/svpf.html').read(), re.S).group(1))
CLUB = {'Angels': 'LAA', 'Astros': 'HOU', 'Athletics': 'ATH', 'Blue Jays': 'TOR', 'Braves': 'ATL', 'Brewers': 'MIL', 'Cardinals': 'STL', 'Cubs': 'CHC',
        'D-backs': 'ARI', 'Diamondbacks': 'ARI', 'Dodgers': 'LAD', 'Giants': 'SFG', 'Guardians': 'CLE', 'Mariners': 'SEA', 'Marlins': 'MIA', 'Mets': 'NYM',
        'Nationals': 'WSN', 'Orioles': 'BAL', 'Padres': 'SDP', 'Phillies': 'PHI', 'Pirates': 'PIT', 'Rangers': 'TEX', 'Rays': 'TBR', 'Red Sox': 'BOS',
        'Reds': 'CIN', 'Rockies': 'COL', 'Royals': 'KCR', 'Tigers': 'DET', 'Twins': 'MIN', 'White Sox': 'CHW', 'Yankees': 'NYY'}
PF = {}
for r in d:
    g = lambda k: float(r[k]) / 100
    PF[CLUB[r['name_display_club']]] = (g('index_obp'), .40 * g('index_1b') + .21 * g('index_2b') + .02 * g('index_3b') + .37 * g('index_hr'))
PF['ATH'] = (1.060, 1.097)   # Sutter Health Park: 2025-26 Savant factors (OBP 1.09, SLG 1.146) regressed 1/3 toward neutral
assert len(PF) == 30, sorted(PF)
def half(x): return 1 + (x - 1) / 2

# ---------------- hitters ----------------
B = pd.read_csv(f'{SITE}/tools/bdl/bdl_projections_2027.csv')
APPLIED = json.load(open(f'{SITE}/tools/bdl/dec1/hitter_teams_applied.json'))
S6 = {int(x['xMLBAMID']): x for x in json.load(open('/home/claude/proj/bat_steamer600.json')) if x.get('xMLBAMID')}
mv = []
for r in B.itertuples():
    nt = cur.get(int(r.mlbam)); ot = APPLIED.get(str(int(r.mlbam)), r.Team)     # team the site values currently reflect
    if nt and isinstance(ot, str) and ot in PF and nt != ot:
        po, ps = PF[ot]; no, ns = PF[nt]
        mv.append(dict(mlbam=int(r.mlbam), Player=r.Player, old=ot, new=nt, fo=half(no) / half(po), fs=half(ns) / half(ps)))
MV = pd.DataFrame(mv)
print(f'hitters who changed teams: {len(MV)}')
vals = pd.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv').set_index('mlbam')
H = {}
for m in MV.itertuples():
    if m.mlbam not in vals.index: continue
    v = vals.loc[m.mlbam]; s = S6.get(m.mlbam)
    H[m.mlbam] = dict(Player=m.Player, old=m.old, new=m.new, oOBP=float(v.OBP), oSLG=float(v.SLG), OBP=round(float(v.OBP) * m.fo, 3), SLG=round(float(v.SLG) * m.fs, 3),
                      sOBP=None if s is None else round(s['OBP'], 3), sSLG=None if s is None else round(s['SLG'], 3), sTeam=s and s.get('Team'))
json.dump(H, open('/home/claude/proj/hit_movers.json', 'w'), indent=0)
for k, h in sorted(H.items(), key=lambda x: -(x[1]['OBP'] + x[1]['SLG'])):
    print(f"  {h['Player']:24s} {h['old']}->{h['new']} (Steamer team {h['sTeam']})  BDL OPS {h['oOBP'] + h['oSLG']:.3f} -> {h['OBP'] + h['SLG']:.3f}")

# ---------------- pitchers ----------------
E = pd.read_csv(f'{SITE}/tools/bdl/pitching/bdl_pitcher_era_2027.csv')
TD = pd.read_csv(f'{SITE}/tools/bdl/pitching/team_defense_2027.csv').set_index('team').def_r9
E['dold'] = E.Team.map(TD)
q = E.dropna(subset=['dold']); k, b = np.polyfit(q.dold, q.adj_defense, 1)   # adj_defense = k * (def_r9 - mean)
print(f'defense term: adj_defense = {k:.3f} * def_r9 + {b:.3f}  (fit max err {np.abs(q.adj_defense - (k * q.dold + b)).max():.3f})')
PS = {int(x['xMLBAMID']): x for x in json.load(open('/home/claude/proj/pit_steamer.json')) if x.get('xMLBAMID')}
P = {}
for r in E.itertuples():
    nt = cur.get(int(r.mlbam)) if not pd.isna(r.mlbam) else None
    s = PS.get(int(r.mlbam)) if not pd.isna(r.mlbam) else None
    if nt and nt != r.Team and s is not None:
        nd = round(k * TD.get(nt, np.nan) + b, 2) if nt in TD.index else r.adj_defense
        new = round(s['ERA'] + r.adj_stuff + r.adj_shrink + nd, 2)
        P[int(r.mlbam)] = dict(Name=r.Name, old=r.Team if isinstance(r.Team, str) else 'FA', new=nt, oERA=r.BDL_ERA, ERA=new, sERA_old=r.steamer_ERA, sERA=round(s['ERA'], 2))
json.dump(P, open('/home/claude/proj/pit_movers.json', 'w'), indent=0)
print(f'pitchers who changed teams: {len(P)}')
for k_, p in sorted(P.items(), key=lambda x: x[1]['ERA'])[:40]:
    print(f"  {p['Name']:24s} {p['old']}->{p['new']}  Steamer ERA {p['sERA_old']}->{p['sERA']}  BDL ERA {p['oERA']}->{p['ERA']}")
