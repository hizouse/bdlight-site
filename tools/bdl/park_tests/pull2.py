"""Re-pull BDL raw inputs that aren't on disk. FanGraphs' MLB leaderboard now caps pages at 200 rows, so it is paged."""
import json, subprocess, time, os, re
RAW = '/home/claude/bdl/raw'; FG = 'https://www.fangraphs.com/api'; SV = 'https://baseballsavant.mlb.com/leaderboard'
def curl(u): return subprocess.run(['curl', '-s', '-m', '180', u], capture_output=True, text=True).stdout
def js(u):
    for t in range(4):
        try: return json.loads(curl(u))
        except Exception: time.sleep(5)
    raise SystemExit('FAILED ' + u)
for y in (2012, 2013, 2014, 2020):
    p = f'{RAW}/fg_bat_{y}.json'
    if os.path.exists(p): continue
    rows, pg = [], 1
    while True:
        d = js(f'{FG}/leaders/major-league/data?age=&pos=all&stats=bat&lg=all&qual=0&season={y}&season1={y}&ind=0&type=8&pageitems=200&pagenum={pg}')
        rows += d['data']
        if not d['data'] or len(rows) >= d.get('totalCount', 0): break
        pg += 1; time.sleep(.4)
    json.dump(rows, open(p, 'w')); print(y, 'mlb', len(rows), d.get('totalCount'), flush=True)
for y in range(2013, 2027):
    if y == 2020: continue
    for lv in (1, 2, 3, 4):
        p = f'{RAW}/milb_{y}_L{lv}.json'
        if os.path.exists(p): continue
        rows, pg = [], 1
        while True:
            d = js(f'{FG}/leaders/minor-league/data?pos=all&level={lv}&lg=2,4,5,6,7,8,9,10,11,14,12,13,15,16,17,18,30,32&stats=bat&qual=0&type=0&team=&season={y}&seasonEnd={y}&org=&ind=0&splitTeam=false&pageitems=200&pagenum={pg}')
            rows += d['data']
            if not d['data'] or len(rows) >= d.get('totalCount', 0): break
            pg += 1; time.sleep(.3)
        json.dump(rows, open(p, 'w')); print(y, lv, len(rows), d.get('totalCount'), len({r.get('xMLBAMID') for r in rows}), flush=True)
sel = re.search(r"sel = \((.*?)\)\nfor", open('/home/claude/bdl/scripts/pull.py').read(), re.S).group(1); sel = ''.join(re.findall(r"'([^']*)'", sel))
for y in range(2015, 2027):
    p = f'{RAW}/sv_custom_{y}.csv'
    if not os.path.exists(p): open(p, 'w').write(curl(f'{SV}/custom?year={y}&type=batter&filter=&min=1&selections={sel}&chart=false&csv=true'))
    for side in ('', 'L', 'R'):
        for roll in (3, 1, 2):
            if roll != 3 and y < 2025: continue
            p = f'{RAW}/svpf_{y}{side}{"" if roll == 3 else f"_r{roll}"}.html'
            if not os.path.exists(p): open(p, 'w').write(curl(f'{SV}/statcast-park-factors?type=year&year={y}&batSide={side}&stat=index_wOBA&condition=All&rolling={roll}')); time.sleep(.3)
    print('savant', y, os.path.getsize(f'{RAW}/sv_custom_{y}.csv'), flush=True)
