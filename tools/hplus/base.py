import pandas as pd, numpy as np, re, unicodedata
SWING = {'swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt', 'bunt_foul_tip'}
WHIFF = {'swinging_strike', 'swinging_strike_blocked', 'missed_bunt'}
norm = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower())
def load(y):
    d = pd.read_pickle(f'/home/claude/hplus/all_{y}.pkl'); d['batter'] = d.batter.astype(int)
    for c in ('plate_x','plate_z','sz_top','sz_bot','zone','balls','strikes','launch_speed','launch_angle','launch_speed_angle','delta_run_exp','bat_speed','estimated_ba_using_speedangle','estimated_slg_using_speedangle','woba_value','woba_denom'):
        if c in d: d[c] = pd.to_numeric(d[c], errors='coerce')
    return d
def names(d):
    n = d.groupby('batter').player_name.agg(lambda s: s.mode().iat[0])
    return n.map(lambda x: ' '.join(reversed(x.split(', ', 1))) if ', ' in x else x)
def match(stat, page, d):
    """stat: Series indexed by batter; page: DataFrame with Player. returns merged frame"""
    nm = names(d).rename('nm').to_frame(); nm['k'] = nm.nm.map(norm); npitch = d.groupby('batter').size().rename('np')
    nm = nm.join(npitch); p = page.copy(); p['k'] = p.Player.map(norm)
    m = p.merge(nm.reset_index(), on='k', how='left')
    if 'Pitches' in m: m['gap'] = (m.np - m.Pitches).abs(); m = m.sort_values('gap')
    elif 'PA' in m: m = m.sort_values('np', ascending=False)
    m = m.drop_duplicates(['Player'] + (['Pitches'] if 'Pitches' in m else ['PA']))   # namesakes
    return m
