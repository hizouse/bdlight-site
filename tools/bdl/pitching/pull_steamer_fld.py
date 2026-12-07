"""Steamer 2027 projected Fielding runs per hitter from FanGraphs player pages (the projections API no longer exposes it)."""
import json, subprocess, os, concurrent.futures as cf, time
H = [x for x in json.load(open('/home/claude/pit/raw/steamer_bat_2027.json')) if 1 <= (x.get('teamid') or 0) <= 30 and (x.get('PA') or 0) >= 50]
print('hitters to fetch:', len(H), flush=True)
OUT = {}
if os.path.exists('fld_2027.json'): OUT = json.load(open('fld_2027.json'))
def get(x):
    pid = str(x['playerid'])
    if pid in OUT: return pid, OUT[pid]
    for t in range(3):
        o = subprocess.run(['curl', '-s', '-m', '60', f'https://www.fangraphs.com/api/players/stats?playerid={pid}&position=1B'], capture_output=True, text=True).stdout
        try:
            d = json.loads(o)
            rows = [r for r in (d.get('data') or []) if r.get('Team') == 'Steamer' and str(r.get('Season')) == '2027']
            return pid, (rows[0].get('Fielding') if rows else None)
        except Exception: time.sleep(3)
    return pid, 'ERR'
with cf.ThreadPoolExecutor(4) as ex:
    for pid, v in ex.map(get, H): OUT[pid] = v
json.dump(OUT, open('fld_2027.json', 'w'))
print('got', sum(1 for v in OUT.values() if isinstance(v, (int, float))), 'none', sum(1 for v in OUT.values() if v is None), 'err', sum(1 for v in OUT.values() if v == 'ERR'))
