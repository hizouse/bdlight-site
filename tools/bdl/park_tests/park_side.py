"""Savant 3-yr park factors by component, overall and by batter side; regress the side-specific part toward the overall factor -> data/pf_side.pkl"""
import re, json, numpy as np, pandas as pd, sys; sys.path.insert(0, 'scripts')
src = open('scripts/build_data.py').read(); exec(src[src.index('CLUB = {'):src.index("rows = []\nfor y in range(2015, 2027):\n    h = open")])
C = {'obp': 'index_obp', '1b': 'index_1b', '2b': 'index_2b', '3b': 'index_3b', 'hr': 'index_hr', 'bb': 'index_bb', 'so': 'index_so'}
rd = lambda f: json.loads(re.search(r'var data = (\[.*?\]);', open(f).read(), re.S).group(1)); rows = []
for y in range(2015, 2027):
    for sd in ('', 'L', 'R'):
        for r in rd(f'raw/svpf_{y}{sd}.html'):
            rows.append(dict(pfyear=y, Team=CLUB[r['name_display_club']], venue=r['venue_id'], side=sd or 'A', n=float(r['n_pa']), **{c: float(r[k]) / 100 for c, k in C.items()}))
for y, rl, club, sh in ((2025, 1, 'Athletics', .5), (2026, 2, 'Athletics', .75), (2025, 1, 'Rays', .5)):
    x = [q for q in rd(f'raw/svpf_{y}_r{rl}.html') if q['name_display_club'] == club][0]
    for sd in 'ALR': rows.append(dict(pfyear=y, Team=CLUB[club], venue=x['venue_id'], side=sd, n=float(x['n_pa']), **{c: 1 + sh * (float(x[k]) / 100 - 1) for c, k in C.items()}))
P = pd.DataFrame(rows); W = P.pivot_table(index=['pfyear', 'Team', 'venue'], columns='side', values=list(C)).reset_index(); W.columns = [a + (f'_{b}' if b else '') for a, b in W.columns]
slg = lambda s: .40 * W[f'1b_{s}'] + .21 * W[f'2b_{s}'] + .02 * W[f'3b_{s}'] + .37 * W[f'hr_{s}']
for s in 'ALR': W[f'slg_{s}'] = slg(s)
# reliability of (side - overall): same venue, windows three years apart (no shared seasons)
A = W.merge(W.assign(pfyear=W.pfyear - 3), on=['pfyear', 'Team', 'venue'], suffixes=('', '_n')); w = {}
print('comp   SD of side gap   later-window slope (share kept)   r      n')
for c in list(C) + ['slg']:
    x = np.r_[A[f'{c}_L'] - A[f'{c}_A'], A[f'{c}_R'] - A[f'{c}_A']]; y = np.r_[A[f'{c}_L_n'] - A[f'{c}_A_n'], A[f'{c}_R_n'] - A[f'{c}_A_n']]
    b = (x * y).sum() / (x * x).sum(); w[c] = float(np.clip(b, 0, 1)); print(f'{c:5s} {x.std():.3f}            {b:.2f}                              {np.corrcoef(x, y)[0,1]:.2f}  {len(x)}')
for c in w:
    for s in 'LR': W[f'{c}_{s}'] = W[f'{c}_A'] + w[c] * (W[f'{c}_{s}'] - W[f'{c}_A'])
    W[f'{c}_S'] = .7 * W[f'{c}_L'] + .3 * W[f'{c}_R']
for s in 'LRS': W[f'slg_{s}'] = slg(s)
W.to_pickle('data/pf_side.pkl'); q = W[W.pfyear == 2026].copy(); q['gap'] = q.slg_L - q.slg_R
print(q.sort_values('gap')[['Team', 'slg_A', 'slg_L', 'slg_R', 'hr_A', 'hr_L', 'hr_R', 'obp_L', 'obp_R', 'gap']].round(3).iloc[[0,1,2,3,4,-5,-4,-3,-2,-1]].to_string(index=False)); print(q[q.Team.isin(['NYY', 'BOS'])][['Team', 'slg_L', 'slg_R', 'hr_L', 'hr_R', 'obp_L', 'obp_R']].round(3))
