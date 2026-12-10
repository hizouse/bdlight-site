"""Pull regular-season Statcast pitches (all columns) for given years in 2-day windows -> sc/{y}_{date}.pkl"""
import sys, io, os, datetime as dt, concurrent.futures as cf, time, requests, pandas as pd
URL = ("https://baseballsavant.mlb.com/statcast_search/csv?all=true&hfGT=R%7C&hfSea={y}%7C"
       "&player_type=batter&game_date_gt={a}&game_date_lt={b}&type=details")
DROP = ['spin_dir', 'spin_rate_deprecated', 'break_angle_deprecated', 'break_length_deprecated', 'tfs_deprecated', 'tfs_zulu_deprecated', 'umpire', 'sv_id']
def fetch(y, a, b):
    fn = f"sc/{y}_{a}.pkl"
    if os.path.exists(fn): return fn, -1
    for tr in range(5):
        try:
            r = requests.get(URL.format(y=y, a=a, b=b), timeout=300); df = pd.read_csv(io.StringIO(r.text), low_memory=False)
            if len(df.columns) > 20 or len(df) == 0: break
        except Exception as e: pass
        time.sleep(8 * (tr + 1))
    else: return fn, None
    df = df.drop(columns=[c for c in DROP if c in df.columns]); df.to_pickle(fn); return fn, len(df)
jobs = []
for y in map(int, sys.argv[1:]):
    d, end = dt.date(y, 3, 15), dt.date(y, 10, 5)
    while d <= end: jobs.append((y, d.isoformat(), (d + dt.timedelta(days=1)).isoformat())); d += dt.timedelta(days=2)
with cf.ThreadPoolExecutor(5) as ex:
    for fn, n in ex.map(lambda j: fetch(*j), jobs):
        if n is None or (n and n >= 24000): print("PROBLEM", fn, n, flush=True)
print("done", len(jobs))
