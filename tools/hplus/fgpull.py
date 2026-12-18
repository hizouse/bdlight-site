import json, subprocess, time
FG = 'https://www.fangraphs.com/api/leaders/major-league/data'
for y in (2024, 2025, 2026):
    rows = []; p = 1
    while True:
        for t in range(3):
            o = subprocess.run(['curl', '-s', '-m', '120', f'{FG}?age=&pos=all&stats=bat&lg=all&qual=0&season={y}&season1={y}&ind=0&type=8&pageitems=200&pagenum={p}'], capture_output=True, text=True).stdout
            try: d = json.loads(o); break
            except Exception: time.sleep(4)
        rows += d['data']
        if not d['data'] or len(rows) >= d.get('totalCount', 0): break
        p += 1; time.sleep(0.5)
    json.dump(rows, open(f'/home/claude/proj/raw/fg_bat_{y}.json', 'w')); print(y, len(rows))
