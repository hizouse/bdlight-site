"""Squared-up %: reliability by odd/even days, 1st/2nd half (All-Star break), and year to year, 2024-26; other stats for comparison."""
import glob, numpy as np, pandas as pd
ASB = {2024: '2024-07-16', 2025: '2025-07-15', 2026: '2026-07-14'}; SW = ['swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt', 'bunt_foul_tip']
c = ['game_pk', 'at_bat_number', 'pitch_number', 'game_type', 'game_date', 'batter', 'description', 'zone', 'release_speed', 'launch_speed', 'launch_speed_angle', 'bat_speed']; D = []
for y in ASB:
    d = pd.concat([pd.read_pickle(f)[c] for f in sorted(glob.glob(f'sc/{y}_*.pkl'))], ignore_index=True); d = d[(d.game_type == 'R') & d.description.isin(SW[:5])].drop_duplicates(c[:3])
    for k in c[7:]: d[k] = pd.to_numeric(d[k], errors='coerce').astype(float)
    d['Y'] = y; dt = pd.to_datetime(d.game_date); d['half2'] = (dt >= ASB[y]).astype(int); d['odd'] = (dt.dt.dayofyear % 2).astype(int)
    q = d.groupby('batter').bat_speed.transform(lambda v: v.quantile(.1)); d['comp'] = d.bat_speed.notna() & ((d.bat_speed >= q) | ((d.bat_speed >= 60) & (d.launch_speed >= 90)))
    d['con'] = d.comp & d.description.isin(['foul', 'foul_tip', 'hit_into_play']); d['sq'] = d.comp & (d.description == 'hit_into_play') & (d.launch_speed / (1.23 * d.bat_speed + .2116 * d.release_speed) >= .8); D.append(d)
d = pd.concat(D); d['wh'] = d.description.str.startswith('swinging') | (d.description == 'foul_tip'); d['zs'] = d.zone.between(1, 9); d['bip'] = (d.description == 'hit_into_play') & d.launch_speed.notna()
def tab(d, by):
    k = ['batter'] + by; g = lambda m, v: d[m].groupby(k)[v]; s = pd.DataFrame({'pit': d.groupby(k).size()})
    s['n_sqc'] = g(d.con, 'sq').size(); s['Squared-up % (per contact)'] = g(d.con, 'sq').mean(); s['n_sqs'] = g(d.comp, 'sq').size(); s['Squared-up % (per swing)'] = g(d.comp, 'sq').mean()
    b3 = d.comp & (d.description == 'hit_into_play'); s['n_sqb'] = g(b3, 'sq').size(); s['Squared-up % (balls in play only)'] = g(b3, 'sq').mean(); s['n_bs'] = s.n_sqs; s['Bat speed'] = g(d.comp, 'bat_speed').mean(); s['n_zc'] = g(d.zs, 'wh').size(); s['Z-contact %'] = 1 - g(d.zs, 'wh').mean()
    d2 = d.assign(b6=d.launch_speed_angle == 6); s['n_ev'] = g(d.bip, 'launch_speed').size(); s['EV90'] = g(d.bip, 'launch_speed').quantile(.9); s['n_br'] = s.n_ev; s['Barrel %'] = d2[d.bip].groupby(k).b6.mean(); return s
M = {'Squared-up % (balls in play only)': 'n_sqb', 'Squared-up % (per contact)': 'n_sqc', 'Squared-up % (per swing)': 'n_sqs', 'Z-contact %': 'n_zc', 'EV90': 'n_ev', 'Barrel %': 'n_br', 'Bat speed': 'n_bs'}
full = tab(d, ['Y'])
for y in ASB:
    v = pd.read_csv(f'/home/claude/proj/raw/sv_bat_{y}.csv', encoding='utf-8-sig').set_index('id'); f = full.xs(y, level='Y').join(v[['squared_up_per_bat_contact', 'squared_up_per_swing', 'contact']], how='inner'); f = f[f.contact >= 200]
    print(y, f'vs Savant (n {len(f)}): per contact r {f['Squared-up % (per contact)'].corr(f.squared_up_per_bat_contact):.3f}, mean {f['Squared-up % (per contact)'].mean():.3f}/{f.squared_up_per_bat_contact.mean():.3f}; per swing r {f['Squared-up % (per swing)'].corr(f.squared_up_per_swing):.3f}')
ok = full[full.pit >= 500].index                                     # 500+ swings in the season: regulars
rng = np.random.default_rng(0); R = {}
def corr(A, B, m, grp):
    x = pd.DataFrame({'a': A[m], 'b': B[m], 'na': A[M[m]], 'nb': B[M[m]], 'g': grp}).dropna(); x['a'] -= x.groupby('g').a.transform('mean'); x['b'] -= x.groupby('g').b.transform('mean'); r = x.a.corr(x.b); v = x[['a', 'b']].values
    bs = [np.corrcoef(v[rng.integers(0, len(v), len(v))].T)[0, 1] for _ in range(1000)]; n = 2 / (1 / x.na + 1 / x.nb).mean(); return r, np.percentile(bs, 5), np.percentile(bs, 95), len(x), n
oe, hf = tab(d, ['Y', 'odd']), tab(d, ['Y', 'half2']); half = lambda t, i, nm: t.xs(i, level=nm)
keep = [i for i in ok if (i in half(hf, 0, 'half2').index and i in half(hf, 1, 'half2').index and min(half(hf, 0, 'half2').pit[i], half(hf, 1, 'half2').pit[i]) >= 200)]; print('hitter-seasons used for both split tests', len(keep))
a, b_ = half(oe, 0, 'odd').loc[keep], half(oe, 1, 'odd').loc[keep]; h1, h2 = half(hf, 0, 'half2').loc[keep], half(hf, 1, 'half2').loc[keep]; ys = pd.Series([i[1] for i in keep], index=a.index)
p = [i for i in ok if i[1] < 2026 and (i[0], i[1] + 1) in set(ok)]; y1 = full.loc[p]; y2 = full.loc[[(i[0], i[1] + 1) for i in p]]; y2.index = y1.index; yg = pd.Series([i[1] for i in p], index=y1.index)
rows = []
for m in M:
    A, B, C = corr(a, b_, m, ys), corr(h1, h2, m, ys), corr(y1, y2, m, yg); f = lambda t: f'{t[0]:.2f} ({t[1]:.2f}-{t[2]:.2f})'; rows.append({'stat': m, 'odd/even': f(A), '1st/2nd half': f(B), 'year to year': f(C), 'n split': A[3], 'n yrs': C[3], 'sample per half': round(A[4]), 'half-signal at': round(A[4] * (1 - A[0]) / A[0]), 'from halves': round(B[4] * (1 - B[0]) / B[0])})
print(pd.DataFrame(rows).to_string(index=False))
for nm, s1, s2, g_ in (('halves by season', h1, h2, ys), ('years', y1, y2, yg)): print(nm, {m: [round(s1[m][g_ == y].corr(s2[m][g_ == y]), 2) for y in sorted(set(g_))] for m in list(M)[:4]})

V = {y: pd.read_csv(f'/home/claude/proj/raw/sv_bat_{y}.csv', encoding='utf-8-sig').set_index('id') for y in ASB}
for a_, c_ in ((2024, 2025), (2025, 2026)):
    j = V[a_].join(V[c_], rsuffix='_n', how='inner'); j = j[(j.contact >= 300) & (j.contact_n >= 300)]; print(f'Savant leaderboard {a_}->{c_} (n {len(j)}): per contact {j.squared_up_per_bat_contact.corr(j.squared_up_per_bat_contact_n):.2f}, per swing {j.squared_up_per_swing.corr(j.squared_up_per_swing_n):.2f}, bat speed {j.avg_bat_speed.corr(j.avg_bat_speed_n):.2f}')
m = 'Squared-up % (per contact)'
for lo, hi in ((60, 120), (120, 180), (180, 250), (250, 400)):
    out = []
    for t, nm in ((oe, 'odd'), (hf, 'half2')):
        A, B = half(t, 0, nm), half(t, 1, nm); i = A.index.intersection(B.index); x = pd.DataFrame({'a': A[m][i], 'b': B[m][i], 'n': 2 / (1 / A.n_sqc[i] + 1 / B.n_sqc[i])}); x = x[x.n.between(lo, hi)]; g_ = [k[1] for k in x.index]; out.append(f"{nm}: r {(x.a - x.a.groupby(g_).transform('mean')).corr(x.b - x.b.groupby(g_).transform('mean')):.2f} (n {len(x)})")
    print(f'{lo}-{hi} contacts per half:', '; '.join(out))
