"""The combined 2027 range projection: friend's formula (OF, and IF with 200+ inn) / v2 model (IF under 200 inn)."""
import json, numpy as np, pandas as pd
AVG = {'1B': 1.85, '2B': 4.25, '3B': 2.65, 'SS': 4.75, 'OF': 2.10}
IF = ['1B', '2B', '3B', 'SS']; OFS = ['LF', 'CF', 'RF']
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DL = sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else os.environ.get('RANGE_DL', '/home/claude/dl')

def season(year):
    rows = []
    for r in json.load(open(f'{DL}/fg_{year}.json'))['data']:
        if r['Pos'] not in IF + OFS or r.get('xMLBAMID') is None: continue
        i = float(r['Inn']); inn = int(i) + round((i - int(i)) * 10) / 3
        rows.append({'mlbam': int(r['xMLBAMID']), 'fgpos': r['Pos'], 'Inn': inn, 'E': float(r['E'] or 0),
                     'DRS': float(r['DRS'] or 0), 'FRV': float(r['FRP'] or 0)})
    f = pd.DataFrame(rows)
    lg = f.groupby('fgpos').apply(lambda g: g.E.sum() / g.Inn.sum())
    f['Eadj'] = f.E - f.fgpos.map(lg) * f.Inn
    return f

def friend(years=(2025, 2026)):
    f = pd.concat([season(y) for y in years]).groupby(['mlbam', 'fgpos'])[['Inn', 'E', 'Eadj', 'DRS', 'FRV']].sum().reset_index()
    fi = f[f.fgpos.isin(IF)].copy()
    fi['outs'] = (fi.DRS + fi.FRV) / 2 / 0.75 + fi.Eadj
    fi['f_range'] = fi.fgpos.map(AVG) + 9 * fi.outs / (fi.Inn + 500)
    fi = fi.rename(columns={'fgpos': 'pos'})[['mlbam', 'pos', 'Inn', 'f_range']]
    fo = f[f.fgpos.isin(OFS)].copy(); g9 = fo.Inn / 9
    shift = np.where(fo.fgpos == 'CF', 0.05, -0.03)
    fo['outs'] = (fo.FRV + fo.DRS + 0.9 * g9 * shift) / 2 / 0.9 + fo.Eadj
    cf = fo.fgpos == 'CF'
    fo.loc[cf, 'outs'] = (fo.outs[cf] - 0.05 * g9[cf]) / 1.4 + 0.05 * g9[cf]
    fo['CFinn'] = np.where(cf, fo.Inn, 0)
    fo = fo.groupby('mlbam')[['Inn', 'CFinn', 'outs']].sum().reset_index()
    tgt = 2.07 + 0.08 * (fo.CFinn + 60) / (fo.Inn + 160)
    fo['f_range'] = (2.10 * fo.Inn / 9 + fo.outs + tgt * 500 / 9) / (fo.Inn / 9 + 500 / 9)
    fo['pos'] = 'OF'
    return pd.concat([fi, fo[['mlbam', 'pos', 'Inn', 'f_range']]]).set_index(['mlbam', 'pos'])

def ranges2026():
    s = pd.read_csv(f'{DL}/BL_Players_2026.tsv', sep='\t'); s = s[s.MLBAM.notna()].drop_duplicates('MLBAM')
    out = {}
    for r in s.to_dict('records'):
        for p in AVG:
            if pd.notna(r.get(p)) and str(r[p]).strip() != '': out[(int(r['MLBAM']), p)] = float(r[p])
    return out

def v2_table():   # v2 model projections (fit Nov 2026 on 2026 ranges; see README), one row per player-position
    d = pd.read_csv(f'{HERE}/v2_2027.csv').rename(columns={'v2_2027': '2027 projection'})
    return d.set_index(['mlbam', 'pos'])

FR, R26, V2 = friend(), ranges2026(), v2_table()

def combined(m, p):
    """Returns (range, source)."""
    prev = R26.get((m, p))
    inn = float(FR.loc[(m, p), 'Inn']) if (m, p) in FR.index else 0.0
    if p == 'OF' or inn >= 200:
        if (m, p) in FR.index: x = float(FR.loc[(m, p), 'f_range']); src = 'friend'
        else: x = 2.07 + 0.08 * 60 / 160 if p == 'OF' else AVG[p]; src = 'no inn'
        if prev is not None: x = min(max(x, prev - 0.07), prev + 0.07)
        return round(x + 1e-9, 2), src
    if (m, p) in V2.index and V2.loc[(m, p), '2027 projection'] is not None:
        return round(float(V2.loc[(m, p), '2027 projection']), 2), 'v2'
    return AVG[p], 'no inn'

if __name__ == '__main__':
    # usage: python3 combined_range.py DL_DIR MLBAM POS [MLBAM POS ...]
    #   DL_DIR holds fg_2025.json, fg_2026.json (FanGraphs fielding leaderboards, all positions, qual=0) and BL_Players_2026.tsv
    a = sys.argv[2:]
    for m, p in zip(a[::2], a[1::2]): print(m, p, *combined(int(m), p))
