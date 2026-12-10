import numpy as np, pandas as pd
SW = {'swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt', 'bunt_foul_tip'}
TK = {'ball', 'called_strike', 'blocked_ball', 'hit_by_pitch'}
def dv(d, step=0.2, minn=15, cnt=True, bunts=True, denom='choice', mirror=True, xr=(-2, 2), zr=(0.5, 4.5), auto=False, retq=False):
    q = d[d.plate_x.notna() & d.plate_z.notna() & d.delta_run_exp.notna()].copy()
    sw = q.description.isin(SW if bunts else SW - {'foul_bunt', 'missed_bunt', 'bunt_foul_tip'}); tk = q.description.isin(TK | ({'automatic_ball', 'automatic_strike'} if auto else set()))
    if not bunts: q = q[~q.description.isin({'foul_bunt', 'missed_bunt', 'bunt_foul_tip'}) & ~(q.events.fillna('').str.contains('bunt'))]; sw = sw[q.index]; tk = tk[q.index]
    q['sw'] = sw; q['tk'] = tk; q = q[q.sw | q.tk]
    x = np.where(q.stand == 'L', -q.plate_x, q.plate_x) if mirror else q.plate_x
    nx = int(round((xr[1] - xr[0]) / step)); nz = int(round((zr[1] - zr[0]) / step))
    q['bx'] = np.clip(np.floor((x - xr[0]) / step), 0, nx - 1).astype(int); q['bz'] = np.clip(np.floor((q.plate_z - zr[0]) / step), 0, nz - 1).astype(int)
    q['c'] = (q.balls.clip(0, 3) * 3 + q.strikes.clip(0, 2)).astype(int) if cnt else 0
    key = ['bx', 'bz', 'c']
    g = q.groupby(key); allm = g.delta_run_exp.mean().rename('va')
    s = q[q.sw].groupby(key).delta_run_exp.agg(['mean', 'size']).rename(columns={'mean': 'vs', 'size': 'ns'})
    t = q[q.tk].groupby(key).delta_run_exp.agg(['mean', 'size']).rename(columns={'mean': 'vt', 'size': 'nt'})
    b = pd.concat([allm, s, t], axis=1); b.loc[b.ns.fillna(0) < minn, 'vs'] = b.va; b.loc[b.nt.fillna(0) < minn, 'vt'] = b.va
    q = q.join(b, on=key); q['dv'] = np.where(q.sw, q.vs, q.vt) - q.va
    if retq: return q
    n = q.groupby('batter').size() if denom == 'choice' else d.groupby('batter').size()
    return pd.DataFrame({'dv': q.groupby('batter').dv.sum() / n * 100, 'sw': q[q.sw].groupby('batter').dv.sum() / n * 100, 'tk': q[q.tk].groupby('batter').dv.sum() / n * 100})
def dv2(d, xs=0.25, zs=0.1, x0=-2.5, z0=-1.5, minn=1, cnt=True, bunts=True, mirror=True, retq=False, zmode='pct', denom='choice', clip=True):
    q = d[d.plate_x.notna() & d.plate_z.notna() & d.delta_run_exp.notna() & d.sz_top.notna()].copy()
    q['sw'] = q.description.isin(SW); q['tk'] = q.description.isin(TK)
    if not bunts: q = q[~q.description.isin({'foul_bunt', 'missed_bunt', 'bunt_foul_tip'})]
    q = q[q.sw | q.tk]
    x = np.where(q.stand == 'L', -q.plate_x, q.plate_x) if mirror else q.plate_x.values
    z = (q.plate_z - q.sz_bot) / (q.sz_top - q.sz_bot) if zmode == 'pct' else q.plate_z
    q['bx'] = np.floor((x - x0) / xs).astype(int); q['bz'] = np.floor((z - z0) / zs).astype(int)
    if clip: q['bx'] = q.bx.clip(0, int(round(-2 * x0 / xs)) - 1); q['bz'] = q.bz.clip(0, int(round((2.5 - z0) / zs)))
    q['c'] = (q.balls.clip(0, 3) * 3 + q.strikes.clip(0, 2)).astype(int) if cnt else 0
    key = ['bx', 'bz', 'c']; allm = q.groupby(key).delta_run_exp.mean().rename('va')
    s = q[q.sw].groupby(key).delta_run_exp.agg(['mean', 'size']).rename(columns={'mean': 'vs', 'size': 'ns'})
    t = q[q.tk].groupby(key).delta_run_exp.agg(['mean', 'size']).rename(columns={'mean': 'vt', 'size': 'nt'})
    b = pd.concat([allm, s, t], axis=1); b.loc[b.ns.fillna(0) < minn, 'vs'] = b.va; b.loc[b.nt.fillna(0) < minn, 'vt'] = b.va
    q = q.join(b, on=key); q['dv'] = np.where(q.sw, q.vs, q.vt) - q.va
    if retq: return q
    n = q.groupby('batter').size()
    return pd.DataFrame({'dv': q.groupby('batter').dv.sum() / n * 100, 'sw': q[q.sw].groupby('batter').dv.sum() / n * 100, 'tk': q[q.tk].groupby('batter').dv.sum() / n * 100})
