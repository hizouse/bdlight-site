"""Dec 15: full refresh of the BDL pitcher ERA inputs from fresh FanGraphs pulls, without the old /home/claude/pit workspace.
Rebuilds (same definitions as tools/bdl/pitching/project2027.py and the Project's pitching_era_study/scripts/features.py):
  - team def_r9: fielder DRS projection (2024-26 DRS, weights 5/4/3, / (weighted Inn + 3000)) x Depth Charts hitter PA
  - team sFld: Steamer's own hitter Fielding (FanGraphs player pages, cached in fld_2027.json) x Steamer PA, hitters 50+ PA on a team
  - pitcher rows: fresh Steamer ERA/FIP/IP/GS, Depth Charts team and IP, Stuff+/Location+ regressed (2026 w1, 2025 w0.5, K=600 pitches)
Then run tools/bdl/pitching/apply_steamer_fld.py for the adjustment terms (support_2027.csv is unchanged: it uses past seasons only).
Usage: python refresh_pit.py RAWDIR   (RAWDIR holds steamer_/fangraphsdc_ pit/bat _2027.json and fg_fld_/fg_bat_/fg_pit_ 2024-26 .json, all pages)"""
import json, sys, os, subprocess, time, numpy as np, pandas as pd
RAW = sys.argv[1]
PIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pitching')
ABB = {'LAA': 1, 'BAL': 2, 'BOS': 3, 'CHW': 4, 'CLE': 5, 'DET': 6, 'KCR': 7, 'MIN': 8, 'NYY': 9, 'ATH': 10, 'SEA': 11, 'TBR': 12,
       'TEX': 13, 'TOR': 14, 'ARI': 15, 'ATL': 16, 'CHC': 17, 'CIN': 18, 'COL': 19, 'MIA': 20, 'HOU': 21, 'LAD': 22, 'MIL': 23, 'WSN': 24,
       'NYM': 25, 'PHI': 26, 'PIT': 27, 'STL': 28, 'SDP': 29, 'SFG': 30}
abb = {v: k for k, v in ABB.items()}
J = lambda f: json.load(open(os.path.join(RAW, f)))
rows = lambda f: J(f)['data']
INN_PER_PA = 2.13

# ---------- fielder DRS projection ----------
F = pd.DataFrame([(str(r['playerid']), r['Season'], r.get('Inn') or 0, r.get('DRS') or 0) for y in (2024, 2025, 2026) for r in rows(f'fg_fld_{y}.json')],
                 columns=['playerid', 'Season', 'Inn', 'DRS']).groupby(['playerid', 'Season']).sum()
num = pd.concat([F.DRS.xs(2027 - l, level='Season') * w for l, w in ((1, 5), (2, 4), (3, 3))], axis=1).sum(axis=1)
inn = pd.concat([F.Inn.xs(2027 - l, level='Season') * w for l, w in ((1, 5), (2, 4), (3, 3))], axis=1).sum(axis=1)
rate = num / (inn + 3000)
pin = pd.concat([F.Inn.xs(2027 - l, level='Season') for l in (1, 2, 3)], axis=1).sum(axis=1)       # unweighted innings, 3 yrs
BPA = pd.DataFrame([(str(r['playerid']), r.get('PA') or 0) for y in (2024, 2025, 2026) for r in rows(f'fg_bat_{y}.json')],
                   columns=['playerid', 'PA']).groupby('playerid').PA.sum()
def einn(df):
    pi = df.playerid.map(pin).fillna(0).values; pa = df.playerid.map(BPA).fillna(0).values
    frac = np.where(pa > 100, np.clip(pi / np.maximum(pa, 1) / INN_PER_PA, 0, 1), 0.9)
    return df.pPA * INN_PER_PA * frac
dcb = pd.DataFrame([(str(r['playerid']), r.get('teamid'), r.get('PA') or 0) for r in J('fangraphsdc_bat_2027.json')], columns=['playerid', 'teamid', 'pPA'])
dcb = dcb[dcb.teamid.between(1, 30)].copy(); dcb['einn'] = einn(dcb); dcb['rate'] = dcb.playerid.map(rate).fillna(0)
team = pd.DataFrame({'def_r9': 72 * (dcb.rate * dcb.einn).groupby(dcb.teamid).sum() / dcb.einn.groupby(dcb.teamid).sum()})
team['team'] = team.index.map(abb); team['def_runs_1450ip'] = team.def_r9 * 1450 / 9
team.index.name = 'teamid'

# ---------- Steamer's own team fielding ----------
sb = pd.DataFrame([(str(r['playerid']), r.get('teamid'), r.get('PA') or 0) for r in J('steamer_bat_2027.json')], columns=['playerid', 'teamid', 'pPA'])
sb = sb[sb.teamid.between(1, 30) & (sb.pPA >= 50)].copy()
fc = os.path.join(PIT, 'fld_2027.json'); FLD = json.load(open(fc))
def fetch(pid):
    for t in range(3):
        o = subprocess.run(['curl', '-s', '-m', '60', f'https://www.fangraphs.com/api/players/stats?playerid={pid}&position=1B'], capture_output=True, text=True).stdout
        try:
            d = json.loads(o); rr = [r for r in (d.get('data') or []) if r.get('Team') == 'Steamer' and str(r.get('Season')) == '2027']
            return rr[0].get('Fielding') if rr else None
        except Exception: time.sleep(3)
    return 'ERR'
new = [p for p in sb.playerid if p not in FLD]
for p in new: FLD[p] = fetch(p)
json.dump(FLD, open(fc, 'w'))
print('Steamer Fielding: fetched', len(new), 'new hitters')
sb['fld'] = pd.to_numeric(sb.playerid.map(FLD), errors='coerce').fillna(0); sb['einn'] = einn(sb)
sf = pd.DataFrame({'sFld': 72 * sb.fld.groupby(sb.teamid).sum() / sb.einn.groupby(sb.teamid).sum()})
sf['team'] = sf.index.map(abb); sf['steamer_fld_1450ip'] = sf.sFld * 1450 / 9
old_sf = pd.read_csv(os.path.join(PIT, 'steamer_fld_2027.csv')).set_index('team'); old_td = pd.read_csv(os.path.join(PIT, 'team_defense_2027.csv')).set_index('team')
cmp = pd.DataFrame({'DRS_old': old_td.def_runs_1450ip, 'DRS_new': team.set_index('team').def_runs_1450ip,
                    'sF_old': old_sf.steamer_fld_1450ip, 'sF_new': sf.set_index('team').steamer_fld_1450ip}).round(1)
print(cmp.assign(dD=cmp.DRS_new - cmp.DRS_old, dS=cmp.sF_new - cmp.sF_old).sort_values('dD').to_string())
sf[['team', 'sFld', 'steamer_fld_1450ip']].to_csv(os.path.join(PIT, 'steamer_fld_2027.csv'), index=False)
team.sort_values('def_r9', ascending=False).round(3).to_csv(os.path.join(PIT, 'team_defense_2027.csv'))

# ---------- pitchers ----------
P0 = pd.DataFrame([(str(r['playerid']), r['Season'], r.get('Pitches') or 0, r.get('sp_stuff'), r.get('sp_location'))
                   for y in (2025, 2026) for r in rows(f'fg_pit_{y}.json')], columns=['playerid', 'Season', 'Pitches', 'sp_stuff', 'sp_location'])
def regressed(col, base, K=600):
    n_ = pd.Series(dtype=float); s_ = pd.Series(dtype=float)
    for y, w in ((2026, 1.0), (2025, 0.5)):
        q = P0[(P0.Season == y) & P0[col].notna()]
        n = q.groupby('playerid').Pitches.sum(); s = (q[col] * q.Pitches).groupby(q.playerid).sum()
        s_ = s_.add((s - n * base) * w, fill_value=0); n_ = n_.add(n * w, fill_value=0)
    return s_ / (n_ + K), n_
st = pd.DataFrame([(str(r['playerid']), r.get('xMLBAMID'), r['PlayerName'], r.get('IP') or 0, r.get('ERA'), r.get('FIP'), r.get('GS') or 0) for r in J('steamer_pit_2027.json')],
                  columns=['playerid', 'mlbam', 'Name', 'steamer_IP', 'steamer_ERA', 'steamer_FIP', 'steamer_GS'])
dcp = pd.DataFrame([(str(r['playerid']), r.get('teamid'), r.get('IP') or 0) for r in J('fangraphsdc_pit_2027.json')], columns=['playerid', 'dc_teamid', 'dc_IP']).drop_duplicates('playerid')
P = st.merge(dcp, on='playerid', how='left')
E0 = pd.read_csv(os.path.join(PIT, 'bdl_pitcher_era_2027.csv'), dtype={'playerid': str}).set_index('playerid')
# The Steamer API's IP follows Depth Charts (1 IP placeholder when a pitcher is off every depth chart). Keep anyone already listed
# who is still in Steamer, with no team and his previous Steamer IP, so the page doesn't lose players who are only unsigned/off the DC.
keep = P.playerid.isin(E0.index) & ~((P.dc_IP > 0) | (P.steamer_IP >= 10))
P.loc[keep, 'steamer_IP'] = P.loc[keep, 'playerid'].map(E0.steamer_IP); P.loc[keep, ['dc_IP', 'dc_teamid']] = [0, np.nan]
print('kept off-depth-chart pitchers:', int(keep.sum()))
P = P[(P.dc_IP > 0) | (P.steamer_IP >= 10) | keep].copy()
P['Team'] = P.dc_teamid.where(P.dc_teamid.between(1, 30)).map(abb)
xs, n = regressed('sp_stuff', 100); xl, _ = regressed('sp_location', 100)
P['Stuff+_reg'] = (100 + P.playerid.map(xs).fillna(0)).round(1); P['Location+_reg'] = (100 + P.playerid.map(xl).fillna(0)).round(1)
P['prior_pitches'] = P.playerid.map(n).fillna(0)
E0 = pd.read_csv(os.path.join(PIT, 'bdl_pitcher_era_2027.csv'), dtype={'playerid': str}).set_index('playerid')
for c in ('BDL_ERA', 'adj_stuff', 'adj_shrink', 'adj_defense', 'support_r9', 'adj_support'): P[c] = P.playerid.map(E0[c])
out = P[['Name', 'Team', 'playerid', 'mlbam', 'dc_IP', 'steamer_IP', 'steamer_GS', 'steamer_FIP', 'steamer_ERA', 'BDL_ERA',
         'adj_stuff', 'adj_shrink', 'adj_defense', 'Stuff+_reg', 'Location+_reg', 'prior_pitches', 'support_r9', 'adj_support']].copy()
out = out.sort_values(['dc_IP', 'steamer_IP'], ascending=False)
for c in ('dc_IP', 'steamer_IP', 'steamer_GS', 'prior_pitches'): out[c] = out[c].fillna(0).round(0).astype(int)
for c in ('steamer_FIP', 'steamer_ERA'): out[c] = out[c].round(2)
both = out.playerid.isin(E0.index)
chk = out[both].set_index('playerid')
print('pitchers', len(out), '(old', len(E0), '); new rows', (~both).sum(), '; dropped', (~E0.index.isin(out.playerid)).sum())
print('Stuff+_reg vs old: max |diff|', (chk['Stuff+_reg'] - E0.loc[chk.index, 'Stuff+_reg']).abs().max(), ' Location+:', (chk['Location+_reg'] - E0.loc[chk.index, 'Location+_reg']).abs().max())
mv = chk[chk.Team.fillna('') != E0.loc[chk.index, 'Team'].fillna('')]
print('team changes', len(mv)); print(pd.DataFrame({'Name': mv.Name, 'old': E0.loc[mv.index, 'Team'], 'new': mv.Team, 'dcIP': mv.dc_IP}).to_string())
out.to_csv(os.path.join(PIT, 'bdl_pitcher_era_2027.csv'), index=False)
