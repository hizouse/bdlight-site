"""Dec 24: Tyler Freeman (COL->ATL) and José Tena (WSN->CLE at the Nov build, later re-parked to ATL) had changed teams before the November
BDL build, so they only got the fitted (too weak) park change. Correction = V2 fixed-park model minus V1 on the same inputs (park_tests/). usage: python fix_two.py SITE"""
import re, json, sys, subprocess, copy, pandas as pd
SITE = sys.argv[1]; FIX = {'Tyler Freeman': (671289, -.0063, -.0097), 'José Tena': (677588, -.0019, -.0052)}
def cd(f):
    h = open(f'{SITE}/{f}', encoding='utf-8').read(); C = json.loads(re.search(r'const C=(\[.*?\]);\n', h, re.S).group(1)); m = re.search(r'const D=(\[.*?\]);\n', h, re.S); return h, {c['n']: i for i, c in enumerate(C)}, json.loads(m.group(1)), m
def put(f, h, m, D):
    h = h[:m.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[m.end(1):]; open(f'{SITE}/{f}', 'w', encoding='utf-8').write(h)
    open('/tmp/c.js', 'w').write('\n'.join(re.findall(r'<script>(.*?)</script>', h, re.S))); print(f, 'js', 'ok' if subprocess.run(['node', '--check', '/tmp/c.js']).returncode == 0 else 'ERROR')
V = pd.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv', dtype={'OBP': str, 'SLG': str}); h, ix, D, m = cd('projections_h.html'); new = {}
for r in D:
    if r[ix['Player']] not in FIX: continue
    mid, do, ds = FIX[r[ix['Player']]]; cur = V[V.mlbam == mid].iloc[0]; assert float(cur.OBP) == r[ix['BDL OBP']] and float(cur.SLG) == r[ix['BDL SLG']]
    o, s = round(r[ix['BDL OBP']] + do, 3), round(r[ix['BDL SLG']] + ds, 3); old = r[ix['Blend OPS']]; r[ix['BDL OBP']], r[ix['BDL SLG']], r[ix['BDL OPS']] = o, s, round(o + s, 3)
    lo, ls = round((r[ix['Stmr OBP']] + o) / 2, 3), round((r[ix['Stmr SLG']] + s) / 2, 3); r[ix['Blend OBP']], r[ix['Blend SLG']], r[ix['Blend OPS']] = lo, ls, round(lo + ls, 3); r[ix['Δ OPS']] = round(round(lo + ls, 3) - r[ix['Stmr OPS']], 3)
    V.loc[V.mlbam == mid, ['OBP', 'SLG']] = [str(o), str(s)]; new[r[ix['Player']]] = (lo, ls); print(r[ix['Player']], 'BDL', o, s, 'blend', lo, ls, 'OPS', old, '->', r[ix['Blend OPS']])
assert len(new) == 2; D.sort(key=lambda r: -r[ix['Blend OPS']]); [r.__setitem__(ix['Rk'], i + 1) for i, r in enumerate(D)]; put('projections_h.html', h, m, D); V.to_csv(f'{SITE}/tools/bdl/bdl_site_values.csv', index=False)
for f in ('scoresheet.html', 'scoresheet_ft_hitters.html'):
    h, ix, D, m = cd(f); before = copy.deepcopy(D)
    def rank(D):
        rep = {}
        for p in ('C', '1B', '2B', '3B', 'SS', 'OF'): v = sorted((r[ix['Adj OPS']] for r in D if r[ix['Pos']] == p), reverse=True); rep[p] = v[min(61 if p == 'OF' else 21, len(v)) - 1]
        rep['DH'] = rep['1B']; pc = {}
        for r in D: r[ix['VORP 20']] = round(r[ix['Adj OPS']] - rep[r[ix['Pos']]], 3)
        for i, r in enumerate(sorted(D, key=lambda r: -r[ix['Adj OPS']])): pc[r[ix['Pos']]] = pc.get(r[ix['Pos']], 0) + 1; r[ix['Rk']] = i + 1; r[ix['Pos Rk']] = pc[r[ix['Pos']]]
    rank(D); print(f, 'rows whose ranks/VORP differ before any change:', sum(a != b for a, b in zip(before, D))); n = 0
    for r in D:
        nm = r[ix['Player']].split(' ', 1)[1]
        if nm in new:
            lo, ls = new[nm]; d = round(lo + ls - r[ix['OPS']], 3); r[ix['OBP']], r[ix['SLG']] = lo, ls; n += 1
            for c in ('OPS', 'ORvR', 'ORvL', 'Adj OPS', 'TRvR', 'TRvL'):
                if c in ix: r[ix[c]] = round(r[ix[c]] + d, 3)
    rank(D); print('  lines changed', n, 'other rows shifted', sum(a != b for a, b in zip(before, D)) - n); put(f, h, m, D)
