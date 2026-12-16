"""Combine sc/{y}_*.pkl into all_{y}.pkl with only the columns the H+ scripts use."""
import sys, glob, pandas as pd
KEEP = ['batter', 'player_name', 'game_date', 'game_pk', 'at_bat_number', 'pitch_number', 'stand', 'pitch_type', 'description', 'events', 'zone',
        'plate_x', 'plate_z', 'sz_top', 'sz_bot', 'balls', 'strikes', 'launch_speed', 'launch_angle', 'launch_speed_angle', 'delta_run_exp',
        'bat_speed', 'estimated_ba_using_speedangle', 'estimated_slg_using_speedangle', 'woba_value', 'woba_denom', 'game_type']
for y in sys.argv[1:]:
    fs = sorted(glob.glob(f'/home/claude/hplus/sc/{y}_*.pkl'))
    d = pd.concat([pd.read_pickle(f).reindex(columns=KEEP) for f in fs], ignore_index=True)
    d = d[d.game_type.fillna('R') == 'R'].drop_duplicates(['game_pk', 'at_bat_number', 'pitch_number'])
    d.to_pickle(f'/home/claude/hplus/all_{y}.pkl'); print(y, len(fs), 'files', len(d), 'pitches', d.game_date.min(), d.game_date.max())
