"""Dec 15: refresh the Steamer/Steamer600 columns of scoresheet_ft_pitchers.html for every row (ERA* is patched first by patch_ft_era.py).
Rows are matched to FanGraphs by name: through the BDL ERA csv (playerid) when the pitcher is there, else a unique name match in Steamer.
Pitchers off every depth chart get Steamer's placeholder IP, as on FanGraphs. Keeps PIN/PROT aligned when re-sorting.
usage: python apply_ft_pit.py SITE STEAMER_PIT_JSON STEAMER600_PIT_JSON "Dec 15" """
import sys, re, json, csv, unicodedata
SITE, SF, S6F, DAY = sys.argv[1:5]
def norm(s):
    s = unicodedata.normalize('NFKD', re.sub(r'\(.*?\)', '', s)).encode('ascii', 'ignore').decode().lower().replace('.', ' ')
    return ' '.join(t for t in s.split() if len(t) > 1 and t not in ('jr', 'sr', 'ii', 'iii', 'iv'))
S = {str(x['playerid']): x for x in json.load(open(SF))}; S6 = {str(x['playerid']): x for x in json.load(open(S6F))}
byname = {}
for x in S.values(): byname.setdefault(norm(x['PlayerName']), []).append(x)
E = {}
for r in csv.DictReader(open(f'{SITE}/tools/bdl/pitching/bdl_pitcher_era_2027.csv', encoding='utf-8')): E.setdefault(norm(r['Name']), []).append(r)
p = f'{SITE}/scoresheet_ft_pitchers.html'; h = open(p, encoding='utf-8').read()
C = json.loads(re.search(r'const C=(\[.*?\]);\n', h, re.S).group(1)); D = json.loads(re.search(r'const D=(\[.*?\]);\n', h, re.S).group(1))
PIN = json.loads(re.search(r'const PIN=(\[.*?\]);', h, re.S).group(1)); PROT = json.loads(re.search(r'const PROT=(\[.*?\]);', h, re.S).group(1))
I = {c['n']: i for i, c in enumerate(C)}; ch = []; miss = []; tm = []
for r in D:
    k = norm(r[I['Player']]); pid = None
    e = [x for x in E.get(k, []) if abs(float(x['BDL_ERA']) - (r[I['ERA*']] or -9)) < 0.006]
    if len(e) == 1: pid = e[0]['playerid']
    else:
        c = byname.get(k, [])
        if len(c) > 1: c = [x for x in c if x.get('Team') == r[I['Team']]] or sorted(c, key=lambda x: -(x.get('IP') or 0))[:1]
        if len(c) == 1: pid = str(c[0]['playerid'])
    s, s6 = S.get(pid), S6.get(pid)
    if s is None or s6 is None: miss.append(r[I['Player']]); continue
    old = r[I['Avg RA9-WAR']]
    r[I['IP']] = round(s['IP']); r[I['FIP']] = round(s['FIP'], 2); r[I['WHIP']] = round(s['WHIP'], 2); r[I['K%']] = round(s['K%'] * 100, 1); r[I['BB%']] = round(s['BB%'] * 100, 1)
    r[I['WAR']] = round(s['WAR'], 1); r[I['RA9-WAR']] = round(s['RA9-WAR'], 1); r[I['S600 IP']] = round(s6['IP']); r[I['S600 RA9-WAR']] = round(s6['RA9-WAR'], 1)
    r[I['Avg RA9-WAR']] = round((s['RA9-WAR'] + s6['RA9-WAR']) / 2, 2)
    if not e: r[I['ERA*']] = round(s['ERA'], 2)            # not in the BDL ERA table: Steamer ERA, as before
    t = (s.get('Team') or '').replace('OAK', 'ATH')
    if t and t != r[I['Team']]: tm.append((r[I['Player']], r[I['Team']], t)); r[I['Team']] = t
    if old is not None and abs(r[I['Avg RA9-WAR']] - old) >= 0.3: ch.append((r[I['Player']], old, r[I['Avg RA9-WAR']]))
o = sorted(range(len(D)), key=lambda i: -(D[i][I['Avg RA9-WAR']] if D[i][I['Avg RA9-WAR']] is not None else -9))
D = [D[i] for i in o]; PIN = [PIN[i] for i in o]; PROT = [PROT[i] for i in o]
for k, r in enumerate(D, 1): r[I['Rk']] = k
def put(pat, val):
    global h
    m = re.search(pat, h, re.S); h = h[:m.start(1)] + val + h[m.end(1):]
put(r'const D=(\[.*?\]);\n', json.dumps(D, ensure_ascii=False, separators=(',', ':'))); put(r'const PIN=(\[.*?\]);', json.dumps(PIN)); put(r'const PROT=(\[.*?\]);', json.dumps(PROT))
h = h.replace('Steamer and Steamer600 pulled Dec 2. Pitchers who changed teams since Nov 20 have a fresh BDL ERA (Steamer ERA with the new team&rsquo;s projected defense). ',
              f'Steamer and Steamer600 pulled {DAY}; BDL ERA rebuilt the same day with current Depth Charts teams and team defense. ')
h = re.sub(r'pulled from FanGraphs Dec \d+', f'pulled from FanGraphs {DAY}', h)
open(p, 'w', encoding='utf-8').write(h)
print('rows', len(D), 'unmatched', miss); print('team changes', tm); print('Avg RA9-WAR moved 0.3+:', ch)
