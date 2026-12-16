"""Rebuild the MLB H+ / Decisions / Contact / Power page tables for one season from Statcast pitches + Savant leaderboards.
Method reconstructed to match the live 2026 pages (see validate output)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/hplus')
from base import load, names, SWING
import dv as DV
from scipy.stats import norm
RAW = '/home/claude/proj/raw'
def build(y, minp=400):
    d = load(y)
    sv = pd.read_csv(f'{RAW}/sv_custom_{y}.csv', encoding='utf-8-sig').set_index('player_id')
    bt = pd.read_csv(f'{RAW}/sv_bat_{y}.csv', encoding='utf-8-sig').set_index('id')
    S = pd.DataFrame({'pitches': d.groupby('batter').size()}); S = S[S.pitches >= minp]
    S['name'] = names(d).reindex(S.index); S['pool'] = (S.pitches >= 1000).astype(int)
    # decisions
    r = DV.dv2(d, xs=0.25, zs=0.125, x0=-2.0, z0=-1.0)
    S['dv'] = r.dv; S['dv_sw'] = r.sw; S['dv_tk'] = r.tk
    sw = d.description.isin(SWING); x = d[d.zone.notna() & d.plate_x.notna() & d.sz_top.notna()].copy(); x['sw'] = sw[x.index]
    ax = x.plate_x.abs() * 12; zi = x.plate_z * 12; top = x.sz_top * 12; bot = x.sz_bot * 12
    heart = (ax <= 6.7) & (zi >= bot + 2) & (zi <= top - 2)
    early = ((x.balls == 3) & (x.strikes == 0)) | ((x.strikes == 0) & ~x.pitch_type.isin(['FF', 'SI', 'FC', 'FA']))
    shadow = (ax <= 13.3) & (zi >= bot - 5) & (zi <= top + 5) & ~heart
    chase = (ax <= 20) & (zi >= bot - 13) & (zi <= top + 13) & ~heart & ~shadow
    h = x[heart & ~early]; c = x[chase]
    S['heart'] = h.groupby('batter').sw.mean() * 100; S['chase'] = c.groupby('batter').sw.mean() * 100
    S['zsw'] = sv.z_swing_percent; S['osw'] = sv.oz_swing_percent
    zz = norm.ppf((S.zsw / 100).clip(0.005, 0.995)); oo = norm.ppf((S.osw / 100).clip(0.005, 0.995))
    S['dprime'] = zz - oo; S['tend'] = -(zz + oo) / 2
    # contact
    S['swings'] = x[x.sw].groupby('batter').size()
    S['zcon'] = sv.iz_contact_percent; S['ocon'] = sv.oz_contact_percent; S['con'] = 100 - sv.whiff_percent
    S['sq'] = bt.squared_up_per_bat_contact * 100
    # power
    bb = d[(d.description == 'hit_into_play') & d.launch_speed.notna()]; g = bb.groupby('batter')
    S['pa'] = sv.pa; S['bbe'] = g.size(); S['avgev'] = g.launch_speed.mean(); S['maxev'] = g.launch_speed.max(); S['ev90'] = g.launch_speed.quantile(0.9)
    S['brl'] = (bb.launch_speed_angle == 6).groupby(bb.batter).mean() * 100; S['hh'] = (bb.launch_speed >= 95).groupby(bb.batter).mean() * 100
    S['sweet'] = bb.launch_angle.between(8, 32).groupby(bb.batter).mean() * 100
    S['slg'] = sv.slg_percent; S['xslg'] = sv.xslg; S['iso'] = sv.slg_percent - sv.batting_avg; S['xiso'] = sv.xslg - sv.xba
    for k, c_ in (('gb', 'groundballs_percent'), ('ld', 'linedrives_percent'), ('fb', 'flyballs_percent'), ('pu', 'popups_percent')): S[k] = sv[c_]
    S['batspeed'] = bt.avg_bat_speed; S['blast'] = bt.blast_per_bat_contact * 100
    S['woba'] = sv.woba; S['xwoba'] = sv.xwoba
    P = S[S.pool == 1]; z = lambda c_: (S[c_] - P[c_].mean()) / P[c_].std()
    S['zD'] = z('dv'); S['zZcon'] = z('zcon'); S['zSq'] = z('sq'); S['zOcon'] = z('ocon'); S['zEV90'] = z('ev90'); S['zBrl'] = z('brl')
    S['Contact'] = (S.zZcon + S.zSq) / 2; S['Power'] = (S.zEV90 + S.zBrl) / 2; S['Decisions'] = S.zD
    S['H'] = S.Decisions + 2 * S.Contact + 3 * S.Power; S['EQ'] = 2 * (S.Decisions + S.Contact + S.Power)
    S['sw_rel'] = S.dv_sw - P.dv_sw.mean(); S['tk_rel'] = S.dv_tk - P.dv_tk.mean()
    return S
