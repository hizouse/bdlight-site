"""Apply hit_movers.json to projections_h, Rankings, FT Hitters; update bdl_site_values.csv. (Pattern of tools/bdl/refresh_projections.py.)"""
import re, json, unicodedata, numpy as np, pandas as pd
SITE = '/home/claude/bdlight-site'; DAY = 'Dec 1'
norm = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower())
H = {int(k): v for k, v in json.load(open('/home/claude/proj/hit_movers.json')).items()}
S6 = {int(x['xMLBAMID']): x for x in json.load(open('/home/claude/proj/bat_steamer600.json')) if x.get('xMLBAMID')}
def cd(f):
    h = open(f'{SITE}/{f}', encoding='utf-8').read(); mc = re.search(r'const C=(\[.*?\]);\n', h, re.S); md = re.search(r'const D=(\[.*?\]);\n', h, re.S)
    return h, json.loads(mc.group(1)), json.loads(md.group(1)), md
h, C, D, md = cd('projections_h.html'); ix = {c['n']: i for i, c in enumerate(C)}
key = {}; done = []
for r in D:
    nm = r[ix['Player']]
    for m, v in H.items():
        if norm(v['Player']) == norm(nm) and r[ix['BDL OBP']] is not None and np.isclose(r[ix['BDL OBP']], v['oOBP']) and np.isclose(r[ix['BDL SLG']], v['oSLG']):
            old_t = r[ix['Team']] or ''
            so, ss = r[ix['Stmr OBP']], r[ix['Stmr SLG']]
            if v.get('keep_steamer'): pass                                                                      # Steamer already uses this park
            elif v['sTeam'] == v['new'] and v['sOBP'] is not None: so, ss = v['sOBP'], v['sSLG']              # Steamer already has him on the new team
            else: so, ss = round(so * v['OBP'] / v['oOBP'], 3), round(ss * v['SLG'] / v['oSLG'], 3)         # same park swap applied to Steamer
            r[ix['Team']] = v['new']; r[ix['Stmr OBP']], r[ix['Stmr SLG']], r[ix['Stmr OPS']] = so, ss, round(so + ss, 3)
            r[ix['BDL OBP']], r[ix['BDL SLG']], r[ix['BDL OPS']] = v['OBP'], v['SLG'], round(v['OBP'] + v['SLG'], 3)
            lo, ls = round((so + v['OBP']) / 2, 3), round((ss + v['SLG']) / 2, 3)
            r[ix['Blend OBP']], r[ix['Blend SLG']], r[ix['Blend OPS']] = lo, ls, round(lo + ls, 3); r[ix['Δ OPS']] = round(lo + ls - so - ss, 3)
            key[(nm, old_t)] = (v['new'], lo, ls); done.append(m)
print('projections rows updated', len(done), 'of', len(H), [v['Player'] for m, v in H.items() if m not in done])
D.sort(key=lambda r: -r[ix['Blend OPS']]); [r.__setitem__(ix['Rk'], i + 1) for i, r in enumerate(D)]
h = h[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[md.end(1):]
h = re.sub(r'Built (Nov|Dec) \d+, 2026', f'Built {DAY}, 2026', h); open(f'{SITE}/projections_h.html', 'w', encoding='utf-8').write(h)
for f in ('scoresheet.html', 'scoresheet_ft_hitters.html'):
    h, C, D, md = cd(f); ix = {c['n']: i for i, c in enumerate(C)}; n = 0
    for r in D:
        pos, nm = r[ix['Player']].split(' ', 1); k = (nm, r[ix['Team']] or '')
        if k in key:
            t, lo, ls = key[k]; r[ix['Team']] = t; r[ix['OBP']] = lo; r[ix['SLG']] = ls; r[ix['OPS']] = round(lo + ls, 3)
            r[ix['Adj OPS']] = round(r[ix['OPS']] + (r[ix['SB adj']] or 0) + (r[ix['Def adj']] or 0), 3); n += 1
    rep = {}
    for p in ('C', '1B', '2B', '3B', 'SS', 'OF'):
        v = sorted((r[ix['Adj OPS']] for r in D if r[ix['Pos']] == p), reverse=True); rep[p] = v[min(61 if p == 'OF' else 21, len(v)) - 1]
    rep['DH'] = rep['1B']
    for r in D: r[ix['VORP 20']] = round(r[ix['Adj OPS']] - rep[r[ix['Pos']]], 3)
    pc = {}
    for i, r in enumerate(sorted(D, key=lambda r: -r[ix['Adj OPS']])):
        r[ix['Rk']] = i + 1; pc[r[ix['Pos']]] = pc.get(r[ix['Pos']], 0) + 1; r[ix['Pos Rk']] = pc[r[ix['Pos']]]
    h = h[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[md.end(1):]
    h = re.sub(r'Rankings built (Nov|Dec) \d+, 2026', f'Rankings built {DAY}, 2026', h)
    open(f'{SITE}/{f}', 'w', encoding='utf-8').write(h); print(f, 'lines updated', n)
V = pd.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv')
for m, v in H.items():
    V.loc[V.mlbam == m, ['OBP', 'SLG']] = [v['OBP'], v['SLG']]
V.to_csv(f'{SITE}/tools/bdl/bdl_site_values.csv', index=False)
