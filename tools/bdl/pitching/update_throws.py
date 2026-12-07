"""Write tools/bdl/pitching/throws.csv (playerid, Throws) for every pitcher in bdl_pitcher_era_2027.csv, from FanGraphs player pages.
usage: python tools/bdl/pitching/update_throws.py   (only looks up pitchers not already in throws.csv)"""
import csv, json, os, subprocess, time
D = os.path.dirname(os.path.abspath(__file__))
have = {r['playerid']: r['Throws'] for r in csv.DictReader(open(f'{D}/throws.csv', encoding='utf-8'))} if os.path.exists(f'{D}/throws.csv') else {}
ids = [r['playerid'] for r in csv.DictReader(open(f'{D}/bdl_pitcher_era_2027.csv', encoding='utf-8'))]
for pid in [i for i in ids if not have.get(i)]:
    out = subprocess.run(['curl', '-s', '-m', '60', f'https://www.fangraphs.com/api/players/stats?playerid={pid}&position=P'],
                         capture_output=True, text=True).stdout
    try:
        th = json.loads(out)['playerInfo'].get('Throws')
        if th: have[pid] = th
    except Exception:
        print('no hand for', pid)
    time.sleep(0.3)
with open(f'{D}/throws.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['playerid', 'Throws'])
    for pid in ids:
        if have.get(pid): w.writerow([pid, have[pid]])
print(len(ids), 'pitchers,', sum(1 for i in ids if have.get(i)), 'with a hand')
