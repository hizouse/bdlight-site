"""Expand the Rankings page (scoresheet.html) to every hitter with blend OPS > .700 or projected range >= +.02 vs position average.
Also adds new players missing from projections_h.html (so refresh_projections.py can match every Rankings row)."""
import sys, re, json, glob, html as H, unicodedata, collections, pandas as pd, numpy as np
sys.path.insert(0, '/home/claude/rk'); sys.path.insert(0, '/home/claude/bdlight-site/tools/bdl')
from boardlib import cd
from pos import positions, B, S6
from rng import erradj
sys.path.insert(0, '/home/claude/bdlight-site/tools/bdl/ranges')
from combined_range import combined, AVG
rng = lambda m, p: combined(m, p)[0]
from errmodel import G as EG, lg as ELG
import cat as CAT
SITE = '/home/claude/bdlight-site'
def norm(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\(.*?\)', '', x); x = re.sub(r'\b(jr|sr|ii|iii)\b\.?', '', x)
    return re.sub(r'[^a-z]', '', x)
_c = pd.read_pickle('U.pkl')
ADD = [683766, 672724, 694376, 669369, 696135]
cand = pd.DataFrame([dict(mlbam=m, name=_c.loc[m, 'PlayerName'], OBP=_c.loc[m, 'bOBP'], SLG=_c.loc[m, 'bSLG']) for m in ADD])
# ---- ages (Chadwick, age on June 30 2027) ----
ppl = pd.concat([pd.read_csv(x, usecols=['key_mlbam', 'birth_year', 'birth_month', 'birth_day'], low_memory=False) for x in glob.glob('chad/people-*.csv')])
ppl = ppl.dropna(subset=['key_mlbam', 'birth_year']).astype({'key_mlbam': int}).drop_duplicates('key_mlbam').set_index('key_mlbam')
def age(m):
    if m not in ppl.index: return int(B.loc[m, 'age']) + 1 if m in B.index else None
    b = ppl.loc[m]; y, mo, d = int(b.birth_year), int(b.birth_month) if pd.notna(b.birth_month) else 7, int(b.birth_day) if pd.notna(b.birth_day) else 1
    return 2027 - y - ((mo, d) > (6, 30))
# ---- bats ----
bats = {}
for y in range(2019, 2027):
    d = json.load(open(f'/home/claude/pit/raw/fg_bat_{y}.json')); d = d['data'] if isinstance(d, dict) else d
    for r in d:
        if r.get('xMLBAMID') and r.get('Bats'): bats[int(r['xMLBAMID'])] = {'B': 'S'}.get(r['Bats'], r['Bats'])
bats.update({703637: 'L', 702278: 'L'})   # prospects with no MLB at-bats (MLB.com bio)
def lr(m):
    if m in bats: return bats[m]
    if m in B.index and B.loc[m, 'h'] in ('L', 'R', 'B'): return {'B': 'S'}.get(B.loc[m, 'h'], B.loc[m, 'h'])
    return None
# ---- platoon ----
PL = {int(r.MLBAM): {k: int(getattr(r, k)) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')} for r in pd.read_csv(f'{SITE}/tools/platoon/ss_platoon_projection_2027.csv').itertuples()}
RK = {r.bats: {k: int(getattr(r, k)) for k in ('OBvR', 'SLvR', 'OBvL', 'SLvL')} for r in pd.read_csv(f'{SITE}/tools/platoon/ss_platoon_rookie_ratings.csv').itertuples()}
# ---- RosterResource roles from the Depth Charts page ----
dh = open(f'{SITE}/scoresheet_depth.html').read(); roles = {}
for tb in re.findall(r'<h2>Lineups and benches</h2><div class="wrap"><table class="dc[^"]*"><thead><tr>(.*?)</tr></thead><tbody>(.*?)</tbody>', dh, re.S):
    heads = re.findall(r'<th[^>]*>(.*?)</th>', tb[0])
    for tr in re.findall(r'<tr>(.*?)</tr>', tb[1], re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        if len(tds) != len(heads): continue
        team = re.sub(r'<[^>]+>', '', tds[0]).strip()
        for hname, td in zip(heads[1:], tds[1:]):
            for cls, nm, small in re.findall(r'<span class="p( vs[rl])?"[^>]*>(.*?)(?: <small>(.*?)</small>)?</span>', td):
                lineup = not hname.startswith('Bench'); p = cls.strip()
                role = 'F' if lineup and not p else 'S' if lineup and p == 'vsr' else 'H' if not lineup and p == 'vsl' else None
                if role: roles[(team, norm(H.unescape(nm)))] = role; roles.setdefault(('*', norm(H.unescape(nm))), set()).add(role) if False else None
byname = collections.defaultdict(set)
for (t, n), r in roles.items(): byname[n].add(r)
def rrole(name, team):
    k = norm(name)
    if (team, k) in roles: return roles[(team, k)]
    s = byname.get(k, set()); return next(iter(s)) if len(s) == 1 else ''
# ---- pages ----
rh = open(f'{SITE}/scoresheet.html').read(); C, D, ix = cd(rh)
DROP = {'Jared Oliva', 'Kenedy Corona'}; n0 = len(D); D[:] = [r for r in D if r[ix['Player']].split(' ', 1)[1] not in DROP]; print('dropped', n0 - len(D))
ph = open(f'{SITE}/projections_h.html').read(); PC, PD, pix = cd(ph)
# validate role parse against existing rows
bad=[(r[ix['Player']],r[ix['Team']],r[ix['RR']],rrole(r[ix['Player']].split(' ', 1)[1], r[ix['Team']])) for r in D if rrole(r[ix['Player']].split(' ', 1)[1], r[ix['Team']]) != (r[ix['RR']] or '')]; print(bad)
ok = sum((rrole(r[ix['Player']].split(' ', 1)[1], r[ix['Team']]) == (r[ix['RR']] or '')) for r in D); print('RR parse matches existing', ok, 'of', len(D))
pjn = {(norm(r[pix['Player']]), r[pix['Team']] or ''): r for r in PD}; pjname = collections.defaultdict(list)
for r in PD: pjname[norm(r[pix['Player']])].append(r)
SBf = lambda sb, cs: round(max(0.0, 0.00109444 * sb - 0.00229229 * cs - 0.00434729), 4)
new_rows, new_pj = [], []
for c in cand.itertuples():
    m = c.mlbam; s = S6.loc[m]; team = '' if pd.isna(s.Team) else s.Team
    pr = pjn.get((norm(c.name), team)) or (pjname[norm(c.name)][0] if len(pjname[norm(c.name)]) == 1 else None)
    name = pr[pix['Player']] if pr else c.name
    if pr: team = pr[pix['Team']] or ''
    ps = positions(m); a = age(m); b = lr(m); sb, cs = int(round(s.SB)), int(round(s.CS)); sba = SBf(sb, cs)
    p = PL.get(m) or RK['B' if b == 'S' else (b or 'R')]
    role = rrole(name, team)
    for P in ps:
        rng_ = ea = dfa = csb = ccs = cdef = None
        if P in AVG:
            rng_ = rng(m, P); ea = erradj(m, P); dfa = round(0.54 * (rng_ - AVG[P] + ea), 3)
        elif P == 'C':
            K = CAT.feats(pd.DataFrame({'mlbam': [m]})).iloc[0]
            sbr = 9 * K.cSB / K.cInn if K.cInn > 0 else np.nan; csr = K.cCS / (K.cSB + K.cCS) if (K.cSB + K.cCS) > 0 else np.nan
            nl = 1 if K.lg == 'NL' else 0
            osb = K.osb if pd.notna(K.osb) else (0.75 if nl else 0.72); ocs = K.ocs if pd.notna(K.ocs) else 0.21
            if pd.notna(sbr) and K.cInn >= 300:
                csb = round(min(max(0.208 - 0.053 * nl + 0.358 * osb + 0.096 * ocs + 0.343 * sbr - 0.036 * csr, 0.40), 0.95), 2)
                ccs = round(-0.013 + 0.002 * nl + 0.033 * osb + 0.299 * ocs + 0.073 * sbr + 0.35 * csr, 2)
            else: csb, ccs = round(osb, 2), round(ocs, 2)
            cdef = round(0.016587 - 0.094735 * csb + 0.237776 * ccs, 3)
            q = EG[(EG.mlbam == m) & (EG.P == 'C')]; W = {2024: 1, 2025: 2, 2026: 3}
            we = sum(W.get(y, 0) * e for y, e in zip(q.y, q.E)); wc = sum(W.get(y, 0) * x for y, x in zip(q.y, q.Ch))
            rt = (we + 7000 * ELG.rate['C']) / (wc + 7000); ea = round(-0.7 * (rt - ELG.rate['C']) * ELG.chpg['C'], 3)
            dfa = round(cdef + ea, 3)
        ops = round(c.OBP + c.SLG, 3); adj = round(ops + sba + (dfa or 0), 3)
        dr, dl = (p['OBvR'] + p['SLvR']) / 1000, (p['OBvL'] + p['SLvL']) / 1000
        row = [None] * len(C)
        vals = {'Rk': 0, 'Pos Rk': 0, 'Player': f'{P} {name}', 'Team': team, 'Age': a, 'L/R': b, 'Pos': P,
                'Other Pos': ', '.join(x for x in ps if x != P), 'OBP': c.OBP, 'SLG': c.SLG, 'OPS': ops,
                'ORvR': round(ops + dr, 3), 'ORvL': round(ops + dl, 3), 'SB': sb, 'CS': cs, 'SB adj': sba,
                'Proj Rng': rng_, 'Err adj': ea, 'Def adj': dfa, 'Adj OPS': adj, 'TRvR': round(adj + dr, 3), 'TRvL': round(adj + dl, 3),
                'VORP 20': 0, 'C SB': csb, 'C CS': ccs, 'C def': cdef, 'OBvR': p['OBvR'], 'SLvR': p['SLvR'], 'OBvL': p['OBvL'], 'SLvL': p['SLvL'], 'RR': role}
        for k, v in vals.items(): row[ix[k]] = v
        new_rows.append(row)
    if not pr:   # projections page row
        so, ss_ = round(float(s.OBP), 3), round(float(s.SLG), 3)
        bo, bs = round(2 * c.OBP - so, 3), round(2 * c.SLG - ss_, 3)
        import pandas as _p
        V = _p.read_csv(f'{SITE}/tools/bdl/bdl_site_values.csv').drop_duplicates('mlbam').set_index('mlbam'); bo, bs = float(V.loc[m, 'OBP']), float(V.loc[m, 'SLG'])
        r = [None] * len(PC)
        pv = {'Rk': 0, 'Player': name, 'Team': team, 'Age': a, 'Pos': '/'.join(ps), 'Stmr OBP': so, 'Stmr SLG': ss_, 'Stmr OPS': round(so + ss_, 3),
              'BDL OBP': bo, 'BDL SLG': bs, 'BDL OPS': round(bo + bs, 3), 'Blend OBP': c.OBP, 'Blend SLG': c.SLG, 'Blend OPS': ops, 'Δ OPS': round(ops - so - ss_, 3)}
        for k, v in pv.items(): r[pix[k]] = v
        new_pj.append(r)
print('new Rankings lines', len(new_rows), 'new Projections rows', len(new_pj))
print('missing L/R', [r[ix['Player']] for r in new_rows if not r[ix['L/R']]], 'missing age', [r[ix['Player']] for r in new_rows if r[ix['Age']] is None])
D += new_rows
rep = {}
for p in ('C', '1B', '2B', '3B', 'SS', 'OF'):
    v = sorted((r[ix['Adj OPS']] for r in D if r[ix['Pos']] == p), reverse=True); n = 61 if p == 'OF' else 21; rep[p] = v[min(n, len(v)) - 1]
rep['DH'] = rep['1B']
for r in D: r[ix['VORP 20']] = round(r[ix['Adj OPS']] - rep[r[ix['Pos']]], 3)
pc = {}
for i, r in enumerate(sorted(D, key=lambda r: -r[ix['Adj OPS']])):
    r[ix['Rk']] = i + 1; pc[r[ix['Pos']]] = pc.get(r[ix['Pos']], 0) + 1; r[ix['Pos Rk']] = pc[r[ix['Pos']]]
D.sort(key=lambda r: r[ix['Rk']])
print('replacement', rep, 'total lines', len(D), 'hitters', len({r[ix['Player']].split(' ', 1)[1] + '|' + r[ix['Team']] for r in D}))
md = re.search(r'const D=(\[.*?\]);\n', rh, re.S); rh = rh[:md.start(1)] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + rh[md.end(1):]
open(f'{SITE}/scoresheet.html', 'w').write(rh)
PD[:] = [r for r in PD if r[pix['Player']] != 'Kenedy Corona']; PD += new_pj; PD.sort(key=lambda r: -r[pix['Blend OPS']]); [r.__setitem__(pix['Rk'], i + 1) for i, r in enumerate(PD)]
md = re.search(r'const D=(\[.*?\]);\n', ph, re.S); ph = ph[:md.start(1)] + json.dumps(PD, ensure_ascii=False, separators=(',', ':')) + ph[md.end(1):]
open(f'{SITE}/projections_h.html', 'w').write(ph)

