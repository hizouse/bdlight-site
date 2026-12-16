"""Next-season xwOBA (300+ PA in Y+1) by season-Y PA bucket: H+, H+ with DV', xwOBA. Y = 2024, 2025 (full bat tracking)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus'); import build_year as B; from pers3 import prior, score
RAW = '/home/claude/proj/raw'; parts = []
for Y in (2024, 2025):
    S = B.build(Y, minp=1)
    nosq = S.Contact.isna(); S.loc[nosq, 'Contact'] = S.zZcon[nosq]
    S['H'] = S.Decisions + 2 * S.Contact + 3 * S.Power
    s = score(Y, prior(Y), 1000, 'cap'); S['dvp'] = S.dv + (s.skill - s.L).reindex(S.index).fillna(0)
    P = S[S.pool == 1]; S['Hp'] = (S.dvp - P.dvp.mean()) / P.dvp.std() + 2 * S.Contact + 3 * S.Power
    nx = pd.read_csv(f'{RAW}/sv_custom_{Y+1}.csv', encoding='utf-8-sig').set_index('player_id')
    S['xw1'] = nx.xwoba; S['pa1'] = nx.pa; S['Y'] = Y; parts.append(S)
A = pd.concat(parts); A = A[(A.pa >= 100) & (A.pa1 >= 300)].dropna(subset=['xw1', 'xwoba', 'H', 'Hp'])
A['bucket'] = (A.pa // 100 * 100).clip(upper=600).astype(int)
def r(g, c): return np.corrcoef(g[c], g.xw1)[0, 1]
rows = []
for b, g in A.groupby('bucket'):
    row = {'PA in Y': f'{b}-{b+99}' if b < 600 else '600+', 'n': len(g), 'n 24/25': f"{(g.Y==2024).sum()}/{(g.Y==2025).sum()}", 'med pitches': int(g.pitches.median())}
    for c, nm in (('xwoba', 'xwOBA'), ('H', 'H+'), ('Hp', "H+ DV'"), ('Power', 'Power'), ('Contact', 'Contact'), ('Decisions', 'Dec')):
        row[nm] = r(g, c)                    # pooled over the two years (both are z-scored within season)
    X = np.column_stack([np.ones(len(g)), g.xwoba, g.H]); bb = np.linalg.lstsq(X, g.xw1, rcond=None)[0]; row['xwOBA+H+'] = np.corrcoef(X @ bb, g.xw1)[0, 1]
    # bootstrap share where H+ beats xwOBA
    rng = np.random.default_rng(0); idx = [rng.integers(0, len(g), len(g)) for _ in range(1000)]
    row['P(H+>xwOBA)'] = np.mean([r(g.iloc[i], 'H') > r(g.iloc[i], 'xwoba') for i in idx])
    rows.append(row)
pd.set_option('display.width', 250); print(pd.DataFrame(rows).round(3).to_string(index=False))
for lab, m in (('100-299', A.pa < 300), ('300+', A.pa >= 300), ('all 100+', A.pa >= 100)):
    g = A[m]; print(lab, len(g), {nm: round(r(g, c), 3) for c, nm in (('xwoba', 'xwOBA'), ('H', 'H+'), ('Hp', "H+ DV'"))})
