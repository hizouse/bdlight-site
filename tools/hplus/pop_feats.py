"""POP inputs per hitter-season from raw Statcast pitch files (need hc_x/hc_y, bb_type)."""
import glob, numpy as np, pandas as pd, sys
for y in sys.argv[1:]:
    cols = ['batter', 'game_type', 'type', 'stand', 'bb_type', 'hc_x', 'hc_y', 'launch_speed', 'launch_angle', 'launch_speed_angle', 'game_pk', 'at_bat_number', 'pitch_number']
    d = pd.concat([pd.read_pickle(f).reindex(columns=cols) for f in sorted(glob.glob(f'/home/claude/hplus/sc/{y}_*.pkl'))], ignore_index=True)
    d = d[(d.game_type == 'R') & (d.type == 'X') & d.launch_speed.notna()].drop_duplicates(['game_pk', 'at_bat_number', 'pitch_number'])
    sa = np.degrees(np.arctan2(d.hc_x.astype(float) - 125.42, 198.27 - d.hc_y.astype(float))); sa = np.where(d.stand == 'L', -sa, sa)   # negative = pull side
    pull = sa < -15; oppo = sa > 15; air = d.bb_type.isin(['line_drive', 'fly_ball'])
    d['launch_speed'] = d.launch_speed.astype(float); d['launch_angle'] = d.launch_angle.astype(float); d['brl'] = d.launch_speed_angle.astype(float) == 6; d['pullair'] = pull & air
    d['damage'] = (d.launch_speed >= 95) & d.launch_angle.between(10, 40) & ~oppo        # proxy for Orr's Damage (hard, lifted, not to the opposite field)
    d['fbld_ev'] = d.launch_speed.where(air)
    g = d.groupby('batter'); out = pd.DataFrame({'bbe': g.size(), 'brl': g.brl.mean(), 'damage': g.damage.mean(), 'pullair': g.pullair.mean(), 'fbld_ev': g.fbld_ev.mean()})
    out.to_pickle(f'/home/claude/hplus/pop_{y}.pkl'); print(y, len(out), out[out.bbe >= 200].mean().round(3).to_dict())
